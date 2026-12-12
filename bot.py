import os
import discord
from discord import app_commands

# ============================================================
# THE VBK RENAISSANCE | ULTIMATE PLAYGROUNDS
# Archivo único: bot.py
# Railway variable: DISCORD_TOKEN
# Discord Developer Portal: activar Server Members Intent
# Comandos: /armar_server y /actualizar_embeds
# ============================================================

CLAN_NAME = "THE VBK RENAISSANCE"
GAME_NAME = "ULTIMATE PLAYGROUNDS"
GUILD_ID = 1581203480410849302

PURPLE = 0x7541A8
LILAC = 0xC7A4E8
GOLD = 0xE8C879
DARK = 0x21182B
EMBED_MARKER = "VBK_RENAISSANCE_EMBED:"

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
    ("🧪┃Trial Moderator", 0x8056A5, dict(manage_messages=True, moderate_members=True)),
    ("🎉┃Event Manager", 0xD47EAA, dict(manage_events=True, create_events=True)),
    ("🤝┃Diplomat", 0x55A6A6, {}),
    ("⚔️┃Elite Member", 0x8B77D1, {}),
    ("🗡️┃Member", 0x6D5A91, {}),
    ("🌑┃Trial Member", 0x51465E, {}),
    ("🤖┃Bots", 0x5865F2, {}),
]

RULES = [
    ("Respeto mutuo", "Tratamos a todos con respeto. Quedan fuera el acoso, los ataques personales y la discriminación."),
    ("Orden", "Usá cada canal para su propósito. Evitá spam, flood y menciones innecesarias."),
    ("Juego limpio", "No se permite promover trampas, exploits ni conductas que arruinen la experiencia de otros."),
    ("Privacidad", "No compartas datos personales ni conversaciones privadas sin permiso."),
    ("Contenido apropiado", "Mantené el contenido dentro de las normas de Discord y de una comunidad respetuosa."),
    ("Staff", "Las decisiones de moderación deben tratarse con respeto. Las apelaciones se hablan por los medios correspondientes."),
    ("Alianzas", "Solo el liderazgo o un Diplomat autorizado puede confirmar acuerdos oficiales."),
]

