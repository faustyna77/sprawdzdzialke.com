import pytest
from shapely.geometry import MultiPolygon, Polygon, box

from geoai.gis import measure, to_lon_lat


def test_central_meridian_maps_to_19_degrees() -> None:
    lon, lat = to_lon_lat(500_000, 460_000)

    assert lon == pytest.approx(19, abs=1e-9)
    assert 51.9 < lat < 52.1


def test_rectangle_on_central_meridian_uses_known_scale() -> None:
    # Na południku osiowym PUWG 1992 skala wynosi dokładnie 0,9993.
    size = measure(box(499_980, 459_990, 500_020, 460_010))

    assert size.length_m == pytest.approx(40 / 0.9993, abs=0.001)
    assert size.width_m == pytest.approx(20 / 0.9993, abs=0.001)
    assert size.perimeter_m == pytest.approx(120 / 0.9993, abs=0.001)
    assert size.area_m2 == pytest.approx(800 / 0.9993**2, abs=0.01)


def test_hole_reduces_area_and_vertex_order_does_not_matter() -> None:
    shell = [(500_000, 460_000), (500_100, 460_000), (500_100, 460_100), (500_000, 460_100)]
    hole = [(500_040, 460_040), (500_060, 460_040), (500_060, 460_060), (500_040, 460_060)]

    expected = (10_000 - 400) / 0.9993**2
    for vertices in (shell, shell[::-1]):
        assert measure(Polygon(vertices, [hole])).area_m2 == pytest.approx(expected, rel=1e-6)


def test_multipolygon_sums_parts() -> None:
    parts = MultiPolygon(
        [box(500_000, 460_000, 500_010, 460_010), box(500_020, 460_000, 500_030, 460_010)]
    )

    size = measure(parts)

    assert size.area_m2 == pytest.approx(200 / 0.9993**2, rel=1e-6)
    assert size.perimeter_m == pytest.approx(80 / 0.9993, rel=1e-6)
