"""ULDK GUGiK: identyfikacja i geometria działek ewidencyjnych."""

import re
from dataclasses import dataclass

import httpx2
import shapely
from shapely.geometry import MultiPolygon, Polygon

from geoai.sources.http import SourceError, fetch_text

SOURCE = "ULDK"
SUMMARY_FIELDS = ("id", "voivodeship", "county", "commune", "region", "parcel")
PARCEL_ID = re.compile(r"\d{6}_\d\.\d{4}\.\S+")
EWKT_PREFIX = "SRID=2180;"


@dataclass(frozen=True)
class ParcelSummary:
    id: str
    voivodeship: str
    county: str
    commune: str
    region: str
    number: str


@dataclass(frozen=True)
class ParcelRecord:
    summary: ParcelSummary
    geometry: Polygon | MultiPolygon
    """Geometria w EPSG:2180, oś x na wschód."""


def is_parcel_id(text: str) -> bool:
    return PARCEL_ID.fullmatch(text) is not None


def parse_rows(body: str, field_count: int) -> list[list[str]]:
    """Czyta odpowiedź tekstową. ULDK zwraca także błędy z kodem HTTP 200."""
    lines = [line.strip() for line in body.splitlines() if line.strip()]
    status = lines[0] if lines else ""
    if status.startswith("-1") and "brak wyników" in status:
        return []
    # Pierwszy wiersz to 0 albo liczba znalezionych działek.
    if not status.isdecimal():
        raise SourceError(SOURCE, f"nieoczekiwana odpowiedź: {status[:100]!r}")
    rows = [line.split("|") for line in lines[1:]]
    if not rows or any(len(row) != field_count for row in rows):
        raise SourceError(SOURCE, "niekompletne dane działki")
    return rows


def parse_geometry(ewkt: str) -> Polygon | MultiPolygon:
    if not ewkt.startswith(EWKT_PREFIX):
        raise SourceError(SOURCE, "nieoczekiwany układ współrzędnych")
    try:
        geometry = shapely.from_wkt(ewkt.removeprefix(EWKT_PREFIX))
    except shapely.errors.ShapelyError as error:
        raise SourceError(SOURCE, "nieczytelna geometria") from error
    if not isinstance(geometry, Polygon | MultiPolygon) or geometry.is_empty:
        raise SourceError(SOURCE, "geometria nie jest wielokątem")
    return geometry


class UldkClient:
    def __init__(self, http: httpx2.AsyncClient, url: str) -> None:
        self._http = http
        self._url = url

    async def by_id(self, parcel_id: str) -> ParcelRecord | None:
        return await self._one({"request": "GetParcelById", "id": parcel_id})

    async def at(self, lon: float, lat: float) -> ParcelRecord | None:
        return await self._one({"request": "GetParcelByXY", "xy": f"{lon:.7f},{lat:.7f},4326"})

    async def by_region_and_number(self, text: str) -> list[ParcelSummary]:
        """Szuka po nazwie obrębu i numerze, np. „Zagórz 278/2”. Nazwy się powtarzają."""
        body = await fetch_text(
            self._http,
            SOURCE,
            self._url,
            {"request": "GetParcelByIdOrNr", "id": text, "result": ",".join(SUMMARY_FIELDS)},
        )
        return [ParcelSummary(*row) for row in parse_rows(body, len(SUMMARY_FIELDS))]

    async def _one(self, params: dict[str, str]) -> ParcelRecord | None:
        fields = (*SUMMARY_FIELDS, "geom_wkt")
        body = await fetch_text(
            self._http, SOURCE, self._url, {**params, "result": ",".join(fields), "srid": "2180"}
        )
        rows = parse_rows(body, len(fields))
        if not rows:
            return None
        *summary, ewkt = rows[0]
        return ParcelRecord(ParcelSummary(*summary), parse_geometry(ewkt))
