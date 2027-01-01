"""Każde źródło: wynik, pusto z pokryciem, brak pokrycia, wyjątek z HTTP 200, timeout."""

import asyncio
import io
import json
import zipfile
from collections.abc import Awaitable, Callable
from datetime import date
from typing import Any

import httpx2
import png
import pytest
from conftest import recording
from shapely.geometry import Polygon, box, shape
from sqlalchemy import Engine

from geoai.gis import ParcelGeometry
from geoai.sources import bdot, gdos, http, isok, kiut, nmt, osm, sopo
from geoai.sources.base import SourceResult
from geoai.sources.http import SourceError
from geoai.sources.uldk import parse_geometry, parse_rows


class Answer:
    """Wynik z danymi, o które testy pytają bez powtarzania „is not None”."""

    def __init__(self, result: SourceResult[Any]) -> None:
        self.state = result.state
        self.data_date = result.data_date
        self.data: Any = result.data


type Query = Callable[[httpx2.AsyncClient, str, ParcelGeometry], Awaitable[SourceResult[Any]]]
type Reply = Callable[[httpx2.Request], httpx2.Response]


@pytest.fixture(autouse=True)
def no_delay(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(http, "RETRY_DELAY_S", 0)


def parcel(name: str) -> ParcelGeometry:
    [row] = parse_rows(recording(f"uldk_{name}.txt").decode(), 7)
    return parse_geometry(row[-1])


def ask(query: Query, geometry: ParcelGeometry, reply: Reply) -> Answer:
    async def run() -> Answer:
        async with httpx2.AsyncClient(transport=httpx2.MockTransport(reply)) as client:
            return Answer(await query(client, "http://source.test/", geometry))

    return asyncio.run(run())


def always(content: bytes) -> Reply:
    return lambda _: httpx2.Response(200, content=content)


def timeout(_: httpx2.Request) -> httpx2.Response:
    raise httpx2.ReadTimeout("timeout")


def isok_reply(area: str, nearby: str = "sanok") -> Reply:
    def reply(request: httpx2.Request) -> httpx2.Response:
        plain = "plain" in request.url.params["info_format"]
        name = f"isok_{nearby}_nearby.txt" if plain else f"isok_{area}.json"
        return httpx2.Response(200, content=recording(name))

    return reply


QUERIES: dict[str, tuple[Query, bytes]] = {
    "gdos": (gdos.nature, recording("gdos_error.xml")),
    "isok": (isok.flood, recording("isok_error.xml")),
    "sopo": (sopo.landslides, recording("sopo_error.json")),
    "nmt": (nmt.terrain, b"<html>Service Unavailable</html>"),
    "kiut": (kiut.utilities, recording("kiut_error.xml")),
    "osm": (osm.surroundings, b'{"elements": [], "remark": "runtime error: Query timed out"}'),
}


@pytest.mark.parametrize("name", QUERIES)
def test_error_sent_with_http_200_is_not_an_empty_result(name: str) -> None:
    query, error = QUERIES[name]
    with pytest.raises(SourceError):
        ask(query, parcel("zagorz"), always(error))


@pytest.mark.parametrize("name", QUERIES)
def test_timeout_is_an_error(name: str) -> None:
    with pytest.raises(SourceError):
        ask(QUERIES[name][0], parcel("zagorz"), timeout)


def test_gdos_separates_park_from_its_buffer_zone() -> None:
    def reply(request: httpx2.Request) -> httpx2.Response:
        layer = request.url.params["typeNames"].removeprefix("GDOS:")
        try:
            return httpx2.Response(200, content=recording(f"gdos_wolosate_{layer}.json"))
        except FileNotFoundError:
            return httpx2.Response(200, content=recording("gdos_empty.json"))

    features = json.loads(recording("gdos_wolosate_ParkiNarodowe.json"))["features"]
    shapes = {item["properties"]["nazwa"]: shape(item["geometry"]) for item in features}
    park, zone = (
        shapes["Bieszczadzki Park Narodowy"],
        shapes["Bieszczadzki Park Narodowy - otulina"],
    )
    border = park.boundary.intersection(zone.buffer(1))
    # Ta działka zahacza i o park, i o otulinę.
    site = border.representative_point().buffer(50)

    result = ask(gdos.nature, site, reply)

    assert result.state == "ok"
    parks = {area.name: area for area in result.data.areas if area.kind == "national_park"}
    assert parks["Bieszczadzki Park Narodowy"].buffer_zone is False
    assert parks["Bieszczadzki Park Narodowy - otulina"].buffer_zone is True


def test_gdos_empty_layers_confirm_absence() -> None:
    result = ask(gdos.nature, parcel("sanok"), always(recording("gdos_empty.json")))
    assert result.state == "empty_covered"


def test_gdos_one_failed_layer_invalidates_the_answer() -> None:
    def reply(request: httpx2.Request) -> httpx2.Response:
        failed = request.url.params["typeNames"] == "GDOS:Rezerwaty"
        return httpx2.Response(
            200, content=recording(f"gdos_{'error.xml' if failed else 'empty.json'}")
        )

    with pytest.raises(SourceError):
        ask(gdos.nature, parcel("sanok"), reply)


def test_isok_measures_exact_share_of_parcel() -> None:
    result = ask(isok.flood, parcel("zagorz"), isok_reply("zagorz"))

    assert result.state == "ok"
    [zone] = result.data.zones
    assert zone.return_period == 500
    assert zone.share == pytest.approx(0.479, abs=0.001)
    assert (result.data_date, result.data.valid_to) == ("2022-09-06", "2025-12-21")


def test_isok_outside_zones_depends_on_coverage() -> None:
    covered = ask(isok.flood, parcel("sanok"), isok_reply("sanok"))
    unmapped = ask(isok.flood, parcel("warszawa"), isok_reply("warszawa", "warszawa"))

    assert (covered.state, covered.data.zones) == ("empty_covered", [])
    assert unmapped.state == "no_coverage"


@pytest.mark.parametrize("size", [10, 400, 1500])
def test_isok_never_asks_in_a_scale_that_hides_zones(size: int) -> None:
    requests = []

    def reply(request: httpx2.Request) -> httpx2.Response:
        requests.append(request.url.params)
        return isok_reply("warszawa", "warszawa")(request)

    ask(isok.flood, box(600_000, 300_000, 600_000 + size, 300_000 + size), reply)

    assert len(requests) == 2
    for params in requests:
        south, _, north, _ = map(float, params["bbox"].split(","))
        assert (north - south) / int(params["height"]) <= 5
        # „buffer” musi sięgać od środka do krawędzi.
        assert int(params["buffer"]) * 2 == int(params["height"])


def test_isok_refuses_parcel_too_big_for_one_query() -> None:
    with pytest.raises(SourceError):
        ask(isok.flood, box(600_000, 300_000, 603_000, 303_000), isok_reply("warszawa"))


def test_sopo_lists_nearby_and_never_confirms_absence() -> None:
    found = ask(sopo.landslides, parcel("sanok"), always(recording("sopo_sanok.json")))
    empty = ask(sopo.landslides, parcel("zagorz"), always(recording("sopo_zagorz.json")))

    assert found.state == "ok"
    assert {item.kind for item in found.data.nearby} == {"landslide", "threatened"}
    assert empty.state == "no_coverage"


def plane(slope: float) -> Reply:
    """Teren opadający na wschód o podany procent."""

    def reply(request: httpx2.Request) -> httpx2.Response:
        points = [point.split(" ") for point in request.url.params["list"].split(",")]
        west = min(float(east) for _, east in points)
        return httpx2.Response(
            200,
            text=",".join(
                f"{north} {east} {300 - (float(east) - west) * slope / 100}"
                for north, east in points
            ),
        )

    return reply


@pytest.mark.parametrize(
    "geometry",
    [
        box(0, 0, 30, 30),
        box(0, 0, 4, 200),
        Polygon([(0, 0), (150, 150), (153, 150), (3, 0)]),
        box(0, 0, 900, 700),
    ],
)
def test_nmt_slope_of_known_plane(geometry: Polygon) -> None:
    result = ask(nmt.terrain, geometry, plane(12))

    assert result.data.mean_slope == pytest.approx(12, abs=0.1)
    assert result.data.steep_slope == pytest.approx(12, abs=0.1)


def test_nmt_missing_point_means_no_coverage() -> None:
    # Usługa przypisała tu wysokość z Zagórza punktowi, który leży poza zasięgiem.
    assert nmt.parse_heights(recording("nmt_outside.txt").decode(), 2) == [303.1, 0.0]

    def reply(request: httpx2.Request) -> httpx2.Response:
        points = request.url.params["list"].split(",")
        heights = [300.0] * (len(points) - 1) + [0.0]
        pairs = zip(points, heights, strict=True)
        return httpx2.Response(200, text=",".join(f"{p} {h}" for p, h in pairs))

    assert ask(nmt.terrain, parcel("zagorz"), reply).state == "no_coverage"


def test_nmt_reads_recorded_heights() -> None:
    result = ask(nmt.terrain, parcel("zagorz"), always(recording("nmt_zagorz.txt")))
    assert result.data.highest_m - result.data.lowest_m == pytest.approx(2.6, abs=0.3)


def kiut_reply(failed: str = "") -> Reply:
    files = {
        "przewod_wodociagowy": "siec_wodociagowa",
        "przewod_kanalizacyjny": "siec_kanalizacyjna",
        "przewod_elektroenergetyczny": "siec_elektroenergetyczna",
        "przewod_gazowy": "siec_gazowa",
    }

    def reply(request: httpx2.Request) -> httpx2.Response:
        layer = request.url.params["layers"]
        if layer == failed:
            raise httpx2.ConnectTimeout("timeout")
        return httpx2.Response(200, content=recording(f"kiut_warszawa_{files[layer]}.png"))

    return reply


def test_kiut_finds_drawn_networks_and_names_failed_ones() -> None:
    complete = ask(kiut.utilities, parcel("warszawa"), kiut_reply())
    partial = ask(kiut.utilities, parcel("warszawa"), kiut_reply(failed="przewod_gazowy"))

    assert complete.data.found == ["water", "sewage", "power", "gas"]
    assert (partial.data.found, partial.data.failed) == (["water", "sewage", "power"], ["gas"])


def test_kiut_blank_picture_confirms_nothing() -> None:

    def reply(request: httpx2.Request) -> httpx2.Response:
        size = int(request.url.params["width"])
        file = io.BytesIO()
        row = bytes((255, 255, 255, 0)) * size
        png.Writer(size, size, greyscale=False, alpha=True).write(file, [row] * size)
        return httpx2.Response(200, content=file.getvalue())

    assert ask(kiut.utilities, parcel("zagorz"), reply).state == "no_coverage"


def test_kiut_rejects_truncated_or_wrong_size_picture() -> None:
    picture = recording("kiut_warszawa_siec_gazowa.png")
    for content, size in ((picture[:5000], 707), (picture, 700)):
        with pytest.raises(SourceError):
            kiut.read_png(content, size)


def test_osm_finds_roads_and_skips_paths() -> None:
    result = ask(osm.surroundings, parcel("zagorz"), always(recording("osm_zagorz.json")))

    assert result.state == "ok"
    assert result.data.of("road")
    empty = ask(osm.surroundings, parcel("zagorz"), always(b'{"elements": []}'))
    assert empty.state == "no_coverage"


def gml(class_name: str, attributes: str = "", positions: str = "", crs: str = "EPSG:2180") -> str:
    member = (
        f'<gml:featureMember><ot:{class_name} gml:id="a">{attributes}<ot:geometria>'
        f'<gml:Curve srsName="{crs}"><gml:segments><gml:LineStringSegment><gml:posList>'
        f"{positions}</gml:posList></gml:LineStringSegment></gml:segments></gml:Curve>"
        f"</ot:geometria></ot:{class_name}></gml:featureMember>"
    )
    return (
        '<gml:FeatureCollection xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:ot="urn:ot">'
        f"{member if positions else ''}</gml:FeatureCollection>"
    )


def package(**files: str) -> io.BytesIO:
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        for name in bdot.CLASSES:
            archive.writestr(f"P/BDOT10k/P__{name}.xml", files.get(name, gml(name)))
    return file


ROAD = gml(
    "OT_SKDR_L",
    "<ot:kategoriaZarzadzania>gminna</ot:kategoriaZarzadzania><ot:numerDrogi>117R</ot:numerDrogi>",
    "0 -10 100 -10",
)


@pytest.mark.integration
def test_bdot_import_replaces_county_and_finds_neighbours(migrated: Engine) -> None:
    site = box(0, 0, 50, 50)
    assert bdot.surroundings(migrated, "1817", site).state == "no_coverage"

    for _ in range(2):
        assert (
            bdot.import_package(migrated, "1817", package(OT_SKDR_L=ROAD), date(2026, 10, 2)) == 1
        )

    result = bdot.surroundings(migrated, "181707_4.0003.278/2", site)
    assert (result.state, result.data_date) == ("ok", "2026-10-02")
    assert result.data is not None
    [road] = result.data.features
    assert (road.label, road.distance_m) == ("droga gminna 117R", 10)
    assert bdot.surroundings(migrated, "1817", box(0, 500, 50, 550)).state == "empty_covered"
    assert bdot.surroundings(migrated, "1863", site).state == "no_coverage"


@pytest.mark.integration
@pytest.mark.parametrize(
    "broken", [gml("OT_SKDR_L", "", "0 0 1 1", "EPSG:2178"), gml("OT_SKDR_L", "", "0 0 1")]
)
def test_bdot_broken_package_keeps_previous_import(migrated: Engine, broken: str) -> None:
    bdot.import_package(migrated, "1817", package(OT_SKDR_L=ROAD), date(2026, 10, 2))

    with pytest.raises(SourceError):
        bdot.import_package(migrated, "1817", package(OT_SKDR_L=broken), date(2027, 1, 1))

    assert bdot.surroundings(migrated, "1817", box(0, 0, 50, 50)).data_date == "2026-10-02"
