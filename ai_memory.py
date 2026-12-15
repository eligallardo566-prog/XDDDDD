"""Memoria conversacional persistente y acotada de DIOS 3.0."""
from __future__ import annotations
from storage import execute, fetchall

async def remember(guild_id: int, user_id: int, role: str, content: str) -> None:
    content = content.strip()[:5000]
    if not content:
        return
    await execute(
        "INSERT INTO ai_memory(guild_id,user_id,role,content,created_at) VALUES(?,?,?,?,datetime('now'))",
        (guild_id, user_id, role, content),
    )
    # Mantener las 24 intervenciones más recientes por miembro y servidor.
    await execute(
        "DELETE FROM ai_memory WHERE guild_id=? AND user_id=? AND id NOT IN "
        "(SELECT id FROM ai_memory WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 24)",
        (guild_id, user_id, guild_id, user_id),
    )

async def recall(guild_id: int, user_id: int) -> list[dict]:
    rows = await fetchall(
        "SELECT role,content FROM ai_memory WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 12",
        (guild_id, user_id),
    )
    return list(reversed(rows))

async def clear_memory(guild_id: int, user_id: int) -> None:
    await execute("DELETE FROM ai_memory WHERE guild_id=? AND user_id=?", (guild_id, user_id))

async def memory_count(guild_id: int, user_id: int) -> int:
    rows = await fetchall("SELECT COUNT(*) AS total FROM ai_memory WHERE guild_id=? AND user_id=?", (guild_id, user_id))
    return int(rows[0]["total"]) if rows else 0
