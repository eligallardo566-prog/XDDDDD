# DIOS 3.1 — THE VBK RENAISSANCE

Actualización de la aplicación existente, conservando los comandos anteriores y la base SQLite. El bot de Discord y el panel web opcional se ejecutan desde el mismo servicio Railway.

## Archivos

- `bot.py`: cliente Discord, sincronización de comandos, listeners y arranque del panel opcional.
- `dios_features.py`: comandos y funciones originales de DIOS, guías y automatizaciones.
- `dios_v2.py`: comandos nuevos de identidad, seguridad, reclutamiento, combate, eventos y base de datos; comunicado de lanzamiento.
- `storage.py`: SQLite y migraciones no destructivas.
- `web_panel.py`: panel web opcional con OAuth2 de Discord y acceso limitado al staff.
- `requirements.txt`, `railpack.json`, `.python-version`: dependencias y despliegue.

## Instalar en GitHub / Railway

1. Reemplazá los archivos anteriores por los de esta carpeta en la raíz del repositorio.
2. Confirmá que Railway despliegue el repositorio correcto y ejecutá `Commit changes` en GitHub.
3. En Railway, mantené `DISCORD_TOKEN` y `DIOS_DB_PATH=/app/data/dios.sqlite3`.
4. El volumen persistente debe estar montado en `/app/data`. No borres el volumen: contiene los registros actuales de DIOS.
5. En Discord Developer Portal → Bot, mantené activados Server Members Intent, Presence Intent y Message Content Intent.

## Anuncio DIOS 2.0

Al iniciar y conectar, DIOS publica una sola vez el comunicado de versión en el canal existente cuyo topic contiene `vbk_key=announcements` (o cuyo nombre incluye `announcements`). No crea un canal nuevo. El identificador del mensaje queda guardado en `settings`, así que los reinicios/redeploys no duplican el anuncio. El staff también dispone de `/publicar_actualizacion_dios`; el parámetro `forzar` permite volver a publicarlo si hace falta.

## Comandos nuevos

- `/identidad [miembro]`
- `/vincular_roblox usuario`
- `/mi_estadistica`
- `/seguridad_estado`
- `/configurar_anti_spam activo repeticiones ventana_segundos`
- `/postulaciones [estado]`
- `/resolver_postulacion postulacion_id estado comentario`
- `/historial_combate [miembro]`
- `/inscribirse_evento evento_id`
- `/salir_evento evento_id`
- `/cancelar_evento evento_id motivo`
- `/ver_inscriptos_evento evento_id`
- `/base_datos`
- `/exportar_registros`
- `/dios_estado`
- `/publicar_actualizacion_dios [forzar]`

Los comandos anteriores siguen registrados, incluyendo `/armar_server`, `/actualizar_embeds`, `/crear_guia_staff`, `/crear_guia_roles`, `/crear_guia_comandos` y `/panel_dios`.

## Activar el panel web (opcional)

El bot funciona en Discord aunque el panel web no esté configurado. Para activar el panel:

1. En Railway, habilitá Public Networking / dominio HTTPS para el mismo servicio donde corre DIOS.
2. En Discord Developer Portal → OAuth2, agregá como Redirect URI exactamente `https://TU-DOMINIO-RAILWAY/auth/callback`.
3. Copiá Application ID y Client Secret desde el portal.
4. Agregá estas variables en Railway (nunca en GitHub):
   - `WEB_PANEL_ENABLED=1`
   - `DISCORD_CLIENT_ID`
   - `DISCORD_CLIENT_SECRET`
   - `DISCORD_REDIRECT_URI=https://TU-DOMINIO-RAILWAY/auth/callback`
   - `SESSION_SECRET` (cadena aleatoria larga y privada)
   - `WEB_COOKIE_SECURE=1`
5. Railway asigna `PORT` automáticamente. El panel escucha en `0.0.0.0:$PORT`.
6. Entrá al dominio público de Railway. Iniciá sesión con Discord. Solo se permite el acceso a miembros que tengan alguno de los roles reconocidos como staff por DIOS.
7. Tras el primer despliegue de DIOS 2.0, ejecutá `/panel_dios` para actualizar el mensaje persistente con los botones de los nuevos módulos y `/crear_guia_comandos` para regenerar la guía completa.

El panel permite ver métricas y postulaciones, publicar en el canal `announcements` existente y crear eventos. Las acciones administrativas se registran en la auditoría de DIOS.

## Importante

- No subas `.env`, tokens, OAuth client secrets ni `SESSION_SECRET` a GitHub.
- La actualización agrega tablas e índices y una columna de estado a `events` si todavía no existe. No elimina tablas ni filas anteriores.
- La exportación `/exportar_registros` incluye hasta 500 registros recientes por sección. Es una herramienta privada para el staff.
- Validación técnica realizada: compilación de sintaxis Python y comprobación de estructura. Antes de usar el panel web, configurá OAuth2 y probá el login en el dominio de Railway.


## DIOS 3.0 — Canal de entrada y conversaciones privadas

DIOS 3.0 amplía DIOS 2.0 y conserva los comandos, panel web, módulos, base de datos, guías y automatizaciones existentes.

