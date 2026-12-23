import os
from typing import Any
import asyncpg

DATABASE_URL = os.getenv("DATABASE_URL", "").strip()


async def create_db_pool() -> asyncpg.Pool:
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL environment variable topilmadi.")
    return await asyncpg.create_pool(
        dsn=DATABASE_URL,
        min_size=1,
        max_size=5,
        statement_cache_size=0,
    )


async def upsert_user(
    pool: asyncpg.Pool,
    user_id: int,
    username: str | None,
    full_name: str,
    joined_at: str,
    reminders_enabled: bool = True,
) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            """
            insert into public.users (user_id, username, full_name, joined_at, reminders_enabled, updated_at)
            values ($1, $2, $3, $4, $5, now())
            on conflict (user_id) do update set
                username = excluded.username,
                full_name = excluded.full_name,
                reminders_enabled = excluded.reminders_enabled,
                updated_at = now()
            """,
            user_id,
            username,
            full_name,
            joined_at,
            reminders_enabled,
        )


async def get_user(pool: asyncpg.Pool, user_id: int) -> dict[str, Any] | None:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "select user_id, username, full_name, joined_at, reminders_enabled from public.users where user_id = $1",
            user_id,
        )
        return dict(row) if row else None


async def list_users(pool: asyncpg.Pool) -> list[dict[str, Any]]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            "select user_id, username, full_name, joined_at, reminders_enabled from public.users order by joined_at asc"
        )
        return [dict(r) for r in rows]


async def set_reminders_enabled(pool: asyncpg.Pool, user_id: int, enabled: bool) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            "update public.users set reminders_enabled = $2, updated_at = now() where user_id = $1",
            user_id,
            enabled,
        )


async def get_last_reminder_slot(pool: asyncpg.Pool) -> str:
    async with pool.acquire() as conn:
        val = await conn.fetchval(
            "select last_slot from public.reminder_state where id = 1"
        )
        return val or ""


async def set_last_reminder_slot(pool: asyncpg.Pool, slot: str) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            "update public.reminder_state set last_slot = $1 where id = 1",
            slot,
        )


async def add_score(pool: asyncpg.Pool, user_id: int, level: str, score: int) -> None:
    async with pool.acquire() as conn:
        await conn.execute(
            "insert into public.scores (user_id, level, score) values ($1, $2, $3)",
            user_id,
            level,
            score,
        )


async def get_top_scores(pool: asyncpg.Pool, limit: int = 10) -> list[dict[str, Any]]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            select u.full_name, s.level, max(s.score) as best_score
            from public.scores s
            join public.users u on u.user_id = s.user_id
            group by u.user_id, u.full_name, s.level
            order by best_score desc
            limit $1
            """,
            limit,
        )
        return [dict(r) for r in rows]
