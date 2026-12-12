"""
THE VBK RENAISSANCE — Discord server builder
Juego: Ultimate Playgrounds

Instalación:
    pip install -r requirements.txt

Variable de entorno requerida:
    DISCORD_TOKEN

Comando:
    /armar_server

El bot muestra una vista previa y espera confirmación antes de crear
roles, categorías y canales. No elimina ni modifica canales existentes.
"""

import os
import discord
from discord import app_commands

# ---------------------------------------------------------------------------
# IDENTIDAD Y DISEÑO DEL CLAN
# ---------------------------------------------------------------------------

CLAN_NAME = "THE VBK RENAISSANCE"
GAME_NAME = "ULTIMATE PLAYGROUNDS"
ACCENT = "#6C35A5"       # Violeta
DARK = "#17121F"         # Negro violáceo

PLAN = {
    "color": ACCENT,
    "roles": [
        {"nombre": "👑┃Founder", "color": "#D8B45A", "lider": True},
        {"nombre": "⚜️┃Co-Founder", "color": "#B47BE8", "lider": True},
        {"nombre": "🛡️┃Staff", "color": "#8B55C8", "lider": True},
        {"nombre": "⚔️┃Member", "color": "#68449A"},
        {"nombre": "🌑┃Trial", "color": "#51465E"},
    ],
    "categorias": [
        {
            "nombre": "╭・✦ INFORMATION",
            "canales": [
                {"nombre": "「📜」rules", "solo_lideres": True, "rol": "reglas"},
                {"nombre": "「📢」announcements", "solo_lideres": True},
                {"nombre": "「👋」welcome", "solo_lideres": True, "rol": "bienvenida"},
                {"nombre": "「ℹ️」about-the-clan"},
            ],
        },
        {
            "nombre": "├・✦ COMMUNITY",
            "canales": [
                {"nombre": "「💬」general"},
                {"nombre": "「📸」media-clips"},
                {"nombre": "「🤝」introductions"},
                {"nombre": "「🎵」music"},
            ],
        },
        {
            "nombre": "├・✦ THE RENAISSANCE",
            "canales": [
                {"nombre": "「⚔️」looking-for-match"},
                {"nombre": "「🥋」training"},
                {"nombre": "「🏆」tournaments"},
                {"nombre": "「🧠」strategies"},
            ],
        },
        {
            "nombre": "├・✦ STAFF",
            "privada": True,
            "canales": [
                {"nombre": "「🔒」staff-chat"},
                {"nombre": "「📋」staff-logs"},
            ],
        },
        {
            "nombre": "╰・✦ VOICE",
            "canales": [
                {"nombre": "「🔊」Lobby", "tipo": "voz"},
                {"nombre": "「⚔️」Duel Room", "tipo": "voz"},
                {"nombre": "「🛡️」Squad 1", "tipo": "voz"},
                {"nombre": "「🛡️」Squad 2", "tipo": "voz"},
            ],
        },
    ],
    "reglas": [
        "Treat every member with respect.",
        "Harassment, discrimination and personal attacks are not allowed.",
        "Do not spam or advertise without staff permission.",
        "Use each channel for its intended purpose.",
        "Do not share private or personal information.",
        "Follow staff instructions and keep the competition fair.",
    ],
    "bienvenida": {
        "titulo": "✦ Welcome to The VBK Renaissance",
        "texto": (
            "A new era begins.\n\n"
            "Welcome to **The VBK Renaissance**, our community for "
            "**Ultimate Playgrounds**.\n\n"
            "Read the rules, introduce yourself and get ready to play."
        ),
    },
}

# ---------------------------------------------------------------------------
# UTILIDADES
# ---------------------------------------------------------------------------

def color(hex_code: str) -> discord.Colour:
    return discord.Colour.from_str(hex_code)


def resumen(plan: dict) -> str:
    lines = ["**Roles**"]
    lines.extend(f"• {role['nombre']}" for role in plan["roles"])
    for category in plan["categorias"]:
        lines.append(f"\n**{category['nombre']}**")
        lines.extend(f"• {channel['nombre']}" for channel in category["canales"])
    return "\n".join(lines)[:4000]


