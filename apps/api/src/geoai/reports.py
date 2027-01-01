"""Raporty i zapisane działki zalogowanego użytkownika."""

import asyncio
import time
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, StringConstraints
from sqlalchemy import Connection, Engine, text
from sqlalchemy.exc import SQLAlchemyError

from geoai import jobs
from geoai.auth import CurrentUser
from geoai.config import Settings, get_settings
from geoai.db import get_engine, user_transaction
from geoai.parcels import Parcel
from geoai.rules import Risk
from geoai.sources import uldk
from geoai.worker import STEPS

POLL_S = 1.0
PING_S = 15.0
# Krócej niż limit czasu funkcji na Vercel (300 s). Przeglądarka łączy się wtedy ponownie.
STREAM_S = 240.0

Status = Literal["queued", "running", "done", "failed"]

router = APIRouter(tags=["reports"])
Database = Annotated[Engine, Depends(get_engine)]
Config = Annotated[Settings, Depends(get_settings)]


class NewReport(BaseModel):
    parcel_id: Annotated[str, StringConstraints(max_length=60, pattern=uldk.PARCEL_ID.pattern)]
    planned_house: Annotated[
        str | None, StringConstraints(strip_whitespace=True, max_length=500)
    ] = None


class ReportId(BaseModel):
    id: UUID


class Step(BaseModel):
    name: str
    status: Literal["pending", "running", "done", "no_coverage", "unavailable"]


class Result(BaseModel):
    parcel: Parcel | None = None
    assessment: list[Risk] | None = None
    """Puste, dopóki trwa analiza, i w raportach sprzed wprowadzenia ocen."""


class Report(BaseModel):
    id: UUID
    parcel_id: str
    version: int
    status: Status
    planned_house: str | None
    error: str | None
    created_at: datetime
    finished_at: datetime | None
    steps: list[Step]
    result: Result


class ReportSummary(BaseModel):
    id: UUID
    version: int
    status: Status
    created_at: datetime


class SavedParcel(BaseModel):
    id: UUID
    parcel_id: str
    parcel: Parcel | None
    """Dane z ostatniego raportu. Puste, dopóki żaden nie pobrał działki."""
    reports: list[ReportSummary]


def usage(connection: Connection) -> int:
    count: int = connection.execute(
        text("""
            SELECT count(*) FROM app.report_usage
            WHERE created_at > now() - interval '30 days'
        """)
    ).scalar_one()
    return count


def _lock(connection: Connection, user_id: UUID) -> None:
    """Ustawia w kolejce żądania jednego użytkownika, żeby nie obeszły limitu."""
    connection.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:user, 0))"), {"user": str(user_id)}
    )


def _charge(connection: Connection, user_id: UUID, report_id: UUID, limit: int) -> None:
    if usage(connection) >= limit:
        raise HTTPException(429, detail="report_limit")
    connection.execute(
        text("INSERT INTO app.report_usage (report_id, user_id) VALUES (:report, :user)"),
        {"report": report_id, "user": user_id},
    )


def _active(connection: Connection, parcel_ref: UUID) -> UUID | None:
    return connection.execute(
        text("""
            SELECT id FROM app.reports
            WHERE parcel_ref = :parcel AND status IN ('queued', 'running')
        """),
        {"parcel": parcel_ref},
    ).scalar_one_or_none()


@router.post("/reports", status_code=201, responses={200: {}, 429: {}})
def create_report(
    body: NewReport, response: Response, user: CurrentUser, engine: Database, settings: Config
) -> ReportId:
    """Zleca raport. Gdy dla tej działki już trwa analiza, zwraca ją zamiast tworzyć drugą."""
    with user_transaction(engine, user.id) as connection:
        _lock(connection, user.id)
        parcel_ref: UUID = connection.execute(
            text("""
                INSERT INTO app.parcels (user_id, parcel_id) VALUES (:user, :parcel)
                ON CONFLICT (user_id, parcel_id) DO UPDATE SET parcel_id = excluded.parcel_id
                RETURNING id
            """),
            {"user": user.id, "parcel": body.parcel_id},
        ).scalar_one()
        if active := _active(connection, parcel_ref):
            response.status_code = 200
            return ReportId(id=active)

        report_id: UUID = connection.execute(
            text("""
                INSERT INTO app.reports (user_id, parcel_ref, version, planned_house)
                SELECT :user, :parcel, coalesce(max(version), 0) + 1, :house
                FROM app.reports WHERE parcel_ref = :parcel
                RETURNING id
            """),
            {"user": user.id, "parcel": parcel_ref, "house": body.planned_house or None},
        ).scalar_one()
        _charge(connection, user.id, report_id, settings.report_limit)
        connection.execute(
            text("""
                INSERT INTO app.report_steps (report_id, user_id, name, position)
                VALUES (:report, :user, :name, :position)
            """),
            [
                {"report": report_id, "user": user.id, "name": name, "position": position}
                for position, name in enumerate(STEPS)
            ],
        )
        jobs.enqueue(connection, report_id, user.id)
    return ReportId(id=report_id)


