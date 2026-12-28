# Faustyna workflow input

project_id: geoai-property-intelligence
Pełne, dosłowne odpowiedzi: `interview.md`.

## Source

- Tryb: `inspiration-link`; https://sprawdzdzialke.com/, dodatkowo https://ongeo.pl/
- Serwisy referencyjne są inspiracją produktową, nie źródłem danych. Nie kopiujemy treści, grafiki ani wyglądu.

## Product and user

- **Użytkownik MVP:** osoba prywatna kupująca działkę pod dom jednorodzinny, bez wiedzy specjalistycznej.
- **Problem:** zakup działki, której nie da się zabudować zgodnie z planem lub której przygotowanie rodzi nieprzewidziane koszty.
- **Obecna alternatywa:** samodzielne sprawdzanie rejestrów i konsultacje. Czas (godziny do dni) i koszt (setki do tysięcy złotych) to hipotezy.
- **Decyzja domenowa:** ocena GREEN / YELLOW / RED / UNKNOWN dla każdego ryzyka. Brak danych nigdy nie jest brakiem zagrożenia.

## MVP

- **Przepływ:** wybór działki → potwierdzenie → rejestracja lub logowanie → pobranie danych → analiza GIS → analiza AI → weryfikacja źródeł → raport → PDF → historia.
- **Zakres:** geometria, MPZP, plan ogólny, powódź, osuwiska, obszary chronione, nachylenie, sieci, sąsiedztwo drogi, strefy ograniczeń, lista dokumentów, dalsze kroki, kompletność i aktualność danych.
- **Zasięg:** cała Polska dla danych krajowych; analiza MPZP w Sanoku (miasto), Zagórzu i Rzeszowie.
- **Poza MVP:** gwarancja zabudowy, opinie prawne, wycena, księgi wieczyste, porównywanie działek, projekty budowlane, wnioski urzędowe, monitoring zmian, aplikacja natywna, płatności.

## Design

- 9 ekranów, `figma_url: null`, styl kartograficzny, jasny motyw, język polski, WCAG 2.2 AA, od 360 px.
- Brak jednego koloru dla całej działki.

## Technical foundation

- Next.js, TypeScript, Tailwind, MapLibre, shadcn/ui; FastAPI; PostgreSQL z PostGIS i pgvector; LangGraph; SSE; Playwright PDF; Docker Compose.
- Wymienni dostawcy modeli: Claude (domyślnie), OpenAI, OpenRouter, Ollama, LM Studio, vLLM, API zgodne z OpenAI.
- Vercel, Railway, Supabase, Langfuse, Sentry; regiony UE.
- Hosting: cel 200 zł/mies., zestaw z Vercel szacowany na 228–270 zł; AI docelowo 0,50 zł, maksymalnie 2 zł za raport.
- CI/CD: GitHub Actions; środowiska development, staging, production.

## Autopilot scope

scope: through-verify

## Execution authorization

- bootstrap: yes (zgoda użytkownika 2026-12-28)
- implementation: yes (zgoda użytkownika 2026-12-28)
- workspace: repozytorium `faustyna77/sprawdzdzialke.com` (`apps/web`, `apps/api`)
- git: commity i push gałęzi samodzielnie (decyzja użytkownika 2026-12-28); merge wykonuje użytkownik
- deployment_environment: staging
- auto_deploy: no
- on_deployment_mismatch: stop
- produkcja: zawsze osobna, aktualna zgoda

## Open questions and constraints

- Dane w UE, RODO. Do modeli AI bez danych konta. Bez danych właścicieli działek.
- Regulamin i politykę prywatności sprawdza prawnik przed produkcją.
- Otwarte: maszyna z GPU, termin MVP, osoba potwierdzająca działki wzorcowe.
