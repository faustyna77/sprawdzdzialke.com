import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, parcelById, search } from "./api";

afterEach(() => vi.restoreAllMocks());

const respond = (status: number, body: unknown = {}) =>
  vi.spyOn(globalThis, "fetch").mockResolvedValue(Response.json(body, { status }));

describe("klient API", () => {
  it("koduje ukośnik w identyfikatorze działki", async () => {
    const fetchMock = respond(200);

    await parcelById("181707_4.0003.278/2");

    expect(fetchMock.mock.calls[0]?.[0]).toBe("/api/parcels?id=181707_4.0003.278%2F2");
  });

  it.each([
    [404, "not_found"],
    [422, "invalid"],
    [500, "unavailable"],
    [503, "unavailable"],
  ] as const)("zamienia status %i na %s", async (status, kind) => {
    respond(status);

    await expect(search("Zagórz 278/2")).rejects.toMatchObject({ kind });
  });

  it("traktuje błąd sieci jako niedostępność", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("fetch failed"));

    await expect(search("Zagórz")).rejects.toEqual(new ApiError("unavailable"));
  });

  it("przepuszcza anulowanie, żeby nie pokazywać go jako awarii", async () => {
    const abort = new DOMException("aborted", "AbortError");
    vi.spyOn(globalThis, "fetch").mockRejectedValue(abort);

    await expect(search("Zagórz", AbortSignal.abort())).rejects.toBe(abort);
  });
});
