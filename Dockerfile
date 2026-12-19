# syntax=docker/dockerfile:1.12
# TG Boiler Big: one Dockerfile, build context = repo root.
# Targets: backend (API with the job worker, migrations), frontend (Astro SSR on Bun), postgres.
# Runtime images are slim, run as non-root and hold no compilers, package managers or dev tools.

ARG UV_IMAGE=ghcr.io/astral-sh/uv:0.14.0-python3.15-trixie-slim
ARG PYTHON_IMAGE=python:3.15.3-slim-trixie
ARG BUN_BUILD_IMAGE=oven/bun:1.5.0-slim
ARG BUN_RUNTIME_IMAGE=oven/bun:1.5.0-alpine


# --- Backend dependencies: changes only with pyproject.toml or uv.lock ------
# The venv stores absolute paths in its scripts, so it is built at the path it has in the final image.
FROM ${UV_IMAGE} AS backend-deps
WORKDIR /app/backend
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY backend/pyproject.toml backend/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --locked --no-install-project --no-dev


# --- Backend runtime: API (`serve`), worker (`worker`), migrations (`alembic upgrade head`) ---
FROM ${PYTHON_IMAGE} AS backend
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TZ=Europe/Warsaw HOST=0.0.0.0 PORT=8000 \
    MALLOC_ARENA_MAX=2 \
    PYTHONPATH=/app/backend \
    PATH="/app/backend/.venv/bin:${PATH}"
# pip and ensurepip are never used at runtime, and pip's vendored libraries carry CVEs.
# `serve` and `worker` are the entry points of pyproject.toml; the project itself is not installed into the venv.
RUN rm -rf /usr/local/lib/python3.*/site-packages/pip* /usr/local/lib/python3.*/ensurepip \
           /usr/local/lib/python3.*/idlelib /usr/local/bin/pip* /usr/local/bin/idle* \
    && groupadd --system app && useradd --system --gid app --home-dir /app app \
    && printf '#!/app/backend/.venv/bin/python\nfrom app.main import run\nrun()\n' > /usr/local/bin/serve \
    && printf '#!/app/backend/.venv/bin/python\nfrom app.jobs.worker import run\nrun()\n' > /usr/local/bin/worker \
    && chmod +x /usr/local/bin/serve /usr/local/bin/worker
# Two layers: the ~120 MB venv stays cached on every host until a dependency changes; a code change
# ships only the small code layer. Code and bytecode belong to root, so the app user can only read them.
COPY --from=backend-deps /app/backend/.venv /app/backend/.venv
COPY backend/ /app/backend/
RUN python -m compileall -q -j 0 /app/backend/app /app/backend/alembic
WORKDIR /app/backend
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=1s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
CMD ["serve"]


# --- Frontend build: astro build bundles every dependency into dist/ -------
FROM ${BUN_BUILD_IMAGE} AS frontend-build
WORKDIR /app/frontend
ENV ASTRO_TELEMETRY_DISABLED=1
COPY frontend/package.json frontend/bun.lock ./
# devDependencies (type checking) are not needed to build.
RUN --mount=type=cache,target=/root/.bun/install/cache bun install --frozen-lockfile --production
COPY frontend/ ./
RUN bun run build


# --- Frontend runtime: the build output and Bun, no node_modules ----------
FROM ${BUN_RUNTIME_IMAGE} AS frontend
WORKDIR /app/frontend
ENV NODE_ENV=production ASTRO_TELEMETRY_DISABLED=1 TZ=Europe/Warsaw HOST=0.0.0.0 PORT=3000
COPY --from=frontend-build /app/frontend/dist ./dist
USER bun
EXPOSE 3000
HEALTHCHECK --interval=30s --timeout=3s --start-period=30s --start-interval=1s \
    CMD bun -e "fetch('http://127.0.0.1:3000/health').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))"
CMD ["bun", "dist/server/entry.mjs"]


# --- PostgreSQL ----------------------------------------------------------------
# Debian, not Alpine: glibc locales sort Polish text correctly; musl sorts by byte value.
FROM postgres:18.7 AS postgres
ENV TZ=Europe/Warsaw
# The image runs as the postgres user, so gosu (root -> postgres) is never used, and Trivy flags it.
RUN rm /usr/local/bin/gosu
USER postgres
