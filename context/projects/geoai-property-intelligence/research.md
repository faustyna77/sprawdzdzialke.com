---
project_id: geoai-property-intelligence
source_mode: inspiration-link
researched_at: 2026-12-28
---

Oznaczenia: **[F]** fakt sprawdzony u źródła, **[W]** informacja wtórna, **[H]** hipoteza.

## Confirmed inputs

Zakres, użytkownik i zasady: `workflow-input.md`. Dosłowne odpowiedzi: `interview.md`.

## Problem and target user

Osoba kupująca działkę pod dom nie wie, które ograniczenia dotyczą działki ani czego brak danych nie rozstrzyga.

### Zmiana prawa, która zmienia ocenę

- **[F]** Art. 61 ust. 1 pkt 1a ustawy o planowaniu (tekst jednolity Dz.U. 2026 poz. 538): warunki zabudowy wymagają położenia terenu na obszarze uzupełnienia zabudowy (OUZ). Wyjątki są w ust. 1a, 2 i 3.
- **[F]** Dz.U. 2026 poz. 781 przesunęła terminy reformy z 30.06 na 31.08.2026 i z 1.07 na 1.09.2026, a termin udostępnienia danych w Rejestrze Urbanistycznym na 30.11.2026.
- **[W]** Od 1.09.2026 gmina bez planu ogólnego co do zasady nie wyda WZ dla nowego domu. Wnioski złożone wcześniej idą starym trybem.
- **[H]** Dla nowego domu poza MPZP pierwsze pytania brzmią: czy obowiązuje plan ogólny i czy działka jest w OUZ. Regułę zatwierdza prawnik.

### Gminy pilotażowe

| Gmina | Plan ogólny | Dane | Skutek |
|---|---|---|---|
| Sanok, miasto (TERYT 181701) | **[F]** uchwała LVIII/317/26 z 27.08.2026; wejście w życie niepotwierdzone | **[F]** GML z BIP: 512 stref, 31 OUZ, EPSG:2178 | dobry pilot |
| Zagórz (181707) | **[W]** uchwała XXVIII/185/2026, w życie od 23.09.2026; źródła podają 7 lub 8.08 | **[F]** GML i PDF w BIP | dobry pilot |
| Rzeszów (186301) | **[W]** w opracowaniu; status potwierdzić | **[W]** MPZP na ok. 17% powierzchni | ważny przypadek „brak planu ogólnego” |

**[F]** W GML Sanoka `obowiazujeOd` = 2025-09-21, czyli przed uchwaleniem, a status to „w trakcie przyjmowania”. Daty z GML nie wystarczą: trzeba je uzgadniać z dziennikiem urzędowym.
**[F]** Gmina wiejska Sanok to inny samorząd niż miasto Sanok. Dopasowanie po TERYT, nigdy po nazwie.

## Functional flows

### Serwisy referencyjne

- **sprawdzdzialke.com [F]:** numer działki → rejestry → raport PDF; pierwszy raport 0 zł, kolejny 29 zł; adres i mapa po zalogowaniu; deklaruje odczyt parametrów planu w ok. 20% gmin.
- **ongeo.pl [F]:** adres, numer lub mapa → zakres → płatność → PDF; szerszy zakres (geologia, ceny, pozwolenia).

### Źródła danych: próby z 2026-12-28

| Źródło | Wynik | Wniosek |
|---|---|---|
| ULDK GUGiK | **[F]** działa, geometria i identyfikator, ok. 0,3 s | podstawa identyfikacji |
| UUG GUGiK (adresy) | **[F]** działa, JSON w EPSG:2180 | wyszukiwanie adresu |
| NMT GUGiK | **[F]** zwraca wysokość punktu | nachylenie z siatki punktów lub pobranego NMT |
| Krajowa Integracja MPZP (WMS) | **[F]** Rzeszów: nazwy warstw bez atrybutów; Sanok: wyjątek XML; Zagórz: „brak wyniku” w badanym punkcie | tylko wskazówka; potrzebne adaptery gminne |
| KIUT (WMS) | **[F]** capabilities działają; w badanych punktach powiatu sanockiego brak wyników | obraz na mapę; brak wyniku = UNKNOWN |
| GDOŚ WFS | **[F]** działa, 23 typy obiektów, geometrie EPSG:2180, opłaty i ograniczenia „brak” | obliczenia dokładne |
| Wody Polskie ISOK (WMS) | **[F]** `NZ.Fluvial` zwraca strefę w punkcie nad Sanem; opłaty i ograniczenia „brak” | zapytania punktowe; dokładne przecięcia wymagają danych wektorowych |
| PIG-PIB SOPO | **[F]** `identify` działa, `query` nie | patrz ryzyko licencyjne |
| BDOT10k (WFS) | **[F]** warstwa z paczkami powiatowymi | import wsadowy |
| ELI / Sejm API | **[F]** metadane i PDF ustaw; HTML dwóch nowych aktów pusty | przetwarzanie PDF |
| Rejestr Urbanistyczny | **[F]** brak odpowiedzi z tej maszyny (timeout) | **[W]** ma WMS, WFS i CSW; adresy do ustalenia |
| BIP Sanok, Zagórz | **[F]** GML i PDF dostępne | adaptery pilotażowe |

**[F]** Kilka usług zwraca błąd z kodem HTTP 200. Adapter musi analizować treść, bo inaczej awaria wygląda jak brak zagrożenia.

### Ryzyko licencyjne SOPO

