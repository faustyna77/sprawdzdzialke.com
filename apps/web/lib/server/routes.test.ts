import { expect, it } from "vitest";

import { access } from "./routes";

const ID = "6e33e363-3d90-4256-808d-ae36e397ab2c";

it.each([
  ["GET", "search", "public"],
  ["GET", `reports/${ID}/events`, "private"],
  ["POST", "reports", "private"],
  ["DELETE", `saved-parcels/${ID}`, "private"],
  ["GET", "docs", undefined],
  ["GET", `reports/${ID}/../../docs`, undefined],
  ["POST", "search", undefined],
  ["DELETE", "account", undefined],
])("%s %s: %s", (method, path, expected) => {
  expect(access(method, path)).toBe(expected);
});
