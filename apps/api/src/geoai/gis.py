"""Deterministyczne obliczenia na geometrii działki."""

from dataclasses import dataclass

import numpy as np
import shapely
from numpy.typing import NDArray
from pyproj import Geod, Transformer
from shapely.geometry import MultiPolygon, Polygon

type ParcelGeometry = Polygon | MultiPolygon

_TO_WGS84 = Transformer.from_crs(2180, 4326, always_xy=True)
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


def to_wgs84(geometry: ParcelGeometry) -> ParcelGeometry:
    def project(coordinates: NDArray[np.float64]) -> NDArray[np.float64]:
        lon, lat = _TO_WGS84.transform(coordinates[:, 0], coordinates[:, 1])
        return np.column_stack((lon, lat))

    return shapely.transform(geometry, project)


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
