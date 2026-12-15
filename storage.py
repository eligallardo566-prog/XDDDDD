"""Almacenamiento persistente de DIOS VBK mediante SQLite."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any
import aiosqlite

DEFAULT_DATA_DIR = os.getenv("RAILWAY_VOLUME_MOUNT_PATH", "dios_data")
DB_PATH = os.getenv("DIOS_DB_PATH", str(Path(DEFAULT_DATA_DIR) / "dios.sqlite3"))


def _ensure_parent() -> None:
    Path(DB_PATH).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


async def init_db() -> None:
    _ensure_parent()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA foreign_keys=ON;
        CREATE TABLE IF NOT EXISTS sanctions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            target_id INTEGER NOT NULL, moderator_id INTEGER NOT NULL,
            kind TEXT NOT NULL, reason TEXT NOT NULL, created_at TEXT NOT NULL,
            expires_at TEXT, active INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            reporter_id INTEGER NOT NULL, target_id INTEGER NOT NULL,
            details TEXT NOT NULL, created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'abierto'
        );
        CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            channel_id INTEGER NOT NULL UNIQUE, user_id INTEGER NOT NULL,
            subject TEXT NOT NULL, opened_at TEXT NOT NULL, closed_at TEXT,
            status TEXT NOT NULL DEFAULT 'abierto'
        );
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, roblox TEXT NOT NULL, style TEXT NOT NULL,
            motivation TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'pendiente',
            created_at TEXT NOT NULL, updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, evaluator_id INTEGER NOT NULL,
            score INTEGER NOT NULL, notes TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tournaments (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            name TEXT NOT NULL, mode TEXT NOT NULL, event_at TEXT NOT NULL,
            capacity INTEGER NOT NULL DEFAULT 0, creator_id INTEGER NOT NULL,
            status TEXT NOT NULL DEFAULT 'abierto', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS tournament_signups (
            id INTEGER PRIMARY KEY AUTOINCREMENT, tournament_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL, created_at TEXT NOT NULL,
            UNIQUE(tournament_id, user_id),
            FOREIGN KEY(tournament_id) REFERENCES tournaments(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS teams (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            name TEXT NOT NULL, leader_id INTEGER NOT NULL, roster TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS matches (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            tournament_id INTEGER, player1_id INTEGER NOT NULL, player2_id INTEGER NOT NULL,
            scheduled_at TEXT NOT NULL, winner_id INTEGER, status TEXT NOT NULL DEFAULT 'pendiente',
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            name TEXT NOT NULL, event_at TEXT NOT NULL, description TEXT NOT NULL,
            creator_id INTEGER NOT NULL, reminded INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS profiles (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            display_name TEXT NOT NULL DEFAULT '', roblox TEXT NOT NULL DEFAULT '',
            bio TEXT NOT NULL DEFAULT '', updated_at TEXT NOT NULL,
            PRIMARY KEY(guild_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS reputation (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            target_id INTEGER NOT NULL, giver_id INTEGER NOT NULL, reason TEXT NOT NULL,
            created_at TEXT NOT NULL, UNIQUE(guild_id, target_id, giver_id)
        );
        CREATE TABLE IF NOT EXISTS birthdays (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, month_day TEXT NOT NULL,
            updated_at TEXT NOT NULL, PRIMARY KEY(guild_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS suggestions (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            author_id INTEGER NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL,
            created_at TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'abierta'
        );
        CREATE TABLE IF NOT EXISTS suggestion_votes (
            suggestion_id INTEGER NOT NULL, user_id INTEGER NOT NULL, vote TEXT NOT NULL,
            created_at TEXT NOT NULL, UNIQUE(suggestion_id, user_id),
            FOREIGN KEY(suggestion_id) REFERENCES suggestions(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS activity (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            message_count INTEGER NOT NULL DEFAULT 0, last_message_at TEXT NOT NULL,
            PRIMARY KEY(guild_id, user_id)
        );
        CREATE TABLE IF NOT EXISTS activity_daily (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, day TEXT NOT NULL,
            messages INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(guild_id, user_id, day)
        );
        CREATE TABLE IF NOT EXISTS audit_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT, guild_id INTEGER NOT NULL,
            action TEXT NOT NULL, actor TEXT NOT NULL, target TEXT NOT NULL,
            details TEXT NOT NULL, created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS settings (
            guild_id INTEGER NOT NULL, key TEXT NOT NULL, value TEXT NOT NULL,
            PRIMARY KEY(guild_id, key)
        );
        CREATE TABLE IF NOT EXISTS event_signups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_id INTEGER NOT NULL,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE(event_id, user_id),
            FOREIGN KEY(event_id) REFERENCES events(id) ON DELETE CASCADE
        );
        CREATE TABLE IF NOT EXISTS web_action_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS ai_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user','assistant')),
            content TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_ai_memory_owner ON ai_memory(guild_id,user_id,id);
        CREATE INDEX IF NOT EXISTS idx_applications_status ON applications(guild_id, status, id);
        CREATE INDEX IF NOT EXISTS idx_matches_guild_status ON matches(guild_id, status, winner_id);
        CREATE INDEX IF NOT EXISTS idx_events_guild_date ON events(guild_id, event_at);
        CREATE INDEX IF NOT EXISTS idx_event_signups_event ON event_signups(guild_id, event_id);
        CREATE INDEX IF NOT EXISTS idx_audit_guild_created ON audit_records(guild_id, created_at);
        """)
        # Migración no destructiva: las bases de datos anteriores no tenían estado de evento.
        event_columns = {row[1] for row in await (await db.execute("PRAGMA table_info(events)")).fetchall()}
        if "status" not in event_columns:
            await db.execute("ALTER TABLE events ADD COLUMN status TEXT NOT NULL DEFAULT 'abierto'")
        await db.commit()


async def execute(sql: str, params: tuple[Any, ...] = ()) -> int:
    _ensure_parent()
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(sql, params)
        await db.commit()
        return cursor.lastrowid or cursor.rowcount


async def fetchone(sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
    _ensure_parent()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(sql, params)
        row = await cursor.fetchone()
        return dict(row) if row else None


async def fetchall(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    _ensure_parent()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(sql, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
