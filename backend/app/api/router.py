from fastapi import APIRouter

from app.api.example import router as example_router
from app.api.health import router as health_router

# Every endpoint lives under /api: the frontend forwards /api/* from the browser to this app.
api_router = APIRouter(prefix="/api")
api_router.include_router(health_router, tags=["health"])
api_router.include_router(example_router, tags=["example"])