# Cada canal: nombre, clave, título, descripción, modo
CATEGORY_PLAN = [
    {"name": "╭・✦ START HERE", "channels": [
        ("「👋」welcome", "welcome", "WELCOME TO THE RENAISSANCE", "Punto de entrada para cada integrante. Leé las indicaciones iniciales y empezá por las reglas y la presentación.", "read_only"),
        ("「🌙」goodbye", "goodbye", "UNTIL OUR PATHS CROSS AGAIN", "Espacio de despedida para quienes dejan la comunidad. Gracias por haber sido parte de esta etapa.", "read_only"),
        ("「📜」rules", "rules", "THE VBK CODE", "Reglamento oficial de The VBK Renaissance. La convivencia y el juego limpio son la base del clan.", "read_only"),
        ("「📣」announcements", "announcements", "OFFICIAL ANNOUNCEMENTS", "Novedades oficiales, convocatorias, cambios, eventos y comunicados del liderazgo.", "read_only"),
        ("「🧭」server-guide", "guide", "SERVER GUIDE", "Guía rápida para orientarte por las categorías y conocer el funcionamiento del servidor.", "read_only"),
        ("「📖」official-presentation", "presentation", "THE VBK RENAISSANCE — OFFICIAL PRESENTATION", "Historia, identidad, filosofía, objetivos y visión de futuro del clan.", "read_only"),
        ("「🎖️」role-guide", "roles", "THE VBK HIERARCHY — ROLE GUIDE", "Guía sencilla de los rangos del servidor, su importancia y el orden jerárquico.", "read_only"),
    ]},
    {"name": "├・✦ COMMUNITY", "channels": [
        ("「💬」general", "general", "GENERAL CHAT", "Espacio principal para conversar, compartir ideas y convivir con otros miembros.", "normal"),
        ("「🙋」introductions", "introductions", "INTRODUCE YOURSELF", "Presentate ante la comunidad usando la plantilla. Podés copiarla y modificarla a tu gusto.", "normal"),
        ("「📸」clips-and-media", "media", "CLIPS & MEDIA", "Compartí clips, capturas, jugadas, ediciones y momentos memorables de Ultimate Playgrounds.", "normal"),
        ("「🤝」looking-for-team", "lfg", "FIND YOUR TEAM", "Buscá compañeros para partidas, entrenamientos, duelos y actividades grupales.", "normal"),
        ("「💡」suggestions", "suggestions", "SUGGESTIONS & FEEDBACK", "Proponé mejoras para el clan, el servidor, los eventos y la experiencia de la comunidad.", "normal"),
    ]},
    {"name": "├・✦ ULTIMATE PLAYGROUNDS", "channels": [
        ("「⚔️」duels-and-matches", "matches", "DUELS & MATCHES", "Organizá duelos y partidas amistosas o competitivas. Aclará formato y condiciones.", "normal"),
        ("「🥋」training-room", "training", "TRAINING ROOM", "Coordiná prácticas de movimiento, adaptación, combos, reacción y fluidez.", "normal"),
        ("「🧠」strategies", "strategies", "STRATEGY ROOM", "Compartí tácticas, análisis de enfrentamientos, consejos y coordinación.", "normal"),
        ("「🏆」tournaments", "tournaments", "TOURNAMENTS", "Información de torneos, fechas, resultados, reglas competitivas y desafíos.", "normal"),
        ("「🎯」recruitment", "recruitment", "JOIN THE RENAISSANCE", "Información de ingreso, requisitos, pruebas y convocatorias de reclutamiento.", "normal"),
    ]},
    {"name": "├・✦ ALLIANCE NETWORK", "channels": [
        ("「🌐」alliance-info", "alliance_info", "THE VBK ALLIANCE NETWORK", "Qué es una alianza, qué ofrece y qué responsabilidades asumen los clanes aliados.", "read_only"),
        ("「📜」allied-clans", "allied_clans", "OUR ALLIES", "Registro oficial de clanes aliados confirmados por el liderazgo de VBK.", "read_only"),
        ("「📨」alliance-requests", "alliance_requests", "REQUEST AN ALLIANCE", "Canal para presentar solicitudes formales de alianza. Usá la plantilla incluida en el embed.", "normal"),
        ("「🕊️」diplomatic-chat", "diplomatic_chat", "DIPLOMATIC LOUNGE", "Espacio de coordinación diplomática para representantes autorizados.", "diplomacy"),
    ]},
    {"name": "├・✦ STAFF HQ", "private": True, "channels": [
        ("「🔒」staff-chat", "staff", "STAFF COORDINATION", "Espacio privado para coordinar moderación, reclutamiento, eventos y tareas del clan.", "staff"),
        ("「📋」staff-notes", "staffnotes", "STAFF NOTES", "Notas internas para decisiones y organización administrativa. No guardes datos personales sensibles.", "staff"),
        ("「🚨」incident-reports", "reports", "INCIDENT REPORTS", "Registro privado y objetivo de reportes e incidentes de moderación.", "staff"),
    ]},
    {"name": "╰・✦ VOICE CHANNELS", "voice": True, "channels": [
        ("「🔊」Lobby", "voice_lobby", "Lobby voice", "Sala general para conversar y conocer a otros miembros."),
        ("「⚔️」Duel Room", "voice_duel", "Duel room", "Sala para coordinar duelos y comentar partidas."),
        ("「🛡️」Squad 1", "voice_squad1", "Squad 1", "Sala de voz para el primer equipo."),
        ("「🛡️」Squad 2", "voice_squad2", "Squad 2", "Sala de voz para el segundo equipo."),
        ("「🎙️」Staff Voice", "voice_staff", "Staff voice", "Sala privada para reuniones del equipo.", "staff"),
    ]},
]

