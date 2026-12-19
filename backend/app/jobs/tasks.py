"""Tasks and schedules: `@jobs.task(...)` and `@jobs.schedule(..., cron=...)`. Arguments are JSON."""

import structlog

from app.core import kv
from app.core.jobs import step
from app.jobs.app import jobs

log = structlog.get_logger(__name__)


async def build_greeting(name: str) -> str:
    return f"Hello, {name}!"


@jobs.task("example")
async def example(name: str) -> None:
    """Example job: one step with a timeout and retries, the result kept in kv for an hour."""
    greeting = await step(build_greeting, name, timeout=30)
    await kv.set("example:last", greeting, ttl=3600)
    log.info("example_done", greeting=greeting)
