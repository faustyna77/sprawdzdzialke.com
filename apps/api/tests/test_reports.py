import asyncio
import json
from collections.abc import Callable, Iterator
from typing import Any
from uuid import UUID

import conftest
import httpx2
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text

from geoai import jobs, reports
from geoai.config import Settings, get_settings
from geoai.db import user_transaction
from geoai.main import app
from geoai.sources import http
from geoai.worker import SOURCES, STEPS, Context, process, work

pytestmark = pytest.mark.integration

SANOK, ZAGORZ = "181701_1.0001.1473", "181707_4.0003.278/2"
ANNA, OLGA = UUID(int=1), UUID(int=2)
USERS = {"anna": ANNA, "olga": OLGA}
LIMIT = 3
PASSWORD = "dobre-haslo"  # noqa: S105


def recording(name: str) -> httpx2.Response:
    return httpx2.Response(200, content=conftest.recording(name))


class Services:
    """Podstawione ULDK i serwer logowania."""

    def __init__(self) -> None:
        self.uldk: Callable[[], httpx2.Response] = lambda: recording("uldk_sanok.txt")
        self.uldk_requests = 0
        self.auth_status = 200
        self.down: set[str] = set()

    async def __call__(self, request: httpx2.Request) -> httpx2.Response:
        if request.url.host == "uldk.test":
            self.uldk_requests += 1
            return self.uldk()
        if request.url.host != "auth.test":
            if request.url.host in self.down:
                raise httpx2.ConnectTimeout("timeout")
            return conftest.source_reply(request)
        if self.auth_status != 200:
            return httpx2.Response(self.auth_status)
        if request.url.path == "/token":
            correct = json.loads(request.content)["password"] == PASSWORD
            return httpx2.Response(200 if correct else 400, json={})
        name = request.headers["Authorization"].removeprefix("Bearer ")
        if name not in USERS:
            return httpx2.Response(403, json={"error_code": "bad_jwt"})
        return httpx2.Response(200, json={"id": str(USERS[name]), "email": f"{name}@example.test"})


@pytest.fixture
def services(monkeypatch: pytest.MonkeyPatch) -> Services:
    monkeypatch.setattr(http, "RETRY_DELAY_S", 0)
    monkeypatch.setattr(reports, "POLL_S", 0)
    monkeypatch.setattr(jobs, "RETRY_DELAY_S", (0, 0))
    return Services()


@pytest.fixture
def context(migrated: Engine, services: Services) -> Context:
    settings = Settings(
        database_url="postgresql://unused",
        uldk_url="http://uldk.test/",
        auth_url="http://auth.test",
        report_limit=LIMIT,
    )
    client = httpx2.AsyncClient(transport=httpx2.MockTransport(services))
    return Context(migrated, client, settings)


@pytest.fixture
def client(context: Context) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: context.settings
    with TestClient(app) as test_client:
        app.state.http = context.http
        yield test_client
    app.dependency_overrides.clear()


