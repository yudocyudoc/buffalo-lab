# Registro de defectos del laboratorio · Investigación caf-411eee5c4607

Defectos de Buffalo-Lab (software, contratos o documentación) que aparezcan durante la investigación. Un defecto se registra aquí y se informa al investigador; no se corrige en silencio ni en la rama de la investigación. Su corrección, si se autoriza, va en una rama de desarrollo separada.

| # | Fecha | Paso | Descripción | Efecto en la investigación | Estado |
| --- | --- | --- | --- | --- | --- |
| 1 | 2026-12-08 | Informe (SPEC-007) | `informe.generar`, sección 4: toda decisión vigente cuya procedencia cite una evaluación se rotula «Necesidad de información», sin mirar su clase ni si la evaluación es de E4. `dec-disposicion-e4@1` (disposición tras E4, derivada de `eval-e4-*`) aparece en la sección 4 del informe `fuente-informe-r877-comentado@1` como «Necesidad de información (persona/investigador)». La cita y el enunciado son correctos; el rótulo y la sección no. | No cambia ninguna cifra, contraste ni disposición; la sección 7 muestra bien `hip-per@2` → `hip-per@3` (suspendida). El informe se registró sin editar su salida; quien lo lea debe tomar esa línea como la decisión de disposición. | Abierto; corrección, si se autoriza, en una rama de desarrollo separada |
| 2 | 2026-12-08 | Informe (SPEC-007) | Defectos de formato de las plantillas: (a) cuando un enunciado termina en punto, la plantilla añade otro y quedan dos («..»); (b) los párrafos del comentario se escriben como líneas «> » consecutivas sin línea en blanco, de modo que un visor de Markdown los une en un solo párrafo. | Solo legibilidad; el contenido y las citas están completos. | Abierto |

## Observaciones pendientes de investigación posterior

| # | Fecha | Paso | Observación | Estado |
| --- | --- | --- | --- | --- |
| O1 | 2026-12-07 | Plan de E1 | El costo de registrar una corrida crece con el tamaño del expediente: de unos 0,4 s por corrida al inicio a unos 2 s al final de las 700 corridas de `plan-e1@1` (805 s en total). La causa probable es que cada propuesta valida el expediente completo (SPEC-001, etapa 9), pero no se ha medido. No afecta a la corrección de los resultados. | Pendiente de investigación posterior; por decisión del investigador, no se optimiza ni se modifica el software durante el ejercicio |

## Limitaciones detectadas (no son defectos: el software cumple sus especificaciones)

| # | Fecha | Paso | Limitación | Cómo se atendió |
| --- | --- | --- | --- | --- |
| L1 | 2026-12-07 | Contraste de E2 | SPEC-006 R04 registra el estado de cada hipótesis y la desviación del mejor conjunto de parámetros, pero no el conjunto completo de combinaciones compatibles. | Se calculó en `sesiones/sesion_08_e2.py` con el mismo criterio de R04 (`_desviacion`, tolerancia 0) y se guardó en `sesion_08_resultado.json`. Actualizado el 2026-12-08: el análisis complementario ya está incorporado al expediente como artefacto de `analisis-compatibilidad-e2@2` (SHA-256 034b77f4…2657); la limitación del software se mantiene |
| L3 | 2026-12-07 | Envolventes de plan-e2 | La envolvente de SPEC-006 es el intervalo [mínimo, máximo] de las corridas. Con dos clases de holgura, la hipótesis que responde a la intervención produce dos grupos estrechos (por ejemplo, [50, 51] y [76, 89] en Δentregados_total), y el intervalo [50, 89] incluye un hueco (52 a 75) que ninguna combinación explorada produce. Con intervalos cerrados (SPEC-005 R13), un delta en el hueco contaría como «compatible» aunque no lo reproduzca ninguna combinación explorada. | Se documenta en la comparación de la sesión 12 y en la recomendación; no se modifica el software |
| L4 | 2026-12-07 (corregida a las 23:45) | Experimento | El contraste automático de SPEC-005 R13 compara el delta con los intervalos, pero no comprueba si la métrica podía discriminar en la jornada observada. Por conservación de pedidos, Δentregados_total = pendientes_final_ref − pendientes_final_int: si el brazo de referencia termina sin pendientes, ambos brazos entregan todo lo aceptado y Δ = 0 incluso bajo PER, aunque se haya formado cola durante la jornada. La primera redacción (formación de cola durante la jornada) era insuficiente; la corrigió el investigador. | Criterios (a) y (b) de `exp-01@3`, definidos antes de E4: Δ = 0 sin pendientes finales en la referencia es no discriminante; Δ = 0 con pendientes finales es evidencia favorable a MAQ, condicionada a la reproducción de la referencia y a los supuestos. No se modifica el software |
| L2 | 2026-12-07 | Contraste de E2 | Las envolventes de SPEC-006 deben cubrir el plan completo (R07), así que no pueden restringirse al subconjunto compatible de `plan-e1@1`. Restringirlas exige un plan nuevo con supuestos calibrados, que cuenta como calibración dentro de la muestra. | Se propone `plan-e2` (borrador) sin modificar el software. Actualizado el 2026-12-08: `plan-e2@1` se registró y se ejecutó (100 corridas formales: 20 de reproducción y 80 de predicción), con envolventes de plan completo; la limitación del software se mantiene |
| L5 | 2026-12-08 | Interpretación de E4 | La colimitación (capacidades de máquina y de personal iguales), excluida del espacio de hipótesis por decisión del investigador (desigualdades estrictas), y MAQ son observacionalmente equivalentes bajo la intervención PER realizada: en ambos casos Δentregados_total = 0. E4 muestra que el aumento de personal no cambia el servicio; no mide la capacidad de máquina. La atribución positiva a la máquina depende del espacio de hipótesis declarado. | Registrada en la justificación de `dec-disposicion-e4@1`; la preferencia por MAQ se declara condicionada a ese espacio |

## Desviaciones metodológicas

| # | Fecha | Paso | Desviación | Tratamiento |
| --- | --- | --- | --- | --- |
| D1 | 2026-12-08 | Análisis de E4 (sesión 17b) | Las cuatro simulaciones de `sesiones/sesion_17b_analisis.py` (mod-maq@6 y mod-per@6, capacidad 3, holgura 1 y 2, intervención PER, aceptados de E4) se ejecutaron directamente con PySD, fuera del procedimiento formal de planes y corridas de SPEC-003 y SPEC-006. Usaron los artefactos registrados (hashes verificados) y los parámetros de plan-e2@1, pero no pasaron por el ejecutor ni por sus compuertas. | Se conservan como análisis complementario posterior a E4, en `sesion_17b_resultado.json`, sin admisión del ejecutor y sin registrar retroactivamente su procedencia en el expediente. El investigador reprodujo sus conclusiones con el balance discreto de las observaciones liberadas. La capacidad efectiva propuesta en `sup-capacidad-efectiva-referencia@1` se apoya en ese balance, no en estas simulaciones |

## Incidencias del entorno (no son defectos del laboratorio)

| Fecha | Descripción |
| --- | --- |
| 2026-12-07 | La etiqueta `corte-a-v1` (commit `c95babe`) existe localmente, pero no se pudo publicar: el push de etiquetas se corta y la API de GitHub para crear etiquetas devuelve 403 en esta sesión. |
