# Comandos de VBK DIVINE SYSTEM

## Miembros

| Comando | Función | Visibilidad |
|---|---|---|
| `/panel_divino` | Centro personal con botones a perfil, misiones y ranking | Privado |
| `/perfil_divino` | Tu perfil DIVINE | Privado |
| `/perfil_divino miembro` | Consulta el perfil de otro miembro; requiere permiso administrativo | Privado |
| `/misiones_divinas` | Muestra misiones diarias y progreso | Privado |
| `/ranking_divino` | Ranking general por XP | Público |
| `/conversar` | Abre o recupera tu hilo privado con DIOS | Privado |

## Staff / administración

| Comando | Función | Requisito |
|---|---|---|
| `/recompensar_vbk miembro cantidad motivo` | Otorga 1–250 XP por una contribución verificable | Owner o Administrar servidor |
| `/publicar_reclutamiento_vbk enlace` | Publica el panel y guarda la invitación oficial | Owner o Administrar servidor |
| `/divine_estado` | Métricas del módulo DIVINE | Owner o Administrar servidor |
| `/asignar_enfrentamiento` | Programa el enfrentamiento | Staff según DIOS |
| `/registrar_victoria` | Cierra un enfrentamiento y entrega XP | Staff según DIOS |
| `/inscribirse_evento` | Inscripción a un evento y progreso de misión | Miembro |

## Comandos heredados

Se conservan, entre otros: `/armar_server`, `/actualizar_embeds`, `/crear_guia_staff`, `/crear_guia_roles`, `/crear_guia_comandos`, `/panel_dios`, `/activar_dios`, `/preguntar`, `/buscar`, `/dios_memoria`, `/dios_staff`, `/identidad`, `/vincular_roblox`, `/mi_estadistica`, `/seguridad_estado`, `/postulaciones`, `/resolver_postulacion`, `/historial_combate`, `/inscribirse_evento`, `/salir_evento`, `/cancelar_evento`, `/ver_inscriptos_evento`, `/base_datos`, `/exportar_registros`, `/dios_estado` y `/publicar_actualizacion_dios` (comunicado DIVINE).

Discord muestra los comandos según la sincronización del árbol y los permisos de la cuenta.


## Ranking competitivo global (4.3)

- `/crear_ranking_general` — crea/recupera la categoría `🏆・VBK RANKINGS`, el canal general, el reglamento, el registro competitivo, las novedades y el rol automático Top 1.
- `/actualizar_rank miembro operacion cantidad motivo` — staff suma o resta puntos competitivos a una persona mencionada.
- `/registrar_duelo ganador perdedor resultado observacion` — staff registra un duelo limpio o un caso de hacks comprobados y aplica las reglas de puntos.
- `/mi_posicion` — consulta el propio puesto y puntaje.
- `/historial_rank [miembro]` — consulta los últimos movimientos propios; el staff puede consultar a otro integrante.

Reglas: duelo limpio, ganador +100 / perdedor -50; hacks comprobados, ganador -100 / perdedor +100. Hacks y runeo están prohibidos. El saldo de puntos no puede quedar por debajo de cero. Los puntos competitivos se guardan separados del XP de actividad y niveles.

### Comando rápido de puntos
`/rank_general miembro:@usuario operacion:dar cantidad:100` suma puntos.
`/rank_general miembro:@usuario operacion:menos cantidad:50` resta puntos.
El motivo es opcional; si se omite, DIOS guarda un motivo automático. Solo staff con permiso Administrar servidor puede usarlo. El comando anterior `/actualizar_rank` se conserva por compatibilidad.
