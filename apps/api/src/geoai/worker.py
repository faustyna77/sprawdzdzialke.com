"""Proces, który wykonuje raporty z kolejki: python -m geoai.worker"""

import asyncio
import contextlib
import json
import logging
import signal
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

import httpx2
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from geoai import jobs
from geoai.config import Settings, get_settings
from geoai.db import get_engine
from geoai.jobs import Job
from geoai.parcels import describe
from geoai.sources.http import TIMEOUT, SourceError
from geoai.sources.uldk import UldkClient

logger = logging.getLogger(__name__)

IDLE_S = 1.0
DATABASE_RETRY_S = 5.0
# Krócej niż dzierżawa, żeby nikt nie przejął zadania, które jeszcze trwa.
JOB_TIMEOUT_S = jobs.LEASE_S - 30


class ReportError(Exception):
    """Raport nie może powstać i ponowienie tego nie zmieni."""


@dataclass(frozen=True)
class Context:
    engine: Engine
    http: httpx2.AsyncClient
    settings: Settings


async def fetch_parcel(context: Context, parcel_id: str) -> str:
    record = await UldkClient(context.http, context.settings.uldk_url).by_id(parcel_id)
    if record is None:
        raise ReportError("parcel_not_found")
    return describe(record).model_dump_json()


# Bez geometrii działki raport nie powstanie, więc jej brak kończy całe zadanie.
# Źródła ryzyk (faza 3) będą zamiast tego dostawać stan „unavailable” i ocenę UNKNOWN.
STEPS: dict[str, Callable[[Context, str], Awaitable[str]]] = {"parcel": fetch_parcel}


def _start(engine: Engine, job: Job) -> tuple[str, list[str]]:
    """Zwraca identyfikator działki i kroki, których nie zrobiła poprzednia próba."""
    with jobs.owned(engine, job) as connection:
        parcel_id: str = connection.execute(
            text("""
                UPDATE app.reports r SET status = 'running'
                FROM app.parcels p WHERE r.id = :id AND p.id = r.parcel_ref
                RETURNING p.parcel_id
            """),
            {"id": job.report_id},
        ).scalar_one()
        steps = connection.scalars(
            text("""
                SELECT name FROM app.report_steps
                WHERE report_id = :id AND status <> 'done' ORDER BY position
            """),
            {"id": job.report_id},
        ).all()
    return parcel_id, list(steps)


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


async def _run_steps(context: Context, job: Job) -> None:
    parcel_id, steps = _start(context.engine, job)
    for step in steps:
        _set_step(context.engine, job, step, "running")
        result = await STEPS[step](context, parcel_id)
        _set_step(context.engine, job, step, "done", result)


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
