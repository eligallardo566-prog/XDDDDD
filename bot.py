import os
import discord
from discord import app_commands

# ============================================================
# THE VBK RENAISSANCE | ULTIMATE PLAYGROUNDS
# Requiere en Railway: DISCORD_TOKEN
# Requiere activar Server Members Intent en Discord Developer Portal
# Comando: /armar_server
# ============================================================

CLAN_NAME = "THE VBK RENAISSANCE"
GAME_NAME = "ULTIMATE PLAYGROUNDS"
GUILD_ID = 1581203480410849302

PURPLE = 0x7541A8
LILAC = 0xC7A4E8
DARK = 0x21182B
GOLD = 0xE8C879

# Roles administrativos y comunitarios. Owner es un rol del servidor;
# la propiedad real de Discord sigue perteneciendo al dueño de la cuenta.
ROLE_PLAN = [
    ("👑┃Owner", 0xE8C879, dict(administrator=True)),
    ("⚜️┃Administrator", 0xD59A55, dict(manage_guild=True, manage_roles=True,
        manage_channels=True, view_audit_log=True, manage_messages=True,
        manage_webhooks=True, kick_members=True, ban_members=True,
        moderate_members=True, manage_nicknames=True, manage_events=True)),
    ("🛡️┃Head Moderator", 0xB56CE0, dict(view_audit_log=True,
        manage_messages=True, kick_members=True, moderate_members=True,
        manage_nicknames=True, manage_threads=True)),
    ("🔨┃Moderator", 0x9459C7, dict(manage_messages=True, kick_members=True,
        moderate_members=True, manage_threads=True)),
    ("🧪┃Trial Moderator", 0x8056A5, dict(manage_messages=True,
        moderate_members=True)),
    ("🎉┃Event Manager", 0xD47EAA, dict(manage_events=True, create_events=True)),
    ("🤝┃Diplomat", 0x55A6A6, {}),
    ("⚔️┃Elite Member", 0x8B77D1, {}),
    ("🗡️┃Member", 0x6D5A91, {}),
    ("🌑┃Trial Member", 0x51465E, {}),
    ("🤖┃Bots", 0x5865F2, {}),
]

RULES = [
    ("Respeto mutuo", "Tratamos a todos los miembros con respeto. No se permiten acoso, insultos discriminatorios ni ataques personales."),
    ("Orden en los canales", "Usá cada canal para su propósito y evitá spam, flood o conversaciones que dificulten la actividad."),
    ("Juego limpio", "No se permite promover trampas, exploits ni conductas que arruinen la experiencia de otros jugadores."),
    ("Privacidad", "No compartas datos personales, conversaciones privadas ni información de otros miembros sin su permiso."),
    ("Contenido apropiado", "Mantené el contenido dentro de las normas de Discord y de una comunidad respetuosa."),
    ("Indicaciones del staff", "Las decisiones de moderación deben tratarse con respeto. Si necesitás apelar, contactá al equipo correspondiente."),
    ("Alianzas y representación", "Los acuerdos oficiales con otros clanes solo pueden ser confirmados por Owner, Administrator o Diplomat autorizado."),
]

