"""Background jobs on Procrastinate: the queue lives in the app's own Postgres, no extra server.

The app creates one `Jobs` object (`app.jobs.app`), registers tasks with `@jobs.task` and cron tasks with
`@jobs.schedule`. The worker runs inside the API process (`EMBED_WORKER=true`) or as the `worker` script.
Inside a task, `step()` runs one unit of work with a timeout and retries. Application code never imports
Procrastinate directly: a swap of the queue touches only this file.
"""

from __future__ import annotations

import asyncio
import functools
from collections.abc import AsyncIterator, Awaitable, Callable, Iterable
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass
from typing import Any

import procrastinate
import psycopg_pool
import structlog
from procrastinate import exceptions as procrastinate_errors

from app.core import kv

log = structlog.get_logger(__name__)

TIME_ZONE = "Europe/Warsaw"
STALLED_AFTER_SECONDS = 120
KEEP_FINISHED_HOURS = 24 * 14
# LISTEN/NOTIFY wakes the worker at once; polling is only the fallback after a lost notification.
POLLING_INTERVAL_SECONDS = 5.0


@dataclass(frozen=True)
class Retry:
    """Retries of one step: `attempts` in total. Waits `initial`, then times `backoff`, at most `max_interval`."""

    attempts: int = 3
    initial: float = 1.0
    backoff: float = 2.0
    max_interval: float | None = None
    non_retryable: tuple[type[BaseException], ...] = ()


class NonRetryableError(Exception):
    """A failure that retrying cannot fix: the step gives up at once."""


class StepError(Exception):
    """A step failed after its retries. The original exception is `__cause__`."""

    def __init__(self, name: str, cause: BaseException) -> None:
        super().__init__(f"{name}: {cause}")
        self.name = name
        self.cause = cause


async def step[R](
    fn: Callable[..., Awaitable[R]],
    *args: Any,
    timeout: float,
    retry: Retry = Retry(),
    **kwargs: Any,
) -> R:
    """Run `fn(*args, **kwargs)` with a per-attempt `timeout` in seconds; raise `StepError` when every attempt fails."""
    name = getattr(fn, "__name__", repr(fn))
    wait = retry.initial
    for attempt in range(1, retry.attempts + 1):
        try:
            async with asyncio.timeout(timeout):
                return await fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 (every failure is retried or reported)
            # Exact type match: a subclass of a non-retryable type is still retried.
            if isinstance(exc, NonRetryableError) or type(exc) in retry.non_retryable or attempt == retry.attempts:
                raise StepError(name, exc) from exc
            log.info("job_step_retry", step=name, attempt=attempt, error=str(exc)[:300])
            await asyncio.sleep(wait)
            wait = min(wait * retry.backoff, retry.max_interval or float("inf"))
    raise AssertionError("unreachable")


def conninfo(database_url: str) -> str:
    """A libpq connection string from a SQLAlchemy URL such as `postgresql+asyncpg://...`."""
    scheme, separator, rest = database_url.partition("://")
    return f"postgresql://{rest}" if separator and scheme.startswith("postgresql") else database_url


class Jobs:
    def __init__(self, database_url: str, *, import_paths: Iterable[str]) -> None:
        self.app = procrastinate.App(
            connector=procrastinate.PsycopgConnector(
                conninfo=conninfo(database_url),
                pool_factory=psycopg_pool.AsyncNullConnectionPool,
                max_size=2,
            ),
            import_paths=list(import_paths),
        )
        self._register_maintenance()

    def task(
        self, name: str, *, queue: str = "default", attempts: int = 1, retry_wait: int = 60
    ) -> Callable[[Callable[..., Awaitable[Any]]], Any]:
        """A job. `attempts` > 1 re-runs the whole job after an unexpected error, waiting `retry_wait` seconds."""
        retry: Any = procrastinate.RetryStrategy(max_attempts=attempts - 1, wait=retry_wait) if attempts > 1 else False
        return self.app.task(name=name, queue=queue, retry=retry)

    def schedule(
        self, name: str, *, cron: str, queue: str = "default"
    ) -> Callable[[Callable[[], Awaitable[Any]]], Any]:
        """A job deferred by `cron` in Europe/Warsaw. A run still waiting or running skips the next one."""

        def register(fn: Callable[[], Awaitable[Any]]) -> Any:
            @functools.wraps(fn)
            async def run(timestamp: int) -> Any:
                return await fn()

            task = self.app.task(name=name, queue=queue, queueing_lock=name, lock=name)(run)
            return self.app.periodic(cron=cron, periodic_id=name, tzinfo=TIME_ZONE)(task)

        return register

    async def defer(
        self, task: Any, *, unique: str | None = None, lock: str | None = None, **kwargs: Any
    ) -> int | None:
        """Queue `task` with JSON `kwargs` and return the job id.

        With `unique`, return None while a job with that key waits or runs. Jobs that share `lock` run one
        at a time, in the order they were queued (without `lock`, `unique` is the lock).
        """
        if unique is not None and await self.pending(unique):
            return None
        try:
            return await task.configure(queueing_lock=unique, lock=lock or unique).defer_async(**kwargs)
        except procrastinate_errors.AlreadyEnqueued:
            return None

    async def pending(self, unique: str) -> bool:
        for status in ("todo", "doing"):
            if list(await self.app.job_manager.list_jobs_async(queueing_lock=unique, status=status)):
                return True
        return False

    async def status(self, job_id: int) -> str | None:
        """`todo`, `doing`, `succeeded`, `failed`, `cancelled` or `aborted`; None for an unknown id."""
        found = list(await self.app.job_manager.list_jobs_async(id=job_id))
        return found[0].status if found else None

    async def run_worker(self, *, queues: list[str] | None = None, concurrency: int = 4) -> None:
        """The `worker` script: blocks until SIGTERM."""
        async with self.app.open_async():
            await self.app.run_worker_async(
                queues=queues,
                concurrency=concurrency,
                listen_notify=True,
                fetch_job_polling_interval=POLLING_INTERVAL_SECONDS,
            )

    @asynccontextmanager
    async def embedded_worker(
        self, *, enabled: bool, queues: list[str] | None = None, concurrency: int = 4
    ) -> AsyncIterator[None]:
        """Run the worker inside an already-open API process. Uvicorn handles the signals, so the worker does not."""
        if not enabled:
            yield
            return
        task = asyncio.create_task(
            self.app.run_worker_async(
                queues=queues,
                concurrency=concurrency,
                listen_notify=True,
                fetch_job_polling_interval=POLLING_INTERVAL_SECONDS,
                install_signal_handlers=False,
            )
        )
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    def _register_maintenance(self) -> None:
        @self.schedule("core-retry-stalled-jobs", cron="*/10 * * * *")
        async def retry_stalled_jobs() -> None:
            for job in await self.app.job_manager.get_stalled_jobs(seconds_since_heartbeat=STALLED_AFTER_SECONDS):
                log.warning("job_stalled_retry", job_id=job.id, task=job.task_name)
                await self.app.job_manager.retry_job(job)

        @self.schedule("core-delete-old-jobs", cron="30 3 * * *")
        async def delete_old_jobs() -> None:
            await self.app.job_manager.delete_old_jobs(nb_hours=KEEP_FINISHED_HOURS)

        @self.schedule("core-purge-kv", cron="7 * * * *")
        async def purge_kv() -> None:
            log.info("kv_purged", rows=await kv.purge_expired())
