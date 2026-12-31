import type { Position } from "geojson";

import type { Parcel } from "@/lib/api";

const SIZE = 64;
const PADDING = 5;

/** Kształt działki, północ u góry. Numer i wymiary są obok jako tekst. */
export function ParcelThumbnail({ parcel }: { parcel: Pick<Parcel, "geometry" | "bbox"> }) {
  const [west, south, east, north] = parcel.bbox;
  // Stopień długości geograficznej jest krótszy od stopnia szerokości.
  const stretch = Math.cos((((south + north) / 2) * Math.PI) / 180);
  const width = (east - west) * stretch;
  const height = north - south;
  const scale = (SIZE - 2 * PADDING) / Math.max(width, height);
  const left = (SIZE - width * scale) / 2;
  const top = (SIZE - height * scale) / 2;

  const point = ([lon = 0, lat = 0]: Position) =>
    `${(left + (lon - west) * stretch * scale).toFixed(1)},${(top + (north - lat) * scale).toFixed(1)}`;
  const polygons =
    parcel.geometry.type === "Polygon"
      ? [parcel.geometry.coordinates]
      : parcel.geometry.coordinates;
  const path = polygons
    .flat()
    .map((ring) => `M${ring.map(point).join("L")}Z`)
    .join("");

  return (
    <svg
      viewBox={`0 0 ${SIZE} ${SIZE}`}
      className="size-16 shrink-0 rounded-md border border-line bg-background"
      aria-hidden
    >
      <path
        d={path}
        fillRule="evenodd"
        className="fill-parcel/15 stroke-parcel"
        strokeWidth={2}
        strokeLinejoin="round"
      />
    </svg>
  );
}
