from collections.abc import Callable, Iterator
from pathlib import Path

import httpx2
import pytest
from fastapi.testclient import TestClient

from geoai.config import Settings, get_settings
from geoai.main import app
from geoai.sources import http

RECORDINGS = Path(__file__).parent / "recordings"
SANOK = "181701_1.0001.1473"

type Handler = Callable[[httpx2.Request], httpx2.Response]


def reply(name: str) -> httpx2.Response:
    return httpx2.Response(200, text=(RECORDINGS / name).read_text(encoding="utf-8"))


class Gugik:
    """Podstawione usługi GUGiK. Domyślnie obie potwierdzają brak wyników."""

    def __init__(self) -> None:
        self.uldk: Handler = lambda _: reply("uldk_not_found.txt")
        self.uug: Handler = lambda _: reply("uug_none.json")
        self.requests: list[httpx2.Request] = []

    def __call__(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self.uldk(request) if request.url.host == "uldk.test" else self.uug(request)


@pytest.fixture
def gugik(monkeypatch: pytest.MonkeyPatch) -> Gugik:
    monkeypatch.setattr(http, "RETRY_DELAY_S", 0)
    return Gugik()


@pytest.fixture
def client(gugik: Gugik) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql://unused", uldk_url="http://uldk.test/", uug_url="http://uug.test/"
    )
    with TestClient(app) as test_client:
        app.state.http = httpx2.AsyncClient(transport=httpx2.MockTransport(gugik))
        yield test_client
    app.dependency_overrides.clear()


def fail(_: httpx2.Request) -> httpx2.Response:
    raise httpx2.ConnectTimeout("timeout")


def test_parcel_by_id_returns_measurements_and_source(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = lambda _: reply("uldk_sanok.txt")

    body = client.get("/parcels", params={"id": SANOK}).json()

    assert body["id"] == SANOK
    assert body["commune_teryt"] == "181701_1"
    assert body["area_m2"] == 112.5
    assert body["perimeter_m"] == 43.7
    west, south, east, north = body["bbox"]
    assert 22.2 < west < east < 22.21
    assert 49.55 < south < north < 49.56
    assert body["geometry"]["type"] == "Polygon"
    assert body["source"]["name"] == "ULDK GUGiK"
    assert body["source"]["data_date"] is None


def test_parcel_id_with_slash_reaches_source_unchanged(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = lambda _: reply("uldk_zagorz.txt")

    assert client.get("/parcels", params={"id": "181707_4.0003.278/2"}).status_code == 200
    assert gugik.requests[0].url.params["id"] == "181707_4.0003.278/2"


def test_parcel_at_sends_longitude_first(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = lambda _: reply("uldk_sanok.txt")

    assert client.get("/parcels/at", params={"lon": 22.2053, "lat": 49.5553}).json()["id"] == SANOK
    assert gugik.requests[0].url.params["xy"] == "22.2053000,49.5553000,4326"


def test_missing_parcel_differs_from_unavailable_source(client: TestClient, gugik: Gugik) -> None:
    missing = client.get("/parcels", params={"id": SANOK})
    gugik.uldk = lambda _: reply("uldk_bad_request.txt")
    broken = client.get("/parcels", params={"id": SANOK})

    assert (missing.status_code, missing.json()["detail"]) == (404, "parcel_not_found")
    assert (broken.status_code, broken.json()["detail"]) == (503, "source_unavailable")


@pytest.mark.parametrize(
    ("path", "params"),
    [
        ("/parcels", {"id": "foo"}),
        ("/parcels/at", {"lon": 2.35, "lat": 48.85}),
        ("/search", {"q": "  a  "}),
    ],
)
def test_invalid_input_never_reaches_source(
    client: TestClient, gugik: Gugik, path: str, params: dict[str, str]
) -> None:
    assert client.get(path, params=params).status_code == 422
    assert gugik.requests == []


def test_transient_failure_is_retried(client: TestClient, gugik: Gugik) -> None:
    answers = iter([httpx2.Response(502), reply("uldk_sanok.txt")])
    gugik.uldk = lambda _: next(answers)

    assert client.get("/parcels", params={"id": SANOK}).status_code == 200


def test_timeout_is_reported_after_retries(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = fail

    assert client.get("/parcels", params={"id": SANOK}).status_code == 503
    assert len(gugik.requests) == http.ATTEMPTS


def test_search_by_id_skips_address_register(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = lambda _: reply("uldk_sanok.txt")

    body = client.get("/search", params={"q": f" {SANOK} "}).json()

    assert [parcel["id"] for parcel in body["parcels"]] == [SANOK]
    assert {request.url.host for request in gugik.requests} == {"uldk.test"}


def test_search_by_region_and_number(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = lambda _: reply("uldk_zagorz_search.txt")

    body = client.get("/search", params={"q": "Zagórz 278/2"}).json()

    assert body["parcels"][0]["id"] == "181707_4.0003.278/2"
    assert body["unavailable"] == []


def test_search_limits_long_lists_but_reports_total(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = lambda _: reply("uldk_many.txt")

    body = client.get("/search", params={"q": "Nowa Wieś 10"}).json()

    assert (len(body["parcels"]), body["parcels_total"]) == (50, 70)


def test_search_by_address(client: TestClient, gugik: Gugik) -> None:
    gugik.uug = lambda _: reply("uug_address.json")

    [place] = client.get("/search", params={"q": "Sanok, Rynek 1"}).json()["places"]

    assert place["kind"] == "address"
    assert place["lon"] == pytest.approx(22.206, abs=0.001)
    assert place["lat"] == pytest.approx(49.561, abs=0.001)


def test_search_names_the_register_that_failed(client: TestClient, gugik: Gugik) -> None:
    gugik.uug = lambda _: reply("uug_address.json")
    gugik.uldk = fail

    body = client.get("/search", params={"q": "Sanok, Rynek 1"}).json()

    assert body["unavailable"] == ["parcels"]
    assert len(body["places"]) == 1


def test_search_fails_when_both_registers_fail(client: TestClient, gugik: Gugik) -> None:
    gugik.uldk = gugik.uug = fail

    assert client.get("/search", params={"q": "Sanok, Rynek 1"}).status_code == 503
