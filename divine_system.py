"""VBK DIVINE SYSTEM — progression, missions, achievements and opt-in recruitment.

This module is an additive layer for DIOS 3.1. It owns only its own tables and
never replaces existing DIOS tables or the persistent SQLite database.
"""
from __future__ import annotations

import re
import time
import json
import asyncio
import aiosqlite
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

import discord
from discord import app_commands

from storage import DB_PATH, execute, fetchall, fetchone

GUILD_ID = 1581203480410849302
PURPLE = 0x7B45B8
LILAC = 0xC7A4E8
GOLD = 0xE8C879
DARK = 0x21182B
_XP_READY_AT: dict[tuple[int, int], float] = {}
_XP_LOCKS: dict[tuple[int, int], asyncio.Lock] = {}
_RANKING_BOT: discord.Client | None = None
_RANKING_REFRESH_LOCKS: dict[int, asyncio.Lock] = {}
_RANKING_ROLE_LOCKS: dict[int, asyncio.Lock] = {}
_RANKING_OUTBOX_LOCKS: dict[int, asyncio.Lock] = {}
TOP_ONE_ROLE_NAME = "👑┃Top 1"
RANKING_CATEGORY_NAME = "🏆・VBK RANKINGS"
RANKING_CHANNELS = {
    "global": ("🏆・ranking-general", "VBK_DIVINE_RANKING:GLOBAL", "Clasificación global de todos los países."),
    "rules": ("📜・reglas-ranking", "VBK_DIVINE_RANKING:RULES", "Reglamento oficial del sistema competitivo."),
    "log": ("⚔️・registro-competitivo", "VBK_DIVINE_RANKING:LOG", "Registro público de duelos y ajustes de puntos."),
    "news": ("📢・novedades-ranking", "VBK_DIVINE_RANKING:NEWS", "Avisos y novedades del ranking VBK."),
}
ASSET_DIR = Path(__file__).resolve().parent / "assets"

MISSION_DEFINITIONS = {
    "messages": {"title": "Presencia en la comunidad", "description": "Participá en 5 sesiones de actividad válidas en el servidor.", "goal": 5, "reward": 30, "field": "message_ticks"},
    "combat": {"title": "Espíritu competitivo", "description": "Participá en un enfrentamiento registrado por el staff.", "goal": 1, "reward": 40, "field": "combat_ticks"},
    "event": {"title": "Comunidad activa", "description": "Inscribite en un evento oficial de VBK.", "goal": 1, "reward": 20, "field": "event_ticks"},
}

