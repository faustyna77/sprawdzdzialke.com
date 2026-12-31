"use client";

import Link from "next/link";

import { ApiError, deleteSavedParcel, savedParcels, type SavedParcel } from "@/lib/api";
import { formatArea, formatDateTime, parcelNumber } from "@/lib/format";

import { ConfirmButton } from "./confirm-button";
import { LoadState } from "./load-state";
import { ParcelThumbnail } from "./parcel-thumbnail";
import { usePrivateData } from "./use-private-data";

const STATUS = {
  queued: "Czeka w kolejce",
  running: "W trakcie",
  done: "Gotowy",
  failed: "Nie powstał",
} as const;

export function SavedParcels() {
  const { data, failed, reload } = usePrivateData(savedParcels, "/moje-dzialki");
  if (failed || !data) return <LoadState failed={failed} onRetry={reload} />;
  if (data.length === 0) {
    return (
      <>
        <p>Nie masz jeszcze raportów.</p>
        <Link href="/" className="button-primary mt-4">
          Sprawdź działkę
        </Link>
      </>
    );
  }
  return (
    <ul className="space-y-6">
      {data.map((saved) => (
        <SavedParcelItem key={saved.id} saved={saved} onDeleted={reload} />
      ))}
    </ul>
  );
}

function SavedParcelItem({ saved, onDeleted }: { saved: SavedParcel; onDeleted: () => void }) {
  const { parcel, reports } = saved;
  const number = parcelNumber(saved.parcel_id);
  return (
    <li className="rounded-md border border-line bg-surface p-4">
      <div className="flex gap-4">
        {parcel && <ParcelThumbnail parcel={parcel} />}
        <div className="min-w-0">
          <h2 className="text-xl font-semibold">Działka {number}</h2>
          <p className="text-muted">
            {parcel
              ? `Obręb ${parcel.region}, ${formatArea(parcel.area_m2)}`
              : `Identyfikator ${saved.parcel_id}`}
          </p>
        </div>
      </div>
      {reports.length > 0 ? (
        <ul className="mt-4 divide-y divide-line border-y border-line">
          {reports.map((report) => (
            <li key={report.id}>
              <Link
                href={`/raport/${report.id}`}
                className="flex min-h-11 flex-wrap items-center justify-between gap-x-4 py-2"
              >
                <span className="font-semibold text-accent underline underline-offset-4">
                  Raport nr {report.version}
                </span>
                <span className="text-sm text-muted">{formatDateTime(report.created_at)}</span>
                <span>{STATUS[report.status]}</span>
              </Link>
            </li>
          ))}
        </ul>
      ) : (
        <p className="mt-4">Raporty tej działki zostały usunięte.</p>
      )}
      <div className="mt-4 flex flex-wrap gap-2">
        <Link
          href={`/mapa?${new URLSearchParams({ id: saved.parcel_id, wybrana: "1" })}`}
          className="button-secondary"
        >
          Nowy raport
        </Link>
        <ConfirmButton
          label="Usuń działkę"
          accessibleLabel={`Usuń działkę ${number}`}
          title={`Usunąć działkę ${number}?`}
          confirm="Usuń działkę i raporty"
          onConfirm={async () => {
            try {
              await deleteSavedParcel(saved.id);
            } catch (error) {
              if (!(error instanceof ApiError && error.kind === "not_found")) {
                return "Nie udało się usunąć działki. Spróbuj ponownie.";
              }
            }
            onDeleted();
          }}
        >
          <p>Usuniesz też wszystkie jej raporty. Tego nie da się cofnąć.</p>
        </ConfirmButton>
      </div>
    </li>
  );
}
