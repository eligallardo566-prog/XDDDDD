"""Funciones y comandos de DIOS para THE VBK RENAISSANCE."""
from __future__ import annotations

import asyncio
import re
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Optional

import discord
from discord import app_commands
from discord.ext import tasks

from storage import execute, fetchall, fetchone

CLAN_NAME = "THE VBK RENAISSANCE"
GUILD_ID = 1581203480410849302
PURPLE = 0x7541A8
LILAC = 0xC7A4E8
GOLD = 0xE8C879
DARK = 0x21182B

ROLE_NAMES = [
    "👑┃Owner", "⚜️┃Administrator", "🛡️┃Head Moderator", "🔨┃Moderator",
    "🧪┃Trial Moderator", "🎉┃Event Manager", "🤝┃Diplomat",
    "⚔️┃Elite Member", "🗡️┃Member", "🌑┃Trial Member", "🤖┃Bots",
]
STAFF_NAMES = set(ROLE_NAMES[:7])
recent_messages: dict[tuple[int, int], deque] = defaultdict(lambda: deque(maxlen=8))
spam_notice_at: dict[tuple[int, int], float] = {}
ANTI_SPAM_CONFIG = {"enabled": True, "repeat_limit": 4, "window_seconds": 12}
MUTED_ROLE_NAME = "🔇┃Muted"


def _can_act_on_member(actor: discord.Member, target: discord.Member, bot_member: discord.Member) -> tuple[bool, str]:
    if target.id == actor.id or target.guild.owner_id == target.id:
        return False, "No se puede aplicar esta acción a esa cuenta."
    if target.top_role >= actor.top_role and actor.id != actor.guild.owner_id:
        return False, "Tu rol debe estar por encima del integrante que querés moderar."
    if target.top_role >= bot_member.top_role:
        return False, "El rol más alto del integrante está por encima del rol de DIOS. Reubicá el rol de DIOS más arriba."
    return True, ""


def _muted_overwrite() -> discord.PermissionOverwrite:
    return discord.PermissionOverwrite(
        send_messages=False,
        add_reactions=False,
        send_messages_in_threads=False,
        create_public_threads=False,
        create_private_threads=False,
        send_voice_messages=False,
        speak=False,
    )


async def _get_or_create_muted_role(guild: discord.Guild) -> discord.Role:
    role = discord.utils.get(guild.roles, name=MUTED_ROLE_NAME)
    if role is None:
        role = await guild.create_role(
            name=MUTED_ROLE_NAME,
            colour=discord.Colour(0x777777),
            permissions=discord.Permissions.none(),
            hoist=False,
            mentionable=False,
            reason="DIOS: rol para silencios permanentes de moderación",
        )
    return role


async def _apply_muted_overwrites(guild: discord.Guild, role: discord.Role) -> int:
    """Apply the permanent-mute deny to categories and channels not inheriting it."""
    changed = 0
    overwrite = _muted_overwrite()
    for category in guild.categories:
        await category.set_permissions(role, overwrite=overwrite, reason="DIOS: configurar silencio permanente")
        changed += 1
    for channel in guild.channels:
        if isinstance(channel, discord.CategoryChannel):
            continue
        if channel.category is not None and channel.permissions_synced:
            continue
        await channel.set_permissions(role, overwrite=overwrite, reason="DIOS: configurar silencio permanente")
        changed += 1
    return changed


def set_anti_spam_config(enabled: bool, repeat_limit: int, window_seconds: int) -> None:
    ANTI_SPAM_CONFIG.update({"enabled": enabled, "repeat_limit": repeat_limit, "window_seconds": window_seconds})


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def stamp() -> str:
    return utcnow().isoformat(timespec="seconds")