**[F]** PIG-PIB dopuszcza m.in. ogólne informacje i wsparcie procesu WZ, wymaga cytowania autorów, a **odradza analizy przestrzenne w połączeniu z ewidencją gruntów i budynków**. Dokładne przecinanie osuwiska z granicą działki jest więc sprzeczne z zaleceniem. MVP: informacja o zagrożeniu w okolicy z marginesem i cytowaniem, najwyżej YELLOW z zaleceniem sprawdzenia, do czasu odpowiedzi PIG-PIB.

## UI and UX patterns

Do zaadaptowania: jedno pole startowe z mapą, jawna podstawa każdej oceny, komunikat o opóźnieniu rejestrów. Wzorzec do uniknięcia: ogólna „ocena zabudowy” dająca fałszywą pewność.

## Assumptions to validate

### Nazwa Parcelio jest zajęta

**[F]** parcelio.pl oferuje wstępną analizę działek w Polsce (operator Kandyb Studio, zamówienia zapowiedziane). parcelio.app działa w nieruchomościach w Hiszpanii. **Nie używać tej nazwy.**

Wstępne sprawdzenie domen (bez znaków towarowych):

| Nazwa | .com | .pl | .app |
|---|---|---|---|
| Landwera | wolna | wolna | niesprawdzona |
| DzialkIQ | wolna | wolna | wolna |
| Plotiva | zajęta | wolna | wolna |
| Geovera | zajęta | wolna | wolna |
| Terralens, Plotwise | zajęta | wolna | zajęta |
| Grunto | zajęta | zajęta | wolna |

Rekomendacja: **Landwera** (działa międzynarodowo), po sprawdzeniu w EUIPO i UPRP.

### Budżet

Kurs NBP z 23.12.2026: 4,1542 zł/USD. Kwoty bez VAT.

| Wariant produkcji | Miesięcznie | Limit 200 zł |
|---|---|---|
| Vercel Pro 20 USD + Supabase Pro 25 USD + Railway 10–20 USD | ok. 228–270 zł | **przekroczony** |
| Railway także dla frontendu 15–20 USD + Supabase Pro 25 USD | ok. 166–187 zł | mieści się |
| Etap testowy: plany darmowe + Railway Hobby 5 USD | od ok. 21 zł | mieści się |

- **[W]** Vercel Hobby jest tylko do użytku niekomercyjnego. Darmowe projekty Supabase są wstrzymywane po tygodniu bezczynności; limit 2 aktywnych.
- **[H]** Zużycie Railway to szacunek (RAM 10 USD/GB/mies.).

Koszt AI raportu **[H]**: założenie 50 tys. tokenów wejścia i 9 tys. wyjścia łącznie z rozumowaniem (analiza 25k/4k, synteza 10k/3k, weryfikacja 15k/2k):

| Konfiguracja | Koszt |
|---|---|
| Sonnet 5.5 analiza, Haiku 5.5 reszta | ok. 0,39 zł |
| Sonnet 5.5 wszędzie | ok. 0,79 zł |
| Opus 5.5 analiza, Haiku 5.5 synteza, Sonnet 5.5 weryfikacja | ok. 0,97 zł |

Limit 2 zł jest realny. Cel 0,50 zł wymaga tańszego modelu w części kroków lub cache. Zapis w cache na poziomie uchwały ma duży potencjał, bo wiele działek dzieli ten sam plan.

### Pozostałe

- **[F]** PyMuPDF: AGPL albo licencja komercyjna Artifex. Zamiennik: pypdfium2 z Docling.
- **[W]** Serwer kafelków OSM nie jest dla produktu komercyjnego. OpenFreeMap dopuszcza użycie komercyjne bez gwarancji ciągłości, więc potrzebny zapas.
- **[H]** 95% raportów poniżej 120 s: do testu po zbudowaniu adapterów.

## Do not copy or build

Treści, grafiki, układ i branding obu serwisów; ich dane; funkcje z listy „Poza MVP”.

## Evidence or interview notes

- Serwisy: https://sprawdzdzialke.com/ , https://ongeo.pl/ , https://parcelio.pl/ (tylko strony główne)
- Prawo: https://api.sejm.gov.pl/eli/acts/DU/2026/538 , https://api.sejm.gov.pl/eli/acts/DU/2026/781
- Interpretacja WZ po 1.09.2026: https://wielgosziwspolnicy.eu/plan-ogolny-gminy-a-warunki-zabudowy-co-zmieni-sie-po-31-sierpnia-2026-r/
- Sanok: https://sanok.biuletyn.net/?bip=1&cid=368&bsc=N ; Zagórz: https://bip.zagorz.pl/artykul/13-uchwalony-plan-ogolny
- Rzeszów: https://rejestr-urbanistyczny.gov.pl/published/details/pog/3363 , https://torzeszow.pl/news/rzeszow-nie-zdazy-z-planem-ogolnym-miasto-na-wz-kach , https://rzeszow.geoportal-krajowy.pl/mpzp
- SOPO, warunki: https://cbdgmapa.pgi.gov.pl/arcgis/rest/services/geozagrozenia/sopo_obszary/MapServer
- Ceny: https://vercel.com/docs/plans/hobby , https://supabase.com/pricing , https://docs.railway.com/reference/pricing/plans ; ceny modeli Claude z dokumentacji Anthropic, stan 2026-11-03
- Licencje: https://artifex.com/licensing , https://operations.osmfoundation.org/policies/tiles/ , https://openfreemap.org
