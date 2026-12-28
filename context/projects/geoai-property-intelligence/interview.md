---
project_id: geoai-property-intelligence
date: 2026-12-28
status: complete
---

# Wywiad

Odpowiedzi użytkownika zapisane dosłownie. Interpretacja odpowiedzi zbiorczych jest na końcu.

## Część 1/5: źródło i produkt

> # Część 1/5: źródło i produkt
>
> ## 1. Inspiracja
>
> Główną aplikacją referencyjną jest:
>
> https://sprawdzdzialke.com/
>
> Dodatkową inspiracją jest https://ongeo.pl/.
>
> Chcę stworzyć niezależną, działającą aplikację inspirowaną funkcjonalnościami tych produktów, posiadającą własną nazwę, identyfikację wizualną, interfejs i architekturę technologiczną. Nie chodzi wyłącznie o stworzenie landing page'a.
>
> ## 2. Pomysł
>
> Tak, aplikacja ma umożliwiać użytkownikowi podanie adresu, numeru ewidencyjnego działki lub wybranie nieruchomości na interaktywnej mapie.
>
> Następnie system automatycznie pobiera dane z dostępnych rejestrów publicznych, analizuje je i generuje kompleksowy raport dotyczący nieruchomości.
>
> Raport powinien obejmować:
>
> - Granice, powierzchnię i geometrię działki.
> - Miejscowy plan zagospodarowania przestrzennego (MPZP).
> - Plan ogólny gminy.
> - Możliwości i ograniczenia zabudowy.
> - Dostęp do drogi publicznej.
> - Dostępność mediów.
> - Zagrożenia powodziowe.
> - Zagrożenia osuwiskowe.
> - Ograniczenia środowiskowe.
> - Obszary chronione.
> - Ukształtowanie i nachylenie terenu.
> - Infrastrukturę przebiegającą przez działkę.
> - Potencjalne ryzyka inwestycyjne.
> - Rekomendacje dotyczące dalszych działań.
>
> Dodatkowo chcę wykorzystać sztuczną inteligencję, Agentic RAG, LangGraph oraz wyspecjalizowanych agentów AI do interpretowania danych przestrzennych, dokumentów planistycznych i przepisów prawnych.
>
> Docelowo aplikacja powinna również umożliwiać porównywanie kilku działek, szacowanie ich wartości oraz ocenę potencjału inwestycyjnego.
>
> ## 3. Główny użytkownik
>
> **a) Osoba kupująca działkę pod dom.**
>
> Głównym odbiorcą na etapie MVP jest osoba prywatna, która planuje zakup działki pod budowę domu jednorodzinnego, ale nie posiada specjalistycznej wiedzy z zakresu geodezji, prawa budowlanego, planowania przestrzennego i analizy nieruchomości.
>
> W przyszłości aplikacja będzie rozwijana również dla pośredników, deweloperów, inwestorów, architektów i geodetów.
>
> ## 4. Problem
>
> Największym problemem użytkownika jest ryzyko zakupu działki, na której nie będzie mógł zrealizować planowanej inwestycji lub której przygotowanie do zabudowy będzie wiązało się z nieprzewidzianymi kosztami.
>
> Informacje o nieruchomości są rozproszone pomiędzy wieloma rejestrami, mapami, dokumentami i urzędami. Ich poprawna interpretacja wymaga specjalistycznej wiedzy.
>
> Użytkownik może nie wiedzieć, że działka:
>
> - Posiada ograniczenia zabudowy.
> - Nie ma prawnie zapewnionego dostępu do drogi publicznej.
> - Znajduje się na terenie zalewowym.
> - Nie posiada możliwości przyłączenia mediów.
> - Jest objęta ochroną środowiskową.
> - Znajduje się na terenie zagrożonym osuwiskami.
> - Posiada ograniczenia wynikające z przebiegającej infrastruktury technicznej.
>
> Aplikacja ma pomóc wykryć te problemy jeszcze przed zakupem nieruchomości.
>
> ## 5. Obecne rozwiązanie
>
> Obecnie użytkownik samodzielnie wyszukuje informacje, korzystając z takich źródeł jak:
>
> - Geoportal.
> - ULDK GUGiK.
> - OnGeo.
> - Wody Polskie i ISOK.
> - GDOŚ.
> - OpenStreetMap.
> - Elektroniczne Księgi Wieczyste.
> - Biuletyny Informacji Publicznej gmin.
> - Dokumenty MPZP.
> - Urzędy gmin i starostwa powiatowe.
> - Konsultacje z geodetą, architektem lub prawnikiem.
>
> Samodzielna analiza może zajmować od kilku godzin do kilku dni. Dodatkowe konsultacje ze specjalistami mogą kosztować od kilkuset do kilku tysięcy złotych, zależnie od zakresu analizy.
>
> Największym kosztem jest jednak ryzyko podjęcia błędnej decyzji zakupowej, która może prowadzić do strat finansowych lub uniemożliwić realizację inwestycji.
>
> Podane koszty i czas są wstępnymi hipotezami biznesowymi wymagającymi weryfikacji.
>
> ## 6. Kluczowa reguła
>
> **b) Oceniać działkę za pomocą systemu zielonego, żółtego i czerwonego światła przy każdym analizowanym ryzyku.**
>
> System powinien stosować cztery poziomy oceny:
>
> - GREEN – nie zidentyfikowano istotnych ograniczeń w dostępnych danych.
> - YELLOW – występują ograniczenia wymagające dodatkowej weryfikacji.
> - RED – wykryto istotne ograniczenia lub zagrożenia dla planowanej inwestycji.
> - UNKNOWN – brak wystarczających danych do przeprowadzenia oceny.
>
> Każda ocena powinna zawierać:
>
> - Uzasadnienie.
> - Źródło danych.
> - Datę aktualności danych, jeśli jest dostępna.
> - Informację o poziomie niepewności.
> - Rekomendowane dalsze działania.
>
> Najważniejszą zasadą jest to, że aplikacja nie może wymyślać danych ani przedstawiać braku informacji jako braku zagrożenia.
>
> Obliczenia przestrzenne powinny być wykonywane przez deterministyczne mechanizmy GIS, natomiast sztuczna inteligencja powinna odpowiadać za interpretację wyników, analizę dokumentów oraz generowanie zrozumiałych rekomendacji.
>
> Aplikacja ma wspomagać decyzję inwestycyjną, ale nie może gwarantować możliwości zabudowy ani zastępować wiążących decyzji administracyjnych.

