---
name: Docker orchestration
description: One root Dockerfile and one compose.yaml; Postgres only, one process per container, worker inside the API.
type: decision
---

Decyzja użytkownika (2026-12-19), zastępuje układ z 2026-08-03 (jeden kontener
z supervisorem, Postgres + Redis + Temporal):

- Wszystko w Postgresie: kolejka zadań (Procrastinate), cache i limity (`app/core/kv.py`).
  **Why:** Temporal był używany w ~5%, a ciągnął setki MB RAM-u i CPU. Na pusto stary stos
  brał ~620 MiB, nowy ~165 MiB (pomiar 2026-12-19). Wzorzec wzięty z projektu PMS.
- Jeden proces na kontener: `postgres`, `migrate` (jednorazowo), `backend`, `frontend`. Bez supervisora.
- Worker kolejki chodzi w procesie API (`EMBED_WORKER=true`). Osobny kontener `worker`
  dopiero, gdy zadania są ciężkie (`skills/backend/docker.md`).
- Frontend to Astro na Bunie zamiast Next.js; React tylko w wyspach.

**How to apply:** nie dodawaj Redisa, Temporala ani innej kolejki bez pytania użytkownika.
Jedyna komenda startowa: `docker compose up -d --build` z katalogu głównego. Hot-reloadu
nie ma, obrazy są produkcyjne.

Wolumen PostgreSQL to `pgdata` projektu Compose (`tg-boiler-big_pgdata`).