def as_user(name: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {name}"}


def create(client: TestClient, parcel: str = SANOK, user: str = "anna") -> str:
    response = client.post("/reports", json={"parcel_id": parcel}, headers=as_user(user))
    assert response.status_code == 201, response.text
    report_id: str = response.json()["id"]
    return report_id


def read(client: TestClient, report_id: str, user: str = "anna") -> dict[str, Any]:
    body: dict[str, Any] = client.get(f"/reports/{report_id}", headers=as_user(user)).json()
    return body


def run_next(context: Context) -> None:
    job = jobs.claim(context.engine)
    assert job is not None
    asyncio.run(process(context, job))


def timeout() -> httpx2.Response:
    raise httpx2.ConnectTimeout("timeout")


def test_report_is_created_processed_and_listed(client: TestClient, context: Context) -> None:
    report_id = create(client)
    queued = read(client, report_id)
    assert queued["status"] == "queued"
    assert queued["steps"] == [{"name": name, "status": "pending"} for name in STEPS]

    run_next(context)

    done = read(client, report_id)
    assert done["status"] == "done"
    statuses = {step["name"]: step["status"] for step in done["steps"]}
    assert statuses == dict.fromkeys(STEPS, "done") | {
        "utilities": "unavailable",
        "bdot": "no_coverage",
        "osm": "no_coverage",
    }
    assert {risk["id"] for risk in done["result"]["assessment"]} == {
        "flood", "nature", "landslide", "road", "lines", "slope", "utilities"
    }  # fmt: skip
    assert done["result"]["parcel"]["area_m2"] == 112.5
    [saved] = client.get("/saved-parcels", headers=as_user("anna")).json()
    assert saved["parcel"]["number"] == "1473"
    assert [report["id"] for report in saved["reports"]] == [report_id]
    assert jobs.claim(context.engine) is None


def test_other_user_cannot_see_or_change_anything(client: TestClient, context: Context) -> None:
    report_id = create(client)
    run_next(context)
    [saved] = client.get("/saved-parcels", headers=as_user("anna")).json()

    olga = as_user("olga")
    responses = [
        client.get(f"/reports/{report_id}", headers=olga),
        client.get(f"/reports/{report_id}/events", headers=olga),
        client.post(f"/reports/{report_id}/retry", headers=olga),
        client.delete(f"/reports/{report_id}", headers=olga),
        client.delete(f"/saved-parcels/{saved['id']}", headers=olga),
    ]

    assert [response.status_code for response in responses] == [404] * 5
    # Cudzy raport nie różni się od nieistniejącego.
    missing = client.get(f"/reports/{UUID(int=9)}", headers=olga)
    assert responses[0].json() == missing.json()
    assert client.get("/saved-parcels", headers=olga).json() == []
    assert read(client, report_id)["status"] == "done"


def test_database_itself_isolates_users(client: TestClient, context: Context) -> None:
    create(client)
    tables = ("parcels", "reports", "report_steps", "jobs", "report_usage")

    for user_id, expected in ((ANNA, 1), (OLGA, 0)):
        with user_transaction(context.engine, user_id) as connection:
            counts = [
                connection.execute(text(f"SELECT count(*) FROM app.{table}")).scalar_one()  # noqa: S608
                for table in tables
            ]
        assert counts == [
            expected * (len(STEPS) if table == "report_steps" else 1) for table in tables
        ]

    with context.engine.begin() as connection:
        connection.execute(text("SET LOCAL ROLE geoai_app"))
        assert connection.execute(text("SELECT count(*) FROM app.reports")).scalar_one() == 0

    with (
        pytest.raises(Exception, match="row-level security"),
        user_transaction(context.engine, OLGA) as connection,
    ):
        connection.execute(
            text("INSERT INTO app.parcels (user_id, parcel_id) VALUES (:user, 'x')"),
            {"user": ANNA},
        )


@pytest.mark.parametrize("path", ["/account", "/saved-parcels", f"/reports/{UUID(int=9)}"])
def test_login_is_required(client: TestClient, services: Services, path: str) -> None:
    assert client.get(path).status_code == 401
    assert client.get(path, headers=as_user("obcy")).status_code == 401
    # Awaria serwera logowania to nie wylogowanie.
    services.auth_status = 500
    assert client.get(path, headers=as_user("anna")).status_code == 503


def test_double_click_returns_the_same_report(client: TestClient) -> None:
    report_id = create(client)

    again = client.post("/reports", json={"parcel_id": SANOK}, headers=as_user("anna"))

    assert (again.status_code, again.json()["id"]) == (200, report_id)
    # Inna osoba może w tym czasie sprawdzać tę samą działkę.
    assert create(client, user="olga") != report_id


def test_new_report_after_finished_one_gets_next_version(
    client: TestClient, context: Context
) -> None:
    create(client)
    run_next(context)

    assert read(client, create(client))["version"] == 2


def test_limit_counts_deleted_reports_but_not_failed_ones(
    client: TestClient, context: Context, services: Services
) -> None:
    services.uldk = lambda: recording("uldk_not_found.txt")
    failed = create(client)
    run_next(context)
    assert read(client, failed)["error"] == "parcel_not_found"
    services.uldk = lambda: recording("uldk_sanok.txt")

    for _ in range(LIMIT):
        report_id = create(client)
        run_next(context)
        client.delete(f"/reports/{report_id}", headers=as_user("anna"))

    refused = client.post("/reports", json={"parcel_id": SANOK}, headers=as_user("anna"))
    assert (refused.status_code, refused.json()["detail"]) == (429, "report_limit")
    retried = client.post(f"/reports/{failed}/retry", headers=as_user("anna"))
    assert retried.status_code == 429
    account = client.get("/account", headers=as_user("anna")).json()
    assert account == {
        "email": "anna@example.test",
        "reports_used": LIMIT,
        "reports_limit": LIMIT,
    }


def test_source_failure_is_retried_then_reported_without_using_limit(
    client: TestClient, context: Context, services: Services
) -> None:
    services.uldk = timeout
    report_id = create(client)

    for _ in range(jobs.MAX_ATTEMPTS):
        assert read(client, report_id)["status"] in ("queued", "running")
        run_next(context)

    failed = read(client, report_id)
    assert (failed["status"], failed["error"]) == ("failed", "source_unavailable")
    assert failed["steps"][0]["status"] == "unavailable"
    assert client.get("/account", headers=as_user("anna")).json()["reports_used"] == 0

    services.uldk = lambda: recording("uldk_sanok.txt")
    assert client.post(f"/reports/{report_id}/retry", headers=as_user("anna")).status_code == 202
    run_next(context)
    assert read(client, report_id)["status"] == "done"
    assert client.post(f"/reports/{report_id}/retry", headers=as_user("anna")).status_code == 409


def expire_lease(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("UPDATE app.jobs SET locked_until = now() - interval '1 second'"))


def test_job_survives_killed_worker(client: TestClient, context: Context) -> None:
    report_id = create(client)
    killed = jobs.claim(context.engine)
    assert killed is not None
    # Dopóki trwa dzierżawa, nikt inny nie bierze zadania.
    assert jobs.claim(context.engine) is None

    expire_lease(context.engine)
    run_next(context)
    assert read(client, report_id)["status"] == "done"

    # Pierwszy worker ożył, ale nie może już nic zapisać.
    with pytest.raises(jobs.LeaseLost):
        jobs.fail(context.engine, killed, "internal")
    assert read(client, report_id)["status"] == "done"


def test_finished_step_is_not_repeated(
    client: TestClient,
    context: Context,
    services: Services,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    report_id = create(client)
    killed = jobs.claim(context.engine)
    assert killed is not None

    def die(*_: object) -> None:
        raise jobs.LeaseLost

    with monkeypatch.context() as patch, pytest.raises(jobs.LeaseLost):
        patch.setattr(jobs, "complete", die)
        asyncio.run(process(context, killed))
    expire_lease(context.engine)
    run_next(context)

    assert read(client, report_id)["status"] == "done"
    assert services.uldk_requests == 1


def test_failed_sources_become_unknown_and_do_not_stop_the_report(
    client: TestClient, context: Context, services: Services
) -> None:
    services.down = {"sdi.gdos.gov.pl", "wody.isok.gov.pl"}
    report_id = create(client)
    run_next(context)

    report = read(client, report_id)

    assert report["status"] == "done"
    statuses = {step["name"]: step["status"] for step in report["steps"]}
    assert (statuses["nature"], statuses["flood"]) == ("unavailable", "unavailable")
    ratings = {risk["id"]: risk["rating"] for risk in report["result"]["assessment"]}
    assert (ratings["nature"], ratings["flood"]) == ("unknown", "unknown")
    assert ratings["slope"] == "green"


def test_error_in_our_code_is_unknown_too(
    client: TestClient, context: Context, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def broken(*_: object) -> Any:
        raise ZeroDivisionError

    monkeypatch.setitem(SOURCES, "terrain", broken)
    report_id = create(client)
    run_next(context)

    ratings = {r["id"]: r["rating"] for r in read(client, report_id)["result"]["assessment"]}
    assert ratings["slope"] == "unknown"


def test_resumed_report_keeps_answers_collected_before_the_crash(
    client: TestClient, context: Context, services: Services, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def lost(*_: object) -> Any:
        # Inne źródła zdążą odpowiedzieć, zanim worker straci zadanie.
        await asyncio.sleep(1)
        raise jobs.LeaseLost

    services.uldk = lambda: recording("uldk_zagorz.txt")
    report_id = create(client, ZAGORZ)
    with monkeypatch.context() as patch, pytest.raises(jobs.LeaseLost):
        patch.setitem(SOURCES, "terrain", lost)
        run_next(context)
    expire_lease(context.engine)
    # Po wznowieniu te źródła milczą, więc wynik może pochodzić tylko z pierwszej próby.
    services.down = {"sdi.gdos.gov.pl", "wody.isok.gov.pl"}
    run_next(context)

    ratings = {r["id"]: r["rating"] for r in read(client, report_id)["result"]["assessment"]}
    assert (ratings["nature"], ratings["flood"]) == ("green", "yellow")


def test_stopped_worker_gives_the_job_back(
    client: TestClient, context: Context, services: Services
) -> None:
    report_id = create(client)

    async def stop_during_step() -> None:
        reached = asyncio.Event()

        async def hang(_: httpx2.Request) -> httpx2.Response:
            reached.set()
            await asyncio.sleep(60)
            raise AssertionError

        blocked = httpx2.AsyncClient(transport=httpx2.MockTransport(hang))
        worker = asyncio.create_task(work(Context(context.engine, blocked, context.settings)))
        await asyncio.wait_for(reached.wait(), 5)
        worker.cancel()
        with pytest.raises(asyncio.CancelledError):
            await worker

    asyncio.run(stop_during_step())

    # Następny worker rusza od razu, a przerwana próba się nie liczy.
    job = jobs.claim(context.engine)
    assert job is not None
    assert job.attempts == 1
    asyncio.run(process(context, job))
    assert read(client, report_id)["status"] == "done"


def test_job_that_keeps_killing_workers_is_abandoned(client: TestClient, context: Context) -> None:
    report_id = create(client)
    for _ in range(jobs.MAX_ATTEMPTS):
        assert jobs.claim(context.engine) is not None
        expire_lease(context.engine)

    run_next(context)

    assert read(client, report_id)["error"] == "internal"


def test_deleting_report_during_work_stops_it(client: TestClient, context: Context) -> None:
    report_id = create(client)
    job = jobs.claim(context.engine)
    assert job is not None
    assert client.delete(f"/reports/{report_id}", headers=as_user("anna")).status_code == 204

    with pytest.raises(jobs.LeaseLost):
        asyncio.run(process(context, job))


def test_events_send_state_until_report_ends(
    client: TestClient, context: Context, monkeypatch: pytest.MonkeyPatch
) -> None:
    report_id = create(client)
    load = reports._load
    calls = 0

    def load_and_work(*args: Any) -> reports.Report | None:
        nonlocal calls
        calls += 1
        if calls == 3:
            run_next(context)
        return load(*args)

    monkeypatch.setattr(reports, "_load", load_and_work)
    response = client.get(f"/reports/{report_id}/events", headers=as_user("anna"))

    assert response.headers["content-type"].startswith("text/event-stream")
    events = [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]
    assert [event["status"] for event in events] == ["queued", "done"]


def test_account_deletion_requires_password_and_removes_everything(
    client: TestClient, context: Context
) -> None:
    with context.engine.begin() as connection:
        connection.execute(
            text("INSERT INTO auth.users (id) VALUES (:anna), (:olga)"),
            {"anna": ANNA, "olga": OLGA},
        )
    create(client)
    create(client, ZAGORZ, user="olga")
    url, anna = "/account/delete", as_user("anna")

    assert client.post(url, json={"password": "zle"}, headers=anna).status_code == 403
    assert len(client.get("/saved-parcels", headers=anna).json()) == 1
    assert client.post(url, json={"password": PASSWORD}, headers=anna).status_code == 204

    with context.engine.connect() as connection:
        for table in ("parcels", "reports", "report_steps", "jobs", "report_usage"):
            owners = connection.scalars(text(f"SELECT user_id FROM app.{table}")).all()  # noqa: S608
            assert set(owners) == {OLGA}
        assert connection.scalars(text("SELECT id FROM auth.users")).all() == [OLGA]