# Cada canal de texto recibe su propio embed explicativo.
# Formato: nombre, clave, título, explicación, modo
# modo: normal, read_only, staff, diplomacy
CATEGORY_PLAN = [
    {
        "name": "╭・✦ START HERE",
        "channels": [
            ("「👋」welcome", "welcome", "WELCOME TO THE RENAISSANCE",
             "El punto de entrada para cada nuevo integrante. Acá vas a encontrar la bienvenida, los primeros pasos y la información necesaria para empezar tu recorrido en VBK.", "read_only"),
            ("「🌙」goodbye", "goodbye", "UNTIL OUR PATHS CROSS AGAIN",
             "Un espacio para despedir con respeto a quienes dejan la comunidad. Gracias por haber formado parte de esta etapa de VBK.", "read_only"),
            ("「📜」rules", "rules", "THE VBK CODE",
             "El reglamento oficial de The VBK Renaissance. Leer y respetar estas normas es parte de pertenecer a nuestra comunidad.", "read_only"),
            ("「📣」announcements", "announcements", "OFFICIAL ANNOUNCEMENTS",
             "Novedades oficiales, cambios del servidor, convocatorias, eventos, resultados y comunicados del liderazgo.", "read_only"),
            ("「🧭」server-guide", "guide", "SERVER GUIDE",
             "Una guía rápida para orientarte por las categorías, encontrar canales y conocer cómo funciona la comunidad.", "read_only"),
            ("「📖」official-presentation", "presentation", "THE VBK RENAISSANCE — OFFICIAL PRESENTATION",
             "La presentación oficial del clan: identidad, historia, filosofía, objetivos, estructura y visión de futuro.", "read_only"),
        ],
    },
    {
        "name": "├・✦ COMMUNITY",
        "channels": [
            ("「💬」general", "general", "GENERAL CHAT",
             "El espacio principal para conversar, compartir ideas y convivir con otros miembros de VBK. Mantené el respeto y buena onda.", "normal"),
            ("「🙋」introductions", "introductions", "INTRODUCE YOURSELF",
             "Presentate ante la comunidad: cómo querés que te llamen, cuánto jugás Ultimate Playgrounds y qué te gustaría aportar al clan.", "normal"),
            ("「📸」clips-and-media", "media", "CLIPS & MEDIA",
             "Compartí clips, capturas, jugadas destacadas, ediciones y momentos memorables dentro de Ultimate Playgrounds.", "normal"),
            ("「🤝」looking-for-team", "lfg", "FIND YOUR TEAM",
             "Buscá compañeros para partidas, entrenamientos, duelos y actividades grupales. Indicá qué tipo de equipo necesitás.", "normal"),
            ("「💡」suggestions", "suggestions", "SUGGESTIONS & FEEDBACK",
             "Proponé mejoras para el clan, el servidor, los eventos y la experiencia de la comunidad. Las ideas constructivas siempre son bienvenidas.", "normal"),
        ],
    },
    {
        "name": "├・✦ ULTIMATE PLAYGROUNDS",
        "channels": [
            ("「⚔️」duels-and-matches", "matches", "DUELS & MATCHES",
             "Organizá duelos, desafíos y partidas amistosas o competitivas. Aclarà formato, participantes y condiciones antes de empezar.", "normal"),
            ("「🥋」training-room", "training", "TRAINING ROOM",
             "Coordiná prácticas, trabajá movimiento, adaptación, combos, reacción y fluidez. El objetivo es mejorar juntos.", "normal"),
            ("「🧠」strategies", "strategies", "STRATEGY ROOM",
             "Compartí tácticas, análisis de enfrentamientos, consejos y coordinación para Ultimate Playgrounds.", "normal"),
            ("「🏆」tournaments", "tournaments", "TOURNAMENTS",
             "Información de torneos, cuadros, fechas, resultados, reglas competitivas y próximos desafíos.", "normal"),
            ("「🎯」recruitment", "recruitment", "JOIN THE RENAISSANCE",
             "Información para quienes quieran ingresar a The VBK Renaissance. El staff publicará requisitos, pruebas y convocatorias.", "normal"),
        ],
    },
    {
        "name": "├・✦ ALLIANCE NETWORK",
        "channels": [
            ("「🌐」alliance-info", "alliance_info", "ALLIANCE NETWORK",
             "Centro de relaciones entre clanes. Acá se explica cómo funcionan las alianzas, sus beneficios, responsabilidades y representantes.", "read_only"),
            ("「📜」allied-clans", "allied_clans", "OUR ALLIES",
             "Registro de clanes aliados oficialmente reconocidos por el liderazgo de VBK. Solo el staff autorizado publica confirmaciones.", "read_only"),
            ("「📨」alliance-requests", "alliance_requests", "REQUEST AN ALLIANCE",
             "Canal para que representantes de otros clanes presenten una solicitud de alianza. Incluí nombre, líder, juego, miembros y propuesta.", "normal"),
            ("「🕊️」diplomatic-chat", "diplomatic_chat", "DIPLOMATIC LOUNGE",
             "Espacio de coordinación diplomática para representantes autorizados de VBK y clanes aliados.", "diplomacy"),
        ],
    },
    {
        "name": "├・✦ STAFF HQ",
        "private": True,
        "channels": [
            ("「🔒」staff-chat", "staff", "STAFF COORDINATION",
             "Espacio privado para coordinar moderación, reclutamiento, eventos y operaciones diarias del clan.", "staff"),
            ("「📋」staff-notes", "staffnotes", "STAFF NOTES",
             "Notas internas para decisiones, seguimientos y organización administrativa. Evitá guardar datos personales sensibles.", "staff"),
            ("「🚨」incident-reports", "reports", "INCIDENT REPORTS",
             "Registro privado y objetivo de reportes, incidentes y acciones de moderación.", "staff"),
        ],
    },
    {
        "name": "╰・✦ VOICE CHANNELS",
        "voice": True,
        "channels": [
            ("「🔊」Lobby", "voice_lobby", "Lobby voice", "Sala general para conversar y conocer a otros miembros."),
            ("「⚔️」Duel Room", "voice_duel", "Duel room", "Sala para coordinar duelos y comentar partidas."),
            ("「🛡️」Squad 1", "voice_squad1", "Squad 1", "Sala de voz para el primer equipo."),
            ("「🛡️」Squad 2", "voice_squad2", "Squad 2", "Sala de voz para el segundo equipo."),
            ("「🎙️」Staff Voice", "voice_staff", "Staff voice", "Sala privada para reuniones y coordinación del staff.", "staff"),
        ],
    },
]

