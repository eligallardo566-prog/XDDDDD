# VBK DIVINE SYSTEM — Release notes

## Agregado
- Perfiles DIVINE con XP, niveles, victorias, derrotas, Roblox e insignias.
- XP por participación normal con enfriamiento de 60 segundos por miembro.
- Misiones diarias por actividad, enfrentamientos y eventos.
- Recompensas de XP en resultados competitivos registrados por staff.
- Protección contra doble recompensa para el mismo ID de enfrentamiento.
- Panel personal con botones: perfil, misiones y ranking.
- Ranking persistente por experiencia.
- Reclutamiento con panel gráfico, presentación privada a pedido y página pública de invitación.
- Métricas DIVINE agregadas al panel web existente.
- Emblema, banner y pósters optimizados para Discord.

## Conservado
- Motor conversacional Groq.
- Memoria individual de DIOS.
- Búsqueda Tavily.
- Hilos privados por miembro.
- Comandos originales de DIOS 2.0 / 3.1 y funciones de servidor, moderación, eventos y postulaciones.
- Base de datos SQLite existente, con migración aditiva.

## Límites conocidos
- Discord no permite detectar automáticamente a todos los usuarios que juegan una experiencia de Roblox.
- Los resultados de Roblox no se verifican automáticamente; el staff confirma los enfrentamientos registrados.
- No se envían mensajes promocionales por MD; la persona abre la presentación y el enlace por iniciativa propia.
- El panel web sigue dependiendo de OAuth2 y de un dominio HTTPS ya configurado.

## 4.1 · Groq resilience

- Serialización global de conversaciones IA para reducir ráfagas TPM.
- Reintentos automáticos de HTTP 429 respetando `Retry-After` o el tiempo de reset comunicado por Groq.
- Mensajes diferenciados cuando se agota temporalmente la cuota TPM.
- Menos tokens por petición: 8 mensajes de memoria como máximo, contexto resumido, 3 resultados web, extractos más cortos, 4 llamadas de herramientas y 650 tokens de salida por defecto.
- No se elimina ni reinicia ninguna tabla existente.


## 4.2 — Global competitive ranking
- Added a persistent all-country ranking channel and automatic message refresh.
- Added staff commands for manual point adjustments and match result recording.
- Added independent competitive points, movement history and audit logging.
- Added dynamic Top 1 role assignment and personal ranking/history commands.
- Preserved existing progression XP and migrated the database additively.


## 4.2 — Global competitive ranking

- Ranking general de todos los países con publicación que se actualiza automáticamente.
- Puntos competitivos independientes del XP de mensajes, misiones y niveles.
- Ajustes manuales y resultados de duelos registrados con auditoría e historial.
- Rol Top 1 dinámico y presentación del líder en el mensaje de bienvenida.
- Reglas configuradas: duelo limpio +100/−50; hacks comprobados −100/+100; hacks y runeo prohibidos.
- Rankings por país reservados para una fase posterior.


## 4.3 — Ranking hub structure
- `/crear_ranking_general` now creates or repairs the dedicated `🏆・VBK RANKINGS` category.
- Added global ranking, rules, competitive log and announcements channels.
- Existing global ranking channel is moved into the category instead of being duplicated.
- Rules and announcement embeds are persistent and edited on reruns.
- Match results and manual point adjustments are published to the competitive log.
- Added additive `divine_ranking_hub` metadata table; existing SQLite records remain untouched.
- Prepared the category for future country-specific ranking channels without creating those boards yet.
