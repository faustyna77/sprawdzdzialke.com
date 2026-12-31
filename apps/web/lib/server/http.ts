/** Odrzuca żądania zmieniające dane wysłane z cudzej strony. */
export function isSameOrigin(request: Request): boolean {
  const origin = request.headers.get("origin");
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  if (!origin || !host) return false;
  try {
    return new URL(origin).host === host;
  } catch {
    return false;
  }
}

export const problem = (detail: string, status: number) =>
  Response.json({ detail }, { status, headers: { "cache-control": "no-store" } });
