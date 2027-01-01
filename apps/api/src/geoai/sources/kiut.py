"""KIUT GUGiK: sieci uzbrojenia terenu. Usługa daje tylko obraz, więc szukamy na nim linii."""

import asyncio
import zlib
from typing import Literal

import httpx2
import numpy as np
import png
import shapely
from numpy.typing import NDArray
from pydantic import BaseModel

from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult, extent, half_size
from geoai.sources.http import SourceError, fetch

SOURCE = Source(
    "Krajowa Integracja Uzbrojenia Terenu, GUGiK",
    "https://mapy.geoportal.gov.pl/",
    "warunki podaje powiat",
)
NAME = "KIUT"
NEARBY_M = 20
PIXEL_M = 0.2
"""Powyżej skali 1:1000 (0,28 m na piksel) usługa nic nie rysuje."""
MAX_PIXELS = 2048
MIN_LINE_PIXELS = 10
TIMEOUT_S = 20

Medium = Literal["water", "sewage", "power", "gas"]
LAYERS: dict[Medium, str] = {
    "water": "przewod_wodociagowy",
    "sewage": "przewod_kanalizacyjny",
    "power": "przewod_elektroenergetyczny",
    "gas": "przewod_gazowy",
}


class UtilityFacts(BaseModel):
    found: list[Medium]
    """Sieci narysowane na działce lub do 20 m od niej."""
    failed: list[Medium]


def read_png(content: bytes, pixels: int) -> NDArray[np.uint8]:
    """Kwadratowy obraz RGBA. Dekoder jest w czystym Pythonie, bo obrazy dają obce serwery."""
    try:
        reader = png.Reader(bytes=content)
        reader.preamble()
        # Rozmiar sprawdzamy przed rozpakowaniem, żeby mały plik nie zajął całej pamięci.
        if (reader.width, reader.height) != (pixels, pixels):
            raise SourceError(NAME, "obraz o złym rozmiarze")
        _, _, rows, _ = reader.asRGBA8()
        data = b"".join(bytes(row) for row in rows)
        return np.frombuffer(data, np.uint8).reshape(pixels, pixels, 4)
    except (png.Error, zlib.error, EOFError, ValueError) as error:
        raise SourceError(NAME, f"nieoczekiwana odpowiedź: {content[:100]!r}") from error


async def _is_drawn(http: httpx2.AsyncClient, url: str, layer: str, parcel: ParcelGeometry) -> bool:
    pixels = int(2 * (half_size(parcel) + NEARBY_M) / PIXEL_M) + 1
    if pixels > MAX_PIXELS:
        raise SourceError(NAME, "działka za duża")
    west, south, east, north = extent(parcel, pixels * PIXEL_M / 2)
    response = await fetch(
        http,
        NAME,
        url,
        {
            "service": "WMS",
            "version": "1.3.0",
            "request": "GetMap",
            "layers": layer,
            "styles": "",
            "crs": "EPSG:2180",
            "bbox": f"{south:.2f},{west:.2f},{north:.2f},{east:.2f}",
            "width": str(pixels),
            "height": str(pixels),
            "format": "image/png",
            "transparent": "TRUE",
        },
        timeout=TIMEOUT_S,
        # Niedziałający serwer powiatu milczy do końca limitu, druga próba nic nie daje.
        attempts=1,
    )
    image = await asyncio.to_thread(read_png, response.content, pixels)
    # Białe jest tło i otoczka napisów.
    drawn = (image[..., 3] > 128) & (image[..., :3].min(axis=2) < 230)
    rows, columns = np.nonzero(drawn)
    x = west + (columns + 0.5) * PIXEL_M
    y = north - (rows + 0.5) * PIXEL_M
    near = shapely.intersects_xy(parcel.buffer(NEARBY_M), x, y)
    return int(near.sum()) >= MIN_LINE_PIXELS


async def utilities(
    http: httpx2.AsyncClient, url: str, parcel: ParcelGeometry
) -> SourceResult[UtilityFacts]:
    found: list[Medium] = []
    failed: list[Medium] = []
    results = await asyncio.gather(
        *(_is_drawn(http, url, layer, parcel) for layer in LAYERS.values()),
        return_exceptions=True,
    )
    for medium, result in zip(LAYERS, results, strict=True):
        if isinstance(result, SourceError):
            failed.append(medium)
        elif isinstance(result, BaseException):
            raise result
        elif result:
            found.append(medium)
    if len(failed) == len(LAYERS):
        raise SourceError(NAME, "żadna warstwa nie odpowiedziała")
    # Pusty obraz wygląda tak samo, gdy sieci nie ma i gdy powiat jej nie udostępnia.
    return SourceResult(
        state="ok" if found else "no_coverage", data=UtilityFacts(found=found, failed=failed)
    )
