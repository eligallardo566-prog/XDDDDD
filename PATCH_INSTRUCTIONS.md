# VBK DIVINE SYSTEM — Patch de contexto de miembros y roles

Este parche actualiza únicamente los módulos relacionados con:

- Consultas sobre integrantes mediante una mención real `@usuario`.
- Contexto de miembros a partir de roles, progreso DIVINE, victorias, torneos/eventos creados, equipos, propuestas, acciones públicas no destructivas hechas mediante DIOS y aportes documentados por el staff.
- Separación de datos públicos y detalles ampliados para staff.
- Eliminación de roles solo mediante una mención real `@rol`, permiso `Administrar roles`, validación de jerarquía y confirmación interactiva.
- Comando de staff `/registrar_aporte` para dejar constancia de aportes que no están registrados en partidas, eventos u operaciones de DIOS.

## Instalación

1. Descargá el ZIP del parche.
2. Extraé su contenido.
3. Copiá y reemplazá los archivos conservando las carpetas:
   - `ai_core.py`
   - `ai_actions.py`
   - `ai_prompts.py`
   - `ai_member_context.py` (nuevo)
   - `divine_system.py`
   - `tests/test_ai_reference_logic.py`
   - `tests/test_divine_logic.py`
4. `PATCH_INSTRUCTIONS.md` es documentación; podés subirlo también.
5. Hacé Commit changes en GitHub y revisá el despliegue de Railway.

No hace falta cambiar variables de entorno ni borrar o recrear la base de datos. Al iniciar, `init_divine_db()` crea la tabla `divine_member_contributions` si todavía no existe; las tablas anteriores no se eliminan.

## Consultar por una persona

En el hilo privado de DIOS, preguntá incluyendo la mención de Discord, por ejemplo:

`¿Qué aportes hizo <@ID_DEL_MIEMBRO> por VBK?`

Discord reemplazará el ejemplo por la mención seleccionable del integrante. Sin `@usuario`, DIOS pedirá identificar a la persona para evitar confundir nombres iguales.

## Registrar aportes no automatizados

Un integrante con permiso Administrar servidor (o el dueño del servidor) puede usar:

`/registrar_aporte miembro: @usuario titulo: ... descripcion: ...`

Ingresá solo aportes públicos, concretos y verificables. No agregues datos privados, sanciones, evaluaciones internas ni información personal.

## Eliminar un rol

En el hilo de DIOS, un miembro autorizado puede escribir `Eliminá el rol @NombreDelRol`. DIOS mostrará una confirmación. El rol solo se elimina después de presionar **Confirmar eliminación** y volver a validar permisos y jerarquía. Roles administrados, `@everyone`, roles fuera del alcance del bot y roles con permiso Administrador quedan protegidos para todos salvo el dueño del servidor, sujeto a la jerarquía.

## Límites de los registros

DIOS puede responder con hechos que existan en las tablas actuales o en aportes documentados. Las actividades históricas que nunca se registraron en la base de datos no se pueden reconstruir automáticamente ni deducir a partir del nombre o del rango de alguien. Para esas contribuciones, usá `/registrar_aporte`.
