/** Oczekiwanie na dane konta albo ich brak z powodu awarii. */
export function LoadState({ failed, onRetry }: { failed: boolean; onRetry: () => void }) {
  if (!failed) return <p role="status">Wczytujemy…</p>;
  return (
    <div role="alert">
      <p>Nie udało się wczytać danych. Są zapisane, tylko serwer teraz nie odpowiada.</p>
      <button type="button" className="button-secondary mt-4" onClick={onRetry}>
        Spróbuj ponownie
      </button>
    </div>
  );
}
