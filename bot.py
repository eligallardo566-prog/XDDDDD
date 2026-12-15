import os
import discord
from discord import app_commands

# ============================================================
# THE VBK RENAISSANCE | ULTIMATE PLAYGROUNDS
# Archivo único: bot.py
# Railway variable: DISCORD_TOKEN
# Discord Developer Portal: activar Server Members Intent
# Comandos: /armar_server, /actualizar_embeds, /crear_guia_staff y /crear_guia_roles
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
        ("「📚」staff-guide", "staff_guide", "STAFF HANDBOOK — PC & MOBILE", "Manual detallado para administrar y moderar el servidor desde computadora o celular.", "staff"),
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


ROLE_LIMITS_PAGES = [
    ("⚜️ THE VBK RANK SYSTEM — JERARQUÍA Y AUTORIDAD", """
**ORDEN OFICIAL — DE MAYOR A MENOR**

1. 👑 **Owner**
2. ⚜️ **Administrator**
3. 🛡️ **Head Moderator**
4. 🔨 **Moderator**
5. 🧪 **Trial Moderator**
6. 🎉 **Event Manager**
7. 🤝 **Diplomat**
8. ⚔️ **Elite Member**
9. 🗡️ **Member**
10. 🌑 **Trial Member**
11. 🤖 **Bots**

**¿PARA QUÉ EXISTE ESTA JERARQUÍA?**
Cada rango tiene una función distinta. Tener un rango no autoriza a realizar tareas que no corresponden a sus permisos ni a pasar por encima de la cadena de mando.

**REGLAS GENERALES**
• Respetar a los miembros y al resto del equipo, sin importar el rango.
• Usar los permisos solo para tareas relacionadas con VBK.
• Evitar decisiones impulsivas o represalias personales.
• Registrar y comunicar las acciones importantes de moderación.
• Si una situación supera la autoridad propia, detenerse y escalarla al rango correspondiente.

Los permisos listados en esta guía son los configurados por el bot al crear los roles. Los permisos adicionales de canales, categorías o integraciones pueden modificar lo que alguien puede hacer en un espacio concreto.
"""),
    ("👑 OWNER & ⚜️ ADMINISTRATOR — DIRECCIÓN Y GESTIÓN", """
👑 **OWNER — Máxima autoridad interna del clan**

**Responsabilidades:** definir la dirección de VBK, establecer objetivos, tomar decisiones finales sobre la organización y supervisar al equipo de liderazgo.

**Permisos configurados:** `Administrator` de Discord, que concede acceso administrativo amplio a nivel de servidor.

**Límites y criterio:** el rol llamado Owner dentro de VBK no reemplaza al propietario real de Discord. La propiedad técnica del servidor sigue perteneciendo a la cuenta que figura como dueña en Discord. Incluso con permisos amplios, las acciones deben respetar las reglas de Discord y los acuerdos internos.

⚜️ **ADMINISTRATOR — Administración general**

**Responsabilidades:** mantener la estructura del servidor, coordinar la administración, revisar permisos y roles, resolver problemas administrativos y supervisar el funcionamiento general.

**Permisos configurados:** Administrar servidor, administrar roles, administrar canales, ver registro de auditoría, gestionar mensajes, gestionar webhooks, expulsar miembros, banear miembros, moderar miembros, gestionar apodos y gestionar eventos.

**Límites:** no tiene el permiso `Administrator` por defecto. Debe respetar la autoridad del Owner y comunicar cambios importantes. Los permisos de Discord siguen sujetos a la jerarquía de roles: no puede gestionar roles que estén por encima del rol más alto que tenga asignado.
"""),
    ("🛡️ HEAD MODERATOR, 🔨 MODERATOR & 🧪 TRIAL MODERATOR", """
🛡️ **HEAD MODERATOR — Coordinación de moderación**

**Responsabilidades:** organizar al equipo de moderación, orientar a los moderadores, revisar reportes complejos, supervisar la aplicación de las reglas y elevar al liderazgo los casos delicados.

**Permisos configurados:** ver registro de auditoría, gestionar mensajes, expulsar miembros, moderar miembros, gestionar apodos y gestionar hilos.

**Límites:** no tiene configurados permisos para administrar el servidor, canales, roles, webhooks ni banear miembros. Coordina la moderación, pero no sustituye al Owner o Administrator en decisiones administrativas.

🔨 **MODERATOR — Moderación diaria**

**Responsabilidades:** atender reportes, mantener el orden, intervenir ante spam o conflictos y aplicar las medidas de moderación que correspondan.

**Permisos configurados:** gestionar mensajes, expulsar miembros, moderar miembros y gestionar hilos.

**Límites:** no tiene configurados permisos para banear, administrar roles, administrar canales ni cambiar la configuración general del servidor. Los casos graves, repetidos o dudosos deben elevarse a Head Moderator o Administrator.

🧪 **TRIAL MODERATOR — Moderador en formación**

**Responsabilidades:** aprender los procedimientos, observar casos, ayudar con el orden y actuar bajo supervisión del equipo de moderación.

**Permisos configurados:** gestionar mensajes y moderar miembros.

**Límites:** no tiene configurado el permiso de expulsar o banear, ni administrar roles, canales o servidor. Debe consultar a un Moderator o Head Moderator antes de tomar decisiones que excedan sus permisos o experiencia.
"""),
    ("🎉 EVENT MANAGER & 🤝 DIPLOMAT — EVENTOS Y RELACIONES", """
🎉 **EVENT MANAGER — Organización de actividades**

**Responsabilidades:** proponer, preparar y coordinar eventos, torneos, entrenamientos especiales y actividades comunitarias. Comunicar fechas, reglas y resultados de forma clara.

**Permisos configurados:** gestionar eventos y crear eventos.

**Límites:** no tiene permisos administrativos de moderación, gestión de roles o canales por el solo hecho de ser Event Manager. Si durante una actividad surge un conflicto, debe pedir apoyo al equipo de moderación.

🤝 **DIPLOMAT — Representación y alianzas**

**Responsabilidades:** mantener contacto respetuoso con otros clanes, recibir propuestas, transmitir información y coordinar conversaciones diplomáticas autorizadas.

**Permisos configurados:** ninguno adicional a nivel del rol.

**Límites:** no puede confirmar alianzas, prometer acuerdos, hablar en nombre definitivo del liderazgo ni modificar condiciones oficiales sin autorización expresa de Owner o Administrator. Debe comunicar las propuestas y esperar confirmación antes de presentarlas como acuerdos cerrados.
"""),
    ("⚔️ ELITE MEMBER, 🗡️ MEMBER, 🌑 TRIAL MEMBER & 🤖 BOTS", """
⚔️ **ELITE MEMBER — Miembro destacado**

**Responsabilidades:** representar los valores del clan, aportar experiencia, ayudar a otros miembros y mantener una conducta ejemplar.

**Permisos configurados:** ninguno adicional a nivel del rol.

**Límites:** ser Elite Member no otorga autoridad de moderación ni permite sancionar, expulsar, cambiar roles o hablar oficialmente por el liderazgo.

🗡️ **MEMBER — Integrante oficial**

**Responsabilidades:** participar en la comunidad, respetar las reglas, colaborar en actividades y representar al clan de manera responsable.

**Permisos configurados:** ninguno adicional a nivel del rol.

**Límites:** no posee autoridad administrativa o de moderación por el solo hecho de ser miembro.

🌑 **TRIAL MEMBER — Aspirante**

**Responsabilidades:** conocer la comunidad, participar en el proceso de prueba, aprender las reglas y demostrar compañerismo, compromiso y juego limpio.

**Permisos configurados:** ninguno adicional a nivel del rol.

**Límites:** todavía está en etapa de evaluación. No representa oficialmente al clan en acuerdos ni toma decisiones administrativas.

🤖 **BOTS — Identificación de cuentas automatizadas**

**Función:** identificar visualmente a los bots del servidor.

**Permisos configurados:** ninguno adicional a nivel del rol.

**Límites:** este rol identificador no concede permisos automáticamente. Cada integración o bot necesita permisos propios, revisados y limitados a lo que realmente utiliza.

**IMPORTANTE:** los permisos efectivos también dependen de los permisos de canal, categoría, otros roles y de la jerarquía de Discord. Si alguien puede hacer algo por otro rol o por una configuración de canal, eso no significa que este rango tenga ese permiso por sí mismo.
""")
]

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
    "staff_guide": ("📚 STAFF HANDBOOK — PC & MOBILE", "Manual interno de administración y moderación de THE VBK RENAISSANCE. "
        "Incluye instrucciones para PC y celular sobre categorías, canales, permisos, roles, bots, moderación y solución de problemas. "
        "Leé las páginas de esta guía en orden y consultá al liderazgo ante acciones que excedan tus permisos."),
}

