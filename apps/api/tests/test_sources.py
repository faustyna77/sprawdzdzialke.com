from pathlib import Path

import pytest

from geoai.sources.http import SourceError
from geoai.sources.uldk import SUMMARY_FIELDS, is_parcel_id, parse_geometry, parse_rows
from geoai.sources.uug import parse_places

RECORDINGS = Path(__file__).parent / "recordings"


def recording(name: str) -> str:
    return (RECORDINGS / name).read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("name", "teryt", "area"),
    [("sanok", "181701_1", 112.5), ("zagorz", "181707_4", 1000.7), ("rzeszow", "186301_1", 2976.5)],
)
def test_uldk_reads_pilot_parcels(name: str, teryt: str, area: float) -> None:
    [row] = parse_rows(recording(f"uldk_{name}.txt"), 7)

    assert row[0].startswith(teryt)
    assert parse_geometry(row[-1]).area == pytest.approx(area, abs=0.1)


def test_uldk_lists_every_parcel_with_the_same_name() -> None:
    assert len(parse_rows(recording("uldk_many.txt"), len(SUMMARY_FIELDS))) == 70


def test_uldk_confirmed_absence_is_empty() -> None:
    assert parse_rows(recording("uldk_not_found.txt"), 7) == []


@pytest.mark.parametrize(
    "body",
    [
        "",
        recording("uldk_bad_request.txt"),
        "<html>Service Unavailable</html>",
        "-1 błąd połączenia z bazą",
        "0",
        "0\n181701_1.0001.1473|podkarpackie",
    ],
)
def test_uldk_error_with_http_200_is_not_absence(body: str) -> None:
    with pytest.raises(SourceError):
        parse_rows(body, 7)


@pytest.mark.parametrize(
    "ewkt",
    [
        "",
        "SRID=4326;POLYGON((0 0,1 0,1 1,0 0))",
        "SRID=2180;POLYGON((",
        "SRID=2180;POINT(1 1)",
        "SRID=2180;POLYGON EMPTY",
    ],
)
def test_uldk_rejects_unusable_geometry(ewkt: str) -> None:
    with pytest.raises(SourceError):
        parse_geometry(ewkt)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("181701_1.0001.1473", True),
        ("181707_4.0003.278/2", True),
        ("141201_1.0001.AR_5.12/3", True),
        ("Zagórz 278/2", False),
        ("181701_1.0001", False),
    ],
)
def test_parcel_id_format(text: str, expected: bool) -> None:
    assert is_parcel_id(text) is expected


def test_uug_reads_each_kind() -> None:
    [address] = parse_places(recording("uug_address.json"))
    [street] = parse_places(recording("uug_street.json"))
    cities = parse_places(recording("uug_city.json"))

    assert (address.kind, address.label) == (
        "address",
        "Rynek 1, 38-500 Sanok, gm. Sanok, pow. sanocki",
    )
    assert (address.x, address.y) == (731786.19, 193137.54)
    assert street.kind == "street"
    # Dwie miejscowości o tej samej nazwie rozróżnia powiat.
    assert [city.kind for city in cities] == ["city", "city"]
    assert len({city.label for city in cities}) == 2


def test_uug_address_without_street_names_the_village() -> None:
    [place] = parse_places(
        '{"type":"address","results":{"1":{"city":"Nowosielce","street":null,"number":"12",'
        '"code":"37-200","jednostka":"{Polska,podkarpackie,przeworski,Przeworsk}","x":"1","y":"2"}}}'
    )

    assert place.label == "Nowosielce 12, 37-200 Nowosielce, gm. Przeworsk, pow. przeworski"


def test_uug_confirmed_absence_is_empty() -> None:
    assert parse_places(recording("uug_none.json")) == []


def test_uug_error_with_http_200_is_not_absence() -> None:
    with pytest.raises(SourceError):
        parse_places(recording("uug_error.txt"))
