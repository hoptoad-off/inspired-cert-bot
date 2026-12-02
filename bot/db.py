from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from bot.config import DATABASE_URL

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def migrate_sync() -> None:
    with psycopg.connect(DATABASE_URL, autocommit=True) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations "
            "(name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ NOT NULL DEFAULT now())"
        )
        done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
        for f in sorted(MIGRATIONS.glob("*.sql")):
            if f.name in done:
                continue
            with conn.transaction():
                conn.execute(f.read_text())
                conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (f.name,))
            print(f"applied {f.name}")


pool = AsyncConnectionPool(DATABASE_URL, open=False, kwargs={"row_factory": dict_row})


async def find_participants(phone: str | None = None, username: str | None = None) -> list[dict]:
    async with pool.connection() as conn:
        cur = await conn.execute(
            """
            SELECT * FROM participants
            WHERE (%(phone)s::text IS NOT NULL AND %(phone)s = ANY(phones))
               OR (%(username)s::text IS NOT NULL AND tg_username = %(username)s)
            ORDER BY registered_at
            """,
            {"phone": phone, "username": username},
        )
        return await cur.fetchall()


async def link_tg_user(ids: list[int], tg_user_id: int) -> None:
    async with pool.connection() as conn:
        await conn.execute(
            "UPDATE participants SET tg_user_id = %s, updated_at = now() WHERE id = ANY(%s)",
            (tg_user_id, ids),
        )


async def mark_sent(participant_id: int) -> None:
    async with pool.connection() as conn:
        await conn.execute(
            "UPDATE participants SET cert_sent_at = now(), updated_at = now() WHERE id = %s",
            (participant_id,),
        )


async def find_talks(found: list[dict]) -> list[dict]:
    """Talk titles for a person: the organisers' topic column if filled, else schedule matching."""
    sheet = list(dict.fromkeys(t for p in found for t in p.get("sheet_talks") or []))
    if sheet:
        return [{"title": t} for t in sheet]
    participant_ids = [p["id"] for p in found]
    async with pool.connection() as conn:
        cur = await conn.execute(
            """
            SELECT DISTINCT t.id, t.day, t.time_slot, t.room, COALESCE(t.cert_title, t.title) AS title
            FROM talks t JOIN talk_speakers ts ON ts.talk_id = t.id
            WHERE ts.participant_id = ANY(%s)
            ORDER BY t.day, t.time_slot
            """,
            (participant_ids,),
        )
        return await cur.fetchall()
