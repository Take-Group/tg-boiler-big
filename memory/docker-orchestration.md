---
name: Docker orchestration
description: One root Dockerfile and one compose.yaml; Postgres only, one process per container, worker inside the API.
type: decision
---

- Postgres to jedyny serwis z danymi: tabele, kolejka zadań (Procrastinate), cache i limity (`app/core/kv.py`).
- Jeden proces na kontener: `postgres`, `migrate` (jednorazowo), `backend`, `frontend`.
- Worker kolejki chodzi w procesie API (`EMBED_WORKER=true`). Osobny kontener `worker`
  tylko dla ciężkich zadań (`skills/backend/docker.md`).
- Frontend: Astro SSR na Bunie, React tylko w wyspach.
- Na pusto stos bierze ok. 150 MiB RAM-u (backend ~80, frontend ~31, postgres ~35).

**Why:** większość appek nie potrzebuje osobnych serwerów kolejki i cache; każdy taki serwer
to stały koszt RAM-u i CPU.

**How to apply:** nie dodawaj osobnego serwera kolejki ani cache bez decyzji użytkownika.
Jedyna komenda startowa: `docker compose up -d --build` z katalogu głównego. Hot-reloadu
nie ma, obrazy są produkcyjne.

Wolumen PostgreSQL to `pgdata` projektu Compose (`tg-boiler-big_pgdata`).
