"""Wspólny kształt odpowiedzi źródeł ryzyk."""

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Literal

import shapely
from pydantic import BaseModel, Field
from shapely.geometry.base import BaseGeometry

from geoai.sources.http import SourceError

State = Literal["ok", "empty_covered", "no_coverage", "error"]
"""Do oceny GREEN mogą prowadzić tylko „ok” i „empty_covered”."""


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    """Strona dla użytkownika, nie adres usługi."""
    licence: str


class SourceResult[T: BaseModel](BaseModel):
    """Fakty z jednego źródła. Bez oceny: tę wydają reguły."""

    state: State
    data: T | None = None
    data_date: str | None = None
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


def read_polygon(source: str, geojson: dict[str, object]) -> BaseGeometry:
    try:
        geometry = shapely.geometry.shape(geojson)
    except (shapely.errors.ShapelyError, ValueError, TypeError, KeyError, AttributeError) as error:
        raise SourceError(source, "nieczytelna geometria") from error
    if geometry.is_empty:
        raise SourceError(source, "pusta geometria")
    return geometry if geometry.is_valid else shapely.make_valid(geometry)


def extent(geometry: BaseGeometry, half: float) -> tuple[float, float, float, float]:
    """Kwadrat o boku 2 * half wokół środka działki."""
    west, south, east, north = geometry.bounds
    x, y = (west + east) / 2, (south + north) / 2
    return x - half, y - half, x + half, y + half


def half_size(geometry: BaseGeometry) -> float:
    west, south, east, north = geometry.bounds
    return max(east - west, north - south) / 2
