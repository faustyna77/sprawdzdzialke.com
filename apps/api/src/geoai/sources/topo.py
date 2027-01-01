"""Obiekty z map topograficznych wokół działki, wspólne dla BDOT10k i OSM."""

from typing import Literal

from pydantic import BaseModel

Kind = Literal["road", "water", "power", "pipe"]
NEARBY_M: dict[Kind, int] = {"road": 25, "water": 100, "power": 50, "pipe": 50}
"""Od granicy działki do osi obiektu."""
MAX_PER_KIND = 5


class Feature(BaseModel):
    kind: Kind
    label: str
    distance_m: float


class TopoFacts(BaseModel):
    features: list[Feature]

    def of(self, kind: Kind) -> list[Feature]:
        return [feature for feature in self.features if feature.kind == kind]


def nearest(features: list[Feature]) -> TopoFacts:
    """Najbliższe obiekty każdego rodzaju, bez powtórzeń tej samej drogi z kilku odcinków."""
    chosen: dict[tuple[Kind, str], Feature] = {}
    for feature in sorted(features, key=lambda item: item.distance_m):
        if feature.distance_m <= NEARBY_M[feature.kind]:
            chosen.setdefault((feature.kind, feature.label), feature)
    counts: dict[Kind, int] = {}
    kept = []
    for feature in chosen.values():
        counts[feature.kind] = counts.get(feature.kind, 0) + 1
        if counts[feature.kind] <= MAX_PER_KIND:
            kept.append(feature)
    return TopoFacts(features=kept)
