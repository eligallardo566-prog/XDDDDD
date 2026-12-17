# Arquitectura VBK DIVINE SYSTEM 4.3

```text
Discord / Usuarios
       |
       v
DIOS CORE — ai_core.py
       |---- Groq API (razonamiento conversacional)
       |---- Tavily (búsqueda web)
       |---- ai_memory.py (memoria individual)
       |---- ai_actions.py (herramientas sujetas a permisos)
       |
       +---- divine_system.py
                |---- Perfiles, XP de progreso, niveles e insignias
                |---- Misiones y actividad
                |---- Puntos competitivos independientes (rank_points)
                |---- Registro de duelos y movimientos de puntos
                |---- Hub de rankings: categoría + ranking general + reglas + registro + novedades
                |---- Ranking global persistente y rol automático Top 1
                |---- Reclutamiento voluntario
       |
       v
storage.py — SQLite existente + migraciones DIVINE aditivas
       |---- divine_profiles.xp: progreso, mensajes y misiones
       |---- divine_profiles.rank_points: clasificación competitiva
       |---- divine_rank_transactions: historial del ranking
       |---- divine_ranking_boards: canal y mensaje del ranking general
       |---- divine_ranking_hub: categoría y canales auxiliares persistentes
       |---- divine_competitive_awards: protección contra doble registro
       |
       v
Railway Volume: /app/data/dios.sqlite3

Web Panel opcional: web_panel.py + OAuth2 Discord + HTTPS
```

## Ranking competitivo

- El ranking general reúne a todos los países en una sola tabla. Los tableros nacionales quedan para una fase posterior.
- El puntaje se guarda en `rank_points`, separado del XP de mensajes, misiones y niveles.
- Duelo limpio: ganador +100 puntos y perdedor −50 puntos.
- Hacks comprobados: ganador −100 puntos y perdedor +100 puntos, según el resultado registrado por el staff.
- Los hacks y el runeo están prohibidos. Esta versión deja registrada la regla; no inventa una sanción numérica para runeo, que puede documentarse y ajustarse por staff.
- Un saldo nunca baja de cero. Cada cambio deja una fila en `divine_rank_transactions`.
- `/crear_ranking_general` configura de forma idempotente la categoría `🏆・VBK RANKINGS`, los cuatro canales base y sus publicaciones. DIOS actualiza el ranking y registra resultados/ajustes automáticamente.
- El rol `👑┃Top 1` se asigna al líder y se traslada cuando cambia el primer puesto.
- `/actualizar_rank` permite sumar o restar puntos a un miembro mencionado, con motivo obligatorio y auditoría.
- `/registrar_duelo` guarda el tipo de resultado, vencedor, participante contrario y observación del staff.

## Límites de confianza

- Los comandos de puntuación requieren permiso de Administrar servidor o ser propietario del servidor.
- DIOS requiere Administrar canales y Administrar roles para crear el tablero y gestionar el rol Top 1.
- DIOS no verifica automáticamente el resultado dentro de Roblox; el staff registra el enfrentamiento.
- El ID de enfrentamiento es único para evitar duplicar un resultado ya registrado.
- El ranking no se altera por spam de mensajes, misiones ni recompensas de progreso, porque esos valores viven en `xp`, no en `rank_points`.
- El reclutamiento solo responde a solicitudes voluntarias; no envía mensajes promocionales masivos.

## Persistencia y migraciones

`init_divine_db()` crea tablas nuevas con `CREATE TABLE IF NOT EXISTS` y agrega las columnas `rank_points` y `hacks_detected` cuando faltan. No elimina tablas, no trunca registros y no recrea el archivo SQLite existente. Mantener el volumen `/app/data` es obligatorio para conservar los datos del servidor.
