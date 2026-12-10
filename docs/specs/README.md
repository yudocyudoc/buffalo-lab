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
| [SPEC-001](SPEC-001-registro-y-admision.md) | Registro y admisión del expediente | 1 a 7 | Aprobada 0.3.2 (C16–C18, PR 2 de T0/T1); implementación mínima en `buffalo_lab/registro.py` |
| [SPEC-005](SPEC-005-mundo-externo.md) | Interfaz con el mundo sintético externo (absorbe SPEC-004) | 1, 3, 4, 5, 6 | Aprobada 0.2; implementación mínima en `buffalo_lab/mundo.py` |
| [SPEC-003](SPEC-003-corridas-y-cifras.md) | Corridas locales con PySD, modelo pareado y contrato C5 | 2, 4, 5 | Aprobada 0.3.1 (serie con brazo, aditivo, PR 5 de T0/T1); implementación mínima en `buffalo_lab/ejecutor.py` |
| [SPEC-002](SPEC-002-compuerta-de-modelos.md) | Compuerta mínima de modelos | 2 | Aprobada 0.1 (precisiones 0.1.2); implementación mínima en `buffalo_lab/compuerta_modelos.py` |
| [SPEC-006](SPEC-006-discriminabilidad.md) | Discriminabilidad, envolventes y contraste de reproducción | 4, 5 | Aprobada 0.4 (cambios a–c implementados en el PR 3 de T0/T1; d y e en el PR 5); implementación mínima en `buffalo_lab/analisis.py` |
| [SPEC-007](SPEC-007-explicacion-minima.md) | Explicación mínima de lo aprendido | 7 | Aprobada 0.1.1; implementación mínima en `buffalo_lab/informe.py` |
| [SPEC-008](SPEC-008-adjudicacion-con-alcance.md) | Adjudicación con alcance (T0/T1): compromiso científico y siete evaluaciones | Corrige 4, 6 y 7; prepara el corte B | Borrador 0.2.3 para revisión (correcciones de la auditoría AST-PR6, pendientes de implementar; [matriz de cambios para el oráculo r4](../propuestas/T0_T1_CAMBIOS_0.2.3.md)); oráculo independiente en [`oraculo/spec008_t0_t1`](../../oraculo/spec008_t0_t1/); implementación en curso en `buffalo_lab/adjudicacion.py`: compromiso estructurado, E1–E3, cobertura de filas y momentos (PR 4 de T0/T1); planes de diagnóstico, E4 y E5 como componente en `buffalo_lab/diagnostico.py` (PR 5), con E5 registrado, E6 y E7 en el PR 6 ([propuesta](../propuestas/PROPUESTA_T0_T1.md), [regresiones](../propuestas/T0_T1_REGRESIONES.md), [trazabilidad](../propuestas/T0_T1_TRAZABILIDAD.md), [deltas](../propuestas/deltas/)) |

SPEC-004 no se escribirá: su contenido quedó en SPEC-005, porque el custodio ya sella la solicitud.
