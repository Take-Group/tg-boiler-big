# syntax=docker/dockerfile:1.12
# TG Boiler Big: one Dockerfile, build context = repo root.
# Targets: backend (API with the job worker, migrations), frontend (Astro SSR on Bun), postgres.
# Every runtime image is slim, runs as non-root and holds no compilers, package managers or dev tools.

ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.14.0-python3.15-trixie-slim
ARG PYTHON_IMAGE=python:3.15.3-slim-trixie
ARG BUN_BUILD_IMAGE=oven/bun:1.5.0-slim
ARG BUN_RUNTIME_IMAGE=oven/bun:1.5.0-alpine


# --- Backend dependencies and code -------------------------------------------
# The venv stores absolute paths in its scripts, so it is built at the same path as in the final image.
FROM ${UV_IMAGE} AS backend-build
WORKDIR /app/backend
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-install-project --no-dev
COPY backend/ ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-dev


# --- Backend runtime: API (`serve`), worker (`worker`), migrations (`alembic upgrade head`) ---
FROM ${PYTHON_IMAGE} AS backend
ENV PYTHONUNBUFFERED=1 TZ=Europe/Warsaw HOST=0.0.0.0 PORT=8000 \
    MALLOC_ARENA_MAX=2 \
    PATH="/app/backend/.venv/bin:${PATH}"
# pip is never used at runtime, and its vendored libraries carry CVEs.
RUN rm -rf /usr/local/lib/python3.*/site-packages/pip* /usr/local/bin/pip* \
    && groupadd --system app && useradd --system --gid app --home-dir /app app
COPY --from=backend-build --chown=app:app /app/backend /app/backend
WORKDIR /app/backend
USER app
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
CMD ["serve"]


# --- Frontend build: astro build bundles every dependency into dist/ -------
FROM ${BUN_BUILD_IMAGE} AS frontend-build
WORKDIR /app/frontend
ENV ASTRO_TELEMETRY_DISABLED=1
COPY frontend/package.json frontend/bun.lock ./
RUN --mount=type=cache,target=/root/.bun/install/cache bun install --frozen-lockfile
COPY frontend/ ./
RUN bun run build


# --- Frontend runtime: the build output and Bun, no node_modules ----------
FROM ${BUN_RUNTIME_IMAGE} AS frontend
WORKDIR /app/frontend
ENV NODE_ENV=production ASTRO_TELEMETRY_DISABLED=1 TZ=Europe/Warsaw HOST=0.0.0.0 PORT=3000
COPY --from=frontend-build --chown=bun:bun /app/frontend/dist ./dist
USER bun
EXPOSE 3000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s \
    CMD bun -e "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["bun", "dist/server/entry.mjs"]


# --- PostgreSQL ----------------------------------------------------------------
FROM postgres:18.7 AS postgres
ENV TZ=Europe/Warsaw
# The image runs as the postgres user, so gosu (root -> postgres) is never used, and Trivy flags it.
RUN rm /usr/local/bin/gosu
USER postgres