### Entrada y conversaciones privadas
- Ejecutá `/activar_dios` en el servidor. El comando crea o configura `「🧠」dios` como canal de entrada de solo lectura.
- También podés pasarle un canal de texto existente: `/activar_dios canal:#nombre`.
- En el canal se publica un panel con el botón **Abrir mi conversación privada**. Cada miembro obtiene un único hilo privado, separado de los demás. También puede usar `/conversar` para abrir o recuperar su hilo.
- Discord no informa al bot cuando una persona simplemente abre un canal, así que la entrada se inicia al pulsar el botón o ejecutar `/conversar`, no al mirar el canal. La respuesta efímera entrega el acceso directo al hilo personal.
- Esta actualización no borra ni vuelve privados los mensajes antiguos que ya estaban publicados en el canal antes del cambio. Si allí había conversaciones públicas anteriores, eliminá esos mensajes manualmente o configurá un canal nuevo y vacío como entrada.
- DIOS solo procesa mensajes dentro del hilo privado que SQLite tiene asignado al autor. Los mensajes de esos hilos no se copian al registro de anti-spam del staff.
- Los hilos privados solo son visibles para sus miembros y para quienes tengan **Administrar hilos** (incluidos administradores con permisos equivalentes). Ese acceso privilegiado es una regla de Discord y no puede ocultarse desde el bot.
- Los comandos `/preguntar` y `/buscar` responden dentro del hilo personal. `/dios_memoria` y `/dios_staff` pueden consultarse desde el canal de entrada o desde el hilo privado.
- El identificador del hilo de cada miembro se guarda en SQLite y sobrevive a reinicios de Railway. Discord puede archivar hilos inactivos; al pulsar el botón de nuevo, DIOS intenta reabrir el hilo guardado.

### Detección de rangos y permisos
- **Miembro:** conversación friendly, consultas y búsqueda web. Sin herramientas de administración.
- **Staff:** herramientas de organización si su cuenta tiene el permiso correspondiente en Discord.
- **Owner:** trato respetuoso y acceso a las herramientas disponibles. El dueño real se identifica por el ID de propietario del servidor; también se reconoce el rol `👑┃Owner` para el estilo y la jerarquía interna. Las operaciones siguen requiriendo permisos efectivos de Discord.
- La categoría de acceso se calcula a partir del miembro y sus roles reales, no de lo que alguien afirme en un mensaje.
- Los límites de seguridad, privacidad y contenido se mantienen iguales para todos los rangos.

### Acciones administrativas por chat
El staff autorizado puede pedir en lenguaje natural que DIOS:
- Cree categorías.
- Cree canales de texto o voz dentro de categorías existentes.
- Cree roles nuevos sin permisos administrativos.
- Publique embeds en canales existentes.
- Cambie el nombre de canales/categorías.
- Actualice el tema/descripción de canales de texto.
- Consulte la estructura visible del servidor.

Cada acción vuelve a validar los permisos del usuario y del bot. DIOS registra las operaciones de IA en `web_action_logs`. Las acciones destructivas (como eliminar canales/roles o cambiar permisos críticos) no se exponen como herramientas de chat.

### Conversación, memoria y búsqueda
- Conversación natural dentro del hilo privado individual; no requiere mencionar al bot.
- `/conversar`: abre o recupera el hilo privado personal.
- `/preguntar`: consulta directa desde el hilo privado.
- `/buscar`: búsqueda web manual y resumen con enlaces desde el hilo privado.
- Búsqueda automática ante consultas de actualidad, noticias, precios o fuentes; el modelo también puede solicitar una búsqueda cuando la necesite.
- `/dios_memoria`: consulta cuántas intervenciones conserva DIOS o borra tu memoria.
- `/dios_staff`: consulta con contexto numérico interno del servidor; solo staff autorizado.
- Memoria persistente SQLite, individual por usuario y servidor, limitada a las 24 intervenciones recientes.

### Variables nuevas de Railway
- `GROQ_API_KEY`: clave privada de Groq; guardarla únicamente en Railway Variables.
- `DIOS_AI_MODEL`: modelo de API, por defecto `openai/gpt-oss-120b`.
- `TAVILY_API_KEY`: clave de búsqueda web Tavily.
- `DIOS_SEARCH_MODE=both`: búsqueda automática y comando manual.
- `DIOS_AI_CHANNEL_NAME=「🧠」dios`: nombre del canal que crea `/activar_dios` si todavía no existe.
- `DIOS_AI_MAX_CONCURRENT=3`: máximo de respuestas de IA procesadas al mismo tiempo (valor configurable entre 1 y 8).

Conservá `DISCORD_TOKEN` y `DIOS_DB_PATH=/app/data/dios.sqlite3`. El volumen de Railway debe seguir montado en `/app/data` para que la memoria y el canal activo sobrevivan a los reinicios.

### Instalación
1. Reemplazá los archivos del repositorio por los de esta versión y hacé Commit.
2. En Railway agregá `GROQ_API_KEY` y `TAVILY_API_KEY` en Variables. Configurá `DIOS_AI_MODEL=openai/gpt-oss-120b`.
3. Confirmá que el volumen esté montado en `/app/data`. Para crear el canal, el bot necesita **Administrar canales**. Para preparar los permisos del canal, necesita **Administrar roles**. En el canal de entrada debe poder ver y enviar mensajes, crear hilos privados, enviar mensajes en hilos, administrar hilos y administrar mensajes (para invitar al usuario al hilo privado).
4. Confirmá que Message Content Intent siga habilitado en Discord Developer Portal.
5. Desplegá la versión y ejecutá `/activar_dios` una vez para actualizar permisos y publicar el panel. El canal principal quedará en solo lectura para los miembros.
6. Probá el botón **Abrir mi conversación privada** o `/conversar`. Escribí dentro del hilo que se genere y comprobá con otra cuenta que los dos hilos no se pueden ver entre sí.

**Nota:** DIOS puede mantener conversaciones y contexto, pero sigue siendo un asistente de IA, no una conciencia real. No puede operar fuera de las capacidades y permisos que Discord y sus servicios de API le conceden.
