# Especificaciones

Cada capacidad de Buffalo-MX se especifica antes de implementarse. Una especificación dice qué debe hacer la capacidad y cómo se comprueba, no cómo se programa ni en qué lenguaje.

## Reglas

1. **Una especificación por capacidad.** Si una especificación necesita a otra, la cita por su número; no la repite.
2. **Cada requisito es comprobable.** Lleva un identificador (`SPEC-001-R03`), se redacta con *debe* o *no debe*, y tiene al menos un criterio de aceptación que lo verifica.
3. **Trazabilidad.** Cada requisito indica de qué principio del documento de arquitectura o de qué contrato del esquema proviene.
4. **Alcance explícito.** Toda especificación lista lo que deja fuera y a qué especificación futura le corresponde.
5. **Sin código antes de la aprobación.** Una especificación pasa por *borrador*, *en revisión* y *aprobada*. Solo una aprobada autoriza implementación, y la implementación debe superar sus criterios de aceptación.
6. **Los cambios a una especificación aprobada** se hacen con una versión nueva de la especificación y una nota de qué cambió y por qué.

## Índice

| Número | Capacidad | Estado |
| --- | --- | --- |
| [SPEC-001](SPEC-001-registro-y-admision.md) | Registro y admisión del expediente | Borrador |

## Especificaciones previstas

Orden tentativo; puede cambiar cuando se diseñe el corte vertical A.

| Número | Capacidad | Depende de |
| --- | --- | --- |
| SPEC-002 | Compuertas de admisión de modelos (integridad computacional y compatibilidad con la especificación) | SPEC-001 |
| SPEC-003 | Corridas y cifras simuladas: registro de corridas y contrato C5 | SPEC-001 |
| SPEC-004 | Experimentos, predicciones y sellado: contrato C6 y custodia | SPEC-001 |
| SPEC-005 | Mundo sintético oculto del corte vertical A y su custodia | SPEC-004 |
