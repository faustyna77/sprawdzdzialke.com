import gzip
import os
from pathlib import Path

import httpx2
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
        connection.execute(text("TRUNCATE app.bdot_counties CASCADE"))
        # W prawdziwej bazie tę tabelę tworzy serwer logowania.
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS auth"))
        connection.execute(text("CREATE TABLE IF NOT EXISTS auth.users (id uuid PRIMARY KEY)"))
        connection.execute(text("TRUNCATE auth.users CASCADE"))
    return database


def recording(name: str) -> bytes:
    """Odpowiedź zapisana dokładnie tak, jak zwróciła ją usługa. Duże są skompresowane."""
    path = Path(__file__).parent / "recordings" / name
    packed = path.with_name(f"{name}.gz")
    return gzip.decompress(packed.read_bytes()) if packed.exists() else path.read_bytes()


def source_reply(request: httpx2.Request) -> httpx2.Response:
    """Źródła ryzyk odpowiadające nagraniami okolicy działki 278/2 w Zagórzu."""
    host, params = request.url.host, request.url.params
    if host == "sdi.gdos.gov.pl":
        name = "gdos_empty.json"
    elif host == "wody.isok.gov.pl":
        name = "isok_zagorz.json" if "json" in params["info_format"] else "isok_sanok_nearby.txt"
    elif host == "cbdgmapa.pgi.gov.pl":
        name = "sopo_sanok.json"
    elif host == "services.gugik.gov.pl":
        flat = ",".join(f"{point} 300.0" for point in params["list"].split(","))
        return httpx2.Response(200, text=flat)
    elif host == "integracja.gugik.gov.pl":
        name = "kiut_error.xml"
    elif host == "overpass.private.coffee":
        name = "osm_zagorz.json"
    else:
        raise AssertionError(f"nieoczekiwane zapytanie: {request.url}")
    return httpx2.Response(200, content=recording(name))
