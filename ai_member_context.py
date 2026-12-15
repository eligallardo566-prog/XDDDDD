"""Contexto verificable de miembros mencionados explícitamente en Discord.

DIOS solo consulta la ficha de otro miembro cuando el autor lo etiqueta con @.
Se excluyen notas de staff, sanciones, motivaciones de postulaciones y memoria privada.
"""
from __future__ import annotations

import re
from typing import Iterable

import discord

from storage import fetchall, fetchone

_MEMBER_MENTION_RE = re.compile(r"<@!?(\d{15,22})>")
_MAX_REFERENCES = 3


def _safe(value: object, limit: int = 180) -> str:
    text = discord.utils.escape_markdown(str(value or "").replace("\n", " ").strip())
    return text[:limit]


def has_explicit_member_reference(prompt: str) -> bool:
    return bool(_MEMBER_MENTION_RE.search(prompt or ""))


async def resolve_member_mentions(
    guild: discord.Guild,
    prompt: str,
    supplied_mentions: Iterable[discord.Member] | None = None,
) -> list[discord.Member]:
    """Resuelve menciones reales/sintaxis de mención; nunca busca por nombre libre."""
    result: list[discord.Member] = []
    seen: set[int] = set()

    for candidate in supplied_mentions or ():
        if isinstance(candidate, discord.Member) and not candidate.bot and candidate.guild.id == guild.id:
            if candidate.id not in seen:
                result.append(candidate)
                seen.add(candidate.id)

    for raw_id in _MEMBER_MENTION_RE.findall(prompt or ""):
        user_id = int(raw_id)
        if user_id in seen:
            continue
        member = guild.get_member(user_id)
        if member is None:
            try:
                member = await guild.fetch_member(user_id)
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                continue
        if member and not member.bot:
            result.append(member)
            seen.add(member.id)
        if len(result) >= _MAX_REFERENCES:
            break
    return result[:_MAX_REFERENCES]


