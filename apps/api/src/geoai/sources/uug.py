"""UUG GUGiK: wyszukiwanie adresów, ulic i miejscowości."""

from dataclasses import dataclass
from typing import Literal

import httpx2
from pydantic import BaseModel, ValidationError

from geoai.sources.http import SourceError, fetch_text

SOURCE = "UUG"

PlaceKind = Literal["address", "street", "city"]
_KINDS: dict[str, PlaceKind] = {"address": "address", "street": "street", "city": "city"}


@dataclass(frozen=True)
class Place:
    kind: PlaceKind
    label: str
    x: float
    y: float
    """Współrzędne w EPSG:2180, oś x na wschód."""


class _Result(BaseModel):
    x: float
    y: float
    jednostka: str
    city: str
    street: str | None = None
    number: str | None = None
    code: str | None = None

    def label(self) -> str:
        town = f"{self.code} {self.city}" if self.code else self.city
        # Na wsiach bez ulic numer odnosi się do miejscowości.
        street = self.street or (self.city if self.number else "")
        local = " ".join(part for part in (street, self.number or "") if part)
        # "{Polska,podkarpackie,sanocki,Zagórz}"
        units = self.jednostka.strip("{}").split(",")
        area = f"gm. {units[-1]}, pow. {units[-2]}" if len(units) >= 2 else ""
        return ", ".join(part for part in (local, town, area) if part)


class _Response(BaseModel):
    type: str
    results: dict[str, _Result] | None = None


def parse_places(body: str) -> list[Place]:
    # Błąd zapytania to zwykły tekst wysłany jako application/json z kodem 200.
    try:
        response = _Response.model_validate_json(body)
    except ValidationError as error:
        raise SourceError(SOURCE, "nieoczekiwana odpowiedź") from error
    kind = _KINDS.get(response.type)
    if kind is None:
        return []
    return [Place(kind, r.label(), r.x, r.y) for r in (response.results or {}).values()]


class UugClient:
    def __init__(self, http: httpx2.AsyncClient, url: str) -> None:
        self._http = http
        self._url = url

    async def search(self, text: str) -> list[Place]:
        body = await fetch_text(
            self._http, SOURCE, self._url, {"request": "GetAddress", "address": text}
        )
        return parse_places(body)
