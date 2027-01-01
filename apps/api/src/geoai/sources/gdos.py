"""GDOŚ: formy ochrony przyrody (WFS)."""

import asyncio
from typing import Literal

import httpx2
from pydantic import BaseModel, ValidationError

from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult, read_polygon
from geoai.sources.http import SourceError, fetch

SOURCE = Source(
    "Centralny Rejestr Form Ochrony Przyrody, GDOŚ",
    "https://crfop.gdos.gov.pl/CRFOP/",
    "bez ograniczeń",
)
NAME = "GDOŚ"
NEARBY_M = 15
"""Pomnik przyrody obok działki też może ograniczać budowę."""

Kind = Literal[
    "national_park",
    "reserve",
    "landscape_park",
    "protected_landscape",
    "natura_birds",
    "natura_habitats",
    "monument",
    "documentation_site",
    "ecological_site",
    "landscape_complex",
]
LAYERS: dict[str, Kind] = {
    "ParkiNarodowe": "national_park",
    "Rezerwaty": "reserve",
    "ParkiKrajobrazowe": "landscape_park",
    "ObszaryChronionegoKrajobrazu": "protected_landscape",
    "ObszarySpecjalnejOchrony": "natura_birds",
    "SpecjalneObszaryOchrony": "natura_habitats",
    "PomnikiPrzyrodyPowierzchniowe": "monument",
    "PomnikiPrzyrodyPunktowe": "monument",
    "StanowiskaDokumentacyjne": "documentation_site",
    "UzytkiEkologiczne": "ecological_site",
    "ZespolyPrzyrodniczoKrajobrazowe": "landscape_complex",
}


class Area(BaseModel):
    kind: Kind
    name: str
    buffer_zone: bool
    """Otulina: teren wokół formy ochrony, nie sama forma."""
    share: float
    """Część działki wewnątrz obszaru, od 0 do 1."""
    distance_m: float


class NatureFacts(BaseModel):
    areas: list[Area]


class _Properties(BaseModel):
    nazwa: str | None = None


class _Feature(BaseModel):
    geometry: dict[str, object]
    properties: _Properties


class _Collection(BaseModel):
    type: Literal["FeatureCollection"]
    features: list[_Feature]


async def _layer(
    http: httpx2.AsyncClient, url: str, layer: str, parcel: ParcelGeometry
) -> list[Area]:
    west, south, east, north = parcel.buffer(NEARBY_M).bounds
    response = await fetch(
        http,
        NAME,
        url,
        {
            "service": "WFS",
            "version": "2.0.0",
            "request": "GetFeature",
            "typeNames": f"GDOS:{layer}",
            "srsName": "EPSG:2180",
            # Ta usługa oczekuje kolejności wschód, północ.
            "bbox": f"{west:.2f},{south:.2f},{east:.2f},{north:.2f},EPSG:2180",
            "outputFormat": "application/json",
        },
        timeout=20,
    )
    try:
        collection = _Collection.model_validate_json(response.content)
    except ValidationError as error:
        raise SourceError(NAME, f"nieoczekiwana odpowiedź: {response.text[:100]!r}") from error
    areas = []
    for feature in collection.features:
        geometry = read_polygon(NAME, feature.geometry)
        distance = geometry.distance(parcel)
        if distance > NEARBY_M:
            continue
        name = feature.properties.nazwa or "bez nazwy"
        areas.append(
            Area(
                kind=LAYERS[layer],
                name=name,
                # Otuliny są w tej samej warstwie co parki i różnią się tylko nazwą.
                buffer_zone="otulina" in name.lower(),
                share=geometry.intersection(parcel).area / parcel.area,
                distance_m=distance,
            )
        )
    return areas


async def nature(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry
) -> SourceResult[NatureFacts]:
    # Brak jednej warstwy unieważnia całość: nie wiedzielibyśmy, czego nie ma.
    layers = await asyncio.gather(*(_layer(http, url, layer, parcel) for layer in LAYERS))
    areas = [area for layer in layers for area in layer]
    # Rejestr obejmuje całą Polskę, więc pusty wynik potwierdza brak.
    return SourceResult(state="ok" if areas else "empty_covered", data=NatureFacts(areas=areas))
