import type { ReactNode } from "react";

import type { Rating, Risk } from "@/lib/api";
import { formatDate, formatDateTime } from "@/lib/format";

const RATINGS: Record<Rating, { label: string; color: string; icon: ReactNode }> = {
  red: {
    label: "Istotne ograniczenie",
    color: "text-red",
    icon: <path d="M7 1h6l6 6v6l-6 6H7l-6-6V7zM6.5 6.5l7 7m0-7-7 7" />,
  },
  yellow: {
    label: "Wymaga sprawdzenia",
    color: "text-yellow",
    icon: <path d="M10 2 1 18h18zM10 8v5m0 2v.5" />,
  },
  unknown: {
    label: "Brak danych",
    color: "text-unknown",
    icon: (
      <path d="M10 1a9 9 0 1 0 0 18 9 9 0 0 0 0-18M7.5 7.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .8-1 1.7m0 2.5v.5" />
    ),
  },
  green: {
    label: "Bez wykrytych ograniczeń",
    color: "text-green",
    icon: <path d="M10 1a9 9 0 1 0 0 18 9 9 0 0 0 0-18M6 10.5l3 3 5.5-6.5" />,
  },
};
const ORDER: Rating[] = ["red", "yellow", "unknown", "green"];

/** Ocena to zawsze kolor, ikona i podpis razem. */
function RatingLabel({ rating, children }: { rating: Rating; children?: ReactNode }) {
  const { label, color, icon } = RATINGS[rating];
  return (
    <span className={`inline-flex items-center gap-2 font-semibold ${color}`}>
      <svg
        viewBox="0 0 20 20"
        className="size-5 shrink-0"
        fill="none"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden
      >
        {icon}
      </svg>
      <span>
        {label}
        {children}
      </span>
    </span>
  );
}

export function RiskList({ risks }: { risks: Risk[] }) {
  return (
    <section className="mt-8">
      <h2 className="text-xl font-semibold">Oceny ryzyka</h2>
      <ul className="mt-3 flex flex-wrap gap-x-6 gap-y-2">
        {ORDER.map((rating) => {
          const count = risks.filter((risk) => risk.rating === rating).length;
          return (
            count > 0 && (
              <li key={rating}>
                <RatingLabel rating={rating}>: {count}</RatingLabel>
              </li>
            )
          );
        })}
      </ul>
      <p className="mt-3 rounded-md border border-line bg-surface p-4">
        Nie sprawdzamy jeszcze planu miejscowego ani ogólnego. To one rozstrzygają, czy na działce
        wolno postawić dom, więc zapytaj o nie w gminie.
      </p>
      <div className="mt-4 space-y-4">
        {risks.map((risk) => (
          <RiskCard key={risk.id} risk={risk} />
        ))}
      </div>
    </section>
  );
}

function RiskCard({ risk }: { risk: Risk }) {
  return (
    <article className="rounded-md border border-line bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-1">
        <h3 className="text-lg font-semibold">{risk.title}</h3>
        <RatingLabel rating={risk.rating} />
      </div>
      <p className="mt-2">{risk.summary}</p>
      {risk.details.length > 0 && (
        <ul className="mt-2 list-disc space-y-1 pl-5">
          {risk.details.map((detail) => (
            <li key={detail}>{detail}</li>
          ))}
        </ul>
      )}
      {risk.next_step && (
        <p className="mt-3">
          <strong>Co zrobić:</strong> {risk.next_step}
        </p>
      )}
      <details className="mt-2">
        <summary className="inline-flex min-h-11 cursor-pointer items-center font-semibold text-accent underline underline-offset-4">
          Źródła i niepewność<span className="sr-only">: {risk.title}</span>
        </summary>
        <p className="mt-1">{risk.uncertainty}</p>
        <ul className="mt-3 space-y-3 text-sm text-muted">
          {risk.sources.map((source) => (
            <li key={source.name}>
              <a href={source.url} target="_blank" rel="noreferrer" className="underline">
                {source.name}
              </a>
              <br />
              {source.state === "error"
                ? "Nie udało się sprawdzić"
                : source.state === "no_coverage"
                  ? "Brak potwierdzonych danych dla tego miejsca"
                  : `Stan danych: ${source.data_date ? formatDate(source.data_date) : "data nieznana"}`}
              , sprawdzono {formatDateTime(source.fetched_at)}. Licencja: {source.licence}.
            </li>
          ))}
        </ul>
      </details>
    </article>
  );
}
