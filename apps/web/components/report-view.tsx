"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import {
  ApiError,
  deleteReport,
  getReport,
  reportEventsUrl,
  retryReport,
  type Report,
} from "@/lib/api";
import { formatDateTime, parcelNumber } from "@/lib/format";
import { reloadTo } from "@/lib/navigate";
import { withNext } from "@/lib/paths";

import { ErrorNote } from "./account-forms";
import { ConfirmButton } from "./confirm-button";
import { ParcelFacts } from "./parcel-facts";
import { RiskList } from "./risk-list";

const RECONNECT_MS = 5_000;

const STEP_NAMES: Record<string, string> = {
  parcel: "Dane działki, GUGiK",
  flood: "Mapy powodziowe, Wody Polskie",
  nature: "Ochrona przyrody, GDOŚ",
  landslide: "Osuwiska, PIG-PIB",
  terrain: "Ukształtowanie terenu, GUGiK",
  utilities: "Sieci uzbrojenia, GUGiK",
  bdot: "Mapa topograficzna, GUGiK",
  osm: "OpenStreetMap",
  assessment: "Ocena ryzyk",
};
const STEP_STATUS = {
  pending: "Czeka",
  running: "Pobieramy",
  done: "Gotowe",
  no_coverage: "Brak danych dla tego miejsca",
  unavailable: "Niedostępne",
} as const;

const HEADLINES = {
  queued: "Raport czeka w kolejce",
  running: "Zbieramy dane",
  done: "Raport gotowy",
  failed: "Raport nie powstał",
} as const;

const FAILURES: Record<string, string> = {
  parcel_not_found: "Rejestr nie zna już tej działki. Mogła zostać podzielona lub połączona.",
  source_unavailable:
    "Rejestr działek nie odpowiedział mimo kilku prób. Ten raport nie zmniejszył Twojego limitu.",
};
const OTHER_FAILURE = "Wystąpił błąd po naszej stronie. Ten raport nie zmniejszył Twojego limitu.";

const isActive = (report: Report) => report.status === "queued" || report.status === "running";