def make_overwrites(guild: discord.Guild, leader_roles: list[discord.Role],
                    staff_roles: list[discord.Role], private: bool = False,
                    read_only: bool = False) -> dict:
    overwrites = {}
    if private:
        overwrites[guild.default_role] = discord.PermissionOverwrite(
            view_channel=False
        )
        for role in staff_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
                connect=True,
                speak=True,
            )
    elif read_only:
        overwrites[guild.default_role] = discord.PermissionOverwrite(
            view_channel=True,
            send_messages=False,
            add_reactions=True,
            read_message_history=True,
        )
        for role in leader_roles:
            overwrites[role] = discord.PermissionOverwrite(
                view_channel=True,
                send_messages=True,
                read_message_history=True,
            )
    return overwrites


# ---------------------------------------------------------------------------
# CONSTRUCTOR
# ---------------------------------------------------------------------------

async def construir(guild: discord.Guild, plan: dict) -> str:
    """Construye la estructura sin borrar ni editar contenido existente."""
    if guild is None:
        raise RuntimeError("Este comando solo funciona dentro de un servidor.")

    bot_member = guild.me
    if bot_member is None or not bot_member.guild_permissions.manage_roles:
        raise RuntimeError("Al bot le falta el permiso Administrar roles.")
    if not bot_member.guild_permissions.manage_channels:
        raise RuntimeError("Al bot le falta el permiso Administrar canales.")
    # Crear roles en orden de mayor a menor.
    role_by_name = {}
    leader_roles = []
    staff_roles = []

    for role_data in plan["roles"]:
        role = await guild.create_role(
            name=role_data["nombre"],
            colour=color(role_data["color"]),
            hoist=True,
            mentionable=False,
            permissions=discord.Permissions.none(),
            reason=f"Configuración inicial de {CLAN_NAME}",
        )
        role_by_name[role_data["nombre"]] = role
        if role_data.get("lider"):
            leader_roles.append(role)
            staff_roles.append(role)

    special_channels = {}

    for category_data in plan["categorias"]:
        category = await guild.create_category(
            category_data["nombre"],
            reason=f"Configuración inicial de {CLAN_NAME}",
        )

        for channel_data in category_data["canales"]:
            channel_type = channel_data.get("tipo", "texto")
            is_private = category_data.get("privada", False)
            is_read_only = channel_data.get("solo_lideres", False)

            overwrites = make_overwrites(
                guild,
                leader_roles,
                staff_roles,
                private=is_private,
                read_only=is_read_only,
            )

            if channel_type == "voz":
                channel = await category.create_voice_channel(
                    channel_data["nombre"],
                    overwrites=overwrites,
                    reason=f"Configuración inicial de {CLAN_NAME}",
                )
            else:
                channel = await category.create_text_channel(
                    channel_data["nombre"],
                    topic=f"{CLAN_NAME} • {GAME_NAME}",
                    overwrites=overwrites,
                    reason=f"Configuración inicial de {CLAN_NAME}",
                )

            special_key = channel_data.get("rol")
            if special_key:
                special_channels[special_key] = channel

    accent = color(plan["color"])

    rules_channel = special_channels.get("reglas")
    if rules_channel:
        rules_text = "\n\n".join(
            f"**{index}.** {rule}"
            for index, rule in enumerate(plan["reglas"], 1)
        )
        rules_embed = discord.Embed(
            title=f"📜 {CLAN_NAME} • RULES",
            description=rules_text[:4096],
            colour=accent,
        )
        rules_embed.set_footer(text=f"{GAME_NAME} • {CLAN_NAME}")
        await rules_channel.send(embed=rules_embed)

    welcome_channel = special_channels.get("bienvenida")
    if welcome_channel:
        welcome_data = plan["bienvenida"]
        welcome_embed = discord.Embed(
            title=welcome_data["titulo"][:256],
            description=welcome_data["texto"][:4096],
            colour=accent,
        )
        welcome_embed.set_footer(text=f"{GAME_NAME} • {CLAN_NAME}")
        await welcome_channel.send(embed=welcome_embed)

    # Invitación opcional: si Discord no permite crearla, el servidor
    # igualmente queda construido y se informa que debe generarse manualmente.
    invite_url = None
    invite_target = welcome_channel or rules_channel
    if invite_target:
        try:
            invite = await invite_target.create_invite(
                max_age=604800,
                max_uses=50,
                reason=f"Invitación inicial de {CLAN_NAME}",
            )
            invite_url = invite.url
        except discord.HTTPException:
            invite_url = None

    return invite_url or ""


