import type { NextRequest } from "next/server";

import { AuthUnavailable } from "@/lib/server/auth";
import { isSameOrigin, problem } from "@/lib/server/http";
import { access } from "@/lib/server/routes";
import { accessToken, clearSession } from "@/lib/server/session";

// Dłużej niż dwie próby połączenia API z rejestrem.
const TIMEOUT_MS = 20_000;
const MAX_BODY = 10_000;
// Strumień postępu API zamyka po 240 s.
export const maxDuration = 300;

async function proxy(request: NextRequest, { params }: RouteContext<"/api/[...path]">) {
  const path = (await params).path.join("/");
  const allowed = access(request.method, path);
  if (!allowed) return problem("not_found", 404);
  if (request.method !== "GET" && !isSameOrigin(request)) return problem("forbidden", 403);
  if (!process.env.API_URL) {
    console.error("Brak zmiennej API_URL");
    return problem("source_unavailable", 503);
  }

  const stream = path.endsWith("/events");
  const url = new URL(`/${path}`, process.env.API_URL);
  url.search = request.nextUrl.search;
  try {
    const headers = new Headers();
    if (allowed === "private") {
      const token = await accessToken();
      if (!token) return problem("unauthorized", 401);
      headers.set("authorization", `Bearer ${token}`);
    }
    let body: string | undefined;
    if (request.method === "POST") {
      body = await request.text();
      if (body.length > MAX_BODY) return problem("invalid", 422);
      headers.set("content-type", "application/json");
    }
    const response = await fetch(url, {
      method: request.method,
      headers,
      body,
      cache: "no-store",
      signal: stream
        ? request.signal
        : AbortSignal.any([request.signal, AbortSignal.timeout(TIMEOUT_MS)]),
    });
    // Po usunięciu konta albo wylogowaniu na innym urządzeniu token jest bezużyteczny.
    if (response.status === 401 || (path === "account/delete" && response.ok)) {
      await clearSession();
    }
    return new Response(response.body, {
      status: response.status,
      headers: {
        "content-type": response.headers.get("content-type") ?? "application/json",
        // no-transform wyłącza kompresję, która wstrzymywałaby zdarzenia.
        "cache-control": "no-store, no-transform",
      },
    });
  } catch (error) {
    if (error instanceof AuthUnavailable) {
      console.error("Logowanie niedostępne", error.message, error.cause ?? "");
      return problem("auth_unavailable", 503);
    }
    if (!request.signal.aborted) console.error("API nie odpowiada", error);
    return problem("source_unavailable", 503);
  }
}

export { proxy as DELETE, proxy as GET, proxy as POST };
