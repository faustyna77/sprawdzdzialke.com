import type { ParcelOption, Place, SearchResults } from "@/lib/api";

export type Choice = { type: "parcel"; parcel: ParcelOption } | { type: "place"; place: Place };

const PLACE_KIND = { address: "Adres", street: "Ulica", city: "Miejscowość" } as const;

const rowClass =
  "block min-h-11 w-full cursor-pointer px-3 py-2 text-left hover:bg-background focus-visible:-outline-offset-2";

export function ResultList({
  results,
  onChoose,
}: {
  results: SearchResults;
  onChoose: (choice: Choice) => void;
}) {
  const hidden = results.parcels_total - results.parcels.length;
  return (
    <>
      <ul className="divide-y divide-line rounded-md border border-line bg-surface">
        {results.places.map((place) => (
          <li key={`${place.label}-${place.lon}-${place.lat}`}>
            <button
              type="button"
              className={rowClass}
              onClick={() => onChoose({ type: "place", place })}
            >
              <span className="block font-semibold">{place.label}</span>
              <span className="block text-sm text-muted">{PLACE_KIND[place.kind]}</span>
            </button>
          </li>
        ))}
        {results.parcels.map((parcel) => (
          <li key={parcel.id}>
            <button
              type="button"
              className={rowClass}
              onClick={() => onChoose({ type: "parcel", parcel })}
            >
              <span className="block font-semibold">
                Działka {parcel.number}, obręb {parcel.region}
              </span>
              <span className="block text-sm text-muted">
                {parcel.commune}, {parcel.county}, {parcel.voivodeship}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {hidden > 0 && (
        <p className="mt-2 text-sm text-muted">
          Pokazujemy {results.parcels.length} z {results.parcels_total} działek. Jeśli nie ma
          Twojej, wpisz pełny identyfikator albo wskaż ją na mapie.
        </p>
      )}
    </>
  );
}