ROLE_GUIDE = (
    "**JERARQUÍA — DE MAYOR A MENOR**\n\n"
    "👑 **1. Owner** — Máxima autoridad interna del clan. Define el rumbo y toma las decisiones finales. "
    "El dueño real del servidor sigue siendo la cuenta propietaria de Discord.\n\n"
    "⚜️ **2. Administrator** — Gestiona la estructura, configuración y administración general del servidor.\n\n"
    "🛡️ **3. Head Moderator** — Coordina al equipo de moderación y supervisa que se apliquen las normas.\n\n"
    "🔨 **4. Moderator** — Mantiene el orden, atiende reportes y ayuda a resolver conflictos.\n\n"
    "🧪 **5. Trial Moderator** — Aprende las tareas de moderación bajo supervisión antes de asumir más responsabilidades.\n\n"
    "🎉 **6. Event Manager** — Organiza eventos, actividades, torneos y dinámicas comunitarias.\n\n"
    "🤝 **7. Diplomat** — Representa a VBK ante otros clanes y coordina relaciones y alianzas.\n\n"
    "⚔️ **8. Elite Member** — Miembro destacado por su compromiso, actividad, experiencia o aportes.\n\n"
    "🗡️ **9. Member** — Integrante oficial que ya forma parte de la comunidad.\n\n"
    "🌑 **10. Trial Member** — Aspirante en etapa de prueba y adaptación al clan.\n\n"
    "🤖 **11. Bots** — Rol identificador para las cuentas automatizadas.\n\n"
    "**IMPORTANTE:** el rango no determina el valor de una persona. Los ascensos se basan en confianza, "
    "responsabilidad, conducta y contribución. Los roles se asignan manualmente por el liderazgo."
)

PRESENTATION = (
    "**A NEW ERA. A NEW LEGACY.**\n\n"
    "**¿CÓMO EMPEZÓ TODO?**\n"
    "La historia de THE VBK RENAISSANCE empezó de la forma menos solemne posible: un día, por puro aburrimiento, "
    "surgió la idea de crear un servidor, reunir gente y ver hasta dónde podía llegar el proyecto. Lo que podía "
    "haber sido una ocurrencia de un rato terminó convirtiéndose en una comunidad con nombre, identidad y objetivos.\n\n"
    "No nació con la intención de aparentar grandeza. Nació para pasarla bien, jugar, conocer personas y construir "
    "algo propio. Con el tiempo, esa idea tomó forma: organizar equipos, entrenar, competir, crear amistades y "
    "representar al clan con orgullo.\n\n"
    "**QUIÉNES SOMOS**\n"
    "Somos una comunidad de jugadores de **Ultimate Playgrounds** que busca crecer mediante la lealtad, la disciplina, "
    "el respeto y la superación. Cada integrante aporta algo distinto a esta historia.\n\n"
    "**NUESTRA FILOSOFÍA**\n"
    "⚜️ **Lealtad:** cuidar la confianza y permanecer unidos.\n"
    "⚔️ **Disciplina:** practicar, aprender y mejorar.\n"
    "🛡️ **Respeto:** competir con intensidad sin perder la deportividad.\n"
    "👑 **Responsabilidad:** liderar con el ejemplo y cumplir la palabra.\n"
    "🏆 **Superación:** convertir cada desafío en una oportunidad para crecer.\n\n"
    "**NUESTROS OBJETIVOS**\n"
    "• Construir una comunidad activa y organizada.\n"
    "• Desarrollar jugadores mediante práctica y trabajo en equipo.\n"
    "• Participar en duelos, desafíos y torneos.\n"
    "• Formar alianzas sólidas con clanes compatibles.\n"
    "• Crear una identidad reconocible dentro de Ultimate Playgrounds.\n\n"
    "**NUESTRO LEMA**\n"
    "*A new era. A new legacy. The Renaissance has begun.*"
)

INTRO_TEMPLATE = (
    "```md\n"
    "╭・✦ PRESENTACIÓN PERSONAL\n"
    "│ Nombre / apodo:\n"
    "│ Edad (opcional):\n"
    "│ País o zona horaria (opcional):\n"
    "│ Usuario de Roblox:\n"
    "│ Experiencia en Ultimate Playgrounds:\n"
    "│ Estilo de juego:\n"
    "│ Personaje o habilidad favorita:\n"
    "│ ¿Qué buscás en VBK?:\n"
    "│ Algo más sobre vos:\n"
    "╰・✦ ¡BIENVENIDO/A!\n"
    "```\n"
    "La plantilla es totalmente opcional: copiá, pegá, borrá o agregá lo que quieras. "
    "Compartí únicamente la información con la que te sientas cómodo."
)

