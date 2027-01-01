"""Wody Polskie: mapy zagrożenia powodziowego (WMS INSPIRE)."""

import re
from typing import Literal

import httpx2
from pydantic import BaseModel, ValidationError

from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult, extent, half_size, read_polygon
from geoai.sources.http import SourceError, fetch

SOURCE = Source(
    "Mapy zagrożenia powodziowego, Wody Polskie",
    "https://wody.isok.gov.pl/imap_kzgw/",
    "bez ograniczeń",
)
NAME = "ISOK"
LAYERS = "NZ.Fluvial,NZ.SeaWater"
TIMEOUT_S = 40
"""Usługa bywa wolna: ta sama odpowiedź przychodziła po 1 i po 15 sekundach."""

NEARBY_M = 1000
NO_FEATURES = "no features were found"


class Zone(BaseModel):
    scenario: str
    return_period: int | None
    embankment_failure: bool
    share: float
    distance_m: float


class FloodFacts(BaseModel):
    zones: list[Zone]
    """Strefy na działce i do 10 m od niej."""
    mapped_nearby: bool
    """W promieniu 1 km jest strefa, czyli tutejszą rzekę objęto mapami."""
    valid_to: str | None


EDGE_M = 10


class _Properties(BaseModel):
    loo_qualitativelikelihood: str
    loo_ql_returnperiod: int | None = None
    validityperiod_start: str | None = None
    validityperiod_end: str | None = None


class _Feature(BaseModel):
    geometry: dict[str, object]
    properties: _Properties


class _Collection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[_Feature]


async def _features_around(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry, half: float, info_format: str
) -> httpx2.Response:
    """Obiekty w kwadracie wokół działki.

    Zwykłe zapytanie sprawdza jeden punkt, więc „buffer” rozszerza je do krawędzi kwadratu.
    Powyżej ok. 14 m na piksel warstwa znika i usługa odpowiada „brak obiektów” mimo stref,
    dlatego skala jest stała i dużo dokładniejsza.
    """
    pixels = 200 if half > 500 else 100
    if half / pixels > 5:
        raise SourceError(NAME, "działka za duża")
    west, south, east, north = extent(parcel, half)
    return await fetch(
        http,
        NAME,
        url,
        {
            "service": "WMS",
            "version": "1.3.0",
            "request": "GetFeatureInfo",
            "layers": LAYERS,
            "query_layers": LAYERS,
            "styles": "",
            "crs": "EPSG:2180",
            # WMS 1.3.0 w tym układzie: północ, wschód.
            "bbox": f"{south:.2f},{west:.2f},{north:.2f},{east:.2f}",
            "width": str(2 * pixels),
            "height": str(2 * pixels),
            "i": str(pixels),
            "j": str(pixels),
            "buffer": str(pixels),
            "feature_count": "50",
            "info_format": info_format,
        },
        timeout=TIMEOUT_S,
        attempts=1,
    )


async def flood(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry
) -> SourceResult[FloodFacts]:
    half = max(half_size(parcel) + EDGE_M, 40)
    response = await _features_around(http, url, parcel, half, "application/json")
    try:
        collection = _Collection.model_validate_json(response.content)
    except ValidationError as error:
        raise SourceError(NAME, f"nieoczekiwana odpowiedź: {response.text[:100]!r}") from error

    zones = []
    for feature in collection.features:
        geometry = read_polygon(NAME, feature.geometry)
        distance = geometry.distance(parcel)
        if distance > EDGE_M:
            continue
        scenario = feature.properties.loo_qualitativelikelihood
        zones.append(
            Zone(
                scenario=scenario,
                return_period=feature.properties.loo_ql_returnperiod,
                embankment_failure="wał" in scenario.lower(),
                share=geometry.intersection(parcel).area / parcel.area,
                distance_m=distance,
            )
        )
    starts = [f.properties.validityperiod_start for f in collection.features]
    ends = [f.properties.validityperiod_end for f in collection.features]
    nearby = bool(collection.features)
    if not nearby:
        text = (await _features_around(http, url, parcel, max(NEARBY_M, half), "text/plain")).text
        # Przy poprawnej odpowiedzi jest albo lista obiektów, albo dokładnie to zdanie.
        starts = re.findall(r"validityperiod_start = (\S+)", text)
        ends = re.findall(r"validityperiod_end = (\S+)", text)
        nearby = bool(re.search(r"loo_ql_returnperiod = \d+", text))
        if not nearby and NO_FEATURES not in text:
            raise SourceError(NAME, f"nieoczekiwana odpowiedź: {text[:100]!r}")

    return SourceResult(
        state="ok" if zones else "empty_covered" if nearby else "no_coverage",
        data=FloodFacts(
            zones=zones,
            mapped_nearby=nearby,
            valid_to=max((end[:10] for end in ends if end), default=None),
        ),
        data_date=max((start[:10] for start in starts if start), default=None),
    )
