---
project_id: geoai-property-intelligence
status: planned
updated: 2026-12-28
---

## Goal

Działające MVP: od wskazania działki do sprawdzonego raportu PDF w historii, na prawdziwych danych publicznych.

## Scope and non-goals

Zakres: F1–F16 z `product-brief.md`. Wykluczenia: sekcja Non-goals tamże.

## Assumptions to resolve

| Decyzja | Kto | Najpóźniej |
|---|---|---|
| Zgoda na bootstrap i implementację | użytkownik | przed fazą 0 |
| Nazwa produktu | użytkownik | przed fazą 9 |
| Reguła podstawy zabudowy | prawnik lub urbanista | przed końcem fazy 4 |
| Użycie SOPO | PIG-PIB | przed produkcją |
| Osoba oceniająca 20 działek | użytkownik | przed fazą 8 |
| Hosting produkcyjny i budżet | użytkownik | przed produkcją |

## Implementation phases

Każda faza kończy się osobnym przeglądem.

### Faza 0: szkielet
- **Zakres:** `apps/web`, `apps/api`, Docker Compose, migracje, CI, AGENTS.md. **Zależności:** zgoda na kod.
- **Test:** lint, typy, build i test zdrowia API w CI.
- **Kryterium:** jedno polecenie uruchamia aplikację, a CI jest zielone.

### Faza 1: wybór działki
- **Zakres:** adaptery ULDK i UUG, ekrany 1 i 3, geometria i wymiary, tokeny wizualne (F1, F2). **Zależności:** 0.
- **Obszar:** `apps/api/sources`, `apps/api/gis`, `apps/web/app`.
- **Test:** kontrakty na nagraniach, znane geometrie, E2E wyszukiwania trzema sposobami.
- **Kryterium:** działki z trzech gmin mają zgodną powierzchnię geometryczną; awaria ULDK daje jasny komunikat.

### Faza 2: konto i zadania
- **Zakres:** Auth, RLS, kolejka, SSE, ekrany 2, 4, 7, 8 (F13–F16 bez AI). **Zależności:** 1.
- **Test:** izolacja dwóch użytkowników, wznowienie po restarcie workera, brak duplikatów.
- **Kryterium:** zadanie przeżywa restart, a cudze dane są niedostępne.

### Faza 3: źródła krajowe
- **Zakres:** GDOŚ, ISOK, SOPO, NMT, KIUT, BDOT10k, OSM (F5–F8). **Zależności:** 2.
- **Test:** dla każdego źródła: wynik, pusto z pokryciem, brak pokrycia, wyjątek z HTTP 200, timeout.
- **Kryterium:** żaden błąd ani brak pokrycia nie daje GREEN.

### Faza 4: planowanie przestrzenne
- **Zakres:** plan ogólny z GML (Sanok, Zagórz), status Rzeszowa, rejestr uchwał MPZP, reguła podstawy zabudowy (F3 bez AI, F4). **Zależności:** 3.
- **Test:** strefy i OUZ w znanych punktach, transformacja EPSG:2178, sprzeczne daty, odróżnienie miasta i gminy wiejskiej Sanok.
- **Kryterium:** każda sytuacja z tabeli reguły ma test; regułę zatwierdził specjalista.

### Faza 5: raport bez AI
- **Zakres:** ekran 5, warstwy, oceny, PDF, historia wersji (F9, F10, F12, F15). **Zależności:** 4.
- **Test:** E2E pełnej ścieżki, porównanie PDF z raportem, dostępność.
- **Kryterium:** użyteczny raport powstaje bez modelu językowego.

### Faza 6: dokumenty i RAG
- **Zakres:** import uchwał, OCR, podział, embeddingi, wyszukiwanie, ekran 6 (F11). **Zależności:** 4.
- **Test:** zestaw pytań do uchwał z oczekiwaną stroną; porównanie trzech modeli embeddingów.
- **Kryterium:** wybrany model ma zapisany wynik testu; cytat otwiera właściwą stronę.

### Faza 7: agenci
- **Zakres:** adapter modeli, LangGraph, trzy role, limity kosztów, Langfuse (F3, F16). **Zależności:** 5, 6.
- **Test:** zmyślone cytaty, prompt injection, przekroczenie budżetu, wznowienie, drugi dostawca i model lokalny.
- **Kryterium:** 100% cytatów istnieje w dokumentach; AI nie zmienia ocen przestrzennych; koszt najwyżej 2 zł na raport.

### Faza 8: jakość na prawdziwych działkach
- **Zakres:** 20 działek wzorcowych, wydajność, bezpieczeństwo. **Zależności:** 7 i osoba oceniająca.
- **Test:** porównanie z oceną człowieka, pomiar czasu, skan bezpieczeństwa.
- **Kryterium:** wszystkie krytyczne oceny zgodne; 95% raportów poniżej 120 s przy sprawnych źródłach.

### Faza 9: staging
- **Zakres:** wdrożenie, monitoring, rollback, ekran 9. **Zależności:** 8, konta dostawców, zgoda na wdrożenie.
- **Test:** smoke test i próba rollbacku.
- **Kryterium:** cały proces działa pod adresem staging.

Produkcja jest osobną decyzją po fazie 9.

## Acceptance checks

- Pełny proces od rejestracji do historii przechodzi E2E.
- Każda ocena ma źródło, uzasadnienie, niepewność oraz datę lub informację o jej braku.
- Awaria każdego źródła daje UNKNOWN i częściowy raport.
- Każde twierdzenie prawne ma cytat.
- Usunięcie konta usuwa dane i pliki.

## Risks

| Ryzyko | Ograniczenie |
|---|---|
| Błędna interpretacja nowych zasad WZ | reguła zatwierdzona przez specjalistę, testy każdej sytuacji |
| Brak danych udaje brak zagrożenia | stany adapterów i testy wyjątków z HTTP 200 |
| Błędne daty w GML | uzgadnianie z dziennikiem urzędowym |
| Warunki SOPO | ostrożna prezentacja, zapytanie do PIG-PIB |
| Przekroczony hosting | frontend na Railway lub wyższy limit |
| Słaba jakość skanów uchwał | OCR z oceną jakości, UNKNOWN przy niskiej pewności |
| Konkurenci z podobnym raportem | przewaga: źródła, UNKNOWN i cytaty |

## Deferred work

Porównywanie, wycena, ocena inwestycyjna, płatności, agenci dziedzinowi, monitoring zmian, logowanie Google, kolejne gminy.
