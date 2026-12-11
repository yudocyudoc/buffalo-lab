# Delta · esquema del expediente 0.3.1 → 0.4.0

PR T2-2 (SPEC-009 0.1.1, Q2 ratificada el 11 de diciembre de 2026). Es un cambio aditivo: ningún tipo, campo ni restricción existente cambia.

## Cambio (aditivo)

| # | Elemento | Cambio |
| --- | --- | --- |
| 1 | `version_esquema` | Se agrega `0.4.0`. Un expediente con cabecera 0.2.0, 0.3.0 o 0.3.1 sigue siendo válido y no se reescribe al abrirlo |
| 2 | `elemento.tipo` | Cuatro tipos nuevos: `contrato_proyeccion`, `solicitud_lectura`, `lectura` y `proyeccion` |
| 3 | `c_contrato_proyeccion` | Pregunta, familia declarada, física, premisas físicas, operador, menú y presupuesto, todos como campos declarados |
| 4 | `c_solicitud_lectura` | Ensayo exacto, costo, región previa con su digest, predicciones por celda y regla |
| 5 | `c_lectura` | Cuerpo entregado con su sello; `z` nulo es dato ausente |
| 6 | `c_proyeccion` | Evidencia citada, presupuesto restante, resultado (con `alcance` separado del cálculo) y diseño |
| 7 | `$defs` auxiliares | `t2_premisa`, `t2_pregunta`, `t2_operador`, `t2_accion`, `t2_bloqueo`, `t2_celda`, `t2_particion`, `t2_region`, `t2_diagnostico`, `t2_exclusion`, `t2_resultado`, `t2_evaluacion_accion`, `t2_diseno` |
| 8 | Validador | Tabla `DESTINOS` con los siete campos de referencia nuevos. C23a (sello e identidad de la lectura) en los contratos del documento |

## Decisiones de diseño a revisar

1. **Nada opaco (Q2).** La semántica científica va en campos con nombre y `additionalProperties: false`, no en un `artefacto` con hash. Por eso el esquema es largo.
2. **Una premisa tiene dos campos.** `declaracion` y `estado` son campos distintos, y declarar no es verificar (Q5).
3. **Lo desconocido se escribe `null`.** El costo, `s_m` o `z` desconocidos son `null`, no cero. Un costo escrito como texto se rechaza.
4. **El cálculo y su autorización se guardan por separado.**
   - El resultado guarda el cálculo bajo la física declarada (F, E, S, `estado`).
   - `alcance.conclusion_autorizada` dice si ese cálculo autoriza la conclusión.
   - `mecanismo_identificado` es siempre `false`.
5. **La integridad de una lectura se comprueba en la entrada.** Una lectura con el sello alterado no entra al expediente: el rechazo y sus bytes quedan en la bitácora de entrada. En T2-1, el evaluador en memoria la conservaba como «integridad_fallida» sin usarla. El efecto científico es el mismo: la lectura no se usa y la solicitud queda pendiente. La diferencia es que en el expediente una entrega corrupta no ocupa la identidad, y la entrega correcta posterior se acepta.
6. **Una lectura con otro cuerpo se registra como versión nueva.** No se rechaza, para conservar las dos entregas sin sobrescribir ninguna. La proyección recibe todas las versiones y aplica la regla de T2-1: hay conflicto de identidad y no usa ninguna.

## Compatibilidad

- `examples/*.json` y los expedientes 0.2.0, 0.3.0 y 0.3.1 siguen validando (`scripts/validate.py`).
- Las únicas pruebas existentes que cambian son dos:
  - La negativa «versión de esquema desconocida» del validador. Usaba `0.4.0` como versión desconocida y ahora usa `0.5.0`.
  - La que fija la versión de los expedientes nuevos (`tests/test_registro.py`). Pasa de 0.3.1 a 0.4.0, igual que en el cambio a 0.3.1.

## Fuera de este delta

- No se cambia ningún tipo de T0/T1, ni SPEC-008, ni r3 o r4.
- No hay migración.
- No se implementan retractación o restauración, consultas históricas nuevas, soportes mínimos ni ATMS (SPEC-009 §7.7).
