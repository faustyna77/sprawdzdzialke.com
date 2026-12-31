"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";

import { ApiError, createReport } from "@/lib/api";
import { reloadTo } from "@/lib/navigate";
import { withNext } from "@/lib/paths";

import { ErrorNote } from "./account-forms";

export function StartReport({ parcelId, loggedIn }: { parcelId: string; loggedIn: boolean }) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const next = `/mapa?${new URLSearchParams({ id: parcelId, wybrana: "1" })}`;

  if (!loggedIn) {
    return (
      <div className="mt-4">
        <p>Raport zapisujemy na koncie, żeby można było do niego wrócić.</p>
        <Link href={withNext("/rejestracja", next)} className="button-primary mt-3 w-full">
          Załóż konto i wygeneruj raport
        </Link>
        <Link href={withNext("/logowanie", next)} className="button-secondary mt-2 w-full">
          Mam już konto
        </Link>
      </div>
    );
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const house = String(new FormData(event.currentTarget).get("house"));
    setBusy(true);
    setError(undefined);
    try {
      router.push(`/raport/${await createReport(parcelId, house)}`);
    } catch (failure) {
      const kind = failure instanceof ApiError ? failure.kind : "unavailable";
      if (kind === "unauthorized") {
        reloadTo(withNext("/logowanie", next));
        return;
      }
      setError(
        kind === "limit"
          ? "Limit raportów na 30 dni jest wykorzystany. Stan limitu widać na stronie Konto."
          : "Nie udało się zlecić raportu. Spróbuj ponownie za chwilę.",
      );
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="mt-4">
      <label htmlFor="house" className="font-semibold">
        Jaki dom planujesz? (opcjonalnie)
      </label>
      <textarea
        id="house"
        name="house"
        rows={3}
        maxLength={500}
        aria-describedby="house-hint"
        className="mt-1 block w-full rounded-md border border-control bg-surface px-3 py-2"
      />
      <p id="house-hint" className="mt-1 text-sm text-muted">
        Na przykład: parterowy, około 120 m², garaż. Nie podawaj danych osobowych.
      </p>
      {error && (
        <div className="mt-3">
          <ErrorNote>{error}</ErrorNote>
        </div>
      )}
      <button type="submit" className="button-primary mt-3 w-full" disabled={busy}>
        Wygeneruj raport
      </button>
    </form>
  );
}
