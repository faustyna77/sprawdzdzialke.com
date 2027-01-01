"""NMT GUGiK: wysokości terenu i nachylenie."""

import math

import httpx2
import numpy as np
import shapely
from pydantic import BaseModel

from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult
from geoai.sources.http import SourceError, fetch

SOURCE = Source(
    "Numeryczny Model Terenu, GUGiK",
    "https://www.geoportal.gov.pl/pl/dane/numeryczny-model-terenu-nmt/",
    "dane otwarte GUGiK",
)
NAME = "NMT"
MAX_POINTS = 200
"""Punkty są w adresie zapytania. Przy 400 usługa odpowiada „URI too long”."""
MIN_SPACING_M = 5.0
"""Wysokości mają dokładność 0,1 m. Gęstsza siatka pokazywałaby szum jako nachylenie."""


class TerrainFacts(BaseModel):
    mean_slope: float
    """Średnie nachylenie w procentach."""
    steep_slope: float
    """Nachylenie, którego nie przekracza 90% powierzchni."""
    lowest_m: float
    highest_m: float


def _grid(parcel: ParcelGeometry) -> tuple[np.ndarray, np.ndarray, float]:
    west, south, east, north = parcel.bounds
    spacing = MIN_SPACING_M
    while (math.ceil((east - west) / spacing) + 1) * (
        math.ceil((north - south) / spacing) + 1
    ) > MAX_POINTS:
        spacing *= 1.1
    columns = west + spacing * np.arange(max(math.ceil((east - west) / spacing) + 1, 2))
    rows = south + spacing * np.arange(max(math.ceil((north - south) / spacing) + 1, 2))
    x, y = np.meshgrid(columns, rows)
    return x, y, spacing


def parse_heights(body: str, count: int) -> list[float]:
    """Czyta „północ wschód wysokość, …”. Dla złych punktów usługa pomija wysokość."""
    try:
        heights = [float(point.split(" ")[2]) for point in body.strip().split(",")]
    except (IndexError, ValueError) as error:
        raise SourceError(NAME, f"nieoczekiwana odpowiedź: {body[:100]!r}") from error
    if len(heights) != count:
        raise SourceError(NAME, "niepełna lista wysokości")
    return heights


async def terrain(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry
) -> SourceResult[TerrainFacts]:
    x, y, spacing = _grid(parcel)
    points = ",".join(f"{north:.1f} {east:.1f}" for east, north in zip(x.flat, y.flat, strict=True))
    response = await fetch(
        http, NAME, url, {"request": "GetHByPointList", "list": points}, timeout=20
    )
    heights = np.array(parse_heights(response.text, x.size)).reshape(x.shape)
    # Poza zasięgiem modelu usługa podaje 0.0 zamiast błędu, a wysokości pozostałych punktów
    # przesuwa na początek listy. Jeden brak unieważnia więc całą odpowiedź.
    if (heights == 0).any():
        return SourceResult(state="no_coverage")

    along_y, along_x = np.gradient(heights, spacing)
    slopes = np.hypot(along_x, along_y) * 100
    inside = shapely.intersects_xy(parcel.buffer(spacing / 2), x, y)
    return SourceResult(
        state="ok",
        data=TerrainFacts(
            mean_slope=float(slopes[inside].mean()),
            steep_slope=float(np.percentile(slopes[inside], 90)),
            lowest_m=float(heights[inside].min()),
            highest_m=float(heights[inside].max()),
        ),
    )
