"use client";

import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";

import { ApiError, parcelAt, parcelById, search, type Parcel, type SearchResults } from "@/lib/api";
import { formatArea, formatDateTime, formatLength } from "@/lib/format";

import type { Focus } from "./parcel-map";
import { ResultList, type Choice } from "./result-list";
import { SearchForm } from "./search-form";

const ParcelMap = dynamic(() => import("./parcel-map").then((module) => module.ParcelMap), {
  ssr: false,
  loading: () => <p className="p-6 text-muted">Wczytujemy mapę…</p>,
});

type Task = (signal: AbortSignal) => Promise<State>;

type State =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "results"; query: string; results: SearchResults }
  | { status: "pick_on_map"; label: string }
  | { status: "parcel"; parcel: Parcel; confirmed: boolean }
  | { status: "not_found" }
  | { status: "invalid" }
  | { status: "unavailable"; task: Task };

const PLACE_ZOOM = { address: 18, street: 16, city: 14 } as const;

function setUrl(params: Record<string, string>) {
  const query = new URLSearchParams(params).toString();
  window.history.replaceState(null, "", query ? `/mapa?${query}` : "/mapa");
}

function parcelState(parcel: Parcel, signal: AbortSignal): State {
  if (!signal.aborted) setUrl({ id: parcel.id });
  return { status: "parcel", parcel, confirmed: false };
}

/** Jedyny wynik otwieramy od razu, o ile oba rejestry odpowiedziały. */
function onlyChoice(results: SearchResults): Choice | undefined {
  if (results.unavailable.length > 0) return undefined;
  if (results.parcels_total + results.places.length !== 1) return undefined;
  const [parcel] = results.parcels;
  const [place] = results.places;
  return parcel ? { type: "parcel", parcel } : place && { type: "place", place };
}

export function ParcelPicker({
  initialQuery,
  initialId,
}: {
  initialQuery: string;
  initialId: string;
}) {
  const [state, setState] = useState<State>({
    status: initialId || initialQuery ? "loading" : "idle",
  });
  const [focus, setFocus] = useState<Focus>();
  const request = useRef<AbortController>(undefined);

  /** Wykonuje zapytanie i porzuca poprzednie, żeby stara odpowiedź nie nadpisała nowej. */
  const execute = useCallback(async (task: Task) => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    try {
      const next = await task(controller.signal);
      if (!controller.signal.aborted) setState(next);
    } catch (error) {
      if (controller.signal.aborted) return;
      const kind = error instanceof ApiError ? error.kind : "unavailable";
      if (!(error instanceof ApiError)) console.error(error);
      setState(kind === "unavailable" ? { status: kind, task } : { status: kind });
    }
  }, []);

  const openChoice = useCallback(async (choice: Choice, signal: AbortSignal): Promise<State> => {
    if (choice.type === "parcel") {
      return parcelState(await parcelById(choice.parcel.id, signal), signal);
    }
    const { kind, label, lon, lat } = choice.place;
    if (!signal.aborted) setFocus({ lon, lat, zoom: PLACE_ZOOM[kind] });
    if (kind !== "address") return { status: "pick_on_map", label };
    return parcelState(await parcelAt(lon, lat, signal), signal);
  }, []);

  const searchTask = useCallback(
    (query: string): Task =>
      async (signal) => {
        const results = await search(query, signal);
        const only = onlyChoice(results);
        return only ? openChoice(only, signal) : { status: "results", query, results };
      },
    [openChoice],
  );

  const run = useCallback(
    (task: Task) => {
      setState({ status: "loading" });
      void execute(task);
    },
    [execute],
  );

  const choose = (choice: Choice) => run((signal) => openChoice(choice, signal));

  useEffect(() => {
    // Adres strony wskazuje, co wczytać na wejściu.
    if (initialId) {
      // execute zmienia stan dopiero po odpowiedzi API, nie synchronicznie.
      // eslint-disable-next-line react-hooks/set-state-in-effect
      void execute(async (signal) => parcelState(await parcelById(initialId, signal), signal));
    } else if (initialQuery) {
      void execute(searchTask(initialQuery));
    }
    return () => request.current?.abort();
  }, [initialId, initialQuery, execute, searchTask]);

  return (
    <main className="flex flex-1 flex-col lg:grid lg:grid-cols-[26rem_1fr]">
      <h1 className="sr-only">Wybór działki</h1>
      <div className="contents border-line lg:block lg:max-h-[calc(100dvh-3.6rem)] lg:overflow-y-auto lg:border-r lg:p-6">
        <div className="p-4 lg:p-0">
          <SearchForm
            initialQuery={initialQuery}
            onSearch={(query) => {
              setUrl({ q: query });
              run(searchTask(query));
            }}
            onChoose={choose}
          />
        </div>
        {/* Na telefonie działkę widać na mapie przed jej potwierdzeniem. */}
        <div
          aria-live="polite"
          className={`px-4 pb-4 lg:mt-6 lg:p-0 ${state.status === "parcel" ? "order-1 pt-4" : ""}`}
        >
          <Panel
            state={state}
            onChoose={choose}
            onRetry={run}
            onConfirm={(parcel) => setState({ status: "parcel", parcel, confirmed: true })}
            onReset={() => {
              request.current?.abort();
              setUrl({});
              setState({ status: "idle" });
            }}
          />
        </div>
      </div>
      <div className="h-[50dvh] lg:h-[calc(100dvh-3.6rem)]">
        <ParcelMap
          parcel={state.status === "parcel" ? state.parcel : undefined}
          focus={focus}
          onPick={(lon, lat) =>
            run(async (signal) => parcelState(await parcelAt(lon, lat, signal), signal))
          }
        />
      </div>
    </main>
  );
}

