# VBK Competitive — Ranking global

## Puntaje

| Resultado registrado por staff | Vencedor | Otro integrante |
|---|---:|---:|
| Duelo limpio | +100 PTS | −50 PTS |
| Hacks comprobados | −100 PTS | +100 PTS |

El saldo mínimo es 0. Si alguien tiene 20 puntos y recibe una resta de 50, se aplican −20 y queda en 0.

Los puntos competitivos no son el XP de actividad. Los niveles, mensajes y misiones siguen usando `xp`; el ranking global usa `rank_points`. Los duelos limpios registrados por el sistema existente también conservan sus recompensas de progreso: +35 XP al ganador y +15 XP al otro participante. Esos XP no alteran `rank_points`. Un integrante que empieza con nivel o XP previo comienza con 0 puntos competitivos y el staff puede asignarle una base inicial con `/actualizar_rank`.

## Comandos

- `/crear_ranking_general`: crea o recupera la categoría `🏆・VBK RANKINGS` y los canales `🏆・ranking-general`, `📜・reglas-ranking`, `⚔️・registro-competitivo` y `📢・novedades-ranking`, publica/actualiza sus paneles y prepara el rol `👑┃Top 1`. Es idempotente: se puede ejecutar de nuevo sin duplicar recursos.
- `/actualizar_rank miembro operacion cantidad motivo`: cambia los puntos del miembro mencionado. La operación es un selector entre Sumar puntos y Restar puntos. El motivo es obligatorio.
- `/registrar_duelo ganador perdedor resultado observacion`: registra el encuentro y aplica automáticamente los puntos del resultado.
- `/mi_posicion`: consulta puesto, puntos, victorias y derrotas.
- `/historial_rank [miembro]`: consulta movimientos. Los miembros ven su propio historial; staff puede consultar a terceros.

## Automatización

La publicación del canal general se edita al cambiar el balance. Los duelos validados y ajustes manuales se publican en `⚔️・registro-competitivo`; el reglamento queda fijado en `📜・reglas-ranking` y el panel informativo en `📢・novedades-ranking`. El liderazgo se calcula por puntos, luego por victorias y finalmente por ID de usuario como desempate estable. DIOS sincroniza el rol Top 1 con el primer puesto. Cuando un nuevo integrante entra, el mensaje de bienvenida muestra al líder actual o anuncia que el puesto está libre.

## Reglas

Hacks y runeo están prohibidos. Solo el staff registra un caso como “Hacks comprobados”. No se fija una penalización numérica para runeo en esta versión porque esa sanción no fue definida en las reglas iniciales; el staff puede documentarla con un ajuste manual.

## Próxima fase

Los tableros por país no se activan todavía. La categoría central queda preparada para alojarlos en el futuro; la tabla de configuración ya usa `scope_key`, por lo que se podrán crear ámbitos nacionales después sin duplicar el ranking global.

### Comando rápido de puntos
`/rank_general miembro:@usuario operacion:dar cantidad:100` suma puntos.
`/rank_general miembro:@usuario operacion:menos cantidad:50` resta puntos.
El motivo es opcional; si se omite, DIOS guarda un motivo automático. Solo staff con permiso Administrar servidor puede usarlo. El comando anterior `/actualizar_rank` se conserva por compatibilidad.
