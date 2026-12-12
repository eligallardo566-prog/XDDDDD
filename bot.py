import os
import discord
from discord import app_commands

CLAN_NAME = "THE VBK RENAISSANCE"
GAME_NAME = "ULTIMATE PLAYGROUNDS"
GUILD_ID = 1581203480410849302
PURPLE = 0x7541A8

# Owner is a Discord role, not the actual ownership of the Discord server.
ROLE_PLAN = [
    ("👑┃Owner", 0xF2D16B, dict(manage_guild=True, manage_roles=True, manage_channels=True, view_audit_log=True, manage_messages=True, manage_webhooks=True, kick_members=True, ban_members=True, moderate_members=True, manage_nicknames=True, mute_members=True, deafen_members=True, move_members=True, create_instant_invite=True)),
    ("⚜️┃Administrator", 0xD59A55, dict(manage_guild=True, manage_roles=True, manage_channels=True, view_audit_log=True, manage_messages=True, manage_webhooks=True, kick_members=True, ban_members=True, moderate_members=True, manage_nicknames=True, mute_members=True, deafen_members=True, move_members=True)),
    ("🛡️┃Head Moderator", 0xB56CE0, dict(view_audit_log=True, manage_messages=True, kick_members=True, moderate_members=True, manage_nicknames=True, mute_members=True, deafen_members=True, move_members=True)),
    ("🔨┃Moderator", 0x9459C7, dict(manage_messages=True, kick_members=True, moderate_members=True, manage_nicknames=True, mute_members=True, move_members=True)),
    ("🧪┃Trial Moderator", 0x8056A5, dict(manage_messages=True, moderate_members=True, move_members=True)),
    ("🎉┃Event Manager", 0xD47EAA, dict(manage_events=True, create_events=True, manage_messages=True)),
    ("⚔️┃Elite Member", 0x8B77D1, {}),
    ("🗡️┃Member", 0x6D5A91, {}),
    ("🌑┃Trial Member", 0x51465E, {}),
    ("🤖┃Bots", 0x5865F2, {}),
]

# channel tuple: (name, key, embed title, explanation, optional type, optional private)
CATEGORIES = [
    ("╭・✦ START HERE", False, [
        ("「👋」welcome", "welcome", "Welcome to VBK", "The first stop for new members. Read the information, meet the community and begin your journey with The VBK Renaissance."),
        ("「📜」rules", "rules", "Official community rules", "The official rules of the clan. Every member is expected to read and follow them to keep the community respectful, organized and fair."),
        ("「📣」announcements", "announcements", "Official announcements", "Important news about the clan, server updates, recruitment, events and competitive activity. Staff publish official updates here."),
        ("「ℹ️」about-vbk", "about", "About The VBK Renaissance", "Learn about the identity, purpose and standards of our clan dedicated to Ultimate Playgrounds."),
    ]),
    ("├・✦ COMMUNITY", False, [
        ("「💬」general", "general", "General chat", "Talk with clanmates, share ideas and discuss community topics. Keep conversations respectful and on topic."),
        ("「🙋」introductions", "introductions", "Introduce yourself", "Tell everyone what name you use, your experience in Ultimate Playgrounds and what you enjoy playing."),
        ("「📸」clips-and-media", "media", "Clips and media", "Share gameplay clips, screenshots, highlights, edits and memorable moments from Ultimate Playgrounds."),
        ("「🤝」looking-for-team", "lfg", "Find teammates", "Find clanmates for matches, practice, duels and team activities. Mention what activity or teammate you are looking for."),
        ("「💡」suggestions", "suggestions", "Suggestions and feedback", "Share constructive ideas to improve the clan, its Discord server, events and community experience."),
    ]),
    ("├・✦ ULTIMATE PLAYGROUNDS", False, [
        ("「⚔️」duels-and-matches", "matches", "Duels and matches", "Arrange friendly matches, challenges and competitive duels. State the format and participants clearly."),
        ("「🥋」training-room", "training", "Training room", "Coordinate practice, improve timing and movement, discuss techniques and help members develop their gameplay."),
        ("「🧠」strategies", "strategies", "Strategies and game knowledge", "Discuss tactics, matchups, useful tips and team coordination for Ultimate Playgrounds."),
        ("「🏆」tournaments", "tournaments", "Tournaments and competitions", "Find tournament information, brackets, results, schedules and competitive events."),
        ("「🎯」recruitment", "recruitment", "Clan recruitment", "Information for players interested in joining. Staff can post requirements and organize tryouts here."),
    ]),
    ("├・✦ STAFF HQ", True, [
        ("「🔒」staff-chat", "staff", "Staff coordination", "Private space for authorized staff to coordinate moderation, recruitment and clan operations."),
        ("「📋」staff-notes", "staffnotes", "Staff notes", "Private internal notes for staff decisions and follow-ups. Do not post sensitive personal data."),
        ("「🚨」incident-reports", "reports", "Incident reports", "Private channel for factual moderation reports and follow-ups. Keep reports respectful and confidential."),
    ]),
    ("╰・✦ VOICE CHANNELS", False, [
        ("「🔊」Lobby", "voice", "Lobby voice channel", "Main voice room for casual conversation and meeting clanmates.", "voice"),
        ("「⚔️」Duel Room", "voice", "Duel room", "Voice room for coordinating duels and discussing matches.", "voice"),
        ("「🛡️」Squad 1", "voice", "Squad 1", "Voice room for the first team during coordinated games.", "voice"),
        ("「🛡️」Squad 2", "voice", "Squad 2", "Voice room for the second team during coordinated games.", "voice"),
        ("「🎙️」Staff Voice", "voice", "Staff voice", "Private voice room for staff meetings and coordination.", "voice", True),
    ]),
]
RULES = [
    ("Respect everyone", "Treat members with respect. Harassment, discrimination and personal attacks are not allowed."),
    ("Keep it organized", "Use each channel for its intended purpose and follow staff instructions."),
    ("No spam or advertising", "Avoid spam, flooding, scams and unauthorized advertisements."),
    ("Fair play", "Do not promote cheating, exploiting or behavior that ruins other players' experience."),
    ("Protect privacy", "Do not share personal information or another member's private details without permission."),
    ("Staff decisions", "If you disagree with a moderation action, contact staff calmly and respectfully."),
    ("Appropriate content", "Keep content and language suitable for the community and Discord rules."),
]