BADGES = {
    "first_steps": ("🌱", "Primeros pasos", "Alcanzaste 100 XP."),
    "level_5": ("✨", "En ascenso", "Llegaste al nivel 5."),
    "first_win": ("⚔️", "Primera victoria", "Ganaste tu primer enfrentamiento registrado."),
    "ten_wins": ("🏆", "Combatiente destacado", "Registraste 10 victorias."),
    "community": ("💬", "Presencia constante", "Participaste en 10 sesiones de actividad válidas."),
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def stamp() -> str:
    return utcnow().isoformat(timespec="seconds")


def level_for_xp(xp: int) -> int:
    level = 1
    threshold = 100
    while xp >= threshold and level < 100:
        level += 1
        threshold += level * 100
    return level


def xp_for_next_level(level: int) -> int:
    return sum(i * 100 for i in range(1, level + 1))


async def init_divine_db() -> None:
    """Create additive tables. Existing profile, match and event data are untouched."""
    statements = [
        """CREATE TABLE IF NOT EXISTS divine_profiles (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            xp INTEGER NOT NULL DEFAULT 0, rank_points INTEGER NOT NULL DEFAULT 0,
            level INTEGER NOT NULL DEFAULT 1,
            wins INTEGER NOT NULL DEFAULT 0, losses INTEGER NOT NULL DEFAULT 0,
            last_xp_at TEXT, created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
            PRIMARY KEY(guild_id,user_id)
        )""",
        """CREATE TABLE IF NOT EXISTS divine_daily_progress (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, day TEXT NOT NULL,
            message_ticks INTEGER NOT NULL DEFAULT 0, combat_ticks INTEGER NOT NULL DEFAULT 0,
            event_ticks INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(guild_id,user_id,day)
        )""",
        """CREATE TABLE IF NOT EXISTS divine_mission_claims (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, day TEXT NOT NULL,
            mission_key TEXT NOT NULL, claimed_at TEXT NOT NULL,
            PRIMARY KEY(guild_id,user_id,day,mission_key)
        )""",
        """CREATE TABLE IF NOT EXISTS divine_user_badges (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, badge_key TEXT NOT NULL,
            awarded_at TEXT NOT NULL, PRIMARY KEY(guild_id,user_id,badge_key)
        )""",
        """CREATE TABLE IF NOT EXISTS divine_competitive_awards (
            match_id INTEGER PRIMARY KEY, guild_id INTEGER NOT NULL,
            winner_id INTEGER NOT NULL, loser_id INTEGER NOT NULL,
            hacks_detected INTEGER NOT NULL DEFAULT 0, awarded_at TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS divine_xp_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            actor_id INTEGER, delta INTEGER NOT NULL,
            xp_before INTEGER NOT NULL, xp_after INTEGER NOT NULL,
            reason TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'system',
            created_at TEXT NOT NULL
        )""",
        """CREATE INDEX IF NOT EXISTS idx_divine_xp_transactions_user
            ON divine_xp_transactions(guild_id,user_id,id)""",
        """CREATE TABLE IF NOT EXISTS divine_rank_transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            actor_id INTEGER, delta INTEGER NOT NULL,
            points_before INTEGER NOT NULL, points_after INTEGER NOT NULL,
            reason TEXT NOT NULL, source TEXT NOT NULL DEFAULT 'competitive',
            created_at TEXT NOT NULL
        )""",
        """CREATE INDEX IF NOT EXISTS idx_divine_rank_transactions_user
            ON divine_rank_transactions(guild_id,user_id,id)""",
        """CREATE TABLE IF NOT EXISTS divine_ranking_boards (
            guild_id INTEGER NOT NULL, scope_key TEXT NOT NULL DEFAULT 'global',
            channel_id INTEGER NOT NULL, message_id INTEGER,
            updated_at TEXT NOT NULL,
            PRIMARY KEY(guild_id,scope_key)
        )""",
        """CREATE TABLE IF NOT EXISTS divine_ranking_hub (
            guild_id INTEGER PRIMARY KEY,
            category_id INTEGER NOT NULL,
            rules_channel_id INTEGER NOT NULL,
            rules_message_id INTEGER,
            log_channel_id INTEGER NOT NULL,
            news_channel_id INTEGER NOT NULL,
            news_message_id INTEGER,
            updated_at TEXT NOT NULL
        )""",
        """CREATE TABLE IF NOT EXISTS divine_rank_event_outbox (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL,
            payload_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            delivered_at TEXT
        )""",
        """CREATE INDEX IF NOT EXISTS idx_divine_rank_outbox_pending
            ON divine_rank_event_outbox(guild_id,delivered_at,id)""",
        """CREATE TABLE IF NOT EXISTS divine_recruitment_requests (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            consented_at TEXT NOT NULL, request_count INTEGER NOT NULL DEFAULT 1,
            last_requested_at TEXT NOT NULL, PRIMARY KEY(guild_id,user_id)
        )""",
        """CREATE TABLE IF NOT EXISTS divine_member_contributions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
            recorded_by INTEGER NOT NULL, title TEXT NOT NULL,
            description TEXT NOT NULL, created_at TEXT NOT NULL
        )""",
    ]
    for sql in statements:
        await execute(sql)

    # Migración aditiva para bases DIVINE creadas antes del ranking competitivo.
    award_columns = await fetchall("PRAGMA table_info(divine_competitive_awards)")
    award_column_names = {str(row.get("name", "")) for row in award_columns}
    if "hacks_detected" not in award_column_names:
        await execute("ALTER TABLE divine_competitive_awards ADD COLUMN hacks_detected INTEGER NOT NULL DEFAULT 0")
    profile_columns = await fetchall("PRAGMA table_info(divine_profiles)")
    profile_column_names = {str(row.get("name", "")) for row in profile_columns}
    if "rank_points" not in profile_column_names:
        await execute("ALTER TABLE divine_profiles ADD COLUMN rank_points INTEGER NOT NULL DEFAULT 0")


async def ensure_profile(guild_id: int, user_id: int) -> dict:
    now = stamp()
    await execute(
        "INSERT OR IGNORE INTO divine_profiles(guild_id,user_id,xp,level,created_at,updated_at) VALUES(?,?,0,1,?,?)",
        (guild_id, user_id, now, now),
    )
    return await fetchone("SELECT * FROM divine_profiles WHERE guild_id=? AND user_id=?", (guild_id, user_id)) or {}


def _xp_lock(guild_id: int, user_id: int) -> asyncio.Lock:
    key = (guild_id, user_id)
    lock = _XP_LOCKS.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _XP_LOCKS[key] = lock
    return lock


def competitive_xp_delta(hacks_detected: bool = False) -> tuple[int, int]:
    """Return (winner_or_offender_delta, opponent_or_loser_delta) for VBK rules."""
    return (-150, 200) if hacks_detected else (100, -50)


def clamp_rank_points(current: int, delta: int) -> int:
    """Ranking points are never negative."""
    return max(0, int(current) + int(delta))


async def _apply_xp_change(
    guild_id: int,
    user_id: int,
    delta: int,
    reason: str,
    *,
    actor_id: int | None = None,
    source: str = "system",
) -> tuple[int, int, int, int]:
    """Apply a signed XP change, clamp the balance at zero, and persist an audit row."""
    async with _xp_lock(guild_id, user_id):
        profile = await ensure_profile(guild_id, user_id)
        before = max(0, int(profile.get("xp", 0)))
        requested_delta = int(delta)
        after = max(0, before + requested_delta)
        applied_delta = after - before
        level = level_for_xp(after)
        await execute(
            "UPDATE divine_profiles SET xp=?,level=?,updated_at=? WHERE guild_id=? AND user_id=?",
            (after, level, stamp(), guild_id, user_id),
        )
        await execute(
            "INSERT INTO divine_xp_transactions(guild_id,user_id,actor_id,delta,xp_before,xp_after,reason,source,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (guild_id, user_id, actor_id, applied_delta, before, after, str(reason)[:500], str(source)[:40], stamp()),
        )
    if applied_delta > 0:
        await _grant_earned_badges(guild_id, user_id)
    print(f"VBK DIVINE XP: guild={guild_id} user={user_id} {applied_delta:+d} reason={str(reason)[:80]}")
    return before, after, level, applied_delta


async def _award_xp(guild_id: int, user_id: int, amount: int, reason: str) -> tuple[int, int]:
    amount = max(0, min(500, int(amount)))
    if amount <= 0:
        profile = await ensure_profile(guild_id, user_id)
        return int(profile.get("xp", 0)), int(profile.get("level", 1))
    _, new_xp, new_level, _ = await _apply_xp_change(
        guild_id, user_id, amount, reason, source="system"
    )
    return new_xp, new_level


async def _apply_rank_change(
    guild_id: int,
    user_id: int,
    delta: int,
    reason: str,
    *,
    actor_id: int | None = None,
    source: str = "competitive",
    refresh: bool = True,
) -> tuple[int, int, int]:
    """Apply a competitive-point delta using SQLite arithmetic in one transaction.

    The database, not an in-memory cache, is the source of truth. Using
    ``rank_points = MAX(0, rank_points + delta)`` prevents lost updates when
    two commands/processes touch the same member close together. The balance,
    audit row and pending Discord log event commit together.
    """
    lock = _xp_lock(guild_id, user_id)
    async with lock:
        now = stamp()
        async with aiosqlite.connect(DB_PATH, timeout=30) as db:
            db.row_factory = aiosqlite.Row
            await db.execute("PRAGMA busy_timeout=30000")
            await db.execute("BEGIN IMMEDIATE")
            try:
                await db.execute(
                    "INSERT OR IGNORE INTO divine_profiles "
                    "(guild_id,user_id,xp,rank_points,level,wins,losses,created_at,updated_at) "
                    "VALUES(?,?,0,0,1,0,0,?,?)",
                    (guild_id, user_id, now, now),
                )
                cursor = await db.execute(
                    "SELECT rank_points FROM divine_profiles WHERE guild_id=? AND user_id=?",
                    (guild_id, user_id),
                )
                row = await cursor.fetchone()
                if row is None:
                    raise RuntimeError("No se pudo crear/leer el perfil competitivo del integrante")
                before = max(0, int(row["rank_points"] or 0))

                # Atomic arithmetic avoids overwriting another committed award.
                await db.execute(
                    "UPDATE divine_profiles "
                    "SET rank_points=MAX(0, COALESCE(rank_points,0)+?), updated_at=? "
                    "WHERE guild_id=? AND user_id=?",
                    (int(delta), now, guild_id, user_id),
                )
                cursor = await db.execute(
                    "SELECT rank_points FROM divine_profiles WHERE guild_id=? AND user_id=?",
                    (guild_id, user_id),
                )
                updated = await cursor.fetchone()
                if updated is None:
                    raise RuntimeError("El saldo competitivo desapareció durante la actualización")
                after = max(0, int(updated["rank_points"] or 0))
                applied_delta = after - before

                await db.execute(
                    "INSERT INTO divine_rank_transactions "
                    "(guild_id,user_id,actor_id,delta,points_before,points_after,reason,source,created_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?)",
                    (guild_id, user_id, actor_id, applied_delta, before, after,
                     str(reason)[:500], str(source)[:40], now),
                )
                title = "⚔️ MOVIMIENTO COMPETITIVO" if source == "duelo" else "📊 AJUSTE DE PUNTOS"
                event = discord.Embed(
                    title=title,
                    description=(
                        f"**Integrante:** <@{user_id}>\n"
                        f"**Responsable:** {f'<@{actor_id}>' if actor_id else 'DIOS'}\n"
                        f"**Cambio:** {applied_delta:+,} PTS\n"
                        f"**Balance:** {before:,} → {after:,} PTS\n"
                        f"**Origen:** {discord.utils.escape_markdown(str(source))}\n"
                        f"**Detalle:** {discord.utils.escape_markdown(str(reason)[:700])}"
                    ),
                    colour=GOLD if applied_delta >= 0 else PURPLE,
                    timestamp=utcnow(),
                )
                await db.execute(
                    "INSERT INTO divine_rank_event_outbox(guild_id,payload_json,created_at) VALUES(?,?,?)",
                    (guild_id, json.dumps(event.to_dict(), ensure_ascii=False), now),
                )
                await db.commit()
            except Exception:
                await db.rollback()
                raise

    print(
        f"VBK RANK COMMIT: guild={guild_id} user={user_id} "
        f"before={before} delta={applied_delta:+d} after={after} source={source} db={DB_PATH}"
    )
    # Refresh from the committed database state. Re-read on each attempt so
    # queued edits can never publish an older balance over a newer one.
    if refresh:
        refreshed = False
        for attempt in range(3):
            try:
                await _flush_ranking_outbox(guild_id)
                refreshed = await _refresh_ranking_board(guild_id)
                if refreshed:
                    break
            except Exception as exc:
                print(
                    f"VBK ranking: saldo guardado ({after}), panel pendiente "
                    f"intento {attempt + 1}/3: {type(exc).__name__}: {exc}"
                )
            if attempt < 2:
                await asyncio.sleep(0.75 * (attempt + 1))
        if not refreshed:
            print(
                f"VBK ranking: no se pudo confirmar el panel; "
                f"saldo persistido guild={guild_id} user={user_id} points={after}. "
                "Usá /reparar_ranking cuando el bot tenga permisos de canal."
            )
    return before, after, applied_delta

async def _grant_badge(guild_id: int, user_id: int, badge_key: str) -> bool:
    if badge_key not in BADGES:
        return False
    result = await execute(
        "INSERT OR IGNORE INTO divine_user_badges(guild_id,user_id,badge_key,awarded_at) VALUES(?,?,?,?)",
        (guild_id, user_id, badge_key, stamp()),
    )
    return bool(result)


async def _grant_earned_badges(guild_id: int, user_id: int) -> None:
    profile = await ensure_profile(guild_id, user_id)
    xp, level, wins = int(profile["xp"]), int(profile["level"]), int(profile["wins"])
    if xp >= 100:
        await _grant_badge(guild_id, user_id, "first_steps")
    if level >= 5:
        await _grant_badge(guild_id, user_id, "level_5")
    if wins >= 1:
        await _grant_badge(guild_id, user_id, "first_win")
    if wins >= 10:
        await _grant_badge(guild_id, user_id, "ten_wins")
    progress = await fetchone(
        "SELECT COALESCE(SUM(message_ticks),0) AS total FROM divine_daily_progress WHERE guild_id=? AND user_id=?",
        (guild_id, user_id),
    )
    if int((progress or {}).get("total", 0)) >= 10:
        await _grant_badge(guild_id, user_id, "community")


async def _update_daily(guild_id: int, user_id: int, field: str, amount: int = 1) -> None:
    if field not in {"message_ticks", "combat_ticks", "event_ticks"}:
        return
    day = utcnow().date().isoformat()
    await execute(
        "INSERT OR IGNORE INTO divine_daily_progress(guild_id,user_id,day) VALUES(?,?,?)",
        (guild_id, user_id, day),
    )
    await execute(
        f"UPDATE divine_daily_progress SET {field}={field}+? WHERE guild_id=? AND user_id=? AND day=?",
        (amount, guild_id, user_id, day),
    )
    await _check_mission_claims(guild_id, user_id, day)


async def _check_mission_claims(guild_id: int, user_id: int, day: str) -> None:
    progress = await fetchone(
        "SELECT * FROM divine_daily_progress WHERE guild_id=? AND user_id=? AND day=?",
        (guild_id, user_id, day),
    ) or {}
    for key, mission in MISSION_DEFINITIONS.items():
        if int(progress.get(mission["field"], 0)) < mission["goal"]:
            continue
        inserted = await execute(
            "INSERT OR IGNORE INTO divine_mission_claims(guild_id,user_id,day,mission_key,claimed_at) VALUES(?,?,?,?,?)",
            (guild_id, user_id, day, key, stamp()),
        )
        if inserted:
            await _award_xp(guild_id, user_id, mission["reward"], f"misión diaria: {key}")


async def process_member_message(message: discord.Message) -> None:
    """Award +5 XP for a valid community message, at most once per 60 seconds."""
    if not message.guild or message.author.bot or not isinstance(message.author, discord.Member):
        return
    content = message.content.strip()
    if not content or len(content) < 2:
        return

    guild_id, user_id = message.guild.id, message.author.id
    key = (guild_id, user_id)
    monotonic_now = time.monotonic()
    if monotonic_now < _XP_READY_AT.get(key, 0.0):
        return

    awarded = False
    async with _xp_lock(guild_id, user_id):
        profile = await ensure_profile(guild_id, user_id)
        last = profile.get("last_xp_at")
        if last:
            try:
                previous = datetime.fromisoformat(str(last).replace("Z", "+00:00"))
                elapsed = (utcnow() - previous).total_seconds()
                if elapsed < 60:
                    _XP_READY_AT[key] = monotonic_now + (60 - max(0.0, elapsed))
                    return
            except ValueError:
                pass

        now = stamp()
        cutoff = (utcnow() - timedelta(seconds=60)).isoformat(timespec="seconds")
        before = int(profile.get("xp", 0))
        updated = await execute(
            "UPDATE divine_profiles SET xp=xp+5,last_xp_at=?,updated_at=? "
            "WHERE guild_id=? AND user_id=? AND (last_xp_at IS NULL OR last_xp_at <= ?)",
            (now, now, guild_id, user_id, cutoff),
        )
        if not updated:
            _XP_READY_AT[key] = monotonic_now + 60
            return
        after = before + 5
        await execute(
            "UPDATE divine_profiles SET level=? WHERE guild_id=? AND user_id=?",
            (level_for_xp(after), guild_id, user_id),
        )
        await execute(
            "INSERT INTO divine_xp_transactions(guild_id,user_id,actor_id,delta,xp_before,xp_after,reason,source,created_at) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (guild_id, user_id, None, 5, before, after, "Participación válida en el chat", "actividad", now),
        )
        _XP_READY_AT[key] = monotonic_now + 60
        awarded = True

    if awarded:
        await _update_daily(guild_id, user_id, "message_ticks")
        await _grant_earned_badges(guild_id, user_id)


async def record_competitive_result(
    guild_id: int,
    match_id: int,
    player1_id: int,
    player2_id: int,
    winner_id: int,
    *,
    hacks_detected: bool = False,
    actor_id: int | None = None,
    reason: str = "Resultado registrado por el staff",
) -> bool:
    """Commit the match, both balances, both history rows and both log events atomically."""
    if winner_id not in {player1_id, player2_id} or player1_id == player2_id:
        return False
    loser_id = player2_id if winner_id == player1_id else player1_id
    winner_delta, loser_delta = competitive_xp_delta(hacks_detected)
    label = "Hacks comprobados" if hacks_detected else "Duelo limpio"
    now = stamp()
    reason = str(reason)[:450]

    async with aiosqlite.connect(DB_PATH, timeout=20) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA busy_timeout=20000")
        await db.execute("BEGIN IMMEDIATE")
        try:
            # In a confirmed-hacks case, the first selected member is the offender;
            # the opponent receives the competitive win in the persistent match record.
            recorded_winner_id = loser_id if hacks_detected else winner_id
            recorded_loser_id = winner_id if hacks_detected else loser_id
            cursor = await db.execute(
                "INSERT OR IGNORE INTO divine_competitive_awards "
                "(match_id,guild_id,winner_id,loser_id,hacks_detected,awarded_at) VALUES(?,?,?,?,?,?)",
                (match_id, guild_id, recorded_winner_id, recorded_loser_id, int(hacks_detected), now),
            )
            if cursor.rowcount != 1:
                await db.rollback()
                return False

            for user_id in (winner_id, loser_id):
                await db.execute(
                    "INSERT OR IGNORE INTO divine_profiles "
                    "(guild_id,user_id,xp,rank_points,level,wins,losses,created_at,updated_at) "
                    "VALUES(?,?,0,0,1,0,0,?,?)",
                    (guild_id, user_id, now, now),
                )

            if hacks_detected:
                point_changes = (
                    (winner_id, winner_delta, "losses", f"{label} · integrante detectado usando hacks en duelo #{match_id} · {reason}"),
                    (loser_id, loser_delta, "wins", f"{label} · contrincante del duelo #{match_id} · {reason}"),
                )
            else:
                point_changes = (
                    (winner_id, winner_delta, "wins", f"{label} · ganador del duelo #{match_id} · {reason}"),
                    (loser_id, loser_delta, "losses", f"{label} · perdedor del duelo #{match_id} · {reason}"),
                )
            for user_id, delta, stat_column, tx_reason in point_changes:
                cursor = await db.execute(
                    "SELECT rank_points FROM divine_profiles WHERE guild_id=? AND user_id=?",
                    (guild_id, user_id),
                )
                profile = await cursor.fetchone()
                before = max(0, int(profile["rank_points"] if profile else 0))
                after = clamp_rank_points(before, delta)
                applied_delta = after - before
                await db.execute(
                    f"UPDATE divine_profiles SET rank_points=?,{stat_column}={stat_column}+1,updated_at=? "
                    "WHERE guild_id=? AND user_id=?",
                    (after, now, guild_id, user_id),
                )
                await db.execute(
                    "INSERT INTO divine_rank_transactions "
                    "(guild_id,user_id,actor_id,delta,points_before,points_after,reason,source,created_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?)",
                    (guild_id, user_id, actor_id, applied_delta, before, after, tx_reason[:500], "duelo", now),
                )
                event = discord.Embed(
                    title="⚔️ MOVIMIENTO COMPETITIVO · RESULTADO VALIDADO",
                    description=(
                        f"**Integrante:** <@{user_id}>\n"
                        f"**Responsable:** {f'<@{actor_id}>' if actor_id else 'DIOS'}\n"
                        f"**Resultado:** {discord.utils.escape_markdown(label)}\n"
                        f"**Rol en el duelo:** {'Ganador' if user_id == winner_id else 'Perdedor'}\n"
                        f"**Cambio:** {applied_delta:+,} PTS\n"
                        f"**Balance:** {before:,} → {after:,} PTS\n"
                        f"**Detalle:** {discord.utils.escape_markdown(reason)}"
                    ),
                    colour=PURPLE if hacks_detected else GOLD,
                    timestamp=utcnow(),
                )
                await db.execute(
                    "INSERT INTO divine_rank_event_outbox(guild_id,payload_json,created_at) VALUES(?,?,?)",
                    (guild_id, json.dumps(event.to_dict(), ensure_ascii=False), now),
                )
            await db.commit()
        except Exception:
            await db.rollback()
            raise

    # These legacy progress rewards remain separate from competitive points.
    try:
        if not hacks_detected:
            await _award_xp(guild_id, winner_id, 35, f"recompensa de enfrentamiento limpio #{match_id}")
            await _award_xp(guild_id, loser_id, 15, f"participación en enfrentamiento limpio #{match_id}")
        await _update_daily(guild_id, winner_id, "combat_ticks")
        await _update_daily(guild_id, loser_id, "combat_ticks")
    except Exception as exc:
        print(f"VBK ranking: el resultado quedó guardado, pero falló el progreso secundario: {type(exc).__name__}: {exc}")
    try:
        await _refresh_ranking_board(guild_id)
    except Exception as exc:
        print(f"VBK ranking: resultado guardado; sincronización pendiente: {type(exc).__name__}: {exc}")
    return True


async def record_event_signup(guild_id: int, user_id: int) -> None:
    await ensure_profile(guild_id, user_id)
    await _update_daily(guild_id, user_id, "event_ticks")


async def get_profile_data(guild_id: int, user_id: int) -> dict:
    profile = await ensure_profile(guild_id, user_id)
    old_profile = await fetchone("SELECT roblox,bio FROM profiles WHERE guild_id=? AND user_id=?", (guild_id, user_id)) or {}
    badges = await fetchall(
        "SELECT badge_key,awarded_at FROM divine_user_badges WHERE guild_id=? AND user_id=? ORDER BY awarded_at DESC",
        (guild_id, user_id),
    )
    profile.update(old_profile)
    profile["badges"] = badges
    return profile


def make_profile_embed(member: discord.Member, profile: dict) -> discord.Embed:
    level = int(profile.get("level", 1))
    xp = int(profile.get("xp", 0))
    next_xp = xp_for_next_level(level)
    member_roles = [role for role in member.roles if role.name != "@everyone"]
    highest_role = max(member_roles, key=lambda role: role.position, default=None)
    rank = highest_role.name if highest_role else "Miembro"
    badges = profile.get("badges", [])
    badge_lines = [f"{BADGES[b['badge_key']][0]} **{BADGES[b['badge_key']][1]}**" for b in badges if b["badge_key"] in BADGES]
    embed = discord.Embed(
        title=f"👑 PERFIL DIVINO · {discord.utils.escape_markdown(member.display_name)}",
        description=(f"**Rango:** {discord.utils.escape_markdown(rank)}\n"
                     f"**Nivel:** {level} · **XP de progreso:** {xp:,} / {next_xp:,}\n"
                     f"**Puntos competitivos:** {int(profile.get('rank_points', 0)):,}\n"
                     f"**Progreso:** {min(100, int((xp - (next_xp - level*100)) / max(1, level*100) * 100))}% hacia el próximo nivel"),
        colour=GOLD,
    )
    embed.add_field(name="⚔️ Competitivo", value=f"Victorias: **{profile.get('wins', 0)}**\nDerrotas: **{profile.get('losses', 0)}**", inline=True)
    embed.add_field(name="🎮 Roblox", value=(discord.utils.escape_markdown(profile.get("roblox") or "Sin vincular"))[:200], inline=True)
    embed.add_field(name="🏅 Insignias", value="\n".join(badge_lines[:8]) or "Todavía estás escribiendo tu historia.", inline=False)
    if profile.get("bio"):
        embed.add_field(name="✦ Sobre mí", value=discord.utils.escape_markdown(str(profile["bio"]))[:700], inline=False)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.set_footer(text="VBK DIVINE SYSTEM · THE VBK RENAISSANCE")
    return embed


async def make_missions_embed(guild_id: int, user_id: int) -> discord.Embed:
    day = utcnow().date().isoformat()
    progress = await fetchone("SELECT * FROM divine_daily_progress WHERE guild_id=? AND user_id=? AND day=?", (guild_id, user_id, day)) or {}
    claims = await fetchall("SELECT mission_key FROM divine_mission_claims WHERE guild_id=? AND user_id=? AND day=?", (guild_id, user_id, day))
    claimed = {row["mission_key"] for row in claims}
    lines = []
    for key, mission in MISSION_DEFINITIONS.items():
        count = int(progress.get(mission["field"], 0))
        state = "✅ Completada" if key in claimed else f"{min(count, mission['goal'])}/{mission['goal']}"
        lines.append(f"**{mission['title']}** · {state}\n{mission['description']} · **+{mission['reward']} XP**")
    embed = discord.Embed(title="📜 MISIONES DIARIAS", description="\n\n".join(lines), colour=LILAC)
    embed.set_footer(text=f"Se reinician cada día UTC · {day} · VBK DIVINE SYSTEM")
    return embed


async def _read_competitive_snapshot(guild_id: int) -> list[dict]:
    """Read the authoritative competitive rows from the same SQLite file as rank writes.

    Both the public board and /mi_posicion use this function so they cannot silently
    drift onto different SQL filters or wrapper connections.
    """
    async with aiosqlite.connect(DB_PATH, timeout=30) as db:
        db.row_factory = aiosqlite.Row
        await db.execute("PRAGMA busy_timeout=30000")
        cursor = await db.execute(
            "SELECT guild_id,user_id,COALESCE(rank_points,0) AS rank_points, "
            "COALESCE(level,1) AS level,COALESCE(wins,0) AS wins,COALESCE(losses,0) AS losses "
            "FROM divine_profiles WHERE guild_id=? AND COALESCE(rank_points,0)>=0 "
            "ORDER BY COALESCE(rank_points,0) DESC,COALESCE(wins,0) DESC,user_id ASC",
            (int(guild_id),),
        )
        return [dict(row) for row in await cursor.fetchall()]


async def make_ranking_embed(guild_id: int, limit: int = 25) -> discord.Embed:
    """Build the single worldwide competitive leaderboard, including zero-point members."""
    safe_limit = max(1, min(25, int(limit)))
    snapshot = await _read_competitive_snapshot(guild_id)
    rows = snapshot[:safe_limit]
    total_participants = len(snapshot)

    medals = {1: "🥇", 2: "🥈", 3: "🥉"}
    lines = []
    for index, row in enumerate(rows, 1):
        marker = medals.get(index, f"**#{index:02d}**")
        points = max(0, int(row.get("rank_points", 0) or 0))
        level = max(1, int(row.get("level", 1) or 1))
        wins = max(0, int(row.get("wins", 0) or 0))
        losses = max(0, int(row.get("losses", 0) or 0))
        lines.append(
            f"{marker}  <@{int(row['user_id'])}>\n"
            f"　　 **{points:,} PTS**  ·  Nivel {level}  ·  🏆 {wins}  /  ❌ {losses}"
        )

    embed = discord.Embed(
        title="🏆 RANKING GENERAL MUNDIAL · VBK",
        description=(
            "**THE VBK RENAISSANCE**  ·  **TODOS LOS PAÍSES**\n"
            "Clasificación competitiva oficial del clan. Los integrantes se ordenan por sus puntos "
            "competitivos acumulados.\n"
            "━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            "🥇 **TOP 1**  ·  🥈 **TOP 2**  ·  🥉 **TOP 3**\n"
            "📊 El ranking se actualiza automáticamente cada vez que el staff suma o resta puntos "
            "y cuando se registra un duelo.\n"
            + ("\n\n".join(lines) if lines else "*Todavía no hay integrantes registrados. ¡El ranking espera a sus primeros competidores!*" )
        ),
        colour=GOLD,
        timestamp=utcnow(),
    )
    embed.add_field(
        name="📈 DATOS DE LA CLASIFICACIÓN",
        value=(
            f"**Integrantes en el ranking:** {total_participants:,}\n"
            f"**Posiciones mostradas:** {min(total_participants, safe_limit):,} / {total_participants:,}\n"
            f"**Servidor:** `{guild_id}`\n"
            "**Puntuación:** PTS competitivos"
        ),
        inline=False,
    )
    embed.add_field(
        name="⚔️ REGLAS DE COMPETENCIA",
        value=(
            "🟢 Duelo limpio: ganador **+100 PTS** · perdedor **−50 PTS**\n"
            "🔴 Hacks comprobados: infractor **−150 PTS** · contrincante **+200 PTS**\n"
            "🚫 Hacks y runeo están prohibidos.\n"
            "♻️ Llegar a **0 PTS** no elimina a nadie del ranking."
        ),
        inline=False,
    )
    embed.set_footer(
        text="VBK DIVINE SYSTEM · TABLA GLOBAL OFICIAL · Fuerza · Lealtad · Victoria"
    )
    return embed


async def _get_or_create_top_one_role(guild: discord.Guild) -> discord.Role:
    role = discord.utils.get(guild.roles, name=TOP_ONE_ROLE_NAME)
    if role is None:
        role = await guild.create_role(
            name=TOP_ONE_ROLE_NAME,
            colour=discord.Colour(GOLD),
            hoist=True,
            mentionable=False,
            reason="VBK DIVINE SYSTEM: rol automático del primer puesto global",
        )
    return role


async def _setting_value(guild_id: int, key: str) -> str | None:
    row = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key=?", (guild_id, key))
    return str(row["value"]) if row and row.get("value") is not None else None


async def _set_setting(guild_id: int, key: str, value: str) -> None:
    await execute(
        "INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) "
        "ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value",
        (guild_id, key, str(value)),
    )


def make_ranking_rules_embed() -> discord.Embed:
    embed = discord.Embed(
        title="📜 REGLAMENTO OFICIAL · VBK COMPETITIVE",
        description=(
            "Este reglamento se aplica al **ranking global de THE VBK RENAISSANCE**. "
            "La clasificación incluye a los integrantes de todos los países y se ordena por puntos competitivos."
        ),
        colour=LILAC,
    )
    embed.add_field(
        name="⚔️ Puntuación por duelo",
        value=(
            "**Duelo limpio**\n🥇 Ganador: **+100 PTS**\n" 
            "🥈 Perdedor: **−50 PTS**\n\n"
            "**Hacks comprobados**\n🚫 Integrante detectado usando hacks: **−150 PTS**\n"
            "🛡️ Contrincante: **+200 PTS**"
        ),
        inline=False,
    )
    embed.add_field(
        name="🚫 Conductas prohibidas",
        value=(
            "• Está prohibido usar hacks o ventajas no permitidas.\n"
            "• Está prohibido runear o arreglar resultados para alterar la clasificación.\n"
            "• Los resultados deben corresponder a enfrentamientos reales."
        ),
        inline=False,
    )
    embed.add_field(
        name="🛡️ Validación y transparencia",
        value=(
            "• Solo el staff autorizado puede validar duelos y modificar puntos.\n"
            "• Cada duelo se registra una sola vez.\n"
            "• Los ajustes manuales requieren un motivo y quedan guardados en el historial.\n"
            "• El saldo competitivo nunca puede quedar por debajo de **0 PTS**.\n"
            "• El ranking se actualiza automáticamente y el rol **👑┃Top 1** sigue al primer puesto."
        ),
        inline=False,
    )
    embed.add_field(
        name="📊 Puntos competitivos y XP",
        value=(
            "Los PTS del ranking son independientes del XP de mensajes, niveles y misiones. "
            "La actividad de Discord no modifica la clasificación competitiva."
        ),
        inline=False,
    )
    embed.add_field(
        name="⚖️ Casos de runeo",
        value=(
            "El runeo está prohibido y debe ser revisado por el staff. "
            "Como el clan todavía no definió una sanción numérica específica, DIOS no aplica una penalización automática fija: "
            "el staff debe documentar el caso y resolver el ajuste correspondiente."
        ),
        inline=False,
    )
    embed.set_footer(text="Fuerza · Lealtad · Victoria | VBK DIVINE SYSTEM")
    return embed


async def _ensure_ranking_text_channel(
    guild: discord.Guild,
    category: discord.CategoryChannel,
    key: str,
    *,
    preferred_channel_id: int | None = None,
) -> discord.TextChannel:
    name, marker, description = RANKING_CHANNELS[key]
    channel = guild.get_channel(preferred_channel_id) if preferred_channel_id else None
    if not isinstance(channel, discord.TextChannel):
        channel = next(
            (item for item in guild.text_channels if item.topic and marker in item.topic),
            None,
        )

    topic = f"{marker} · {description} · Gestionado por DIOS"
    if channel is None:
        return await guild.create_text_channel(
            name,
            category=category,
            overwrites=category.overwrites,
            topic=topic,
            reason=f"VBK DIVINE SYSTEM: configurar canal {key} del ranking",
        )

    changes = {}
    if channel.category_id != category.id:
        changes["category"] = category
        changes["sync_permissions"] = True
    elif not channel.permissions_synced:
        changes["sync_permissions"] = True
    if not channel.topic or marker not in channel.topic:
        changes["topic"] = topic
    if channel.name != name:
        changes["name"] = name
    if changes:
        await channel.edit(
            **changes,
            reason=f"VBK DIVINE SYSTEM: organizar canal {key} dentro de la categoría de rankings",
        )
    return channel


def _embed_as_plain_text(embed: discord.Embed, max_length: int = 1900) -> str:
    """Render an embed as readable plain text when Embed Links is unavailable."""
    data = embed.to_dict()
    parts: list[str] = []
    if data.get("title"):
        parts.append(f"**{data['title']}**")
    if data.get("description"):
        parts.append(str(data["description"]))
    for field in data.get("fields", []):
        name = str(field.get("name", ""))
        value = str(field.get("value", ""))
        parts.append(f"**{name}**\n{value}" if name else value)
    footer = data.get("footer") or {}
    if footer.get("text"):
        parts.append(f"_{footer['text']}_")
    content = "\n\n".join(part for part in parts if part).strip()
    if len(content) > max_length:
        content = content[: max_length - 24].rsplit("\n", 1)[0] + "\n… (contenido abreviado)"
    return content or "🏆 Ranking competitivo VBK actualizado."


async def _upsert_ranking_post(
    channel: discord.TextChannel,
    embed: discord.Embed,
    message_id: int | None,
    *,
    embed_allowed: bool = True,
) -> discord.Message:
    """Edit the known board message by ID; fall back to text without Embed Links."""
    allowed = discord.AllowedMentions.none()
    plain = _embed_as_plain_text(embed)
    if message_id:
        partial = channel.get_partial_message(int(message_id))
        try:
            if embed_allowed:
                return await partial.edit(embed=embed, content=None, allowed_mentions=allowed)
            return await partial.edit(content=plain, embed=None, allowed_mentions=allowed)
        except discord.NotFound:
            pass
        except discord.Forbidden as exc:
            # The saved message may not belong to this bot anymore. Publish a
            # replacement, then the caller persists its new ID.
            print(f"VBK ranking: no se pudo editar el panel {message_id}: {exc}; se publicará uno nuevo.")
    if embed_allowed:
        try:
            return await channel.send(embed=embed, allowed_mentions=allowed)
        except discord.Forbidden:
            # A permission change can happen after permissions_for() was read.
            return await channel.send(content=plain, allowed_mentions=allowed)
    return await channel.send(content=plain, allowed_mentions=allowed)


async def _ensure_hub_post(
    channel: discord.TextChannel,
    embed: discord.Embed,
    message_id: int | None,
) -> discord.Message:
    return await _upsert_ranking_post(channel, embed, message_id)


def _outbox_lock(guild_id: int) -> asyncio.Lock:
    lock = _RANKING_OUTBOX_LOCKS.get(guild_id)
    if lock is None:
        lock = asyncio.Lock()
        _RANKING_OUTBOX_LOCKS[guild_id] = lock
    return lock


async def _flush_ranking_outbox(guild_id: int) -> int:
    """Deliver durable competitive events in order, with text fallback."""
    client = _RANKING_BOT
    if client is None or not client.is_ready():
        return 0
    hub = await fetchone("SELECT log_channel_id FROM divine_ranking_hub WHERE guild_id=?", (guild_id,))
    if not hub:
        return 0
    async with _outbox_lock(guild_id):
        channel = client.get_channel(int(hub["log_channel_id"]))
        if channel is None:
            try:
                channel = await client.fetch_channel(int(hub["log_channel_id"]))
            except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
                print(f"VBK ranking outbox: canal de registro no disponible: {type(exc).__name__}: {exc}")
                return 0
        if not isinstance(channel, discord.TextChannel):
            print("VBK ranking outbox: el canal configurado no es un canal de texto.")
            return 0
        me = channel.guild.me or (client.user and channel.guild.get_member(client.user.id))
        perms = channel.permissions_for(me) if me else None
        if not perms or not perms.view_channel or not perms.send_messages:
            print("VBK ranking outbox: faltan Ver canal y/o Enviar mensajes en #registro-competitivo.")
            return 0
        embed_allowed = bool(perms.embed_links)
        if not embed_allowed:
            print("VBK ranking outbox: falta Insertar enlaces; se enviarán los registros como texto.")

        delivered = 0
        while delivered < 1000:
            rows = await fetchall(
                "SELECT id,payload_json FROM divine_rank_event_outbox "
                "WHERE guild_id=? AND delivered_at IS NULL ORDER BY id ASC LIMIT 100",
                (guild_id,),
            )
            if not rows:
                break
            for row in rows:
                try:
                    payload = json.loads(row["payload_json"])
                    embed = discord.Embed.from_dict(payload)
                    try:
                        if embed_allowed:
                            await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
                        else:
                            await channel.send(
                                content=_embed_as_plain_text(embed),
                                allowed_mentions=discord.AllowedMentions.none(),
                            )
                    except discord.Forbidden as exc:
                        # Permissions may have changed between permission check and send.
                        print(f"VBK ranking outbox: envío denegado; evento {row['id']} queda pendiente: {exc}")
                        return delivered
                    except discord.HTTPException as exc:
                        if embed_allowed and getattr(exc, "code", None) == 50013:
                            try:
                                await channel.send(
                                    content=_embed_as_plain_text(embed),
                                    allowed_mentions=discord.AllowedMentions.none(),
                                )
                            except discord.HTTPException as text_exc:
                                print(f"VBK ranking outbox: evento {row['id']} pendiente: {type(text_exc).__name__}: {text_exc}")
                                return delivered
                        else:
                            if getattr(exc, "status", 0) == 429:
                                await asyncio.sleep(min(float(getattr(exc, "retry_after", 2.0)), 10.0))
                                try:
                                    if embed_allowed:
                                        await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
                                    else:
                                        await channel.send(content=_embed_as_plain_text(embed), allowed_mentions=discord.AllowedMentions.none())
                                except discord.HTTPException as retry_exc:
                                    print(f"VBK ranking outbox: evento {row['id']} pendiente: {type(retry_exc).__name__}")
                                    return delivered
                            else:
                                print(f"VBK ranking outbox: evento {row['id']} pendiente: {type(exc).__name__}: {exc}")
                                return delivered
                    await execute(
                        "UPDATE divine_rank_event_outbox SET delivered_at=? WHERE id=? AND delivered_at IS NULL",
                        (stamp(), int(row["id"])),
                    )
                    delivered += 1
                except (ValueError, TypeError, KeyError) as exc:
                    print(f"VBK ranking outbox: evento {row['id']} inválido: {type(exc).__name__}: {exc}")
                    return delivered
        return delivered


async def _post_ranking_event(guild_id: int, embed: discord.Embed) -> None:
    """Queue a supplementary competitive event before attempting Discord delivery."""
    try:
        await execute(
            "INSERT INTO divine_rank_event_outbox(guild_id,payload_json,created_at) VALUES(?,?,?)",
            (guild_id, json.dumps(embed.to_dict(), ensure_ascii=False), stamp()),
        )
        await _flush_ranking_outbox(guild_id)
    except Exception as exc:
        print(f"VBK ranking: evento guardado/entrega pendiente: {type(exc).__name__}: {exc}")


async def _sync_top_one_role(guild: discord.Guild, *, create_role: bool = False) -> bool:
    """Idempotently reconcile the Top 1 role against the committed leaderboard."""
    lock = _RANKING_ROLE_LOCKS.setdefault(guild.id, asyncio.Lock())
    async with lock:
        role = discord.utils.get(guild.roles, name=TOP_ONE_ROLE_NAME)
        if role is None and create_role:
            try:
                role = await _get_or_create_top_one_role(guild)
            except discord.HTTPException as exc:
                print(f"VBK ranking: no se pudo crear el rol Top 1: {type(exc).__name__}: {exc}")
                return False
        if role is None:
            return False

        bot_member = guild.me
        if bot_member is None and _RANKING_BOT and _RANKING_BOT.user:
            bot_member = guild.get_member(_RANKING_BOT.user.id)
        if bot_member is None or role >= bot_member.top_role:
            print("VBK ranking: el rol Top 1 debe estar debajo del rol más alto de DIOS.")
            return False
        me_perms = guild.me.guild_permissions if guild.me else None
        if me_perms and not me_perms.manage_roles:
            print("VBK ranking: DIOS no tiene Administrar roles.")
            return False

        rank_snapshot = await _read_competitive_snapshot(guild.id)
        leader_row = next((row for row in rank_snapshot if int(row.get("rank_points", 0) or 0) > 0), None)
        leader_id = int(leader_row["user_id"]) if leader_row else None

        try:
            if not guild.chunked:
                await guild.chunk(cache=True)
        except (discord.HTTPException, discord.ClientException) as exc:
            print(f"VBK ranking: caché parcial de miembros: {type(exc).__name__}: {exc}")

        # Role.members and guild.members can both contain stale cached role state.
        # Re-fetch only known holders before changing anything to avoid add/remove
        # churn when repair is run repeatedly.
        holder_ids = {member.id for member in role.members}
        holder_ids.update(member.id for member in guild.members if role in member.roles)
        fresh_holders: dict[int, discord.Member] = {}
        for holder_id in holder_ids:
            try:
                fresh_holders[holder_id] = await guild.fetch_member(holder_id)
            except discord.NotFound:
                continue
            except (discord.Forbidden, discord.HTTPException) as exc:
                print(f"VBK ranking: no se pudo verificar el titular {holder_id}: {type(exc).__name__}")
                return False

        winner: discord.Member | None = None
        if leader_id is not None:
            try:
                winner = await guild.fetch_member(leader_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
                print(f"VBK ranking: líder {leader_id} no disponible: {type(exc).__name__}")
                return False
            if winner.top_role >= bot_member.top_role:
                print(f"VBK ranking: DIOS no puede administrar al líder {leader_id}; revisar jerarquía.")
                return False

        # Remove only holders that Discord confirms are stale. The leader is never
        # removed during reconciliation, even if its local cache was outdated.
        for holder_id, holder in fresh_holders.items():
            if holder_id == leader_id or role not in holder.roles:
                continue
            removed = False
            for attempt in range(3):
                try:
                    await holder.remove_roles(role, reason="VBK DIVINE SYSTEM: reconciliar el Top 1 global", atomic=True)
                    removed = True
                    break
                except discord.HTTPException as exc:
                    if attempt == 2:
                        print(f"VBK ranking: no se pudo retirar Top 1 de {holder_id}: {type(exc).__name__}: {exc}")
                    else:
                        await asyncio.sleep(1 + attempt)
            if not removed:
                return False

        if winner is not None and role not in winner.roles:
            for attempt in range(3):
                try:
                    await winner.add_roles(role, reason="VBK DIVINE SYSTEM: primer puesto global", atomic=True)
                    break
                except discord.HTTPException as exc:
                    if attempt == 2:
                        print(f"VBK ranking: no se pudo asignar Top 1 a {winner.id}: {type(exc).__name__}: {exc}")
                        return False
                    await asyncio.sleep(1 + attempt)

        # Verify actual server state after changes instead of trusting stale cache.
        if winner is not None:
            try:
                verified_winner = await guild.fetch_member(winner.id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
                print(f"VBK ranking: no se pudo verificar Top 1 del líder: {type(exc).__name__}")
                return False
            if role not in verified_winner.roles:
                print(f"VBK ranking: Discord todavía no confirma Top 1 para {winner.id}.")
                return False
        for holder_id in holder_ids:
            if holder_id == leader_id:
                continue
            try:
                verified_holder = await guild.fetch_member(holder_id)
            except discord.NotFound:
                continue
            except (discord.Forbidden, discord.HTTPException):
                return False
            if role in verified_holder.roles:
                print(f"VBK ranking: el rol Top 1 sigue asignado a un titular anterior {holder_id}.")
                return False

        await _set_setting(guild.id, "divine_top_one_user", str(leader_id or ""))
        if leader_id is None:
            print("VBK ranking: no hay jugador con puntos positivos; rol Top 1 liberado.")
        else:
            print(f"VBK ranking: Top 1 confirmado para {leader_id}.")
        return True


async def _refresh_ranking_board(guild_id: int, *, sync_role: bool = True) -> bool:
    """Refresh the one global board from committed SQLite state."""
    client = _RANKING_BOT
    if client is None or not client.is_ready():
        print("VBK ranking: cliente Discord todavía no está listo.")
        return False
    lock = _RANKING_REFRESH_LOCKS.setdefault(guild_id, asyncio.Lock())
    async with lock:
        guild = client.get_guild(guild_id)
        if guild is None:
            print(f"VBK ranking: servidor {guild_id} no está en caché.")
            return False
        config = await fetchone(
            "SELECT channel_id,message_id FROM divine_ranking_boards WHERE guild_id=? AND scope_key='global'",
            (guild_id,),
        )
        board_ok = False

        # Self-heal older/missing config rows: locate the already-created global channel
        # by its managed topic marker, then by canonical name as a migration fallback.
        configured_channel = None
        if config:
            configured_channel = guild.get_channel(int(config["channel_id"]))
            if configured_channel is None:
                try:
                    configured_channel = await client.fetch_channel(int(config["channel_id"]))
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    configured_channel = None
            if configured_channel is not None and (
                not isinstance(configured_channel, discord.TextChannel)
                or configured_channel.guild.id != guild_id
            ):
                configured_channel = None

        if not isinstance(configured_channel, discord.TextChannel):
            _, global_marker, _ = RANKING_CHANNELS["global"]
            configured_channel = next(
                (ch for ch in guild.text_channels if ch.topic and global_marker in ch.topic),
                None,
            )
            if configured_channel is None:
                global_name = RANKING_CHANNELS["global"][0]
                category = discord.utils.get(guild.categories, name=RANKING_CATEGORY_NAME)
                candidates = [ch for ch in guild.text_channels if ch.name == global_name]
                configured_channel = next((ch for ch in candidates if category and ch.category_id == category.id), None)
                if configured_channel is None and candidates:
                    configured_channel = candidates[0]
            if isinstance(configured_channel, discord.TextChannel):
                await execute(
                    "INSERT INTO divine_ranking_boards(guild_id,scope_key,channel_id,message_id,updated_at) "
                    "VALUES(?, 'global', ?, NULL, ?) ON CONFLICT(guild_id,scope_key) DO UPDATE SET "
                    "channel_id=excluded.channel_id,message_id=NULL,updated_at=excluded.updated_at",
                    (guild_id, configured_channel.id, stamp()),
                )
                config = {"channel_id": configured_channel.id, "message_id": None}
                print(
                    f"VBK ranking: configuración global recuperada automáticamente "
                    f"guild={guild_id} channel={configured_channel.id}"
                )

        if config and isinstance(configured_channel, discord.TextChannel):
            channel = configured_channel
            if channel is None:
                try:
                    channel = await client.fetch_channel(int(config["channel_id"]))
                except (discord.NotFound, discord.Forbidden, discord.HTTPException) as exc:
                    print(f"VBK ranking: no se puede abrir el canal {config['channel_id']}: {type(exc).__name__}: {exc}")
                    channel = None
            if not isinstance(channel, discord.TextChannel):
                print("VBK ranking: el canal configurado no existe o no es un canal de texto.")
            else:
                me = guild.me or (client.user and guild.get_member(client.user.id))
                perms = channel.permissions_for(me) if me else None
                if not perms or not perms.view_channel or not perms.send_messages:
                    print("VBK ranking: faltan Ver canal y/o Enviar mensajes en #ranking-general.")
                else:
                    embed = await make_ranking_embed(guild_id)
                    message_id = config.get("message_id")
                    try:
                        message = await _upsert_ranking_post(
                            channel,
                            embed,
                            int(message_id) if message_id else None,
                            embed_allowed=bool(perms.embed_links),
                        )
                        await execute(
                            "UPDATE divine_ranking_boards SET message_id=?,updated_at=? WHERE guild_id=? AND scope_key='global'",
                            (message.id, stamp(), guild_id),
                        )
                        board_ok = True
                        if not perms.embed_links:
                            print("VBK ranking: panel publicado como texto porque falta Insertar enlaces.")
                    except discord.Forbidden as exc:
                        print(f"VBK ranking: Discord denegó publicar/editar el panel: {type(exc).__name__}: {exc}")
                    except discord.HTTPException as exc:
                        print(f"VBK ranking: error HTTP al actualizar el panel: {type(exc).__name__}: {exc}")
                    except Exception as exc:
                        print(f"VBK ranking: error inesperado al actualizar el panel: {type(exc).__name__}: {exc}")
        else:
            print(
                f"VBK ranking: no existe configuración global ni canal recuperable "
                f"para guild={guild_id}; ejecutá /crear_ranking_general."
            )

        if sync_role:
            role_ok = await _sync_top_one_role(guild, create_role=bool(config))
            if not role_ok:
                print(f"VBK ranking: panel_ok={board_ok}; Top 1 no confirmado en guild={guild_id}.")
        await _flush_ranking_outbox(guild_id)
        return board_ok



def _staff_can_manage(member: discord.Member, guild: discord.Guild) -> bool:
    permissions = member.guild_permissions
    return member.id == guild.owner_id or permissions.administrator or permissions.manage_guild


class DivineHomeView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Mi perfil", emoji="👤", style=discord.ButtonStyle.primary, custom_id="vbk:divine:home:profile:v1")
    async def profile_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            await interaction.response.send_message("Abrí este panel desde el servidor VBK.", ephemeral=True)
            return
        profile = await get_profile_data(interaction.guild.id, interaction.user.id)
        await interaction.response.send_message(embed=make_profile_embed(interaction.user, profile), ephemeral=True)

    @discord.ui.button(label="Misiones", emoji="📜", style=discord.ButtonStyle.secondary, custom_id="vbk:divine:home:missions:v1")
    async def missions_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.guild:
            await interaction.response.send_message("Abrí este panel desde el servidor VBK.", ephemeral=True)
            return
        await interaction.response.send_message(embed=await make_missions_embed(interaction.guild.id, interaction.user.id), ephemeral=True)

    @discord.ui.button(label="Ranking", emoji="🏆", style=discord.ButtonStyle.success, custom_id="vbk:divine:home:ranking:v1")
    async def ranking_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.guild:
            await interaction.response.send_message("Abrí este panel desde el servidor VBK.", ephemeral=True)
            return
        await interaction.response.send_message(embed=await make_ranking_embed(interaction.guild.id), ephemeral=True)


class RecruitmentOptInView(discord.ui.View):
    """Persistent button: show the official presentation only after the user asks."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Ver presentación e invitación", emoji="📩", style=discord.ButtonStyle.primary, custom_id="vbk:divine:recruitment:optin:v1")
    async def request_invitation(self, interaction: discord.Interaction, button: discord.ui.Button):
        guild = interaction.guild
        user = interaction.user
        if guild is None:
            await interaction.response.send_message("Este botón solo funciona dentro del servidor.", ephemeral=True)
            return
        row = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key='divine_invite_url'", (guild.id,))
        invite_url = (row or {}).get("value", "")
        if not invite_url:
            await interaction.response.send_message("El equipo todavía está configurando el enlace de invitación. Avisale al staff.", ephemeral=True)
            return
        previous = await fetchone("SELECT last_requested_at FROM divine_recruitment_requests WHERE guild_id=? AND user_id=?", (guild.id, user.id))
        if previous:
            try:
                requested_at = datetime.fromisoformat(previous["last_requested_at"].replace("Z", "+00:00"))
                remaining = 300 - (utcnow() - requested_at).total_seconds()
                if remaining > 0:
                    await interaction.response.send_message(f"Ya consultaste la presentación recientemente. Podés volver a abrirla en {int(remaining)} segundos.", ephemeral=True)
                    return
            except (ValueError, TypeError):
                pass
        embed = discord.Embed(
            title="🏛️ PRESENTACIÓN OFICIAL · THE VBK RENAISSANCE",
            description=(
                "**¡Gracias por tu interés en nuestra comunidad!**\n\n"
                "THE VBK RENAISSANCE es una comunidad orientada a la competencia, el aprendizaje y la diversión dentro de los videojuegos.\n\n"
                "Nuestro enfoque inicial está en **Ultimate Playgrounds**, una experiencia de combate estilo Battlegrounds dentro de Roblox. Organizamos entrenamientos, enfrentamientos, desafíos y competiciones, con énfasis en el respeto y el juego limpio.\n\n"
                "El proyecto busca expandirse progresivamente a otras experiencias de Roblox y, más adelante, a otros videojuegos.\n\n"
                "Podés conocer el servidor y decidir libremente si querés participar."
            ), colour=GOLD,
        )
        embed.add_field(name="⚜️ Nuestra identidad", value="**Fuerza · Lealtad · Victoria**", inline=False)
        embed.add_field(name="🔗 Servidor oficial", value=f"[Ingresar a THE VBK RENAISSANCE]({invite_url})", inline=False)
        embed.set_footer(text="Presentación solicitada por vos · VBK DIVINE SYSTEM")
        await execute(
            "INSERT INTO divine_recruitment_requests(guild_id,user_id,consented_at,request_count,last_requested_at) VALUES(?,?,?,1,?) "
            "ON CONFLICT(guild_id,user_id) DO UPDATE SET consented_at=excluded.consented_at,request_count=divine_recruitment_requests.request_count+1,last_requested_at=excluded.last_requested_at",
            (guild.id, user.id, stamp(), stamp()),
        )
        await execute(
            "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
            (guild.id, "Presentación de reclutamiento consultada", str(user), str(user.id), "La persona abrió voluntariamente la presentación; no se envió un MD.", stamp()),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


async def publish_divine_release_announcement(bot: discord.Client, force: bool = False) -> tuple[bool, str]:
    """Publica el lanzamiento DIVINE una sola vez en el canal announcements existente."""
    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        return False, "Servidor VBK todavía no disponible."
    key = "release_vbk_divine_system_4_3_published"
    if force:
        await execute(
            "INSERT INTO settings(guild_id,key,value) VALUES(?,?, '') ON CONFLICT(guild_id,key) DO UPDATE SET value=''",
            (guild.id, key),
        )
    existing = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key=?", (guild.id, key))
    if existing and existing.get("value"):
        return True, "El comunicado DIVINE ya estaba publicado."
    channel = next((c for c in guild.text_channels if c.topic and "vbk_key=announcements" in c.topic), None)
    if channel is None:
        channel = next((c for c in guild.text_channels if "announcements" in c.name.casefold() or "anuncios" in c.name.casefold()), None)
    if channel is None:
        return False, "No encontré un canal announcements existente; no creé uno nuevo."
    me = guild.me
    permissions = channel.permissions_for(me) if me else None
    if not permissions or not (permissions.view_channel and permissions.send_messages and permissions.embed_links):
        return False, "DIOS no tiene permisos para publicar el comunicado en announcements."
    embed = discord.Embed(
        title="👑 VBK DIVINE SYSTEM 4.3 · RANKING HUB",
        description=(
            "**THE VBK RENAISSANCE presenta el ranking competitivo global.**\n\n"
            "DIOS mantiene los perfiles DIVINE y el progreso existente, y organiza la competencia en la categoría 🏆・VBK RANKINGS con canales separados para el ranking general, las reglas, los resultados y las novedades.\n\n"
            "**Duelo limpio:** ganador +100 puntos y perdedor −50.\n"
            "**Hacks comprobados:** integrante detectado usando hacks −150 puntos y contrincante +200.\n"
            "El runeo y los hacks están prohibidos. Los casos deben ser revisados y registrados por el staff.\n\n"
            "El rol 👑┃Top 1 sigue automáticamente al primer puesto y la publicación del ranking se actualiza cuando cambian los puntos.\n\n"
            "Los rankings por país podrán incorporarse en una fase posterior dentro de la misma categoría; por ahora, todos los países compiten en una sola tabla global.\n\n"
            "**Fuerza · Lealtad · Victoria**"
        ),
        colour=GOLD,
        timestamp=utcnow(),
    )
    embed.set_footer(text="VBK DIVINE SYSTEM · Más que un bot, un ecosistema")
    poster = ASSET_DIR / "divine_system_poster.jpg"
    if poster.exists():
        await channel.send(embed=embed, file=discord.File(str(poster), filename="divine_system_poster.jpg"))
    else:
        await channel.send(embed=embed)
    await execute(
        "INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value",
        (guild.id, key, stamp()),
    )
    await execute(
        "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
        (guild.id, "Lanzamiento VBK DIVINE SYSTEM 4.3", "DIOS", channel.name, "Comunicado del centro de rankings competitivo publicado una sola vez.", stamp()),
    )
    return True, f"Comunicado DIVINE publicado en #{channel.name}."


async def register_divine_commands(bot: discord.Client) -> None:
    global _RANKING_BOT
    _RANKING_BOT = bot

    async def _sync_divine_ranking_after_ready():
        # VBKBot hereda de discord.Client, no de commands.Bot: Client no
        # implementa add_listener. Esperamos la conexión sin sobrescribir
        # el on_ready principal definido en bot.py.
        try:
            await bot.wait_until_ready()
            for guild in list(bot.guilds):
                try:
                    await _refresh_ranking_board(guild.id)
                except Exception as exc:
                    print(
                        f"VBK ranking: sincronización de inicio pendiente en "
                        f"{guild.id}: {type(exc).__name__}: {exc}"
                    )
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            print(f"VBK ranking: tarea de sincronización inicial falló: {type(exc).__name__}: {exc}")

    if not getattr(bot, "_vbk_ranking_ready_task_started", False):
        bot._vbk_ranking_ready_task_started = True
        bot.loop.create_task(_sync_divine_ranking_after_ready())
    bot.add_view(DivineHomeView())
    bot.add_view(RecruitmentOptInView())

    @bot.tree.command(name="panel_divino", description="Abrí el centro personal de VBK DIVINE SYSTEM")
    @app_commands.guild_only()
    async def panel_divino(interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Usá este panel dentro del servidor VBK.", ephemeral=True)
            return
        embed = discord.Embed(
            title="👑 VBK DIVINE SYSTEM",
            description=("**THE VBK RENAISSANCE**\n\n"
                         "Tu espacio de progreso, comunidad y competencia. Consultá tu perfil, revisá misiones y descubrí quiénes lideran la clasificación.\n\n"
                         "✦ **DIOS CORE** · Inteligencia y asistencia\n"
                         "⚜️ **VBK ECOSYSTEM** · Perfiles, XP e insignias\n"
                         "⚔️ **VBK COMPETITIVE** · Resultados registrados\n"
                         "🏛️ **COMMAND CENTER** · Administración\n"
                         "📩 **RECRUITMENT** · Invitaciones solicitadas"),
            colour=PURPLE,
        )
        embed.set_footer(text="Fuerza · Lealtad · Victoria")
        banner = ASSET_DIR / "divine_banner.jpg"
        files = []
        if banner.exists():
            files.append(discord.File(str(banner), filename="divine_banner.jpg"))
            embed.set_image(url="attachment://divine_banner.jpg")
        await interaction.response.send_message(embed=embed, view=DivineHomeView(), files=files or None, ephemeral=True)

    @bot.tree.command(name="perfil_divino", description="Consultá el perfil y progreso de un integrante")
    @app_commands.guild_only()
    async def perfil_divino(interaction: discord.Interaction, miembro: Optional[discord.Member] = None):
        if not interaction.guild:
            await interaction.response.send_message("Usá este comando dentro de VBK.", ephemeral=True)
            return
        target = miembro or interaction.user
        if target.id != interaction.user.id and not _staff_can_manage(interaction.user, interaction.guild):
            await interaction.response.send_message("Solo podés consultar tu propio perfil.", ephemeral=True)
            return
        profile = await get_profile_data(interaction.guild.id, target.id)
        await interaction.response.send_message(embed=make_profile_embed(target, profile), ephemeral=True)

    @bot.tree.command(name="misiones_divinas", description="Consultá tus misiones diarias y recompensas XP")
    @app_commands.guild_only()
    async def misiones_divinas(interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Usá este comando dentro de VBK.", ephemeral=True)
            return
        await interaction.response.send_message(embed=await make_missions_embed(interaction.guild.id, interaction.user.id), ephemeral=True)

    @bot.tree.command(name="ranking_divino", description="Muestra el ranking competitivo global de VBK")
    @app_commands.guild_only()
    async def ranking_divino(interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Usá este comando dentro de VBK.", ephemeral=True)
            return
        await interaction.response.send_message(embed=await make_ranking_embed(interaction.guild.id))

    @bot.tree.command(name="reparar_ranking", description="Reconcilia el Top 1, el panel y los registros pendientes")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def reparar_ranking(interaction: discord.Interaction):
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild):
            await interaction.response.send_message("Comando reservado al staff con permiso Administrar servidor.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)

        # The board refresher also reconciles Top 1; do it once per repair run.
        panel_ok = await _refresh_ranking_board(guild.id, sync_role=True)
        await _flush_ranking_outbox(guild.id)
        pending_row = await fetchone(
            "SELECT COUNT(*) AS total FROM divine_rank_event_outbox WHERE guild_id=? AND delivered_at IS NULL",
            (guild.id,),
        ) or {}
        rank_snapshot = await _read_competitive_snapshot(guild.id)
        leader = next((row for row in rank_snapshot if int(row.get("rank_points", 0) or 0) > 0), None)
        pending = int(pending_row.get("total", 0) or 0)
        role = discord.utils.get(guild.roles, name=TOP_ONE_ROLE_NAME)
        role_status = "⚠️ Rol Top 1 no confirmado"
        leader_text = "Sin líder con puntos positivos; el rol Top 1 debe quedar libre."
        if leader:
            leader_id = int(leader["user_id"])
            leader_text = f"<@{leader_id}> · **{int(leader['rank_points']):,} PTS**"
            if role:
                try:
                    leader_member = await guild.fetch_member(leader_id)
                    if role in leader_member.roles:
                        role_status = "✅ Top 1 confirmado en Discord"
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    role_status = "⚠️ No se pudo verificar el rol del líder"
        elif role:
            holders = []
            for member in role.members:
                try:
                    fresh = await guild.fetch_member(member.id)
                    if role in fresh.roles:
                        holders.append(fresh.id)
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    continue
            role_status = "✅ Sin líder; ningún titular activo" if not holders else f"⚠️ Hay {len(holders)} titular(es) sin líder"

        panel_status = "✅ Panel general actualizado" if panel_ok else "⚠️ Panel general NO confirmado; revisar permisos/canal y logs de Railway"
        log_status = "✅ Registro al día" if pending == 0 else f"⚠️ {pending} evento(s) siguen pendientes en registro-competitivo"
        await interaction.followup.send(
            f"**Diagnóstico del ranking**\n{panel_status}\n{role_status}\n{log_status}\n**Líder:** {leader_text}",
            ephemeral=True,
        )

    @bot.tree.command(name="recrear_ranking_general", description="Reconstruye y publica de nuevo solo el ranking general VBK")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def recrear_ranking_general(interaction: discord.Interaction):
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild):
            await interaction.response.send_message(
                "Comando reservado al staff con permiso Administrar servidor.", ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            bot_member = guild.me or guild.get_member(bot.user.id if bot.user else 0)
            if bot_member is None:
                await interaction.followup.send(
                    "⚠️ DIOS todavía no pudo identificar su miembro dentro del servidor.", ephemeral=True
                )
                return
            if not bot_member.guild_permissions.manage_channels:
                await interaction.followup.send(
                    "⚠️ DIOS necesita el permiso **Administrar canales** para reconstruir el panel general.",
                    ephemeral=True,
                )
                return

            # Recover the existing rankings category. This command is scoped to
            # the global board and never rebuilds rules, logs, news, or country boards.
            hub = await fetchone(
                "SELECT category_id FROM divine_ranking_hub WHERE guild_id=?", (guild.id,)
            )
            category = guild.get_channel(int(hub["category_id"])) if hub and hub.get("category_id") else None
            if not isinstance(category, discord.CategoryChannel):
                category = discord.utils.get(guild.categories, name=RANKING_CATEGORY_NAME)

            if category is None:
                category_overwrites = {
                    guild.default_role: discord.PermissionOverwrite(
                        view_channel=True, send_messages=False, add_reactions=False
                    ),
                    bot_member: discord.PermissionOverwrite(
                        view_channel=True, send_messages=True, embed_links=True,
                        manage_messages=True, read_message_history=True
                    ),
                }
                category = await guild.create_category(
                    RANKING_CATEGORY_NAME,
                    overwrites=category_overwrites,
                    reason="VBK DIVINE SYSTEM: reconstruir únicamente el ranking general",
                )

            board_config = await fetchone(
                "SELECT channel_id,message_id FROM divine_ranking_boards "
                "WHERE guild_id=? AND scope_key='global'",
                (guild.id,),
            )
            global_channel = await _ensure_ranking_text_channel(
                guild,
                category,
                "global",
                preferred_channel_id=(
                    int(board_config["channel_id"])
                    if board_config and board_config.get("channel_id") else None
                ),
            )
            me_perms = global_channel.permissions_for(bot_member)
            if not (me_perms.view_channel and me_perms.send_messages and me_perms.embed_links):
                await interaction.followup.send(
                    "⚠️ DIOS no tiene permisos suficientes en el canal general. Activá **Ver canal**, "
                    "**Enviar mensajes** e **Insertar enlaces**.",
                    ephemeral=True,
                )
                return

            # Prefer editing the previous board message. If it was deleted,
            # publish one replacement and persist its ID for future XP changes.
            ranking_embed = await make_ranking_embed(guild.id)
            old_message_id = (
                int(board_config["message_id"])
                if board_config and board_config.get("message_id") else None
            )
            ranking_message = await _ensure_hub_post(global_channel, ranking_embed, old_message_id)
            await execute(
                "INSERT INTO divine_ranking_boards(guild_id,scope_key,channel_id,message_id,updated_at) "
                "VALUES(?,?,?,?,?) ON CONFLICT(guild_id,scope_key) DO UPDATE SET "
                "channel_id=excluded.channel_id,message_id=excluded.message_id,updated_at=excluded.updated_at",
                (guild.id, "global", global_channel.id, ranking_message.id, stamp()),
            )

            role_ok = await _sync_top_one_role(guild, create_role=True)
            await _flush_ranking_outbox(guild.id)
            count_row = await fetchone(
                "SELECT COUNT(*) AS total FROM divine_profiles WHERE guild_id=? AND rank_points>=0",
                (guild.id,),
            ) or {}
            await interaction.followup.send(
                "✅ **RANKING GENERAL RECONSTRUIDO**\n"
                f"🏆 **Canal:** {global_channel.mention}\n"
                f"👥 **Integrantes incluidos:** {int(count_row.get('total', 0) or 0):,}\n"
                "🔄 **Actualización automática:** activa al sumar/restar puntos y registrar duelos.\n"
                f"👑 **Rol Top 1:** {'sincronizado' if role_ok else 'requiere revisar permisos o jerarquía'}\n"
                "Se reconstruyó únicamente el panel general; los demás canales de rankings no se modificaron. "
                "Los puntos y el historial se conservaron.",
                ephemeral=True,
            )
        except (discord.Forbidden, discord.HTTPException) as exc:
            print(f"VBK ranking: no se pudo recrear el panel general: {type(exc).__name__}: {exc}")
            await interaction.followup.send(
                f"⚠️ Discord rechazó una operación del ranking (`{type(exc).__name__}`). "
                "Revisá los permisos de DIOS y volvé a ejecutar el comando.",
                ephemeral=True,
            )
        except Exception as exc:
            print(f"VBK ranking: error al recrear el panel general: {type(exc).__name__}: {exc}")
            await interaction.followup.send(
                f"⚠️ No se pudo reconstruir el ranking (`{type(exc).__name__}`). "
                "Los puntos existentes no se borraron.",
                ephemeral=True,
            )

    @bot.tree.command(name="crear_ranking_general", description="Crea la categoría y todos los canales del ranking VBK")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def crear_ranking_general(interaction: discord.Interaction):
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild):
            await interaction.response.send_message("Comando reservado al staff con permiso Administrar servidor.", ephemeral=True)
            return
        bot_member = guild.me
        if bot_member is None or not (
            bot_member.guild_permissions.manage_channels
            and bot_member.guild_permissions.manage_roles
            and bot_member.guild_permissions.send_messages
            and bot_member.guild_permissions.embed_links
        ):
            await interaction.response.send_message(
                "DIOS necesita **Administrar canales**, **Administrar roles**, **Enviar mensajes**, "
                "**Insertar enlaces** para configurar toda la categoría.",
                ephemeral=True,
            )
            return
        await interaction.response.defer(ephemeral=True, thinking=True)

        hub = await fetchone("SELECT * FROM divine_ranking_hub WHERE guild_id=?", (guild.id,))
        category = guild.get_channel(int(hub["category_id"])) if hub else None
        if not isinstance(category, discord.CategoryChannel):
            category = discord.utils.get(guild.categories, name=RANKING_CATEGORY_NAME)

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=False, add_reactions=False,
            ),
            bot_member: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, embed_links=True,
                manage_messages=True, read_message_history=True,
            ),
        }
        if category is None:
            category = await guild.create_category(
                RANKING_CATEGORY_NAME,
                overwrites=overwrites,
                reason="VBK DIVINE SYSTEM: categoría central de rankings",
            )
        else:
            if category.name != RANKING_CATEGORY_NAME:
                await category.edit(name=RANKING_CATEGORY_NAME, reason="VBK DIVINE SYSTEM: normalizar categoría de rankings")
            await category.edit(overwrites=overwrites, reason="VBK DIVINE SYSTEM: permisos de lectura para rankings")

        global_config = await fetchone(
            "SELECT channel_id,message_id FROM divine_ranking_boards WHERE guild_id=? AND scope_key='global'",
            (guild.id,),
        )
        global_channel = await _ensure_ranking_text_channel(
            guild, category, "global",
            preferred_channel_id=int(global_config["channel_id"]) if global_config else None,
        )
        rules_channel = await _ensure_ranking_text_channel(guild, category, "rules")
        log_channel = await _ensure_ranking_text_channel(guild, category, "log")
        news_channel = await _ensure_ranking_text_channel(guild, category, "news")

        await _get_or_create_top_one_role(guild)

        ranking_embed = await make_ranking_embed(guild.id)
        ranking_message = await _ensure_hub_post(
            global_channel,
            ranking_embed,
            int(global_config["message_id"]) if global_config and global_config.get("message_id") else None,
        )
        await execute(
            "INSERT INTO divine_ranking_boards(guild_id,scope_key,channel_id,message_id,updated_at) VALUES(?,?,?,?,?) "
            "ON CONFLICT(guild_id,scope_key) DO UPDATE SET channel_id=excluded.channel_id,message_id=excluded.message_id,updated_at=excluded.updated_at",
            (guild.id, "global", global_channel.id, ranking_message.id, stamp()),
        )

        rules_embed = make_ranking_rules_embed()
        rules_message = await _ensure_hub_post(
            rules_channel,
            rules_embed,
            int(hub["rules_message_id"]) if hub and hub.get("rules_message_id") else None,
        )
        news_embed = discord.Embed(
            title="🏛️ CENTRO COMPETITIVO VBK",
            description=(
                "La categoría oficial de rankings ya está organizada. Toda la clasificación global, "
                "el reglamento y los resultados validados se centralizan aquí.\n\n"
                f"🏆 **Ranking general:** {global_channel.mention}\n"
                f"📜 **Reglamento:** {rules_channel.mention}\n"
                f"⚔️ **Registro competitivo:** {log_channel.mention}\n"
                f"📢 **Novedades:** {news_channel.mention}\n\n"
                "Los futuros rankings por país se incorporarán a esta misma categoría, sin mezclarse con el ranking general."
            ),
            colour=PURPLE,
        )
        news_embed.set_footer(text="THE VBK RENAISSANCE · Fuerza · Lealtad · Victoria")
        news_message = await _ensure_hub_post(
            news_channel,
            news_embed,
            int(hub["news_message_id"]) if hub and hub.get("news_message_id") else None,
        )

        await execute(
            "INSERT INTO divine_ranking_hub(guild_id,category_id,rules_channel_id,rules_message_id,log_channel_id,news_channel_id,news_message_id,updated_at) "
            "VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(guild_id) DO UPDATE SET "
            "category_id=excluded.category_id,rules_channel_id=excluded.rules_channel_id,rules_message_id=excluded.rules_message_id,"
            "log_channel_id=excluded.log_channel_id,news_channel_id=excluded.news_channel_id,news_message_id=excluded.news_message_id,updated_at=excluded.updated_at",
            (guild.id, category.id, rules_channel.id, rules_message.id, log_channel.id, news_channel.id, news_message.id, stamp()),
        )
        await _sync_top_one_role(guild, create_role=True)
        await _flush_ranking_outbox(guild.id)
        await interaction.followup.send(
            f"✅ **Centro de rankings creado y conectado.**\n"
            f"**Categoría:** {category.name}\n"
            f"🏆 General: {global_channel.mention}\n"
            f"📜 Reglas: {rules_channel.mention}\n"
            f"⚔️ Registro: {log_channel.mention}\n"
            f"📢 Novedades: {news_channel.mention}\n\n"
            "La configuración es reutilizable: volver a ejecutar este comando actualiza los paneles y recupera los canales existentes, "
            "sin crear duplicados. Los rankings por país podrán añadirse después a esta categoría.",
            ephemeral=True,
        )

    @bot.tree.command(name="rank_general", description="Dar o quitar puntos a un integrante del ranking general")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.choices(operacion=[
        app_commands.Choice(name="Dar", value="dar"),
        app_commands.Choice(name="Menos", value="menos"),
    ])
    @app_commands.describe(
        miembro="Integrante al que se le modificarán los puntos",
        operacion="Elegí dar o menos",
        cantidad="Cantidad de puntos (1 a 5000)",
        motivo="Motivo opcional que quedará guardado en el historial",
    )
    async def rank_general(
        interaction: discord.Interaction,
        miembro: discord.Member,
        operacion: app_commands.Choice[str],
        cantidad: app_commands.Range[int, 1, 5000],
        motivo: app_commands.Range[str, 4, 250] = None,
    ):
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild):
            await interaction.response.send_message("Comando reservado al staff con permiso Administrar servidor.", ephemeral=True)
            return
        if miembro.bot:
            await interaction.response.send_message("El ranking competitivo está reservado a integrantes humanos.", ephemeral=True)
            return
        clean_reason = str(motivo).strip() if motivo else f"Ajuste manual mediante /rank_general ({operacion.value})"
        delta = int(cantidad) if operacion.value == "dar" else -int(cantidad)
        await interaction.response.defer(ephemeral=True, thinking=True)
        before, after, applied_delta = await _apply_rank_change(
            guild.id, miembro.id, delta, clean_reason,
            actor_id=interaction.user.id, source="ajuste_staff", refresh=True,
        )
        # Final authoritative render after the committed transaction. This also
        # recovers a deleted/stale board message by creating a fresh publication.
        panel_ok = await _refresh_ranking_board(guild.id)
        latest_rows = await _read_competitive_snapshot(guild.id)
        latest = next((row for row in latest_rows if int(row["user_id"]) == int(miembro.id)), None) or {"rank_points": after}
        confirmed_points = max(0, int(latest.get("rank_points", after) or 0))
        await execute(
            "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
            (guild.id, "Ajuste manual de puntos de ranking", interaction.user.mention, miembro.mention,
             f"Solicitado: {delta:+d} PTS · Aplicado: {applied_delta:+d} PTS · Total en operación: {before} → {after} · Saldo confirmado: {confirmed_points} · Motivo: {clean_reason[:350]}", stamp()),
        )
        action_word = "sumaron" if operacion.value == "dar" else "restaron"
        panel_status = (
            "✅ El ranking general ya muestra el saldo actualizado."
            if panel_ok else
            "⚠️ Los puntos quedaron guardados, pero el panel no pudo editarse. Revisá permisos del canal y ejecutá /reparar_ranking."
        )
        await interaction.followup.send(
            f"✅ A {miembro.mention} se le {action_word} **{abs(applied_delta):,} puntos**.\n"
            f"**ID de Discord del objetivo:** `{miembro.id}`\n"
            f"**Antes:** {before:,} PTS · **Ahora:** {confirmed_points:,} PTS\n"
            f"**Cambio de esta operación:** {applied_delta:+,} PTS\n"
            f"{panel_status}\n"
            f"**Motivo:** {discord.utils.escape_markdown(clean_reason)}",
            ephemeral=True,
        )

    @bot.tree.command(name="actualizar_rank", description="(Compatibilidad) Suma o resta puntos competitivos a un integrante")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.choices(operacion=[
        app_commands.Choice(name="Sumar puntos", value="sumar"),
        app_commands.Choice(name="Restar puntos", value="restar"),
    ])
    async def actualizar_rank(
        interaction: discord.Interaction,
        miembro: discord.Member,
        operacion: app_commands.Choice[str],
        cantidad: app_commands.Range[int, 1, 5000],
        motivo: app_commands.Range[str, 4, 250],
    ):
        # Mantiene el comando anterior para servidores que ya lo utilizaban.
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild):
            await interaction.response.send_message("Comando reservado al staff con permiso Administrar servidor.", ephemeral=True)
            return
        if miembro.bot:
            await interaction.response.send_message("El ranking competitivo está reservado a integrantes humanos.", ephemeral=True)
            return
        clean_reason = str(motivo).strip()
        delta = int(cantidad) if operacion.value == "sumar" else -int(cantidad)
        await interaction.response.defer(ephemeral=True, thinking=True)
        before, after, applied_delta = await _apply_rank_change(
            guild.id, miembro.id, delta, clean_reason,
            actor_id=interaction.user.id, source="ajuste_staff", refresh=True,
        )
        await execute(
            "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
            (guild.id, "Ajuste manual de puntos de ranking", interaction.user.mention, miembro.mention,
             f"Solicitado: {delta:+d} PTS · Aplicado: {applied_delta:+d} PTS · Total: {before} → {after} · Motivo: {clean_reason[:350]}", stamp()),
        )
        # Explicit second synchronization for the legacy command. The helper already
        # attempts a refresh, but this command historically hid a failed board edit.
        # Re-read committed points and report the actual publication status to staff.
        panel_ok = False
        panel_error = None
        try:
            await _flush_ranking_outbox(guild.id)
            panel_ok = await _refresh_ranking_board(guild.id)
        except Exception as exc:
            panel_error = f"{type(exc).__name__}: {exc}"
            print(f"VBK ranking: refresh explícito de /actualizar_rank falló: {panel_error}")
        latest_rows = await _read_competitive_snapshot(guild.id)
        latest = next((row for row in latest_rows if int(row["user_id"]) == int(miembro.id)), None) or {"rank_points": after}
        confirmed = max(0, int(latest.get("rank_points", after) or 0))
        if panel_ok:
            panel_status = "✅ El panel público fue actualizado y confirmado."
        else:
            panel_status = (
                "⚠️ Los puntos sí quedaron guardados, pero el panel público no pudo confirmarse. "
                "Revisá que DIOS tenga Ver canal, Enviar mensajes e Insertar enlaces "
                "en #🏆・ranking-general; después ejecutá /reparar_ranking."
            )
            if panel_error:
                panel_status += f"\nDiagnóstico: `{panel_error[:180]}`"
        await interaction.followup.send(
            f"✅ Ajuste aplicado a {miembro.mention}: **{applied_delta:+,} puntos**. "
            f"**ID de Discord del objetivo:** `{miembro.id}`\n"
            f"Saldo confirmado en la base: **{confirmed:,} PTS**.\n{panel_status}",
            ephemeral=True,
        )

    @bot.tree.command(name="registrar_duelo", description="Registra un duelo y aplica los puntos del resultado")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    @app_commands.choices(resultado=[
        app_commands.Choice(name="Duelo limpio", value="limpio"),
        app_commands.Choice(name="Hacks comprobados", value="hacks"),
    ])
    @app_commands.describe(
        ganador="En hacks: integrante detectado usando hacks; en duelo limpio: ganador",
        perdedor="En hacks: contrincante; en duelo limpio: perdedor",
        resultado="Tipo de resultado según las reglas competitivas",
        observacion="Nota o evidencia resumida del staff",
    )
    async def registrar_duelo(
        interaction: discord.Interaction,
        ganador: discord.Member,
        perdedor: discord.Member,
        resultado: app_commands.Choice[str],
        observacion: app_commands.Range[str, 4, 250],
    ):
        guild = interaction.guild
        if not guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild):
            await interaction.response.send_message("Comando reservado al staff con permiso Administrar servidor.", ephemeral=True)
            return
        if ganador.id == perdedor.id or ganador.bot or perdedor.bot:
            await interaction.response.send_message("Elegí dos integrantes humanos diferentes.", ephemeral=True)
            return
        hacks = resultado.value == "hacks"
        winner_delta, loser_delta = competitive_xp_delta(hacks)
        await interaction.response.defer(ephemeral=True, thinking=True)
        # La ID de la interacción es estable para los reintentos de la misma acción.
        match_id = int(interaction.id)
        recorded = await record_competitive_result(
            guild.id, match_id, ganador.id, perdedor.id, ganador.id,
            hacks_detected=hacks, actor_id=interaction.user.id, reason=str(observacion).strip(),
        )
        if not recorded:
            await interaction.followup.send("Ese resultado ya fue registrado o no pudo validarse.", ephemeral=True)
            return
        await execute(
            "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
            (guild.id, "Duelo competitivo registrado", interaction.user.mention, f"{ganador.mention} vs {perdedor.mention}",
             f"Resultado: {'hacks comprobados' if hacks else 'limpio'} · {'Infractor' if hacks else 'Ganador'} {winner_delta:+d} PTS · {'Contrincante' if hacks else 'Perdedor'} {loser_delta:+d} PTS · {str(observacion)[:350]}", stamp()),
        )
        match_log = discord.Embed(
            title="⚔️ RESULTADO COMPETITIVO VALIDADO",
            description=(
                f"**{'Integrante detectado usando hacks' if hacks else 'Ganador'}:** {ganador.mention} ({winner_delta:+d} PTS)\n"
                f"**{'Contrincante' if hacks else 'Perdedor'}:** {perdedor.mention} ({loser_delta:+d} PTS)\n"
                f"**Resultado:** {'Hacks comprobados' if hacks else 'Duelo limpio'}\n"
                f"**Validado por:** {interaction.user.mention}\n"
                f"**Observación:** {discord.utils.escape_markdown(str(observacion).strip())}"
            ),
            colour=PURPLE if hacks else GOLD,
            timestamp=utcnow(),
        )
        await _post_ranking_event(guild.id, match_log)
        await interaction.followup.send(
            f"🏆 **Resultado registrado**\n{'Infractor sancionado' if hacks else 'Ganador'}: {ganador.mention} (**{winner_delta:+d} PTS**)\n"
            f"{'Contrincante' if hacks else 'Perdedor'}: {perdedor.mention} (**{loser_delta:+d} PTS**)\n"
            f"Tipo: **{'Hacks comprobados' if hacks else 'Duelo limpio'}**\n"
            "El ranking global y el rol Top 1 ya se actualizaron.",
            ephemeral=True,
        )

    @bot.tree.command(name="mi_posicion", description="Consultá tu posición o la de un integrante del ranking global")
    @app_commands.guild_only()
    @app_commands.describe(miembro="Opcional: integrante que querés consultar (solo staff puede consultar a otros)")
    async def mi_posicion(interaction: discord.Interaction, miembro: Optional[discord.Member] = None):
        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("Usá este comando dentro de VBK.", ephemeral=True)
            return

        target = miembro or interaction.user
        is_self = int(target.id) == int(interaction.user.id)
        if not is_self and (
            not isinstance(interaction.user, discord.Member)
            or not _staff_can_manage(interaction.user, guild)
        ):
            await interaction.response.send_message(
                "Solo el staff puede consultar la posición de otro integrante. Para ver tu propio puesto, usá `/mi_posicion` sin mencionar a nadie.",
                ephemeral=True,
            )
            return

        # Consult exactly the same ordered DB snapshot used by the public board.
        await ensure_profile(guild.id, target.id)
        snapshot = await _read_competitive_snapshot(guild.id)
        profile = next((row for row in snapshot if int(row["user_id"]) == int(target.id)), None)
        if profile is None:
            # The row may have been inserted between ensure_profile and the snapshot.
            await ensure_profile(guild.id, target.id)
            snapshot = await _read_competitive_snapshot(guild.id)
            profile = next((row for row in snapshot if int(row["user_id"]) == int(target.id)), None)
        profile = profile or {"rank_points": 0, "level": 1, "wins": 0, "losses": 0}
        points = max(0, int(profile.get("rank_points", 0) or 0))
        wins = max(0, int(profile.get("wins", 0) or 0))
        losses = max(0, int(profile.get("losses", 0) or 0))
        rank = next((index for index, row in enumerate(snapshot, 1) if int(row["user_id"]) == int(target.id)), 1)
        print(
            f"VBK RANK READ: guild={guild.id} user={target.id} points={points} "
            f"position={rank} db={DB_PATH}"
        )
        heading = "👑 TU POSICIÓN · VBK GLOBAL" if is_self else "🔎 POSICIÓN DEL INTEGRANTE · VBK GLOBAL"
        description = (
            f"**Cuenta consultada:** {target.mention}\n"
            f"**ID de Discord:** `{target.id}`\n"
            f"**Servidor:** `{guild.id}`\n"
            f"**Puesto:** #{rank}\n"
            f"**Puntos competitivos:** {points:,} PTS\n"
            f"**Nivel DIVINE:** {max(1, int(profile.get('level', 1) or 1))}\n"
            f"**Victorias:** {wins} · **Derrotas:** {losses}"
        )
        embed = discord.Embed(title=heading, description=description, colour=GOLD)
        embed.set_thumbnail(url=target.display_avatar.url)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @bot.tree.command(name="historial_rank", description="Consultá los últimos movimientos de puntos competitivos")
    @app_commands.guild_only()
    async def historial_rank(interaction: discord.Interaction, miembro: Optional[discord.Member] = None):
        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("Usá este comando dentro de VBK.", ephemeral=True)
            return
        target = miembro or interaction.user
        if target.id != interaction.user.id and (not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, guild)):
            await interaction.response.send_message("Solo podés consultar tu propio historial.", ephemeral=True)
            return
        rows = await fetchall(
            "SELECT delta,points_before,points_after,reason,source,created_at FROM divine_rank_transactions "
            "WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 10",
            (guild.id, target.id),
        )
        lines = [
            f"`{row['created_at'][:16].replace('T',' ')}` · **{int(row['delta']):+d} PTS** · "
            f"{int(row['points_before']):,} → {int(row['points_after']):,} PTS\n_{discord.utils.escape_markdown(str(row['reason']))[:140]}_"
            for row in rows
        ]
        embed = discord.Embed(
            title=f"📜 HISTORIAL DE PUNTOS · {discord.utils.escape_markdown(target.display_name)}",
            description="\n\n".join(lines) if lines else "Todavía no hay movimientos registrados.",
            colour=LILAC,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @bot.tree.command(name="registrar_aporte", description="Registra una contribución verificable de un integrante (staff)")
    @app_commands.guild_only()
    @app_commands.describe(
        miembro="Integrante que realizó el aporte",
        titulo="Nombre breve del aporte o tarea realizada",
        descripcion="Aporte público y verificable; no incluyas información privada",
    )
    async def registrar_aporte(
        interaction: discord.Interaction,
        miembro: discord.Member,
        titulo: app_commands.Range[str, 3, 100],
        descripcion: app_commands.Range[str, 8, 800],
    ):
        if not interaction.guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, interaction.guild):
            await interaction.response.send_message(
                "Comando reservado al staff con permiso **Administrar servidor** o **Administrador**.", ephemeral=True
            )
            return
        if miembro.bot:
            await interaction.response.send_message("Los aportes de este registro corresponden a integrantes humanos del clan.", ephemeral=True)
            return
        clean_title = discord.utils.escape_markdown(str(titulo).strip())[:100]
        clean_description = str(descripcion).strip()[:800]
        if len(clean_title) < 3 or len(clean_description) < 8:
            await interaction.response.send_message("Agregá un título y una descripción verificable un poco más completos.", ephemeral=True)
            return
        contribution_id = await execute(
            "INSERT INTO divine_member_contributions(guild_id,user_id,recorded_by,title,description,created_at) VALUES(?,?,?,?,?,?)",
            (interaction.guild.id, miembro.id, interaction.user.id, clean_title, clean_description, stamp()),
        )
        await execute(
            "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
            (interaction.guild.id, "Aporte VBK registrado", interaction.user.mention, miembro.mention,
             f"Aporte #{contribution_id}: {clean_title} · {clean_description[:450]}", stamp()),
        )
        await interaction.response.send_message(
            f"✅ Aporte **#{contribution_id}** registrado para {miembro.mention}. DIOS podrá incluirlo en su ficha cuando alguien lo mencione con @.",
            ephemeral=True,
        )

    @bot.tree.command(name="recompensar_vbk", description="Otorga XP por una contribución destacada (staff)")
    @app_commands.guild_only()
    @app_commands.describe(miembro="Integrante a recompensar", cantidad="Entre 1 y 250 XP", motivo="Motivo verificable de la recompensa")
    async def recompensar_vbk(interaction: discord.Interaction, miembro: discord.Member, cantidad: app_commands.Range[int, 1, 250], motivo: str):
        if not interaction.guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, interaction.guild):
            await interaction.response.send_message("Comando reservado a administradores con permiso Administrar servidor.", ephemeral=True)
            return
        xp, level = await _award_xp(interaction.guild.id, miembro.id, cantidad, f"staff:{interaction.user.id}:{motivo[:80]}")
        await execute(
            "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
            (interaction.guild.id, "XP otorgada", str(interaction.user), str(miembro), f"+{cantidad} XP · {motivo[:500]}", stamp()),
        )
        await interaction.response.send_message(f"✨ Se otorgaron **{cantidad} XP** a {miembro.mention}. Total: **{xp:,} XP**, nivel **{level}**.", ephemeral=True)

    @bot.tree.command(name="publicar_reclutamiento_vbk", description="Publica el panel de presentación y solicitud voluntaria de invitación")
    @app_commands.guild_only()
    @app_commands.describe(enlace="Invitación válida de Discord del servidor VBK")
    async def publicar_reclutamiento_vbk(interaction: discord.Interaction, enlace: str):
        if not interaction.guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, interaction.guild):
            await interaction.response.send_message("Comando reservado a administradores con permiso Administrar servidor.", ephemeral=True)
            return
        invite = enlace.strip()
        if not re.match(r"^https://(discord\.gg/[A-Za-z0-9-]+|discord\.com/invite/[A-Za-z0-9-]+)$", invite):
            await interaction.response.send_message("El enlace debe ser una invitación HTTPS válida de Discord, sin texto adicional.", ephemeral=True)
            return
        await execute(
            "INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value",
            (interaction.guild.id, "divine_invite_url", invite),
        )
        embed = discord.Embed(
            title="⚜️ DESCUBRÍ THE VBK RENAISSANCE",
            description=(
                "¿Te gustan los juegos de combate, los desafíos y las comunidades competitivas?\n\n"
                "Nuestro punto de partida es **Ultimate Playgrounds**, una experiencia de combate estilo Battlegrounds en Roblox. Organizamos entrenamientos, enfrentamientos, actividades y torneos.\n\n"
                "Nuestra visión es crecer hacia otras experiencias de Roblox y distintos videojuegos. Queremos construir una comunidad activa, respetuosa y abierta a nuevos desafíos.\n\n"
                "**¿Querés ver la presentación y el enlace oficial?** Tocá el botón y DIOS te mostrará la información en una respuesta privada dentro de Discord."
            ), colour=PURPLE,
        )
        embed.add_field(name="🏛️ THE VBK RENAISSANCE", value="**Fuerza · Lealtad · Victoria**", inline=False)
        embed.set_footer(text="VBK DIVINE SYSTEM · Reclutamiento voluntario")
        poster = ASSET_DIR / "recruitment_poster.jpg"
        files = []
        if poster.exists():
            files.append(discord.File(str(poster), filename="recruitment_poster.jpg"))
            embed.set_image(url="attachment://recruitment_poster.jpg")
        if interaction.channel is None:
            await interaction.response.send_message("No pude identificar el canal donde publicar el panel.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            await interaction.channel.send(embed=embed, view=RecruitmentOptInView(), files=files or None)
        except discord.Forbidden:
            await interaction.followup.send("Discord rechazó el envío. Revisá que DIOS pueda enviar mensajes y adjuntar archivos en este canal.", ephemeral=True)
            return
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo publicar el panel: `{type(exc).__name__}`. Revisá los permisos y volvé a intentar.", ephemeral=True)
            return
        await interaction.followup.send("✅ Panel de reclutamiento publicado. Cada persona puede abrir la presentación de forma voluntaria.", ephemeral=True)

    @bot.tree.command(name="divine_estado", description="Muestra estadísticas operativas de VBK DIVINE SYSTEM")
    @app_commands.guild_only()
    async def divine_estado(interaction: discord.Interaction):
        if not interaction.guild or not isinstance(interaction.user, discord.Member) or not _staff_can_manage(interaction.user, interaction.guild):
            await interaction.response.send_message("Comando reservado al staff administrativo.", ephemeral=True)
            return
        counts = {}
        for label, sql in {
            "Perfiles activos": "SELECT COUNT(*) AS n FROM divine_profiles WHERE guild_id=?",
            "Insignias entregadas": "SELECT COUNT(*) AS n FROM divine_user_badges WHERE guild_id=?",
            "Invitaciones solicitadas": "SELECT COUNT(*) AS n FROM divine_recruitment_requests WHERE guild_id=?",
            "Resultados recompensados": "SELECT COUNT(*) AS n FROM divine_competitive_awards WHERE guild_id=?",
            "Aportes documentados": "SELECT COUNT(*) AS n FROM divine_member_contributions WHERE guild_id=?",
        }.items():
            row = await fetchone(sql, (interaction.guild.id,)) or {}
            counts[label] = int(row.get("n", 0))
        body = "\n".join(f"**{label}:** {value:,}" for label, value in counts.items())
        embed = discord.Embed(title="🏛️ VBK DIVINE SYSTEM · ESTADO", description=body, colour=GOLD)
        embed.set_footer(text="Datos persistentes · SQLite / Railway Volume")
        await interaction.response.send_message(embed=embed, ephemeral=True)
