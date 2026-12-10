# Delta · Esquema del expediente 0.3.0 → 0.3.1

Borrador documental, 10 de diciembre de 2026. Lo exige [SPEC-008 0.2.3](../../specs/SPEC-008-adjudicacion-con-alcance.md), R11a y sección 7 (decisión D1 tras la auditoría AST-PR6). Este documento no modifica `schema/expediente.schema.json`: el cambio se aplica en la implementación consolidada de la 0.2.3, dentro del PR 21.

## Cambio (aditivo)

| # | Cambio | Motivo |
| --- | --- | --- |
| S4 | `c_decision.clase` admite `justificacion_matematica`. Una decisión de esa clase lleva el enunciado matemático que hace informativa una condición (por ejemplo, la identidad Δentregados_total = pendientes_final_ref − pendientes_final_int de G05) | SPEC-008 R11a: acreditación documental de la justificación con un elemento específico, que no puede ser una decisión de otra clase, en particular la que registra un compromiso (AST-PR6 H3b) |

## Compatibilidad

Es un valor nuevo de una enumeración. Un expediente válido con 0.3.0 sigue siéndolo con 0.3.1 y se abre con la misma revisión y el mismo hash de estado (SPEC-008 R18). El elemento `justificacion` del ATMS (antecedentes y consecuente) no se usa para esto, porque no representa un enunciado matemático.

## Fuera de este delta

El esquema del **compromiso** pasa a 0.2.0 dentro de SPEC-008: alcance de la justificación estructurado (`via`, `agregado`, `descripcion`) y premisas declaradas como objetos `{premisa, declaracion: asumida | a_verificar}`. Ese esquema no forma parte del expediente.
