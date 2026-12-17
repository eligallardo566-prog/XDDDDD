# VBK DIVINE SYSTEM 4.1 · GROQ RESILIENCE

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
8. El comunicado de lanzamiento del ecosistema 4.0 permanece sin cambios. El ajuste 4.1 optimiza la IA y no vuelve a publicar anuncios automáticamente; `/publicar_actualizacion_dios` conserva su funcionamiento habitual.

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
- `DIOS_AI_MAX_COMPLETION_TOKENS=650`: máximo de tokens de respuesta por llamada (valor predeterminado).
- `DIOS_GROQ_RETRY_ATTEMPTS=3`: intentos totales cuando Groq responde HTTP 429.

DIOS usa una cola global de una conversación de IA por vez para evitar ráfagas que agoten el límite TPM. La variable antigua `DIOS_AI_MAX_CONCURRENT` ya no controla la concurrencia y puede eliminarse de Railway; no hace falta tocar las claves ni recrear el volumen.

Panel web opcional (mantené las variables si ya lo configuraste): `WEB_PANEL_ENABLED`, `DISCORD_CLIENT_ID`, `DISCORD_CLIENT_SECRET`, `DISCORD_REDIRECT_URI`, `SESSION_SECRET` y `WEB_COOKIE_SECURE`.

## Resiliencia de Groq (4.1)

- Si Groq devuelve HTTP 429, DIOS lee `Retry-After` o el tiempo indicado en el cuerpo y reintenta automáticamente (hasta 3 intentos por defecto).
- Las consultas se procesan en una cola global para evitar picos simultáneos de tokens por minuto.
- El contexto enviado al modelo se acotó: memoria reciente, resultados web, notas internas y respuestas de herramientas.
- El máximo de respuesta predeterminado bajó a 650 tokens para evitar generaciones excesivamente largas.
- Si Groq sigue limitando después de los reintentos, DIOS muestra un mensaje específico de límite TPM, en vez de decir que revisen las claves.

Esto reduce los errores por picos de consumo; el límite TPM sigue perteneciendo a Groq y una consulta puede tener que esperar si la cuota del proveedor continúa ocupada.

## Permisos e intents

En Discord Developer Portal mantené activados **Server Members Intent**, **Message Content Intent** y **Presence Intent**. El bot necesita los permisos de sus funciones actuales; para el canal privado de DIOS necesita Crear hilos privados, Administrar hilos, Enviar mensajes en hilos y Administrar mensajes. Para configurar estructura/canales también necesita los permisos administrativos correspondientes.

No es obligatorio asignarle Administrador si configurás los permisos concretos y la jerarquía de roles correctamente.

## Comandos nuevos de DIVINE

- `/panel_divino`: panel personal con botones.
- `/perfil_divino [miembro]`: perfil, nivel, XP, estadísticas e insignias.
- `/misiones_divinas`: progreso de misiones del día.
- `/ranking_divino`: clasificación competitiva por puntos.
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


## Centro de rankings competitivo (v4.3)

Después del despliegue, un administrador ejecuta `/crear_ranking_general`. DIOS crea o recupera la categoría `🏆・VBK RANKINGS` con cuatro canales: `🏆・ranking-general`, `📜・reglas-ranking`, `⚔️・registro-competitivo` y `📢・novedades-ranking`. Publica los paneles, prepara el rol `👑┃Top 1` y deja la categoría lista para futuros rankings nacionales. El comando es idempotente y no duplica canales al repetirse.

El puntaje competitivo se almacena por separado del XP de actividad y niveles. La clasificación se actualiza al cambiar los puntos y el rol Top 1 se traslada al nuevo líder. Los tableros por país quedan para una actualización posterior.


## Centro competitivo VBK (4.3)

- `/crear_ranking_general` crea/recupera la categoría y sus cuatro canales base (ranking general, reglas, registro competitivo y novedades), además del rol automático `👑┃Top 1`.
- `/actualizar_rank miembro operacion cantidad motivo` permite al staff sumar/restar puntos competitivos.
- `/registrar_duelo ganador perdedor resultado observacion` aplica +100/−50 en un duelo limpio y −100/+100 en un caso de hacks comprobados.
- `/mi_posicion` y `/historial_rank` muestran la posición y el historial.
- Hacks y runeo están prohibidos. Los puntos competitivos están separados del XP normal de actividad y misiones.

Tras el despliegue, ejecutá `/crear_ranking_general`. Podés volver a ejecutarlo si necesitás reparar o actualizar los paneles: no duplica los canales existentes. Conservá el volumen persistente `/app/data` y `dios.sqlite3`. Consultá `docs/RANKING_SYSTEM.md` para las reglas completas.

### Comando rápido de puntos
`/rank_general miembro:@usuario operacion:dar cantidad:100` suma puntos.
`/rank_general miembro:@usuario operacion:menos cantidad:50` resta puntos.
El motivo es opcional; si se omite, DIOS guarda un motivo automático. Solo staff con permiso Administrar servidor puede usarlo. El comando anterior `/actualizar_rank` se conserva por compatibilidad.