async def _member_record(guild: discord.Guild, member: discord.Member, *, staff_view: bool) -> str:
    gid, uid = guild.id, member.id
    roles = [r.name for r in sorted(member.roles, key=lambda item: item.position, reverse=True)
             if not r.is_default()]
    joined = discord.utils.format_dt(member.joined_at, style="D") if member.joined_at else "No disponible"

    # Datos de perfil DIVINE y perfil público del clan.
    if staff_view:
        divine = await fetchone(
            "SELECT xp,level,wins,losses,created_at,updated_at FROM divine_profiles WHERE guild_id=? AND user_id=?",
            (gid, uid),
        ) or {}
        profile = await fetchone(
            "SELECT roblox,bio,updated_at FROM profiles WHERE guild_id=? AND user_id=?",
            (gid, uid),
        ) or {}
        badges = await fetchall(
            "SELECT badge_key,awarded_at FROM divine_user_badges WHERE guild_id=? AND user_id=? ORDER BY awarded_at DESC LIMIT 12",
            (gid, uid),
        )
        combat = await fetchone(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN status='finalizado' AND winner_id=? THEN 1 ELSE 0 END) AS wins, "
            "SUM(CASE WHEN status='finalizado' AND winner_id IS NOT NULL AND winner_id<>? THEN 1 ELSE 0 END) AS losses, "
            "SUM(CASE WHEN status<>'finalizado' THEN 1 ELSE 0 END) AS pending "
            "FROM matches WHERE guild_id=? AND (player1_id=? OR player2_id=?)",
            (uid, uid, gid, uid, uid),
        ) or {}
        recent_matches = await fetchall(
            "SELECT id,player1_id,player2_id,winner_id,scheduled_at,status FROM matches "
            "WHERE guild_id=? AND (player1_id=? OR player2_id=?) ORDER BY id DESC LIMIT 5",
            (gid, uid, uid),
        )
    else:
        # XP/nivel y victorias son públicos en las clasificaciones del servidor.
        divine = await fetchone(
            "SELECT xp,level,wins FROM divine_profiles WHERE guild_id=? AND user_id=?",
            (gid, uid),
        ) or {}
        profile, badges, recent_matches = {}, [], []
        combat = {"wins": divine.get("wins", 0)}
    created_tournaments = await fetchall(
        "SELECT name,event_at,status FROM tournaments WHERE guild_id=? AND creator_id=? ORDER BY id DESC LIMIT 6",
        (gid, uid),
    )
    created_events = await fetchall(
        "SELECT name,event_at FROM events WHERE guild_id=? AND creator_id=? ORDER BY id DESC LIMIT 6",
        (gid, uid),
    )
    led_teams = await fetchall(
        "SELECT name,created_at FROM teams WHERE guild_id=? AND leader_id=? ORDER BY id DESC LIMIT 6",
        (gid, uid),
    )
    published_suggestions = await fetchall(
        "SELECT title,status,created_at FROM suggestions WHERE guild_id=? AND author_id=? ORDER BY id DESC LIMIT 6",
        (gid, uid),
    )
    recorded_contributions = await fetchall(
        "SELECT title,description,created_at,recorded_by FROM divine_member_contributions "
        "WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 10",
        (gid, uid),
    )

    if staff_view:
        tournament_rows = await fetchall(
            "SELECT t.name,t.event_at,t.status FROM tournament_signups s "
            "JOIN tournaments t ON t.id=s.tournament_id WHERE t.guild_id=? AND s.user_id=? "
            "ORDER BY s.id DESC LIMIT 8",
            (gid, uid),
        )
        event_rows = await fetchall(
            "SELECT e.name,e.event_at FROM event_signups s JOIN events e ON e.id=s.event_id "
            "WHERE s.guild_id=? AND s.user_id=? ORDER BY s.id DESC LIMIT 8",
            (gid, uid),
        )
        activity = await fetchone(
            "SELECT COALESCE(SUM(messages),0) AS total, COUNT(*) AS active_days, MAX(day) AS last_day "
            "FROM activity_daily WHERE guild_id=? AND user_id=?",
            (gid, uid),
        ) or {}
    else:
        tournament_rows, event_rows, activity = [], [], {}

    # Acciones públicas y no destructivas hechas mediante DIOS. Se muestran también
    # a miembros comunes porque corresponden a cambios visibles del servidor.
    # Se usa una lista cerrada: nunca se consultan sanciones ni operaciones privadas.
    admin_actions: list[dict] = []
    try:
        admin_actions = await fetchall(
            "SELECT action,details,created_at FROM web_action_logs WHERE guild_id=? AND user_id=? "
            "AND action IN ('ai:create_category','ai:create_text_channel','ai:create_voice_channel',"
            "'ai:create_role','ai:post_embed','ai:rename_channel','ai:set_channel_topic') "
            "ORDER BY id DESC LIMIT 8",
            (gid, uid),
        )
    except Exception:
        admin_actions = []

    contributions: list[str] = []
    if not staff_view and int(divine.get("wins") or 0) > 0:
        contributions.append(f"Victorias oficiales registradas en la clasificación pública: {int(divine.get('wins') or 0)}.")
    if int((combat or {}).get("total") or 0):
        contributions.append(
            f"Enfrentamientos registrados: {int(combat.get('total') or 0)}; "
            f"victorias: {int(combat.get('wins') or 0)}; derrotas: {int(combat.get('losses') or 0)}; "
            f"pendientes: {int(combat.get('pending') or 0)}."
        )
    if recent_matches:
        recent_lines = []
        for match in recent_matches[:5]:
            opponent_id = match["player2_id"] if int(match["player1_id"]) == uid else match["player1_id"]
            opponent = guild.get_member(int(opponent_id))
            opponent_name = _safe(opponent.display_name if opponent else f"ID {opponent_id}", 65)
            if match.get("status") != "finalizado":
                outcome = "pendiente"
            elif match.get("winner_id") == uid:
                outcome = "victoria"
            else:
                outcome = "derrota"
            recent_lines.append(f"#{match['id']} vs {opponent_name}: {outcome} ({_safe(match.get('scheduled_at'), 28)})")
        contributions.append("Últimos enfrentamientos registrados: " + "; ".join(recent_lines) + ".")
    if tournament_rows:
        contributions.append(
            "Inscripciones a torneos registradas: " + "; ".join(
                f"{_safe(row.get('name'), 80)} ({_safe(row.get('event_at'), 32)})" for row in tournament_rows[:6]
            ) + ". Esto demuestra inscripción, no confirma asistencia."
        )
    if event_rows:
        contributions.append(
            "Inscripciones a eventos registradas: " + "; ".join(
                f"{_safe(row.get('name'), 80)} ({_safe(row.get('event_at'), 32)})" for row in event_rows[:6]
            ) + ". Esto demuestra inscripción, no confirma asistencia."
        )
    if created_tournaments:
        contributions.append("Torneos creados como organizador: " + "; ".join(
            f"{_safe(row.get('name'), 80)} ({_safe(row.get('event_at'), 32)})" for row in created_tournaments[:6]
        ) + ".")
    if created_events:
        contributions.append("Eventos creados como organizador: " + "; ".join(
            f"{_safe(row.get('name'), 80)} ({_safe(row.get('event_at'), 32)})" for row in created_events[:6]
        ) + ".")
    if led_teams:
        contributions.append("Equipos registrados como líder: " + "; ".join(
            _safe(row.get('name'), 80) for row in led_teams[:6]
        ) + ".")
    if published_suggestions:
        contributions.append("Propuestas enviadas al sistema del clan: " + "; ".join(
            f"{_safe(row.get('title'), 90)} [estado: {_safe(row.get('status'), 30)}]" for row in published_suggestions[:6]
        ) + ".")
    if recorded_contributions:
        contributions.append("APORTES DOCUMENTADOS POR EL STAFF (registro interno, no verificación independiente):")
        for row in recorded_contributions[:10]:
            contributions.append(
                f"{_safe(row.get('title'), 100)}: {_safe(row.get('description'), 450)} "
                f"(registrado por un integrante del staff; {_safe(row.get('created_at'), 32)})."
            )
    if admin_actions:
        action_labels = {
            "ai:create_category": "creó categorías",
            "ai:create_text_channel": "creó canales de texto",
            "ai:create_voice_channel": "creó canales de voz",
            "ai:create_role": "creó roles",
            "ai:post_embed": "publicó embeds",
            "ai:rename_channel": "renombró canales",
            "ai:set_channel_topic": "actualizó descripciones de canales",
        }
        for row in admin_actions[:6]:
            action_key = str(row.get("action", ""))
            details = _safe(row.get("details", ""), 130)
            contributions.append(f"Acción administrativa registrada: {action_labels.get(action_key, action_key)}. Detalle: {details}.")

    badge_names = {
        "first_steps": "Primeros pasos", "level_5": "En ascenso", "first_win": "Primera victoria",
        "ten_wins": "Combatiente destacado", "community": "Presencia constante",
    }
    badge_text = ", ".join(badge_names.get(row.get("badge_key"), str(row.get("badge_key"))) for row in badges)

    profile_lines = [
        f"MIEMBRO IDENTIFICADO POR MENCIÓN EXPLÍCITA: {member.mention} | {_safe(member.display_name, 100)} | ID {uid}",
        "Estado: es miembro actual de este servidor.",
        f"Fecha de ingreso al servidor: {joined}.",
        "Roles actuales: " + (", ".join(_safe(r, 70) for r in roles[:15]) or "sin roles adicionales") + ".",
    ]
    if profile:
        if profile.get("roblox"):
            profile_lines.append(f"Usuario de Roblox vinculado en el perfil: {_safe(profile['roblox'], 80)}.")
        if profile.get("bio"):
            profile_lines.append(f"Biografía pública del perfil VBK: {_safe(profile['bio'], 450)}.")
    if divine:
        if staff_view:
            wins = int(divine.get("wins") or 0)
            losses = int(divine.get("losses") or 0)
            win_label = "victoria" if wins == 1 else "victorias"
            loss_label = "derrota" if losses == 1 else "derrotas"
            profile_lines.append(
                f"Progreso DIVINE: {int(divine.get('xp') or 0)} XP, nivel {int(divine.get('level') or 1)}, "
                f"{wins} {win_label} y {losses} {loss_label} registradas."
            )
        else:
            profile_lines.append(
                f"Progreso DIVINE público: {int(divine.get('xp') or 0)} XP, nivel {int(divine.get('level') or 1)} y "
                f"{int(divine.get('wins') or 0)} victorias registradas."
            )
    else:
        profile_lines.append("Progreso DIVINE: todavía no existe una ficha de XP/nivel para este miembro.")
    if badge_text:
        profile_lines.append(f"Insignias registradas: {badge_text}.")
    if staff_view:
        total_messages = int(activity.get("total") or 0)
        active_days = int(activity.get("active_days") or 0)
        profile_lines.append(
            f"Actividad del servidor registrada: {total_messages} mensaje(s) en "
            f"{active_days} día(s) con actividad; último día registrado: {_safe(activity.get('last_day') or 'sin registro', 32)}."
        )
    profile_lines.append("REGISTROS DE APORTES:")
    profile_lines.extend(f"- {item}" for item in contributions)
    if not contributions:
        profile_lines.append(
            "No hay contribuciones en los registros competitivos, de eventos, torneos o acciones administrativas consultados. "
            "Esto no demuestra que no haya ayudado; solo significa que esas contribuciones no están documentadas en las tablas consultadas."
        )
    profile_lines.append(
        "REGLAS DE INTERPRETACIÓN: los roles actuales no prueban tareas pasadas; XP/mensajes miden actividad dentro de la plataforma, "
        "no calidad ni trabajo real. Una inscripción no prueba asistencia. Presentá únicamente hechos de este bloque, con sus límites. "
        "Para miembros comunes, este bloque contiene solo datos públicos y aportes documentados para compartir. "
        "Para staff autorizado puede contener información ampliada, pero nunca reveles sanciones, evaluaciones privadas, "
        "motivaciones de postulaciones, comentarios reservados ni memoria personal."
    )
    return "\n".join(profile_lines)


async def build_member_reference_context(
    guild: discord.Guild,
    mentioned_members: Iterable[discord.Member] | None,
    *,
    staff_view: bool = False,
) -> str:
    members = list(mentioned_members or ())[:_MAX_REFERENCES]
    if not members:
        return ""
    chunks = []
    for member in members:
        try:
            chunks.append(await _member_record(guild, member, staff_view=staff_view))
        except Exception as exc:
            print(f"DIOS member-context warning ({member.id}): {type(exc).__name__}: {exc}")
            chunks.append(
                f"{member.mention} ({member.display_name}) es un miembro actual del servidor, identificado por mención. "
                "Algunos registros no pudieron consultarse; no inventes sus aportes ni afirmes que no existen."
            )
    return "\n\n---\n\n".join(chunks)[:9000]
