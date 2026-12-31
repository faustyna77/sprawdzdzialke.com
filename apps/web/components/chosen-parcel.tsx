"use client";

import { useEffect, useState } from "react";

import { parcelById, type Parcel } from "@/lib/api";
import { formatArea, parcelNumber } from "@/lib/format";

import { ParcelThumbnail } from "./parcel-thumbnail";

/** Przypomina na ekranach konta, której działki dotyczy raport. */
export function ChosenParcel({ id }: { id: string }) {
  const [parcel, setParcel] = useState<Parcel>();

  useEffect(() => {
    const controller = new AbortController();
    parcelById(id, controller.signal).then(setParcel, () => {
      // Bez rejestru zostaje sam numer. Logowanie ma działać dalej.
    });
    return () => controller.abort();
  }, [id]);

  return (
    <div className="mb-8 flex min-h-22 items-center gap-4 rounded-md border border-line bg-surface p-3">
      {parcel && <ParcelThumbnail parcel={parcel} />}
      <div>
        <p className="text-sm text-muted">Wybrana działka</p>
        <p className="font-semibold">{parcelNumber(id)}</p>
        {parcel && (
          <p className="text-sm text-muted">
            {parcel.commune}, {formatArea(parcel.area_m2)}
          </p>
        )}
      </div>
    </div>
  );
}
