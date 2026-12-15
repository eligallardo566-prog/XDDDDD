# DIOS — THE VBK RENAISSANCE

Bot de Discord para **THE VBK RENAISSANCE / ULTIMATE PLAYGROUNDS**, construido sobre el `bot.py` anterior. Conserva el creador del servidor, la actualización de embeds, la bienvenida/despedida y el manual privado del staff, e incorpora módulos de moderación, clan, reclutamiento, competencias, comunidad, automatizaciones, guías y panel de control.

## Archivos

- `bot.py`: cliente Discord, estructura original del servidor y comandos base.
- `dios_features.py`: comandos nuevos, panel interactivo y automatizaciones.
- `storage.py`: tablas y funciones de almacenamiento persistente.
- `requirements.txt`: dependencias de Python.
- `railpack.json`: comando de inicio de Railway.
- `.env.example`: nombres de variables; no contiene el token real.

## Configuración de Discord

1. En Discord Developer Portal, abrí la aplicación de DIOS y activá los intents privilegiados **Server Members Intent**, **Message Content Intent** y **Presence Intent**.
2. Invitá el bot al servidor con los scopes `bot` y `applications.commands`.
3. Dale los permisos que vaya a usar: Administrar roles, Administrar canales, Administrar servidor, Ver registro de auditoría, Enviar mensajes, Insertar enlaces, Leer historial, Gestionar mensajes, Moderar miembros, Expulsar miembros, Banear miembros y Gestionar eventos. Si preferís una configuración simple, Administrador permite el funcionamiento completo, pero concede acceso muy amplio.
4. En la jerarquía de roles, colocá el rol de DIOS por encima de los roles VBK que deba gestionar. Discord no permite que un bot administre roles que estén por encima de su rol más alto.
5. Revisá `GUILD_ID` al principio de `bot.py` y `dios_features.py`. Ya está configurado con el servidor usado por este proyecto: `1581203480410849302`.

Los tres intents son necesarios para las funciones de miembros, lectura de texto para el filtro de spam y estados de presencia de `/staff_online`. Si un intent queda desactivado en el portal, la parte relacionada no funcionará correctamente.

## Configuración de Railway + GitHub

1. Subí todos los archivos del proyecto a la raíz del repositorio GitHub conectado a Railway. No pongas el contenido dentro de otra carpeta.
2. En Railway, abrí el servicio del bot y agregá la variable `DISCORD_TOKEN` con el token privado de la aplicación. **Nunca escribas el token en `bot.py`, README, GitHub o capturas públicas.**
3. En Railway, agregá un **Volume** conectado al servicio del bot con punto de montaje exacto: `/app/data`.
4. Agregá la variable `DIOS_DB_PATH` con valor `/app/data/dios.sqlite3`.
5. Hacé commit de los archivos en GitHub. Railway debería desplegar la nueva versión desde el repositorio conectado.

La base de datos se crea automáticamente en el primer inicio. El volumen es lo que hace que sanciones, postulaciones, torneos, equipos, resultados, perfiles, cumpleaños, sugerencias, actividad y registros sobrevivan a los redeploys. Sin volumen, el disco del contenedor es temporal. GitHub guarda el código; no debe usarse para subir la base activa ni el token.

## Comandos base que se conservan

| Comando | Función |
|---|---|
| `/armar_server` | Muestra una confirmación y crea/actualiza la estructura original del servidor, roles, canales y embeds. |
| `/actualizar_embeds` | Actualiza únicamente los embeds informativos de los canales existentes. |
| `/crear_guia_staff` | Crea/actualiza el canal privado del manual del staff. |

## Nuevos comandos