## Część 2/5: MVP

> # Część 2/5: MVP
>
> ## 1. Nazwa produktu
>
> Brak ostatecznej nazwy. Zaproponuj kilka nazw na etapie designu.
>
> Preferuję krótką, nowoczesną nazwę kojarzącą się z nieruchomościami, analizą przestrzenną i sztuczną inteligencją. Powinna umożliwiać w przyszłości ekspansję na rynki zagraniczne.
>
> Roboczy identyfikator projektu: `geoai-property-intelligence`.
>
> ## 2. Główna ścieżka użytkownika
>
> OK.
>
> Dodatkowo chciałabym uwzględnić:
>
> - Interaktywną mapę z możliwością włączania i wyłączania poszczególnych warstw tematycznych.
> - Wyświetlanie ograniczeń bezpośrednio na mapie działki.
> - Możliwość podglądu dokumentów źródłowych.
> - Możliwość ponownego wygenerowania raportu po aktualizacji danych.
> - Historię wygenerowanych raportów.
>
> ## 3. Zakres raportu
>
> OK.
>
> Dodatkowo w MVP chciałabym uwzględnić:
>
> - Obliczenie obwodu i podstawowych wymiarów działki.
> - Wizualizację sieci infrastrukturalnych na mapie.
> - Wskazywanie potencjalnych stref ograniczających zabudowę, jeśli istnieją odpowiednie dane.
> - Podsumowanie najważniejszych zagrożeń.
> - Listę dokumentów, które użytkownik powinien uzyskać przed zakupem.
> - Listę rekomendowanych dalszych działań.
> - Informację o kompletności i aktualności danych.
>
> Zgadzam się, że sąsiedztwo drogi nie potwierdza prawnego dostępu do drogi publicznej, a obecność sieci infrastrukturalnej nie gwarantuje możliwości wykonania przyłącza.
>
> Porównywanie działek, szacowanie wartości i zaawansowaną ocenę potencjału inwestycyjnego pozostawiamy na kolejne etapy.
>
> ## 4. Zasięg
>
> Wybieram wariant A.
>
> Cała Polska w zakresie dostępnych danych krajowych, natomiast szczegółowa analiza dokumentów MPZP początkowo w trzech jednostkach samorządowych:
>
> - Sanok – gmina miejska.
> - Zagórz – gmina miejsko-wiejska.
> - Rzeszów – gmina miejska.
>
> Ostateczny wybór gmin pilotażowych powinien zostać potwierdzony po sprawdzeniu dostępności, kompletności i formatów dokumentów planistycznych.
>
> Architektura systemu powinna umożliwiać późniejsze dodawanie kolejnych gmin poprzez niezależne adaptery źródeł danych, bez konieczności przebudowy całej aplikacji.
>
> Docelowo aplikacja ma obsługiwać całą Polskę.
>
> ## 5. AI w MVP
>
> Wybieram wariant A, ale architektura od początku powinna umożliwiać rozbudowę do wariantu B.
>
> W MVP wykorzystujemy LangGraph i trzy wyspecjalizowane role:
>
> 1. Legal & Document Analysis Agent – analiza dokumentów planistycznych i przepisów wraz z cytatami.
> 2. Report Synthesis Agent – synteza wyników analizy i generowanie raportu.
> 3. Verification Agent – weryfikacja zgodności odpowiedzi ze źródłami oraz wykrywanie nieuzasadnionych twierdzeń.
>
> Chciałabym również wykorzystać:
>
> - Agentic RAG.
> - Structured Output.
> - Conditional Edges.
> - Checkpointing.
> - Persistence.
> - Streaming postępu analizy.
> - Mechanizmy ponawiania nieudanych operacji.
> - Subgraphs, jeśli będą uzasadnione architektonicznie.
> - MCP do integracji wybranych narzędzi i źródeł danych.
>
> Obliczenia GIS i oceny wynikające z danych przestrzennych muszą być wykonywane przez deterministyczne mechanizmy backendowe.
>
> AI odpowiada za interpretację, analizę dokumentów, wyjaśnianie wyników oraz generowanie rekomendacji.
>
> Docelowo system zostanie rozszerzony o niezależnych agentów odpowiedzialnych za analizę środowiskową, infrastrukturalną, prawną, przestrzenną i inwestycyjną.
>
> ## 6. Konta i płatności
>
> Wybieram wariant B.
>
> MVP powinno zawierać:
>
> - Rejestrację i logowanie.
> - Konto użytkownika.
> - Historię raportów.
> - Zapisywanie analizowanych działek.
> - Pobieranie raportów PDF.
> - Usuwanie zapisanych raportów i konta.
> - Możliwość ponownego wygenerowania raportu.
>
> Na etapie MVP nie wdrażamy rzeczywistych płatności, ale architektura powinna umożliwiać późniejsze wprowadzenie:
>
> - Płatności za pojedynczy raport.
> - Pakietów raportów.
> - Abonamentów miesięcznych.
> - Planów dla profesjonalistów.
> - Darmowych limitów analiz.
>
> ## 7. Czego MVP nie robi
>
> OK.
>
> MVP nie obejmuje:
>
> - Gwarantowania możliwości zabudowy.
> - Wydawania wiążących opinii prawnych.
> - Profesjonalnej wyceny nieruchomości.
> - Automatycznego pobierania ksiąg wieczystych.
> - Porównywania wielu działek.
> - Automatycznego generowania projektów budowlanych.
> - Automatycznego składania wniosków urzędowych.
> - Monitorowania zmian planistycznych.
> - Natywnej aplikacji mobilnej.
> - Rzeczywistych płatności.
> - Kopiowania treści, grafik i wyglądu konkurencyjnych produktów.
>
> Aplikacja internetowa powinna jednak być responsywna i działać poprawnie na komputerach, tabletach oraz telefonach.
>
> ## 8. Kiedy MVP jest udane?
>
> Akceptuję zaproponowane kryteria z następującymi doprecyzowaniami:
>
> ### Wydajność
>
> - Co najmniej 95% standardowych raportów powstaje w czasie krótszym niż 120 sekund przy poprawnie działających źródłach danych.
> - Użytkownik widzi aktualny postęp analizy.
> - Awaria pojedynczego źródła nie blokuje wygenerowania pozostałej części raportu.
>
> ### Wiarygodność
>
> - Każda ocena posiada źródło, uzasadnienie oraz datę aktualności danych lub informację o jej braku.
> - Brak danych lub awaria źródła powoduje status UNKNOWN dla zależnych od niego ocen, nigdy automatycznie GREEN.
> - System nie generuje fikcyjnych przepisów, dokumentów ani danych przestrzennych.
> - Każde istotne twierdzenie prawne wygenerowane przez AI posiada możliwe do zweryfikowania źródło.
>
> ### Testowanie
>
> - Minimum 20 rzeczywistych działek sprawdzonych ręcznie.
> - Przypadki testowe obejmują działki z różnymi rodzajami ograniczeń.
> - Wszystkie krytyczne oceny ryzyka są zgodne z przygotowaną oceną wzorcową.
> - System poprawnie obsługuje brak danych, błędy API, niekompletne dokumenty i sprzeczne informacje.
> - Testy jednostkowe, integracyjne i E2E.
> - Testy poprawności obliczeń GIS.
> - Testy jakości odpowiedzi generowanych przez AI.
> - Testy odporności na halucynacje modeli językowych.
>
> ### Funkcjonalność
>
> Użytkownik może przejść cały proces:
>
> Rejestracja → wybór działki → potwierdzenie nieruchomości → pobranie danych → analiza GIS → analiza AI → weryfikacja źródeł → raport → eksport PDF → zapis w historii.
>
> MVP powinno być rzeczywiście działającą aplikacją wykorzystującą prawdziwe dane z publicznych źródeł, a nie demonstracją opartą wyłącznie na danych przykładowych.

