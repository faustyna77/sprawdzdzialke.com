import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

from geoai.config import get_settings
from geoai.db import get_engine
from geoai.main import app

pytestmark = pytest.mark.integration

CONFIG = Config(Path(__file__).parents[1] / "alembic.ini")


@pytest.fixture(autouse=True)
def database(monkeypatch: pytest.MonkeyPatch) -> None:
    # Osobna zmienna, bo test cofa migracje i nie może trafić w bazę aplikacji.
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        if os.environ.get("CI"):
            pytest.fail("CI musi ustawić TEST_DATABASE_URL")
        pytest.skip("Brak TEST_DATABASE_URL")
    monkeypatch.setenv("DATABASE_URL", url)
    get_settings.cache_clear()
    get_engine.cache_clear()


def test_migrations_are_reversible_and_make_api_ready() -> None:
    client = TestClient(app)

    command.upgrade(CONFIG, "head")
    command.downgrade(CONFIG, "base")
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert response.json()["database"] == "missing_extensions"

    command.upgrade(CONFIG, "head")
    assert client.get("/health/ready").json() == {"status": "ok", "database": "ok"}


def test_postgis_transforms_to_polish_grid() -> None:
    command.upgrade(CONFIG, "head")

    with get_engine().connect() as connection:
        x, y = connection.execute(
            text(
                "SELECT ST_X(p), ST_Y(p) FROM "
                "(SELECT ST_Transform(ST_SetSRID(ST_MakePoint(19, 52), 4326), 2180) AS p) AS t"
            )
        ).one()

    # Południk 19°E jest osią układu PUWG 1992, więc wschodnia współrzędna to 500 km.
    assert x == pytest.approx(500_000, abs=0.01)
    assert 450_000 < y < 480_000