export function ReportView({ id }: { id: string }) {
  const router = useRouter();
  const [report, setReport] = useState<Report>();
  const [missing, setMissing] = useState(false);
  const [offline, setOffline] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const [retryError, setRetryError] = useState<string>();

  useEffect(() => {
    const controller = new AbortController();
    let source: EventSource | undefined;
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function connect() {
      try {
        const loaded = await getReport(id, controller.signal);
        if (controller.signal.aborted) return;
        setOffline(false);
        setReport(loaded);
        if (isActive(loaded)) listen();
      } catch (error) {
        if (controller.signal.aborted) return;
        const kind = error instanceof ApiError ? error.kind : "unavailable";
        if (kind === "unauthorized") {
          reloadTo(withNext("/logowanie", `/raport/${id}`));
        } else if (kind === "not_found" || kind === "invalid") {
          setMissing(true);
        } else {
          setOffline(true);
          timer = setTimeout(connect, RECONNECT_MS);
        }
      }
    }

    function listen() {
      const events = new EventSource(reportEventsUrl(id));
      source = events;
      events.onmessage = (event: MessageEvent<string>) => {
        const update = JSON.parse(event.data) as Report;
        setOffline(false);
        setReport(update);
        if (!isActive(update)) events.close();
      };
      events.onerror = () => {
        setOffline(true);
        // Po odpowiedzi z błędem przeglądarka nie łączy się już sama.
        if (events.readyState === EventSource.CLOSED) timer = setTimeout(connect, RECONNECT_MS);
      };
    }

    void connect();
    return () => {
      controller.abort();
      clearTimeout(timer);
      source?.close();
    };
  }, [id, attempt]);

  if (missing) {
    return (
      <>
        <h1 className="text-3xl font-semibold">Nie ma takiego raportu</h1>
        <p className="mt-3">
          Został usunięty albo należy do innego konta.{" "}
          <Link href="/moje-dzialki" className="font-semibold text-accent underline">
            Przejdź do swoich działek
          </Link>
        </p>
      </>
    );
  }

  const connection = offline && (
    <p className="mt-3">Połączenie przerwane. Łączymy się ponownie.</p>
  );
  if (!report) {
    return (
      <div role="status">
        <h1 className="text-3xl font-semibold">Raport</h1>
        {connection || <p className="mt-3">Wczytujemy raport…</p>}
      </div>
    );
  }

  const { parcel, assessment } = report.result;
  return (
    <>
      <h1 className="text-3xl font-semibold">Działka {parcelNumber(report.parcel_id)}</h1>
      <p className="mt-1 text-muted">
        Raport nr {report.version}, zlecony {formatDateTime(report.created_at)}
      </p>

      <section className="mt-8">
        <div role="status">
          <h2 className="text-xl font-semibold">{HEADLINES[report.status]}</h2>
          {isActive(report) && (
            <p className="mt-2 text-muted">Możesz zamknąć stronę. Raport powstanie w tle.</p>
          )}
          {connection}
        </div>
        {report.status === "failed" && (
          <p className="mt-2">{FAILURES[report.error ?? ""] ?? OTHER_FAILURE}</p>
        )}
        {report.status !== "done" && <Steps report={report} />}
        {report.status === "failed" && report.error !== "parcel_not_found" && (
          <div className="mt-4 space-y-3">
            {retryError && <ErrorNote>{retryError}</ErrorNote>}
            <button
              type="button"
              className="button-primary"
              onClick={async () => {
                setRetryError(undefined);
                try {
                  await retryReport(id);
                } catch (error) {
                  const kind = error instanceof ApiError ? error.kind : "unavailable";
                  // Konflikt oznacza, że raport ruszył już w innej karcie.
                  if (kind !== "conflict" && kind !== "unauthorized") {
                    setRetryError(
                      kind === "limit"
                        ? "Limit raportów na 30 dni jest wykorzystany."
                        : "Nie udało się ponowić. Spróbuj za chwilę.",
                    );
                    return;
                  }
                }
                setAttempt((value) => value + 1);
              }}
            >
              Spróbuj ponownie
            </button>
          </div>
        )}
      </section>

      {assessment && <RiskList risks={assessment} />}
      {parcel && (
        <section className="mt-10">
          <h2 className="text-xl font-semibold">Działka w rejestrze</h2>
          <ParcelFacts parcel={parcel} />
        </section>
      )}
      {report.status === "done" && !assessment && (
        <section className="mt-8 rounded-md border border-line bg-surface p-4">
          <h2 className="font-semibold">Ten raport nie zawiera ocen ryzyka</h2>
          <p className="mt-1">
            Powstał w starszej wersji serwisu. Nie wynika z niego, że działka jest wolna od
            ograniczeń. Zleć nowy raport.
          </p>
        </section>
      )}
      {report.status === "done" && (
        <section className="mt-10">
          <h2 className="text-xl font-semibold">Kompletność danych</h2>
          <Steps report={report} />
        </section>
      )}
      {report.planned_house && (
        <section className="mt-8">
          <h2 className="text-xl font-semibold">Planowany dom</h2>
          <p className="mt-2 break-words whitespace-pre-line">{report.planned_house}</p>
        </section>
      )}

      <div className="mt-10 flex flex-wrap gap-2 border-t border-line pt-6">
        <Link
          href={`/mapa?${new URLSearchParams({ id: report.parcel_id })}`}
          className="button-secondary"
        >
          Pokaż na mapie
        </Link>
        <ConfirmButton
          label="Usuń raport"
          title="Usunąć ten raport?"
          confirm="Usuń raport"
          onConfirm={async () => {
            try {
              await deleteReport(id);
            } catch (error) {
              if (!(error instanceof ApiError && error.kind === "not_found")) {
                return "Nie udało się usunąć raportu. Spróbuj ponownie.";
              }
            }
            router.push("/moje-dzialki");
          }}
        >
          <p>Tego nie da się cofnąć. Usunięcie nie zwraca wykorzystanego limitu.</p>
        </ConfirmButton>
      </div>
    </>
  );
}

function Steps({ report }: { report: Report }) {
  return (
    <ul className="mt-4 divide-y divide-line border-y border-line">
      {report.steps.map((step) => (
        <li key={step.name} className="flex justify-between gap-4 py-2">
          <span>{STEP_NAMES[step.name] ?? step.name}</span>
          <span className="text-right font-semibold">{STEP_STATUS[step.status]}</span>
        </li>
      ))}
    </ul>
  );
}