ALLIANCE_INFO = (
    "**¿QUÉ ES UNA ALIANZA?**\n"
    "Una alianza es un acuerdo de cooperación entre VBK y otro clan. Busca crear una relación estable, "
    "respetuosa y beneficiosa para ambas comunidades.\n\n"
    "**BENEFICIOS POSIBLES**\n"
    "• Organizar partidas, scrims y eventos conjuntos.\n"
    "• Compartir convocatorias y torneos.\n"
    "• Mantener comunicación entre representantes.\n"
    "• Colaborar en actividades y resolver conflictos mediante diálogo.\n\n"
    "**RESPONSABILIDADES**\n"
    "• Respetar a los miembros del otro clan.\n"
    "• Cumplir los acuerdos aceptados.\n"
    "• Evitar provocaciones, raids y conflictos deliberados.\n"
    "• Avisar si cambia el liderazgo o la situación de la alianza.\n\n"
    "**CONFIRMACIÓN OFICIAL**\n"
    "Una solicitud no equivale a una alianza aprobada. Solo será oficial cuando un representante autorizado de VBK "
    "la acepte y el acuerdo aparezca publicado en **#allied-clans**."
)

ALLIANCE_REQUEST = (
    "**¿QUERÉS FORMAR UNA ALIANZA CON VBK?**\n"
    "El líder o representante autorizado del clan debe publicar una solicitud clara y completa. "
    "El equipo diplomático revisará la propuesta y responderá cuando haya una decisión.\n\n"
    "**PLANTILLA DE SOLICITUD**\n"
    "```md\n"
    "╭・✦ ALLIANCE REQUEST\n"
    "│ Nombre del clan:\n"
    "│ Tag / abreviatura:\n"
    "│ Servidor de Discord (invitación):\n"
    "│ Nombre del líder:\n"
    "│ Representante de contacto:\n"
    "│ Juego principal:\n"
    "│ Cantidad aproximada de miembros:\n"
    "│ ¿Qué tipo de alianza proponen?:\n"
    "│ ¿Qué pueden aportar ambas partes?:\n"
    "│ ¿Tienen alianzas actuales? (opcional):\n"
    "╰・✦ END OF REQUEST\n"
    "```\n"
    "**CRITERIOS DE EVALUACIÓN**\n"
    "• Comunidad real y mínimamente organizada.\n"
    "• Representante identificable y respetuoso.\n"
    "• Compatibilidad de objetivos y actividad.\n"
    "• Disposición a respetar los acuerdos.\n\n"
    "**IMPORTANTE:** no publiques invitaciones engañosas ni información privada. Enviar la solicitud no garantiza "
    "su aprobación. La decisión final corresponde al liderazgo de VBK."
)

