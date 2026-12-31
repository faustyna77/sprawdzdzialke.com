from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache
from uuid import UUID

from sqlalchemy import Connection, Engine, create_engine, text

from geoai.config import get_settings


@lru_cache
def get_engine() -> Engine:
    return create_engine(
        get_settings().database_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 3},
    )


@contextmanager
def user_transaction(engine: Engine, user_id: UUID) -> Iterator[Connection]:
    """Transakcja, w której Row Level Security pokazuje tylko dane tego użytkownika."""
    with engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE geoai_app"))
        connection.execute(
            text("SELECT set_config('app.user_id', :user_id, true)"), {"user_id": str(user_id)}
        )
        yield connection
