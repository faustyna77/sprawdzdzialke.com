import type { NextRequest } from "next/server";

import { safePath } from "@/lib/paths";
import { auth, AuthUnavailable, type Tokens } from "@/lib/server/auth";
import { isSameOrigin, problem } from "@/lib/server/http";
import { accessToken, clearSession, saveSession } from "@/lib/server/session";

type Fields = Record<string, string>;

const MIN_PASSWORD = 10;
const MAX_FIELD = 500;

const done = () => new Response(null, { status: 204 });
const tooMany = () => problem("too_many", 429);

function unexpected(reply: { status: number; code: string }) {
  console.error("Nieoczekiwana odpowiedź serwera logowania", reply.status, reply.code);
  return problem("unavailable", 503);
}

const actions: Record<string, (fields: Fields) => Promise<Response>> = {
  async rejestracja({ email = "", password = "", next = "" }) {
    const origin = process.env.APP_URL;
    if (!origin) throw new AuthUnavailable("Brak zmiennej APP_URL");
    const reply = await auth.signUp(email, password, new URL(safePath(next, origin), origin).href);
    // Limit wysyłki dotyczy tylko istniejących kont, więc zdradzałby, kto je ma.
    if (reply.ok || reply.code === "over_email_send_rate_limit") return done();
    if (reply.code === "weak_password") return problem("weak_password", 422);
    if (reply.code === "validation_failed") return problem("invalid_email", 422);
    return reply.status === 429 ? tooMany() : unexpected(reply);
  },

  async logowanie({ email = "", password = "" }) {
    const reply = await auth.signIn(email, password);
    if (reply.ok) {
      await saveSession(reply.body as Tokens);
      return done();
    }
    if (reply.code === "email_not_confirmed") return problem("email_not_confirmed", 403);
    if (reply.status === 429) return tooMany();
    return reply.status === 400 ? problem("invalid_credentials", 403) : unexpected(reply);
  },

  async wylogowanie() {
    try {
      const token = await accessToken();
      if (token) await auth.signOut(token);
    } catch (error) {
      // Na tym urządzeniu wylogowujemy nawet podczas awarii serwera logowania.
      console.error("Nie udało się zamknąć sesji na serwerze", error);
    }
    await clearSession();
    return done();
  },

  async potwierdzenie({ token = "" }) {
    const reply = await auth.verify("email", token);
    if (reply.ok) {
      await saveSession(reply.body as Tokens);
      return done();
    }
    return reply.status === 429 ? tooMany() : problem("link_expired", 410);
  },

  async "reset-hasla"({ email = "" }) {
    const reply = await auth.recover(email);
    if (reply.ok || reply.code === "over_email_send_rate_limit") return done();
    if (reply.code === "validation_failed") return problem("invalid_email", 422);
    return reply.status === 429 ? tooMany() : unexpected(reply);
  },

  async "nowe-haslo"({ token = "", password = "" }) {
    // Link jest jednorazowy, więc za krótkie hasło odrzucamy przed jego użyciem.
    if (password.length < MIN_PASSWORD) return problem("weak_password", 422);
    const verified = await auth.verify("recovery", token);
    if (verified.status === 429) return tooMany();
    if (!verified.ok) return problem("link_expired", 410);
    const tokens = verified.body as Tokens;
    const changed = await auth.setPassword(tokens.access_token, password);
    if (!changed.ok && changed.code !== "same_password") {
      return changed.code === "weak_password"
        ? problem("weak_password_link_used", 410)
        : unexpected(changed);
    }
    // Zmiana hasła w GoTrue zamyka pozostałe sesje, więc zostaje tylko ta.
    await saveSession(tokens);
    return done();
  },

  async "zmiana-hasla"({ current = "", password = "" }) {
    const token = await accessToken();
    const user = token && (await auth.user(token));
    if (!user || !user.ok) return problem("unauthorized", 401);
    const { email } = user.body as { email: string };
    const signedIn = await auth.signIn(email, current);
    if (signedIn.status === 429) return tooMany();
    if (!signedIn.ok) return problem("wrong_password", 403);
    const tokens = signedIn.body as Tokens;
    const changed = await auth.setPassword(tokens.access_token, password);
    if (changed.code === "weak_password") return problem("weak_password", 422);
    if (!changed.ok && changed.code !== "same_password") return unexpected(changed);
    // Zmiana hasła w GoTrue zamyka pozostałe sesje, więc zostaje tylko ta.
    await saveSession(tokens);
    return done();
  },
};

async function readFields(request: Request): Promise<Fields | undefined> {
  try {
    const body: unknown = await request.json();
    if (typeof body !== "object" || body === null) return undefined;
    const valid = Object.values(body).every(
      (value) => typeof value === "string" && value.length <= MAX_FIELD,
    );
    return valid ? (body as Fields) : undefined;
  } catch {
    return undefined;
  }
}

export async function POST(request: NextRequest, { params }: RouteContext<"/api/konto/[action]">) {
  const { action } = await params;
  const run = Object.hasOwn(actions, action) ? actions[action] : undefined;
  if (!run) return problem("not_found", 404);
  if (!isSameOrigin(request)) return problem("forbidden", 403);
  const fields = await readFields(request);
  if (!fields) return problem("invalid", 422);
  try {
    return await run(fields);
  } catch (error) {
    if (!(error instanceof AuthUnavailable)) throw error;
    console.error("Logowanie niedostępne", error.message, error.cause ?? "");
    return problem("unavailable", 503);
  }
}
