"""VBK DIVINE SYSTEM — progression, missions, achievements and opt-in recruitment.

This module is an additive layer for DIOS 3.1. It owns only its own tables and
never replaces existing DIOS tables or the persistent SQLite database.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

import discord
from discord import app_commands

from storage import execute, fetchall, fetchone

GUILD_ID = 1581203480410849302
PURPLE = 0x7B45B8
LILAC = 0xC7A4E8
GOLD = 0xE8C879
DARK = 0x21182B
_XP_READY_AT: dict[tuple[int, int], float] = {}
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
            xp INTEGER NOT NULL DEFAULT 0, level INTEGER NOT NULL DEFAULT 1,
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
            winner_id INTEGER NOT NULL, loser_id INTEGER NOT NULL, awarded_at TEXT NOT NULL
        )""",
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


async def ensure_profile(guild_id: int, user_id: int) -> dict:
    now = stamp()
    await execute(
        "INSERT OR IGNORE INTO divine_profiles(guild_id,user_id,xp,level,created_at,updated_at) VALUES(?,?,0,1,?,?)",
        (guild_id, user_id, now, now),
    )
    return await fetchone("SELECT * FROM divine_profiles WHERE guild_id=? AND user_id=?", (guild_id, user_id)) or {}


async def _award_xp(guild_id: int, user_id: int, amount: int, reason: str) -> tuple[int, int]:
    amount = max(0, min(500, int(amount)))
    if amount <= 0:
        profile = await ensure_profile(guild_id, user_id)
        return int(profile.get("xp", 0)), int(profile.get("level", 1))
    profile = await ensure_profile(guild_id, user_id)
    old_level = int(profile.get("level", 1))
    new_xp = int(profile.get("xp", 0)) + amount
    new_level = level_for_xp(new_xp)
    await execute(
        "UPDATE divine_profiles SET xp=?,level=?,updated_at=? WHERE guild_id=? AND user_id=?",
        (new_xp, new_level, stamp(), guild_id, user_id),
    )
    await _grant_earned_badges(guild_id, user_id)
    print(f"VBK DIVINE XP: guild={guild_id} user={user_id} +{amount} reason={reason[:80]}")
    return new_xp, new_level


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
    """Award modest, cooldown-limited XP for normal community participation."""
    if not message.guild or message.author.bot or not isinstance(message.author, discord.Member):
        return
    content = message.content.strip()
    if not content or len(content) < 2:
        return
    key = (message.guild.id, message.author.id)
    monotonic_now = time.monotonic()
    ready_at = _XP_READY_AT.get(key, 0.0)
    if monotonic_now < ready_at:
        return

    profile = await ensure_profile(message.guild.id, message.author.id)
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
    # Conditional update prevents duplicate rewards if two message handlers race.
    updated = await execute(
        "UPDATE divine_profiles SET xp=xp+5,last_xp_at=?,updated_at=? "
        "WHERE guild_id=? AND user_id=? AND (last_xp_at IS NULL OR last_xp_at <= ?)",
        (now, now, message.guild.id, message.author.id, cutoff),
    )
    if not updated:
        _XP_READY_AT[key] = monotonic_now + 60
        return
    _XP_READY_AT[key] = monotonic_now + 60
    row = await fetchone("SELECT xp FROM divine_profiles WHERE guild_id=? AND user_id=?", (message.guild.id, message.author.id)) or {}
    xp = int(row.get("xp", 0))
    await execute("UPDATE divine_profiles SET level=? WHERE guild_id=? AND user_id=?", (level_for_xp(xp), message.guild.id, message.author.id))
    await _update_daily(message.guild.id, message.author.id, "message_ticks")
    await _grant_earned_badges(message.guild.id, message.author.id)


async def record_competitive_result(guild_id: int, match_id: int, player1_id: int,
                                    player2_id: int, winner_id: int) -> bool:
    if winner_id not in {player1_id, player2_id} or player1_id == player2_id:
        return False
    loser_id = player2_id if winner_id == player1_id else player1_id
    inserted = await execute(
        "INSERT OR IGNORE INTO divine_competitive_awards(match_id,guild_id,winner_id,loser_id,awarded_at) VALUES(?,?,?,?,?)",
        (match_id, guild_id, winner_id, loser_id, stamp()),
    )
    if not inserted:
        return False
    await ensure_profile(guild_id, winner_id)
    await ensure_profile(guild_id, loser_id)
    await execute("UPDATE divine_profiles SET wins=wins+1,updated_at=? WHERE guild_id=? AND user_id=?", (stamp(), guild_id, winner_id))
    await execute("UPDATE divine_profiles SET losses=losses+1,updated_at=? WHERE guild_id=? AND user_id=?", (stamp(), guild_id, loser_id))
    await _award_xp(guild_id, winner_id, 35, f"victoria en enfrentamiento #{match_id}")
    await _award_xp(guild_id, loser_id, 15, f"participación en enfrentamiento #{match_id}")
    await _update_daily(guild_id, winner_id, "combat_ticks")
    await _update_daily(guild_id, loser_id, "combat_ticks")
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
                     f"**Nivel:** {level} · **XP:** {xp:,} / {next_xp:,}\n"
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


async def make_ranking_embed(guild_id: int) -> discord.Embed:
    rows = await fetchall(
        "SELECT user_id,xp,level,wins,losses FROM divine_profiles WHERE guild_id=? ORDER BY xp DESC, wins DESC, user_id ASC LIMIT 10",
        (guild_id,),
    )
    lines = [f"**{index}.** <@{row['user_id']}> · Nivel **{row['level']}** · **{row['xp']:,} XP** · 🏆 {row['wins']}" for index, row in enumerate(rows, 1)]
    embed = discord.Embed(title="🏆 VBK DIVINE RANKING", description="\n".join(lines) or "Todavía no hay posiciones registradas.", colour=GOLD)
    embed.set_footer(text="La clasificación se calcula con actividad y resultados registrados.")
    return embed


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
    key = "release_vbk_divine_system_4_0_published"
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
        title="👑 VBK DIVINE SYSTEM 4.0 · FOUNDATION",
        description=(
            "**THE VBK RENAISSANCE presenta su nuevo ecosistema digital.**\n\n"
            "DIOS continúa como inteligencia central y ahora suma una primera capa de progresión: perfiles DIVINE, XP, niveles, insignias, misiones diarias, ranking y recompensas por resultados competitivos registrados.\n\n"
            "También se incorpora un sistema de reclutamiento voluntario con presentación oficial y consulta voluntaria de presentación y acceso al enlace oficial.\n\n"
            "Los comandos originales, los hilos privados y la memoria individual de DIOS se conservan.\n\n"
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
        (guild.id, "Lanzamiento VBK DIVINE SYSTEM 4.0", "DIOS", channel.name, "Comunicado de lanzamiento publicado una sola vez.", stamp()),
    )
    return True, f"Comunicado DIVINE publicado en #{channel.name}."


async def register_divine_commands(bot: discord.Client) -> None:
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

    @bot.tree.command(name="ranking_divino", description="Muestra el ranking de experiencia de VBK")
    @app_commands.guild_only()
    async def ranking_divino(interaction: discord.Interaction):
        if not interaction.guild:
            await interaction.response.send_message("Usá este comando dentro de VBK.", ephemeral=True)
            return
        await interaction.response.send_message(embed=await make_ranking_embed(interaction.guild.id))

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
