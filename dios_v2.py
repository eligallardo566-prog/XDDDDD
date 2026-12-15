"""Capa DIOS 2.0: identidad, seguridad, reclutamiento, combate, eventos y datos."""
from __future__ import annotations

import io
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import discord
from discord import app_commands

from storage import DB_PATH, execute, fetchall, fetchone
from dios_features import (
    GOLD, LILAC, PURPLE, ROLE_NAMES, STAFF_NAMES, clean, fmt_date, is_staff,
    make_embed, parse_date, send_staff_log, set_anti_spam_config, stamp, utcnow,
    write_audit,
)

GUILD_ID = 1581203480410849302
RELEASE_KEY = "release_dios_2_0_published"

RELEASE_DESCRIPTION = (
    "**THE VBK RENAISSANCE PRESENTA: DIOS 2.0**\n"
    "Una nueva etapa del sistema central del clan. Esta actualización amplía las herramientas de Discord, "
    "organiza los registros y suma un panel web opcional con inicio de sesión de Discord.\n\n"
    "## 🪪 IDENTITY — Identidad digital\n"
    "• `/identidad`: ficha ampliada con perfil, Roblox vinculado, rangos, antigüedad, actividad y reputación.\n"
    "• `/vincular_roblox`: vincula o actualiza tu usuario de Roblox.\n"
    "• `/mi_estadistica`: consulta tus resultados y participación.\n\n"
    "## 🛡️ SECURITY — Seguridad y control\n"
    "• `/seguridad_estado`: estado de permisos, intents y protección.\n"
    "• `/configurar_anti_spam`: ajusta el filtro de mensajes repetidos, con configuración persistente.\n"
    "• `/dios_estado`: estado general del bot, latencia, comandos y panel web.\n"
    "• Registro de acciones administrativas y trazabilidad de cambios.\n\n"
    "## 📩 RECRUITMENT — Reclutamiento\n"
    "• `/postulaciones`: lista solicitudes por estado.\n"
    "• `/resolver_postulacion`: marca solicitudes en revisión, entrevista, aprobadas o no aprobadas.\n"
    "• Al aprobar, DIOS intenta asignar Trial Member si la jerarquía y los permisos lo permiten.\n\n"
    "## ⚔️ COMBAT — Historial competitivo\n"
    "• `/historial_combate`: historial individual de enfrentamientos.\n"
    "• `/mi_estadistica`: victorias, derrotas y participación.\n"
    "• Integración con los torneos, equipos, resultados y ranking ya existentes.\n\n"
    "## 🏆 EVENTS — Eventos y calendario\n"
    "• `/inscribirse_evento` y `/salir_evento`: administra tu inscripción.\n"
    "• `/ver_inscriptos_evento`: lista de participantes para el staff.\n"
    "• `/cancelar_evento`: cancelación administrativa.\n"
    "• Recordatorios automáticos y registros persistentes.\n\n"
    "## 🗄️ DATABASE — Centro de datos\n"
    "• `/base_datos`: resumen de perfiles, postulaciones, torneos, eventos y auditoría.\n"
    "• `/exportar_registros`: exportación JSON privada para el staff.\n"
    "• Migración no destructiva de la base SQLite existente.\n\n"
    "## 🌐 WEB PANEL — Panel desde navegador\n"
    "• Acceso mediante OAuth2 de Discord y verificación de roles de staff.\n"
    "• Vista de métricas y postulaciones.\n"
    "• Publicación de anuncios, creación de eventos y revisión de solicitudes desde el navegador.\n"
    "• Requiere configurar las variables OAuth2 indicadas en el README.\n\n"
    "**DIOS 2.0 conserva los comandos anteriores:** `/armar_server`, `/actualizar_embeds`, "
    "`/crear_guia_staff`, `/crear_guia_roles`, `/crear_guia_comandos`, `/panel_dios`, moderación, "
    "perfiles, ascensos, reclutamiento, torneos, sugerencias y auditoría.\n\n"
    "*A new era. A new legacy. The Renaissance has begun.*"
)