CHANNEL_CONTENT = {
    "welcome": ("WELCOME TO THE RENAISSANCE", "¡Bienvenido/a, {mention}! Ya sos parte de **THE VBK RENAISSANCE**.\n\n"
        "**PRIMEROS PASOS**\n1. Leé **#rules**.\n2. Conocé nuestra historia en **#official-presentation**.\n"
        "3. Presentate en **#introductions**.\n4. Revisá **#server-guide** y elegí dónde participar.\n\n"
        "¡Que empiece tu historia en VBK! ⚜️"),
    "goodbye": ("UNTIL OUR PATHS CROSS AGAIN", "Este canal registra las despedidas de quienes dejan la comunidad. "
        "Agradecemos el tiempo compartido y les deseamos lo mejor en sus próximos caminos."),
    "rules": ("📜 THE VBK CODE — OFFICIAL RULES", "Leé estas normas antes de participar.\n\n" +
        "\n\n".join(f"**{i}. {t}**\n{d}" for i, (t, d) in enumerate(RULES, 1))),
    "announcements": ("📣 OFFICIAL ANNOUNCEMENTS", "Este canal reúne comunicados oficiales del liderazgo: novedades, cambios, "
        "convocatorias, eventos y resultados. Activá las notificaciones si querés enterarte de las novedades."),
    "guide": ("🧭 SERVER GUIDE", "**START HERE:** reglas, bienvenida, presentación y guía.\n"
        "**COMMUNITY:** conversación, presentaciones, clips, búsqueda de equipo y sugerencias.\n"
        "**ULTIMATE PLAYGROUNDS:** duelos, entrenamiento, estrategias, torneos y reclutamiento.\n"
        "**ALLIANCE NETWORK:** información, clanes aliados, solicitudes y diplomacia.\n"
        "**STAFF HQ:** espacio privado del equipo.\n\n"
        "Usá cada canal para su tema y consultá al staff si necesitás ayuda."),
    "presentation": ("✦ THE VBK RENAISSANCE ✦", PRESENTATION),
    "roles": ("🎖️ THE VBK HIERARCHY — ROLE GUIDE", ROLE_GUIDE),
    "introductions": ("🙋 INTRODUCE YOURSELF", "¡Queremos conocerte! Podés copiar esta plantilla y modificarla libremente:\n\n" + INTRO_TEMPLATE),
    "media": ("📸 CLIPS & MEDIA", "Compartí clips, capturas, jugadas, ediciones y momentos memorables de Ultimate Playgrounds. "
        "Dale contexto a tus publicaciones y respetá la privacidad de los demás."),
    "lfg": ("🤝 FIND YOUR TEAM", "Para encontrar equipo, indicá qué actividad buscás, horario aproximado, cantidad de jugadores "
        "y requisitos. Ejemplo: **Busco:** entrenamiento / **Horario:** tarde / **Jugadores:** 2."),
    "suggestions": ("💡 SUGGESTIONS & FEEDBACK", "Las ideas constructivas ayudan a mejorar VBK. Explicá qué proponés, qué problema resuelve "
        "y cómo podría aplicarse. El staff revisará las sugerencias."),
    "matches": ("⚔️ DUELS & MATCHES", "Organizá partidas y desafíos con claridad.\n\n"
        "**Incluí:** participantes, modalidad, reglas acordadas, horario y resultado final. "
        "Mantené el respeto tanto al ganar como al perder."),
    "training": ("🥋 TRAINING ROOM", "Usá este espacio para coordinar prácticas y mejorar movimiento, adaptación, combos, reacción y fluidez. "
        "Compartí ejercicios, objetivos y avances sin menospreciar a otros jugadores."),
    "strategies": ("🧠 STRATEGY ROOM", "Compartí análisis, tácticas, consejos y coordinación para Ultimate Playgrounds. "
        "Explicá el contexto de cada estrategia para que otros puedan aprender y aportar."),
    "tournaments": ("🏆 TOURNAMENTS", "Publicaciones sobre torneos, fechas, formatos, reglas, cuadros y resultados. "
        "Toda competición debe tener condiciones claras y conocidas por sus participantes."),
    "recruitment": ("🎯 JOIN THE RENAISSANCE", "¿Querés entrar a VBK? Presentate y esperá una convocatoria del staff. "
        "El proceso puede incluir una charla, período de prueba y evaluación de juego limpio, actitud, adaptación y trabajo en equipo. "
        "No se permiten promesas de ascenso automático."),
    "alliance_info": ("🌐 THE VBK ALLIANCE NETWORK", ALLIANCE_INFO),
    "allied_clans": ("📜 OUR ALLIES", "Este es el registro de alianzas oficialmente reconocidas por THE VBK RENAISSANCE.\n\n"
        "Un clan solo se considera aliado cuando el liderazgo de VBK confirma el acuerdo y lo publica acá. "
        "Las solicitudes pendientes no se consideran alianzas oficiales."),
    "alliance_requests": ("📨 REQUEST AN ALLIANCE", ALLIANCE_REQUEST),
    "diplomatic_chat": ("🕊️ DIPLOMATIC LOUNGE", "Espacio para representantes diplomáticos autorizados. "
        "Coordiná acuerdos, eventos conjuntos y comunicaciones con respeto. Los compromisos oficiales deben quedar confirmados "
        "por el liderazgo de VBK."),
    "staff": ("🔒 STAFF COORDINATION", "Coordinación interna de moderación, reclutamiento, eventos y tareas operativas. "
        "Mantené las conversaciones profesionales y registrá decisiones importantes en el canal correspondiente."),
    "staffnotes": ("📋 STAFF NOTES", "Usá este canal para notas administrativas y seguimientos. Escribí información objetiva, "
        "relevante y respetuosa. Evitá guardar datos personales sensibles."),
    "reports": ("🚨 INCIDENT REPORTS", "Registrá incidentes de forma objetiva: qué ocurrió, cuándo, canal implicado, personas involucradas "
        "y medidas tomadas. Evitá especulaciones y compartí solo lo necesario con el staff."),
}

