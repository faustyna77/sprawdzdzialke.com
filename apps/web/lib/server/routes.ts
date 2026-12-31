const UUID = "[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}";

const PUBLIC = /^GET (?:health\/ready|parcels|parcels\/at|search)$/;
const PRIVATE = new RegExp(
  `^(?:GET (?:account|saved-parcels|reports/${UUID}(?:/events)?)` +
    `|POST (?:reports|reports/${UUID}/retry|account/delete)` +
    `|DELETE (?:reports|saved-parcels)/${UUID})$`,
);

/** Przeglądarka widzi tylko te zasoby API. */
export function access(method: string, path: string): "public" | "private" | undefined {
  const route = `${method} ${path}`;
  if (PUBLIC.test(route)) return "public";
  return PRIVATE.test(route) ? "private" : undefined;
}
