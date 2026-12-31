"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState, type FormEvent, type ReactNode } from "react";

import { accountAction, ApiError } from "@/lib/api";
import { reloadTo } from "@/lib/navigate";
import { withNext } from "@/lib/paths";

const MESSAGES: Record<string, string> = {
  invalid_credentials: "E-mail lub hasło się nie zgadza.",
  email_not_confirmed:
    "Najpierw potwierdź adres e-mail. Link jest w wiadomości wysłanej po założeniu konta.",
  invalid_email: "Sprawdź adres e-mail. Powinien wyglądać tak: jan@przyklad.pl.",
  weak_password: "Hasło musi mieć co najmniej 10 znaków i nie może być zbyt proste.",
  weak_password_link_used: "To hasło jest zbyt proste. Poproś o nowy link i wybierz inne.",
  wrong_password: "Obecne hasło się nie zgadza.",
  link_expired: "Ten link wygasł albo został już użyty.",
  unauthorized: "Sesja wygasła. Zaloguj się ponownie.",
  too_many: "Zbyt wiele prób. Odczekaj kilka minut.",
};

const errorMessage = (error: unknown) =>
  (error instanceof ApiError && MESSAGES[error.detail]) ||
  "Nie udało się. Serwer logowania nie odpowiada, spróbuj za chwilę.";

export function Field({
  label,
  hint,
  ...input
}: { label: string; hint?: string } & React.ComponentProps<"input">) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="font-semibold">
        {label}
      </label>
      <input
        id={id}
        required
        aria-describedby={hint ? `${id}-hint` : undefined}
        className="mt-1 block min-h-11 w-full rounded-md border border-control bg-surface px-3"
        {...input}
      />
      {hint && (
        <p id={`${id}-hint`} className="mt-1 text-sm text-muted">
          {hint}
        </p>
      )}
    </div>
  );
}

const Email = () => (
  <Field label="E-mail" name="email" type="email" autoComplete="email" maxLength={254} />
);

const NewPassword = ({ label = "Hasło" }: { label?: string }) => (
  <Field
    label={label}
    name="password"
    type="password"
    autoComplete="new-password"
    minLength={10}
    // GoTrue przyjmuje najwyżej 72 bajty.
    maxLength={72}
    hint="Co najmniej 10 znaków."
  />
);

export function ErrorNote({ children }: { children: ReactNode }) {
  return (
    <p role="alert" className="rounded-md border border-control bg-surface p-3 font-semibold">
      {children}
    </p>
  );
}

/** Formularz jednej operacji na koncie. Po sukcesie wywołuje onDone z wpisanymi danymi. */
function ActionForm({
  action,
  submit,
  extra = {},
  onDone,
  children,
}: {
  action: string;
  submit: string;
  extra?: Record<string, string>;
  onDone: (fields: Record<string, string>) => void;
  children?: ReactNode;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function send(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const fields = Object.fromEntries(new FormData(form)) as Record<string, string>;
    setBusy(true);
    setError(undefined);
    try {
      await accountAction(action, { ...fields, ...extra });
      form.reset();
      onDone(fields);
    } catch (failure) {
      setError(errorMessage(failure));
    }
    setBusy(false);
  }

  return (
    // POST, żeby hasło nie trafiło do adresu, gdy formularz wyślemy przed startem skryptów.
    <form method="post" onSubmit={send} className="space-y-4">
      {children}
      {error && <ErrorNote>{error}</ErrorNote>}
      <button type="submit" className="button-primary w-full" disabled={busy}>
        {submit}
      </button>
    </form>
  );
}

/** Komunikat, który zastępuje formularz. Przejmuje fokus, żeby odczytał go czytnik ekranu. */
function Notice({ title, children }: { title: string; children: ReactNode }) {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => heading.current?.focus(), []);
  return (
    <div>
      <h2 ref={heading} tabIndex={-1} className="text-xl font-semibold outline-none">
        {title}
      </h2>
      <div className="mt-2">{children}</div>
    </div>
  );
}

const linkClass = "font-semibold text-accent underline underline-offset-4";