def make_embed(title: str, description: str, color: int = PURPLE, key: str = "general"):
    embed = discord.Embed(title=title[:256], description=description[:4000],
                          colour=discord.Colour(color))
    embed.set_footer(text=f"{CLAN_NAME} • {GAME_NAME} • {EMBED_MARKER}{key}")
    return embed

def find_channel(guild: discord.Guild, key: str):
    marker = f"vbk_key={key}"
    return next((c for c in guild.channels if isinstance(c, discord.TextChannel)
                 and c.topic and marker in c.topic), None)

def staff_role_list(guild: discord.Guild):
    names = {r[0] for r in ROLE_PLAN[:7]}
    return [r for r in guild.roles if r.name in names]

def make_overwrites(guild, staff_roles, mode):
    overwrites = {}
    if mode in ("staff", "diplomacy"):
        overwrites[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True)
    elif mode == "read_only":
        overwrites[guild.default_role] = discord.PermissionOverwrite(
            view_channel=True, send_messages=False, read_message_history=True, add_reactions=True)
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True)
    return overwrites

async def get_or_create_role(guild, name, color, permissions):
    role = discord.utils.get(guild.roles, name=name)
    if role:
        return role, False
    role = await guild.create_role(name=name, colour=discord.Colour(color),
        permissions=discord.Permissions(**permissions), hoist=True, mentionable=False,
        reason=f"Configuración de {CLAN_NAME}")
    return role, True

async def get_or_create_category(guild, name, overwrites):
    category = discord.utils.get(guild.categories, name=name)
    if category:
        await category.edit(overwrites=overwrites, reason=f"Actualizar {CLAN_NAME}")
        return category, False
    return await guild.create_category(name, overwrites=overwrites,
        reason=f"Estructura de {CLAN_NAME}"), True

async def get_or_create_text_channel(category, name, key, description, overwrites):
    marker = f"vbk_key={key}"
    channel = next((c for c in category.text_channels
                    if c.name == name or (c.topic and marker in c.topic)), None)
    topic = f"{marker} | {description}"[:1024]
    if channel:
        await channel.edit(topic=topic, overwrites=overwrites,
                           reason=f"Actualizar canal de {CLAN_NAME}")
        return channel, False
    channel = await category.create_text_channel(name, topic=topic, overwrites=overwrites,
        reason=f"Canal oficial de {CLAN_NAME}")
    return channel, True

async def upsert_embed(channel, key, title, description, color=PURPLE):
    """Actualiza el embed VBK existente; si no existe, publica uno nuevo."""
    marker = f"{EMBED_MARKER}{key}"
    async for message in channel.history(limit=50):
        if message.author == channel.guild.me and message.embeds:
            footer = message.embeds[0].footer.text or ""
            if marker in footer:
                await message.edit(embed=make_embed(title, description, color, key))
                return "updated"
    await channel.send(embed=make_embed(title, description, color, key))
    return "created"

