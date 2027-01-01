"""Reguły ocen ryzyka. Czysty kod: te same fakty zawsze dają tę samą ocenę.

GREEN wymaga potwierdzonego pokrycia. Awaria albo brak pokrycia to UNKNOWN.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from pydantic import BaseModel

from geoai.sources import bdot, gdos, isok, kiut, nmt, osm, sopo
from geoai.sources.base import Source, SourceResult, State
from geoai.sources.gdos import Area, NatureFacts
from geoai.sources.isok import FloodFacts, Zone
from geoai.sources.kiut import UtilityFacts
from geoai.sources.nmt import TerrainFacts
from geoai.sources.sopo import LandslideFacts
from geoai.sources.topo import NEARBY_M, Feature, Kind, TopoFacts

Rating = Literal["green", "yellow", "red", "unknown"]
RiskId = Literal["nature", "flood", "landslide", "slope", "road", "utilities", "lines"]

# Progi robocze, do zatwierdzenia przez projektanta lub geotechnika.
GENTLE_MEAN_SLOPE = 10.0
GENTLE_STEEP_SLOPE = 15.0

NO_ANSWER = "Nie wiemy. Nie udało się sprawdzić źródła, więc nie zakładamy, że zagrożenia nie ma."


class SourceRef(BaseModel):
    name: str
    url: str
    licence: str
    state: State
    fetched_at: datetime
    data_date: str | None


class Risk(BaseModel):
    id: RiskId
    title: str
    rating: Rating
    summary: str
    details: list[str] = []
    uncertainty: str
    next_step: str | None
    sources: list[SourceRef]


@dataclass(frozen=True)
class Evidence:
    nature: SourceResult[NatureFacts]
    flood: SourceResult[FloodFacts]
    landslide: SourceResult[LandslideFacts]
    terrain: SourceResult[TerrainFacts]
    utilities: SourceResult[UtilityFacts]
    bdot: SourceResult[TopoFacts]
    osm: SourceResult[TopoFacts]


def _ref[T: BaseModel](source: Source, result: SourceResult[T]) -> SourceRef:
    return SourceRef(
        name=source.name,
        url=source.url,
        licence=source.licence,
        state=result.state,
        fetched_at=result.fetched_at,
        data_date=result.data_date,
    )


def _percent(share: float) -> str:
    return "mniej niż 1%" if share < 0.01 else f"{share * 100:.0f}%"


def _metres(distance: float) -> str:
    return "na działce lub na jej granicy" if distance < 1 else f"ok. {distance:.0f} m od granicy"


NATURE_NAMES: dict[gdos.Kind, str] = {
    "national_park": "park narodowy",
    "reserve": "rezerwat przyrody",
    "landscape_park": "park krajobrazowy",
    "protected_landscape": "obszar chronionego krajobrazu",
    "natura_birds": "Natura 2000, ochrona ptaków",
    "natura_habitats": "Natura 2000, ochrona siedlisk",
    "monument": "pomnik przyrody",
    "documentation_site": "stanowisko dokumentacyjne",
    "ecological_site": "użytek ekologiczny",
    "landscape_complex": "zespół przyrodniczo-krajobrazowy",
}


def nature(result: SourceResult[NatureFacts]) -> Risk:
    def risk(rating: Rating, summary: str, next_step: str | None, details: list[str]) -> Risk:
        return Risk(
            id="nature",
            title="Ochrona przyrody",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Rejestr podaje granice form ochrony, ale nie treść zakazów. "
            "Otuliny mogą być niepełne.",
            next_step=next_step,
            sources=[_ref(gdos.SOURCE, result)],
        )

    if result.data is None or result.state not in ("ok", "empty_covered"):
        return risk("unknown", NO_ANSWER, "Sprawdź działkę na mapie geoserwis.gdos.gov.pl.", [])
    areas = result.data.areas
    if not areas:
        return risk(
            "green",
            "W dostępnych danych działka nie leży w żadnej formie ochrony przyrody. "
            "To nie jest gwarancja.",
            None,
            [],
        )

    def describe(area: Area) -> str:
        kind = NATURE_NAMES[area.kind] + (", otulina" if area.buffer_zone else "")
        where = (
            f"obejmuje {_percent(area.share)} działki"
            if area.share > 0
            else _metres(area.distance_m)
        )
        return f"{area.name} ({kind}): {where}"

    details = [describe(area) for area in areas]
    strict = any(
        area.kind in ("national_park", "reserve") and not area.buffer_zone and area.share > 0
        for area in areas
    )
    if strict:
        return risk(
            "red",
            "Działka leży w parku narodowym lub rezerwacie przyrody.",
            "Przed zakupem zapytaj dyrekcję parku lub RDOŚ, czy budowa domu jest możliwa.",
            details,
        )
    return risk(
        "yellow",
        "Działka leży w formie ochrony przyrody lub tuż obok niej.",
        "Zapytaj w gminie i RDOŚ, jakie zakazy obowiązują na tej działce.",
        details,
    )


def flood(
    result: SourceResult[FloodFacts],
    bdot_result: SourceResult[TopoFacts],
    osm_result: SourceResult[TopoFacts],
) -> Risk:
    facts = result.data
    expired = _expired(result)
    sources = [_ref(isok.SOURCE, result)]

    def risk(rating: Rating, summary: str, next_step: str | None, details: list[str]) -> Risk:
        return Risk(
            id="flood",
            title="Powódź",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Mapy obejmują wybrane rzeki. Nie pokazują podtopień po ulewach "
            "ani wysokiej wody gruntowej." + expired,
            next_step=next_step,
            sources=sources,
        )

    ask = "Zapytaj Wody Polskie i sąsiadów o podtopienia w tym miejscu."
    if facts is None or result.state == "error":
        return risk("unknown", NO_ANSWER, ask, [])

    def describe(zone: Zone) -> str:
        if zone.share > 0:
            return f"{zone.scenario}: {_percent(zone.share)} działki"
        return f"{zone.scenario}: {_metres(zone.distance_m)}"

    if facts.zones:
        details = [describe(zone) for zone in facts.zones]
        frequent = any(
            zone.share > 0
            and not zone.embankment_failure
            # Nieznane prawdopodobieństwo traktujemy jak wysokie.
            and (zone.return_period is None or zone.return_period <= 100)
            for zone in facts.zones
        )
        if frequent:
            return risk(
                "red",
                "Działka leży w strefie, którą rzeka zalewa średnio raz na 100 lat lub częściej.",
                "Przed zakupem zapytaj Wody Polskie o warunki budowy na tej działce.",
                details,
            )
        inside = any(zone.share > 0 for zone in facts.zones)
        return risk(
            "yellow",
            "Działka leży w strefie rzadkiej powodzi lub zalania po zniszczeniu wału."
            if inside
            else "Działka leży tuż przy strefie zalewowej.",
            ask,
            details,
        )

    water = _merge("water", bdot_result, osm_result)
    if water:
        sources += _topo_sources(bdot_result, osm_result)
        return risk(
            "yellow",
            "Działka jest poza zmapowanymi strefami, ale w pobliżu jest woda. "
            "Mapy mogą nie obejmować mniejszych cieków.",
            ask,
            _describe_features(water),
        )
    if result.state != "empty_covered" or not facts.mapped_nearby:
        return risk(
            "unknown",
            "Nie wiemy. W promieniu 1 km nie ma żadnej zmapowanej strefy, "
            "więc mapy mogą nie obejmować tego terenu.",
            ask,
            [],
        )
    if bdot_result.state not in ("ok", "empty_covered"):
        return risk(
            "unknown",
            "Działka jest poza zmapowanymi strefami, ale nie mamy danych o mniejszych ciekach.",
            ask,
            [],
        )
    sources += _topo_sources(bdot_result)
    return risk(
        "green",
        "Działka jest poza strefami zalewowymi pobliskiej rzeki i nie ma cieku w promieniu "
        f"{NEARBY_M['water']} m. To nie jest gwarancja.",
        None,
        [],
    )


def _expired(result: SourceResult[FloodFacts]) -> str:
    valid_to = result.data.valid_to if result.data else None
    if valid_to is None or valid_to >= result.fetched_at.date().isoformat():
        return ""
    return f" Okres ważności podany w danych minął {valid_to}."


def landslide(result: SourceResult[LandslideFacts]) -> Risk:
    def risk(rating: Rating, summary: str, details: list[str]) -> Risk:
        return Risk(
            id="landslide",
            title="Osuwiska",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Dane SOPO są ogólne i nie nadają się do oceny pojedynczej działki, "
            "dlatego pokazujemy tylko okolicę.",
            next_step="Zapytaj w starostwie o rejestr terenów zagrożonych ruchami masowymi, "
            "a na stoku zamów opinię geotechniczną.",
            sources=[_ref(sopo.SOURCE, result)],
        )

    if result.data is None or result.state == "error":
        return risk("unknown", NO_ANSWER, [])
    nearby = result.data.nearby
    if not nearby:
        return risk(
            "unknown",
            f"W promieniu {sopo.NEARBY_M} m nie ma zarejestrowanych osuwisk, "
            "ale rejestr nie mówi, czy ten teren zbadano.",
            [],
        )
    names = {"landslide": "osuwisko", "threatened": "teren zagrożony"}
    return risk(
        "yellow",
        f"W promieniu ok. {sopo.NEARBY_M} m od działki są osuwiska lub tereny zagrożone.",
        [
            f"{names[item.kind]} nr {item.number}" + (f", {item.activity}" if item.activity else "")
            for item in nearby[:5]
        ]
        + ([f"i {len(nearby) - 5} kolejnych"] if len(nearby) > 5 else []),
    )


def slope(result: SourceResult[TerrainFacts]) -> Risk:
    def risk(rating: Rating, summary: str, next_step: str | None, details: list[str]) -> Risk:
        return Risk(
            id="slope",
            title="Nachylenie terenu",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Liczymy z modelu terenu w siatce co najmniej 5 m. "
            "Małe skarpy i świeże nasypy mogą być niewidoczne.",
            next_step=next_step,
            sources=[_ref(nmt.SOURCE, result)],
        )

    look = "Obejrzyj działkę i zamów mapę z wysokościami u geodety."
    if result.state == "no_coverage":
        return risk("unknown", "Nie wiemy. Model terenu nie obejmuje całej działki.", look, [])
    if result.data is None or result.state != "ok":
        return risk("unknown", NO_ANSWER, look, [])
    facts = result.data
    details = [
        f"średnie nachylenie {facts.mean_slope:.0f}%",
        f"najbardziej stroma część: {facts.steep_slope:.0f}% lub więcej",
        f"różnica wysokości {facts.highest_m - facts.lowest_m:.1f} m".replace(".", ","),
    ]
    if facts.mean_slope <= GENTLE_MEAN_SLOPE and facts.steep_slope <= GENTLE_STEEP_SLOPE:
        return risk("green", "Teren jest płaski lub łagodnie nachylony.", None, details)
    return risk(
        "yellow",
        "Teren jest nachylony. Budowa może wymagać robót ziemnych i droższych fundamentów.",
        "Pokaż działkę projektantowi i zapytaj o koszt posadowienia domu.",
        details,
    )


def road(bdot_result: SourceResult[TopoFacts], osm_result: SourceResult[TopoFacts]) -> Risk:
    def risk(rating: Rating, summary: str, details: list[str]) -> Risk:
        return Risk(
            id="road",
            title="Droga i dojazd",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Mapa pokazuje drogę w terenie, a nie prawo do korzystania z niej.",
            next_step="Prawo dojazdu sprawdź w księdze wieczystej i u zarządcy drogi.",
            sources=_topo_sources(bdot_result, osm_result),
        )

    roads = _merge("road", bdot_result, osm_result)
    if roads:
        return risk("yellow", "Przy działce jest droga na mapie.", _describe_features(roads))
    if bdot_result.state in ("ok", "empty_covered"):
        return risk(
            "yellow", f"Na mapie nie ma drogi w promieniu {NEARBY_M['road']} m od działki.", []
        )
    return risk("unknown", "Nie wiemy. Brakuje pełnych danych o drogach w tym miejscu.", [])


MEDIA: dict[kiut.Medium, str] = {
    "water": "wodociąg",
    "sewage": "kanalizacja",
    "power": "prąd",
    "gas": "gaz",
}


def utilities(result: SourceResult[UtilityFacts]) -> Risk:
    def risk(rating: Rating, summary: str, details: list[str]) -> Risk:
        return Risk(
            id="utilities",
            title="Media",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Sieć na mapie nie oznacza, że można się do niej przyłączyć.",
            next_step="Poproś dostawców wody, prądu i gazu o warunki przyłączenia.",
            sources=[_ref(kiut.SOURCE, result)],
        )

    if result.data is None or result.state == "error":
        return risk("unknown", "Nie wiemy. Powiatowa mapa sieci uzbrojenia nie odpowiedziała.", [])
    facts = result.data
    details = []
    if missing := [m for m in MEDIA if m not in facts.found and m not in facts.failed]:
        details.append("nie widać na mapie: " + ", ".join(MEDIA[m] for m in missing))
    if facts.failed:
        details.append("brak odpowiedzi: " + ", ".join(MEDIA[m] for m in facts.failed))
    if not facts.found:
        return risk(
            "unknown",
            f"Mapa nie pokazuje sieci w promieniu {kiut.NEARBY_M} m. "
            "Nie wiemy, czy ich nie ma, czy powiat ich nie udostępnia.",
            details,
        )
    return risk(
        "yellow",
        f"Na działce lub do {kiut.NEARBY_M} m od niej są sieci: "
        + ", ".join(MEDIA[m] for m in facts.found)
        + ".",
        details,
    )


def lines(bdot_result: SourceResult[TopoFacts], osm_result: SourceResult[TopoFacts]) -> Risk:
    def risk(rating: Rating, summary: str, details: list[str]) -> Risk:
        return Risk(
            id="lines",
            title="Linie wysokiego napięcia i rurociągi",
            rating=rating,
            summary=summary,
            details=details,
            uncertainty="Mapy topograficzne pomijają większość sieci podziemnych. "
            "Szerokości stref nie ustalamy.",
            next_step="Zamów mapę zasadniczą w starostwie i zapytaj właściciela sieci "
            "o strefę, w której nie wolno budować.",
            sources=_topo_sources(bdot_result, osm_result),
        )

    found = [
        *_merge("power", bdot_result, osm_result),
        *_merge("pipe", bdot_result, osm_result),
    ]
    if found:
        return risk(
            "yellow",
            "W pobliżu działki jest linia elektroenergetyczna lub rurociąg. "
            "Strefa wokół nich może ograniczyć miejsce na dom.",
            _describe_features(found),
        )
    if bdot_result.data is None and osm_result.data is None:
        return risk("unknown", NO_ANSWER, [])
    return risk(
        "unknown",
        f"Na mapie nie ma linii ani rurociągów w promieniu {NEARBY_M['power']} m, "
        "ale to nie potwierdza, że ich nie ma.",
        [],
    )


def _merge(kind: Kind, *results: SourceResult[TopoFacts]) -> list[Feature]:
    """Obiekty z pierwszego źródła, które jakieś ma. Oba opisują te same obiekty inaczej."""
    for result in results:
        if result.data and (features := result.data.of(kind)):
            return features
    return []


def _describe_features(features: list[Feature]) -> list[str]:
    return [f"{feature.label}: {_metres(feature.distance_m)}" for feature in features]


def _topo_sources(
    bdot_result: SourceResult[TopoFacts], osm_result: SourceResult[TopoFacts] | None = None
) -> list[SourceRef]:
    refs = [_ref(bdot.SOURCE, bdot_result)]
    return [*refs, _ref(osm.SOURCE, osm_result)] if osm_result else refs


def assess(evidence: Evidence) -> list[Risk]:
    """Wszystkie ryzyka od najpoważniejszego. Brak wiedzy stoi przed „bez ograniczeń”."""
    risks = [
        flood(evidence.flood, evidence.bdot, evidence.osm),
        nature(evidence.nature),
        landslide(evidence.landslide),
        road(evidence.bdot, evidence.osm),
        lines(evidence.bdot, evidence.osm),
        slope(evidence.terrain),
        utilities(evidence.utilities),
    ]
    order: list[Rating] = ["red", "yellow", "unknown", "green"]
    return sorted(risks, key=lambda risk: order.index(risk.rating))
