import type { Parcel } from "@/lib/api";
import { formatArea, formatDateTime, formatLength } from "@/lib/format";

export function ParcelFacts({ parcel }: { parcel: Parcel }) {
  const rows = [
    ["Obręb", parcel.region],
    ["Gmina", parcel.commune],
    ["Powiat", parcel.county.replace(/^powiat /, "")],
    ["Powierzchnia", formatArea(parcel.area_m2)],
    ["Obwód", formatLength(parcel.perimeter_m)],
    ["Wymiary", `${formatLength(parcel.length_m)} × ${formatLength(parcel.width_m)}`],
    ["Identyfikator", parcel.id],
  ] as const;
  return (
    <>
      <dl className="mt-3 divide-y divide-line border-y border-line tabular-nums">
        {rows.map(([label, value]) => (
          <div key={label} className="flex justify-between gap-4 py-2">
            <dt className="text-muted">{label}</dt>
            <dd className="text-right font-semibold break-all">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-3 text-sm text-muted">
        Wymiary liczymy z granic na mapie, więc powierzchnia może różnić się od tej w ewidencji.
        „Wymiary” to boki najmniejszego prostokąta, w którym mieści się działka.
      </p>
      <p className="mt-2 text-sm text-muted">
        Źródło: {parcel.source.name}, pobrano {formatDateTime(parcel.source.fetched_at)}. Rejestr
        nie podaje daty aktualności danych.
      </p>
    </>
  );
}
