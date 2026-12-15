# Arquitectura VBK DIVINE SYSTEM

```text
Discord / Usuarios
       |
       v
DIOS 3.1 — ai_core.py
       |---- Groq API (razonamiento conversacional)
       |---- Tavily (búsqueda web)
       |---- ai_memory.py (memoria por miembro)
       |---- ai_actions.py (herramientas sujetas a permisos Discord)
       |
       +---- divine_system.py
                |---- Perfiles / XP / niveles
                |---- Misiones diarias / insignias
                |---- Resultados competitivos verificados por staff
                |---- Invitaciones solicitadas voluntariamente
       |
       v
storage.py — SQLite existente + tablas DIVINE aditivas
       |
       v
Railway Volume: /app/data/dios.sqlite3

Web Panel opcional: web_panel.py + OAuth2 Discord + HTTPS
```

## Límites de confianza

- El rango se obtiene de Discord, nunca del texto del usuario.
- Las herramientas administrativas vuelven a comprobar permisos del actor y del bot.
- Los resultados competitivos solo generan XP cuando el staff finaliza un enfrentamiento existente.
- El ID del enfrentamiento tiene una restricción única en `divine_competitive_awards`, evitando recompensas duplicadas.
- La IA mantiene memoria individual por miembro; el progreso DIVINE se mantiene separado de la memoria conversacional.
- El reclutamiento muestra una presentación privada en Discord a pedido del integrante y una página externa con enlace voluntario; no envía mensajes promocionales por MD.

## Persistencia y migraciones

`init_db()` conserva las tablas históricas. `init_divine_db()` crea únicamente las tablas `divine_*` con `CREATE TABLE IF NOT EXISTS`. No hay instrucciones `DROP`, truncados ni reemplazos de la base existente.