def fmt_date(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return discord.utils.format_dt(parsed, style="F")
    except (ValueError, TypeError):
        return value


def parse_date(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def clean(text: str, limit: int = 900) -> str:
    return discord.utils.escape_mentions(text.strip())[:limit]


def make_embed(title: str, description: str, color: int = PURPLE, marker: str = "general") -> discord.Embed:
    embed = discord.Embed(title=title[:256], description=description[:4000], color=color)
    embed.set_footer(text=f"DIOS • {CLAN_NAME} • DIOS_KEY:{marker}")
    return embed


def is_staff(member: discord.Member) -> bool:
    return member.guild_permissions.administrator or any(role.name in STAFF_NAMES for role in member.roles)


def get_role(guild: discord.Guild, name: str) -> Optional[discord.Role]:
    return discord.utils.get(guild.roles, name=name)


def clan_roles(member: discord.Member) -> list[discord.Role]:
    roles = {r.name: r for r in member.roles}
    return [roles[name] for name in ROLE_NAMES if name in roles]


async def staff_gate(interaction: discord.Interaction) -> bool:
    if interaction.guild is None:
        await interaction.response.send_message("Este comando se usa dentro del servidor VBK.", ephemeral=True)
        return False
    if not isinstance(interaction.user, discord.Member) or not is_staff(interaction.user):
        await interaction.response.send_message("Este comando está reservado al staff autorizado.", ephemeral=True)
        return False
    return True


async def send_staff_log(guild: discord.Guild, title: str, description: str) -> None:
    channel = None
    for key in ("staffnotes", "reports", "staff"):
        marker = f"vbk_key={key}"
        channel = next((c for c in guild.text_channels if c.topic and marker in c.topic), None)
        if channel:
            break
    if channel:
        try:
            await channel.send(embed=make_embed(title, description, GOLD, "staff_log"))
        except discord.HTTPException:
            pass


async def write_audit(guild: discord.Guild, action: str, actor: str, target: str, details: str) -> None:
    await execute(
        "INSERT INTO audit_records(guild_id,action,actor,target,details,created_at) VALUES(?,?,?,?,?,?)",
        (guild.id, action, actor[:150], target[:150], details[:900], stamp()),
    )
    await send_staff_log(guild, f"🧾 {action}", f"**Responsable:** {actor}\n**Objetivo:** {target}\n**Detalle:** {details}")


async def ensure_channel(
    guild: discord.Guild, category_name: str, channel_name: str, key: str, private: bool = False
) -> tuple[discord.TextChannel, bool]:
    category = discord.utils.get(guild.categories, name=category_name)
    staff_roles = [r for r in guild.roles if r.name in STAFF_NAMES]
    if category is None:
        cat_overwrites = {}
        if private:
            cat_overwrites[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
            for role in staff_roles:
                cat_overwrites[role] = discord.PermissionOverwrite(view_channel=True, read_message_history=True)
        category = await guild.create_category(category_name, overwrites=cat_overwrites)
    channel = next((c for c in guild.text_channels if c.topic and f"dios_key={key}" in c.topic), None)
    if channel is None:
        channel = discord.utils.get(category.text_channels, name=channel_name)
    overwrites = {}
    if private:
        overwrites[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    else:
        overwrites[guild.default_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=False, read_message_history=True, add_reactions=True
        )
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True
            )
    topic = f"dios_key={key} | Canal administrado por DIOS"[:1024]
    if channel:
        await channel.edit(category=category, topic=topic, overwrites=overwrites)
        return channel, False
    created = await category.create_text_channel(channel_name, topic=topic, overwrites=overwrites)
    return created, True


async def upsert_doc(channel: discord.TextChannel, key: str, title: str, body: str, color: int) -> str:
    marker = f"DIOS_KEY:{key}"
    async for message in channel.history(limit=100):
        if message.author == channel.guild.me and message.embeds:
            footer = message.embeds[0].footer.text or ""
            if marker in footer:
                await message.edit(embed=make_embed(title, body, color, key))
                return "actualizado"
    await channel.send(embed=make_embed(title, body, color, key))
    return "creado"


COMMAND_GROUPS = [
    ("🛡️ ADMINISTRACIÓN Y MODERACIÓN", [
        ("/anunciar", "Publica un anuncio con título y embed en el canal elegido."),
        ("/encuesta", "Publica una encuesta nativa de Discord con opciones para votar."),
        ("/sancionar", "Registra advertencia, timeout, expulsión o baneo según permisos."),
        ("/historial", "Consulta las sanciones registradas de un integrante."),
        ("/reportar", "Envía un reporte privado al equipo de moderación."),
        ("/ticket", "Abre un canal privado de asistencia."),
        ("/cerrar_ticket", "Cierra y bloquea el ticket actual, dejando registro."),
        ("/auditoria", "Muestra las acciones recientes del registro de auditoría de Discord."),
        ("/staff_online", "Lista miembros del staff que aparecen conectados."),
        ("/bloquear_usuario", "Aplica timeout temporal para restringir la participación de un miembro."),
        ("/banear", "Banea permanentemente a un miembro."),
        ("/desbanear", "Revoca un baneo usando el ID de Discord."),
        ("/kickear", "Expulsa a un miembro del servidor."),
        ("/mute", "Silencia por tiempo limitado o de forma permanente."),
        ("/unmute", "Retira un timeout o el rol Muted."),
        ("/advertir", "Registra una advertencia formal."),
        ("/slap", "Envía una interacción amistosa ficticia."),
        ("/limpiar", "Elimina hasta 100 mensajes del canal (staff)."),
    ]),
    ("⚔️ CLANES Y RECLUTAMIENTO", [
        ("/postularse", "Registra una solicitud de ingreso al clan."),
        ("/evaluar", "Guarda una evaluación de combate con puntuación y observaciones."),
        ("/resultado_prueba", "Registra si un aspirante aprobó o no aprobó."),
        ("/ficha", "Consulta datos del miembro, rango, solicitud y sanciones."),
        ("/ascender", "Asigna un rango oficial y retira el rango anterior del clan."),
        ("/descender", "Cambia el rango oficial de un miembro con motivo registrado."),
        ("/mi_rango", "Muestra tu rango y sus permisos generales."),
        ("/miembros", "Muestra el total de integrantes y el conteo por rango."),
        ("/actividad_clan", "Resume la actividad registrada de los últimos siete días."),
        ("/reclutamiento", "Activa o pausa la recepción de postulaciones."),
    ]),
    ("🏆 COMPETENCIAS Y ULTIMATE BATTLEGROUNDS", [
        ("/crear_torneo", "Registra un torneo con modalidad, fecha y cupo."),
        ("/inscribirse", "Inscribe al miembro en un torneo abierto."),
        ("/crear_equipo", "Registra un equipo, su líder y su lista de integrantes."),
        ("/asignar_enfrentamiento", "Programa un duelo entre dos participantes."),
        ("/registrar_victoria", "Guarda el ganador de un enfrentamiento registrado."),
        ("/ranking", "Calcula la clasificación a partir de victorias registradas."),
        ("/estadisticas", "Muestra estadísticas de torneos, duelos y resultados."),
        ("/evento_pvp", "Publica y registra un evento PvP."),
        ("/calendario", "Muestra próximos torneos y eventos cargados en DIOS."),
    ]),
    ("👥 COMUNIDAD Y PARTICIPACIÓN", [
        ("/perfil", "Consulta o actualiza tu perfil de VBK."),
        ("/reputacion", "Reconoce a un integrante; cada usuario puede dar un punto por miembro."),
        ("/felicitar", "Publica un reconocimiento para otro integrante."),
        ("/cumpleaños", "Registra tu cumpleaños sin guardar el año o consulta los próximos."),
        ("/sugerencia", "Presenta una propuesta para la comunidad."),
        ("/votar_sugerencia", "Registra tu voto a favor o en contra de una propuesta."),
        ("/actividad", "Consulta los mensajes registrados de un miembro."),
        ("/presentacion", "Publica y guarda una presentación personalizada."),
    ]),
    ("⚙️ SISTEMA Y AUTOMATIZACIÓN", [
        ("/armar_server", "Crea o actualiza la estructura base de THE VBK RENAISSANCE."),
        ("/actualizar_embeds", "Actualiza los mensajes informativos sin crear toda la estructura."),
        ("/crear_guia_staff", "Crea solamente el canal privado del manual del staff."),
        ("/crear_guia_roles", "Crea solamente la guía pública de rangos y límites."),
        ("/crear_guia_comandos", "Crea solamente el canal público con esta guía de comandos."),
        ("/panel_dios", "Crea o actualiza el panel interactivo privado de administración."),
    ]),
]

COMMAND_GUIDE_PAGES = [
    ("⚜️ DIOS — GUÍA DE COMANDOS | 01 · ADMINISTRACIÓN", "\n".join(f"**`{c}`** — {d}" for c, d in COMMAND_GROUPS[0][1])),
    ("⚔️ DIOS — GUÍA DE COMANDOS | 02 · CLAN Y RECLUTAMIENTO", "\n".join(f"**`{c}`** — {d}" for c, d in COMMAND_GROUPS[1][1])),
    ("🏆 DIOS — GUÍA DE COMANDOS | 03 · COMPETENCIAS", "\n".join(f"**`{c}`** — {d}" for c, d in COMMAND_GROUPS[2][1])),
    ("👥 DIOS — GUÍA DE COMANDOS | 04 · COMUNIDAD", "\n".join(f"**`{c}`** — {d}" for c, d in COMMAND_GROUPS[3][1])),
    ("⚙️ DIOS — GUÍA DE COMANDOS | 05 · SISTEMA", "\n".join(f"**`{c}`** — {d}" for c, d in COMMAND_GROUPS[4][1])),
    ("🤖 DIOS — AUTOMATIZACIONES ACTIVAS", "• Mensajes automáticos de bienvenida y despedida.\n• Detección de mensajes repetidos y spam básico.\n• Registro de actividad mediante mensajes en el servidor.\n• Registro de cambios de roles y permisos de canales.\n• Alertas privadas al staff cuando se modifican roles/canales.\n• Avisos de eventos próximos registrados en DIOS.\n• Resumen de inactividad para revisión del staff.\n\n**Importante:** las automatizaciones necesitan que DIOS permanezca conectado y tenga los permisos correspondientes."),
]

ROLE_LIMITS = [
    ("👑┃Owner", "Máxima autoridad interna del clan. En el servidor de Discord este rol tiene el permiso Administrador, por lo que puede administrar prácticamente toda la configuración. Debe reservarse para la cuenta de máxima confianza."),
    ("⚜️┃Administrator", "Puede gestionar servidor, roles inferiores, canales, registro de auditoría, mensajes, webhooks, miembros, eventos y apodos. No tiene el permiso Administrador global en la configuración del rol."),
    ("🛡️┃Head Moderator", "Puede consultar auditoría, gestionar mensajes e hilos, expulsar miembros, aplicar timeout y administrar apodos. No puede administrar roles ni canales con la configuración base."),
    ("🔨┃Moderator", "Puede gestionar mensajes e hilos, expulsar miembros y aplicar timeout. No puede administrar roles, canales ni la configuración general."),
    ("🧪┃Trial Moderator", "Puede gestionar mensajes y aplicar timeout. Está pensado para tareas supervisadas; no tiene permiso base para expulsar o banear."),
    ("🎉┃Event Manager", "Puede crear y administrar eventos del servidor. No recibe permisos de moderación general por defecto."),
    ("🤝┃Diplomat", "Representa al clan y coordina relaciones. El rol tiene acceso a los espacios diplomáticos y al STAFF HQ según la estructura base, pero no recibe permisos administrativos de Discord."),
    ("⚔️┃Elite Member", "Rango de integrante destacado. No incorpora permisos administrativos adicionales por defecto."),
    ("🗡️┃Member", "Rango de integrante oficial. Puede participar en los canales habilitados para la comunidad."),
    ("🌑┃Trial Member", "Rango de aspirante o miembro en prueba. No incorpora permisos administrativos adicionales por defecto."),
    ("🤖┃Bots", "Rol identificador para cuentas automatizadas. Los permisos efectivos dependen de la configuración individual de cada bot."),
]


class ControlPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    async def show_group(self, interaction: discord.Interaction, index: int) -> None:
        if interaction.guild is None or not isinstance(interaction.user, discord.Member) or not is_staff(interaction.user):
            await interaction.response.send_message("Panel privado para el staff autorizado.", ephemeral=True)
            return
        name, entries = COMMAND_GROUPS[index]
        description = "\n".join(f"**`{command}`**\n{desc}" for command, desc in entries)
        embed = make_embed(name, description, LILAC, f"panel_{index}")
        embed.set_footer(text="DIOS • Seleccioná el comando correspondiente en el menú de aplicaciones.")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(label="Moderación", emoji="🛡️", style=discord.ButtonStyle.secondary, custom_id="dios:panel:moderation", row=0)
    async def moderation(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 0)

    @discord.ui.button(label="Integrantes", emoji="👥", style=discord.ButtonStyle.secondary, custom_id="dios:panel:members", row=0)
    async def members(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 1)

    @discord.ui.button(label="Rangos", emoji="⚜️", style=discord.ButtonStyle.secondary, custom_id="dios:panel:ranks", row=0)
    async def ranks(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 1)

    @discord.ui.button(label="Combates", emoji="⚔️", style=discord.ButtonStyle.primary, custom_id="dios:panel:combat", row=1)
    async def combat(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 2)

    @discord.ui.button(label="Eventos", emoji="🏆", style=discord.ButtonStyle.primary, custom_id="dios:panel:events", row=1)
    async def events(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 2)

    @discord.ui.button(label="Comunidad", emoji="💬", style=discord.ButtonStyle.secondary, custom_id="dios:panel:community", row=1)
    async def community(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 3)

    @discord.ui.button(label="Anuncios", emoji="📣", style=discord.ButtonStyle.secondary, custom_id="dios:panel:announcements", row=2)
    async def announcements(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 0)

    @discord.ui.button(label="Sistema y estadísticas", emoji="⚙️", style=discord.ButtonStyle.success, custom_id="dios:panel:system", row=2)
    async def system(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 4)

    @discord.ui.button(label="Identidad", emoji="🪪", style=discord.ButtonStyle.secondary, custom_id="dios:panel:identity", row=3)
    async def identity(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 5)

    @discord.ui.button(label="Reclutamiento", emoji="📨", style=discord.ButtonStyle.secondary, custom_id="dios:panel:recruitment", row=3)
    async def recruitment(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 6)

    @discord.ui.button(label="Seguridad y datos", emoji="🛡️", style=discord.ButtonStyle.secondary, custom_id="dios:panel:security", row=4)
    async def security_data(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_group(interaction, 7)


async def register_commands(bot: discord.Client, staff_guide_pages=None) -> None:
    """Registra comandos en el árbol del cliente base."""

    @bot.tree.command(name="anunciar", description="Publica un anuncio oficial con embed personalizado")
    @app_commands.guild_only()
    @app_commands.describe(titulo="Título del anuncio", mensaje="Contenido del anuncio", canal="Canal donde publicarlo")
    async def anunciar(interaction: discord.Interaction, titulo: str, mensaje: str, canal: Optional[discord.TextChannel] = None):
        if not await staff_gate(interaction): return
        target = canal or next((c for c in interaction.guild.text_channels if c.topic and "vbk_key=announcements" in c.topic), None)
        if target is None:
            await interaction.response.send_message("No encontré #announcements. Indicá un canal manualmente.", ephemeral=True); return
        if not target.permissions_for(interaction.guild.me).send_messages or not target.permissions_for(interaction.guild.me).embed_links:
            await interaction.response.send_message("DIOS no puede publicar en ese canal. Revisá Enviar mensajes e Insertar enlaces.", ephemeral=True); return
        await target.send(embed=make_embed(f"📣 {clean(titulo, 230)}", clean(mensaje, 3900), GOLD, "announcement"))
        await write_audit(interaction.guild, "Anuncio publicado", interaction.user.mention, target.mention, titulo)
        await interaction.response.send_message(f"✅ Anuncio publicado en {target.mention}.", ephemeral=True)

    @bot.tree.command(name="encuesta", description="Crea una encuesta interactiva de Discord")
    @app_commands.guild_only()
    @app_commands.describe(pregunta="Pregunta principal", opcion_a="Primera opción", opcion_b="Segunda opción", canal="Canal donde publicar")
    async def encuesta(interaction: discord.Interaction, pregunta: str, opcion_a: str, opcion_b: str, canal: Optional[discord.TextChannel] = None):
        if not await staff_gate(interaction): return
        target = canal or interaction.channel
        if not isinstance(target, discord.TextChannel):
            await interaction.response.send_message("Elegí un canal de texto.", ephemeral=True); return
        poll = discord.Poll(question=clean(pregunta, 300), duration=24, multiple=False)
        poll.add_answer(text=clean(opcion_a, 55))
        poll.add_answer(text=clean(opcion_b, 55))
        try:
            await target.send(poll=poll)
        except (discord.Forbidden, discord.HTTPException) as exc:
            await interaction.response.send_message(f"No se pudo publicar la encuesta: `{type(exc).__name__}`. Revisá los permisos.", ephemeral=True); return
        await interaction.response.send_message(f"📊 Encuesta publicada en {target.mention} durante 24 horas.", ephemeral=True)

    @bot.tree.command(name="sancionar", description="Registra y aplica una sanción según el tipo elegido")
    @app_commands.guild_only()
    @app_commands.choices(tipo=[
        app_commands.Choice(name="Advertencia", value="advertencia"),
        app_commands.Choice(name="Timeout", value="timeout"),
        app_commands.Choice(name="Expulsión", value="expulsion"),
        app_commands.Choice(name="Baneo", value="baneo"),
    ])
    async def sancionar(interaction: discord.Interaction, miembro: discord.Member, tipo: app_commands.Choice[str], motivo: str, horas: app_commands.Range[int, 1, 672] = 24):
        if not await staff_gate(interaction): return
        kind = tipo.value
        perms = interaction.user.guild_permissions
        if kind == "advertencia" and not (perms.administrator or perms.manage_messages):
            await interaction.response.send_message("Para emitir advertencias necesitás Administrar mensajes.", ephemeral=True); return
        if kind == "timeout" and not (perms.administrator or perms.moderate_members):
            await interaction.response.send_message("Tu rol no tiene permiso para aplicar timeout.", ephemeral=True); return
        if kind == "expulsion" and not (perms.administrator or perms.kick_members):
            await interaction.response.send_message("Tu rol no tiene permiso para expulsar miembros.", ephemeral=True); return
        if kind == "baneo" and not (perms.administrator or perms.ban_members):
            await interaction.response.send_message("Tu rol no tiene permiso para banear miembros.", ephemeral=True); return
        if miembro.id == interaction.user.id or miembro == interaction.guild.owner:
            await interaction.response.send_message("No se puede aplicar esta acción a ese objetivo.", ephemeral=True); return
        reason = clean(motivo, 800)
        expires = None
        try:
            if kind == "timeout":
                expires_dt = utcnow() + timedelta(hours=horas)
                await miembro.timeout(expires_dt, reason=reason)
                expires = expires_dt.isoformat(timespec="seconds")
            elif kind == "expulsion":
                await miembro.kick(reason=reason)
            elif kind == "baneo":
                await miembro.ban(reason=reason, delete_message_seconds=0)
            await execute("INSERT INTO sanctions(guild_id,target_id,moderator_id,kind,reason,created_at,expires_at) VALUES(?,?,?,?,?,?,?)",
                          (interaction.guild.id, miembro.id, interaction.user.id, kind, reason, stamp(), expires))
            await write_audit(interaction.guild, f"Sanción: {kind}", interaction.user.mention, f"{miembro} ({miembro.id})", reason)
            await interaction.response.send_message(f"✅ Sanción `{kind}` registrada para **{discord.utils.escape_markdown(miembro.display_name)}**.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Discord rechazó la acción. Revisá permisos y jerarquía del rol de DIOS.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.response.send_message(f"No se pudo aplicar la sanción: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="banear", description="Banea permanentemente a un integrante del servidor")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def banear(interaction: discord.Interaction, miembro: discord.Member, motivo: str, notificar: bool = True):
        if not await staff_gate(interaction): return
        actor = interaction.user
        guild = interaction.guild
        bot_member = guild.me or (guild.get_member(bot.user.id) if bot.user else None)
        if not (actor.guild_permissions.administrator or actor.guild_permissions.ban_members):
            await interaction.response.send_message("Necesitás el permiso Banear miembros.", ephemeral=True); return
        if bot_member is None or not bot_member.guild_permissions.ban_members:
            await interaction.response.send_message("DIOS necesita el permiso Banear miembros.", ephemeral=True); return
        allowed, why = _can_act_on_member(actor, miembro, bot_member)
        if not allowed:
            await interaction.response.send_message(why, ephemeral=True); return
        reason = clean(motivo, 800)
        await interaction.response.defer(ephemeral=True, thinking=True)
        if notificar:
            try: await miembro.send(f"Fuiste baneado de **{guild.name}**. Motivo: {reason}")
            except discord.HTTPException: pass
        try:
            await miembro.ban(reason=reason, delete_message_seconds=0)
            await execute("INSERT INTO sanctions(guild_id,target_id,moderator_id,kind,reason,created_at,expires_at) VALUES(?,?,?,?,?,?,NULL)",
                          (guild.id, miembro.id, actor.id, "baneo", reason, stamp()))
            await write_audit(guild, "Baneo permanente", actor.mention, f"{miembro} ({miembro.id})", reason)
            await interaction.followup.send(f"🔨 **Baneo aplicado.** ID: `{miembro.id}` · Motivo: {reason}", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Discord rechazó el baneo. Revisá la jerarquía y el permiso Banear miembros de DIOS.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo completar el baneo: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="desbanear", description="Retira el baneo de un usuario mediante su ID de Discord")
    @app_commands.guild_only()
    @app_commands.default_permissions(ban_members=True)
    async def desbanear(interaction: discord.Interaction, usuario_id: str, motivo: str = "Baneo revocado por el staff"):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.ban_members):
            await interaction.response.send_message("Necesitás el permiso Banear miembros.", ephemeral=True); return
        if not usuario_id.isdigit() or not (17 <= len(usuario_id) <= 20):
            await interaction.response.send_message("Ingresá un ID de Discord válido (17 a 20 dígitos).", ephemeral=True); return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            user = await bot.fetch_user(int(usuario_id))
            await interaction.guild.unban(user, reason=clean(motivo, 800))
            await execute("UPDATE sanctions SET active=0 WHERE guild_id=? AND target_id=? AND kind='baneo' AND active=1",
                          (interaction.guild.id, int(usuario_id)))
            await write_audit(interaction.guild, "Baneo revocado", interaction.user.mention, f"{user} ({user.id})", clean(motivo, 800))
            await interaction.followup.send(f"✅ Se retiró el baneo de **{discord.utils.escape_markdown(str(user))}**.", ephemeral=True)
        except discord.NotFound:
            await interaction.followup.send("Ese usuario no figura entre los baneados.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("DIOS no tiene permiso para gestionar baneos.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo retirar el baneo: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="kickear", description="Expulsa a un integrante del servidor")
    @app_commands.guild_only()
    @app_commands.default_permissions(kick_members=True)
    async def kickear(interaction: discord.Interaction, miembro: discord.Member, motivo: str, notificar: bool = True):
        if not await staff_gate(interaction): return
        actor, guild = interaction.user, interaction.guild
        bot_member = guild.me or (guild.get_member(bot.user.id) if bot.user else None)
        if not (actor.guild_permissions.administrator or actor.guild_permissions.kick_members):
            await interaction.response.send_message("Necesitás el permiso Expulsar miembros.", ephemeral=True); return
        if bot_member is None or not bot_member.guild_permissions.kick_members:
            await interaction.response.send_message("DIOS necesita el permiso Expulsar miembros.", ephemeral=True); return
        allowed, why = _can_act_on_member(actor, miembro, bot_member)
        if not allowed:
            await interaction.response.send_message(why, ephemeral=True); return
        reason = clean(motivo, 800)
        await interaction.response.defer(ephemeral=True, thinking=True)
        if notificar:
            try: await miembro.send(f"Fuiste expulsado de **{guild.name}**. Podés volver a ingresar con una invitación válida. Motivo: {reason}")
            except discord.HTTPException: pass
        try:
            await miembro.kick(reason=reason)
            await execute("INSERT INTO sanctions(guild_id,target_id,moderator_id,kind,reason,created_at,expires_at) VALUES(?,?,?,?,?,?,NULL)",
                          (guild.id, miembro.id, actor.id, "expulsion", reason, stamp()))
            await write_audit(guild, "Expulsión aplicada", actor.mention, f"{miembro} ({miembro.id})", reason)
            await interaction.followup.send(f"✅ {discord.utils.escape_markdown(miembro.display_name)} fue expulsado. Motivo: {reason}", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Discord rechazó la expulsión. Revisá la jerarquía y el permiso de DIOS.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo expulsar: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="mute", description="Silencia temporalmente o permanentemente a un integrante")
    @app_commands.guild_only()
    @app_commands.choices(duracion=[
        app_commands.Choice(name="1 hora", value="1h"),
        app_commands.Choice(name="6 horas", value="6h"),
        app_commands.Choice(name="12 horas", value="12h"),
        app_commands.Choice(name="1 día", value="1d"),
        app_commands.Choice(name="7 días", value="7d"),
        app_commands.Choice(name="14 días", value="14d"),
        app_commands.Choice(name="28 días (máximo Discord)", value="28d"),
        app_commands.Choice(name="Permanente (rol Muted)", value="permanente"),
    ])
    async def mute(interaction: discord.Interaction, miembro: discord.Member, duracion: app_commands.Choice[str], motivo: str):
        if not await staff_gate(interaction): return
        actor, guild = interaction.user, interaction.guild
        bot_member = guild.me or (guild.get_member(bot.user.id) if bot.user else None)
        reason = clean(motivo, 800)
        if duracion.value == "permanente":
            if not (actor.guild_permissions.administrator or actor.guild_permissions.manage_roles):
                await interaction.response.send_message("Para un silencio permanente necesitás Administrar roles.", ephemeral=True); return
            if bot_member is None or not bot_member.guild_permissions.manage_roles:
                await interaction.response.send_message("DIOS necesita Administrar roles para crear y asignar el rol Muted.", ephemeral=True); return
        else:
            if not (actor.guild_permissions.administrator or actor.guild_permissions.moderate_members):
                await interaction.response.send_message("Necesitás Moderar miembros para aplicar un mute temporal.", ephemeral=True); return
            if bot_member is None or not bot_member.guild_permissions.moderate_members:
                await interaction.response.send_message("DIOS necesita Moderar miembros para aplicar el mute temporal.", ephemeral=True); return
        if bot_member is None:
            await interaction.response.send_message("No pude identificar el rol de DIOS.", ephemeral=True); return
        allowed, why = _can_act_on_member(actor, miembro, bot_member)
        if not allowed:
            await interaction.response.send_message(why, ephemeral=True); return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            expires = None
            if duracion.value == "permanente":
                role = await _get_or_create_muted_role(guild)
                if role >= bot_member.top_role:
                    await interaction.followup.send("El rol Muted debe estar por debajo del rol más alto de DIOS.", ephemeral=True); return
                await _apply_muted_overwrites(guild, role)
                await miembro.add_roles(role, reason=reason)
                kind = "mute_permanente"
                label = "permanentemente (rol Muted)"
            else:
                hours = {"1h": 1, "6h": 6, "12h": 12, "1d": 24, "7d": 168, "14d": 336, "28d": 672}[duracion.value]
                expires_dt = utcnow() + timedelta(hours=hours)
                await miembro.timeout(expires_dt, reason=reason)
                expires = expires_dt.isoformat(timespec="seconds")
                kind = "mute_temporal"
                label = f"durante {hours} horas"
            await execute("INSERT INTO sanctions(guild_id,target_id,moderator_id,kind,reason,created_at,expires_at) VALUES(?,?,?,?,?,?,?)",
                          (guild.id, miembro.id, actor.id, kind, reason, stamp(), expires))
            await write_audit(guild, "Silencio aplicado", actor.mention, miembro.mention, f"Duración: {label} · Motivo: {reason}")
            await interaction.followup.send(f"🔇 {miembro.mention} quedó silenciado **{label}**. Motivo: {reason}", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Discord rechazó el mute. Revisá jerarquía, permisos y los canales del servidor.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo completar el mute: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="unmute", description="Retira el silencio temporal o permanente de un integrante")
    @app_commands.guild_only()
    async def unmute(interaction: discord.Interaction, miembro: discord.Member, motivo: str = "Silencio retirado por el staff"):
        if not await staff_gate(interaction): return
        actor, guild = interaction.user, interaction.guild
        bot_member = guild.me or (guild.get_member(bot.user.id) if bot.user else None)
        if bot_member is None:
            await interaction.response.send_message("No pude identificar el rol de DIOS.", ephemeral=True); return
        muted_role = discord.utils.get(guild.roles, name=MUTED_ROLE_NAME)
        has_role = bool(muted_role and muted_role in miembro.roles)
        has_timeout = miembro.is_timed_out()
        if not has_role and not has_timeout:
            await interaction.response.send_message(f"{miembro.mention} no tiene un silencio activo.", ephemeral=True); return
        if has_role and not (actor.guild_permissions.administrator or actor.guild_permissions.manage_roles):
            await interaction.response.send_message("Necesitás Administrar roles para retirar el silencio permanente.", ephemeral=True); return
        if has_timeout and not (actor.guild_permissions.administrator or actor.guild_permissions.moderate_members):
            await interaction.response.send_message("Necesitás Moderar miembros para retirar el timeout.", ephemeral=True); return
        if has_role and not bot_member.guild_permissions.manage_roles:
            await interaction.response.send_message("DIOS necesita Administrar roles para retirar Muted.", ephemeral=True); return
        if has_timeout and not bot_member.guild_permissions.moderate_members:
            await interaction.response.send_message("DIOS necesita Moderar miembros para quitar el timeout.", ephemeral=True); return
        if miembro.top_role >= bot_member.top_role and miembro.id != guild.owner_id:
            await interaction.response.send_message("El rol más alto del integrante está por encima del rol de DIOS.", ephemeral=True); return
        if miembro.top_role >= actor.top_role and actor.id != guild.owner_id:
            await interaction.response.send_message("Tu rol debe estar por encima del integrante que querés desilenciar.", ephemeral=True); return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            if has_role:
                await miembro.remove_roles(muted_role, reason=clean(motivo, 800))
            if has_timeout:
                await miembro.timeout(None, reason=clean(motivo, 800))
            await execute("UPDATE sanctions SET active=0 WHERE guild_id=? AND target_id=? AND kind IN ('mute_permanente','mute_temporal','timeout') AND active=1",
                          (guild.id, miembro.id))
            await write_audit(guild, "Silencio retirado", actor.mention, miembro.mention, clean(motivo, 800))
            await interaction.followup.send(f"🔊 Se retiró el silencio de {miembro.mention}.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("Discord rechazó la acción. Revisá los permisos y la jerarquía de DIOS.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo retirar el silencio: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="advertir", description="Registra una advertencia formal para un integrante")
    @app_commands.guild_only()
    async def advertir(interaction: discord.Interaction, miembro: discord.Member, motivo: str, notificar: bool = True):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.manage_messages):
            await interaction.response.send_message("Necesitás Administrar mensajes para emitir advertencias.", ephemeral=True); return
        reason = clean(motivo, 800)
        await execute("INSERT INTO sanctions(guild_id,target_id,moderator_id,kind,reason,created_at,expires_at) VALUES(?,?,?,?,?,?,NULL)",
                      (interaction.guild.id, miembro.id, interaction.user.id, "advertencia", reason, stamp()))
        await write_audit(interaction.guild, "Advertencia emitida", interaction.user.mention, miembro.mention, reason)
        if notificar:
            try: await miembro.send(f"Recibiste una advertencia en **{interaction.guild.name}**. Motivo: {reason}")
            except discord.HTTPException: pass
        await interaction.response.send_message(f"⚠️ Advertencia registrada para {miembro.mention}. Motivo: {reason}", ephemeral=True)

    @bot.tree.command(name="slap", description="Envía un slap amistoso y ficticio a otro miembro")
    @app_commands.guild_only()
    async def slap(interaction: discord.Interaction, miembro: discord.Member):
        if miembro.bot:
            await interaction.response.send_message("DIOS esquivó el slap. 🤖", allowed_mentions=discord.AllowedMentions.none()); return
        await interaction.response.send_message(
            f"👋 *{discord.utils.escape_markdown(interaction.user.display_name)} le da un slap amistoso y totalmente ficticio a {discord.utils.escape_markdown(miembro.display_name)}.*",
            allowed_mentions=discord.AllowedMentions.none(),
        )

    @bot.tree.command(name="limpiar", description="Elimina mensajes recientes del canal actual (staff)")
    @app_commands.guild_only()
    async def limpiar(interaction: discord.Interaction, cantidad: app_commands.Range[int, 1, 100]):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.manage_messages):
            await interaction.response.send_message("Necesitás Administrar mensajes.", ephemeral=True); return
        bot_member = interaction.guild.me
        if bot_member is None or not bot_member.guild_permissions.manage_messages:
            await interaction.response.send_message("DIOS necesita Administrar mensajes.", ephemeral=True); return
        if not isinstance(interaction.channel, (discord.TextChannel, discord.Thread)):
            await interaction.response.send_message("Este comando solo funciona en canales de texto o hilos.", ephemeral=True); return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            deleted = await interaction.channel.purge(limit=cantidad, reason=f"Limpieza solicitada por {interaction.user}")
            await write_audit(interaction.guild, "Mensajes eliminados", interaction.user.mention, interaction.channel.mention, f"Cantidad: {len(deleted)}")
            await interaction.followup.send(f"🧹 Se eliminaron **{len(deleted)} mensajes**.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("DIOS no tiene permiso para administrar mensajes en este canal.", ephemeral=True)
        except discord.HTTPException as exc:
            await interaction.followup.send(f"No se pudo limpiar el canal: `{type(exc).__name__}`.", ephemeral=True)

    @bot.tree.command(name="historial", description="Consulta el historial de sanciones de un integrante")
    @app_commands.guild_only()
    async def historial(interaction: discord.Interaction, miembro: discord.Member):
        if not await staff_gate(interaction): return
        rows = await fetchall("SELECT * FROM sanctions WHERE guild_id=? AND target_id=? ORDER BY id DESC LIMIT 10", (interaction.guild.id, miembro.id))
        if not rows:
            await interaction.response.send_message(f"✅ **{miembro.display_name}** no tiene sanciones registradas en DIOS.", ephemeral=True); return
        lines = [f"**#{r['id']} · {r['kind']}** — {fmt_date(r['created_at'])}\nMotivo: {r['reason']}\nResponsable: <@{r['moderator_id']}>" for r in rows]
        await interaction.response.send_message(embed=make_embed(f"📂 Historial de {miembro.display_name}", "\n\n".join(lines), LILAC, "history"), ephemeral=True)

    @bot.tree.command(name="reportar", description="Envía un reporte privado al equipo de moderación")
    @app_commands.guild_only()
    async def reportar(interaction: discord.Interaction, miembro: discord.Member, motivo: str, evidencia: Optional[str] = None):
        details = clean(motivo, 700) + (f"\n**Evidencia/enlace:** {clean(evidencia, 300)}" if evidencia else "")
        report_id = await execute("INSERT INTO reports(guild_id,reporter_id,target_id,details,created_at) VALUES(?,?,?,?,?)",
                                  (interaction.guild.id, interaction.user.id, miembro.id, details, stamp()))
        await send_staff_log(interaction.guild, f"🚨 Reporte #{report_id}", f"**Reportó:** {interaction.user.mention}\n**Miembro señalado:** {miembro.mention}\n{details}")
        await interaction.response.send_message("📨 Tu reporte quedó registrado y fue enviado al espacio privado del staff. Gracias por informar.", ephemeral=True)

    @bot.tree.command(name="ticket", description="Abre un canal privado de asistencia")
    @app_commands.guild_only()
    async def ticket(interaction: discord.Interaction, asunto: str):
        guild = interaction.guild
        opened = await fetchone("SELECT channel_id FROM tickets WHERE guild_id=? AND user_id=? AND status='abierto'", (guild.id, interaction.user.id))
        if opened:
            existing = guild.get_channel(opened['channel_id'])
            if existing:
                await interaction.response.send_message(f"Ya tenés un ticket abierto: {existing.mention}.", ephemeral=True); return
        category_name = "╭・✦ SUPPORT"
        category = discord.utils.get(guild.categories, name=category_name)
        staff_roles = [r for r in guild.roles if r.name in STAFF_NAMES]
        if category is None:
            overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False)}
            for role in staff_roles:
                overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
            category = await guild.create_category(category_name, overwrites=overwrites)
        name = f"ticket-{interaction.user.name}".lower().replace(" ", "-")[:80]
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            interaction.user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
        }
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
        channel = await category.create_text_channel(name, topic=f"ticket_owner={interaction.user.id} | {clean(asunto, 150)}", overwrites=overwrites)
        ticket_id = await execute("INSERT INTO tickets(guild_id,channel_id,user_id,subject,opened_at) VALUES(?,?,?,?,?)",
                                  (guild.id, channel.id, interaction.user.id, clean(asunto, 200), stamp()))
        await channel.send(embed=make_embed(f"🎫 Ticket #{ticket_id}", f"**Solicitante:** {interaction.user.mention}\n**Asunto:** {clean(asunto, 300)}\n\nDescribí aquí lo que necesitás. El staff responderá cuando esté disponible.", LILAC, "ticket"))
        await interaction.response.send_message(f"✅ Tu ticket privado está listo: {channel.mention}.", ephemeral=True)

    @bot.tree.command(name="cerrar_ticket", description="Cierra y bloquea el ticket actual")
    @app_commands.guild_only()
    async def cerrar_ticket(interaction: discord.Interaction, motivo: str = "Solicitud resuelta"):
        row = await fetchone("SELECT * FROM tickets WHERE guild_id=? AND channel_id=? AND status='abierto'", (interaction.guild.id, interaction.channel_id))
        if not row:
            await interaction.response.send_message("Este canal no tiene un ticket abierto registrado.", ephemeral=True); return
        if interaction.user.id != row['user_id'] and not is_staff(interaction.user):
            await interaction.response.send_message("Solo quien abrió el ticket o el staff puede cerrarlo.", ephemeral=True); return
        await execute("UPDATE tickets SET status='cerrado',closed_at=? WHERE id=?", (stamp(), row['id']))
        await interaction.response.send_message(f"🔒 Ticket cerrado. Motivo: {clean(motivo, 400)}")
        try:
            await interaction.channel.set_permissions(interaction.guild.get_member(row['user_id']), send_messages=False)
            await interaction.channel.edit(name=f"cerrado-{interaction.channel.name}"[:95])
        except (discord.Forbidden, discord.HTTPException):
            pass

    @bot.tree.command(name="auditoria", description="Consulta las acciones recientes del registro de auditoría")
    @app_commands.guild_only()
    async def auditoria(interaction: discord.Interaction, cantidad: app_commands.Range[int, 1, 15] = 8):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.view_audit_log):
            await interaction.response.send_message("Tu rol no tiene permiso para ver el registro de auditoría de Discord.", ephemeral=True); return
        lines = []
        try:
            async for entry in interaction.guild.audit_logs(limit=cantidad):
                actor = str(entry.user) if entry.user else "Desconocido"
                target = str(entry.target) if entry.target else "—"
                reason = entry.reason or "Sin motivo indicado"
                lines.append(f"**{entry.action.name}** · {fmt_date(entry.created_at.isoformat())}\nResponsable: {actor}\nObjetivo: {target}\nMotivo: {reason[:180]}")
        except discord.Forbidden:
            await interaction.response.send_message("DIOS necesita el permiso Ver registro de auditoría.", ephemeral=True); return
        await interaction.response.send_message(embed=make_embed("🧾 REGISTRO DE AUDITORÍA", "\n\n".join(lines) or "No hay acciones recientes disponibles.", LILAC, "audit"), ephemeral=True)

    @bot.tree.command(name="staff_online", description="Muestra qué miembros del staff aparecen conectados")
    @app_commands.guild_only()
    async def staff_online(interaction: discord.Interaction):
        if not await staff_gate(interaction): return
        online = [m for m in interaction.guild.members if m.status != discord.Status.offline and any(r.name in STAFF_NAMES for r in m.roles)]
        if online:
            body = "\n".join(f"• {m.mention} — {', '.join(r.name for r in m.roles if r.name in STAFF_NAMES)}" for m in online[:30])
        else:
            body = "No hay miembros del staff que aparezcan conectados, o Discord no está enviando estados de presencia."
        await interaction.response.send_message(embed=make_embed("🟢 STAFF DISPONIBLE", body, LILAC, "staff_online"), ephemeral=True)

    @bot.tree.command(name="bloquear_usuario", description="Aplica un timeout temporal para restringir la participación")
    @app_commands.guild_only()
    async def bloquear_usuario(interaction: discord.Interaction, miembro: discord.Member, horas: app_commands.Range[int, 1, 672], motivo: str):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.moderate_members):
            await interaction.response.send_message("Tu rango no tiene permiso para aplicar timeout.", ephemeral=True); return
        if miembro == interaction.guild.owner or miembro.id == interaction.user.id:
            await interaction.response.send_message("Ese miembro no puede ser bloqueado mediante este comando.", ephemeral=True); return
        expires = utcnow() + timedelta(hours=horas)
        try:
            await miembro.timeout(expires, reason=clean(motivo, 800))
            await execute("INSERT INTO sanctions(guild_id,target_id,moderator_id,kind,reason,created_at,expires_at) VALUES(?,?,?,?,?,?,?)",
                          (interaction.guild.id, miembro.id, interaction.user.id, "timeout", clean(motivo,800), stamp(), expires.isoformat()))
            await write_audit(interaction.guild, "Miembro bloqueado temporalmente", interaction.user.mention, miembro.mention, f"Duración: {horas} h · {motivo}")
            await interaction.response.send_message(f"🔒 {miembro.mention} quedó con timeout durante **{horas} horas**.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Discord rechazó la acción. Revisá permisos y jerarquía.", ephemeral=True)

    @bot.tree.command(name="postularse", description="Registra una solicitud para entrar al clan VBK")
    @app_commands.guild_only()
    async def postularse(interaction: discord.Interaction, usuario_roblox: str, estilo: str, motivacion: str):
        state = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key='recruitment_open'", (interaction.guild.id,))
        if state and state['value'] == '0':
            await interaction.response.send_message("📪 Las postulaciones están pausadas por el momento.", ephemeral=True); return
        pending = await fetchone("SELECT id FROM applications WHERE guild_id=? AND user_id=? AND status='pendiente'", (interaction.guild.id, interaction.user.id))
        if pending:
            await interaction.response.send_message(f"Ya tenés una postulación pendiente: **#{pending['id']}**.", ephemeral=True); return
        app_id = await execute("INSERT INTO applications(guild_id,user_id,roblox,style,motivation,created_at,updated_at) VALUES(?,?,?,?,?,?,?)",
                               (interaction.guild.id, interaction.user.id, clean(usuario_roblox, 100), clean(estilo, 150), clean(motivacion, 800), stamp(), stamp()))
        await send_staff_log(interaction.guild, f"📨 Nueva postulación #{app_id}", f"**Aspirante:** {interaction.user.mention}\n**Roblox:** {clean(usuario_roblox,100)}\n**Estilo:** {clean(estilo,150)}\n**Motivación:** {clean(motivacion,700)}")
        await interaction.response.send_message(f"✅ Tu postulación quedó registrada con el número **#{app_id}**. El staff la revisará.", ephemeral=True)

    @bot.tree.command(name="evaluar", description="Registra una evaluación de combate de un aspirante")
    @app_commands.guild_only()
    async def evaluar(interaction: discord.Interaction, miembro: discord.Member, puntuacion: app_commands.Range[int, 0, 10], observaciones: str):
        if not await staff_gate(interaction): return
        evaluation_id = await execute("INSERT INTO evaluations(guild_id,user_id,evaluator_id,score,notes,created_at) VALUES(?,?,?,?,?,?)",
                                      (interaction.guild.id, miembro.id, interaction.user.id, puntuacion, clean(observaciones,700), stamp()))
        await write_audit(interaction.guild, "Evaluación registrada", interaction.user.mention, miembro.mention, f"Puntuación {puntuacion}/10 · {observaciones}")
        await interaction.response.send_message(f"✅ Evaluación **#{evaluation_id}** guardada para {miembro.mention}: **{puntuacion}/10**.", ephemeral=True)

    @bot.tree.command(name="resultado_prueba", description="Registra si un aspirante aprobó o no aprobó")
    @app_commands.guild_only()
    @app_commands.choices(resultado=[app_commands.Choice(name="Aprobado", value="aprobado"), app_commands.Choice(name="No aprobado", value="no_aprobado")])
    async def resultado_prueba(interaction: discord.Interaction, miembro: discord.Member, resultado: app_commands.Choice[str], comentarios: str = "Sin comentarios adicionales"):
        if not await staff_gate(interaction): return
        app = await fetchone("SELECT id FROM applications WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 1", (interaction.guild.id, miembro.id))
        if not app:
            await interaction.response.send_message("Ese miembro todavía no tiene una postulación registrada con `/postularse`.", ephemeral=True); return
        await execute("UPDATE applications SET status=?,updated_at=? WHERE id=?", (resultado.value, stamp(), app['id']))
        assigned = ""
        if resultado.value == "aprobado":
            role = get_role(interaction.guild, "🌑┃Trial Member")
            if role and role < interaction.guild.me.top_role and role not in miembro.roles:
                try:
                    await miembro.add_roles(role, reason="Resultado aprobado en proceso de reclutamiento")
                    assigned = " Se asignó el rango Trial Member."
                except discord.Forbidden:
                    assigned = " No se pudo asignar el rango automáticamente; revisá la jerarquía del bot."
        await write_audit(interaction.guild, f"Prueba {resultado.value}", interaction.user.mention, miembro.mention, comentarios)
        await interaction.response.send_message(f"Resultado registrado para {miembro.mention}: **{resultado.name}**.{assigned}", ephemeral=True)

    @bot.tree.command(name="ficha", description="Consulta la ficha de un integrante del clan")
    @app_commands.guild_only()
    async def ficha(interaction: discord.Interaction, miembro: discord.Member):
        if not await staff_gate(interaction): return
        app = await fetchone("SELECT * FROM applications WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 1", (interaction.guild.id, miembro.id))
        sanctions = await fetchone("SELECT COUNT(*) AS total FROM sanctions WHERE guild_id=? AND target_id=?", (interaction.guild.id, miembro.id))
        evals = await fetchall("SELECT score,notes,created_at FROM evaluations WHERE guild_id=? AND user_id=? ORDER BY id DESC LIMIT 3", (interaction.guild.id, miembro.id))
        rank = ", ".join(r.name for r in clan_roles(miembro)) or "Sin rango VBK asignado"
        body = f"**Discord:** {miembro.mention}\n**Ingreso:** {fmt_date(miembro.joined_at.isoformat()) if miembro.joined_at else 'No disponible'}\n**Rango:** {rank}\n**Sanciones registradas:** {sanctions['total'] if sanctions else 0}\n"
        if app: body += f"**Postulación:** #{app['id']} · {app['status']}\n**Roblox:** {app['roblox']}\n**Estilo:** {app['style']}\n"
        if evals: body += "\n**Últimas evaluaciones:**\n" + "\n".join(f"• {e['score']}/10 — {e['notes'][:120]}" for e in evals)
        await interaction.response.send_message(embed=make_embed(f"📋 FICHA VBK · {miembro.display_name}", body, LILAC, "member_file"), ephemeral=True)

    @bot.tree.command(name="ascender", description="Asigna un nuevo rango oficial a un integrante")
    @app_commands.guild_only()
    async def ascender(interaction: discord.Interaction, miembro: discord.Member, rango: discord.Role, motivo: str):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.manage_roles):
            await interaction.response.send_message("Para cambiar rangos necesitás Administrar roles.", ephemeral=True); return
        if rango.name == ROLE_NAMES[0] and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("El rango Owner solo puede asignarlo el propietario real del servidor.", ephemeral=True); return
        if rango.name == ROLE_NAMES[1] and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("El rango Administrator solo puede asignarlo el propietario real del servidor.", ephemeral=True); return
        if rango.name not in ROLE_NAMES[:10]:
            await interaction.response.send_message("Elegí uno de los rangos oficiales definidos por VBK.", ephemeral=True); return
        if rango >= interaction.guild.me.top_role:
            await interaction.response.send_message("El rango elegido está por encima del rol de DIOS. Mové el rol del bot más arriba.", ephemeral=True); return
        old = clan_roles(miembro)
        try:
            if old: await miembro.remove_roles(*old, reason=f"Cambio de rango: {motivo}")
            await miembro.add_roles(rango, reason=f"Ascenso VBK: {motivo}")
            await write_audit(interaction.guild, "Ascenso de rango", interaction.user.mention, miembro.mention, f"Nuevo rango: {rango.name} · {motivo}")
            await interaction.response.send_message(f"⚜️ {miembro.mention} recibió el rango **{rango.name}**.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Discord rechazó el cambio. Revisá Administrar roles y la jerarquía.", ephemeral=True)

    @bot.tree.command(name="descender", description="Cambia el rango de un integrante con motivo registrado")
    @app_commands.guild_only()
    async def descender(interaction: discord.Interaction, miembro: discord.Member, rango: discord.Role, motivo: str):
        if not await staff_gate(interaction): return
        if not (interaction.user.guild_permissions.administrator or interaction.user.guild_permissions.manage_roles):
            await interaction.response.send_message("Para cambiar rangos necesitás Administrar roles.", ephemeral=True); return
        if rango.name == ROLE_NAMES[1] and interaction.user.id != interaction.guild.owner_id:
            await interaction.response.send_message("El rango Administrator solo puede asignarlo el propietario real del servidor.", ephemeral=True); return
        if rango.name not in ROLE_NAMES[1:10]:
            await interaction.response.send_message("Elegí un rango oficial inferior; el bot no asigna Owner mediante este comando.", ephemeral=True); return
        if rango >= interaction.guild.me.top_role:
            await interaction.response.send_message("El rango elegido está por encima del rol de DIOS.", ephemeral=True); return
        old = clan_roles(miembro)
        try:
            if old: await miembro.remove_roles(*old, reason=f"Cambio de rango: {motivo}")
            await miembro.add_roles(rango, reason=f"Descenso VBK: {motivo}")
            await write_audit(interaction.guild, "Descenso de rango", interaction.user.mention, miembro.mention, f"Nuevo rango: {rango.name} · {motivo}")
            await interaction.response.send_message(f"↘️ El rango de {miembro.mention} ahora es **{rango.name}**.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("Discord rechazó el cambio. Revisá Administrar roles y la jerarquía.", ephemeral=True)

    @bot.tree.command(name="mi_rango", description="Consulta tu rango y sus responsabilidades")
    @app_commands.guild_only()
    async def mi_rango(interaction: discord.Interaction):
        ranks = clan_roles(interaction.user)
        if not ranks:
            await interaction.response.send_message("Todavía no tenés un rango oficial de VBK asignado.", ephemeral=True); return
        rank = ranks[0]
        await interaction.response.send_message(embed=make_embed("⚜️ TU RANGO VBK", f"**Rango:** {rank.mention}\n**Posición:** {ROLE_NAMES.index(rank.name)+1} de {len(ROLE_NAMES)}\n\nConsultá `#role-guide` para conocer la jerarquía y `#role-limits` para revisar los permisos.", LILAC, "my_rank"), ephemeral=True)

    @bot.tree.command(name="miembros", description="Muestra integrantes y cantidad por rango")
    @app_commands.guild_only()
    async def miembros(interaction: discord.Interaction):
        guild = interaction.guild
        if not guild.chunked:
            try: await guild.chunk(cache=True)
            except discord.HTTPException: pass
        lines = [f"**Total de miembros:** {guild.member_count or len(guild.members)}"]
        for name in ROLE_NAMES:
            role = get_role(guild, name)
            if role: lines.append(f"{name}: **{len(role.members)}**")
        await interaction.response.send_message(embed=make_embed("👥 CENSO DE THE VBK RENAISSANCE", "\n".join(lines), LILAC, "members"), ephemeral=True)

    @bot.tree.command(name="actividad_clan", description="Resume la actividad registrada durante los últimos siete días")
    @app_commands.guild_only()
    async def actividad_clan(interaction: discord.Interaction):
        since = (utcnow().date() - timedelta(days=6)).isoformat()
        rows = await fetchall("SELECT user_id,SUM(messages) AS total FROM activity_daily WHERE guild_id=? AND day>=? GROUP BY user_id ORDER BY total DESC LIMIT 10", (interaction.guild.id, since))
        total = await fetchone("SELECT SUM(messages) AS total FROM activity_daily WHERE guild_id=? AND day>=?", (interaction.guild.id, since))
        body = f"**Mensajes registrados:** {total['total'] or 0 if total else 0}\n\n**Integrantes más activos:**\n" + ("\n".join(f"{i}. <@{r['user_id']}> — **{r['total']}** mensajes" for i,r in enumerate(rows,1)) if rows else "Sin actividad registrada todavía.")
        await interaction.response.send_message(embed=make_embed("📈 ACTIVIDAD DEL CLAN · 7 DÍAS", body, LILAC, "clan_activity"), ephemeral=True)

    @bot.tree.command(name="reclutamiento", description="Activa o pausa la recepción de postulaciones")
    @app_commands.guild_only()
    async def reclutamiento(interaction: discord.Interaction, abierto: bool):
        if not await staff_gate(interaction): return
        await execute("INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value", (interaction.guild.id, "recruitment_open", "1" if abierto else "0"))
        status = "abierto" if abierto else "pausado"
        await write_audit(interaction.guild, "Estado de reclutamiento", interaction.user.mention, "Sistema VBK", status)
        await interaction.response.send_message(f"📨 El reclutamiento quedó **{status}**.", ephemeral=True)

    @bot.tree.command(name="crear_torneo", description="Registra un torneo con modalidad, fecha y cupo")
    @app_commands.guild_only()
    async def crear_torneo(interaction: discord.Interaction, nombre: str, modalidad: str, fecha_iso: str, cupo: app_commands.Range[int, 2, 128] = 16):
        if not await staff_gate(interaction): return
        try: dt = parse_date(fecha_iso)
        except ValueError:
            await interaction.response.send_message("La fecha debe estar en formato ISO, por ejemplo `2027-01-20 20:00` o `2027-01-20T20:00:00-03:00`.", ephemeral=True); return
        if dt <= utcnow():
            await interaction.response.send_message("La fecha del torneo debe estar en el futuro.", ephemeral=True); return
        tournament_id = await execute("INSERT INTO tournaments(guild_id,name,mode,event_at,capacity,creator_id,created_at) VALUES(?,?,?,?,?,?,?)", (interaction.guild.id, clean(nombre,100), clean(modalidad,100), dt.isoformat(), cupo, interaction.user.id, stamp()))
        body = f"**Torneo #{tournament_id}: {clean(nombre,150)}**\n**Modalidad:** {clean(modalidad,120)}\n**Fecha:** {discord.utils.format_dt(dt,style='F')}\n**Cupo:** {cupo} participantes\n\nUsá `/inscribirse` con el ID **{tournament_id}** para anotarte."
        target = next((c for c in interaction.guild.text_channels if c.topic and "vbk_key=tournaments" in c.topic), None)
        if target: await target.send(embed=make_embed("🏆 NUEVO TORNEO", body, GOLD, f"tournament_{tournament_id}"))
        await interaction.response.send_message(f"✅ Torneo **#{tournament_id}** registrado. {target.mention if target else ''}", ephemeral=True)

    @bot.tree.command(name="inscribirse", description="Te inscribe en un torneo abierto")
    @app_commands.guild_only()
    async def inscribirse(interaction: discord.Interaction, torneo_id: int):
        tournament = await fetchone("SELECT * FROM tournaments WHERE id=? AND guild_id=?", (torneo_id, interaction.guild.id))
        if not tournament or tournament['status'] != 'abierto':
            await interaction.response.send_message("No encontré un torneo abierto con ese ID.", ephemeral=True); return
        count = await fetchone("SELECT COUNT(*) AS total FROM tournament_signups WHERE tournament_id=?", (torneo_id,))
        if tournament['capacity'] and count['total'] >= tournament['capacity']:
            await interaction.response.send_message("El cupo de ese torneo ya está completo.", ephemeral=True); return
        try:
            await execute("INSERT INTO tournament_signups(tournament_id,user_id,created_at) VALUES(?,?,?)", (torneo_id, interaction.user.id, stamp()))
        except Exception:
            await interaction.response.send_message("Ya estás inscripto en ese torneo.", ephemeral=True); return
        await interaction.response.send_message(f"✅ Te inscribiste en **{tournament['name']}** (#{torneo_id}).", ephemeral=True)

    @bot.tree.command(name="crear_equipo", description="Registra un equipo, líder e integrantes")
    @app_commands.guild_only()
    async def crear_equipo(interaction: discord.Interaction, nombre: str, integrantes: str):
        if not await staff_gate(interaction): return
        team_id = await execute("INSERT INTO teams(guild_id,name,leader_id,roster,created_at) VALUES(?,?,?,?,?)", (interaction.guild.id, clean(nombre,100), interaction.user.id, clean(integrantes,700), stamp()))
        await interaction.response.send_message(embed=make_embed(f"⚔️ EQUIPO REGISTRADO · #{team_id}", f"**Nombre:** {clean(nombre,150)}\n**Líder:** {interaction.user.mention}\n**Integrantes:** {clean(integrantes,700)}", LILAC, f"team_{team_id}"))

    @bot.tree.command(name="asignar_enfrentamiento", description="Programa un enfrentamiento entre dos miembros")
    @app_commands.guild_only()
    async def asignar_enfrentamiento(interaction: discord.Interaction, jugador_1: discord.Member, jugador_2: discord.Member, fecha_iso: str, torneo_id: Optional[int] = None):
        if not await staff_gate(interaction): return
        if jugador_1.id == jugador_2.id:
            await interaction.response.send_message("Elegí dos participantes diferentes.", ephemeral=True); return
        try: dt = parse_date(fecha_iso)
        except ValueError:
            await interaction.response.send_message("Usá fecha ISO, por ejemplo `2027-01-20 20:00`.", ephemeral=True); return
        if torneo_id is not None:
            tournament = await fetchone("SELECT id FROM tournaments WHERE id=? AND guild_id=?", (torneo_id, interaction.guild.id))
            if not tournament:
                await interaction.response.send_message("No existe ese ID de torneo.", ephemeral=True); return
        match_id = await execute("INSERT INTO matches(guild_id,tournament_id,player1_id,player2_id,scheduled_at,created_at) VALUES(?,?,?,?,?,?)", (interaction.guild.id, torneo_id, jugador_1.id, jugador_2.id, dt.isoformat(), stamp()))
        await interaction.response.send_message(embed=make_embed(f"⚔️ ENFRENTAMIENTO #{match_id}", f"**{jugador_1.mention}** vs **{jugador_2.mention}**\n**Fecha:** {discord.utils.format_dt(dt,style='F')}\n**Torneo:** {torneo_id or 'Amistoso / independiente'}\n\nAl terminar, registrá el resultado con `/registrar_victoria`.", LILAC, f"match_{match_id}"))

    @bot.tree.command(name="registrar_victoria", description="Guarda el resultado de un enfrentamiento")
    @app_commands.guild_only()
    async def registrar_victoria(interaction: discord.Interaction, enfrentamiento_id: int, ganador: discord.Member):
        if not await staff_gate(interaction): return
        match = await fetchone("SELECT * FROM matches WHERE id=? AND guild_id=?", (enfrentamiento_id, interaction.guild.id))
        if not match:
            await interaction.response.send_message("No existe ese enfrentamiento.", ephemeral=True); return
        if ganador.id not in (match['player1_id'], match['player2_id']):
            await interaction.response.send_message("El ganador debe ser uno de los participantes registrados.", ephemeral=True); return
        if match.get("status") == "finalizado":
            await interaction.response.send_message("Ese enfrentamiento ya está cerrado. El resultado y sus recompensas no se pueden duplicar.", ephemeral=True); return
        await execute("UPDATE matches SET winner_id=?,status='finalizado' WHERE id=?", (ganador.id, enfrentamiento_id))
        from divine_system import record_competitive_result
        awarded = await record_competitive_result(
            interaction.guild.id, enfrentamiento_id, match["player1_id"], match["player2_id"], ganador.id
        )
        await write_audit(interaction.guild, "Victoria registrada", interaction.user.mention, ganador.mention, f"Enfrentamiento #{enfrentamiento_id}; recompensas DIVINE: {'sí' if awarded else 'ya procesadas'}")
        reward_text = "\n✨ Recompensas VBK DIVINE: +35 XP al ganador y +15 XP al otro participante." if awarded else ""
        await interaction.response.send_message(f"🏆 Victoria registrada: {ganador.mention} ganó el enfrentamiento **#{enfrentamiento_id}**.{reward_text}")

    @bot.tree.command(name="ranking", description="Muestra la clasificación por victorias registradas")
    @app_commands.guild_only()
    async def ranking(interaction: discord.Interaction):
        rows = await fetchall("SELECT winner_id,COUNT(*) AS wins FROM matches WHERE guild_id=? AND status='finalizado' AND winner_id IS NOT NULL GROUP BY winner_id ORDER BY wins DESC LIMIT 15", (interaction.guild.id,))
        body = "\n".join(f"**{i}.** <@{r['winner_id']}> — **{r['wins']}** victorias" for i,r in enumerate(rows,1)) or "Todavía no hay victorias registradas."
        await interaction.response.send_message(embed=make_embed("🏆 VBK · RANKING", body, GOLD, "ranking"))

    @bot.tree.command(name="estadisticas", description="Consulta estadísticas de competencias y actividad")
    @app_commands.guild_only()
    async def estadisticas(interaction: discord.Interaction):
        queries = {
            "Torneos": "SELECT COUNT(*) AS n FROM tournaments WHERE guild_id=?",
            "Inscripciones": "SELECT COUNT(*) AS n FROM tournament_signups s JOIN tournaments t ON s.tournament_id=t.id WHERE t.guild_id=?",
            "Enfrentamientos": "SELECT COUNT(*) AS n FROM matches WHERE guild_id=?",
            "Victorias": "SELECT COUNT(*) AS n FROM matches WHERE guild_id=? AND status='finalizado'",
            "Equipos": "SELECT COUNT(*) AS n FROM teams WHERE guild_id=?",
            "Eventos": "SELECT COUNT(*) AS n FROM events WHERE guild_id=?",
        }
        lines = []
        for label, sql in queries.items():
            row = await fetchone(sql, (interaction.guild.id,)); lines.append(f"**{label}:** {row['n'] if row else 0}")
        await interaction.response.send_message(embed=make_embed("📊 ESTADÍSTICAS DIOS", "\n".join(lines), LILAC, "stats"), ephemeral=True)

    @bot.tree.command(name="evento_pvp", description="Crea y publica un evento PvP")
    @app_commands.guild_only()
    async def evento_pvp(interaction: discord.Interaction, nombre: str, fecha_iso: str, descripcion: str):
        if not await staff_gate(interaction): return
        try: dt = parse_date(fecha_iso)
        except ValueError:
            await interaction.response.send_message("Usá fecha ISO, por ejemplo `2027-01-20 20:00`.", ephemeral=True); return
        if dt <= utcnow():
            await interaction.response.send_message("La fecha debe estar en el futuro.", ephemeral=True); return
        event_id = await execute("INSERT INTO events(guild_id,name,event_at,description,creator_id,created_at) VALUES(?,?,?,?,?,?)", (interaction.guild.id, clean(nombre,100), dt.isoformat(), clean(descripcion,800), interaction.user.id, stamp()))
        body = f"**{clean(nombre,150)}**\n**Fecha:** {discord.utils.format_dt(dt,style='F')}\n\n{clean(descripcion,1000)}\n\nEvento registrado como **#{event_id}**."
        target = next((c for c in interaction.guild.text_channels if c.topic and "vbk_key=tournaments" in c.topic), interaction.channel)
        await target.send(embed=make_embed("⚔️ EVENTO PvP", body, GOLD, f"event_{event_id}"))
        await interaction.response.send_message(f"✅ Evento PvP **#{event_id}** publicado en {target.mention}.", ephemeral=True)

    @bot.tree.command(name="calendario", description="Muestra los próximos torneos y eventos registrados")
    @app_commands.guild_only()
    async def calendario(interaction: discord.Interaction):
        now = stamp()
        tournaments = await fetchall("SELECT id,name,event_at,mode FROM tournaments WHERE guild_id=? AND status='abierto' AND event_at>=? ORDER BY event_at LIMIT 8", (interaction.guild.id, now))
        events = await fetchall("SELECT id,name,event_at,description FROM events WHERE guild_id=? AND status='abierto' AND event_at>=? ORDER BY event_at LIMIT 8", (interaction.guild.id, now))
        lines = [f"🏆 **Torneo #{r['id']} · {r['name']}** — {fmt_date(r['event_at'])} ({r['mode']})" for r in tournaments]
        lines += [f"⚔️ **Evento #{r['id']} · {r['name']}** — {fmt_date(r['event_at'])}\n{r['description'][:140]}" for r in events]
        await interaction.response.send_message(embed=make_embed("📅 CALENDARIO VBK", "\n\n".join(lines) or "No hay actividades futuras registradas.", LILAC, "calendar"))

    @bot.tree.command(name="perfil", description="Consulta o actualiza tu perfil de integrante")
    @app_commands.guild_only()
    async def perfil(interaction: discord.Interaction, bio: Optional[str] = None, usuario_roblox: Optional[str] = None, miembro: Optional[discord.Member] = None):
        target = miembro or interaction.user
        if target.id != interaction.user.id and (bio is not None or usuario_roblox is not None) and not is_staff(interaction.user):
            await interaction.response.send_message("Solo podés editar tu propio perfil.", ephemeral=True); return
        if target.id == interaction.user.id and (bio is not None or usuario_roblox is not None):
            old = await fetchone("SELECT * FROM profiles WHERE guild_id=? AND user_id=?", (interaction.guild.id, target.id))
            new_bio = clean(bio,700) if bio is not None else (old['bio'] if old else "")
            new_roblox = clean(usuario_roblox,100) if usuario_roblox is not None else (old['roblox'] if old else "")
            await execute("INSERT INTO profiles(guild_id,user_id,display_name,roblox,bio,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET display_name=excluded.display_name,roblox=excluded.roblox,bio=excluded.bio,updated_at=excluded.updated_at", (interaction.guild.id, target.id, target.display_name, new_roblox, new_bio, stamp()))
        profile = await fetchone("SELECT * FROM profiles WHERE guild_id=? AND user_id=?", (interaction.guild.id, target.id))
        rank = ", ".join(r.name for r in clan_roles(target)) or "Sin rango asignado"
        body = f"**Miembro:** {target.mention}\n**Rango:** {rank}\n**Roblox:** {profile['roblox'] if profile else 'Sin registrar'}\n\n**Biografía:**\n{profile['bio'] if profile else 'Todavía no escribió una biografía.'}"
        await interaction.response.send_message(embed=make_embed(f"👤 PERFIL · {target.display_name}", body, LILAC, "profile"))

    @bot.tree.command(name="reputacion", description="Reconoce a un miembro con un punto de reputación")
    @app_commands.guild_only()
    async def reputacion(interaction: discord.Interaction, miembro: discord.Member, motivo: str):
        if miembro.id == interaction.user.id:
            await interaction.response.send_message("La reputación se entrega entre integrantes, no a uno mismo.", ephemeral=True); return
        try:
            await execute("INSERT INTO reputation(guild_id,target_id,giver_id,reason,created_at) VALUES(?,?,?,?,?)", (interaction.guild.id, miembro.id, interaction.user.id, clean(motivo,300), stamp()))
        except Exception:
            await interaction.response.send_message("Ya le diste un punto de reputación a ese integrante. Cada persona puede reconocerlo una vez.", ephemeral=True); return
        count = await fetchone("SELECT COUNT(*) AS total FROM reputation WHERE guild_id=? AND target_id=?", (interaction.guild.id, miembro.id))
        await interaction.response.send_message(f"⭐ {interaction.user.mention} reconoció a {miembro.mention}. Reputación registrada: **{count['total']}** puntos. Motivo: {clean(motivo,300)}")

    @bot.tree.command(name="felicitar", description="Publica un reconocimiento para un integrante")
    @app_commands.guild_only()
    async def felicitar(interaction: discord.Interaction, miembro: discord.Member, motivo: str):
        await interaction.response.send_message(embed=make_embed("🌟 RECONOCIMIENTO VBK", f"¡Felicitaciones a {miembro.mention}!\n\n{clean(motivo,700)}\n\nGracias por aportar a THE VBK RENAISSANCE.", GOLD, "congratulations"))

    @bot.tree.command(name="cumpleaños", description="Registra tu cumpleaños o consulta los próximos cumpleaños")
    @app_commands.guild_only()
    async def cumpleanos(interaction: discord.Interaction, fecha: Optional[str] = None):
        if fecha:
            parsed = None
            for fmt in ("%d/%m", "%d-%m"):
                try: parsed = datetime.strptime(fecha.strip(), fmt); break
                except ValueError: pass
            if not parsed:
                await interaction.response.send_message("Usá el formato `DD/MM`, por ejemplo `08/04`. No se guarda el año.", ephemeral=True); return
            value = parsed.strftime("%m-%d")
            await execute("INSERT INTO birthdays(guild_id,user_id,month_day,updated_at) VALUES(?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET month_day=excluded.month_day,updated_at=excluded.updated_at", (interaction.guild.id, interaction.user.id, value, stamp()))
            await interaction.response.send_message("🎂 Tu cumpleaños quedó registrado. Solo guardamos día y mes.", ephemeral=True); return
        rows = await fetchall("SELECT user_id,month_day FROM birthdays WHERE guild_id=?", (interaction.guild.id,))
        today = utcnow().strftime("%m-%d")
        rows.sort(key=lambda r: ((r['month_day'] < today), r['month_day']))
        body = "\n".join(f"• <@{r['user_id']}> — {r['month_day'][3:5]}/{r['month_day'][:2]}" for r in rows[:20]) or "Todavía no hay cumpleaños registrados."
        await interaction.response.send_message(embed=make_embed("🎂 CUMPLEAÑOS VBK", body, LILAC, "birthdays"), ephemeral=True)

    @bot.tree.command(name="sugerencia", description="Presenta una propuesta para el servidor")
    @app_commands.guild_only()
    async def sugerencia(interaction: discord.Interaction, titulo: str, descripcion: str):
        sid = await execute("INSERT INTO suggestions(guild_id,author_id,title,description,created_at) VALUES(?,?,?,?,?)", (interaction.guild.id, interaction.user.id, clean(titulo,150), clean(descripcion,1000), stamp()))
        target = next((c for c in interaction.guild.text_channels if c.topic and "vbk_key=suggestions" in c.topic), None)
        embed = make_embed(f"💡 SUGERENCIA #{sid} · {clean(titulo,200)}", f"**Autor:** {interaction.user.mention}\n\n{clean(descripcion,1200)}\n\nVotá con `/votar_sugerencia` usando el ID **{sid}**.", LILAC, f"suggestion_{sid}")
        if target: await target.send(embed=embed)
        await interaction.response.send_message(f"✅ Sugerencia **#{sid}** registrada. {target.mention if target else ''}", ephemeral=True)

    @bot.tree.command(name="votar_sugerencia", description="Vota a favor o en contra de una sugerencia")
    @app_commands.guild_only()
    @app_commands.choices(voto=[app_commands.Choice(name="A favor", value="a_favor"), app_commands.Choice(name="En contra", value="en_contra")])
    async def votar_sugerencia(interaction: discord.Interaction, sugerencia_id: int, voto: app_commands.Choice[str]):
        suggestion = await fetchone("SELECT id FROM suggestions WHERE id=? AND guild_id=?", (sugerencia_id, interaction.guild.id))
        if not suggestion:
            await interaction.response.send_message("No existe una sugerencia con ese ID.", ephemeral=True); return
        await execute("INSERT INTO suggestion_votes(suggestion_id,user_id,vote,created_at) VALUES(?,?,?,?) ON CONFLICT(suggestion_id,user_id) DO UPDATE SET vote=excluded.vote,created_at=excluded.created_at", (sugerencia_id, interaction.user.id, voto.value, stamp()))
        votes = await fetchall("SELECT vote,COUNT(*) AS total FROM suggestion_votes WHERE suggestion_id=? GROUP BY vote", (sugerencia_id,))
        stats = {r['vote']: r['total'] for r in votes}
        await interaction.response.send_message(f"🗳️ Voto guardado para la sugerencia **#{sugerencia_id}**. A favor: **{stats.get('a_favor',0)}** · En contra: **{stats.get('en_contra',0)}**.", ephemeral=True)

    @bot.tree.command(name="actividad", description="Consulta la actividad registrada de un miembro")
    @app_commands.guild_only()
    async def actividad(interaction: discord.Interaction, miembro: Optional[discord.Member] = None):
        target = miembro or interaction.user
        row = await fetchone("SELECT message_count,last_message_at FROM activity WHERE guild_id=? AND user_id=?", (interaction.guild.id, target.id))
        if not row:
            await interaction.response.send_message(f"Todavía no hay actividad registrada para {target.mention}.", ephemeral=True); return
        await interaction.response.send_message(embed=make_embed("📈 ACTIVIDAD DEL INTEGRANTE", f"**Miembro:** {target.mention}\n**Mensajes registrados:** {row['message_count']}\n**Último mensaje:** {fmt_date(row['last_message_at'])}", LILAC, "activity"), ephemeral=True)

    @bot.tree.command(name="presentacion", description="Publica y guarda una presentación personalizada")
    @app_commands.guild_only()
    async def presentacion(interaction: discord.Interaction, texto: str):
        await execute("INSERT INTO profiles(guild_id,user_id,display_name,roblox,bio,updated_at) VALUES(?,?,?,?,?,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET display_name=excluded.display_name,bio=excluded.bio,updated_at=excluded.updated_at", (interaction.guild.id, interaction.user.id, interaction.user.display_name, "", clean(texto,800), stamp()))
        await interaction.response.send_message(embed=make_embed(f"🙋 PRESENTACIÓN · {interaction.user.display_name}", clean(texto,1000), LILAC, "introduction"))

    @bot.tree.command(name="crear_guia_roles", description="Crea solo el canal público con rangos y límites de cada rol")
    @app_commands.guild_only()
    async def crear_guia_roles(interaction: discord.Interaction):
        if not await staff_gate(interaction): return
        channel, created = await ensure_channel(interaction.guild, "╭・✦ START HERE", "「⚖️」role-limits", "role_limits", private=False)
        body = "**Jerarquía y permisos configurados por el bot.**\n\n" + "\n\n".join(f"**{i}. {name}**\n{desc}" for i,(name,desc) in enumerate(ROLE_LIMITS,1)) + "\n\n**Importante:** los permisos reales también dependen de los permisos por canal, la posición de los roles y los ajustes que haya cambiado la administración después de ejecutar `/armar_server`."
        result = await upsert_doc(channel, "role_limits_page", "⚖️ THE VBK RENAISSANCE — LÍMITES Y RESPONSABILIDADES DE LOS RANGOS", body, GOLD)
        await interaction.response.send_message(f"⚖️ Canal de rangos {'creado' if created else 'actualizado'}: {channel.mention}. Guía **{result}**. No se modificó el resto del servidor.", ephemeral=True)

    @bot.tree.command(name="crear_guia_comandos", description="Crea solo el canal público con todos los comandos de DIOS")
    @app_commands.guild_only()
    async def crear_guia_comandos(interaction: discord.Interaction):
        if not await staff_gate(interaction): return
        channel, created = await ensure_channel(interaction.guild, "╭・✦ START HERE", "「📘」dios-commands", "dios_commands", private=False)
        counts = {"creado": 0, "actualizado": 0}
        for i,(title,body) in enumerate(COMMAND_GUIDE_PAGES,1): counts[await upsert_doc(channel,f"command_guide_{i:02d}",title,body,GOLD if i==1 else LILAC)] += 1
        await interaction.response.send_message(f"📘 Guía de comandos {'creada' if created else 'actualizada'}: {channel.mention}. Páginas nuevas: **{counts['creado']}** · actualizadas: **{counts['actualizado']}**. Solo se modificó este canal.", ephemeral=True)

    @bot.tree.command(name="panel_dios", description="Crea o actualiza el panel interactivo privado de DIOS")
    @app_commands.guild_only()
    async def panel_dios(interaction: discord.Interaction):
        if not await staff_gate(interaction): return
        channel, created = await ensure_channel(interaction.guild, "├・✦ STAFF HQ", "「🏛️」dios-control-panel", "dios_panel", private=True)
        marker = "DIOS_KEY:control_panel"
        message_found = None
        async for msg in channel.history(limit=100):
            if msg.author == interaction.guild.me and msg.embeds and marker in (msg.embeds[0].footer.text or ""):
                message_found = msg; break
        embed = make_embed("🏛️ DIOS — CENTRAL DE CONTROL", "Elegí una sección para abrir su menú privado de comandos. Los botones muestran las herramientas disponibles; cada acción se ejecuta con su comando slash correspondiente.\n\n🛡️ Moderación y administración\n👥 Integrantes, rangos y reclutamiento\n⚔️ Combates y competencias\n🏆 Eventos y calendario\n💬 Comunidad y participación\n⚙️ Sistema y estadísticas\n\n**Acceso:** staff autorizado. Este panel no otorga permisos que el usuario no tenga en Discord.", GOLD, "control_panel")
        view = ControlPanelView()
        if message_found: await message_found.edit(embed=embed, view=view)
        else: await channel.send(embed=embed, view=view)
        await interaction.response.send_message(f"🏛️ Panel DIOS {'creado' if created else 'actualizado'} en {channel.mention}.", ephemeral=True)


async def register_listeners(bot: discord.Client) -> None:
    async def on_message(message: discord.Message):
        if not message.guild or message.author.bot:
            return
        current_stamp = stamp()
        await execute("INSERT INTO activity(guild_id,user_id,message_count,last_message_at) VALUES(?,?,1,?) ON CONFLICT(guild_id,user_id) DO UPDATE SET message_count=message_count+1,last_message_at=excluded.last_message_at", (message.guild.id, message.author.id, current_stamp))
        await execute("INSERT INTO activity_daily(guild_id,user_id,day,messages) VALUES(?,?,?,1) ON CONFLICT(guild_id,user_id,day) DO UPDATE SET messages=messages+1", (message.guild.id, message.author.id, utcnow().date().isoformat()))
        # Los hilos privados de DIOS se procesan aparte para que el filtro anti-spam
        # general no copie el contenido de esas conversaciones a registros del staff.
        if bot.user is not None:
            from ai_core import is_ai_private_thread_channel, handle_channel_message
            if await is_ai_private_thread_channel(message):
                await handle_channel_message(message)
                return

        content = message.content.strip().lower()
        reward_eligible = True
        key = (message.guild.id, message.author.id)
        now = time.monotonic()
        bucket = recent_messages[key]
        bucket.append((content, now))
        repeated = [entry for entry in bucket if entry[0] == content and now - entry[1] <= ANTI_SPAM_CONFIG["window_seconds"]]
        if ANTI_SPAM_CONFIG["enabled"] and content and len(content) > 4 and len(repeated) >= ANTI_SPAM_CONFIG["repeat_limit"] and now - spam_notice_at.get(key, 0) > 15:
            reward_eligible = False
            spam_notice_at[key] = now
            perms = message.channel.permissions_for(message.guild.me)
            if perms.manage_messages:
                try: await message.delete()
                except discord.HTTPException: pass
            try: await message.author.send(f"En **{message.guild.name}** se detectaron mensajes repetidos. Evitá el spam para no interrumpir el chat.")
            except discord.HTTPException: pass
            await send_staff_log(message.guild, "🚦 Detección de mensajes repetidos", f"**Miembro:** {message.author.mention}\n**Canal:** {message.channel.mention}\n**Texto detectado:** {discord.utils.escape_markdown(message.content[:180])}")
        suspicious = ("discord.gift/" in content or "free-nitro" in content or "nitro-gratis" in content or "steamcommunnity" in content)
        if suspicious and not is_staff(message.author):
            reward_eligible = False
            perms = message.channel.permissions_for(message.guild.me)
            if perms.manage_messages:
                try: await message.delete()
                except discord.HTTPException: pass
            await send_staff_log(message.guild, "🔗 Enlace potencialmente engañoso", f"Se detectó un enlace con patrón sospechoso de {message.author.mention} en {message.channel.mention}. Revisá el caso.")
        # DIOS 3.0 procesa solamente los hilos privados que pertenecen al autor.
        # En el resto del servidor conserva las funciones normales de actividad y moderación,
        # pero la IA no responde ni procesa conversaciones.
        if bot.user is not None:
            from ai_core import handle_channel_message
            await handle_channel_message(message)
        # XP is earned only in ordinary server channels. AI private threads were
        # returned above and are deliberately excluded from public activity rewards.
        if reward_eligible:
            try:
                from divine_system import process_member_message
                await process_member_message(message)
            except Exception as exc:
                print(f"VBK DIVINE progression warning: {type(exc).__name__}: {exc}")

    async def on_member_update(before: discord.Member, after: discord.Member):
        before_ids = {r.id for r in before.roles}; after_ids = {r.id for r in after.roles}
        added = [r.name for r in after.roles if r.id not in before_ids]
        removed = [r.name for r in before.roles if r.id not in after_ids]
        if added or removed:
            details = f"Roles añadidos: {', '.join(added) or 'ninguno'} · Roles retirados: {', '.join(removed) or 'ninguno'}"
            await write_audit(after.guild, "Cambio de roles", "Discord / administrador", str(after), details)

    async def on_guild_role_update(before: discord.Role, after: discord.Role):
        changes = []
        if before.name != after.name: changes.append(f"Nombre: {before.name} → {after.name}")
        if before.permissions != after.permissions: changes.append("Se modificaron permisos del rol")
        if before.position != after.position: changes.append(f"Posición: {before.position} → {after.position}")
        if changes: await write_audit(after.guild, "Rol modificado", "Discord / administrador", after.name, "; ".join(changes))

    async def on_guild_channel_update(before: discord.abc.GuildChannel, after: discord.abc.GuildChannel):
        changes = []
        if before.name != after.name: changes.append(f"Nombre: {before.name} → {after.name}")
        if before.overwrites != after.overwrites: changes.append("Se modificaron los permisos o la visibilidad del canal")
        if changes: await write_audit(after.guild, "Canal modificado", "Discord / administrador", after.name, "; ".join(changes))

    async def on_guild_channel_create(channel: discord.abc.GuildChannel):
        muted_role = discord.utils.get(channel.guild.roles, name=MUTED_ROLE_NAME)
        if muted_role and (isinstance(channel, discord.CategoryChannel) or not getattr(channel, "permissions_synced", False)):
            try:
                await channel.set_permissions(muted_role, overwrite=_muted_overwrite(), reason="DIOS: mantener silencio permanente en canales nuevos")
            except discord.HTTPException as exc:
                print(f"DIOS moderation: no se pudo aplicar Muted al canal nuevo {channel.id}: {type(exc).__name__}")
        await write_audit(channel.guild, "Canal creado", "Discord / administrador", channel.name, f"Tipo: {type(channel).__name__}")

    async def on_guild_channel_delete(channel: discord.abc.GuildChannel):
        await write_audit(channel.guild, "Canal eliminado", "Discord / administrador", channel.name, f"Tipo: {type(channel).__name__}")

    async def on_guild_role_create(role: discord.Role):
        await write_audit(role.guild, "Rol creado", "Discord / administrador", role.name, f"Color: {role.colour}")

    async def on_guild_role_delete(role: discord.Role):
        await write_audit(role.guild, "Rol eliminado", "Discord / administrador", role.name, "El rol fue eliminado.")

    async def maintenance():
        await bot.wait_until_ready()
        for guild in bot.guilds:
            now = utcnow()
            upcoming = await fetchall("SELECT * FROM events WHERE guild_id=? AND reminded=0 AND status='abierto'", (guild.id,))
            for event in upcoming:
                try: event_at = datetime.fromisoformat(event['event_at'])
                except ValueError: continue
                if now <= event_at <= now + timedelta(hours=1):
                    channel = next((c for c in guild.text_channels if c.topic and "vbk_key=announcements" in c.topic), None)
                    if channel is None:
                        channel = next((c for c in guild.text_channels if c.topic and "vbk_key=tournaments" in c.topic), None)
                    if channel:
                        try:
                            await channel.send(embed=make_embed("⏰ RECORDATORIO DE EVENTO", f"**{event['name']}** comienza pronto.\n{discord.utils.format_dt(event_at,style='R')}\n{event['description'][:700]}", GOLD, f"event_reminder_{event['id']}"))
                            await execute("UPDATE events SET reminded=1 WHERE id=?", (event['id'],))
                        except discord.HTTPException:
                            pass
            last_notice = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key='last_inactive_notice'", (guild.id,))
            today = now.date().isoformat()
            if not last_notice or last_notice['value'] != today:
                cutoff = (now - timedelta(days=30)).isoformat()
                inactive = await fetchall("SELECT user_id,last_message_at FROM activity WHERE guild_id=? AND last_message_at<? ORDER BY last_message_at LIMIT 15", (guild.id, cutoff))
                if inactive:
                    await send_staff_log(guild, "🌙 Revisión de inactividad", "Miembros sin mensajes registrados en los últimos 30 días:\n" + "\n".join(f"• <@{r['user_id']}> — último registro {fmt_date(r['last_message_at'])}" for r in inactive))
                await execute("INSERT INTO settings(guild_id,key,value) VALUES(?,?,?) ON CONFLICT(guild_id,key) DO UPDATE SET value=excluded.value", (guild.id, "last_inactive_notice", today))

    # Cargar configuración persistida del filtro anti-spam.
    stored = await fetchall("SELECT key,value FROM settings WHERE guild_id=? AND key LIKE 'security_spam_%'", (GUILD_ID,))
    config = {row["key"]: row["value"] for row in stored}
    set_anti_spam_config(
        config.get("security_spam_enabled", "1") == "1",
        max(3, min(8, int(config.get("security_spam_repeat_limit", "4")))),
        max(5, min(60, int(config.get("security_spam_window_seconds", "12")))),
    )

    # discord.Client no expone add_listener (ese método pertenece a commands.Bot).
    # Client.event registra callbacks como métodos de evento del cliente.
    for handler in (
        on_message,
        on_member_update,
        on_guild_role_update,
        on_guild_role_create,
        on_guild_role_delete,
        on_guild_channel_update,
        on_guild_channel_create,
        on_guild_channel_delete,
    ):
        bot.event(handler)

    if not getattr(bot, "_dios_maintenance_started", False):
        loop = tasks.loop(minutes=30)(maintenance)
        loop.start()
        bot._dios_maintenance_started = True
    bot.add_view(ControlPanelView())


# DIOS 2.0: nuevos grupos para la guía y el panel interactivo.
COMMAND_GROUPS.extend([
    ("🪪 IDENTIDAD Y PARTICIPACIÓN", [
        ("/identidad", "Ficha ampliada de identidad de un integrante."),
        ("/vincular_roblox", "Vincula o actualiza tu usuario de Roblox."),
        ("/mi_estadistica", "Consulta tus estadísticas de actividad y combate."),
    ]),
    ("📨 RECLUTAMIENTO AVANZADO", [
        ("/postulaciones", "Consulta postulaciones por estado."),
        ("/resolver_postulacion", "Actualiza el proceso de una solicitud."),
    ]),
    ("🛡️ SEGURIDAD, EVENTOS Y DATOS", [
        ("/seguridad_estado", "Revisa intents, permisos y filtros."),
        ("/configurar_anti_spam", "Ajusta el filtro anti-spam."),
        ("/historial_combate", "Consulta enfrentamientos individuales."),
        ("/inscribirse_evento", "Inscríbete en un evento."),
        ("/salir_evento", "Cancela tu inscripción a un evento."),
        ("/cancelar_evento", "Cancela un evento (staff)."),
        ("/base_datos", "Resumen de la base de datos."),
        ("/exportar_registros", "Exporta un resumen JSON (staff)."),
        ("/dios_estado", "Estado general de VBK DIVINE SYSTEM."),
        ("/publicar_actualizacion_dios", "Publica el anuncio de lanzamiento."),
        ("/ver_inscriptos_evento", "Lista inscriptos en un evento (staff)."),
    ]),
])

# DIOS 2.0: ampliar la guía de comandos sin eliminar las páginas anteriores.
COMMAND_GUIDE_PAGES.extend([
    ("🜲 DIOS 2.0 — IDENTIDAD Y SEGURIDAD",
     "**`/identidad`** — Ficha ampliada de identidad, rangos y actividad.\n"
     "**`/vincular_roblox`** — Vincula o actualiza el usuario de Roblox de tu perfil.\n"
     "**`/mi_estadistica`** — Consulta tus resultados y participación.\n"
     "**`/seguridad_estado`** — Revisa estado de permisos, intents y protección.\n"
     "**`/configurar_anti_spam`** — Ajusta el filtro de mensajes repetidos.\n"
     "**`/dios_estado`** — Estado general del bot y sincronización."),
    ("📨 DIOS 2.0 — RECLUTAMIENTO Y COMBATE",
     "**`/postulaciones`** — Consulta las solicitudes de ingreso.\n"
     "**`/resolver_postulacion`** — Actualiza el estado de una solicitud.\n"
     "**`/historial_combate`** — Revisa los últimos enfrentamientos de un integrante.\n"
     "**`/inscribirse_evento`** — Inscríbete en un evento activo.\n"
     "**`/salir_evento`** — Retira tu inscripción.\n"
     "**`/cancelar_evento`** — Cancela un evento (staff)."),
    ("🗄️ DIOS 2.0 — BASE DE DATOS Y WEB PANEL",
     "**`/base_datos`** — Resumen de registros y almacenamiento.\n"
     "**`/exportar_registros`** — Exporta un resumen JSON de los registros (staff).\n"
     "**`/publicar_actualizacion_dios`** — Publica el comunicado de VBK DIVINE SYSTEM.\n\n"
     "El panel web se activa con OAuth2 de Discord y variables de Railway. Cuando está configurado, permite consultar métricas y administrar anuncios, eventos y postulaciones desde el navegador."),
])

# DIOS 3.0: entrada a conversaciones privadas, búsqueda y memoria.
COMMAND_GROUPS.append(("🧠 DIOS 3.0 — INTELIGENCIA ARTIFICIAL", [
    ("/activar_dios", "Crea o configura el canal de entrada de DIOS y su panel privado."),
    ("/conversar", "Abre o recupera tu propio hilo privado con DIOS."),
    ("/preguntar", "Hacé una consulta directa dentro de tu hilo privado."),
    ("/buscar", "Busca información actual en internet y resume las fuentes dentro de tu hilo."),
    ("/dios_memoria", "Consulta o borra tu memoria conversacional persistente."),
    ("/dios_staff", "Consulta datos internos resumidos del servidor (solo staff)."),
    ("Botón Abrir mi conversación privada", "Abre tu hilo privado desde el canal de entrada."),
]))
COMMAND_GUIDE_PAGES.append((
    "🧠 DIOS 3.0 — INTELIGENCIA ARTIFICIAL",
    "**`/activar_dios`** — Crea `「🧠」dios` o configura un canal de texto existente como entrada de solo lectura. Solo dueño o usuario con Administrar canales; el bot necesita Administrar roles y permisos de hilos.\n"
    "**`/conversar`** — Abre o recupera tu propio hilo privado. También podés usar el botón del panel en `「🧠」dios`.\n"
    "**Conversación normal** — Escribí dentro de tu hilo personal. DIOS mantiene la memoria separada por miembro y no responde en conversaciones ajenas.\n"
    "**`/preguntar`** — Hacé una consulta directa a DIOS desde tu hilo privado.\n"
    "**`/buscar`** — Busca en internet y devuelve un resumen con enlaces a las fuentes dentro de tu hilo privado.\n"
    "**`/dios_memoria`** — Consultá cuántas intervenciones conserva o borrá tu memoria.\n"
    "**`/dios_staff`** — Consulta con contexto numérico interno, disponible solo para el staff autorizado.\n\n"
    "Los hilos privados son visibles para sus integrantes y para quienes tengan Administrar hilos según los permisos de Discord."
))


# VBK DIVINE SYSTEM 4.0 — nuevos comandos del ecosistema.
COMMAND_GROUPS.append(("👑 VBK DIVINE SYSTEM — PROGRESO Y COMUNIDAD", [
    ("/panel_divino", "Abre el centro personal con perfil, misiones y ranking."),
    ("/perfil_divino", "Consulta nivel, XP, estadísticas e insignias."),
    ("/misiones_divinas", "Muestra misiones diarias y sus recompensas."),
    ("/ranking_divino", "Clasificación general por experiencia DIVINE."),
    ("/recompensar_vbk", "Otorga XP por una contribución destacada (staff)."),
    ("/publicar_reclutamiento_vbk", "Publica una presentación con solicitud voluntaria de invitación."),
    ("/divine_estado", "Métricas de progresión, insignias y reclutamiento (staff)."),
]))
COMMAND_GUIDE_PAGES.append((
    "👑 VBK DIVINE SYSTEM 4.0 — ECOSISTEMA",
    "**`/panel_divino`** — Abre tu centro personal con botones para perfil, misiones y ranking.\n"
    "**`/perfil_divino`** — Consulta tu nivel, XP, victorias, derrotas, Roblox e insignias.\n"
    "**`/misiones_divinas`** — Revisa objetivos diarios de participación, competencia y eventos. Las misiones se reinician en UTC.\n"
    "**`/ranking_divino`** — Clasificación del servidor por XP acumulada.\n"
    "**`/recompensar_vbk`** — Otorga XP por una contribución verificable (Owner o Administrar servidor).\n"
    "**`/publicar_reclutamiento_vbk`** — Publica la presentación oficial y configura la invitación. Cada interesado abre la información voluntariamente desde el botón.\n"
    "**`/divine_estado`** — Métricas de perfiles, insignias, resultados e invitaciones (staff).\n\n"
    "La página pública de reclutamiento es `/recruitment` en el dominio HTTPS de Railway cuando el panel web está activo. Muestra la presentación y el enlace oficial para que cada persona decida si ingresa."
))
