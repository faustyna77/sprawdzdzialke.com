---
project_id: geoai-property-intelligence
status: stack-selected
updated: 2026-12-28
---

## Product constraints

Wynik deterministyczny i odtwarzalny, źródła zawodne, raport do 120 s dla 95% przypadków, wymienne modele AI, uruchamianie poza jednym dostawcą, dane użytkowników w UE.

## Selected stack

| Warstwa | Wybór |
|---|---|
| Frontend | Next.js, TypeScript, Tailwind, shadcn/ui, MapLibre GL JS |
| API | Python, FastAPI, Pydantic, SSE |
| Worker | ten sam obraz co API, kolejka w PostgreSQL (`FOR UPDATE SKIP LOCKED`) |
| GIS | PostGIS, Shapely, GeoPandas, PyProj; obliczenia w EPSG:2180 |
| AI | LangGraph z checkpointami w PostgreSQL, structured output |
| RAG | pgvector + wyszukiwanie pełnotekstowe PostgreSQL |
| Dokumenty | Docling, **pypdfium2** zamiast PyMuPDF (licencja AGPL) |
| PDF | HTML i Playwright |
| Uruchamianie | Docker, Docker Compose |

```mermaid
flowchart LR
  U[Next.js + MapLibre] -->|REST, SSE| A[FastAPI]
  A --> DB[(PostgreSQL: PostGIS, pgvector, kolejka, checkpointy)]
  DB --> W[Worker]
  W --> S[Adaptery źródeł] --> R[Rejestry publiczne]
  W --> G[Silnik GIS i reguły ocen]
  G --> L[LangGraph: dokumenty, synteza, weryfikacja]
  L --> M[Adapter modeli] --> P[Claude, OpenAI, OpenRouter, Ollama, LM Studio, vLLM]
  L --> F[Raport HTML i PDF] --> O[Storage]
```

Przepływ AI: analiza dokumentów → synteza → weryfikacja. Weryfikacja może raz cofnąć do syntezy; potem niepotwierdzone zdania są usuwane. Przekroczenie budżetu kończy raport na ocenach deterministycznych i cytatach.

### Modele

Konfiguracja osobno dla każdego kroku. Propozycja startowa do testu jakości: `claude-sonnet-5-5` dla analizy prawnej, `claude-haiku-5-5` dla syntezy i weryfikacji. `claude-opus-5-5` jako wariant porównawczy dla analizy. Weryfikacja cytatu (czy tekst istnieje w dokumencie) jest kodem, nie modelem. Embeddingi: test BGE-M3, Multilingual E5 i Qwen3 Embedding na uchwałach pilotażowych.

## Data, auth, and integrations

- **Adapter źródła** zwraca: stan (`ok`, `empty_covered`, `no_coverage`, `error`), dane, układ, datę danych, datę pobrania, URL, licencję. Tylko `ok` i `empty_covered` mogą prowadzić do GREEN.
- **Walidacja treści**, nie kodu HTTP: usługi zwracają wyjątki z kodem 200.
- **Układy:** wejście m.in. EPSG:2178, obliczenia EPSG:2180, mapa EPSG:3857. Kolejność osi testowana.
- **Gminy** po TERYT. Status planu uzgadniany z dziennikiem urzędowym; niezgodność dat → UNKNOWN lub YELLOW.
- **Dokumenty planistyczne** przetwarzane wcześniej, wersjonowane skrótem pliku.
- **Supabase (UE):** Auth, PostgreSQL, Storage, RLS. Kod używa standardowego PostgreSQL i interfejsu S3; logowanie za interfejsem, aby zmiana dostawcy była możliwa.
- **MCP:** tylko narzędzia agentów (dokumenty, przepisy, wyniki GIS).
- **Dokumenty są niezaufane:** treść uchwał nie jest instrukcją dla modelu.
- **Podkład mapy:** OpenFreeMap z zapasowym stylem i wymaganym oznaczeniem autorów.

## Quality strategy

- pytest, Ruff, mypy, Vitest, ESLint, Playwright E2E.
- Testy kontraktowe adapterów na nagranych odpowiedziach; prawdziwe źródła w osobnym cyklicznym teście.
- GIS: znane geometrie. RLS i izolacja użytkowników. Migracje.
- AI: poprawność cytatów, halucynacje, prompt injection, limity kosztu.
- Awaria źródła, wznowienie LangGraph, brak duplikatów raportów.
- Nieudany test blokuje połączenie zmian.

## Deployment target

- **Środowiska:** development (Docker Compose), staging, production.
- **Staging:** Vercel (frontend), Railway EU West (API i worker), Supabase UE. `auto_deploy: no`.
- **Production:** frontend na Vercel (decyzja użytkownika 2026-12-28), API i worker na Railway, Supabase. Szacunek 228–270 zł/mies., czyli ponad pierwotny limit 200 zł.
- CI/CD: GitHub Actions według 12 kroków z wywiadu; produkcja po ręcznym zatwierdzeniu, z rollbackiem do poprzedniego obrazu.

## Operational constraints

- Limity: hosting 200 zł/mies. (przy Vercel Pro do podniesienia przed produkcją); AI cel 0,50 zł, maksimum 2 zł na raport.
- Obecna maszyna ma ok. 3 GB RAM, 8,6 GB wolnego dysku i nie wykryto karty NVIDIA. Pełny zestaw i modele lokalne trzeba uruchamiać gdzie indziej.
- Sentry i Langfuse w UE, bez danych osobowych w śladach.

## Alternatives rejected

- Redis i osobna baza wektorowa: zbędne w skali MVP.
- PyMuPDF: ryzyko AGPL w zamkniętym SaaS.
- Agent dla każdego obszaru: droższy i trudniejszy w testach; graf zostawia na to miejsce.
- Kafelki tile.openstreetmap.org: nie do produktu komercyjnego.

## Open technical questions

- Adresy WFS Rejestru Urbanistycznego (z tej maszyny brak odpowiedzi).
- Dane wektorowe powodzi do dokładnych przecięć.
- Maszyna do modeli lokalnych.
