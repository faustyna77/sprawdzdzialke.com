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

export type ReportStatus = "queued" | "running" | "done" | "failed";

export type Rating = "green" | "yellow" | "red" | "unknown";

export type Risk = {
  id: string;
  title: string;
  rating: Rating;
  summary: string;
  details: string[];
  uncertainty: string;
  next_step: string | null;
  sources: {
    name: string;
    url: string;
    licence: string;
    state: "ok" | "empty_covered" | "no_coverage" | "error";
    fetched_at: string;
    data_date: string | null;
  }[];
};

export type Report = {
  id: string;
  parcel_id: string;
  version: number;
  status: ReportStatus;
  planned_house: string | null;
  error: string | null;
  created_at: string;
  finished_at: string | null;
  steps: { name: string; status: "pending" | "running" | "done" | "no_coverage" | "unavailable" }[];
  result: {
    parcel: Parcel | null;
    /** Puste w trakcie analizy i w raportach sprzed wprowadzenia ocen. */
    assessment: Risk[] | null;
  };
};

export type SavedParcel = {
  id: string;
  parcel_id: string;
  parcel: Parcel | null;
  reports: { id: string; version: number; status: ReportStatus; created_at: string }[];
};

export type Account = { email: string; reports_used: number; reports_limit: number };

const KINDS = {
  401: "unauthorized",
  403: "forbidden",
  404: "not_found",
  409: "conflict",
  410: "expired",
  422: "invalid",
  429: "limit",
} as const;

export type ApiErrorKind = (typeof KINDS)[keyof typeof KINDS] | "unavailable";

export class ApiError extends Error {
  constructor(
    readonly kind: ApiErrorKind,
    /** Dokładniejszy powód podany przez serwer. */
    readonly detail = "",
  ) {
    super(detail || kind);
    this.name = "ApiError";
  }
}

async function send(path: string, init: RequestInit): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, init);
  } catch (error) {
    if (init.signal?.aborted) throw error;
    throw new ApiError("unavailable");
  }
  if (response.ok) return response;
  // Każda nieznana awaria to brak wiedzy, a nie brak danych.
  const kind = KINDS[response.status as keyof typeof KINDS] ?? "unavailable";
  const body = (await response.json().catch(() => ({}))) as { detail?: unknown };
  throw new ApiError(kind, typeof body.detail === "string" ? body.detail : "");
}

async function get<T>(path: string, params: Record<string, string>, signal?: AbortSignal) {
  const query = new URLSearchParams(params).toString();
  const response = await send(query ? `${path}?${query}` : path, { signal });
  return (await response.json()) as T;
}

const post = (path: string, body: object = {}) =>
  send(path, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });

export const search = (q: string, signal?: AbortSignal) =>
  get<SearchResults>("search", { q }, signal);

export const parcelById = (id: string, signal?: AbortSignal) =>
  get<Parcel>("parcels", { id }, signal);

export const parcelAt = (lon: number, lat: number, signal?: AbortSignal) =>
  get<Parcel>("parcels/at", { lon: String(lon), lat: String(lat) }, signal);

export async function createReport(parcelId: string, plannedHouse: string): Promise<string> {
  const response = await post("reports", { parcel_id: parcelId, planned_house: plannedHouse });
  return ((await response.json()) as { id: string }).id;
}

export const getReport = (id: string, signal?: AbortSignal) =>
  get<Report>(`reports/${id}`, {}, signal);

export const reportEventsUrl = (id: string) => `/api/reports/${id}/events`;

export const retryReport = (id: string) => post(`reports/${id}/retry`);

export const deleteReport = (id: string) => send(`reports/${id}`, { method: "DELETE" });

export const savedParcels = (signal?: AbortSignal) =>
  get<SavedParcel[]>("saved-parcels", {}, signal);

export const deleteSavedParcel = (id: string) => send(`saved-parcels/${id}`, { method: "DELETE" });

export const getAccount = (signal?: AbortSignal) => get<Account>("account", {}, signal);

export const deleteAccount = (password: string) => post("account/delete", { password });

/** Operacje na koncie: rejestracja, logowanie, hasło. */
export const accountAction = (action: string, fields: Record<string, string> = {}) =>
  post(`konto/${action}`, fields);