## Część 3/5: design

> potwierdzam- kontynuuj

## Część 4/5: technologia

> ok, W przypadku Parcelio zaakceptowałbym większość propozycji, ale zmieniłbym podejście do modeli AI. Ponieważ zależy Ci również na nauce wdrażania własnych modeli, vLLM, lokalnych LLM i orkiestracji agentów, nie uzależniałbym aplikacji wyłącznie od Claude.
>
> Na początek proponuję budżet **200 zł miesięcznie na hosting oraz maksymalnie 2 zł za analizę AI jednej działki**. Są to limity projektowe do zweryfikowania podczas researchu.
>
> # Część 4/5: technologia
>
> ## 1. Aplikacja
>
> OK. Akceptuję proponowany stack technologiczny:
>
> - Frontend: Next.js, TypeScript, Tailwind CSS, MapLibre GL JS, shadcn/ui.
> - Backend: Python, FastAPI.
> - Baza danych: PostgreSQL.
> - Obliczenia przestrzenne: PostGIS, Shapely, GeoPandas, PyProj.
> - Układ współrzędnych do obliczeń przestrzennych w Polsce: EPSG:2180.
> - Orkiestracja AI: LangGraph.
> - Checkpointing: PostgreSQL.
> - Zadania w tle: osobny worker z trwałą kolejką w PostgreSQL.
> - Streaming postępu: Server-Sent Events.
> - Wyszukiwanie semantyczne: pgvector.
> - Wyszukiwanie tekstowe: PostgreSQL Full-Text Search.
> - Generowanie PDF: HTML + Playwright.
> - Przetwarzanie dokumentów: Docling, PyMuPDF.
> - Konteneryzacja: Docker i Docker Compose.
>
> Zgadzam się, aby na etapie MVP nie wprowadzać Redisa ani osobnej bazy wektorowej.
>
> Architektura powinna być modularna i umożliwiać późniejszą wymianę poszczególnych komponentów.
>
> ## 2. Model AI
>
> Wybieram wariant A jako domyślny, ale z dodatkową obsługą innych dostawców.
>
> Chcę zastosować architekturę Model Provider Adapter, która umożliwi korzystanie z:
>
> - Anthropic Claude.
> - OpenAI.
> - OpenRouter.
> - Ollama.
> - LM Studio.
> - vLLM.
> - Własnych modeli udostępnianych przez API kompatybilne z OpenAI.
>
> Model powinien być konfigurowalny osobno dla każdego etapu analizy.
>
> Przykładowo:
>
> - Mocniejszy model do analizy prawnej.
> - Tańszy model do ekstrakcji i klasyfikacji danych.
> - Niezależny etap weryfikacji odpowiedzi.
> - Lokalny model do wybranych operacji niewymagających zaawansowanego rozumowania.
>
> Do embeddingów proponuję przetestować otwarte modele wielojęzyczne:
>
> - BGE-M3.
> - Multilingual E5.
> - Qwen3 Embedding.
>
> Wybór modelu powinien wynikać z testów na rzeczywistych polskich dokumentach planistycznych.
>
> Chcę mieć możliwość uruchamiania całego systemu zarówno z wykorzystaniem komercyjnych API, jak i lokalnych modeli językowych.
>
> Należy również monitorować:
>
> - Koszt każdego wywołania.
> - Zużycie tokenów.
> - Czas odpowiedzi.
> - Poprawność cytowań.
> - Jakość odpowiedzi.
> - Liczbę ponowień.
> - Łączny koszt wygenerowania raportu.
>
> ## 3. Źródła danych
>
> OK. Akceptuję proponowane źródła.
>
> - ULDK i usługi adresowe GUGiK.
> - Geoportal.
> - Krajowe usługi planistyczne.
> - BIP-y Sanoka, Zagórza i Rzeszowa.
> - Wody Polskie i ISOK.
> - PIG-PIB.
> - GDOŚ.
> - NMT.
> - KIUT.
> - BDOT10k.
> - OpenStreetMap.
> - ELI i ISAP jako potencjalne źródła przepisów prawnych.
>
> OnGeo oraz SprawdźDziałkę.com traktujemy wyłącznie jako inspirację produktową, a nie źródła danych.
>
> Każde źródło powinno posiadać niezależny adapter odpowiedzialny za:
>
> - Pobieranie danych.
> - Walidację odpowiedzi.
> - Normalizację formatów.
> - Transformację układów współrzędnych.
> - Obsługę błędów.
> - Timeout i retry.
> - Cache zgodny z warunkami wykorzystania danych.
> - Rejestrowanie źródła i daty pobrania.
> - Monitorowanie dostępności.
>
> Zgadzam się, aby MCP wykorzystywać wyłącznie tam, gdzie jest uzasadnione, np. do udostępniania agentom narzędzi wyszukiwania dokumentów, przepisów i wyników analiz GIS.
>
> Pobieranie danych przestrzennych powinno być realizowane przez deterministyczne adaptery backendowe.
>
> Przed implementacją należy zweryfikować dostępność usług, dokumentację, limity, licencje oraz warunki komercyjnego wykorzystania danych.
>
> ## 4. Konta i pliki
>
> OK. Supabase w regionie UE.
>
> Zakres:
>
> - Supabase Auth.
> - Rejestracja i logowanie e-mailem oraz hasłem.
> - Resetowanie hasła.
> - Weryfikacja adresu e-mail.
> - PostgreSQL.
> - PostGIS.
> - pgvector.
> - Supabase Storage do przechowywania raportów PDF.
> - Row Level Security.
> - Izolacja danych użytkowników.
> - Prywatne zasobniki plików.
> - Podpisywane, czasowe adresy URL do pobierania raportów.
> - Usuwanie konta i danych użytkownika.
>
> Logowanie Google pozostawiamy na kolejny etap.
>
> ## 5. Hosting
>
> Wybieram wariant A na etapie MVP.
>
> - Vercel – frontend.
> - Railway – backend i worker.
> - Supabase – baza danych, uwierzytelnianie i pliki.
> - Langfuse – monitoring AI.
> - Sentry – monitoring błędów.
>
> Usługi powinny być wdrażane w regionach UE, o ile wybrani dostawcy zapewniają odpowiednią konfigurację.
>
> Jednocześnie zależy mi na architekturze niezależnej od konkretnego dostawcy hostingu.
>
> Projekt powinien posiadać Dockerfile oraz Docker Compose, aby możliwe było uruchomienie go:
>
> - Lokalnie na komputerze.
> - Na własnym serwerze.
> - Na VPS.
> - W środowisku chmurowym.
> - Na serwerze GPU w przypadku lokalnych modeli AI.
>
> Nie chcę uzależniać całej aplikacji od usług jednego dostawcy.
>
> Dostępność istniejących kont i infrastruktury potwierdzę przed wdrożeniem.
>
> ## 6. Budżet
>
> Proponowane początkowe limity:
>
> - Hosting: maksymalnie 200 zł miesięcznie.
> - Docelowy koszt AI jednego raportu: maksymalnie 0,50 zł.
> - Maksymalny dopuszczalny koszt AI jednego raportu: 2 zł.
>
> Są to limity do zweryfikowania podczas researchu i testów wydajnościowych.
>
> W środowisku developerskim preferuję korzystanie z lokalnych modeli AI oraz bezpłatnych planów usług, jeśli pozwalają na to warunki ich wykorzystania.
>
> System powinien posiadać mechanizmy kontroli kosztów:
>
> - Limity tokenów.
> - Limity liczby wywołań modeli.
> - Limity ponowień.
> - Cache wyników.
> - Wykorzystywanie wcześniej przetworzonych dokumentów.
> - Dobieranie modelu do złożoności zadania.
> - Limity liczby raportów na użytkownika.
> - Monitorowanie kosztów infrastruktury i AI.
> - Przerwanie lub ograniczenie analizy po przekroczeniu budżetu.
>
> Jeżeli zaproponowane limity okażą się nierealne, należy przed implementacją przedstawić alternatywy.
>
> ## 7. Testy i jakość
>
> OK.
>
> Akceptuję:
>
> - pytest.
> - Ruff.
> - mypy.
> - Vitest.
> - ESLint.
> - TypeScript type checking.
> - Playwright.
> - Testy GIS.
> - Testy agentów AI.
> - Testy RAG.
> - Testy integracji z zewnętrznymi API.
>
> Dodatkowo chciałabym uwzględnić:
>
> - Testy kontraktowe adapterów źródeł danych.
> - Testy migracji bazy danych.
> - Testy izolacji danych użytkowników.
> - Testy Row Level Security.
> - Testy bezpieczeństwa API.
> - Testy wydajnościowe.
> - Testy odporności na prompt injection w dokumentach.
> - Testy generowania fikcyjnych cytatów.
> - Testy przekroczenia limitów kosztów.
> - Testy awarii poszczególnych źródeł.
> - Testy wznawiania przerwanej analizy LangGraph.
> - Testy ponownego wykonania zadań bez duplikowania raportów.
>
> Nieudane testy blokują połączenie zmian do głównej gałęzi repozytorium.
>
> ## 8. CI/CD i monitoring
>
> Tak, repozytorium będzie znajdować się na GitHubie.
>
> Akceptuję:
>
> - GitHub Actions.
> - Sentry.
> - Langfuse.
> - Automatyczne testy.
> - Automatyczny deployment.
> - Monitoring dostępności źródeł danych.
>
> Chcę posiadać trzy środowiska:
>
> - Development.
> - Staging.
> - Production.
>
> Pipeline CI/CD powinien obejmować:
>
> 1. Linting.
> 2. Kontrolę typów.
> 3. Testy jednostkowe.
> 4. Testy integracyjne.
> 5. Testy E2E.
> 6. Skanowanie zależności i sekretów.
> 7. Budowanie obrazów Docker.
> 8. Wdrożenie na środowisko staging.
> 9. Smoke tests.
> 10. Zatwierdzenie wdrożenia produkcyjnego.
> 11. Deployment produkcyjny.
> 12. Możliwość rollbacku.
>
> Monitoring powinien obejmować:
>
> - Dostępność aplikacji.
> - Dostępność poszczególnych źródeł danych.
> - Czas generowania raportów.
> - Liczbę błędów.
> - Stan kolejki zadań.
> - Zużycie tokenów.
> - Koszty modeli AI.
> - Jakość odpowiedzi agentów.
> - Poprawność cytowań.
> - Liczbę nieudanych analiz.
>
> Chcę również posiadać dokumentację techniczną w repozytorium, diagramy architektury Mermaid oraz pliki instrukcji dla agentów programistycznych, np. AGENTS.md.
>
> ## **Jak będzie wyglądała architektura Parcelio?**
>
> **Next.js + MapLibre**
>
> Vercel · Interfejs użytkownika i mapy
>
> **FastAPI**
>
> Railway · REST API + SSE
>
> **GIS Engine**
>
> PostGIS, Shapely, GeoPandas
>
> **Data Adapters**
>
> GUGiK, ISOK, GDOŚ, BIP
>
> **LangGraph Worker**
>
> Analiza · Synteza · Weryfikacja
>
> **Universal Model Provider**
>
> Claude
>
> OpenAI
>
> OpenRouter
>
> Ollama
>
> LM Studio
>
> vLLM
>
> **Supabase**
>
> PostgreSQL · PostGIS · pgvector · Auth · Storage · Checkpoints · Queue
>
> **Raport inwestycyjny HTML / PDF**
>
> ## **Symulator miesięcznych kosztów aplikacji**
>
> Hosting miesięczny
>
> **200 zł**
>
> Liczba raportów miesięcznie
>
> **100**
>
> Koszt AI jednego raportu
>
> **0.50 zł**
>
> Miesięczny koszt AI
>
> # **50.00 zł**
>
> Łączny koszt miesięczny
>
> # **250.00 zł**
>
> Hosting200 zł
>
> AI50.00 zł
>
> Symulacja budżetu, a nie aktualny cennik dostawców. Nie obejmuje ewentualnych opłat za dane, transfer i dodatkowe usługi.
>
> Najważniejsze jest zachowanie możliwości wymiany modeli AI i uruchamiania aplikacji na własnej infrastrukturze. Dzięki temu Parcelio będzie nie tylko produktem SaaS, ale również projektem pozwalającym rozwijać kompetencje z zakresu AI Engineering, GeoAI, Data Engineering, LLMOps i DevOps.
>
> Nie zakładałem, że masz już konta na Vercel, Railway lub Supabase. Zaproponowane limity finansowe, dostępność regionów UE i koszty usług wymagają weryfikacji przed wdrożeniem.

## Część 5/5: zakres, zgody i wdrożenie

> wszystko na tak

## Interpretacja odpowiedzi zbiorczych

- **Część 3 („potwierdzam- kontynuuj”)**: przyjęto wszystkie propozycje: bez Figmy, 9 ekranów, wariant 3a (logowanie przed raportem), 5a (bez jednego koloru dla działki), 8a (styl kartograficzny), interfejs po polsku, jasny motyw, nazwa robocza Parcelio.
- **Część 5 („wszystko na tak”)**: przyjęto wszystkie propozycje, w tym polecany zakres 1a `planning`. Ten wariant oznacza `bootstrap: no` i `implementation: no`. Ogólne „tak” nie zostało uznane za dosłowną zgodę na kodowanie.

## Pozycje nierozstrzygnięte

- Maszyna z GPU lub większą ilością RAM: brak parametrów.
- Termin MVP: nie podano.
- Osoba potwierdzająca oceny 20 działek wzorcowych: nie wskazano.

Żadna nie blokuje zakresu `planning`.

## Decyzja o ukończeniu

Wywiad kompletny dla zakresu `planning`.
