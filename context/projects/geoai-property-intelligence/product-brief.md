---
project_id: geoai-property-intelligence
status: shaped
updated: 2026-12-28
---

## Product premise

Przed zakupem działki użytkownik dostaje jeden raport: co wykryto, na jakiej podstawie, czego nie wiadomo i co zrobić dalej. Nazwa robocza to identyfikator projektu, bo Parcelio jest zajęte.

## Target user and problem

Osoba prywatna kupująca działkę pod dom, bez wiedzy z planowania i geodezji. Ryzykuje zakup działki, której nie zabuduje lub której przygotowanie kosztuje więcej, niż zakładała.

## Adapted patterns

1. Jeden punkt startu: adres, numer działki lub mapa.
2. Automatyczne zebranie wielu rejestrów w jeden raport PDF.
3. Podstawa podana przy każdym wniosku.

## Deliberate differences

- Cztery poziomy oceny z jawnym UNKNOWN, bez jednego werdyktu dla działki.
- Cytat w dokumencie źródłowym otwierany z raportu.
- Deterministyczne reguły GIS oddzielone od interpretacji AI, osobny krok weryfikacji.
- Wymienne modele AI, także lokalne, oraz możliwość uruchomienia na własnym serwerze.

## MVP user flow

1. Użytkownik podaje adres lub numer albo wskazuje działkę na mapie.
2. Widzi granice i powierzchnię, potwierdza działkę.
3. Loguje się lub zakłada konto; opcjonalnie opisuje planowany dom.
4. Śledzi postęp dla każdego źródła.
5. Czyta raport z mapą, warstwami, ocenami i dokumentami.
6. Pobiera PDF. Raport trafia do historii.
7. Może wygenerować raport ponownie; starsza wersja zostaje.

## Functional requirements

| ID | Wymaganie |
|---|---|
| F1 | Wyszukanie działki po adresie, identyfikatorze lub numerze z obrębem oraz kliknięciu |
| F2 | Granice, powierzchnia, obwód i podstawowe wymiary |
| F3 | Ustalenie MPZP i analiza jego tekstu w gminach pilotażowych |
| F4 | Plan ogólny: status, strefa planistyczna, OUZ |
| F5 | Zagrożenie powodziowe, osuwiskowe, formy ochrony przyrody |
| F6 | Nachylenie terenu |
| F7 | Sieci uzbrojenia i sąsiedztwo drogi, na mapie i w raporcie |
| F8 | Potencjalne strefy ograniczeń, jeśli są dane i podstawa |
| F9 | Ocena z uzasadnieniem, źródłem, datą, niepewnością i dalszym krokiem |
| F10 | Najważniejsze zagrożenia, dokumenty do zdobycia, dalsze kroki, kompletność danych |
| F11 | Podgląd dokumentu źródłowego z cytatem |
| F12 | Warstwy mapy włączane i wyłączane |
| F13 | Postęp na żywo, częściowy raport przy awarii źródła, ponowienie |
| F14 | Konto: rejestracja, weryfikacja e-mail, reset hasła, usunięcie konta i danych |
| F15 | Zapisane działki, historia, wersje raportów, PDF, usuwanie |
| F16 | Limit raportów na użytkownika i limit kosztu AI na raport |

## Domain rule

Każde ryzyko dostaje ocenę z reguł deterministycznych:

- **GREEN:** źródło odpowiedziało, obejmuje ten teren i nie wykazało istotnego ograniczenia.
- **YELLOW:** jest ograniczenie lub wynik wymaga sprawdzenia.
- **RED:** wykryto istotne ograniczenie dla planowanego domu.
- **UNKNOWN:** brak danych, awaria, brak pokrycia lub sprzeczne źródła bez rozstrzygnięcia.

Zasady nadrzędne:

1. Błąd, timeout, pusta odpowiedź bez potwierdzonego pokrycia → UNKNOWN.
2. AI nie zmienia oceny przestrzennej. Może wskazać sprzeczność, która obniża pewność.
3. Twierdzenie prawne bez cytatu ze źródła nie trafia do raportu.
4. Droga i sieci z samej mapy: najwyżej YELLOW, nigdy GREEN.
5. Osuwiska z SOPO: najwyżej YELLOW, do wyjaśnienia z PIG-PIB.
6. Raport nie mówi „można budować”.

Ścieżka „podstawa zabudowy” (propozycja do akceptacji prawnika):

| Sytuacja | Ocena |
|---|---|
| MPZP obowiązuje i dopuszcza dom | GREEN lub YELLOW, zależnie od parametrów |
| MPZP obowiązuje i wyklucza dom | RED |
| Brak MPZP, plan ogólny obowiązuje, działka w OUZ | YELLOW: potrzebne WZ |
| Brak MPZP, plan ogólny obowiązuje, działka poza OUZ | RED |
| Brak MPZP i brak obowiązującego planu ogólnego | RED z opisem przyczyny i wyjątków |
| Nie da się ustalić statusu | UNKNOWN |

## Non-goals

Gwarancja zabudowy, wiążące opinie prawne, wycena, automatyczne księgi wieczyste, porównywanie działek, projekty budowlane, składanie wniosków, monitoring zmian, aplikacja natywna, płatności, kopiowanie konkurencji.

## Open questions

- Ostateczna nazwa.
- Kto zatwierdza regułę podstawy zabudowy i 20 działek wzorcowych.
- Stanowisko PIG-PIB w sprawie użycia SOPO.
