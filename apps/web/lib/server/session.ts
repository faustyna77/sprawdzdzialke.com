import { cookies } from "next/headers";

import { auth, AuthUnavailable, type Tokens } from "./auth";

const ACCESS = "dostep";
const REFRESH = "sesja";
const REFRESH_MAX_AGE_S = 60 * 60 * 24 * 30;
/** Token odnawiamy trochę przed końcem ważności. */
const EXPIRY_MARGIN_S = 60;

// Skrypt na stronie nie może odczytać tokenów.
const options = () => ({
  httpOnly: true,
  sameSite: "lax" as const,
  secure: !!process.env.APP_URL?.startsWith("https:"),
  path: "/",
});

export async function saveSession(tokens: Tokens) {
  const jar = await cookies();
  jar.set(ACCESS, tokens.access_token, {
    ...options(),
    maxAge: Math.max(tokens.expires_in - EXPIRY_MARGIN_S, 1),
  });
  jar.set(REFRESH, tokens.refresh_token, { ...options(), maxAge: REFRESH_MAX_AGE_S });
}

export async function clearSession() {
  const jar = await cookies();
  jar.delete(ACCESS);
  jar.delete(REFRESH);
}

/** Wystarcza do wyglądu nagłówka. O dostępie do danych rozstrzyga API. */
export const hasSession = async () => (await cookies()).has(REFRESH);

/** Ważny token albo undefined, gdy trzeba się zalogować. Awaria to wyjątek, nie wylogowanie. */
export async function accessToken(): Promise<string | undefined> {
  const jar = await cookies();
  const access = jar.get(ACCESS)?.value;
  if (access) return access;
  const refresh = jar.get(REFRESH)?.value;
  if (!refresh) return undefined;

  const reply = await auth.refresh(refresh);
  if (reply.status === 429) throw new AuthUnavailable("Zbyt wiele odnowień sesji");
  if (!reply.ok) {
    await clearSession();
    return undefined;
  }
  const tokens = reply.body as Tokens;
  await saveSession(tokens);
  return tokens.access_token;
}
