from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from geoai.db import get_engine
from geoai.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_live_does_not_need_database(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_reports_unreachable_database(client: TestClient) -> None:
    # Port 1 na localhost odrzuca połączenie od razu.
    unreachable = create_engine("postgresql+psycopg://nobody@127.0.0.1:1/none")
    app.dependency_overrides[get_engine] = lambda: unreachable

    response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}
