# GeoAI Property Intelligence

Aplikacja, która przed zakupem działki pod dom zbiera dane z rejestrów publicznych i pokazuje ryzyka wraz ze źródłami. Nazwa jest robocza.

**Stan:** raport ocenia powódź, osuwiska, ochronę przyrody, nachylenie, drogi, media i linie energetyczne (faza 3). Planu miejscowego i ogólnego jeszcze nie sprawdza.

## Uruchomienie

Wymagany Docker z Compose.

```bash
docker compose up -d --build --wait
```

- Strona: http://localhost:3200
- API: http://localhost:8200/docs
- Skrzynka z wiadomościami, np. linkiem potwierdzającym konto: http://localhost:8325

Porty i hasło lokalnej bazy zmienisz w `.env` według `.env.example`. Mapę topograficzną powiatu sanockiego i Rzeszowa wczytuje `docker compose run --rm worker python -m geoai.sources.bdot 1817 1863` (kilka minut). Dane usuwa `docker compose down -v`. Wykonaj to raz, jeśli baza powstała przed fazą 2: schemat logowania tworzy się tylko w nowej bazie.

## Architektura

```mermaid
flowchart LR
  Web[apps/web: Next.js] -->|HTTP| Api[apps/api: FastAPI]
  Api --> Db[(PostgreSQL: PostGIS, pgvector)]
  Web -->|logowanie| Auth[GoTrue / Supabase Auth]
  Auth --> Db
  Api -->|sprawdzenie sesji| Auth
  Worker[worker: raporty] -->|kolejka| Db
  Worker --> Uldk
  Worker -->|ryzyka| Src[GDOŚ, Wody Polskie, PIG-PIB, NMT, KIUT, OSM]
  Api -->|działki| Uldk[ULDK GUGiK]
  Api -->|adresy| Uug[UUG GUGiK]
  Web -->|podkład| Ofm[OpenFreeMap]
```

Docelowa architektura i plan są w [`context/projects/geoai-property-intelligence`](context/projects/geoai-property-intelligence).

## Praca nad kodem

Polecenia i zasady dla ludzi oraz agentów: [`AGENTS.md`](AGENTS.md).