def make_embed(title, description):
    e = discord.Embed(title=title[:256], description=description[:4000], colour=discord.Colour(PURPLE))
    e.set_footer(text=f"{CLAN_NAME} • {GAME_NAME}")
    return e

def channel_overwrites(guild, staff_roles, private=False, read_only=False):
    ow = {}
    if private:
        ow[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        for role in staff_roles:
            ow[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, connect=True, speak=True)
    elif read_only:
        ow[guild.default_role] = discord.PermissionOverwrite(view_channel=True, send_messages=False, read_message_history=True, add_reactions=True)
        for role in staff_roles:
            ow[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    return ow

async def build_server(guild):
    me = guild.me
    if me is None:
        raise RuntimeError("No pude identificar al bot en el servidor.")
    if not me.guild_permissions.manage_roles:
        raise RuntimeError("Al bot le falta Administrar roles.")
    if not me.guild_permissions.manage_channels:
        raise RuntimeError("Al bot le falta Administrar canales.")
    if not me.guild_permissions.manage_guild:
        raise RuntimeError("Al bot le falta Administrar servidor para cambiar el nombre.")

    await guild.edit(name=CLAN_NAME, reason="Nombre oficial de The VBK Renaissance")
    roles, staff_roles = [], []
    for name, colour, permission_data in ROLE_PLAN:
        role = await guild.create_role(name=name, colour=discord.Colour(colour), permissions=discord.Permissions(**permission_data), hoist=True, mentionable=False, reason=f"Roles oficiales de {CLAN_NAME}")
        roles.append(role)
        if name in ("👑┃Owner", "⚜️┃Administrator", "🛡️┃Head Moderator", "🔨┃Moderator", "🧪┃Trial Moderator", "🎉┃Event Manager"):
            staff_roles.append(role)
    try:
        positions = {role: len(roles)-i for i, role in enumerate(roles)}
        await guild.edit_role_positions(positions=positions)
    except discord.HTTPException:
        pass

    text_count = 0
    for category_name, private_category, channels in CATEGORIES:
        cat_ow = channel_overwrites(guild, staff_roles, private=True) if private_category else {}
        category = await guild.create_category(category_name, overwrites=cat_ow, reason=f"Estructura oficial de {CLAN_NAME}")
        for item in channels:
            name, key, title, explanation = item[:4]
            kind = item[4] if len(item) > 4 else "text"
            private = private_category or (len(item) > 5 and item[5] is True)
            read_only = key in ("welcome", "rules", "announcements", "about")
            ow = channel_overwrites(guild, staff_roles, private=private, read_only=read_only and not private)
            if kind == "voice":
                await category.create_voice_channel(name, overwrites=ow, reason=f"Canal de voz de {CLAN_NAME}")
            else:
                ch = await category.create_text_channel(name, topic=f"{CLAN_NAME} | {explanation}"[:1024], overwrites=ow, reason=f"Canal de texto de {CLAN_NAME}")
                await ch.send(embed=make_embed(f"✦ {title}", f"{explanation}\n\n━━━━━━━━━━━━━━━━━━\n**Server:** {CLAN_NAME}\n**Game:** {GAME_NAME}\n**Please keep this channel organized.**"))
                text_count += 1
                if key == "rules":
                    rule_text = "\n\n".join(f"**{i}. {title}**\n{body}" for i, (title, body) in enumerate(RULES, 1))
                    await ch.send(embed=make_embed(f"📜 {CLAN_NAME} | OFFICIAL RULES", "Read and follow these rules to keep our community welcoming, fair and organized.\n\n" + rule_text))
                elif key == "welcome":
                    await ch.send(embed=make_embed(f"✦ Welcome to {CLAN_NAME}", f"A new era begins.\n\nWelcome to **{CLAN_NAME}**, a clan community for **{GAME_NAME}**.\n\nStart by reading the rules, introduce yourself and meet the community. Train together, compete with respect and help build the Renaissance."))
    return len(roles), text_count, sum(len(c[2]) for c in CATEGORIES)

class ConfirmView(discord.ui.View):
    def __init__(self, owner_id):
        super().__init__(timeout=300)
        self.owner_id = owner_id
    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message("Esta vista previa pertenece a otra persona.", ephemeral=True)
            return False
        return True
    @discord.ui.button(label="Construir servidor", emoji="🏗️", style=discord.ButtonStyle.success)
    async def confirm(self, interaction, button):
        if interaction.guild is None:
            await interaction.response.send_message("Usá este comando dentro del servidor.", ephemeral=True)
            return
        for child in self.children: child.disabled = True
        await interaction.response.edit_message(content="🏗️ Construyendo The VBK Renaissance…", view=self)
        try:
            roles, texts, channels = await build_server(interaction.guild)
            await interaction.followup.send(f"✅ **The VBK Renaissance fue construido.**\n• Roles creados: **{roles}**\n• Canales de texto con embeds: **{texts}**\n• Canales totales: **{channels}**\n\nEl rol Owner es un rol del servidor; la propiedad real de Discord sigue perteneciendo a la cuenta propietaria. Revisá la jerarquía y probá los permisos antes de asignarlos.", ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send("⚠️ Discord rechazó una acción. Revisá permisos y jerarquía del rol del bot. La construcción puede haber quedado parcial.", ephemeral=True)
        except Exception as exc:
            await interaction.followup.send(f"⚠️ La construcción se interrumpió: `{type(exc).__name__}: {exc}`. Revisá los elementos creados antes de volver a ejecutar para evitar duplicados.", ephemeral=True)
    @discord.ui.button(label="Cancelar", emoji="✖️", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction, button):
        for child in self.children: child.disabled = True
        await interaction.response.edit_message(content="Construcción cancelada.", embed=None, view=self)

class VBKBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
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

@bot.tree.command(name="armar_server", description="Construye el servidor oficial de The VBK Renaissance")
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
async def armar_server(interaction: discord.Interaction):
    if interaction.guild is None or interaction.guild.id != GUILD_ID:
        await interaction.response.send_message("Este bot está configurado para el servidor oficial de VBK.", ephemeral=True)
        return
    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message("Solo un administrador del servidor puede ejecutar esto.", ephemeral=True)
        return
    total_channels = sum(len(category[2]) for category in CATEGORIES)
    preview = make_embed(f"✦ {CLAN_NAME} | SERVER BUILDER", f"**Game:** {GAME_NAME}\n\nLa construcción creará roles, categorías, canales y embeds explicativos. También cambiará el nombre del servidor al nombre oficial del clan.\n\n**Roles:** {len(ROLE_PLAN)}\n**Categorías:** {len(CATEGORIES)}\n**Canales:** {total_channels}\n\n⚠️ No elimina canales ni roles existentes. Si ya ejecutaste una versión anterior, revisá el servidor antes de confirmar para evitar duplicados.")
    await interaction.response.send_message(embed=preview, view=ConfirmView(interaction.user.id), ephemeral=True)

token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError("Falta la variable de entorno DISCORD_TOKEN en Railway.")
bot.run(token)
