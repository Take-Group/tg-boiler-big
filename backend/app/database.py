from collections.abc import AsyncGenerator
from datetime import datetime

from sqlalchemy import DateTime, MetaData
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

# Stałe nazwy constraintów: autogenerate Alembica daje tę samą migrację na każdej maszynie.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Mała pula: jeden proces API to kilka równoległych zapytań, a każde połączenie to RAM po stronie Postgresa.
engine = create_async_engine(settings.database_url, echo=settings.debug, pool_size=5, max_overflow=5, pool_recycle=300)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    # Każdy znacznik czasu ląduje w bazie ze strefą (timestamptz).
    type_annotation_map = {datetime: DateTime(timezone=True)}


async def get_session() -> AsyncGenerator[AsyncSession]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
