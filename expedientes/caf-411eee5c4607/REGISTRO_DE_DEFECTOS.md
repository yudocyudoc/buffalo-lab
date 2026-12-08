# Registro de defectos del laboratorio · Investigación caf-411eee5c4607

Defectos de Buffalo-Lab (software, contratos o documentación) que aparezcan durante la investigación. Un defecto se registra aquí y se informa al investigador; no se corrige en silencio ni en la rama de la investigación. Su corrección, si se autoriza, va en una rama de desarrollo separada.

| # | Fecha | Paso | Descripción | Efecto en la investigación | Estado |
| --- | --- | --- | --- | --- | --- |

Sin defectos registrados.

## Observaciones pendientes de investigación posterior

| # | Fecha | Paso | Observación | Estado |
| --- | --- | --- | --- | --- |
| O1 | 2026-12-07 | Plan de E1 | El costo de registrar una corrida crece con el tamaño del expediente: de unos 0,4 s por corrida al inicio a unos 2 s al final de las 700 corridas de `plan-e1@1` (805 s en total). La causa probable es que cada propuesta valida el expediente completo (SPEC-001, etapa 9), pero no se ha medido. No afecta a la corrección de los resultados. | Pendiente de investigación posterior; por decisión del investigador, no se optimiza ni se modifica el software durante el ejercicio |

## Limitaciones detectadas (no son defectos: el software cumple sus especificaciones)

| # | Fecha | Paso | Limitación | Cómo se atendió |
| --- | --- | --- | --- | --- |
| L1 | 2026-12-07 | Contraste de E2 | SPEC-006 R04 registra el estado de cada hipótesis y la desviación del mejor conjunto de parámetros, pero no el conjunto completo de combinaciones compatibles. | Se calculó en `sesiones/sesion_08_e2.py` con el mismo criterio de R04 (`_desviacion`, tolerancia 0) y se guardó en `sesion_08_resultado.json`; no está en el expediente |
| L3 | 2026-12-07 | Envolventes de plan-e2 | La envolvente de SPEC-006 es el intervalo [mínimo, máximo] de las corridas. Con dos clases de holgura, la hipótesis que responde a la intervención produce dos grupos estrechos (por ejemplo, [50, 51] y [76, 89] en Δentregados_total), y el intervalo [50, 89] incluye un hueco (52 a 75) que ninguna combinación explorada produce. Con intervalos cerrados (SPEC-005 R13), un delta en el hueco contaría como «compatible» aunque no lo reproduzca ninguna combinación explorada. | Se documenta en la comparación de la sesión 12 y en la recomendación; no se modifica el software |
| L4 | 2026-12-07 | Experimento | El contraste automático de SPEC-005 R13 compara el delta con los intervalos, pero no comprueba si la jornada 6 tuvo demanda suficiente para formar cola. Sin cola, Δ = 0 también bajo PER, y R13 declararía «MAQ compatible, PER contradicha, discriminante» sin que el resultado discrimine. | Criterio de interpretación (a) registrado en `exp-01` antes de E4: sin cola en el brazo de referencia, Δ = 0 se registra como indeterminado. No se modifica el software |
| L2 | 2026-12-07 | Contraste de E2 | Las envolventes de SPEC-006 deben cubrir el plan completo (R07), así que no pueden restringirse al subconjunto compatible de `plan-e1@1`. Restringirlas exige un plan nuevo con supuestos calibrados, que cuenta como calibración dentro de la muestra. | Se propone `plan-e2` (borrador) sin modificar el software |

## Incidencias del entorno (no son defectos del laboratorio)

| Fecha | Descripción |
| --- | --- |
| 2026-12-07 | La etiqueta `corte-a-v1` (commit `c95babe`) existe localmente, pero no se pudo publicar: el push de etiquetas se corta y la API de GitHub para crear etiquetas devuelve 403 en esta sesión. |
