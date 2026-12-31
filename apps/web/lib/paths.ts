/** Adres powrotu wewnątrz serwisu. Obcy adres zamienia na stronę główną. */
export function safePath(value: string, origin: string): string {
  try {
    const url = new URL(value || "/", origin);
    return url.origin === new URL(origin).origin ? url.pathname + url.search : "/";
  } catch {
    return "/";
  }
}

export const withNext = (path: string, next: string) =>
  next === "/" ? path : `${path}?${new URLSearchParams({ dalej: next })}`;

/** Identyfikator działki, do której prowadzi adres powrotu. */
export function parcelFromPath(path: string): string | undefined {
  const url = new URL(path, "http://localhost");
  return url.pathname === "/mapa" ? (url.searchParams.get("id") ?? undefined) : undefined;
}

export const first = (value: string | string[] | undefined) =>
  (Array.isArray(value) ? value[0] : value) ?? "";
