# Especificaciones

Cada capacidad de Buffalo-MX se especifica antes de implementarse. Una especificación dice qué debe hacer la capacidad y cómo se comprueba, no cómo se programa ni en qué lenguaje.

## Reglas

1. **Una especificación por capacidad.** Si una especificación necesita a otra, la cita por su número; no la repite.
2. **Cada requisito es comprobable.** Lleva un identificador (`SPEC-001-R03`), se redacta con *debe* o *no debe*, y tiene al menos un criterio de aceptación que lo verifica.
3. **Trazabilidad.** Cada requisito indica de qué principio del documento de arquitectura o de qué contrato del esquema proviene.
4. **Alcance explícito.** Toda especificación lista lo que deja fuera y a qué especificación futura le corresponde.
5. **Sin código antes de la aprobación.** Una especificación pasa por *borrador*, *en revisión* y *aprobada*. Solo una aprobada autoriza implementación, y la implementación debe superar sus criterios de aceptación.
6. **Los cambios a una especificación aprobada** se hacen con una versión nueva de la especificación y una nota de qué cambió y por qué.
7. **Subordinación al corte vertical.** Cada especificación dice qué pasos de [`CORTE_VERTICAL_A.md`](../CORTE_VERTICAL_A.md) permite completar.
8. **Complejidad justificada.** La complejidad de cada componente debe estar justificada por una necesidad de investigación, no por la posibilidad de que algún día resulte útil. Lo que ningún paso del corte necesita se difiere.

## Índice

| Número | Capacidad | Pasos del corte A | Estado |
| --- | --- | --- | --- |
| [SPEC-001](SPEC-001-registro-y-admision.md) | Registro y admisión del expediente | 1 a 7 | Aprobada 0.3; implementación mínima en `buffalo_lab/registro.py` |

## Especificaciones previstas

En el orden de `CORTE_VERTICAL_A.md`; puede cambiar.

| Número | Capacidad | Pasos del corte A |
| --- | --- | --- |
| SPEC-005 | Mundo sintético oculto y entrega de sus datos | 3, 6 |
| SPEC-003 | Corridas y cifras simuladas, contrato C5 | 2, 4 |
| SPEC-002 | Compuertas de admisión de modelos y vía de formulación | 2 |
| Sin número | Análisis de discriminabilidad | 4 |
| SPEC-004 | Predicciones, limitado a lo que necesita el paso 5 | 5 |
| Sin número | Explicación de lo aprendido | 7 |
