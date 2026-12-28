"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useState, type FormEvent } from "react";

import { search, type SearchResults } from "@/lib/api";

import { ResultList, type Choice } from "./result-list";

const MIN_LENGTH = 3;
const DEBOUNCE_MS = 400;

type Props = {
  initialQuery?: string;
  /** Bez tych funkcji formularz przechodzi na stronę mapy. */
  onSearch?: (query: string) => void;
  onChoose?: (choice: Choice) => void;
};

export function SearchForm({ initialQuery = "", onSearch, onChoose }: Props) {
  const router = useRouter();
  const inputId = useId();
  const hintId = useId();
  const [query, setQuery] = useState(initialQuery);
  const [typed, setTyped] = useState(false);
  const [tooShort, setTooShort] = useState(false);
  const [suggestions, setSuggestions] = useState<{ query: string; results: SearchResults }>();
  const trimmed = query.trim();

  useEffect(() => {
    if (!typed || trimmed.length < MIN_LENGTH) return;
    const controller = new AbortController();
    const timer = setTimeout(async () => {
      try {
        const results = await search(trimmed, controller.signal);
        setSuggestions({ query: trimmed, results });
      } catch {
        // Podpowiedzi są dodatkiem. Błąd pokaże wyszukiwanie po zatwierdzeniu.
      }
    }, DEBOUNCE_MS);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [trimmed, typed]);

  function submit(event: FormEvent) {
    event.preventDefault();
    if (trimmed.length < MIN_LENGTH) {
      setTooShort(true);
      return;
    }
    setTyped(false);
    if (onSearch) onSearch(trimmed);
    else router.push(`/mapa?${new URLSearchParams({ q: trimmed })}`);
  }

  function choose(choice: Choice) {
    setTyped(false);
    if (onChoose) onChoose(choice);
    else if (choice.type === "parcel")
      router.push(`/mapa?${new URLSearchParams({ id: choice.parcel.id })}`);
    else router.push(`/mapa?${new URLSearchParams({ q: trimmed })}`);
  }

  const visible = typed && suggestions?.query === trimmed ? suggestions.results : undefined;
  const hasSuggestions = visible && visible.parcels.length + visible.places.length > 0;

  return (
    <form onSubmit={submit} role="search" noValidate>
      <label htmlFor={inputId} className="font-semibold">
        Adres lub numer działki
      </label>
      <div className="mt-2 flex flex-col gap-2 sm:flex-row">
        <input
          id={inputId}
          type="search"
          value={query}
          maxLength={120}
          autoComplete="off"
          aria-describedby={hintId}
          aria-invalid={tooShort}
          onChange={(event) => {
            setQuery(event.target.value);
            setTyped(true);
            setTooShort(false);
          }}
          className="min-h-11 w-full min-w-0 flex-1 rounded-md border border-control bg-surface px-3"
        />
        <button type="submit" className="button-primary shrink-0">
          Sprawdź działkę
        </button>
      </div>
      <p id={hintId} className={`mt-2 text-sm ${tooShort ? "font-semibold" : "text-muted"}`}>
        {tooShort && "Wpisz co najmniej 3 znaki. "}
        Na przykład: Zagórz 278/2; Sanok, Rynek 1; 181701_1.0001.1473
      </p>
      {hasSuggestions && (
        <section aria-label="Podpowiedzi" className="mt-3 max-h-80 overflow-y-auto">
          <ResultList results={visible} onChoose={choose} />
        </section>
      )}
    </form>
  );
}
