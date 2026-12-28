import type { NextRequest } from "next/server";

// Przeglądarka widzi tylko te zasoby API.
const ALLOWED = new Set(["health/ready", "parcels", "parcels/at", "search"]);
// Dłużej niż dwie próby połączenia API z rejestrem.
const TIMEOUT_MS = 20_000;

const unavailable = () => Response.json({ detail: "source_unavailable" }, { status: 503 });

export async function GET(request: NextRequest, { params }: RouteContext<"/api/[...path]">) {
  const path = (await params).path.join("/");
  if (!ALLOWED.has(path)) return Response.json({ detail: "not_found" }, { status: 404 });
  if (!process.env.API_URL) {
    console.error("Brak zmiennej API_URL");
    return unavailable();
  }

  const url = new URL(`/${path}`, process.env.API_URL);
  url.search = request.nextUrl.search;
  try {
    const response = await fetch(url, {
      cache: "no-store",
      signal: AbortSignal.any([request.signal, AbortSignal.timeout(TIMEOUT_MS)]),
    });
    return new Response(response.body, {
      status: response.status,
      headers: {
        "content-type": response.headers.get("content-type") ?? "application/json",
        "cache-control": "no-store",
      },
    });
  } catch (error) {
    if (!request.signal.aborted) console.error("API nie odpowiada", error);
    return unavailable();
  }
}
