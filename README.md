# GeoAI Property Intelligence

Aplikacja, która przed zakupem działki pod dom zbiera dane z rejestrów publicznych i pokazuje ryzyka wraz ze źródłami. Nazwa jest robocza.

**Stan:** szkielet aplikacji (faza 0). Wyszukiwanie działek i raport jeszcze nie działają.

## Uruchomienie

Wymagany Docker z Compose.

```bash
docker compose up -d --build --wait
```

- Strona: http://localhost:3200
- API: http://localhost:8200/docs

Porty i hasło lokalnej bazy zmienisz w `.env` według `.env.example`. Dane usuwa `docker compose down -v`.

## Architektura

```mermaid
flowchart LR
  Web[apps/web: Next.js] -->|HTTP| Api[apps/api: FastAPI]
  Api --> Db[(PostgreSQL: PostGIS, pgvector)]
```

Docelowa architektura i plan są w [`context/projects/geoai-property-intelligence`](context/projects/geoai-property-intelligence).

## Praca nad kodem

Polecenia i zasady dla ludzi oraz agentów: [`AGENTS.md`](AGENTS.md).
