from itertools import product
from typing import Any

import pytest

from geoai.rules import Evidence, Rating, Risk, assess
from geoai.sources.base import SourceResult, State
from geoai.sources.gdos import Area, NatureFacts
from geoai.sources.isok import FloodFacts, Zone
from geoai.sources.kiut import UtilityFacts
from geoai.sources.nmt import TerrainFacts
from geoai.sources.sopo import Landslide, LandslideFacts
from geoai.sources.topo import Feature, TopoFacts

FLAT = TerrainFacts(mean_slope=2, steep_slope=4, lowest_m=300, highest_m=301)
NOTHING = TopoFacts(features=[])
SAFE: dict[str, SourceResult[Any]] = {
    "nature": SourceResult(state="empty_covered", data=NatureFacts(areas=[])),
    "flood": SourceResult(
        state="empty_covered", data=FloodFacts(zones=[], mapped_nearby=True, valid_to=None)
    ),
    "landslide": SourceResult(state="no_coverage", data=LandslideFacts(nearby=[])),
    "terrain": SourceResult(state="ok", data=FLAT),
    "utilities": SourceResult(state="no_coverage", data=UtilityFacts(found=[], failed=[])),
    "bdot": SourceResult(state="empty_covered", data=NOTHING),
    "osm": SourceResult(state="no_coverage", data=NOTHING),
}


def rate(**changes: SourceResult[Any]) -> dict[str, Risk]:
    return {risk.id: risk for risk in assess(Evidence(**{**SAFE, **changes}))}


def ratings(**changes: SourceResult[Any]) -> dict[str, Rating]:
    return {name: risk.rating for name, risk in rate(**changes).items()}


def ok(data: Any) -> SourceResult[Any]:
    return SourceResult(state="ok", data=data)


def test_only_confirmed_coverage_gives_green() -> None:
    assert ratings() == {
        "nature": "green",
        "flood": "green",
        "slope": "green",
        "landslide": "unknown",
        "utilities": "unknown",
        "lines": "unknown",
        # Brak drogi na pełnej mapie jest ustaleniem, a nie brakiem wiedzy.
        "road": "yellow",
    }


@pytest.mark.parametrize(("source", "state"), list(product(SAFE, ("error", "no_coverage"))))
def test_failure_or_missing_coverage_never_gives_green(source: str, state: State) -> None:
    for data in (None, SAFE[source].data):
        result = ratings(**{source: SourceResult(state=state, data=data)})
        affected = {
            "nature": ["nature"],
            "flood": ["flood"],
            "terrain": ["slope"],
            "bdot": ["flood", "road", "lines"],
        }.get(source, [])
        assert all(result[risk] == "unknown" for risk in affected)


def test_everything_down_is_all_unknown() -> None:
    down: dict[str, SourceResult[Any]] = {name: SourceResult(state="error") for name in SAFE}
    assert set(ratings(**down).values()) == {"unknown"}


@pytest.mark.parametrize(
    ("kind", "buffer_zone", "share", "expected"),
    [
        ("national_park", False, 1, "red"),
        ("reserve", False, 0.01, "red"),
        ("national_park", True, 1, "yellow"),
        ("reserve", False, 0, "yellow"),
        ("natura_birds", False, 1, "yellow"),
        ("monument", False, 0, "yellow"),
    ],
)
def test_nature(kind: Any, buffer_zone: bool, share: float, expected: Rating) -> None:
    area = Area(kind=kind, name="X", buffer_zone=buffer_zone, share=share, distance_m=0)
    assert ratings(nature=ok(NatureFacts(areas=[area])))["nature"] == expected


@pytest.mark.parametrize(
    ("period", "failure", "share", "expected"),
    [
        (10, False, 0.1, "red"),
        (100, False, 0.1, "red"),
        (None, False, 0.1, "red"),
        (500, False, 1, "yellow"),
        (100, True, 1, "yellow"),
        (10, False, 0, "yellow"),
    ],
)
def test_flood_zones(period: int | None, failure: bool, share: float, expected: Rating) -> None:
    zone = Zone(
        scenario="Q", return_period=period, embankment_failure=failure, share=share, distance_m=0
    )
    facts = FloodFacts(zones=[zone], mapped_nearby=True, valid_to=None)
    assert ratings(flood=ok(facts))["flood"] == expected


def topo(kind: Any, label: str = "X") -> SourceResult[TopoFacts]:
    return ok(TopoFacts(features=[Feature(kind=kind, label=label, distance_m=5)]))


def test_unmapped_stream_blocks_green_flood_rating() -> None:
    assert ratings(bdot=topo("water"))["flood"] == "yellow"
    assert ratings(osm=topo("water"))["flood"] == "yellow"


def test_expired_flood_maps_are_disclosed() -> None:
    facts = FloodFacts(zones=[], mapped_nearby=True, valid_to="2020-12-21")
    risk = rate(flood=SourceResult(state="empty_covered", data=facts))["flood"]
    assert "2020-12-21" in risk.uncertainty


def test_map_objects_are_at_most_yellow() -> None:
    result = ratings(
        bdot=ok(
            TopoFacts(
                features=[Feature(kind=kind, label="X", distance_m=0) for kind in ("road", "power")]
            )
        ),
        landslide=ok(
            LandslideFacts(nearby=[Landslide(kind="landslide", number="1", activity=None)])
        ),
        utilities=ok(UtilityFacts(found=["water"], failed=["gas"])),
    )
    assert {result[name] for name in ("road", "lines", "landslide", "utilities")} == {"yellow"}


@pytest.mark.parametrize(("mean", "steep"), [(11, 12), (5, 16)])
def test_steep_ground_is_yellow(mean: float, steep: float) -> None:
    facts = TerrainFacts(mean_slope=mean, steep_slope=steep, lowest_m=0, highest_m=9)
    assert ratings(terrain=ok(facts))["slope"] == "yellow"


def test_risks_are_sorted_and_always_name_source_and_uncertainty() -> None:
    risks = assess(Evidence(**{**SAFE, "nature": SourceResult(state="error")}))

    severity = ["red", "yellow", "unknown", "green"]
    assert [r.rating for r in risks] == sorted((r.rating for r in risks), key=severity.index)
    assert all(risk.sources and risk.uncertainty and risk.summary for risk in risks)
    assert all(risk.next_step for risk in risks if risk.rating != "green")
    assert not any("można budować" in risk.summary for risk in risks)