STAFF_GUIDE_PAGES = [
    ("📚 MANUAL DEL STAFF — ÍNDICE Y PRINCIPIOS", """
**THE VBK RENAISSANCE | STAFF HANDBOOK**
Este manual está pensado para Owner, Administrators, Head Moderators, Moderators, Trial Moderators y responsables autorizados. Explica cómo mantener el servidor ordenado desde **PC y celular**.

**ANTES DE HACER CAMBIOS**
1. Confirmá que estás en el servidor correcto.
2. Revisá qué permiso necesitás y si tu rol lo tiene.
3. Hacé cambios pequeños y comprobá el resultado.
4. Avisá al equipo cuando un cambio afecte a toda la comunidad.
5. Si algo sale mal, detené los cambios y registrá qué ocurrió en `#staff-notes`.

**REGLA DE ORO: MENOS PERMISOS, MEJOR**
No otorgues Administrador a todo el staff. Usá únicamente los permisos necesarios para la tarea. El permiso **Administrador** permite prácticamente todo y evita muchas restricciones de canales; reserválo para la máxima administración de confianza.

**JERARQUÍA DE DISCORD**
El rol más alto del bot debe estar por encima de los roles que administra. Un moderador tampoco puede gestionar roles que estén por encima de su rol más alto. El dueño real del servidor siempre conserva la autoridad de propietario de Discord.

**CONTENIDO DEL MANUAL**
• Crear y ordenar categorías y canales.
• Configurar permisos por canal y categoría.
• Crear, editar, ordenar y asignar roles.
• Invitar bots y revisar sus permisos.
• Moderar, revisar registros y atender reportes.
• Pasos equivalentes en PC y celular.
"""),
    ("🗂️ CREAR CATEGORÍAS Y CANALES — PC", """
**CREAR UNA CATEGORÍA EN PC**
1. Abrí Discord y entrá a THE VBK RENAISSANCE.
2. En la lista de canales, buscá el nombre del servidor o un espacio vacío.
3. Hacé clic derecho sobre el servidor o abrí el menú del servidor.
4. Elegí **Crear categoría**.
5. Escribí un nombre claro, por ejemplo `✦ EVENTOS` o `✦ SOPORTE`.
6. Si corresponde, activá la opción de categoría privada y elegí los roles/personas autorizados.
7. Confirmá con **Crear categoría**.

**CREAR UN CANAL DE TEXTO EN PC**
1. Pasá el cursor por la categoría donde irá el canal.
2. Pulsá el botón `+` que aparece junto a la categoría, o abrí su menú.
3. Elegí **Crear canal** y seleccioná **Texto**.
4. Escribí un nombre corto y fácil de reconocer: `anuncios`, `ayuda`, `torneos`.
5. Configurá la privacidad si hace falta y crealo.
6. Abrí **Editar canal → Permisos** para revisar quién puede verlo, escribir y adjuntar archivos.

**CREAR UN CANAL DE VOZ EN PC**
Repetí el proceso, pero elegí **Voz**. Asignale un nombre, revisá quién puede conectarse y quién puede hablar. Para salas privadas, restringí la visualización y conexión a los roles autorizados.

**MOVER U ORDENAR**
Arrastrá el canal hacia otra posición o categoría. Antes de mover un canal privado, comprobá que los permisos de destino no lo dejen visible para todos.
"""),
    ("📱 CREAR CATEGORÍAS Y CANALES — CELULAR", """
**CREAR UNA CATEGORÍA EN ANDROID / IPHONE**
1. Abrí la app de Discord y entrá al servidor VBK.
2. Tocá el nombre del servidor en la parte superior para abrir el menú.
3. Buscá **Crear canal** o **Configuración del servidor**, según la versión de la app.
4. Si aparece la opción de categoría, elegila, escribí el nombre y confirmá.
5. Si tu versión no muestra crear categoría, hacelo desde Discord para PC o desde el navegador en modo escritorio.

**CREAR UN CANAL DE TEXTO EN CELULAR**
1. Abrí la lista de canales.
2. Mantené pulsada la categoría o tocá el menú `⋯` junto a ella.
3. Elegí **Crear canal** (o usá el `+` si aparece).
4. Seleccioná **Texto**, escribí el nombre y confirmá.
5. Entrá a los ajustes del canal y abrí **Permisos** para configurar los roles.

**CREAR UN CANAL DE VOZ EN CELULAR**
Desde el mismo menú elegí **Voz** en lugar de Texto. Luego revisá los permisos de visualización, conexión y habla.

**SI NO APARECE LA OPCIÓN**
• Comprobá que tu rol tenga **Administrar canales**.
• Actualizá Discord desde la tienda de aplicaciones.
• Algunas opciones avanzadas pueden estar en otro menú o no aparecer en ciertas versiones móviles. En ese caso usá PC o navegador en modo escritorio.
• No intentes resolverlo dando Administrador a tu propio rol: pedí al Owner que revise el permiso correcto.
"""),
    ("🎭 ROLES Y PERMISOS — PC Y CELULAR", """
**CREAR UN ROL EN PC**
1. Abrí **Configuración del servidor**.
2. Entrá en **Roles** y pulsá **Crear rol**.
3. Elegí nombre, color y, si corresponde, mostrarlo separado en la lista.
4. En **Permisos**, activá solo lo que ese rango necesita.
5. Guardá los cambios.
6. En la lista de roles, arrastralo para ordenar la jerarquía.

**EDITAR Y ASIGNAR UN ROL**
• Para editar: Configuración del servidor → Roles → seleccioná el rol.
• Para asignarlo: abrí el perfil del miembro dentro del servidor → Roles → marcá el rol correspondiente. También puede hacerse desde la lista de miembros, según la versión.
• Para quitarlo: repetí el proceso y desmarcá el rol.

**DESDE CELULAR**
1. Tocá el nombre del servidor → **Configuración**.
2. Entrá a **Roles** si la app muestra esa sección.
3. Creá o seleccioná un rol, editá nombre/color/permisos y guardá.
4. Para asignarlo, abrí el perfil del miembro → **Administrar usuario / Roles** → seleccioná el rol.
Si la app no ofrece una opción concreta, usá PC o navegador en modo escritorio.

**PERMISOS IMPORTANTES**
• Ver canales: permite encontrar y leer el canal.
• Enviar mensajes: permite escribir.
• Administrar mensajes: permite borrar mensajes ajenos y gestionar mensajes.
• Moderar miembros: permite aplicar timeout.
• Expulsar / Banear: acciones de moderación de mayor impacto.
• Administrar canales: crear, editar y eliminar canales.
• Administrar roles: gestionar roles inferiores al rol propio.
• Administrar servidor: cambiar ajustes generales.
• Administrador: acceso total; reservar para personas de máxima confianza.

**JERARQUÍA Y HERENCIA**
Un rol solo puede gestionar roles que estén por debajo del suyo. Los permisos de categoría pueden heredarse en los canales; si un canal tiene permisos propios, revisalos por separado. Probá la configuración con una cuenta de prueba o pedí a otro staff que confirme lo que ve.
"""),
    ("🤖 INVITAR BOTS Y CONECTAR INTEGRACIONES", """
**INVITAR UN BOT A VBK**
1. Conseguí el enlace oficial de invitación del desarrollador del bot o abrí la aplicación desde Discord si ofrece esa opción.
2. Revisá que el nombre y el desarrollador sean los correctos. Evitá enlaces enviados por desconocidos.
3. En la pantalla de autorización, seleccioná **THE VBK RENAISSANCE**.
4. Revisá la lista de permisos solicitados. No aceptes permisos que no tengan relación con la función del bot.
5. Confirmá la autorización y completá el captcha si Discord lo solicita.
6. Una vez dentro, asignale el rol correspondiente y configurá sus permisos.

**PC Y CELULAR**
El enlace de invitación puede abrirse desde ambos dispositivos. Si la ventana no carga correctamente en la app, abrilo en el navegador. La selección del servidor y los permisos se revisan en la pantalla de autorización.

**AGREGAR UN BOT A UN CANAL**
1. Abrí el canal → Editar canal → Permisos.
2. Agregá el rol del bot o la cuenta del bot.
3. Permití únicamente lo necesario: ver canal, leer historial, enviar mensajes, insertar enlaces o gestionar mensajes, según su función.
4. Guardá y probá un comando.

**INVITAR NO ES LO MISMO QUE DAR ADMINISTRADOR**
Un bot de música, tickets o moderación no necesita automáticamente Administrador. Si el bot requiere gestionar roles, su rol debe estar por encima de los roles que va a asignar, pero siempre debajo de los roles de máxima autoridad.

**SEGURIDAD**
Nunca compartas tokens, contraseñas ni códigos de autenticación. Un token permite controlar el bot. Si se filtra, regeneralo desde el portal oficial del desarrollador y actualizá la variable secreta en el servicio donde esté alojado. No pegues credenciales en canales de Discord ni capturas públicas.
"""),
    ("🛡️ MODERACIÓN, REGISTROS Y RESOLUCIÓN DE PROBLEMAS", """
**PROCEDIMIENTO DE MODERACIÓN**
1. Leé el contexto completo antes de actuar.
2. Comprobá qué regla se habría incumplido.
3. Guardá evidencia relevante en el canal interno correspondiente, sin difundir datos privados.
4. Aplicá una medida proporcional a la situación y a las normas del servidor.
5. Explicá la decisión de forma breve y respetuosa cuando corresponda.
6. Registrá la acción en `#incident-reports`.

**HERRAMIENTAS HABITUALES**
• Advertencia: para incumplimientos leves o primera intervención.
• Timeout: limita temporalmente la posibilidad de enviar mensajes o participar.
• Expulsión: retira a la persona del servidor; puede volver con invitación si no está baneada.
• Baneo: impide el acceso al servidor. Reservalo para situaciones justificadas y según las normas.
• Gestionar mensajes: retirar spam, enlaces maliciosos o contenido que infrinja las reglas.

**REGISTRO DE AUDITORÍA**
En Configuración del servidor → Registro de auditoría podés revisar acciones administrativas disponibles, quién las realizó y cuándo. El acceso depende del permiso **Ver registro de auditoría**.

**PROBLEMAS FRECUENTES**
• No puedo crear canales: falta Administrar canales o el rol está limitado.
• No puedo crear/asignar un rol: falta Administrar roles o el rol objetivo está por encima del tuyo.
• El bot no aparece: revisá que la invitación haya finalizado y que tenga acceso al servidor.
• El bot ve el servidor pero no un canal: revisá Ver canal y Leer historial en los permisos del canal.
• El bot no responde: revisá que esté en línea, sus permisos, comandos disponibles y registros de su alojamiento.
• Un canal privado se ve públicamente: revisá permisos de categoría, canal, `@everyone` y roles heredados.

**ESCALAMIENTO**
Si hay dudas, conflictos de permisos o una acción importante, consultá a Head Moderator o Administrator. No borres canales, roles ni registros para ocultar un error. Documentá el problema y pedí revisión.

**CHECKLIST ANTES DE TERMINAR**
☐ Nombre y categoría correctos.
☐ Permisos revisados desde una cuenta sin privilegios.
☐ Staff informado del cambio.
☐ Bot probado si se agregó una integración.
☐ Cambio registrado si afecta a la moderación.

*La buena administración no consiste en tener todos los permisos, sino en usarlos con criterio y responsabilidad.*
""")
]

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

    # La guía del staff se publica en varias páginas para no superar
    # el límite de descripción de un embed de Discord.
    staff_guide = find_channel(guild, "staff_guide")
    if staff_guide is None:
        skipped += len(STAFF_GUIDE_PAGES)
    else:
        for index, (title, body) in enumerate(STAFF_GUIDE_PAGES, 1):
            result = await upsert_embed(
                staff_guide, f"staff_guide_page_{index:02d}",
                title, body.strip(), GOLD if index == 1 else LILAC
            )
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


