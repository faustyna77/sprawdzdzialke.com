import { describe, expect, it } from "vitest";

import { parcelFromPath, safePath, withNext } from "./paths";

const ORIGIN = "https://serwis.test";

describe("safePath", () => {
  it.each([
    ["/mapa?id=181707_4.0003.278%2F2", "/mapa?id=181707_4.0003.278%2F2"],
    ["https://serwis.test/mapa?id=1", "/mapa?id=1"],
    ["", "/"],
  ])("zachowuje własny adres %s", (value, expected) => {
    expect(safePath(value, ORIGIN)).toBe(expected);
  });

  it.each([
    "https://zly.test/",
    "//zly.test/mapa",
    "/\\zly.test",
    "\\\\zly.test",
    "javascript:alert(1)",
    "https://serwis.test@zly.test/",
    "http://[",
  ])("odrzuca obcy adres %s", (value) => {
    expect(safePath(value, ORIGIN)).toBe("/");
  });
});

it("działka przechodzi przez adres logowania bez zmian", () => {
  const next = `/mapa?${new URLSearchParams({ id: "181707_4.0003.278/2" })}`;
  const login = new URL(withNext("/logowanie", next), ORIGIN);

  expect(parcelFromPath(safePath(login.searchParams.get("dalej")!, ORIGIN))).toBe(
    "181707_4.0003.278/2",
  );
});
