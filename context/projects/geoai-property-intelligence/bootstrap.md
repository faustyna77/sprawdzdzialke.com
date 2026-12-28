---
project_id: geoai-property-intelligence
status: bootstrapped
application_workspace: /home/t3factory/sprawdzdzialke.com
updated: 2026-12-28
---

## Scaffold command

Szkielet napisany ręcznie, bez generatora. Zależności: `uv sync` w `apps/api`, `npm ci` w `apps/web`.

## Created project structure

- `apps/api`: FastAPI, migracje Alembic, testy
- `apps/web`: Next.js, Tailwind, testy
- `infra/db`: PostgreSQL 17 z PostGIS i pgvector
- `docker-compose.yml`, `.github/workflows/ci.yml`, `AGENTS.md`

Artefakty workflow zachowane.

## Baseline verification

`docker compose up --wait` zakończone powodzeniem; strona i API odpowiadają. Szczegóły w `progress.md`.

## Known setup issues

- TypeScript 6 i ESLint 9 zamiast najnowszych: tego wymagają wtyczki ESLint używane przez Next 16.5. npm oznacza ESLint 9 jako niewspierany.
- shadcn/ui i MapLibre zostaną dodane z pierwszym ekranem, który ich używa (faza 1).
- Mało miejsca na dysku tej maszyny; obrazy usunięto po testach.
