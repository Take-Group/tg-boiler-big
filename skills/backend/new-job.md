# Skill: New background job

## What it does
Runs work outside the request: imports, e-mails, scraping, AI calls, cron.
The queue is Procrastinate in the app's own Postgres. No extra server.

## Files involved
- `backend/app/jobs/tasks.py`: tasks and schedules (add new modules to `TASK_MODULES` in `jobs/app.py`)
- `backend/app/core/jobs.py`: `Jobs`, `step()`, `Retry`, `NonRetryableError`. Do not import Procrastinate elsewhere.
- `backend/app/api/example.py`: example of queuing a job from an endpoint and reading its status

## Flow
1. Define the task. Arguments must be JSON (str, int, float, bool, list, dict).
   ```python
   @jobs.task("import-feed", attempts=3, retry_wait=60)
   async def import_feed(feed_id: int) -> None:
       data = await step(fetch_feed, feed_id, timeout=30, retry=Retry(attempts=5))
       await step(save_items, data, timeout=60)
   ```
   `step()` runs one unit of work with a timeout and its own retries.
   `attempts` re-runs the whole job after an unexpected error.
2. Queue it from an endpoint or a service:
   ```python
   job_id = await jobs.defer(tasks.import_feed, feed_id=42)
   job_id = await jobs.defer(tasks.import_feed, unique=f"feed:{42}", feed_id=42)  # None while one waits or runs
   ```
3. Cron (time zone Europe/Warsaw). A run still waiting or running skips the next one:
   ```python
   @jobs.schedule("nightly-report", cron="0 3 * * *")
   async def nightly_report() -> None: ...
   ```
4. State of a job: `await jobs.status(job_id)` returns `todo`, `doing`, `succeeded`, `failed`, `cancelled` or `aborted`.

## Verify
```bash
curl -X POST localhost:8000/api/example/jobs -H 'content-type: application/json' -d '{"name":"test"}'
curl localhost:8000/api/example/jobs/<job_id>
docker compose exec postgres psql -U postgres -d tg_boiler_big -c "select id, task_name, status, attempts from procrastinate_jobs order by id desc limit 10"
```

## Pitfalls
- A job runs in the worker, not in the request: no `SessionDep`. Open a session with `async with async_session() as session:`.
- A long CPU-bound job blocks the API when the worker is embedded. Move the worker out (`skills/backend/docker.md`).
- Long crawls: process one batch, then `jobs.defer` the same task with the next cursor.
- Maintenance schedules in `core/jobs.py` retry stalled jobs, delete finished jobs after 14 days and purge expired kv rows.
