from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
import uvicorn
from fastapi import FastAPI

from app.api.router import api_router
from app.config import settings
from app.core import kv
from app.database import async_session, engine
from app.jobs import jobs
from app.logging import setup_logging

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging(debug=settings.debug)
    kv.configure(async_session)
    async with jobs.app.open_async(), jobs.embedded_worker(enabled=settings.embed_worker):
        logger.info("app_started", app_name=settings.app_name, embedded_worker=settings.embed_worker)
        yield
    await engine.dispose()


app = FastAPI(title=settings.app_name, debug=settings.debug, lifespan=lifespan)
app.include_router(api_router)


def run() -> None:
    uvicorn.run("app.main:app", host=settings.host, port=settings.port, reload=settings.debug)
