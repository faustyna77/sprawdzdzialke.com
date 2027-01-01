"""Proces, który wykonuje raporty z kolejki: python -m geoai.worker"""

import asyncio
import contextlib
import json
import logging
import signal
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

import httpx2
from pydantic import TypeAdapter
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from geoai import gis, jobs
from geoai.config import Settings, get_settings
from geoai.db import get_engine
from geoai.gis import ParcelGeometry
from geoai.jobs import Job
from geoai.parcels import Parcel, describe
from geoai.rules import Evidence, Risk, assess
from geoai.sources import bdot, gdos, isok, kiut, nmt, osm, sopo
from geoai.sources.base import SourceResult
from geoai.sources.http import TIMEOUT, SourceError
from geoai.sources.topo import TopoFacts
from geoai.sources.uldk import UldkClient

logger = logging.getLogger(__name__)

IDLE_S = 1.0
DATABASE_RETRY_S = 5.0
# Krócej niż dzierżawa, żeby nikt nie przejął zadania, które jeszcze trwa.
JOB_TIMEOUT_S = jobs.LEASE_S - 30
SOURCE_TIMEOUT_S = 90


class ReportError(Exception):
    """Raport nie może powstać i ponowienie tego nie zmieni."""


@dataclass(frozen=True)
class Context:
    engine: Engine
    http: httpx2.AsyncClient
    settings: Settings


async def fetch_parcel(context: Context, parcel_id: str) -> Parcel:
    record = await UldkClient(context.http, context.settings.uldk_url).by_id(parcel_id)
    if record is None:
        raise ReportError("parcel_not_found")
    return describe(record)


@dataclass(frozen=True)
class Site:
    parcel_id: str
    geometry: ParcelGeometry
    """EPSG:2180"""


async def _bdot(context: Context, site: Site) -> SourceResult[TopoFacts]:
    return await asyncio.to_thread(bdot.surroundings, context.engine, site.parcel_id, site.geometry)


# Nazwa kroku jest też nazwą pola w Evidence.
SOURCES: dict[str, Callable[[Context, Site], Awaitable[SourceResult[Any]]]] = {
    "flood": lambda c, site: isok.flood(c.http, c.settings.isok_url, site.geometry),
    "nature": lambda c, site: gdos.nature(c.http, c.settings.gdos_url, site.geometry),
    "landslide": lambda c, site: sopo.landslides(c.http, c.settings.sopo_url, site.geometry),
    "terrain": lambda c, site: nmt.terrain(c.http, c.settings.nmt_url, site.geometry),
    "utilities": lambda c, site: kiut.utilities(c.http, c.settings.kiut_url, site.geometry),
    "bdot": _bdot,
    "osm": lambda c, site: osm.surroundings(c.http, c.settings.overpass_url, site.geometry),
}
STEPS = ("parcel", *SOURCES, "assessment")
_RISKS = TypeAdapter(list[Risk])
EVIDENCE = TypeAdapter(Evidence)


def _start(engine: Engine, job: Job) -> tuple[str, list[str], dict[str, Any]]:
    """Identyfikator działki, kroki do zrobienia i wyniki poprzedniej, przerwanej próby."""
    with jobs.owned(engine, job) as connection:
        row = connection.execute(
            text("""
                UPDATE app.reports r SET status = 'running'
                FROM app.parcels p WHERE r.id = :id AND p.id = r.parcel_ref
                RETURNING p.parcel_id, r.result
            """),
            {"id": job.report_id},
        ).one()
        steps = connection.scalars(
            text("""
                SELECT name FROM app.report_steps
                WHERE report_id = :id AND status IN ('pending', 'running') ORDER BY position
            """),
            {"id": job.report_id},
        ).all()
    return row.parcel_id, list(steps), row.result


def _set_step(engine: Engine, job: Job, step: str, status: str, result: str | None = None) -> None:
    parameters = {"id": job.report_id, "step": step, "status": status, "result": result}
    with jobs.owned(engine, job) as connection:
        connection.execute(
            text("""
                UPDATE app.report_steps SET status = :status
                WHERE report_id = :id AND name = :step
            """),
            parameters,
        )
        if result is None:
            return
        connection.execute(
            text("""
                UPDATE app.reports
                SET result = result || jsonb_build_object(
                    CAST(:step AS text), CAST(:result AS jsonb))
                WHERE id = :id
            """),
            parameters,
        )
        if step == "parcel":
            connection.execute(
                text("""
                    UPDATE app.parcels SET snapshot = CAST(:result AS jsonb)
                    WHERE id = (SELECT parcel_ref FROM app.reports WHERE id = :id)
                """),
                parameters,
            )


