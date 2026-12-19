"""Key-value store, counters, HyperLogLog and sliding windows on Postgres. Replaces Redis.

Call `configure(session_factory)` once at startup. Every call runs in its own short transaction, so it
never joins or blocks the caller's request transaction. Expired rows are invisible on read and
removed by `purge_expired`, a maintenance schedule of `app.core.jobs`.
"""

from __future__ import annotations

import math
import time
import uuid
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import TYPE_CHECKING

from sqlalchemy import text

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

HLL_PRECISION = 14

_factory: async_sessionmaker[AsyncSession] | None = None


def configure(factory: async_sessionmaker[AsyncSession]) -> None:
    global _factory
    _factory = factory


def _session() -> AsyncSession:
    if _factory is None:
        raise RuntimeError("app.core.kv.configure() was not called")
    return _factory()


def _expiry(ttl: float | None) -> datetime | None:
    return datetime.now(UTC) + timedelta(seconds=ttl) if ttl else None


async def get(key: str) -> str | None:
    async with _session() as session:
        return await session.scalar(
            text("SELECT value FROM kv WHERE key = :key AND (expires_at IS NULL OR expires_at > now())"),
            {"key": key},
        )


async def set(  # noqa: A001 (mirrors Redis SET)
    key: str, value: str, *, ttl: float | None = None, only_if_absent: bool = False
) -> bool:
    """Store `value`. With `only_if_absent`, keep a live existing value and return False."""
    condition = "WHERE kv.expires_at IS NOT NULL AND kv.expires_at <= now()" if only_if_absent else ""
    async with _session() as session, session.begin():
        stored = await session.scalar(
            text(
                "INSERT INTO kv (key, value, expires_at) VALUES (:key, :value, :expires_at) "
                "ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value, expires_at = EXCLUDED.expires_at "
                f"{condition} RETURNING true"
            ),
            {"key": key, "value": value, "expires_at": _expiry(ttl)},
        )
    return bool(stored)


async def pop(key: str) -> str | None:
    """Delete `key` and return its live value, atomically, like Redis `GETDEL`. For one-time tokens."""
    async with _session() as session, session.begin():
        return await session.scalar(
            text(
                "DELETE FROM kv WHERE key = :key RETURNING "
                "CASE WHEN expires_at IS NULL OR expires_at > now() THEN value END"
            ),
            {"key": key},
        )


async def exists(key: str) -> bool:
    return await get(key) is not None


async def delete(key: str) -> None:
    async with _session() as session, session.begin():
        await session.execute(text("DELETE FROM kv WHERE key = :key"), {"key": key})


async def incr(key: str, *, ttl: float | None = None) -> int:
    """Add 1 and return the new value. `ttl` applies when the counter starts, like Redis `EXPIRE NX`."""
    async with _session() as session, session.begin():
        value = await session.scalar(
            text(
                "INSERT INTO kv (key, value, expires_at) VALUES (:key, '1', :expires_at) "
                "ON CONFLICT (key) DO UPDATE SET "
                "value = CASE WHEN kv.expires_at <= now() THEN '1' "
                "ELSE (kv.value::bigint + 1)::text END, "
                "expires_at = CASE WHEN kv.expires_at <= now() THEN EXCLUDED.expires_at "
                "ELSE kv.expires_at END "
                "RETURNING value"
            ),
            {"key": key, "expires_at": _expiry(ttl)},
        )
    return int(value)


async def ttl(key: str) -> int:
    """Seconds until `key` expires: -1 without expiry, -2 when missing, like Redis `TTL`."""
    async with _session() as session:
        row = (
            await session.execute(
                text("SELECT expires_at FROM kv WHERE key = :key AND (expires_at IS NULL OR expires_at > now())"),
                {"key": key},
            )
        ).first()
    if row is None:
        return -2
    return -1 if row[0] is None else max(0, math.ceil((row[0] - datetime.now(UTC)).total_seconds()))


async def hll_add(key: str, member: str, *, ttl: float | None = None) -> None:
    """Count `member` in the HyperLogLog `key`. Only a register index and rank are stored, never the member."""
    digest = int.from_bytes(sha256(member.encode()).digest()[:8], "big")
    register = digest >> (64 - HLL_PRECISION)
    rest = digest & ((1 << (64 - HLL_PRECISION)) - 1)
    rank = (64 - HLL_PRECISION) - rest.bit_length() + 1
    async with _session() as session, session.begin():
        await session.execute(
            text(
                "INSERT INTO kv_hll (key, register, rank, expires_at) "
                "VALUES (:key, :register, :rank, :expires_at) "
                "ON CONFLICT (key, register) DO UPDATE SET rank = GREATEST(kv_hll.rank, EXCLUDED.rank), "
                "expires_at = EXCLUDED.expires_at"
            ),
            {"key": key, "register": register, "rank": rank, "expires_at": _expiry(ttl)},
        )


async def hll_count(key: str) -> int:
    """Estimated number of distinct members, standard error about 0.8%, like Redis `PFCOUNT`."""
    async with _session() as session:
        ranks = (
            (
                await session.execute(
                    text("SELECT rank FROM kv_hll WHERE key = :key AND (expires_at IS NULL OR expires_at > now())"),
                    {"key": key},
                )
            )
            .scalars()
            .all()
        )
    size = 1 << HLL_PRECISION
    empty = size - len(ranks)
    estimate = (0.7213 / (1 + 1.079 / size)) * size * size / (empty + sum(2.0**-rank for rank in ranks))
    if estimate <= 2.5 * size and empty:
        estimate = size * math.log(size / empty)
    return round(estimate)


async def window_retry_after(key: str, *, window: float, max_hits: int) -> int:
    """Seconds until one more hit fits into the sliding `window`. 0 means it fits now."""
    now = time.time()
    async with _session() as session, session.begin():
        await session.execute(
            text("DELETE FROM kv_members WHERE key = :key AND score <= :start"),
            {"key": key, "start": now - window},
        )
        rows = (
            (
                await session.execute(
                    text("SELECT score FROM kv_members WHERE key = :key ORDER BY score"),
                    {"key": key},
                )
            )
            .scalars()
            .all()
        )
    if len(rows) < max_hits:
        return 0
    return max(1, math.ceil(rows[len(rows) - max_hits] + window - now))


async def window_hit(key: str, *, window: float) -> None:
    async with _session() as session, session.begin():
        await session.execute(
            text("INSERT INTO kv_members (key, member, score, expires_at) VALUES (:key, :member, :score, :expires_at)"),
            {"key": key, "member": uuid.uuid4().hex, "score": time.time(), "expires_at": _expiry(window)},
        )


async def purge_expired() -> int:
    async with _session() as session, session.begin():
        kv = await session.execute(text("DELETE FROM kv WHERE expires_at <= now()"))
        members = await session.execute(text("DELETE FROM kv_members WHERE expires_at <= now()"))
        hll = await session.execute(text("DELETE FROM kv_hll WHERE expires_at <= now()"))
    return (kv.rowcount or 0) + (members.rowcount or 0) + (hll.rowcount or 0)
