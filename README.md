# DIOS 2.0 — THE VBK RENAISSANCE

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
