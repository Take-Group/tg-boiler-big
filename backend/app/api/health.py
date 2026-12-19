from fastapi import APIRouter
from sqlalchemy import text

from app.database import async_session

router = APIRouter(prefix="/health")


@router.get("")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
async def readiness() -> dict[str, str | bool]:
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        database = True
    except Exception:
        database = False
    return {"database": database, "status": "ok" if database else "degraded"}
