import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine, text

from geoai.config import get_settings
from geoai.db import get_engine

ALEMBIC = Config(Path(__file__).parents[1] / "alembic.ini")


@pytest.fixture
def database(monkeypatch: pytest.MonkeyPatch) -> Engine:
    # Osobna zmienna, bo testy kasują dane i nie mogą trafić w bazę aplikacji.
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("CI musi ustawić TEST_DATABASE_URL")
        pytest.skip("Brak TEST_DATABASE_URL")
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    get_engine.cache_clear()
    return get_engine()


@pytest.fixture
def migrated(database: Engine) -> Engine:
    """Baza z aktualnym schematem i bez danych."""
    command.upgrade(ALEMBIC, "head")
    with database.begin() as connection:
        connection.execute(text("TRUNCATE app.parcels, app.report_usage CASCADE"))
        # W prawdziwej bazie tę tabelę tworzy serwer logowania.
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS auth"))
        connection.execute(text("CREATE TABLE IF NOT EXISTS auth.users (id uuid PRIMARY KEY)"))
        connection.execute(text("TRUNCATE auth.users CASCADE"))
    return database
