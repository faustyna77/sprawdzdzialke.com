"""BDOT10k GUGiK: import paczek powiatowych i wyszukiwanie wokół działki.

Import powiatów: python -m geoai.sources.bdot 1817 1863
"""

import logging
import re
import sys
import tempfile
import zipfile
from collections.abc import Iterator
from datetime import date
from email.utils import parsedate_to_datetime
from typing import IO

import httpx2
from defusedxml.ElementTree import iterparse
from sqlalchemy import Engine, text

from geoai.db import get_engine
from geoai.gis import ParcelGeometry
from geoai.sources.base import Source, SourceResult
from geoai.sources.http import SourceError
from geoai.sources.topo import NEARBY_M, Feature, Kind, TopoFacts, nearest

logger = logging.getLogger(__name__)

SOURCE = Source(
    "Baza Danych Obiektów Topograficznych BDOT10k, GUGiK",
    "https://www.geoportal.gov.pl/pl/dane/baza-danych-obiektow-topograficznych-bdot10k/",
    "dane otwarte GUGiK",
)
NAME = "BDOT10k"
PACKAGE_URL = "https://opendata.geoportal.gov.pl/bdot10k/schemat2021/{voivodeship}/{county}_GML.zip"
CLASSES: dict[str, Kind] = {
    "OT_SKDR_L": "road",
    "OT_SWRS_L": "water",
    "OT_SWRM_L": "water",
    "OT_SWKN_L": "water",
    "OT_SULN_L": "power",
    "OT_SUPR_L": "pipe",
}
GML = "{http://www.opengis.net/gml/3.2}"
BATCH = 2000


def _label(kind: Kind, values: dict[str, str]) -> str:
    if kind == "road":
        management = values.get("kategoriaZarzadzania")
        number = values.get("numerDrogi")
        label = f"droga {management}" if management else "droga"
        return f"{label} {number}" if number else label
    if kind == "water":
        return values.get("nazwa") or values.get("rodzaj") or "rów lub ciek bez nazwy"
    if kind == "pipe":
        return f"rurociąg {values.get('rodzaj', '')}".strip()
    return values.get("rodzaj") or "linia"


def read_features(file: IO[bytes], class_name: str) -> Iterator[tuple[Kind, str, str]]:
    """Kolejne obiekty pliku GML: rodzaj, opis i geometria WKT w EPSG:2180."""
    kind = CLASSES[class_name]
    for _, element in iterparse(file, events=("end",)):
        if element.tag.rpartition("}")[2] != class_name:
            continue
        values = {
            child.tag.rpartition("}")[2]: child.text.strip()
            for child in element
            if child.text and child.text.strip()
        }
        curves = list(element.iter(f"{GML}Curve"))
        if not curves or any(curve.get("srsName") != "EPSG:2180" for curve in curves):
            raise SourceError(NAME, f"{class_name}: nieoczekiwana geometria")
        for positions in element.iter(f"{GML}posList"):
            numbers = (positions.text or "").split()
            if len(numbers) < 4 or len(numbers) % 2:
                raise SourceError(NAME, f"{class_name}: niepełna geometria")
            pairs = zip(numbers[::2], numbers[1::2], strict=True)
            wkt = ", ".join(f"{float(x)} {float(y)}" for x, y in pairs)
            yield kind, _label(kind, values), f"LINESTRING({wkt})"
        element.clear()


def import_package(engine: Engine, county: str, package: IO[bytes], data_date: date) -> int:
    """Zastępuje dane powiatu w jednej transakcji, więc raport nie zobaczy połowy importu."""
    insert = text("""
        INSERT INTO app.bdot_features (county, kind, label, geom)
        VALUES (:county, :kind, :label, ST_GeomFromText(:wkt, 2180))
    """)
    count = 0
    with zipfile.ZipFile(package) as archive, engine.begin() as connection:
        connection.execute(
            text("DELETE FROM app.bdot_counties WHERE county = :county"), {"county": county}
        )
        connection.execute(
            text("INSERT INTO app.bdot_counties (county, data_date) VALUES (:county, :date)"),
            {"county": county, "date": data_date},
        )
        for class_name in CLASSES:
            names = [name for name in archive.namelist() if name.endswith(f"__{class_name}.xml")]
            if len(names) != 1:
                raise SourceError(NAME, f"brak {class_name} w paczce {county}")
            batch = []
            with archive.open(names[0]) as file:
                for kind, label, wkt in read_features(file, class_name):
                    batch.append({"county": county, "kind": kind, "label": label, "wkt": wkt})
                    if len(batch) == BATCH:
                        connection.execute(insert, batch)
                        count += len(batch)
                        batch = []
            if batch:
                connection.execute(insert, batch)
                count += len(batch)
    return count


def import_county(engine: Engine, county: str) -> int:
    url = PACKAGE_URL.format(voivodeship=county[:2], county=county)
    with (
        tempfile.TemporaryFile() as package,
        httpx2.stream("GET", url, timeout=60, follow_redirects=True) as response,
    ):
        if not response.is_success:
            raise SourceError(NAME, f"HTTP {response.status_code}")
        for chunk in response.iter_bytes():
            package.write(chunk)
        modified = parsedate_to_datetime(response.headers["last-modified"]).date()
        return import_package(engine, county, package, modified)


def surroundings(engine: Engine, parcel_id: str, parcel: ParcelGeometry) -> SourceResult[TopoFacts]:
    with engine.connect() as connection:
        data_date = connection.execute(
            text("SELECT data_date FROM app.bdot_counties WHERE county = :county"),
            {"county": parcel_id[:4]},
        ).scalar_one_or_none()
        if data_date is None:
            return SourceResult(state="no_coverage")
        rows = connection.execute(
            text("""
                SELECT kind, label, ST_Distance(geom, parcel) AS distance
                FROM app.bdot_features, ST_GeomFromText(:wkt, 2180) AS parcel
                WHERE ST_DWithin(geom, parcel, :radius)
            """),
            {"wkt": parcel.wkt, "radius": max(NEARBY_M.values())},
        ).all()
    facts = nearest(
        [Feature(kind=row.kind, label=row.label, distance_m=row.distance) for row in rows]
    )
    return SourceResult(
        state="ok" if facts.features else "empty_covered",
        data=facts,
        data_date=data_date.isoformat(),
    )


def main(counties: list[str]) -> None:
    if not counties or any(not re.fullmatch(r"\d{4}", county) for county in counties):
        sys.exit("Podaj czterocyfrowe kody TERYT powiatów, np. 1817 1863")
    for county in counties:
        count = import_county(get_engine(), county)
        logger.info("Powiat %s: %s obiektów", county, count)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    logging.getLogger("httpx2").setLevel(logging.WARNING)
    main(sys.argv[1:])
