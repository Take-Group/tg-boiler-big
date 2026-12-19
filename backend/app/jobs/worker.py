"""The `worker` script: a separate worker process, for EMBED_WORKER=false."""

import asyncio

from app.config import settings
from app.core import kv
from app.database import async_session, engine
from app.jobs import jobs
from app.logging import setup_logging


def run() -> None:
    setup_logging(debug=settings.debug)

    async def main() -> None:
        kv.configure(async_session)
        try:
            await jobs.run_worker(concurrency=settings.worker_concurrency)
        finally:
            await engine.dispose()

    asyncio.run(main())
