# Skill: Docker stack

## What it does
One root `Dockerfile` and one root `compose.yaml` build and run the whole app.
Postgres is the only service with data: tables, the job queue and the kv cache.

## Files involved
- `Dockerfile`: targets `backend`, `frontend`, `postgres`
- `compose.yaml`: services `postgres`, `migrate`, `backend`, `frontend`
- `backend/app/config.py`: `embed_worker`, `worker_concurrency`

## Flow
1. `postgres` starts and turns healthy.
2. `migrate` (backend image) runs `alembic upgrade head` once and exits 0.
3. `backend` starts after `migrate` succeeds: FastAPI plus the job worker in one process.
4. `frontend` starts after `backend` is healthy. It reaches the API at `API_INTERNAL_URL=http://backend:8000`.

Each service runs one process and has `mem_limit`. Measured idle on 19.12.2026:
backend ~90 MiB, frontend ~32 MiB, postgres ~45 MiB.

## Pitfalls
- The backend venv is built at `/app/backend` in `backend-build` and copied to the same path.
  Its scripts hold absolute paths, so never change one path without the other.
- The frontend runtime image has no `node_modules`: `astro build` bundles every dependency
  (`vite.ssr.noExternal` in `astro.config.mjs`). A package with native binaries needs a different plan.
- A failed migration stops `backend` from starting. Read `docker compose logs migrate`.

## How to extend
- Heavy or long jobs slow the API when the worker shares its process. Move the worker out:
  ```yaml
  backend:
    environment:
      EMBED_WORKER: "false"
  worker:
    build: { context: ., target: backend }
    command: ["worker"]
    environment: *backend-env
    mem_limit: 512m
    depends_on:
      migrate: { condition: service_completed_successfully }
  ```
  The `worker` has no HTTP server: add `healthcheck: { disable: true }`.
- A new service gets `TZ: Europe/Warsaw` and a `mem_limit`.
- Raise a `mem_limit` only after `docker stats` shows the service near it.
