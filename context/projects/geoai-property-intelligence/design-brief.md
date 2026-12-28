---
project_id: geoai-property-intelligence
status: designed
mode: guided-visual-specification
figma_url: null
updated: 2026-12-28
---

## Design direction

Kartograficzny i rzeczowy: jasne tło, ciemna zieleń, cienkie linie, dużo danych w spokojnym układzie. Kolory ocen są zarezerwowane wyłącznie dla ocen.

## Screen inventory

1. Start 2. Konto 3. Mapa i wybór działki 4. Postęp analizy 5. Raport 6. Dokument źródłowy 7. Moje działki i historia 8. Ustawienia 9. Informacje prawne

## Per-screen specifications

### 1. Start
- **Cel:** wskazać działkę. **Akcja:** „Sprawdź działkę”.
- **Układ:** nagłówek; tytuł i jedno pole wyszukiwania; przycisk „Wskaż na mapie”; co sprawdzamy; czego raport nie rozstrzyga; źródła.
- **Stany:** podpowiedzi podczas wpisywania; błędny format z przykładem; brak wyniku z przejściem do mapy.

### 2. Konto
- **Cel:** zapisać raport. **Akcja:** „Załóż konto i wygeneruj raport”.
- **Układ:** jedna kolumna; miniatura wybranej działki zostaje widoczna.
- **Stany:** oczekiwanie na potwierdzenie e-maila; neutralny komunikat błędu logowania; wygasły link. Wybrana działka nie ginie po logowaniu.

### 3. Mapa i wybór działki
- **Cel:** potwierdzić właściwą działkę. **Akcja:** „To ta działka”.
- **Układ:** mapa na całą szerokość; panel z numerem, gminą, powierzchnią, obwodem i wymiarami; pole wyszukiwania u góry.
- **Stany:** szukanie; brak działki w punkcie; kilka wyników do wyboru; awaria usługi z ponowieniem.

### 4. Postęp analizy
- **Cel:** pokazać, co się dzieje. **Akcja:** brak; można wyjść i wrócić.
- **Układ:** lista źródeł ze stanem: czeka, pobiera, gotowe, niedostępne; pod nią etapy analizy.
- **Stany:** utrata połączenia wznawia postęp; niedostępne źródło nie zatrzymuje raportu; całkowita awaria daje ponowienie bez utraty limitu.

### 5. Raport
- **Cel:** zrozumieć ryzyka. **Akcja:** „Pobierz PDF”.
- **Układ, komputer:** raport po lewej, mapa stale po prawej. Kliknięcie ryzyka podświetla je na mapie.
- **Układ, telefon:** przełącznik „Raport / Mapa”.
- **Kolejność:** liczba ocen każdego typu i najważniejsze zagrożenia; oceny szczegółowe; dokumenty do zdobycia; dalsze kroki; kompletność i aktualność danych; zastrzeżenie.
- **Stany:** raport częściowy z listą braków; starsza wersja z datą; PDF w przygotowaniu.

### 6. Dokument źródłowy
- **Cel:** sprawdzić podstawę wniosku. **Akcja:** „Otwórz oryginał”.
- **Układ:** dokument z zaznaczonym cytatem; obok nazwa aktu, strona, data i wniosek, który z niego wynika.
- **Stany:** brak kopii: cytat i link; skan słabej jakości: ostrzeżenie.

### 7. Moje działki i historia
- **Cel:** wrócić do raportu. **Akcja:** „Otwórz raport”.
- **Układ:** lista działek z wersjami raportów, datą i liczbą ocen.
- **Stany:** pusto: „Nie masz jeszcze raportów” i przycisk startu; usuwanie z potwierdzeniem.

### 8. Ustawienia
- **Cel:** zarządzać kontem. **Akcja:** „Zapisz”.
- **Układ:** e-mail, hasło, wykorzystany limit, usunięcie konta w osobnej sekcji.
- **Stany:** usunięcie wymaga hasła i opisuje skutki.

### 9. Informacje prawne
- **Cel:** wyjaśnić zasady. Regulamin, prywatność, źródła i licencje danych, znaczenie ocen.

## Navigation and interaction model

Nagłówek: Sprawdź działkę, Moje działki, Konto. Każdy raport i wersja ma własny adres. Mapa i lista ryzyk są zsynchronizowane w obie strony. Cudzy raport wygląda jak nieistniejący.

## Component inventory and variants

- **Ocena ryzyka:** 4 warianty, zawsze kolor + ikona + podpis: „Bez wykrytych ograniczeń”, „Wymaga sprawdzenia”, „Istotne ograniczenie”, „Brak danych”.
- **Karta ryzyka:** zwinięta, rozwinięta, podświetlona, częściowa.
- **Źródło:** nazwa, data danych lub „data nieznana”, data pobrania, link.
- Wyszukiwarka, panel działki, przełącznik warstw z legendą, wiersz postępu, cytat, komunikat, okno potwierdzenia, przyciski główny, drugorzędny i niebezpieczny.

## Visual tokens

| Token | Wartość |
|---|---|
| Tło / powierzchnia | `#F7F8F5` / `#FFFFFF` |
| Tekst / drugorzędny | `#17211C` / `#55615B` |
| Akcent | `#17493A` |
| Linia | `#D5DBD6` |
| GREEN / YELLOW / RED / UNKNOWN (tekst i ikona) | `#1E6B3A` / `#7A5200` / `#A3261D` / `#4A5560` |
| Obrys działki na mapie | `#0B3D91`, 3 px, biała poświata |
| Krój | Source Sans 3; liczby tabelaryczne |
| Rozmiary | 14, 16, 18, 22, 28, 36 px |
| Odstępy | wielokrotności 4 px |
| Promień / cień | 6 px / tylko panele nad mapą |

Akcent i GREEN są blisko siebie, dlatego akcent nigdy nie występuje jako etykieta z ikoną oceny. Kontrast do automatycznego sprawdzenia w fazie 1.

## Content and UI states

Język prosty, bez żargonu; termin prawny wyjaśniony przy pierwszym użyciu. Przykłady:

- GREEN: „W dostępnych danych nie znaleźliśmy ograniczenia. To nie jest gwarancja.”
- UNKNOWN: „Nie wiemy. Źródło nie odpowiedziało, więc nie zakładamy, że zagrożenia nie ma.”
- Droga: „Działka sąsiaduje z drogą na mapie. Prawo dojazdu sprawdź w księdze wieczystej i u zarządcy drogi.”

## Responsive and accessibility requirements

- 360 px w górę; układ dwukolumnowy od 1024 px.
- WCAG 2.2 AA, pełna obsługa klawiaturą, widoczny fokus, cele dotykowe min. 44 px.
- Każda informacja z mapy ma odpowiednik tekstowy. Postęp ogłaszany czytnikom ekranu. Respektowanie ograniczenia ruchu.

## Approved decisions

Zatwierdzone przez użytkownika w części 3 wywiadu: lista ekranów, logowanie przed raportem, układ raportu, brak jednego koloru, stany, dostępność, styl, język i motyw. Dokładne wartości tokenów i treści są rozwinięciem tych decyzji i można je zmienić podczas przeglądu ekranów.

## Open design questions

- Nazwa i logo. Parcelio jest zajęte (`research.md`).