async def publish_all_embeds(guild):
    created = updated = skipped = 0
    for key, (title, description) in CHANNEL_CONTENT.items():
        channel = find_channel(guild, key)
        if channel is None:
            skipped += 1
            continue
        color = GOLD if key == "rules" else LILAC if key in {
            "presentation", "roles", "introductions", "alliance_info", "alliance_requests"
        } else PURPLE
        result = await upsert_embed(channel, key, title, description, color)
        if result == "created":
            created += 1
        else:
            updated += 1
    return created, updated, skipped

async def build_server(guild: discord.Guild):
    me = guild.me
    if me is None:
        raise RuntimeError("No pude identificar al bot dentro del servidor.")
    perms = me.guild_permissions
    missing = [label for attr, label in [
        ("manage_roles", "Administrar roles"), ("manage_channels", "Administrar canales"),
        ("manage_guild", "Administrar servidor"), ("send_messages", "Enviar mensajes"),
        ("embed_links", "Insertar enlaces"), ("read_message_history", "Leer historial")
    ] if not getattr(perms, attr)]
    if missing:
        raise RuntimeError("Al bot le faltan permisos: " + ", ".join(missing))

    await guild.edit(name=CLAN_NAME, reason="Nombre oficial del clan")
    created_roles = 0
    for name, color, role_perms in ROLE_PLAN:
        _, made = await get_or_create_role(guild, name, color, role_perms)
        created_roles += int(made)

    staff_roles = staff_role_list(guild)
    # Los roles solo pueden moverse por debajo del rol más alto del bot.
    positions = {}
    for index, (name, _, _) in enumerate(ROLE_PLAN):
        role = discord.utils.get(guild.roles, name=name)
        if role and role < me.top_role:
            positions[role] = max(1, me.top_role.position - index - 1)
    if positions:
        try:
            await guild.edit_role_positions(positions=positions)
        except discord.HTTPException as exc:
            print(f"No se pudo ajustar la jerarquía automáticamente: {exc}")

    created_categories = created_text = created_voice = 0
    for group in CATEGORY_PLAN:
        private = group.get("private", False)
        category_overwrites = make_overwrites(guild, staff_roles, "staff") if private else {}
        category, made = await get_or_create_category(guild, group["name"], category_overwrites)
        created_categories += int(made)

        for item in group["channels"]:
            name, key, title, description = item[:4]
            mode = item[4] if len(item) > 4 else ("staff" if private else "normal")
            if group.get("voice"):
                voice = discord.utils.get(category.voice_channels, name=name)
                overwrites = make_overwrites(guild, staff_roles, "staff") if mode == "staff" else {}
                if voice:
                    await voice.edit(overwrites=overwrites, reason=f"Actualizar {CLAN_NAME}")
                else:
                    await category.create_voice_channel(name, overwrites=overwrites,
                        reason=f"Canal de voz de {CLAN_NAME}")
                    created_voice += 1
                continue
            overwrites = make_overwrites(guild, staff_roles, mode)
            _, was_created = await get_or_create_text_channel(
                category, name, key, description, overwrites)
            created_text += int(was_created)

    embeds_created, embeds_updated, embeds_skipped = await publish_all_embeds(guild)
    return (created_roles, created_categories, created_text, created_voice,
            embeds_created, embeds_updated, embeds_skipped)

