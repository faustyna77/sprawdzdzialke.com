"""Kolejka raportów w PostgreSQL.

Worker zajmuje zadanie na czas dzierżawy. Gdy padnie, dzierżawa wygasa i zadanie przejmuje
kolejny. Każdy zapis sprawdza token blokady, więc spóźniony worker nie nadpisze wyniku następcy.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Connection, Engine, text

LEASE_S = 180
MAX_ATTEMPTS = 3
RETRY_DELAY_S = (10, 60)
"""Przerwa po pierwszej i drugiej nieudanej próbie."""


class LeaseLost(Exception):
    """Zadanie przejął inny worker albo użytkownik usunął raport."""


@dataclass(frozen=True)
class Job:
    id: int
    report_id: UUID
    user_id: UUID
    attempts: int
    lock_token: UUID


def claim(engine: Engine) -> Job | None:
    with engine.begin() as connection:
        row = connection.execute(
            text("""
                UPDATE app.jobs
                SET attempts = attempts + 1,
                    lock_token = gen_random_uuid(),
                    locked_until = now() + make_interval(secs => :lease)
                WHERE id = (
                    SELECT id FROM app.jobs
                    WHERE run_at <= now() AND (locked_until IS NULL OR locked_until < now())
                    ORDER BY run_at, id
                    FOR UPDATE SKIP LOCKED
                    LIMIT 1
                )
                RETURNING id, report_id, user_id, attempts, lock_token
            """),
            {"lease": LEASE_S},
        ).one_or_none()
    return Job(*row) if row else None


@contextmanager
def owned(engine: Engine, job: Job) -> Iterator[Connection]:
    """Transakcja zapisu, dopóki zadanie należy do tego workera."""
    with engine.begin() as connection:
        held = connection.execute(
            text("SELECT 1 FROM app.jobs WHERE id = :id AND lock_token = :token FOR UPDATE"),
            {"id": job.id, "token": job.lock_token},
        ).one_or_none()
        if held is None:
            raise LeaseLost
        yield connection


def release(engine: Engine, job: Job) -> None:
    """Oddaje zadanie przy zamykaniu workera. Przerwana próba się nie liczy."""
    with owned(engine, job) as connection:
        connection.execute(
            text("""
                UPDATE app.jobs
                SET attempts = attempts - 1, lock_token = NULL, locked_until = NULL
                WHERE id = :id
            """),
            {"id": job.id},
        )


def postpone(engine: Engine, job: Job) -> None:
    delay = RETRY_DELAY_S[min(job.attempts, len(RETRY_DELAY_S)) - 1]
    with owned(engine, job) as connection:
        connection.execute(
            text("""
                UPDATE app.jobs
                SET run_at = now() + make_interval(secs => :delay),
                    lock_token = NULL, locked_until = NULL
                WHERE id = :id
            """),
            {"id": job.id, "delay": delay},
        )


def complete(engine: Engine, job: Job) -> None:
    with owned(engine, job) as connection:
        connection.execute(
            text("UPDATE app.reports SET status = 'done', finished_at = now() WHERE id = :id"),
            {"id": job.report_id},
        )
        connection.execute(text("DELETE FROM app.jobs WHERE id = :id"), {"id": job.id})


def fail(engine: Engine, job: Job, error: str) -> None:
    """Kończy raport niepowodzeniem i zwraca użytkownikowi limit."""
    with owned(engine, job) as connection:
        connection.execute(
            text("""
                UPDATE app.reports SET status = 'failed', error = :error, finished_at = now()
                WHERE id = :id
            """),
            {"id": job.report_id, "error": error},
        )
        connection.execute(
            text("""
                UPDATE app.report_steps SET status = 'unavailable'
                WHERE report_id = :id AND status = 'running'
            """),
            {"id": job.report_id},
        )
        connection.execute(
            text("DELETE FROM app.report_usage WHERE report_id = :id"), {"id": job.report_id}
        )
        connection.execute(text("DELETE FROM app.jobs WHERE id = :id"), {"id": job.id})


def enqueue(connection: Connection, report_id: UUID, user_id: UUID) -> None:
    connection.execute(
        text("INSERT INTO app.jobs (report_id, user_id) VALUES (:report, :user)"),
        {"report": report_id, "user": user_id},
    )
