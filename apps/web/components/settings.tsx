"use client";

import { accountAction, ApiError, deleteAccount, getAccount } from "@/lib/api";
import { reloadTo } from "@/lib/navigate";

import { ChangePasswordForm, Field } from "./account-forms";
import { ConfirmButton } from "./confirm-button";
import { LoadState } from "./load-state";
import { usePrivateData } from "./use-private-data";

const sectionClass = "mt-10 border-t border-line pt-6";

export function Settings() {
  const { data, failed, reload } = usePrivateData(getAccount, "/ustawienia");
  if (failed || !data) return <LoadState failed={failed} onRetry={reload} />;
  return (
    <>
      <dl className="divide-y divide-line border-y border-line tabular-nums">
        <div className="flex justify-between gap-4 py-2">
          <dt className="text-muted">E-mail</dt>
          <dd className="text-right font-semibold break-all">{data.email}</dd>
        </div>
        <div className="flex justify-between gap-4 py-2">
          <dt className="text-muted">Raporty w ostatnich 30 dniach</dt>
          <dd className="text-right font-semibold">
            {data.reports_used} z {data.reports_limit}
          </dd>
        </div>
      </dl>
      <button
        type="button"
        className="button-secondary mt-4"
        onClick={async () => {
          // Ciasteczka usuwa nasz serwer; przy braku sieci strona i tak się przeładuje.
          await accountAction("wylogowanie").catch(() => undefined);
          reloadTo("/");
        }}
      >
        Wyloguj się
      </button>

      <section className={sectionClass}>
        <h2 className="mb-4 text-xl font-semibold">Zmiana hasła</h2>
        <ChangePasswordForm />
      </section>

      <section className={sectionClass}>
        <h2 className="text-xl font-semibold">Usunięcie konta</h2>
        <p className="mt-2 mb-4">
          Usuwa adres e-mail, zapisane działki i wszystkie raporty. Tego nie da się cofnąć.
        </p>
        <ConfirmButton
          label="Usuń konto"
          title="Usunąć konto i wszystkie dane?"
          confirm="Usuń konto na zawsze"
          onConfirm={async (fields) => {
            try {
              await deleteAccount(String(fields.get("password")));
            } catch (error) {
              return error instanceof ApiError && error.detail === "wrong_password"
                ? "Hasło się nie zgadza."
                : "Nie udało się usunąć konta. Spróbuj ponownie za chwilę.";
            }
            reloadTo("/");
          }}
        >
          <p>Potwierdź hasłem. Działki i raporty znikną od razu.</p>
          <Field
            label="Hasło"
            name="password"
            type="password"
            autoComplete="current-password"
            maxLength={72}
          />
        </ConfirmButton>
      </section>
    </>
  );
}