# ---------------------------------------------------------------------------
# CONFIRMACIÓN
# ---------------------------------------------------------------------------

class Confirmar(discord.ui.View):
    def __init__(self, plan: dict, owner_id: int):
        super().__init__(timeout=300)
        self.plan = plan
        self.owner_id = owner_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.owner_id:
            await interaction.response.send_message(
                "Esta vista previa pertenece a otra persona.",
                ephemeral=True,
            )
            return False
        return True

    @discord.ui.button(
        label="Construir servidor",
        emoji="🏗️",
        style=discord.ButtonStyle.success,
    )
    async def aceptar(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        if interaction.guild is None:
            await interaction.response.send_message(
                "Este comando debe usarse dentro de un servidor.",
                ephemeral=True,
            )
            return

        for child in self.children:
            child.disabled = True

        await interaction.response.edit_message(
            content="🏗️ Construyendo The VBK Renaissance…",
            view=self,
        )

        try:
            invite = await construir(interaction.guild, self.plan)
            message = "✅ **The VBK Renaissance fue construido.**"
            if invite:
                message += f"\n\nInvitación: {invite}"
            else:
                message += (
                    "\n\nLa estructura está lista. Generá una invitación "
                    "desde Discord si necesitás compartir el acceso."
                )
            await interaction.followup.send(message, ephemeral=True)
        except discord.Forbidden:
            await interaction.followup.send(
                "⚠️ Discord rechazó una acción. Revisá los permisos del bot "
                "y su posición en la jerarquía de roles. La construcción "
                "puede haber quedado incompleta.",
                ephemeral=True,
            )
        except Exception as error:
            await interaction.followup.send(
                f"⚠️ La construcción se interrumpió: `{type(error).__name__}: {error}`. "
                "Revisá qué elementos alcanzó a crear antes de volver a ejecutar "
                "el comando, para evitar duplicados.",
                ephemeral=True,
            )

    @discord.ui.button(
        label="Cancelar",
        emoji="✖️",
        style=discord.ButtonStyle.secondary,
    )
    async def cancelar(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button,
    ):
        for child in self.children:
            child.disabled = True
        await interaction.response.edit_message(
            content="Construcción cancelada.",
            embed=None,
            view=self,
        )


# ---------------------------------------------------------------------------
# BOT Y COMANDO
# ---------------------------------------------------------------------------

class VBKBot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        # Sincronización directa en el servidor del clan para que el comando
        # aparezca sin esperar la propagación de comandos globales.
        guild = discord.Object(id=1581203480410849302)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        print(f"Comandos sincronizados en el servidor {guild.id}: {len(synced)}")


bot = VBKBot()


@bot.event
async def on_ready():
    print(f"Conectado como {bot.user} — {CLAN_NAME}")
    print("Comando disponible: /armar_server")


@bot.tree.command(
    name="armar_server",
    description="Prepara el servidor oficial de The VBK Renaissance",
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
async def armar_server(interaction: discord.Interaction):
    if interaction.guild is None:
        await interaction.response.send_message(
            "Este comando solo funciona dentro de un servidor.",
            ephemeral=True,
        )
        return

    if not interaction.user.guild_permissions.administrator:
        await interaction.response.send_message(
            "Necesitás ser administrador para utilizar este comando.",
            ephemeral=True,
        )
        return

    plan = PLAN
    preview = discord.Embed(
        title=f"✦ {CLAN_NAME}",
        description=(
            f"**{GAME_NAME}**\n\n"
            "Vista previa de la estructura que se creará.\n"
            "La construcción no elimina canales ni roles existentes.\n\n"
            f"{resumen(plan)}"
        )[:4096],
        colour=color(plan["color"]),
    )
    preview.set_footer(text="Revisá la estructura antes de confirmar.")

    await interaction.response.send_message(
        embed=preview,
        view=Confirmar(plan, interaction.user.id),
        ephemeral=True,
    )


token = os.getenv("DISCORD_TOKEN")
if not token:
    raise RuntimeError(
        "Falta la variable de entorno DISCORD_TOKEN. "
        "Configurala en Railway antes de iniciar el bot."
    )

bot.run(token)