def _guild_channel(guild: discord.Guild, key: str, fallback_name: str) -> Optional[discord.TextChannel]:
    marker = f"vbk_key={key}"
    channel = next((c for c in guild.text_channels if c.topic and marker in c.topic), None)
    if channel:
        return channel
    normalized = fallback_name.lower()
    return next((c for c in guild.text_channels if normalized in c.name.lower()), None)


async def publish_release_announcement(bot: discord.Client, force: bool = False) -> tuple[bool, str]:
    """Publica el comunicado una sola vez en el canal announcements existente."""
    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        return False, "No encuentro el servidor configurado."

    if not force:
        row = await fetchone(
            "SELECT value FROM settings WHERE guild_id=? AND key=?", (GUILD_ID, RELEASE_KEY)
        )
        if row and row.get("value"):
            return True, "El comunicado ya estaba publicado."

    channel = _guild_channel(guild, "announcements", "announcements")
    if channel is None:
        return False, "No encontré el canal announcements existente. No creé otro canal."
    perms = channel.permissions_for(guild.me)
    if not (perms.view_channel and perms.send_messages and perms.embed_links):
        return False, "DIOS no tiene permisos para publicar en announcements."

    embed = discord.Embed(
        title="👑 DIOS 2.0 — THE VBK RENAISSANCE",
        description=RELEASE_DESCRIPTION[:4000],
        colour=GOLD,
        timestamp=utcnow(),
    )
    embed.set_author(name="THE VBK RENAISSANCE · SYSTEM UPDATE")
    embed.set_footer(text="DIOS • Release 2.0 • A new era. A new legacy.")
    message = await channel.send(embed=embed)

    await execute(
        "INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) "
        "ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value",
        (GUILD_ID, RELEASE_KEY, str(message.id)),
    )
    await write_audit(guild, "Comunicado DIOS 2.0 publicado", "DIOS", channel.mention,
                      f"Mensaje {message.id}")
    return True, f"Comunicado publicado en {channel.mention}."