class ConfirmView(discord.ui.View):
    def __init__(self, owner_id: int):
        super().__init__(timeout=300)
        self.owner_id = owner_id

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Esta vista previa pertenece a otra persona.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Construir / actualizar", emoji="🏛️",
                       style=discord.ButtonStyle.success)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild is None:
            await interaction.response.send_message("Usá el comando dentro del servidor.", ephemeral=True)
            return
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(
            content="🏛️ Construyendo y actualizando THE VBK RENAISSANCE…", view=self)
        try:
            result = await build_server(interaction.guild)
            roles, cats, texts, voices, emb_new, emb_updated, skipped = result
            await interaction.followup.send(
                "✅ **THE VBK RENAISSANCE fue configurado/actualizado.**\n"
                f"• Roles nuevos: **{roles}**\n• Categorías nuevas: **{cats}**\n"
                f"• Canales de texto nuevos: **{texts}**\n• Canales de voz nuevos: **{voices}**\n"
                f"• Embeds publicados: **{emb_new}**\n• Embeds actualizados: **{emb_updated}**\n"
                f"• Canales sin encontrar: **{skipped}**\n\n"
                "Los roles de los integrantes se asignan manualmente. Revisá la jerarquía del rol del bot.",
                ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send(
                "⚠️ Discord rechazó una acción. Revisá permisos y la posición del rol del bot. "
                "La operación puede haber quedado parcial.", ephemeral=True)
        except Exception as exc:
            print(f"Error construyendo servidor: {type(exc).__name__}: {exc}")
            await interaction.followup.send(
                f"⚠️ La operación se interrumpió: `{type(exc).__name__}: {exc}`. "
                "Revisá lo creado antes de volver a ejecutarla.", ephemeral=True)

    @discord.ui.button(label="Cancelar", emoji="✖️", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction, button):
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
        print(f"Comandos sincronizados en {GUILD_ID}: {len(synced)}")

bot = VBKBot()

@bot.event
async def on_ready():
    print(f"Conectado como {bot.user} — {CLAN_NAME}")

@bot.event
async def on_member_join(member: discord.Member):
    channel = find_channel(member.guild, "welcome")
    if channel:
        title, body = CHANNEL_CONTENT["welcome"]
        await channel.send(embed=make_embed(title, body.format(mention=member.mention), LILAC, "welcome_auto"))

@bot.event
async def on_member_remove(member: discord.Member):
    channel = find_channel(member.guild, "goodbye")
    if channel:
        await channel.send(embed=make_embed(
            "A MEMBER HAS LEFT",
            f"**{discord.utils.escape_markdown(member.display_name)}** dejó el servidor. "
            "Le agradecemos el tiempo compartido y le deseamos lo mejor.",
            PURPLE, "goodbye_auto"))

@bot.tree.command(name="armar_server",
                  description="Construye y configura The VBK Renaissance")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
async def armar_server(interaction: discord.Interaction):
    if interaction.guild_id != GUILD_ID:
        await interaction.response.send_message(
            "Este bot está configurado para el servidor oficial de VBK.", ephemeral=True)
        return
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "Solo un administrador puede ejecutar esta operación.", ephemeral=True)
        return
    preview = make_embed(
        f"✦ {CLAN_NAME} | SERVER BUILDER",
        f"**GAME:** {GAME_NAME}\n\n"
        "Esta operación crea o actualiza categorías, canales, roles y los embeds informativos.\n\n"
        "**CONTENIDO ESPECIAL**\n"
        "• Presentación con la historia del clan (sí, empezó por aburrimiento).\n"
        "• Plantilla copiable y editable para presentaciones personales.\n"
        "• Ranking explicado de todos los roles.\n"
        "• Información de alianzas y plantilla de solicitud.\n"
        "• Embeds informativos en los canales principales.\n\n"
        "No elimina canales ni roles existentes. Los roles de usuarios se asignan manualmente.",
        LILAC, "builder_preview")
    await interaction.response.send_message(
        embed=preview, view=ConfirmView(interaction.user.id), ephemeral=True)

@bot.tree.command(name="actualizar_embeds",
                  description="Publica o actualiza los embeds informativos de los canales VBK")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
async def actualizar_embeds(interaction: discord.Interaction):
    if interaction.guild_id != GUILD_ID:
        await interaction.response.send_message(
            "Este bot está configurado para el servidor oficial de VBK.", ephemeral=True)
        return
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "Solo un administrador puede actualizar los embeds.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        created, updated, skipped = await publish_all_embeds(interaction.guild)
        await interaction.followup.send(
            "✨ **Embeds de VBK actualizados.**\n"
            f"• Publicados: **{created}**\n• Editados: **{updated}**\n"
            f"• Canales no encontrados: **{skipped}**",
            ephemeral=True)
    except Exception as exc:
        print(f"Error actualizando embeds: {type(exc).__name__}: {exc}")
        await interaction.followup.send(
            f"⚠️ Error al actualizar: `{type(exc).__name__}: {exc}`", ephemeral=True)

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("Falta la variable DISCORD_TOKEN en Railway.")

bot.run(token)
