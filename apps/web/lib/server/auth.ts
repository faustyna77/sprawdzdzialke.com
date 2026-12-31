/** Rozmowa z serwerem logowania (GoTrue, czyli Supabase Auth). Tylko po stronie serwera. */

const TIMEOUT_MS = 10_000;

export type Tokens = { access_token: string; refresh_token: string; expires_in: number };

type Reply = { ok: boolean; status: number; code: string; body: unknown };

export class AuthUnavailable extends Error {}

async function call(
  method: string,
  path: string,
  { body, token }: { body?: unknown; token?: string } = {},
): Promise<Reply> {
  const base = process.env.AUTH_URL;
  if (!base) throw new AuthUnavailable("Brak zmiennej AUTH_URL");
  let response: Response;
  let parsed: unknown;
  try {
    response = await fetch(base.replace(/\/$/, "") + path, {
      method,
      cache: "no-store",
      signal: AbortSignal.timeout(TIMEOUT_MS),
      headers: {
        apikey: process.env.AUTH_KEY ?? "",
        "content-type": "application/json",
        ...(token && { authorization: `Bearer ${token}` }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const text = await response.text();
    parsed = text ? JSON.parse(text) : {};
  } catch (error) {
    throw new AuthUnavailable("Serwer logowania nie odpowiada", { cause: error });
  }
  if (response.status >= 500) throw new AuthUnavailable(`HTTP ${response.status}`);
  const code = (parsed as { error_code?: string }).error_code ?? "";
  return { ok: response.ok, status: response.status, code, body: parsed };
}

const query = (params: Record<string, string>) => `?${new URLSearchParams(params)}`;

export const auth = {
  signUp: (email: string, password: string, redirectTo: string) =>
    call("POST", `/signup${query({ redirect_to: redirectTo })}`, { body: { email, password } }),
  signIn: (email: string, password: string) =>
    call("POST", "/token?grant_type=password", { body: { email, password } }),
  refresh: (refresh_token: string) =>
    call("POST", "/token?grant_type=refresh_token", { body: { refresh_token } }),
  verify: (type: "email" | "recovery", token_hash: string) =>
    call("POST", "/verify", { body: { type, token_hash } }),
  recover: (email: string) => call("POST", "/recover", { body: { email } }),
  user: (token: string) => call("GET", "/user", { token }),
  setPassword: (token: string, password: string) =>
    call("PUT", "/user", { token, body: { password } }),
  signOut: (token: string) => call("POST", "/logout?scope=local", { token }),
};
