"use client";

import { useId, useRef, useState, type ReactNode } from "react";

import { ErrorNote } from "./account-forms";

/** Przycisk nieodwracalnej operacji z oknem potwierdzenia. */
export function ConfirmButton({
  label,
  accessibleLabel,
  title,
  confirm,
  onConfirm,
  children,
}: {
  label: string;
  accessibleLabel?: string;
  title: string;
  confirm: string;
  /** Zwraca treść błędu albo undefined, gdy się udało. */
  onConfirm: (fields: FormData) => Promise<string | undefined>;
  children: ReactNode;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  return (
    <>
      <button
        type="button"
        className="button-secondary"
        aria-label={accessibleLabel}
        onClick={() => {
          setError(undefined);
          dialog.current?.showModal();
        }}
      >
        {label}
      </button>
      <dialog
        ref={dialog}
        aria-labelledby={titleId}
        className="m-auto w-[calc(100%-2rem)] max-w-md rounded-md bg-surface p-6 text-foreground backdrop:bg-foreground/50"
      >
        <form
          method="post"
          onSubmit={async (event) => {
            event.preventDefault();
            const form = event.currentTarget;
            setBusy(true);
            const problem = await onConfirm(new FormData(form));
            setBusy(false);
            setError(problem);
            if (!problem) dialog.current?.close();
          }}
        >
          <h2 id={titleId} className="text-xl font-semibold">
            {title}
          </h2>
          <div className="mt-2 space-y-4">
            {children}
            {error && <ErrorNote>{error}</ErrorNote>}
          </div>
          <div className="mt-6 flex flex-wrap gap-2">
            <button
              type="button"
              className="button-secondary"
              onClick={() => dialog.current?.close()}
            >
              Anuluj
            </button>
            <button type="submit" className="button-danger" disabled={busy}>
              {confirm}
            </button>
          </div>
        </form>
      </dialog>
    </>
  );
}