def _load(engine: Engine, user_id: UUID, report_id: UUID) -> Report | None:
    with user_transaction(engine, user_id) as connection:
        row = (
            connection.execute(
                text("""
                    SELECT r.id, p.parcel_id, r.version, r.status, r.planned_house, r.error,
                           r.created_at, r.finished_at, r.result,
                           (SELECT coalesce(jsonb_agg(
                                jsonb_build_object('name', s.name, 'status', s.status)
                                ORDER BY s.position), '[]')
                            FROM app.report_steps s WHERE s.report_id = r.id) AS steps
                    FROM app.reports r JOIN app.parcels p ON p.id = r.parcel_ref
                    WHERE r.id = :id
                """),
                {"id": report_id},
            )
            .mappings()
            .one_or_none()
        )
    return Report.model_validate(dict(row)) if row else None


def _found(report: Report | None) -> Report:
    # Cudzy raport i nieistniejący wyglądają tak samo.
    if report is None:
        raise HTTPException(404, detail="report_not_found")
    return report


@router.get("/reports/{report_id}", responses={404: {}})
def get_report(report_id: UUID, user: CurrentUser, engine: Database) -> Report:
    return _found(_load(engine, user.id, report_id))


async def _events(engine: Engine, user_id: UUID, report: Report) -> AsyncIterator[str]:
    started = last_sent = time.monotonic()
    sent: Report | None = None
    current: Report | None = report
    while current is not None:
        now = time.monotonic()
        if current != sent:
            yield f"data: {current.model_dump_json()}\n\n"
            sent, last_sent = current, now
        elif now - last_sent >= PING_S:
            yield ": ping\n\n"
            last_sent = now
        if current.status in ("done", "failed") or now - started >= STREAM_S:
            return
        await asyncio.sleep(POLL_S)
        try:
            current = await run_in_threadpool(_load, engine, user_id, report.id)
        except SQLAlchemyError:
            return


@router.get("/reports/{report_id}/events", responses={404: {}})
async def report_events(report_id: UUID, user: CurrentUser, engine: Database) -> StreamingResponse:
    """Postęp na żywo (SSE). Każde zdarzenie niesie cały aktualny stan raportu."""
    report = _found(await run_in_threadpool(_load, engine, user.id, report_id))
    return StreamingResponse(
        _events(engine, user.id, report),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.post("/reports/{report_id}/retry", status_code=202, responses={404: {}, 409: {}, 429: {}})
def retry_report(
    report_id: UUID, user: CurrentUser, engine: Database, settings: Config
) -> ReportId:
    """Ponawia nieudany raport. Zachowuje kroki, które się udały."""
    with user_transaction(engine, user.id) as connection:
        _lock(connection, user.id)
        row = connection.execute(
            text("SELECT status, parcel_ref FROM app.reports WHERE id = :id FOR UPDATE"),
            {"id": report_id},
        ).one_or_none()
        if row is None:
            raise HTTPException(404, detail="report_not_found")
        if row.status != "failed" or _active(connection, row.parcel_ref):
            raise HTTPException(409, detail="report_not_failed")
        _charge(connection, user.id, report_id, settings.report_limit)
        connection.execute(
            text("""
                UPDATE app.reports SET status = 'queued', error = NULL, finished_at = NULL
                WHERE id = :id
            """),
            {"id": report_id},
        )
        connection.execute(
            text("""
                UPDATE app.report_steps SET status = 'pending'
                WHERE report_id = :id AND status <> 'done'
            """),
            {"id": report_id},
        )
        jobs.enqueue(connection, report_id, user.id)
    return ReportId(id=report_id)


@router.delete("/reports/{report_id}", status_code=204, responses={404: {}})
def delete_report(report_id: UUID, user: CurrentUser, engine: Database) -> None:
    _delete(engine, user.id, "DELETE FROM app.reports WHERE id = :id", report_id)


@router.get("/saved-parcels")
def saved_parcels(user: CurrentUser, engine: Database) -> list[SavedParcel]:
    with user_transaction(engine, user.id) as connection:
        rows = connection.execute(
            text("""
                SELECT p.id, p.parcel_id, p.snapshot AS parcel,
                       coalesce(jsonb_agg(
                           jsonb_build_object('id', r.id, 'version', r.version,
                               'status', r.status, 'created_at', r.created_at)
                           ORDER BY r.version DESC) FILTER (WHERE r.id IS NOT NULL), '[]')
                           AS reports
                FROM app.parcels p LEFT JOIN app.reports r ON r.parcel_ref = p.id
                GROUP BY p.id
                ORDER BY max(r.created_at) DESC NULLS LAST, p.created_at DESC
            """)
        ).mappings()
        return [SavedParcel.model_validate(dict(row)) for row in rows]


@router.delete("/saved-parcels/{saved_id}", status_code=204, responses={404: {}})
def delete_parcel(saved_id: UUID, user: CurrentUser, engine: Database) -> None:
    """Usuwa działkę razem ze wszystkimi jej raportami."""
    _delete(engine, user.id, "DELETE FROM app.parcels WHERE id = :id", saved_id)


def _delete(engine: Engine, user_id: UUID, statement: str, row_id: UUID) -> None:
    parameters: dict[str, Any] = {"id": row_id}
    with user_transaction(engine, user_id) as connection:
        if connection.execute(text(statement), parameters).rowcount == 0:
            raise HTTPException(404, detail="not_found")
