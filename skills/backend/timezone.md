# Skill: Backend timezone

## What it does

Configures every backend container to use the `Europe/Warsaw` IANA timezone,
including automatic daylight-saving time changes.

## Files involved

- `compose.yaml` — passes `TZ` to every service and configures PostgreSQL
  session and log timezones
- `Dockerfile` — `TZ=Europe/Warsaw` in the `backend`, `frontend` and `postgres` targets
- `backend/app/config.py` — exposes the application timezone as
  `settings.timezone`
- `backend/.env.example` — documents the default `TZ`

## Flow

1. Docker Compose passes `TZ=Europe/Warsaw` to every process.
2. Python reads DST rules from the `tzdata` package in the venv; Postgres and Bun ship their own.
3. PostgreSQL starts with `timezone` and `log_timezone` set to
   `Europe/Warsaw`.
4. Application code reads the same value through `settings.timezone`.

Database timestamps are `timestamptz` (see `Base` in `app/database.py`): unambiguous instants.
Business rules and presentation convert those instants to `Europe/Warsaw`.

## How to extend

- Add `TZ: Europe/Warsaw` to every new service in the root `compose.yaml`.
- Cron schedules (`@jobs.schedule`) already run in `Europe/Warsaw`.
- Use timezone-aware datetimes. Do not persist ambiguous naive local
  datetimes.