@bot.tree.command(name="crear_guia_staff",
                  description="Crea únicamente el canal privado de guía para el staff")
@app_commands.guild_only()
async def crear_guia_staff(interaction: discord.Interaction):
    """Crea/actualiza solo la categoría STAFF HQ y el canal staff-guide."""
    if interaction.guild_id != GUILD_ID:
        await interaction.response.send_message(
            "Este comando está disponible únicamente en el servidor oficial de VBK.",
            ephemeral=True)
        return

    guild = interaction.guild
    authorized_names = {role.name for role in staff_role_list(guild)}
    is_staff = interaction.user.guild_permissions.administrator or any(
        role.name in authorized_names for role in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message(
            "Este comando es exclusivo para Owner, Administrators y el staff autorizado.",
            ephemeral=True)
        return

    me = guild.me
    if me is None or not me.guild_permissions.manage_channels:
        await interaction.response.send_message(
            "Al bot le falta el permiso **Administrar canales**.", ephemeral=True)
        return
    if not (me.guild_permissions.send_messages and me.guild_permissions.embed_links
            and me.guild_permissions.read_message_history):
        await interaction.response.send_message(
            "Al bot le faltan permisos para publicar y actualizar los embeds: "
            "**Enviar mensajes**, **Insertar enlaces** y **Leer historial de mensajes**.",
            ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        staff_roles = staff_role_list(guild)
        if not staff_roles:
            await interaction.followup.send(
                "Primero creá los roles oficiales de VBK con `/armar_server` o agregalos manualmente.",
                ephemeral=True)
            return

        category_name = "├・✦ STAFF HQ"
        category_overwrites = make_overwrites(guild, staff_roles, "staff")
        category = discord.utils.get(guild.categories, name=category_name)
        if category is None:
            category = await guild.create_category(
                category_name, overwrites=category_overwrites,
                reason="Crear espacio privado para la guía del staff VBK")
            category_status = "creada"
        else:
            await category.edit(overwrites=category_overwrites,
                                reason="Asegurar privacidad de STAFF HQ")
            category_status = "ya existía; permisos actualizados"

        channel_name = "「📚」staff-guide"
        channel, created = await get_or_create_text_channel(
            category, channel_name, "staff_guide",
            "Manual detallado para Owner, administradores, moderadores y staff. "
            "Incluye instrucciones para PC y celular.",
            make_overwrites(guild, staff_roles, "staff"))

        published = updated = 0
        for index, (title, body) in enumerate(STAFF_GUIDE_PAGES, 1):
            result = await upsert_embed(
                channel, f"staff_guide_page_{index:02d}", title, body.strip(),
                GOLD if index == 1 else LILAC)
            if result == "created":
                published += 1
            else:
                updated += 1

        await interaction.followup.send(
            "📚 **GUÍA DEL STAFF VBK LISTA**\n\n"
            f"• Categoría **{category_name}**: {category_status}.\n"
            f"• Canal {channel.mention}: {'creado' if created else 'actualizado'}.\n"
            f"• Páginas nuevas: **{published}**.\n"
            f"• Páginas actualizadas: **{updated}**.\n\n"
            "El canal es privado: pueden verlo los roles oficiales de staff y la administración. "
            "Este comando no crea ni modifica el resto del servidor.",
            ephemeral=True)
    except discord.Forbidden:
        await interaction.followup.send(
            "Discord rechazó la operación. Revisá que el rol del bot tenga "
            "**Administrar canales**, **Enviar mensajes**, **Insertar enlaces** y "
            "**Leer historial**, y que esté ubicado correctamente en la jerarquía.",
            ephemeral=True)
    except Exception as exc:
        print(f"Error creando la guía del staff: {type(exc).__name__}: {exc}")
        await interaction.followup.send(
            f"⚠️ No se pudo completar la guía: `{type(exc).__name__}: {exc}`.",
            ephemeral=True)


@bot.tree.command(name="crear_guia_roles",
                  description="Crea el canal público con funciones, permisos y límites de cada rango VBK")
@app_commands.guild_only()
async def crear_guia_roles(interaction: discord.Interaction):
    """Crea/actualiza únicamente el canal público de jerarquía y límites de roles."""
    if interaction.guild_id != GUILD_ID:
        await interaction.response.send_message(
            "Este comando está disponible únicamente en el servidor oficial de VBK.",
            ephemeral=True)
        return

    guild = interaction.guild
    authorized_names = {role.name for role in staff_role_list(guild)}
    is_staff = interaction.user.guild_permissions.administrator or any(
        role.name in authorized_names for role in interaction.user.roles)
    if not is_staff:
        await interaction.response.send_message(
            "Este comando es exclusivo para Owner y el staff autorizado.", ephemeral=True)
        return

    me = guild.me
    if me is None or not me.guild_permissions.manage_channels:
        await interaction.response.send_message(
            "Al bot le falta el permiso **Administrar canales**.", ephemeral=True)
        return
    if not (me.guild_permissions.send_messages and me.guild_permissions.embed_links
            and me.guild_permissions.read_message_history):
        await interaction.response.send_message(
            "Al bot le faltan permisos para publicar y actualizar los embeds: "
            "**Enviar mensajes**, **Insertar enlaces** y **Leer historial de mensajes**.",
            ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        staff_roles = staff_role_list(guild)
        category_name = "╭・✦ START HERE"
        category = discord.utils.get(guild.categories, name=category_name)
        if category is None:
            category = await guild.create_category(
                category_name,
                reason="Crear categoría pública de inicio para la guía de rangos VBK")
            category_status = "creada"
        else:
            category_status = "ya existía"

        channel_name = "「⚖️」role-limits"
        channel, created = await get_or_create_text_channel(
            category, channel_name, "role_limits",
            "Guía pública de la jerarquía VBK: funciones, permisos configurados, límites y cadena de responsabilidad.",
            make_overwrites(guild, staff_roles, "read_only"))

        published = updated = 0
        for index, (title, body) in enumerate(ROLE_LIMITS_PAGES, 1):
            result = await upsert_embed(
                channel, f"role_limits_page_{index:02d}", title, body.strip(),
                GOLD if index == 1 else LILAC)
            if result == "created":
                published += 1
            else:
                updated += 1

        await interaction.followup.send(
            "⚖️ **GUÍA DE ROLES VBK LISTA**\n\n"
            f"• Categoría **{category_name}**: {category_status}.\n"
            f"• Canal {channel.mention}: {'creado' if created else 'actualizado'}.\n"
            f"• Páginas nuevas: **{published}**.\n"
            f"• Páginas actualizadas: **{updated}**.\n\n"
            "El canal es visible para la comunidad. Los miembros pueden leerlo y el staff autorizado puede publicar. "
            "Este comando no modifica los roles ni el resto de los canales.",
            ephemeral=True)
    except discord.Forbidden:
        await interaction.followup.send(
            "Discord rechazó la operación. Revisá que el rol del bot tenga "
            "**Administrar canales**, **Enviar mensajes**, **Insertar enlaces** y "
            "**Leer historial**, y que esté ubicado correctamente en la jerarquía.",
            ephemeral=True)
    except Exception as exc:
        print(f"Error creando la guía de roles: {type(exc).__name__}: {exc}")
        await interaction.followup.send(
            f"⚠️ No se pudo completar la guía: `{type(exc).__name__}: {exc}`.",
            ephemeral=True)

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("Falta la variable DISCORD_TOKEN en Railway.")

bot.run(token)