def make_embed(title: str, description: str, color: int = PURPLE) -> discord.Embed:
    embed = discord.Embed(title=title[:256], description=description[:4000],
                          colour=discord.Colour(color))
    embed.set_footer(text=f"{CLAN_NAME}  •  {GAME_NAME}  •  A NEW ERA, A NEW LEGACY")
    return embed

def find_channel(guild: discord.Guild, key: str):
    marker = f"vbk_key={key}"
    return next((c for c in guild.channels
                 if isinstance(c, discord.TextChannel) and c.topic
                 and marker in c.topic), None)

def staff_role_list(guild: discord.Guild):
    staff_names = {"👑┃Owner", "⚜️┃Administrator", "🛡️┃Head Moderator",
                   "🔨┃Moderator", "🧪┃Trial Moderator", "🎉┃Event Manager",
                   "🤝┃Diplomat"}
    return [r for r in guild.roles if r.name in staff_names]

def make_overwrites(guild, staff_roles, mode):
    ow = {}
    if mode == "staff":
        ow[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        for role in staff_roles:
            ow[role] = discord.PermissionOverwrite(view_channel=True,
                send_messages=True, read_message_history=True,
                connect=True, speak=True)
    elif mode == "diplomacy":
        ow[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        for role in staff_roles:
            ow[role] = discord.PermissionOverwrite(view_channel=True,
                send_messages=True, read_message_history=True)
        diplomat = discord.utils.get(guild.roles, name="🤝┃Diplomat")
        if diplomat:
            ow[diplomat] = discord.PermissionOverwrite(view_channel=True,
                send_messages=True, read_message_history=True)
    elif mode == "read_only":
        ow[guild.default_role] = discord.PermissionOverwrite(view_channel=True,
            send_messages=False, read_message_history=True, add_reactions=True)
        for role in staff_roles:
            ow[role] = discord.PermissionOverwrite(view_channel=True,
                send_messages=True, read_message_history=True)
    return ow

async def get_or_create_role(guild, name, color, permissions):
    role = discord.utils.get(guild.roles, name=name)
    if role:
        return role, False
    role = await guild.create_role(name=name, colour=discord.Colour(color),
        permissions=discord.Permissions(**permissions), hoist=True,
        mentionable=False, reason=f"Configuración de {CLAN_NAME}")
    return role, True

async def get_or_create_category(guild, name, overwrites):
    category = discord.utils.get(guild.categories, name=name)
    if category:
        # Actualiza permisos también en categorías creadas por versiones anteriores.
        await category.edit(overwrites=overwrites,
            reason=f"Actualizar permisos de {CLAN_NAME}")
        return category, False
    return await guild.create_category(name, overwrites=overwrites,
        reason=f"Estructura de {CLAN_NAME}"), True

async def get_or_create_text_channel(category, name, key, description, overwrites):
    marker = f"vbk_key={key}"
    existing = next((c for c in category.text_channels
                     if c.name == name or (c.topic and marker in c.topic)), None)
    if existing:
        topic = f"{marker} | {description}"[:1024]
        await existing.edit(topic=topic, overwrites=overwrites,
            reason=f"Actualizar canal de {CLAN_NAME}")
        return existing, False
    topic = f"{marker} | {description}"[:1024]
    channel = await category.create_text_channel(name, topic=topic,
        overwrites=overwrites, reason=f"Canal oficial de {CLAN_NAME}")
    return channel, True

async def post_channel_embed(channel, title, description):
    embed = make_embed(f"✦ {title}", description + (
        "\n\n━━━━━━━━━━━━━━━━━━━━\n"
        f"**COMMUNITY:** {CLAN_NAME}\n"
        f"**GAME:** {GAME_NAME}\n"
        "**A NEW ERA. A NEW LEGACY.**"
    ))
    await channel.send(embed=embed)

async def build_server(guild: discord.Guild):
    me = guild.me
    if me is None:
        raise RuntimeError("No pude identificar al bot dentro del servidor.")
    p = me.guild_permissions
    missing = []
    if not p.manage_roles: missing.append("Administrar roles")
    if not p.manage_channels: missing.append("Administrar canales")
    if not p.manage_guild: missing.append("Administrar servidor")
    if not p.send_messages: missing.append("Enviar mensajes")
    if not p.embed_links: missing.append("Insertar enlaces")
    if missing:
        raise RuntimeError("Al bot le faltan permisos: " + ", ".join(missing))

    await guild.edit(name=CLAN_NAME, reason="Nombre oficial del clan")

    created_roles = 0
    for name, color, perms in ROLE_PLAN:
        _, created = await get_or_create_role(guild, name, color, perms)
        created_roles += int(created)

    staff_roles = staff_role_list(guild)

    # Ajustar jerarquía de roles creados si Discord permite moverlos.
    positions = {}
    for index, (name, _, _) in enumerate(ROLE_PLAN):
        role = discord.utils.get(guild.roles, name=name)
        if role and role < me.top_role:
            positions[role] = max(1, me.top_role.position - index - 1)
    if positions:
        try:
            await guild.edit_role_positions(positions=positions)
        except discord.HTTPException:
            print("Aviso: no se pudo ajustar automáticamente la jerarquía de roles.")

    created_categories = 0
    created_text = 0
    created_voice = 0

    for group in CATEGORY_PLAN:
        private_category = group.get("private", False)
        category_mode = "staff" if private_category else None
        category_overwrites = make_overwrites(guild, staff_roles, category_mode) if category_mode else {}
        category, made = await get_or_create_category(guild, group["name"], category_overwrites)
        created_categories += int(made)

        for item in group["channels"]:
            name, key, title, description = item[:4]
            mode = item[4] if len(item) > 4 else ("staff" if private_category else "normal")
            if group.get("voice"):
                existing_voice = discord.utils.get(category.voice_channels, name=name)
                overwrites = make_overwrites(guild, staff_roles, "staff") if mode == "staff" else {}
                if existing_voice:
                    await existing_voice.edit(overwrites=overwrites,
                        reason=f"Actualizar permisos de {CLAN_NAME}")
                    continue
                await category.create_voice_channel(name, overwrites=overwrites,
                    reason=f"Canal de voz de {CLAN_NAME}")
                created_voice += 1
                continue

            overwrites = make_overwrites(guild, staff_roles, mode)
            channel, made = await get_or_create_text_channel(
                category, name, key, description, overwrites)
            if made:
                await post_channel_embed(channel, title, description)
                created_text += 1

    # Mensaje de bienvenida y despedida automáticos: los eventos usan estos canales.
    welcome = find_channel(guild, "welcome")
    goodbye = find_channel(guild, "goodbye")
    if welcome and not getattr(welcome, "_vbk_welcome_intro_sent", False):
        # La bienvenida de sistema se envía al entrar; este embed explica el canal.
        pass

    # Publicaciones especiales, enviadas solo si el canal está vacío de mensajes propios recientes.
    rules = find_channel(guild, "rules")
    if rules:
        existing = [m async for m in rules.history(limit=10)]
        if not any(m.author == guild.me and m.embeds for m in existing):
            body = "\n\n".join(f"**{i}. {t}**\n{d}" for i, (t, d) in enumerate(RULES, 1))
            await rules.send(embed=make_embed("📜 THE VBK CODE — OFFICIAL RULES",
                "Leé estas reglas antes de participar. La convivencia y el juego limpio sostienen nuestra comunidad.\n\n" + body,
                GOLD))

    presentation = find_channel(guild, "presentation")
    if presentation:
        existing = [m async for m in presentation.history(limit=10)]
        if not any(m.author == guild.me and m.embeds for m in existing):
            embed = make_embed("✦ THE VBK RENAISSANCE ✦",
                "**A NEW ERA. A NEW LEGACY.**\n\n"
                "Toda gran historia comienza con una idea. Toda nueva etapa nace cuando un grupo decide construir algo que lo trascienda.\n\n"
                "**QUIÉNES SOMOS**\n"
                "The VBK Renaissance es una comunidad de jugadores de **Ultimate Playgrounds** que busca crecer mediante la lealtad, la disciplina, el respeto y la superación.\n\n"
                "**NUESTRA FILOSOFÍA**\n"
                "⚜️ **Lealtad:** permanecer unidos y cuidar la confianza del equipo.\n"
                "⚔️ **Disciplina:** practicar, aprender y mejorar constantemente.\n"
                "👑 **Liderazgo:** guiar con responsabilidad y dar el ejemplo.\n"
                "🛡️ **Respeto:** competir con intensidad sin perder la deportividad.\n"
                "🏆 **Grandeza:** fijarnos metas y trabajar juntos para alcanzarlas.\n\n"
                "**NUESTROS OBJETIVOS**\n"
                "• Construir una comunidad activa, organizada y respetuosa.\n"
                "• Desarrollar jugadores mediante práctica y trabajo en equipo.\n"
                "• Participar en desafíos, duelos y torneos.\n"
                "• Formar alianzas sólidas con clanes compatibles.\n"
                "• Crear una identidad reconocible dentro de Ultimate Playgrounds.\n\n"
                "**NUESTRO LEMA**\n"
                "*A new era. A new legacy. The Renaissance has begun.*",
                LILAC)
            await presentation.send(embed=embed)

    alliance_info = find_channel(guild, "alliance_info")
    if alliance_info:
        existing = [m async for m in alliance_info.history(limit=10)]
        if not any(m.author == guild.me and m.embeds for m in existing):
            await alliance_info.send(embed=make_embed("🌐 THE VBK ALLIANCE NETWORK",
                "**Las alianzas se construyen con confianza, respeto y objetivos compartidos.**\n\n"
                "Para solicitar una alianza, presentá:\n"
                "1. Nombre y etiqueta del clan.\n"
                "2. Nombre del líder o representante.\n"
                "3. Juego principal y cantidad aproximada de miembros.\n"
                "4. Objetivo de la alianza y propuesta de colaboración.\n\n"
                "Una alianza solo se considera oficial cuando el liderazgo de VBK la confirma en **#allied-clans**.",
                LILAC))

    return created_roles, created_categories, created_text, created_voice

class ConfirmView(discord.ui.View):
    def __init__(self, owner_id: int):
        super().__init__(timeout=300)
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Esta vista previa pertenece a otra persona.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Construir servidor", emoji="🏛️",
                       style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None:
            await interaction.response.send_message("Usá el comando dentro del servidor.", ephemeral=True)
            return
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="🏛️ Construyendo THE VBK RENAISSANCE…", view=self)
        try:
            roles, categories, text_channels, voice_channels = await build_server(interaction.guild)
            await interaction.followup.send(
                "✅ **THE VBK RENAISSANCE quedó configurado.**\n"
                f"• Roles nuevos: **{roles}**\n"
                f"• Categorías nuevas: **{categories}**\n"
                f"• Canales de texto nuevos: **{text_channels}**\n"
                f"• Canales de voz nuevos: **{voice_channels}**\n\n"
                "La creación evita duplicar los canales VBK que ya reconoce. "
                "Asigná manualmente los roles a cada integrante y revisá la jerarquía del rol del bot.",
                ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send(
                "⚠️ Discord rechazó una acción. Revisá permisos y que el rol del bot esté por encima de los roles que administra. La construcción puede haber quedado parcial.",
                ephemeral=True)
        except Exception as exc:
            await interaction.followup.send(
                f"⚠️ La construcción se interrumpió: `{type(exc).__name__}: {exc}`. "
                "Revisá lo creado antes de volver a ejecutar.",
                ephemeral=True)

    @discord.ui.button(label="Cancelar", emoji="✖️",
                       style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(content="Construcción cancelada.", embed=None, view=self)

class VBKBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        print(f"Comandos sincronizados en el servidor {GUILD_ID}: {len(synced)}")

bot = VBKBot()

@bot.event
async def on_ready():
    print(f"Conectado como {bot.user} — {CLAN_NAME}")

@bot.event
async def on_member_join(member: discord.Member):
    channel = find_channel(member.guild, "welcome")
    if channel:
        embed = make_embed(
            f"✦ A NEW MEMBER JOINS THE RENAISSANCE",
            f"¡Démosle la bienvenida a {member.mention}!\n\n"
            f"Ahora formás parte de **{CLAN_NAME}**.\n"
            "Te recomendamos comenzar por **#rules**, leer nuestra presentación y saludar en **#introductions**.\n\n"
            "**A NEW ERA. A NEW LEGACY.**",
            LILAC)
        await channel.send(embed=embed)

@bot.event
async def on_member_remove(member: discord.Member):
    channel = find_channel(member.guild, "goodbye")
    if channel:
        embed = make_embed(
            "A MEMBER HAS LEFT",
            f"**{discord.utils.escape_markdown(member.display_name)}** dejó el servidor.\n"
            "Le agradecemos el tiempo compartido y le deseamos lo mejor.",
            PURPLE)
        await channel.send(embed=embed)

@bot.tree.command(name="armar_server",
                  description="Construye el servidor oficial de The VBK Renaissance")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
async def armar_server(interaction: discord.Interaction):
    if interaction.guild is None or interaction.guild.id != GUILD_ID:
        await interaction.response.send_message(
            "Este bot está configurado para el servidor oficial de VBK.", ephemeral=True)
        return
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "Solo un administrador del servidor puede ejecutar esta construcción.", ephemeral=True)
        return

    preview = make_embed(
        f"✦ {CLAN_NAME} | SERVER BUILDER",
        f"**GAME:** {GAME_NAME}\n\n"
        "Esta construcción organiza el servidor con estética renacentista oscura en violeta y dorado.\n\n"
        "**INCLUYE**\n"
        "• Categorías de bienvenida, comunidad, juego, alianzas, staff y voz.\n"
        "• Roles de liderazgo, administración, moderación, diplomacia y miembros.\n"
        "• Permisos diferenciados y espacios privados.\n"
        "• Embeds explicativos para los canales de texto.\n"
        "• Reglamento y presentación oficial del clan.\n"
        "• Bienvenida y despedida automáticas.\n"
        "• Nombre del servidor: **THE VBK RENAISSANCE**\n\n"
        "⚠️ No elimina canales ni roles existentes. Reconoce los canales VBK ya creados para reducir duplicados.\n"
        "La asignación de roles a personas se realiza manualmente.",
        LILAC)
    await interaction.response.send_message(
        embed=preview, view=ConfirmView(interaction.user.id), ephemeral=True)

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("Falta la variable DISCORD_TOKEN en Railway.")

bot.run(token)
