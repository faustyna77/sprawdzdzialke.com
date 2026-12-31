---
project_id: geoai-property-intelligence
status: implementing
updated: 2026-12-31
---

## Completed phases

- **Faza 0: szkielet.** CI zielone: https://github.com/faustyna77/sprawdzdzialke.com/actions/runs/52216008814
- **Faza 1: wybór działki.** Wyszukiwanie po adresie, numerze z obrębem, identyfikatorze i na mapie; granice, powierzchnia, obwód, wymiary.
- **Faza 2: konto i zadania.** Rejestracja, logowanie, reset i zmiana hasła, usunięcie konta; raporty z kolejki z postępem na żywo; historia i limit; Row Level Security. CI zielone: https://github.com/faustyna77/sprawdzdzialke.com/actions/runs/53012018057

## Current phase

Następna: **faza 3, źródła krajowe.**

## Test evidence

| Sprawdzenie, faza 2 | Wynik lokalny 2026-12-31 |
|---|---|
| API: Ruff, mypy, pytest z PostgreSQL 17 | bez błędów; komplet testów, w tym PostGIS, przeszedł w CI |
| Izolacja dwóch użytkowników | w API (404) i w samej bazie (0 wierszy) |
| Zabity i zatrzymany worker | zadanie dokończone, gotowy krok niepowtórzony |
| Podwójne zlecenie | zwraca istniejący raport |
| E2E z prawdziwym GoTrue (komputer i 360 px) | przechodzą, w tym automatyczne reguły WCAG; restart workera w CI |
| Prawdziwy ULDK | raport działki 181707_4.0003.278/2 gotowy w ok. 1 s |

## Decisions

- Pole i obwód liczone na elipsoidzie GRS80, bo EPSG:2180 zniekształca długości do ok. 0,1%.
- Komponenty napisane bez shadcn/ui; wejdzie z pierwszym złożonym elementem, np. oknem dialogowym.
- Lokalnie działa GoTrue, ten sam serwer co w Supabase Auth. Tokeny są tylko w ciasteczkach httpOnly.
- API pyta serwer logowania o każdą sesję, więc wylogowanie działa od razu.
- Tabele są w schemacie `app`, bo `public` Supabase wystawia przez REST.
- Limit: 10 raportów na 30 dni. Nieudany raport się nie liczy, usunięty tak.
- Raport zapisuje na razie jeden krok: dane działki z ULDK.

## Blockers

Brak dla prac lokalnych. Wdrożenie potrzebuje projektu Supabase.

## Known gaps

- Publiczne wyszukiwanie nie ma limitu zapytań. Dodać przed udostępnieniem strony.
- Odpowiedzi ULDK i UUG nie są zapisywane w cache.
- Limity prób logowania w GoTrue widzą adres serwera Next, a nie użytkownika. Rozwiązać przed udostępnieniem strony.
- Limit raportów można obejść, zakładając nowe konto.
- W Supabase trzeba ustawić szablony wiadomości z `apps/web/public/email`, wyłączyć dziennik audytu w bazie (zawiera e-maile) i sprawdzić, czy użytkownik bazy może usuwać z `auth.users`.
- Zmiany adresu e-mail nie ma w ustawieniach.

## Remaining phases

Fazy 3–9 z `implementation-plan.md`.
