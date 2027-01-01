"""OpenStreetMap przez Overpass: drogi, wody, linie i rurociągi."""

import httpx2
import shapely
from pydantic import BaseModel, ValidationError

from geoai import gis
from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult
from geoai.sources.http import SourceError, fetch
from geoai.sources.topo import NEARBY_M, Feature, Kind, TopoFacts, nearest

SOURCE = Source(
    "OpenStreetMap", "https://www.openstreetmap.org/copyright", "© autorzy OpenStreetMap, ODbL"
)
NAME = "OSM"
# Ścieżki i schody nie dają dojazdu, a dróg planowanych jeszcze nie ma.
NOT_ROADS = (
    "footway|path|cycleway|steps|pedestrian|corridor|bridleway|proposed|construction|platform"
)
ROAD_NAMES = {
    "motorway": "autostrada",
    "trunk": "droga ekspresowa lub główna",
    "primary": "droga główna",
    "secondary": "droga wojewódzka lub główna",
    "tertiary": "droga powiatowa lub zbiorcza",
    "residential": "ulica lokalna",
    "living_street": "strefa zamieszkania",
    "service": "droga wewnętrzna lub dojazd",
    "track": "droga polna lub leśna",
}


class _Point(BaseModel):
    lat: float
    lon: float


class _Way(BaseModel):
    tags: dict[str, str] = {}
    geometry: list[_Point]


class _Response(BaseModel):
    elements: list[_Way]
    remark: str | None = None


def _describe(tags: dict[str, str]) -> tuple[Kind, str] | None:
    name = tags.get("name") or tags.get("ref") or ""
    if "highway" in tags:
        kind = ROAD_NAMES.get(tags["highway"].removesuffix("_link"), "droga")
        return "road", f"{name} ({kind})" if name else kind
    if "waterway" in tags or tags.get("natural") == "water":
        return "water", name or "ciek lub zbiornik bez nazwy"
    if "power" in tags:
        volts = tags.get("voltage", "").split(";")[0]
        detail = f" {int(volts) // 1000} kV" if volts.isdecimal() and int(volts) >= 1000 else ""
        return "power", f"linia elektroenergetyczna{detail}"
    if tags.get("man_made") == "pipeline":
        return "pipe", "rurociąg"
    return None


async def surroundings(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry
) -> SourceResult[TopoFacts]:
    west, south, east, north = gis.to_wgs84(parcel.buffer(max(NEARBY_M.values()))).bounds
    box = f"({south:.6f},{west:.6f},{north:.6f},{east:.6f})"
    query = (
        "[out:json][timeout:20];("
        f'way["highway"]["highway"!~"^({NOT_ROADS})$"]{box};'
        f'way["waterway"]{box};way["natural"="water"]{box};'
        f'way["power"~"^(line|minor_line)$"]{box};way["man_made"="pipeline"]{box};'
        ");out tags geom;"
    )
    response = await fetch(http, NAME, url, {"data": query}, method="POST", timeout=25)
    try:
        body = _Response.model_validate_json(response.content)
    except ValidationError as error:
        raise SourceError(NAME, f"nieoczekiwana odpowiedź: {response.text[:100]!r}") from error
    # Przekroczony limit serwera przychodzi z kodem 200 i niepełną listą.
    if body.remark and "error" in body.remark.lower():
        raise SourceError(NAME, body.remark[:100])

    features = []
    for way in body.elements:
        described = _describe(way.tags)
        if described is None or len(way.geometry) < 2:
            continue
        line = shapely.LineString([(point.lon, point.lat) for point in way.geometry])
        closed = way.tags.get("natural") == "water" and line.is_closed and len(way.geometry) > 3
        shape = shapely.make_valid(shapely.Polygon(line)) if closed else line
        kind, label = described
        distance = gis.from_wgs84(shape).distance(parcel)
        features.append(Feature(kind=kind, label=label, distance_m=distance))
    facts = nearest(features)
    # Mapę tworzą wolontariusze: brak obiektu nie znaczy, że go nie ma w terenie.
    return SourceResult(state="ok" if facts.features else "no_coverage", data=facts)
