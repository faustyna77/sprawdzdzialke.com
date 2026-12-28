export type ApiStatus = "ok" | "unavailable";

const TIMEOUT_MS = 5_000;

/** Sprawdza gotowość API. Brak adresu, błąd i timeout oznaczają niedostępność. */
export async function getApiStatus(apiUrl: string | undefined): Promise<ApiStatus> {
  if (!apiUrl) return "unavailable";
  try {
    const response = await fetch(new URL("/health/ready", apiUrl), {
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
    return response.ok ? "ok" : "unavailable";
  } catch (error) {
    console.error("API nie odpowiada", error);
    return "unavailable";
  }
}