| Área | Comandos |
|---|---|
| Administración | `/anunciar`, `/encuesta`, `/sancionar`, `/historial`, `/reportar`, `/ticket`, `/cerrar_ticket`, `/auditoria`, `/staff_online`, `/bloquear_usuario` |
| Clan y reclutamiento | `/postularse`, `/evaluar`, `/resultado_prueba`, `/ficha`, `/ascender`, `/descender`, `/mi_rango`, `/miembros`, `/actividad_clan`, `/reclutamiento` |
| Competencias | `/crear_torneo`, `/inscribirse`, `/crear_equipo`, `/asignar_enfrentamiento`, `/registrar_victoria`, `/ranking`, `/estadisticas`, `/evento_pvp`, `/calendario` |
| Comunidad | `/perfil`, `/reputacion`, `/felicitar`, `/cumpleaños`, `/sugerencia`, `/votar_sugerencia`, `/actividad`, `/presentacion` |
| DIOS | `/crear_guia_roles`, `/crear_guia_comandos`, `/panel_dios` |

### Guías y panel

- `/crear_guia_staff`: mantiene el manual privado que ya existía.
- `/crear_guia_roles`: crea solamente `「⚖️」role-limits` dentro de `╭・✦ START HERE` y explica los 11 roles definidos por el bot y sus límites configurados.
- `/crear_guia_comandos`: crea solamente `「📘」dios-commands` y publica páginas con los comandos y sus funciones.
- `/panel_dios`: crea/actualiza `「🏛️」dios-control-panel` dentro de `├・✦ STAFF HQ`. Sus botones abren menús privados de comandos por área; las acciones se ejecutan con los comandos slash correspondientes.

Los tres comandos de creación de guías/panel son independientes: no ejecutan `/armar_server` ni reconstruyen el resto de canales.

## Notas funcionales

- `/sancionar` registra advertencias, y aplica timeout, expulsión o baneo cuando el usuario ejecutor tiene el permiso de Discord correspondiente.
- `/bloquear_usuario` aplica un timeout temporal de 1 a 672 horas (28 días); no es un baneo permanente.
- `/postularse` y `/resultado_prueba` guardan el proceso de reclutamiento. Si el aspirante aprueba, DIOS intenta asignar `🌑┃Trial Member` si la jerarquía lo permite.
- `/evaluar` guarda una puntuación de 0 a 10 y observaciones.
- Torneos, equipos, enfrentamientos y eventos se registran en la base. `/ranking` se calcula a partir de las victorias cargadas mediante `/registrar_victoria`.
- `/cumpleaños` guarda únicamente día y mes, sin año.
- La actividad cuenta mensajes recibidos por DIOS desde el despliegue. `/actividad_clan` resume los últimos siete días; los datos anteriores al despliegue no se reconstruyen.

## Límites reales de las automatizaciones

- El bot registra modificaciones de roles y cambios de nombre/permisos de canales que Discord le notifica.
- Discord no entrega a un bot un evento fiable de cada intento de una persona de abrir un canal que no puede ver. Por eso DIOS registra cambios de permisos y configuraciones de privacidad, pero no puede detectar cada intento de acceso denegado.
- El filtro de enlaces identifica algunos patrones típicos de engaño y spam repetido; no es un antivirus ni garantiza detectar todos los enlaces maliciosos. Revisá reportes y permisos.
- La tarea de inactividad informa al staff sobre miembros con actividad registrada que llevan 30 días sin mensajes. No envía mensajes privados automáticos a los miembros.
- Los recordatorios se generan para los eventos creados por `/evento_pvp` cuando DIOS está conectado.

## Formato de fechas

Los comandos de fechas usan ISO 8601. Para Argentina, agregá `-03:00`, por ejemplo: `2027-01-20T20:00:00-03:00`. También acepta `2027-01-20 20:00`, que se interpreta como UTC.

## Validación realizada

Los tres archivos Python se comprobaron con `python -m py_compile`. Esto valida la sintaxis, pero no reemplaza una prueba real conectada a Discord. En este entorno no fue posible instalar las dependencias por falta de conexión al índice de paquetes; el despliegue de Railway instalará las dependencias desde `requirements.txt`.
