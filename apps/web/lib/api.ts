import type { MultiPolygon, Polygon } from "geojson";

export type ParcelOption = {
  id: string;
  number: string;
  region: string;
  commune: string;
  county: string;
  voivodeship: string;
};

export type Parcel = ParcelOption & {
  commune_teryt: string;
  area_m2: number;
  perimeter_m: number;
  length_m: number;
  width_m: number;
  geometry: Polygon | MultiPolygon;
  bbox: [number, number, number, number];
  source: { name: string; url: string; fetched_at: string; data_date: null };
};

export type Place = {
  kind: "address" | "street" | "city";
  label: string;
  lon: number;
  lat: number;
};

export type SearchResults = {
  parcels: ParcelOption[];
  parcels_total: number;
  places: Place[];
  unavailable: ("parcels" | "places")[];
};

export type ApiErrorKind = "not_found" | "invalid" | "unavailable";

export class ApiError extends Error {
  constructor(readonly kind: ApiErrorKind) {
    super(kind);
    this.name = "ApiError";
  }
}

async function get<T>(
  path: string,
  params: Record<string, string>,
  signal?: AbortSignal,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}?${new URLSearchParams(params)}`, { signal });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("unavailable");
  }
  if (response.status === 404) throw new ApiError("not_found");
  if (response.status === 422) throw new ApiError("invalid");
  // Każda inna awaria to brak wiedzy, a nie brak działki.
  if (!response.ok) throw new ApiError("unavailable");
  return (await response.json()) as T;
}

export const search = (q: string, signal?: AbortSignal) =>
  get<SearchResults>("search", { q }, signal);

export const parcelById = (id: string, signal?: AbortSignal) =>
  get<Parcel>("parcels", { id }, signal);

export const parcelAt = (lon: number, lat: number, signal?: AbortSignal) =>
  get<Parcel>("parcels/at", { lon: String(lon), lat: String(lat) }, signal);