export function LoginForm({ next }: { next: string }) {
  return (
    <>
      <ActionForm
        action="logowanie"
        submit="Zaloguj się"
        onDone={() => reloadTo(next === "/" ? "/moje-dzialki" : next)}
      >
        <Email />
        <Field
          label="Hasło"
          name="password"
          type="password"
          autoComplete="current-password"
          maxLength={72}
        />
      </ActionForm>
      <p className="mt-6">
        <Link href="/reset-hasla" className={linkClass}>
          Nie pamiętam hasła
        </Link>
      </p>
      <p className="mt-3">
        Nie masz konta?{" "}
        <Link href={withNext("/rejestracja", next)} className={linkClass}>
          Załóż konto
        </Link>
      </p>
    </>
  );
}

export function SignupForm({ next }: { next: string }) {
  const [email, setEmail] = useState<string>();
  if (email) {
    return (
      <Notice title="Sprawdź pocztę">
        <p>
          Na adres <strong className="break-all">{email}</strong> wysłaliśmy link, który kończy
          zakładanie konta. Jeśli konto już istnieje, wiadomość nie przyjdzie.
        </p>
        <p className="mt-3">
          <Link href={withNext("/logowanie", next)} className={linkClass}>
            Mam już konto, zaloguj mnie
          </Link>
        </p>
      </Notice>
    );
  }
  return (
    <>
      <ActionForm
        action="rejestracja"
        submit="Załóż konto"
        extra={{ next }}
        onDone={(fields) => setEmail(fields.email)}
      >
        <Email />
        <NewPassword />
      </ActionForm>
      <p className="mt-6">
        Masz już konto?{" "}
        <Link href={withNext("/logowanie", next)} className={linkClass}>
          Zaloguj się
        </Link>
      </p>
    </>
  );
}

export function RecoverForm() {
  const [email, setEmail] = useState<string>();
  if (email) {
    return (
      <Notice title="Sprawdź pocztę">
        <p>
          Jeśli konto <strong className="break-all">{email}</strong> istnieje, wysłaliśmy na nie
          link do ustawienia nowego hasła.
        </p>
      </Notice>
    );
  }
  return (
    <ActionForm
      action="reset-hasla"
      submit="Wyślij link"
      onDone={(fields) => setEmail(fields.email)}
    >
      <Email />
    </ActionForm>
  );
}

/** Link potwierdza dopiero przycisk, bo skanery poczty same otwierają adresy z wiadomości. */
export function ConfirmForm({ token, next }: { token: string; next: string }) {
  return (
    <>
      <ActionForm
        action="potwierdzenie"
        submit="Potwierdź adres"
        extra={{ token }}
        onDone={() => reloadTo(next === "/" ? "/moje-dzialki" : next)}
      />
      <p className="mt-6">
        Link nie działa?{" "}
        <Link href={withNext("/rejestracja", next)} className={linkClass}>
          Podaj te same dane jeszcze raz
        </Link>
        , a wyślemy nowy.
      </p>
    </>
  );
}

export function NewPasswordForm({ token }: { token: string }) {
  return (
    <>
      <ActionForm
        action="nowe-haslo"
        submit="Ustaw hasło"
        extra={{ token }}
        onDone={() => reloadTo("/moje-dzialki")}
      >
        <NewPassword label="Nowe hasło" />
      </ActionForm>
      <p className="mt-6">
        <Link href="/reset-hasla" className={linkClass}>
          Wyślij nowy link
        </Link>
      </p>
    </>
  );
}

export function ChangePasswordForm() {
  const [saved, setSaved] = useState(false);
  return (
    <>
      <ActionForm action="zmiana-hasla" submit="Zmień hasło" onDone={() => setSaved(true)}>
        <Field
          label="Obecne hasło"
          name="current"
          type="password"
          autoComplete="current-password"
          maxLength={72}
        />
        <NewPassword label="Nowe hasło" />
      </ActionForm>
      <p role="status" className="mt-3">
        {saved && "Hasło zmienione. Pozostałe urządzenia zostały wylogowane."}
      </p>
    </>
  );
}
