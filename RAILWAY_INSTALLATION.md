# Instalación en GitHub + Railway

1. Extraé el ZIP.
2. Copiá el contenido de la carpeta raíz a la raíz del repositorio conectado a Railway.
3. Incluí `assets/` y `docs/`; no subas `.env` ni tokens.
4. En Railway conservá el Volume existente montado exactamente en `/app/data`.
5. Verificá `DIOS_DB_PATH=/app/data/dios.sqlite3`. No cambies ni elimines el archivo de base de datos.
6. Conservá las claves `DISCORD_TOKEN`, `GROQ_API_KEY` y `TAVILY_API_KEY` existentes.
7. Hacé Commit changes en GitHub y revisá Logs / Deployments en Railway.
8. En Discord probá `/divine_estado` (staff), `/panel_divino`, `/misiones_divinas` y `/perfil_divino`.
9. Para reclutamiento, generá o copiá una invitación permanente del servidor y ejecutá `/publicar_reclutamiento_vbk enlace`.
10. Cuando el panel web esté habilitado, compartí `https://TU-DOMINIO-RAILWAY/recruitment` con personas interesadas. La página muestra la presentación y el enlace oficial configurado. La persona decide si desea ingresar.

## Permisos e intents

El bot debe conservar los permisos de sus funciones existentes. Para hilos privados: Ver canal, Crear hilos privados, Administrar hilos, Enviar mensajes en hilos y Administrar mensajes. Para acciones administrativas, solo los permisos mínimos correspondientes. En Developer Portal: Server Members, Message Content y Presence Intents si se usan las funciones heredadas que dependen de ellos.

## Rollback

Si una actualización falla, revertí el commit de código en GitHub y redeployá. No borres el volumen ni el archivo SQLite: el código puede revertirse sin eliminar los datos persistentes. Hacé una copia de seguridad del archivo SQLite antes de operaciones administrativas grandes.
