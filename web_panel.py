"""Panel web de VBK DIVINE SYSTEM, protegido con OAuth2 de Discord y permisos de staff."""
from __future__ import annotations

import html
import os
import secrets
from datetime import datetime, timezone, timedelta
from urllib.parse import urlencode, parse_qs

import aiohttp
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse, PlainTextResponse, FileResponse
from starlette.middleware.sessions import SessionMiddleware

import discord
from storage import execute, fetchall, fetchone
from dios_features import GOLD, LILAC, make_embed, is_staff, stamp, write_audit

GUILD_ID = 1581203480410849302
DISCORD_API = "https://discord.com/api/v10"


def create_app(bot: discord.Client) -> FastAPI:
    client_id = os.environ["DISCORD_CLIENT_ID"]
    client_secret = os.environ["DISCORD_CLIENT_SECRET"]
    redirect_uri = os.environ["DISCORD_REDIRECT_URI"]
    session_secret = os.environ["SESSION_SECRET"]
    secure_cookie = os.getenv("WEB_COOKIE_SECURE", "1") == "1"

    app = FastAPI(title="VBK DIVINE SYSTEM", docs_url=None, redoc_url=None)
    app.add_middleware(
        SessionMiddleware,
        secret_key=session_secret,
        session_cookie="dios_vbk_session",
        max_age=60 * 60 * 12,
        same_site="lax",
        https_only=secure_cookie,
    )

    def page(title: str, content: str) -> str:
        return f"""<!doctype html><html lang='es'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width, initial-scale=1'><title>{html.escape(title)} · DIOS</title>
<style>
:root{{--bg:#100d18;--panel:#1c1727;--panel2:#251d33;--gold:#e8c879;--lilac:#c7a4e8;--text:#f4effa;--muted:#b8abc9;--line:#3a2d4d;}}
*{{box-sizing:border-box}}body{{margin:0;background:radial-gradient(circle at top,#302044 0,#100d18 48%);color:var(--text);font:15px/1.55 system-ui,Segoe UI,sans-serif}}
main{{width:min(1100px,92vw);margin:32px auto}}header{{display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:24px}}h1,h2,h3{{line-height:1.2}}h1{{color:var(--gold);font-size:clamp(26px,5vw,38px)}}h2{{font-size:20px;color:var(--lilac)}}.sub{{color:var(--muted)}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}}.card{{background:linear-gradient(145deg,var(--panel2),var(--panel));border:1px solid var(--line);border-radius:16px;padding:18px;margin:14px 0}}.metric{{font-size:30px;font-weight:750;color:var(--gold)}}label{{display:block;color:var(--muted);margin:10px 0 5px}}input,textarea,select{{width:100%;border:1px solid var(--line);border-radius:10px;padding:11px;background:#120e1b;color:var(--text);font:inherit}}textarea{{min-height:100px}}button,.btn{{display:inline-block;background:var(--gold);color:#1a1322;border:0;border-radius:10px;padding:10px 15px;font-weight:700;text-decoration:none;cursor:pointer;margin-top:12px}}.secondary{{background:var(--panel2);color:var(--text);border:1px solid var(--line)}}table{{width:100%;border-collapse:collapse}}td,th{{padding:10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}}th{{color:var(--lilac)}}.pill{{display:inline-block;border:1px solid var(--line);border-radius:20px;padding:3px 9px;color:var(--gold)}}.notice{{padding:12px;border-radius:10px;background:#29213a;color:var(--gold)}}footer{{color:var(--muted);margin:25px 0;font-size:13px}}a{{color:var(--lilac)}}
</style></head><body><main><header><div><div class='pill'>THE VBK RENAISSANCE</div><h1>🏛️ VBK DIVINE SYSTEM</h1><div class='sub'>Central de operaciones · THE VBK RENAISSANCE</div></div></header>{content}<footer>VBK DIVINE SYSTEM · Las acciones administrativas siguen sujetas a los permisos reales de Discord.</footer></main></body></html>"""

    async def staff_member(request: Request):
        user_id = request.session.get("discord_user_id")
        if not user_id:
            return None
        guild = bot.get_guild(GUILD_ID)
        if guild is None:
            return None
        member = guild.get_member(int(user_id))
        if member is None:
            try:
                member = await guild.fetch_member(int(user_id))
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                return None
        return member if is_staff(member) else None

    async def form_data(request: Request) -> dict[str, str]:
        raw = (await request.body()).decode("utf-8", errors="replace")
        parsed = parse_qs(raw, keep_blank_values=True)
        return {key: values[0] for key, values in parsed.items()}

    async def check_csrf(request: Request, data: dict[str, str]) -> bool:
        expected = request.session.get("csrf_token", "")
        supplied = data.get("csrf_token", "")
        return bool(expected and secrets.compare_digest(expected, supplied))

    @app.get("/health")
    async def health():
        return {"status": "ok", "service": "VBK DIVINE SYSTEM"}

    @app.get("/")
    async def home(request: Request):
        if await staff_member(request):
            return RedirectResponse("/dashboard", status_code=303)
        body = "<section class='card'><h2>Bienvenido al panel de DIOS</h2><p class='sub'>Iniciá sesión con Discord. El acceso queda limitado a integrantes con roles de staff reconocidos por THE VBK RENAISSANCE.</p><a class='btn' href='/login'>Entrar con Discord</a></section>"
        return HTMLResponse(page("Inicio", body))

    @app.get("/recruitment")
    async def public_recruitment():
        poster = "<img src='/assets/recruitment-poster' alt='VBK DIVINE SYSTEM' style='width:100%;border-radius:14px;border:1px solid var(--line);margin-bottom:14px'>"
        invite_row = await fetchone("SELECT value FROM settings WHERE guild_id=? AND key='divine_invite_url'", (GUILD_ID,))
        invite_url = (invite_row or {}).get("value", "")
        if invite_url.startswith("https://discord.gg/") or invite_url.startswith("https://discord.com/invite/"):
            invite_button = f"<a class='btn' href='{html.escape(invite_url, quote=True)}' target='_blank' rel='noopener noreferrer'>Ingresar al servidor oficial</a>"
        else:
            invite_button = "<p class='notice'>El enlace oficial todavía no fue publicado por el staff. Volvé a consultar más tarde.</p>"
        body = (
            "<section class='card'>" + poster +
            "<div class='pill'>THE VBK RENAISSANCE</div><h2>Conocé nuestra comunidad</h2>"
            "<p>Una comunidad para jugar, competir, aprender y compartir nuevos desafíos.</p>"
            "<p>Nuestro punto de partida es <strong>Ultimate Playgrounds</strong>, una experiencia de combate estilo Battlegrounds dentro de Roblox. Organizamos entrenamientos, enfrentamientos, actividades y torneos.</p>"
            "<p>La visión de VBK es expandirse progresivamente a otras experiencias de Roblox y a diferentes videojuegos.</p>"
            "<p><strong>Fuerza · Lealtad · Victoria</strong></p>" + invite_button +
            "<p class='sub'>La invitación es informativa y voluntaria. Podés visitar el servidor y decidir si querés participar.</p></section>"
        )
        return HTMLResponse(page("THE VBK RENAISSANCE · Reclutamiento", body))

    @app.get("/assets/recruitment-poster")
    async def recruitment_poster_asset():
        asset = __import__("pathlib").Path(__file__).resolve().parent / "assets" / "recruitment_poster.jpg"
        if not asset.exists():
            return PlainTextResponse("Imagen no disponible", status_code=404)
        return FileResponse(asset, media_type="image/jpeg", filename="vbk-divine-recruitment.jpg")

    @app.get("/login")
    async def login(request: Request):
        state = secrets.token_urlsafe(24)
        request.session["oauth_state"] = state
        request.session["oauth_purpose"] = "staff"
        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "identify",
            "state": state,
        }
        return RedirectResponse("https://discord.com/oauth2/authorize?" + urlencode(params), status_code=302)

    @app.get("/auth/callback")
    async def callback(request: Request, code: str = "", state: str = ""):
        expected = request.session.pop("oauth_state", "")
        purpose = request.session.pop("oauth_purpose", "staff")
        if not code or not expected or not secrets.compare_digest(expected, state):
            request.session.clear()
            return HTMLResponse(page("Error de acceso", "<section class='card'><h2>Sesión inválida</h2><p>Volvé a iniciar sesión.</p><a class='btn' href='/login'>Reintentar</a></section>"), status_code=400)
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{DISCORD_API}/oauth2/token",
                    data={"client_id": client_id, "client_secret": client_secret, "grant_type": "authorization_code", "code": code, "redirect_uri": redirect_uri},
                    headers={"Content-Type": "application/x-www-form-urlencoded"},
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as response:
                    token_data = await response.json()
                    if response.status >= 400 or "access_token" not in token_data:
                        raise RuntimeError("Discord rechazó el intercambio OAuth2")
                async with session.get(f"{DISCORD_API}/users/@me", headers={"Authorization": f"Bearer {token_data['access_token']}"}, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    user_data = await response.json()
                    if response.status >= 400 or "id" not in user_data:
                        raise RuntimeError("No se pudo verificar la cuenta de Discord")
            request.session["discord_user_id"] = str(user_data["id"])
            request.session["discord_username"] = user_data.get("global_name") or user_data.get("username", "Staff")
            request.session["csrf_token"] = secrets.token_urlsafe(24)
            member = await staff_member(request)
            if member is None:
                request.session.clear()
                body = "<section class='card'><h2>Acceso restringido</h2><p>Tu cuenta no tiene un rol de staff autorizado en el servidor VBK.</p><a class='btn' href='/'>Volver</a></section>"
                return HTMLResponse(page("Acceso restringido", body), status_code=403)
            return RedirectResponse("/dashboard", status_code=303)
        except Exception:
            request.session.clear()
            body = "<section class='card'><h2>No se pudo completar el inicio de sesión</h2><p>Revisá la configuración OAuth2 y la URL de redirección de Discord.</p><a class='btn' href='/login'>Reintentar</a></section>"
            return HTMLResponse(page("Error OAuth2", body), status_code=502)

    @app.get("/dashboard")
    async def dashboard(request: Request):
        member = await staff_member(request)
        if member is None:
            return RedirectResponse("/", status_code=303)
        gid = GUILD_ID
        metrics = {
            "Postulaciones": "SELECT COUNT(*) AS n FROM applications WHERE guild_id=?",
            "Pendientes": "SELECT COUNT(*) AS n FROM applications WHERE guild_id=? AND status IN ('pendiente','en_revision','entrevista')",
            "Enfrentamientos": "SELECT COUNT(*) AS n FROM matches WHERE guild_id=?",
            "Eventos": "SELECT COUNT(*) AS n FROM events WHERE guild_id=? AND status='abierto'",
            "Perfiles DIVINE": "SELECT COUNT(*) AS n FROM divine_profiles WHERE guild_id=?",
            "XP acumulada": "SELECT COALESCE(SUM(xp),0) AS n FROM divine_profiles WHERE guild_id=?",
            "Insignias": "SELECT COUNT(*) AS n FROM divine_user_badges WHERE guild_id=?",
            "Invitaciones solicitadas": "SELECT COUNT(*) AS n FROM divine_recruitment_requests WHERE guild_id=?",
        }
        metric_parts = []
        for label, sql in metrics.items():
            result = await fetchone(sql, (gid,))
            metric_parts.append(f"<section class='card'><div class='sub'>{html.escape(label)}</div><div class='metric'>{(result or {}).get('n', 0)}</div></section>")
        metric_html = "".join(metric_parts)
        apps = await fetchall("SELECT id,user_id,roblox,style,status FROM applications WHERE guild_id=? AND status IN ('pendiente','en_revision','entrevista') ORDER BY id DESC LIMIT 12", (gid,))
        app_rows = "".join(
            f"<tr><td>#{r['id']}</td><td>&lt;@{r['user_id']}&gt;</td><td>{html.escape(r['roblox'])}</td><td>{html.escape(r['style'])}</td><td>{html.escape(r['status'])}</td>"
            f"<td><form method='post' action='/actions/application'><input type='hidden' name='csrf_token' value='{html.escape(request.session['csrf_token'])}'><input type='hidden' name='application_id' value='{r['id']}'><select name='status'><option value='en_revision'>En revisión</option><option value='entrevista'>Entrevista</option><option value='aprobado'>Aprobada</option><option value='no_aprobado'>No aprobada</option></select><button>Guardar</button></form></td></tr>"
            for r in apps
        ) or "<tr><td colspan='6'>No hay postulaciones abiertas.</td></tr>"
        csrf = html.escape(request.session["csrf_token"])
        user = html.escape(request.session.get("discord_username", member.display_name))
        body = f"<p class='sub'>Sesión verificada: <strong>{user}</strong> · <span class='pill'>Staff autorizado</span></p><a class='btn secondary' href='/logout'>Cerrar sesión</a><div class='grid'>{metric_html}</div>"
        body += "<section class='card'><h2>📩 Reclutamiento público</h2><p>Compartí esta página con personas interesadas. La persona verá la presentación y podrá ingresar al servidor desde el enlace oficial.</p><a class='btn' href='/recruitment' target='_blank' rel='noopener noreferrer'>Abrir página de reclutamiento</a></section>"
        body += f"<section class='card'><h2>📣 Publicar anuncio</h2><form method='post' action='/actions/announcement'><input type='hidden' name='csrf_token' value='{csrf}'><label>Título</label><input name='title' maxlength='230' required><label>Mensaje</label><textarea name='message' maxlength='3500' required></textarea><button>Publicar en announcements</button></form></section>"
        body += f"<section class='card'><h2>🏆 Crear evento</h2><form method='post' action='/actions/event'><input type='hidden' name='csrf_token' value='{csrf}'><label>Nombre</label><input name='name' maxlength='100' required><label>Fecha y hora (UTC)</label><input name='event_at' type='datetime-local' required><label>Descripción</label><textarea name='description' maxlength='800' required></textarea><button>Guardar evento</button></form></section>"
        body += f"<section class='card'><h2>📨 Reclutamiento — postulaciones abiertas</h2><div style='overflow-x:auto'><table><thead><tr><th>ID</th><th>Miembro</th><th>Roblox</th><th>Estilo</th><th>Estado</th><th>Revisión</th></tr></thead><tbody>{app_rows}</tbody></table></div></section>"
        return HTMLResponse(page("VBK DIVINE SYSTEM · Dashboard", body))

    @app.post("/actions/announcement")
    async def action_announcement(request: Request):
        member = await staff_member(request)
        data = await form_data(request)
        if member is None or not await check_csrf(request, data):
            return PlainTextResponse("Acceso o token CSRF inválido", status_code=403)
        guild = bot.get_guild(GUILD_ID)
        channel = next((c for c in guild.text_channels if c.topic and "vbk_key=announcements" in c.topic), None) or next((c for c in guild.text_channels if "announcements" in c.name.lower()), None)
        if channel is None:
            return PlainTextResponse("No existe el canal announcements", status_code=404)
        title, message = data.get("title", "").strip(), data.get("message", "").strip()
        if not title or not message:
            return PlainTextResponse("Completá título y mensaje", status_code=400)
        await channel.send(embed=make_embed("📣 " + title[:230], message[:3500], GOLD, "web_announcement"))
        await write_audit(guild, "Anuncio web publicado", member.mention, channel.mention, title)
        return RedirectResponse("/dashboard?sent=1", status_code=303)

    @app.post("/actions/event")
    async def action_event(request: Request):
        member = await staff_member(request)
        data = await form_data(request)
        if member is None or not await check_csrf(request, data):
            return PlainTextResponse("Acceso o token CSRF inválido", status_code=403)
        try:
            dt = datetime.fromisoformat(data.get("event_at", ""))
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            dt = dt.astimezone(timezone.utc)
        except ValueError:
            return PlainTextResponse("Fecha inválida", status_code=400)
        if dt <= datetime.now(timezone.utc):
            return PlainTextResponse("La fecha debe estar en el futuro", status_code=400)
        name = data.get("name", "").strip()[:100]
        description = data.get("description", "").strip()[:800]
        if not name or not description:
            return PlainTextResponse("Completá nombre y descripción", status_code=400)
        gid = GUILD_ID
        event_id = await execute("INSERT INTO events(guild_id,name,event_at,description,creator_id,created_at,status) VALUES(?,?,?,?,?,?, 'abierto')", (gid, name, dt.isoformat(), description, member.id, stamp()))
        guild = bot.get_guild(gid)
        channel = next((c for c in guild.text_channels if c.topic and "vbk_key=tournaments" in c.topic), None) if guild else None
        if channel:
            await channel.send(embed=make_embed("🏆 NUEVO EVENTO VBK", f"**{name}**\n{discord.utils.format_dt(dt, style='F')}\n\n{description}\n\nID de evento: **#{event_id}**", GOLD, f"web_event_{event_id}"))
        await write_audit(guild, "Evento creado desde web", member.mention, f"Evento #{event_id}", name)
        return RedirectResponse("/dashboard?event=1", status_code=303)

    @app.post("/actions/application")
    async def action_application(request: Request):
        member = await staff_member(request)
        data = await form_data(request)
        if member is None or not await check_csrf(request, data):
            return PlainTextResponse("Acceso o token CSRF inválido", status_code=403)
        try:
            application_id = int(data.get("application_id", "0"))
        except ValueError:
            return PlainTextResponse("ID de postulación inválido", status_code=400)
        status = data.get("status", "")
        if status not in {"en_revision", "entrevista", "aprobado", "no_aprobado"}:
            return PlainTextResponse("Estado inválido", status_code=400)
        app_row = await fetchone("SELECT id,user_id FROM applications WHERE id=? AND guild_id=?", (application_id, GUILD_ID))
        if not app_row:
            return PlainTextResponse("Postulación no encontrada", status_code=404)
        await execute("UPDATE applications SET status=?,updated_at=? WHERE id=?", (status, stamp(), application_id))
        guild = bot.get_guild(GUILD_ID)
        assigned = ""
        if status == "aprobado" and guild is not None:
            candidate = guild.get_member(app_row["user_id"])
            if candidate is None:
                try:
                    candidate = await guild.fetch_member(app_row["user_id"])
                except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                    candidate = None
            trial_role = discord.utils.get(guild.roles, name="🌑┃Trial Member")
            if candidate and trial_role and guild.me and trial_role < guild.me.top_role and trial_role not in candidate.roles:
                try:
                    await candidate.add_roles(trial_role, reason=f"Postulación #{application_id} aprobada desde DIOS Web Panel")
                    assigned = " · Trial Member asignado"
                except discord.Forbidden:
                    assigned = " · No se pudo asignar Trial Member por jerarquía/permisos"
        await write_audit(guild, "Postulación revisada desde web", member.mention, f"Solicitud #{application_id}", status + assigned)
        return RedirectResponse("/dashboard?application=1", status_code=303)

    @app.get("/logout")
    async def logout(request: Request):
        request.session.clear()
        return RedirectResponse("/", status_code=303)

    return app
