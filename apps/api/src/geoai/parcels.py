import asyncio
from datetime import UTC, datetime
from typing import Annotated, Any, Literal

import httpx2
import shapely
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, StringConstraints

from geoai import gis
from geoai.config import Settings, get_settings
from geoai.sources import uldk, uug
from geoai.sources.http import SourceError

MAX_PARCELS = 50

router = APIRouter(tags=["parcels"])


class SourceInfo(BaseModel):
    name: str
    url: str
    fetched_at: datetime
    data_date: None = None
    """ULDK nie podaje daty aktualności danych."""


class ParcelOption(BaseModel):
    id: str
    number: str
    region: str
    commune: str
    county: str
    voivodeship: str


class Parcel(ParcelOption):
    commune_teryt: str
    area_m2: float
    perimeter_m: float
    length_m: float
    width_m: float
    geometry: dict[str, Any]
    """GeoJSON w WGS 84."""
    bbox: tuple[float, float, float, float]
    source: SourceInfo


class PlaceOption(BaseModel):
    kind: uug.PlaceKind
    label: str
    lon: float
    lat: float


class SearchResponse(BaseModel):
    parcels: list[ParcelOption]
    parcels_total: int
    places: list[PlaceOption]
    unavailable: list[Literal["parcels", "places"]]
    """Rejestry, które nie odpowiedziały. Ich pusta lista nie oznacza braku wyników."""


def _http(request: Request) -> httpx2.AsyncClient:
    client = request.app.state.http
    assert isinstance(client, httpx2.AsyncClient)  # noqa: S101
    return client


Http = Annotated[httpx2.AsyncClient, Depends(_http)]
Config = Annotated[Settings, Depends(get_settings)]


def _uldk(http: Http, settings: Config) -> uldk.UldkClient:
    return uldk.UldkClient(http, settings.uldk_url)


def _uug(http: Http, settings: Config) -> uug.UugClient:
    return uug.UugClient(http, settings.uug_url)


Uldk = Annotated[uldk.UldkClient, Depends(_uldk)]
Uug = Annotated[uug.UugClient, Depends(_uug)]


def _option(summary: uldk.ParcelSummary) -> ParcelOption:
    return ParcelOption(
        id=summary.id,
        number=summary.number,
        region=summary.region,
        commune=summary.commune,
        county=summary.county,
        voivodeship=summary.voivodeship,
    )


def _place(place: uug.Place) -> PlaceOption:
    lon, lat = gis.to_lon_lat(place.x, place.y)
    return PlaceOption(kind=place.kind, label=place.label, lon=lon, lat=lat)


def _parcel(record: uldk.ParcelRecord | None) -> Parcel:
    if record is None:
        raise HTTPException(404, detail="parcel_not_found")
    size = gis.measure(record.geometry)
    geographic = gis.to_wgs84(record.geometry)
    return Parcel(
        **_option(record.summary).model_dump(),
        commune_teryt=record.summary.id.split(".")[0],
        area_m2=round(size.area_m2, 1),
        perimeter_m=round(size.perimeter_m, 1),
        length_m=round(size.length_m, 1),
        width_m=round(size.width_m, 1),
        geometry=shapely.geometry.mapping(geographic),
        bbox=geographic.bounds,
        source=SourceInfo(
            name="ULDK GUGiK", url="https://uldk.gugik.gov.pl/", fetched_at=datetime.now(UTC)
        ),
    )


@router.get("/parcels", responses={404: {}, 503: {}})
async def parcel_by_id(
    client: Uldk,
    # Identyfikator zawiera „/”, dlatego jest parametrem, a nie częścią ścieżki.
    parcel_id: Annotated[str, Query(alias="id", max_length=60, pattern=uldk.PARCEL_ID.pattern)],
) -> Parcel:
    return _parcel(await client.by_id(parcel_id))


@router.get("/parcels/at", responses={404: {}, 503: {}})
async def parcel_at(
    client: Uldk,
    lon: Annotated[float, Query(ge=14, le=24.5)],
    lat: Annotated[float, Query(ge=48.9, le=55)],
) -> Parcel:
    return _parcel(await client.at(lon, lat))


@router.get("/search", responses={503: {}})
async def search(
    parcels_client: Uldk,
    places_client: Uug,
    q: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120), Query()
    ],
) -> SearchResponse:
    if uldk.is_parcel_id(q):
        record = await parcels_client.by_id(q)
        options = [_option(record.summary)] if record else []
        return SearchResponse(
            parcels=options, parcels_total=len(options), places=[], unavailable=[]
        )

    # „Zagórz 5” może być działką albo adresem, więc pytamy oba rejestry.
    parcels, places = await asyncio.gather(
        parcels_client.by_region_and_number(q),
        places_client.search(q),
        return_exceptions=True,
    )
    for result in (parcels, places):
        if isinstance(result, BaseException) and not isinstance(result, SourceError):
            raise result
    if isinstance(parcels, BaseException) and isinstance(places, BaseException):
        raise parcels

    unavailable: list[Literal["parcels", "places"]] = []
    if isinstance(parcels, BaseException):
        unavailable.append("parcels")
        parcels = []
    if isinstance(places, BaseException):
        unavailable.append("places")
        places = []
    return SearchResponse(
        parcels=[_option(parcel) for parcel in parcels[:MAX_PARCELS]],
        parcels_total=len(parcels),
        places=[_place(place) for place in places],
        unavailable=unavailable,
    )
