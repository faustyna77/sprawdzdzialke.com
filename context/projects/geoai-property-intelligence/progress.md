---
project_id: geoai-property-intelligence
status: implementing
updated: 2027-01-01
---

## Completed phases

- **Faza 0: szkielet.** CI zielone: https://github.com/faustyna77/sprawdzdzialke.com/actions/runs/52216008814
- **Faza 1: wybór działki.** Wyszukiwanie po adresie, numerze z obrębem, identyfikatorze i na mapie; granice, powierzchnia, obwód, wymiary.
- **Faza 2: konto i zadania.** Rejestracja, logowanie, reset i zmiana hasła, usunięcie konta; raporty z kolejki z postępem na żywo; historia i limit; Row Level Security. CI zielone: https://github.com/faustyna77/sprawdzdzialke.com/actions/runs/53012018057
- **Faza 3: źródła krajowe.** GDOŚ, mapy powodziowe Wód Polskich, SOPO, NMT, KIUT, BDOT10k i OSM; siedem ocen z reguł w kodzie; raport częściowy przy awarii źródła. CI zielone: https://github.com/faustyna77/sprawdzdzialke.com/actions/runs/53072646461

## Current phase

Następna: **faza 4, planowanie przestrzenne.**

## Test evidence

| Sprawdzenie, faza 3 | Wynik lokalny 2027-01-01 |
|---|---|
| API: Ruff, mypy, pytest z PostGIS | bez błędów, 137 testów |
| Każde źródło: wynik, pusto, brak pokrycia, błąd z HTTP 200, timeout | żaden błąd ani brak pokrycia nie daje GREEN |
| Web: ESLint, TypeScript, Vitest | bez błędów, 50 testów |
| E2E na pełnym stosie Dockera (komputer i 360 px) | przechodzą, w tym restart workera i reguły WCAG |
| Prawdziwe źródła | Zagórz 278/2 i Sanok 1473: ok. 5 s; KIUT powiatu sanockiego nie odpowiada |

## Decisions

- Pole i obwód liczone na elipsoidzie GRS80, bo EPSG:2180 zniekształca długości do ok. 0,1%.
- Komponenty napisane bez shadcn/ui; wejdzie z pierwszym złożonym elementem, np. oknem dialogowym.
- Lokalnie działa GoTrue, ten sam serwer co w Supabase Auth. Tokeny są tylko w ciasteczkach httpOnly.
- API pyta serwer logowania o każdą sesję, więc wylogowanie działa od razu.
- Tabele są w schemacie `app`, bo `public` Supabase wystawia przez REST.
- Limit: 10 raportów na 30 dni. Nieudany raport się nie liczy, usunięty tak.
- Adaptery zwracają fakty i stan pokrycia, a ocenę wydaje tylko `rules.py`. Awaria jednego źródła nie zatrzymuje raportu.
- Powódź: dokładne przecięcie z geometrią stref. RED dla powodzi raz na 100 lat lub częstszej. GREEN tylko, gdy w promieniu 1 km są zmapowane strefy, a BDOT10k nie pokazuje cieku do 100 m.
- Osuwiska: tylko okolica 200 m, zgodnie z zaleceniem PIG-PIB. Brak wpisów to UNKNOWN.
- Drogi, media i linie: najwyżej YELLOW.
- BDOT10k importuje się poleceniem dla powiatu; w reszcie kraju drogi i wody pokazuje OSM.

## Blockers

Brak dla prac lokalnych. Wdrożenie potrzebuje projektu Supabase.

## Known gaps

- Publiczne wyszukiwanie nie ma limitu zapytań. Dodać przed udostępnieniem strony.
- Odpowiedzi ULDK i UUG nie są zapisywane w cache.
- Limity prób logowania w GoTrue widzą adres serwera Next, a nie użytkownika. Rozwiązać przed udostępnieniem strony.
- Limit raportów można obejść, zakładając nowe konto.
- W Supabase trzeba ustawić szablony wiadomości z `apps/web/public/email`, wyłączyć dziennik audytu w bazie (zawiera e-maile) i sprawdzić, czy użytkownik bazy może usuwać z `auth.users`.
- Zmiany adresu e-mail nie ma w ustawieniach.
- Progi nachylenia (średnio 10%, 90. percentyl 15%) i progi odległości są robocze. Powinien je zatwierdzić projektant lub geotechnik.
- Mapy powodziowe mają w danych koniec ważności 2025-12-21. Raport to pokazuje, ale nie obniża z tego powodu oceny.
- KIUT: serwery powiatu sanockiego i Krakowa nie odpowiadają, a Rzeszów zwraca pusty obraz, więc media w pilotażu są zwykle UNKNOWN.
- Publiczny serwer Overpass bywa przeciążony (HTTP 504). Przed produkcją wybrać dostawcę lub własną instancję.
- Działki o boku ponad ok. 400 m nie mają oceny mediów, a ponad ok. 2 km oceny powodzi.
- Otuliny parków mogą być niepełne. Stref ochronnych linii i rurociągów nie wyliczamy (brak podstawy).

## Pułapki źródeł

- ISOK w zbyt małej skali zwraca „no features were found” mimo stref. Zwykły obraz pokazuje tylko obrysy.
- NMT dla punktu poza zasięgiem podaje 0.0 i przesuwa wysokości pozostałych punktów.
- Warstwa parków narodowych GDOŚ zawiera też otuliny, rozpoznawalne tylko po nazwie.

## Remaining phases

Fazy 4–9 z `implementation-plan.md`.
