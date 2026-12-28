import { afterEach, describe, expect, it, vi } from "vitest";

import { getApiStatus } from "./api-status";

afterEach(() => vi.restoreAllMocks());

describe("getApiStatus", () => {
  it("pyta o gotowość i zwraca ok", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}"));

    expect(await getApiStatus("http://api:8000")).toBe("ok");
    expect(String(fetchMock.mock.calls[0]?.[0])).toBe("http://api:8000/health/ready");
  });

  it("traktuje 503 jako niedostępność", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 503 }));

    expect(await getApiStatus("http://api:8000")).toBe("unavailable");
  });

  it("traktuje błąd sieci jako niedostępność", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("fetch failed"));

    expect(await getApiStatus("http://api:8000")).toBe("unavailable");
  });

  it("nie wysyła żądania bez adresu API", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch");

    expect(await getApiStatus(undefined)).toBe("unavailable");
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
