# AGENTS.md

## Stack technologiczny (Backend)
- **Python 3.15** z **FastAPI** (async, Uvicorn)
- **SQLAlchemy 2.1** (async) z **asyncpg** jako driver do PostgreSQL
- **Alembic** do migracji bazy danych
- **Pydantic 2** do walidacji danych i konfiguracji
- **Procrastinate** jako kolejka zadań w tle, w tej samej bazie Postgres
- **`app/core/kv.py`**: cache z TTL, jednorazowe tokeny, liczniki, limity zapytań, wszystko w Postgresie
- **structlog** do logowania, **httpx** jako async HTTP client
- **uv** jako package manager

Postgres to jedyny serwis z danymi. Kolejka i cache mieszczą się w nim, a każdy
osobny serwer to stały koszt pamięci, więc nie dodawaj go bez decyzji użytkownika.

---

## Procesy backendowe

Backend nie ma własnego `Dockerfile` ani compose. Buduje go główny
`Dockerfile` (target `backend`), a uruchamia `compose.yaml` z katalogu głównego.

| Serwis    | Komenda               | Opis |
|-----------|-----------------------|------|
| `migrate` | `alembic upgrade head`| migracje, raz przed startem API |
| `backend` | `serve`               | FastAPI na porcie 8000 i worker kolejki w tym samym procesie |
| (opcja)   | `worker`              | osobny worker, gdy `EMBED_WORKER=false` (`skills/backend/docker.md`) |

## Układ `app/`

| Ścieżka | Co tam jest |
|---|---|
| `api/` | routery FastAPI; `router.py` składa je pod prefiksem `/api` |
| `core/` | silnik kolejki (`jobs.py`) i kv (`kv.py`). Zmieniaj tylko, gdy naprawdę trzeba |
| `jobs/` | zadania i crony aplikacji (`tasks.py`), obiekt `jobs`, skrypt `worker` |
| `models/` | modele SQLAlchemy |
| `config.py`, `database.py`, `logging.py`, `main.py` | ustawienia, sesje bazy, logi, aplikacja |

`api/example.py` i zadanie `example` w `jobs/tasks.py` to przykład kolejki.
Usuń je, gdy appka dostanie własne zadania.

---

## Uruchomienie w Docker

```bash
docker compose up -d --build
```

Restart samego API bez przebudowy obrazu: `docker compose restart backend`.
Lint: `cd backend && uv run ruff check . && uv run ruff format --check .`.

### Dostępne adresy
- API: http://localhost:8000/api
- API health: http://localhost:8000/api/health
- API readiness (sprawdza bazę): http://localhost:8000/api/health/ready
- Dokumentacja endpointów: http://localhost:8000/docs

Jeśli port 8000 jest zajęty przez inną aplikację, nie zabijaj jej. Zmień port
zgodnie z procedurą „Konflikty portów" w głównym [AGENTS.md](../AGENTS.md).

---

## Zasady

SOLID, limit 600 linii na plik i testy: główny [AGENTS.md](../AGENTS.md).

### Struktura kodu
- Logika biznesowa w serwisach, nie w endpointach
- Zadania w tle w `app/jobs/`, każdy krok z timeoutem przez `step()` (`skills/backend/new-job.md`)
- Cache, tokeny i limity przez `app.core.kv`, nie przez nową usługę
- Migracje: każda zmiana schematu jako osobna migracja Alembic