function Panel({
  state,
  onChoose,
  onRetry,
  onConfirm,
  onReset,
}: {
  state: State;
  onChoose: (choice: Choice) => void;
  onRetry: (task: Task) => void;
  onConfirm: (parcel: Parcel) => void;
  onReset: () => void;
}) {
  switch (state.status) {
    case "idle":
      return <p className="text-muted">Wyszukaj działkę albo przybliż mapę i kliknij działkę.</p>;
    case "loading":
      return <p>Szukamy działki…</p>;
    case "pick_on_map":
      return (
        <>
          <h2 className="text-xl font-semibold">{state.label}</h2>
          <p className="mt-2">Kliknij działkę na mapie.</p>
        </>
      );
    case "results":
      return <Results {...state} onChoose={onChoose} />;
    case "not_found":
      return (
        <>
          <h2 className="text-xl font-semibold">Nie ma tu działki w rejestrze</h2>
          <p className="mt-2">Kliknij inne miejsce na mapie albo sprawdź numer.</p>
        </>
      );
    case "invalid":
      return (
        <>
          <h2 className="text-xl font-semibold">Nie rozpoznajemy tego wpisu</h2>
          <p className="mt-2">Podaj miejsce w Polsce, na przykład: Zagórz 278/2.</p>
        </>
      );
    case "unavailable":
      return (
        <>
          <h2 className="text-xl font-semibold">Rejestr działek nie odpowiada</h2>
          <p className="mt-2">To nie znaczy, że działki nie ma. Spróbuj ponownie za chwilę.</p>
          <button
            type="button"
            className="button-secondary mt-4"
            onClick={() => onRetry(state.task)}
          >
            Spróbuj ponownie
          </button>
        </>
      );
    case "parcel":
      return <ParcelDetails {...state} onConfirm={onConfirm} onReset={onReset} />;
  }
}

function Results({
  query,
  results,
  onChoose,
}: {
  query: string;
  results: SearchResults;
  onChoose: (choice: Choice) => void;
}) {
  const empty = results.parcels.length + results.places.length === 0;
  return (
    <>
      <h2 className="text-xl font-semibold">
        {empty ? `Brak wyników dla „${query}”` : "Wybierz z listy"}
      </h2>
      {results.unavailable.length > 0 && (
        <p className="mt-2">
          {results.unavailable.includes("parcels")
            ? "Rejestr działek nie odpowiedział, więc lista może być niepełna."
            : "Rejestr adresów nie odpowiedział, więc lista może być niepełna."}
        </p>
      )}
      {empty ? (
        <p className="mt-2">
          Przed numerem działki podaj nazwę obrębu. W miastach różni się ona od nazwy miasta, na
          przykład działka w centrum Sanoka to „Śródmieście 1473”. Możesz też wskazać działkę na
          mapie.
        </p>
      ) : (
        <div className="mt-3">
          <ResultList results={results} onChoose={onChoose} />
        </div>
      )}
    </>
  );
}

function ParcelDetails({
  parcel,
  confirmed,
  onConfirm,
  onReset,
}: {
  parcel: Parcel;
  confirmed: boolean;
  onConfirm: (parcel: Parcel) => void;
  onReset: () => void;
}) {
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
      <h2 className="text-2xl font-semibold">Działka {parcel.number}</h2>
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
      {confirmed ? (
        <p className="mt-4 rounded-md border border-line bg-surface p-4">
          <strong>Działka wybrana.</strong> Raport o ryzykach jest jeszcze w budowie.
        </p>
      ) : (
        <button
          type="button"
          className="button-primary mt-4 w-full"
          onClick={() => onConfirm(parcel)}
        >
          To ta działka
        </button>
      )}
      <button type="button" className="button-secondary mt-2 w-full" onClick={onReset}>
        Wybierz inną
      </button>
    </>
  );
}
