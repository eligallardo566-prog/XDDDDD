# VBK DIVINE SYSTEM 4.0 FOUNDATION

**THE VBK RENAISSANCE · Fuerza · Lealtad · Victoria**

VBK DIVINE SYSTEM es la capa de ecosistema que amplía DIOS 3.1 GROQ sin reemplazar sus módulos, comandos ni la base SQLite existente. DIOS sigue siendo el asistente central; `divine_system.py` agrega perfiles de progreso, XP, niveles, insignias, misiones y reclutamiento voluntario.

## Contenido

- `bot.py`: inicio de Discord, sincronización y registro de módulos.
- `ai_core.py`, `ai_memory.py`, `ai_search.py`, `ai_actions.py`, `ai_prompts.py`: IA Groq, memoria individual, búsqueda y herramientas.
- `dios_features.py`: comandos y automatizaciones originales de DIOS.
- `dios_v2.py`: identidad, seguridad, postulaciones, eventos y registros.
- `divine_system.py`: progresión, misiones, insignias, panel personal y reclutamiento opt-in.
- `storage.py`: SQLite persistente y tablas originales.
- `web_panel.py`: panel web opcional para el staff, ampliado con métricas DIVINE.
- `assets/`: identidad visual generada para VBK DIVINE SYSTEM.
- `docs/`: arquitectura, comandos, permisos e instalación.

## Actualización sin perder datos

1. Descargá y extraé el ZIP.
2. Reemplazá los archivos del repositorio GitHub con **todo el contenido** de esta carpeta, respetando las subcarpetas. No subas la carpeta contenedora como una carpeta adicional.
3. Conservá el volumen de Railway ya conectado en `/app/data`.
4. Conservá `DIOS_DB_PATH=/app/data/dios.sqlite3`. **No borres el volumen ni el archivo SQLite.**
5. Conservá las variables actuales de Railway y el valor real de `GROQ_API_KEY` y `TAVILY_API_KEY`. No pegues claves en GitHub.
6. Hacé `Commit changes` en GitHub y comprobá el despliegue de Railway.
7. Al iniciar, el módulo crea sus tablas con `CREATE TABLE IF NOT EXISTS`; no elimina ni reconstruye tablas anteriores.
8. Si existe el canal `announcements` y DIOS tiene permisos para publicar, el bot anuncia VBK DIVINE SYSTEM 4.0 una sola vez. El comando `/publicar_actualizacion_dios` permite republicarlo con `forzar=true`.

GitHub guarda el código. El volumen de Railway guarda los datos de ejecución. Son cosas distintas.

## Variables de Railway

Requeridas para el bot y la IA:

- `DISCORD_TOKEN`: token del bot.
- `DIOS_DB_PATH=/app/data/dios.sqlite3`: ruta de la base persistente.
- `GROQ_API_KEY`: clave de Groq.
- `DIOS_AI_MODEL=openai/gpt-oss-120b`: modelo por defecto.
- `TAVILY_API_KEY`: clave de búsqueda web.
- `DIOS_SEARCH_MODE=both`.
- `DIOS_AI_CHANNEL_NAME=「🧠」dios`.
- `DIOS_AI_MAX_CONCURRENT=3`: entre 1 y 8 solicitudes de IA simultáneas.

Panel web opcional (mantené las variables si ya lo configuraste): `WEB_PANEL_ENABLED`, `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `DISCORD_REDIRECT_URI`, `SESSION_SECRET` y `WEB_COOKIE_SECURE`.

## Permisos e intents

En Discord Developer Portal mantené activados **Server Members Intent**, **Message Content Intent** y **Presence Intent**. El bot necesita los permisos de sus funciones actuales; para el canal privado de DIOS necesita Crear hilos privados, Administrar hilos, Enviar mensajes en hilos y Administrar mensajes. Para configurar estructura/canales también necesita los permisos administrativos correspondientes.

No es obligatorio asignarle Administrador si configurás los permisos concretos y la jerarquía de roles correctamente.

## Comandos nuevos de DIVINE

- `/panel_divino`: panel personal con botones.
- `/perfil_divino [miembro]`: perfil, nivel, XP, estadísticas e insignias.
- `/misiones_divinas`: progreso de misiones del día.
- `/ranking_divino`: clasificación por XP.
- `/recompensar_vbk miembro cantidad motivo`: recompensa manual de 1 a 250 XP para staff con Administrar servidor.
- `/publicar_reclutamiento_vbk enlace`: publica un panel y configura el enlace oficial.
- `/divine_estado`: métricas del módulo para el staff administrativo.

Los comandos anteriores de DIOS 3.1 siguen presentes. La lista ampliada está en `docs/COMMANDS.md`.

## Cómo funciona la progresión

- Una sesión de actividad válida en un canal normal puede sumar 5 XP, con un enfriamiento de 60 segundos por integrante.
- Los hilos privados de DIOS quedan excluidos de los puntos de actividad pública.
- Un enfrentamiento programado y finalizado con `/registrar_victoria` entrega +35 XP al ganador y +15 XP al otro participante. El mismo ID de enfrentamiento solo puede recompensarse una vez.
- La inscripción efectiva a un evento suma progreso a una misión diaria.
- Las misiones se reinician por día UTC y sus bonificaciones se reclaman una sola vez.
- Las insignias se otorgan automáticamente al alcanzar hitos.

Los puntos competitivos dependen de resultados registrados por el staff; DIOS no puede verificar automáticamente lo que ocurrió dentro de Roblox.

## Reclutamiento con consentimiento

`/publicar_reclutamiento_vbk enlace` publica un panel visual. La persona puede pulsar **Ver presentación e invitación** para recibir una respuesta privada dentro de Discord. La página pública `/recruitment` muestra la presentación y el enlace oficial. El sistema registra las consultas voluntarias; no rastrea jugadores de Roblox ni envía publicidad por MD.

## Reclutamiento web externo y panel web

El panel web existente continúa siendo opcional y requiere OAuth2 de Discord y HTTPS. Con esas variables configuradas, el dashboard muestra también perfiles DIVINE, XP acumulada, insignias e invitaciones solicitadas. No activa OAuth2 automáticamente ni crea un dominio por sí mismo.

La página pública de presentación queda disponible en `https://TU-DOMINIO-RAILWAY/recruitment`. Podés compartir ese enlace en una comunidad o publicación relacionada con Roblox. La página pública muestra la presentación y el enlace oficial configurado por el staff. La persona decide por sí misma si ingresa al servidor; DIOS no envía mensajes privados promocionales a cuentas externas.

En Discord Developer Portal, la Redirect URI debe seguir siendo exactamente `https://TU-DOMINIO-RAILWAY/auth/callback`. El comando `/publicar_reclutamiento_vbk enlace` guarda el enlace oficial que usa tanto el panel de Discord como la página externa.

## Verificación local

Desde la raíz del proyecto:

```bash
python -m py_compile bot.py divine_system.py dios_features.py dios_v2.py ai_core.py ai_actions.py ai_memory.py ai_search.py storage.py web_panel.py
```

El chequeo de sintaxis no sustituye una prueba conectada a Discord y Railway. La validación final de permisos, intents, API Groq y persistencia se realiza en el despliegue real.
