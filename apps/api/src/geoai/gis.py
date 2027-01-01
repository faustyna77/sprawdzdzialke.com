"""Deterministyczne obliczenia na geometrii działki."""

from dataclasses import dataclass
from typing import Any

import numpy as np
import shapely
from numpy.typing import NDArray
from pyproj import Geod, Transformer
from shapely.geometry import MultiPolygon, Polygon
from shapely.geometry.base import BaseGeometry

type ParcelGeometry = Polygon | MultiPolygon

_TO_WGS84 = Transformer.from_crs(2180, 4326, always_xy=True)
_FROM_WGS84 = Transformer.from_crs(4326, 2180, always_xy=True)
_ELLIPSOID = Geod(ellps="GRS80")


@dataclass(frozen=True)
class Measurements:
    area_m2: float
    perimeter_m: float
    length_m: float
    width_m: float
    """Długość i szerokość najmniejszego prostokąta obejmującego działkę."""


def to_lon_lat(x: float, y: float) -> tuple[float, float]:
    lon, lat = _TO_WGS84.transform(x, y)
    return lon, lat


def _project[G: BaseGeometry](geometry: G, transformer: Transformer) -> G:
    def project(coordinates: NDArray[np.float64]) -> NDArray[np.float64]:
        return np.column_stack(transformer.transform(coordinates[:, 0], coordinates[:, 1]))

    return shapely.transform(geometry, project)


def to_wgs84[G: BaseGeometry](geometry: G) -> G:
    return _project(geometry, _TO_WGS84)


def parcel_from_geojson(geojson: dict[str, Any]) -> ParcelGeometry:
    """Geometria działki zapisana w raporcie, z powrotem w EPSG:2180."""
    geometry = shapely.geometry.shape(geojson)
    if not isinstance(geometry, Polygon | MultiPolygon):
        raise TypeError("geometria nie jest wielokątem")
    return from_wgs84(geometry)


def from_wgs84[G: BaseGeometry](geometry: G) -> G:
    return _project(geometry, _FROM_WGS84)


def measure(geometry: ParcelGeometry) -> Measurements:
    """Liczy wymiary na elipsoidzie, bo EPSG:2180 zniekształca długości do ok. 0,1%."""
    geographic = shapely.orient_polygons(to_wgs84(geometry))
    area, perimeter = _ELLIPSOID.geometry_area_perimeter(geographic)

    rectangle = shapely.oriented_envelope(geometry)
    corners = shapely.get_coordinates(rectangle)
    sides = sorted(
        float(shapely.Point(corners[i]).distance(shapely.Point(corners[i + 1]))) for i in range(2)
    )
    scale = perimeter / geometry.length
    return Measurements(
        area_m2=abs(area),
        perimeter_m=perimeter,
        length_m=sides[1] * scale,
        width_m=sides[0] * scale,
    )
