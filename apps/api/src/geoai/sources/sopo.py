"""PIG-PIB SOPO: osuwiska i tereny zagrożone ruchami masowymi.

PIG-PIB odradza łączenie tych danych z granicami działek, dlatego pytamy tylko o okolicę
i nie liczymy, jaka część działki leży w osuwisku.
"""

from typing import Literal

import httpx2
from pydantic import BaseModel, Field, ValidationError

from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult, extent
from geoai.sources.http import SourceError, fetch

SOURCE = Source(
    "System Osłony Przeciwosuwiskowej SOPO, PIG-PIB",
    "https://geoportal.pgi.gov.pl/portal/page/portal/SOPO",
    "dane PIG-PIB, tylko informacja ogólna",
)
NAME = "SOPO"
NEARBY_M = 200
LANDSLIDES, THREATENED = 14, 12
_MAP_HALF_M = 1500


class Landslide(BaseModel):
    kind: Literal["landslide", "threatened"]
    number: str
    activity: str | None


class LandslideFacts(BaseModel):
    nearby: list[Landslide]


class _Item(BaseModel):
    layer_id: int = Field(alias="layerId")
    value: str = ""
    attributes: dict[str, object]


class _Response(BaseModel):
    results: list[_Item]


async def landslides(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry
) -> SourceResult[LandslideFacts]:
    west, south, east, north = parcel.buffer(NEARBY_M).bounds
    response = await fetch(
        http,
        NAME,
        f"{url.rstrip('/')}/identify",
        {
            "f": "json",
            "geometry": f"{west:.0f},{south:.0f},{east:.0f},{north:.0f}",
            "geometryType": "esriGeometryEnvelope",
            "sr": "2180",
            "layers": f"all:{LANDSLIDES},{THREATENED}",
            "tolerance": "0",
            "mapExtent": ",".join(f"{value:.0f}" for value in extent(parcel, _MAP_HALF_M)),
            "imageDisplay": "1000,1000,96",
            "returnGeometry": "false",
        },
        timeout=20,
    )
    try:
        items = _Response.model_validate_json(response.content).results
    except ValidationError as error:
        raise SourceError(NAME, f"nieoczekiwana odpowiedź: {response.text[:100]!r}") from error
    nearby = [
        Landslide(
            kind="landslide" if item.layer_id == LANDSLIDES else "threatened",
            number=item.value,
            activity=str(item.attributes.get("Stopień aktywności") or "") or None,
        )
        for item in items
    ]
    # Usługa nie mówi, które tereny zbadano, więc pusty wynik niczego nie potwierdza.
    return SourceResult(state="ok" if nearby else "no_coverage", data=LandslideFacts(nearby=nearby))
