import { expect, it } from "vitest";

import { isSameOrigin } from "./http";

const request = (headers: Record<string, string>) => new Request("http://web:3000/", { headers });

it.each([
  [{ origin: "https://serwis.test", host: "serwis.test" }, true],
  [{ origin: "https://serwis.test", host: "web:3000", "x-forwarded-host": "serwis.test" }, true],
  [{ origin: "https://zly.test", host: "serwis.test" }, false],
  [{ origin: "null", host: "serwis.test" }, false],
  [{ host: "serwis.test" }, false],
])("sprawdza pochodzenie żądania %#", (headers, expected) => {
  expect(isSameOrigin(request(headers as Record<string, string>))).toBe(expected);
});