async def _query(context: Context, job: Job, site: Site, step: str) -> SourceResult[Any]:
    """Jedno źródło. Jego awaria jest wynikiem, nie końcem raportu."""
    _set_step(context.engine, job, step, "running")
    try:
        async with asyncio.timeout(SOURCE_TIMEOUT_S):
            result = await SOURCES[step](context, site)
    except (SourceError, TimeoutError) as error:
        logger.warning("Krok %s bez danych: %s", step, error or "przekroczony czas")
        result = SourceResult[Any](state="error")
    except (jobs.LeaseLost, SQLAlchemyError):
        raise
    except Exception:
        # Błąd w naszym kodzie też nie może udawać braku zagrożenia.
        logger.exception("Błąd kroku %s", step)
        result = SourceResult[Any](state="error")
    status = {"error": "unavailable", "no_coverage": "no_coverage"}.get(result.state, "done")
    _set_step(context.engine, job, step, status, result.model_dump_json())
    return result


async def _run_sources(
    context: Context, job: Job, site: Site, steps: list[str]
) -> dict[str, SourceResult[Any]]:
    tasks = [asyncio.create_task(_query(context, job, site, step)) for step in steps]
    try:
        results = await asyncio.gather(*tasks)
    finally:
        # Po utracie zadania pozostałe źródła nie mają już dla kogo pracować.
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    return dict(zip(steps, results, strict=True))


async def _run_steps(context: Context, job: Job) -> None:
    parcel_id, pending, saved = _start(context.engine, job)
    if "parcel" in pending:
        _set_step(context.engine, job, "parcel", "running")
        parcel = await fetch_parcel(context, parcel_id)
        _set_step(context.engine, job, "parcel", "done", parcel.model_dump_json())
    else:
        parcel = Parcel.model_validate(saved["parcel"])
    if "assessment" not in pending:
        return

    site = Site(parcel_id, gis.parcel_from_geojson(parcel.geometry))
    fresh = await _run_sources(context, job, site, [step for step in SOURCES if step in pending])
    _set_step(context.engine, job, "assessment", "running")
    facts = {step: (fresh[step].model_dump() if step in fresh else saved[step]) for step in SOURCES}
    risks = assess(EVIDENCE.validate_python(facts))
    _set_step(context.engine, job, "assessment", "done", _RISKS.dump_json(risks).decode())


async def process(context: Context, job: Job) -> None:
    log = {"report": str(job.report_id), "attempt": job.attempts}
    # Tyle prób zużywa tylko zadanie, które kilka razy zabiło cały proces.
    if job.attempts > jobs.MAX_ATTEMPTS:
        logger.error("Raport porzucony %s", json.dumps(log))
        jobs.fail(context.engine, job, "internal")
        return
    try:
        async with asyncio.timeout(JOB_TIMEOUT_S):
            await _run_steps(context, job)
        jobs.complete(context.engine, job)
        logger.info("Raport gotowy %s", json.dumps(log))
    except asyncio.CancelledError:
        # Nieudane oddanie zadania nie może zatrzymać zamykania; dzierżawa i tak wygaśnie.
        with contextlib.suppress(jobs.LeaseLost, SQLAlchemyError):
            jobs.release(context.engine, job)
        raise
    except (jobs.LeaseLost, SQLAlchemyError):
        # Bez bazy nie ma czego zapisać. Zadanie wróci po wygaśnięciu dzierżawy.
        raise
    except ReportError as error:
        jobs.fail(context.engine, job, str(error))
    except Exception as error:
        logger.exception("Błąd raportu %s", json.dumps(log))
        if job.attempts < jobs.MAX_ATTEMPTS:
            jobs.postpone(context.engine, job)
        else:
            unavailable = isinstance(error, SourceError | TimeoutError)
            jobs.fail(context.engine, job, "source_unavailable" if unavailable else "internal")


async def work(context: Context) -> None:
    """Wykonuje zadania, aż zostanie anulowane."""
    while True:
        try:
            job = jobs.claim(context.engine)
            if job is None:
                await asyncio.sleep(IDLE_S)
                continue
            await process(context, job)
        except jobs.LeaseLost:
            logger.warning("Zadanie nie należy już do tego workera")
        except SQLAlchemyError:
            logger.exception("Baza danych nie odpowiada")
            await asyncio.sleep(DATABASE_RETRY_S)


async def main() -> None:
    async with httpx2.AsyncClient(timeout=TIMEOUT) as http:
        task = asyncio.create_task(work(Context(get_engine(), http, get_settings())))
        loop = asyncio.get_running_loop()
        for name in (signal.SIGTERM, signal.SIGINT):
            loop.add_signal_handler(name, task.cancel)
        logger.info("Worker czeka na zadania")
        await asyncio.wait([task])
        if not task.cancelled():
            task.result()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    # Klient HTTP zapisuje na tym poziomie pełne adresy zapytań.
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    asyncio.run(main())
