---
project_id: geoai-property-intelligence
status: implementing
updated: 2026-12-28
---

## Completed phases

- **Faza 0: szkielet.** CI zielone: https://github.com/faustyna77/sprawdzdzialke.com/actions/runs/52216008814
- **Faza 1: wybór działki.** Wyszukiwanie po adresie, numerze z obrębem, identyfikatorze i na mapie; granice, powierzchnia, obwód, wymiary.

## Current phase

Następna: **faza 2, konto i zadania.**

## Test evidence

| Sprawdzenie, faza 1 | Wynik lokalny 2026-12-28 |
|---|---|
| API: Ruff, mypy, pytest | bez błędów, 46 testów; 2 testy migracji uruchamia CI |
| Web: ESLint, TypeScript, Vitest, build | bez błędów |
| E2E na nagranych odpowiedziach (komputer i 360 px) | 18 z 18, w tym automatyczne reguły WCAG |
| Prawdziwe rejestry | „Zagórz 278/2” i „Sanok, Rynek 1” otwierają działki |
| Trzy gminy pilotażowe | pole z geometrii zgodne z nagraniami ULDK; bez porównania z wypisem z ewidencji |

## Decisions

- Pole i obwód liczone na elipsoidzie GRS80, bo EPSG:2180 zniekształca długości do ok. 0,1%.
- Komponenty napisane bez shadcn/ui; wejdzie z pierwszym złożonym elementem, np. oknem dialogowym.
- Po „To ta działka” strona informuje, że raport jest w budowie. Logowanie dochodzi w fazie 2.

## Blockers

Brak dla prac lokalnych. Faza 2 potrzebuje projektu Supabase dopiero do wdrożenia.

## Known gaps

- Publiczne wyszukiwanie nie ma limitu zapytań. Dodać przed udostępnieniem strony.
- Odpowiedzi ULDK i UUG nie są zapisywane w cache.

## Remaining phases

Fazy 2–9 z `implementation-plan.md`.