async def register_v2_commands(bot: discord.Client) -> None:
    """Registra los comandos nuevos sin alterar los comandos heredados."""

    @bot.tree.command(name="identidad", description="Muestra la identidad digital ampliada de un integrante")
    @app_commands.guild_only()
    async def identidad(interaction: discord.Interaction, miembro: Optional[discord.Member] = None):
        target = miembro or interaction.user
        if target.id != interaction.user.id and not is_staff(interaction.user):
            await interaction.response.send_message("Solo el staff puede consultar la ficha ampliada de otra persona.", ephemeral=True)
            return
        profile = await fetchone("SELECT * FROM profiles WHERE guild_id=? AND user_id=?", (interaction.guild.id, target.id))
        activity = await fetchone("SELECT message_count,last_message_at FROM activity WHERE guild_id=? AND user_id=?", (interaction.guild.id, target.id))
        rep = await fetchone("SELECT COUNT(*) AS total FROM reputation WHERE guild_id=? AND target_id=?", (interaction.guild.id, target.id))
        combat = await fetchone("SELECT COUNT(*) AS total, SUM(CASE WHEN winner_id=? THEN 1 ELSE 0 END) AS wins FROM matches WHERE guild_id=? AND status='finalizado' AND (player1_id=? OR player2_id=? )", (target.id, interaction.guild.id, target.id, target.id))
        sanctions = await fetchone("SELECT COUNT(*) AS total FROM sanctions WHERE guild_id=? AND target_id=?", (interaction.guild.id, target.id))
        roles = [r.name for r in target.roles if r.name in ROLE_NAMES]
        created = discord.utils.format_dt(target.created_at, style="D")
        joined = discord.utils.format_dt(target.joined_at, style="D") if target.joined_at else "No disponible"
        body = (
            f"**Discord:** {target.mention}\n**Cuenta creada:** {created}\n**Ingreso al servidor:** {joined}\n"
            f"**Rangos VBK:** {', '.join(roles) if roles else 'Sin rango asignado'}\n"
            f"**Roblox:** {(profile or {}).get('roblox') or 'Sin vincular'}\n"
            f"**Biografía:** {(profile or {}).get('bio') or 'Sin biografía'}\n"
            f"**Mensajes registrados:** {(activity or {}).get('message_count', 0)}\n"
            f"**Última actividad:** {fmt_date(activity['last_message_at']) if activity else 'Sin registros'}\n"
            f"**Reputación:** {(rep or {}).get('total', 0)}\n"
            f"**Combates finalizados:** {(combat or {}).get('total', 0)} · **Victorias:** {(combat or {}).get('wins', 0) or 0}\n"
            f"**Sanciones registradas:** {(sanctions or {}).get('total', 0)}"
        )
        await interaction.response.send_message(embed=make_embed("🪪 IDENTIDAD DIGITAL VBK", body, LILAC, "identity"), ephemeral=True)

    @bot.tree.command(name="vincular_roblox", description="Vincula o actualiza tu usuario de Roblox en DIOS")
    @app_commands.guild_only()
    async def vincular_roblox(interaction: discord.Interaction, usuario: str):
        roblox = clean(usuario, 100)
        old = await fetchone("SELECT bio FROM profiles WHERE guild_id=? AND user_id=?", (interaction.guild.id, interaction.user.id))
        bio = old["bio"] if old else ""
        await execute(
            "INSERT INTO profiles(guild_id,user_id,display_name,roblox,bio,updated_at) VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(guild_id,user_id) DO UPDATE SET display_name=excluded.display_name,roblox=excluded.roblox,updated_at=excluded.updated_at",
            (interaction.guild.id, interaction.user.id, interaction.user.display_name, roblox, bio, stamp()),
        )
        await interaction.response.send_message(f"🔗 Usuario de Roblox vinculado al perfil: **{discord.utils.escape_markdown(roblox)}**.", ephemeral=True)

    @bot.tree.command(name="mi_estadistica", description="Consulta tus estadísticas personales de actividad y combate")
    @app_commands.guild_only()
    async def mi_estadistica(interaction: discord.Interaction):
        uid, gid = interaction.user.id, interaction.guild.id
        activity = await fetchone("SELECT message_count,last_message_at FROM activity WHERE guild_id=? AND user_id=?", (gid, uid))
        matches = await fetchone("SELECT COUNT(*) AS total, SUM(CASE WHEN winner_id=? THEN 1 ELSE 0 END) AS wins FROM matches WHERE guild_id=? AND status='finalizado' AND (player1_id=? OR player2_id=?)", (uid, gid, uid, uid))
        rep = await fetchone("SELECT COUNT(*) AS total FROM reputation WHERE guild_id=? AND target_id=?", (gid, uid))
        total = (matches or {}).get("total", 0) or 0
        wins = (matches or {}).get("wins", 0) or 0
        body = (f"**Mensajes:** {(activity or {}).get('message_count', 0)}\n"
                f"**Último mensaje:** {fmt_date(activity['last_message_at']) if activity else 'Sin registros'}\n"
                f"**Combates:** {total}\n**Victorias:** {wins}\n**Derrotas:** {max(0, total-wins)}\n"
                f"**Reputación:** {(rep or {}).get('total', 0)}")
        await interaction.response.send_message(embed=make_embed("📊 MIS ESTADÍSTICAS", body, LILAC, "my_stats"), ephemeral=True)

    @bot.tree.command(name="seguridad_estado", description="Revisa los permisos, intents y protección de DIOS")
    @app_commands.guild_only()
    async def seguridad_estado(interaction: discord.Interaction):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        me = interaction.guild.me
        intents = bot.intents
        perms = me.guild_permissions if me else discord.Permissions.none()
        checks = [
            ("Server Members Intent", intents.members),
            ("Presence Intent", intents.presences),
            ("Message Content Intent", intents.message_content),
            ("Administrar canales", perms.manage_channels),
            ("Administrar roles", perms.manage_roles),
            ("Enviar mensajes", perms.send_messages),
            ("Insertar enlaces", perms.embed_links),
            ("Leer historial", perms.read_message_history),
        ]
        rows = await fetchall("SELECT key,value FROM settings WHERE guild_id=? AND key LIKE 'security_spam_%'", (interaction.guild.id,))
        cfg = {r["key"]: r["value"] for r in rows}
        spam = "Activado" if cfg.get("security_spam_enabled", "1") == "1" else "Desactivado"
        body = "\n".join(f"{'✅' if ok else '❌'} **{label}:** {'Activo' if ok else 'Inactivo'}" for label, ok in checks)
        body += f"\n\n**Filtro anti-spam:** {spam}\n**Repeticiones:** {cfg.get('security_spam_repeat_limit','4')}\n**Ventana:** {cfg.get('security_spam_window_seconds','12')} segundos"
        await interaction.response.send_message(embed=make_embed("🛡️ ESTADO DE SEGURIDAD", body, GOLD, "security_status"), ephemeral=True)

    @bot.tree.command(name="configurar_anti_spam", description="Configura el filtro de mensajes repetidos")
    @app_commands.guild_only()
    async def configurar_anti_spam(
        interaction: discord.Interaction,
        activo: bool,
        repeticiones: app_commands.Range[int, 3, 8] = 4,
        ventana_segundos: app_commands.Range[int, 5, 60] = 12,
    ):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        gid = interaction.guild.id
        values = {
            "security_spam_enabled": "1" if activo else "0",
            "security_spam_repeat_limit": str(repeticiones),
            "security_spam_window_seconds": str(ventana_segundos),
        }
        for key, value in values.items():
            await execute("INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value", (gid, key, value))
        if gid == GUILD_ID:
            set_anti_spam_config(activo, repeticiones, ventana_segundos)
        await write_audit(interaction.guild, "Configuración anti-spam actualizada", interaction.user.mention, "DIOS", f"Activo={activo}; repeticiones={repeticiones}; ventana={ventana_segundos}s")
        await interaction.followup.send(f"🛡️ Filtro anti-spam {'activado' if activo else 'desactivado'}. Umbral: **{repeticiones}** repeticiones en **{ventana_segundos} s**.", ephemeral=True)

    @bot.tree.command(name="postulaciones", description="Consulta las postulaciones de ingreso al clan")
    @app_commands.guild_only()
    @app_commands.choices(estado=[
        app_commands.Choice(name="Pendientes", value="pendiente"),
        app_commands.Choice(name="En revisión", value="en_revision"),
        app_commands.Choice(name="Entrevista", value="entrevista"),
        app_commands.Choice(name="Aprobadas", value="aprobado"),
        app_commands.Choice(name="No aprobadas", value="no_aprobado"),
    ])
    async def postulaciones(interaction: discord.Interaction, estado: Optional[app_commands.Choice[str]] = None):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        status = estado.value if estado else "pendiente"
        rows = await fetchall("SELECT id,user_id,roblox,style,motivation,status,created_at FROM applications WHERE guild_id=? AND status=? ORDER BY id DESC LIMIT 12", (interaction.guild.id, status))
        if not rows:
            await interaction.response.send_message(f"No hay postulaciones con estado **{status}**.", ephemeral=True)
            return
        lines = [f"**#{r['id']}** · <@{r['user_id']}> · **{r['status']}**\nRoblox: {discord.utils.escape_markdown(r['roblox'])} · Estilo: {discord.utils.escape_markdown(r['style'])}\nMotivación: {discord.utils.escape_markdown(r['motivation'][:180])}" for r in rows]
        await interaction.response.send_message(embed=make_embed(f"📨 POSTULACIONES · {status.upper()}", "\n\n".join(lines), LILAC, "applications"), ephemeral=True)

    @bot.tree.command(name="resolver_postulacion", description="Actualiza el estado de una postulación por su número")
    @app_commands.guild_only()
    @app_commands.choices(estado=[
        app_commands.Choice(name="En revisión", value="en_revision"),
        app_commands.Choice(name="Entrevista", value="entrevista"),
        app_commands.Choice(name="Aprobada", value="aprobado"),
        app_commands.Choice(name="No aprobada", value="no_aprobado"),
    ])
    async def resolver_postulacion(interaction: discord.Interaction, postulacion_id: int, estado: app_commands.Choice[str], comentario: str = "Sin comentario"):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        app = await fetchone("SELECT * FROM applications WHERE id=? AND guild_id=?", (postulacion_id, interaction.guild.id))
        if not app:
            await interaction.followup.send("No existe esa postulación en este servidor.", ephemeral=True)
            return
        await execute("UPDATE applications SET status=?,updated_at=? WHERE id=?", (estado.value, stamp(), postulacion_id))
        note = clean(comentario, 600)
        assigned = ""
        if estado.value == "aprobado":
            member = interaction.guild.get_member(app["user_id"])
            if member is None:
                try:
                    member = await interaction.guild.fetch_member(app["user_id"])
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    member = None
            role = discord.utils.get(interaction.guild.roles, name="🌑┃Trial Member")
            if member and role and role < interaction.guild.me.top_role and role not in member.roles:
                try:
                    await member.add_roles(role, reason=f"Postulación #{postulacion_id} aprobada por {interaction.user}")
                    assigned = " Se asignó Trial Member."
                except discord.Forbidden:
                    assigned = " No se pudo asignar Trial Member: revisá la jerarquía del bot."
        await write_audit(interaction.guild, "Postulación actualizada", interaction.user.mention, f"Solicitud #{postulacion_id}", f"Estado: {estado.value}. {note}")
        await interaction.followup.send(f"📨 Postulación **#{postulacion_id}** actualizada a **{estado.name}**.{assigned}", ephemeral=True)

    @bot.tree.command(name="historial_combate", description="Consulta los últimos enfrentamientos de un integrante")
    @app_commands.guild_only()
    async def historial_combate(interaction: discord.Interaction, miembro: Optional[discord.Member] = None):
        target = miembro or interaction.user
        if target.id != interaction.user.id and not is_staff(interaction.user):
            await interaction.response.send_message("Solo el staff puede consultar el historial de otra persona.", ephemeral=True)
            return
        rows = await fetchall("SELECT id,player1_id,player2_id,winner_id,scheduled_at,status FROM matches WHERE guild_id=? AND (player1_id=? OR player2_id=?) ORDER BY id DESC LIMIT 10", (interaction.guild.id, target.id, target.id))
        if not rows:
            await interaction.response.send_message(f"{target.mention} todavía no tiene enfrentamientos registrados.", ephemeral=True)
            return
        lines = []
        for row in rows:
            if row["status"] == "finalizado":
                result = "Victoria" if row["winner_id"] == target.id else "Derrota"
            else:
                result = "Pendiente"
            opponent = row["player2_id"] if row["player1_id"] == target.id else row["player1_id"]
            lines.append(f"**#{row['id']}** · {result} vs <@{opponent}> · {fmt_date(row['scheduled_at'])}")
        await interaction.response.send_message(embed=make_embed(f"⚔️ HISTORIAL DE {target.display_name}", "\n".join(lines), LILAC, "combat_history"), ephemeral=True)

    @bot.tree.command(name="inscribirse_evento", description="Te inscribe en un evento abierto de DIOS")
    @app_commands.guild_only()
    async def inscribirse_evento(interaction: discord.Interaction, evento_id: int):
        event = await fetchone("SELECT * FROM events WHERE id=? AND guild_id=?", (evento_id, interaction.guild.id))
        if not event or event.get("status", "abierto") != "abierto":
            await interaction.response.send_message("No existe un evento abierto con ese ID.", ephemeral=True)
            return
        try:
            dt = parse_date(event["event_at"])
        except (ValueError, TypeError):
            await interaction.response.send_message("La fecha de ese evento no es válida.", ephemeral=True)
            return
        if dt <= utcnow():
            await interaction.response.send_message("Ese evento ya comenzó o terminó.", ephemeral=True)
            return
        try:
            await execute("INSERT INTO event_signups(event_id,guild_id,user_id,created_at) VALUES(?,?,?,?)", (evento_id, interaction.guild.id, interaction.user.id, stamp()))
        except Exception:
            await interaction.response.send_message("Ya estás inscripto en ese evento.", ephemeral=True)
            return
        from divine_system import record_event_signup
        await record_event_signup(interaction.guild.id, interaction.user.id)
        await interaction.response.send_message(f"✅ Te inscribiste en **{event['name']}** (evento #{evento_id}).", ephemeral=True)

    @bot.tree.command(name="salir_evento", description="Cancela tu inscripción a un evento")
    @app_commands.guild_only()
    async def salir_evento(interaction: discord.Interaction, evento_id: int):
        row = await fetchone("SELECT id FROM event_signups WHERE event_id=? AND guild_id=? AND user_id=?", (evento_id, interaction.guild.id, interaction.user.id))
        if not row:
            await interaction.response.send_message("No tenés una inscripción activa para ese evento.", ephemeral=True)
            return
        await execute("DELETE FROM event_signups WHERE event_id=? AND guild_id=? AND user_id=?", (evento_id, interaction.guild.id, interaction.user.id))
        await interaction.response.send_message(f"Tu inscripción al evento **#{evento_id}** fue cancelada.", ephemeral=True)

    @bot.tree.command(name="ver_inscriptos_evento", description="Lista los inscriptos de un evento (staff)")
    @app_commands.guild_only()
    async def ver_inscriptos_evento(interaction: discord.Interaction, evento_id: int):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        event = await fetchone("SELECT id,name FROM events WHERE id=? AND guild_id=?", (evento_id, interaction.guild.id))
        if not event:
            await interaction.response.send_message("No existe ese evento.", ephemeral=True)
            return
        rows = await fetchall("SELECT user_id,created_at FROM event_signups WHERE event_id=? AND guild_id=? ORDER BY id", (evento_id, interaction.guild.id))
        body = "\n".join(f"• <@{row['user_id']}> — registrado {fmt_date(row['created_at'])}" for row in rows) or "Todavía no hay inscriptos."
        await interaction.response.send_message(embed=make_embed(f"👥 INSCRIPTOS · {event['name']} · #{evento_id}", body, LILAC, f"event_signups_{evento_id}"), ephemeral=True)

    @bot.tree.command(name="cancelar_evento", description="Cancela un evento registrado en DIOS")
    @app_commands.guild_only()
    async def cancelar_evento(interaction: discord.Interaction, evento_id: int, motivo: str):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        event = await fetchone("SELECT id,name FROM events WHERE id=? AND guild_id=?", (evento_id, interaction.guild.id))
        if not event:
            await interaction.followup.send("No existe ese evento.", ephemeral=True)
            return
        await execute("UPDATE events SET status='cancelado' WHERE id=? AND guild_id=?", (evento_id, interaction.guild.id))
        await execute("DELETE FROM event_signups WHERE event_id=? AND guild_id=?", (evento_id, interaction.guild.id))
        await write_audit(interaction.guild, "Evento cancelado", interaction.user.mention, f"Evento #{evento_id}", clean(motivo, 500))
        await interaction.followup.send(f"🛑 Evento **{event['name']}** (#{evento_id}) cancelado.", ephemeral=True)

    @bot.tree.command(name="base_datos", description="Muestra un resumen de la base de datos de DIOS")
    @app_commands.guild_only()
    async def base_datos(interaction: discord.Interaction):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        tables = {
            "Perfiles": "SELECT COUNT(*) AS n FROM profiles",
            "Postulaciones": "SELECT COUNT(*) AS n FROM applications WHERE guild_id=?",
            "Sanciones": "SELECT COUNT(*) AS n FROM sanctions WHERE guild_id=?",
            "Torneos": "SELECT COUNT(*) AS n FROM tournaments WHERE guild_id=?",
            "Enfrentamientos": "SELECT COUNT(*) AS n FROM matches WHERE guild_id=?",
            "Eventos": "SELECT COUNT(*) AS n FROM events WHERE guild_id=?",
            "Inscripciones a eventos": "SELECT COUNT(*) AS n FROM event_signups WHERE guild_id=?",
            "Registros de auditoría": "SELECT COUNT(*) AS n FROM audit_records WHERE guild_id=?",
        }
        lines = []
        for label, sql in tables.items():
            row = await fetchone(sql, () if "profiles" in sql else (interaction.guild.id,))
            lines.append(f"**{label}:** {(row or {}).get('n', 0)}")
        path = Path(DB_PATH)
        size = path.stat().st_size if path.exists() else 0
        lines.extend([f"**Archivo:** `{path.name}`", f"**Tamaño:** {size / 1024:.1f} KB", f"**Persistencia:** {'Archivo presente' if path.exists() else 'Aún sin archivo'}"])
        await interaction.followup.send(embed=make_embed("🗄️ DIOS DATABASE", "\n".join(lines), GOLD, "database"), ephemeral=True)

    @bot.tree.command(name="exportar_registros", description="Exporta un resumen JSON de los registros del servidor")
    @app_commands.guild_only()
    async def exportar_registros(interaction: discord.Interaction):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        gid = interaction.guild.id
        payload = {
            "exported_at": stamp(),
            "guild_id": gid,
            "applications": await fetchall("SELECT id,user_id,roblox,style,status,created_at,updated_at FROM applications WHERE guild_id=? ORDER BY id DESC LIMIT 500", (gid,)),
            "matches": await fetchall("SELECT id,tournament_id,player1_id,player2_id,scheduled_at,winner_id,status FROM matches WHERE guild_id=? ORDER BY id DESC LIMIT 500", (gid,)),
            "events": await fetchall("SELECT id,name,event_at,description,status,creator_id,created_at FROM events WHERE guild_id=? ORDER BY id DESC LIMIT 500", (gid,)),
            "event_signups": await fetchall("SELECT event_id,user_id,created_at FROM event_signups WHERE guild_id=? ORDER BY id DESC LIMIT 500", (gid,)),
            "sanctions": await fetchall("SELECT id,target_id,moderator_id,kind,reason,created_at,expires_at,active FROM sanctions WHERE guild_id=? ORDER BY id DESC LIMIT 500", (gid,)),
            "audit_records": await fetchall("SELECT id,action,actor,target,details,created_at FROM audit_records WHERE guild_id=? ORDER BY id DESC LIMIT 500", (gid,)),
        }
        raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        file = discord.File(io.BytesIO(raw), filename=f"dios_vbk_export_{gid}.json")
        await interaction.followup.send("🗄️ Exportación generada. Contiene hasta 500 registros recientes por sección; compartila únicamente con personal autorizado.", file=file, ephemeral=True)
        await write_audit(interaction.guild, "Exportación de base de datos", interaction.user.mention, "DIOS Database", "Resumen JSON generado")

    @bot.tree.command(name="dios_estado", description="Muestra el estado general de VBK DIVINE SYSTEM")
    @app_commands.guild_only()
    async def dios_estado(interaction: discord.Interaction):
        latency = round(getattr(bot, "latency", 0) * 1000)
        count = len(bot.tree.get_commands(guild=discord.Object(id=GUILD_ID)))
        panel = "Activo" if getattr(bot, "web_panel_enabled", False) else "Pendiente de configurar OAuth2"
        release = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key=?", (interaction.guild.id, "release_vbk_divine_system_4_0_published"))
        body = (f"**Conexión Discord:** ✅ Conectado\n**Latencia:** {latency} ms\n"
                f"**Comandos del servidor:** {count}\n**Panel web:** {panel}\n"
                f"**Comunicado DIVINE:** {'Publicado' if release and release.get('value') else 'Pendiente'}\n"
                f"**Base de datos:** `{Path(DB_PATH).name}`")
        await interaction.response.send_message(embed=make_embed("🏛️ VBK DIVINE SYSTEM · SYSTEM STATUS", body, GOLD, "system_status"), ephemeral=True)

    @bot.tree.command(name="publicar_actualizacion_dios", description="Publica el comunicado de VBK DIVINE SYSTEM en announcements")
    @app_commands.guild_only()
    async def publicar_actualizacion_dios(interaction: discord.Interaction, forzar: bool = False):
        if not is_staff(interaction.user):
            await interaction.response.send_message("Comando reservado al staff.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        from divine_system import publish_divine_release_announcement
        ok, message = await publish_divine_release_announcement(bot, force=forzar)
        await interaction.followup.send(("✅ " if ok else "⚠️ ") + message, ephemeral=True)

