import Link from "next/link";

import { SearchForm } from "@/components/search-form";

export default function HomePage() {
  return (
    <main className="mx-auto w-full max-w-5xl px-4 py-12 lg:py-20">
      <h1 className="max-w-2xl text-3xl font-semibold lg:text-4xl">
        Sprawdź działkę, zanim ją kupisz
      </h1>
      <p className="mt-3 max-w-2xl text-lg text-muted">
        Znajdź działkę i zobacz jej granice, powierzchnię i wymiary z państwowego rejestru.
      </p>

      <div className="mt-8 max-w-2xl">
        <SearchForm />
        <p className="mt-4">
          Nie znasz numeru?{" "}
          <Link href="/mapa" className="font-semibold text-accent underline underline-offset-4">
            Wskaż działkę na mapie
          </Link>
        </p>
      </div>

      <div className="mt-16 grid gap-10 border-t border-line pt-8 md:grid-cols-2">
        <section>
          <h2 className="text-xl font-semibold">Co powstaje</h2>
          <p className="mt-2 text-muted">
            Raport o planie miejscowym i ogólnym, powodziach, osuwiskach, ochronie przyrody,
            sieciach i dojeździe. Dziś działa wyszukiwanie, pomiar i zapis działki na koncie.
          </p>
        </section>
        <section>
          <h2 className="text-xl font-semibold">Czego serwis nie rozstrzyga</h2>
          <p className="mt-2 text-muted">
            Nie zastępuje wypisu z ewidencji, decyzji urzędu ani porady prawnej. Granice na mapie
            mają charakter poglądowy.
          </p>
        </section>
      </div>
      <p className="mt-10 text-sm text-muted">
        Dane o działkach i adresach: Główny Urząd Geodezji i Kartografii.
      </p>
    </main>
  );
}
