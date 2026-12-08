# Registro de defectos del laboratorio · Investigación caf-411eee5c4607

Defectos de Buffalo-Lab (software, contratos o documentación) que aparezcan durante la investigación. Un defecto se registra aquí y se informa al investigador; no se corrige en silencio ni en la rama de la investigación. Su corrección, si se autoriza, va en una rama de desarrollo separada.

| # | Fecha | Paso | Descripción | Efecto en la investigación | Estado |
| --- | --- | --- | --- | --- | --- |

Sin defectos registrados.

## Observaciones pendientes de investigación posterior

| # | Fecha | Paso | Observación | Estado |
| --- | --- | --- | --- | --- |
| O1 | 2026-12-07 | Plan de E1 | El costo de registrar una corrida crece con el tamaño del expediente: de unos 0,4 s por corrida al inicio a unos 2 s al final de las 700 corridas de `plan-e1@1` (805 s en total). La causa probable es que cada propuesta valida el expediente completo (SPEC-001, etapa 9), pero no se ha medido. No afecta a la corrección de los resultados. | Pendiente de investigación posterior; por decisión del investigador, no se optimiza ni se modifica el software durante el ejercicio |

## Incidencias del entorno (no son defectos del laboratorio)

| Fecha | Descripción |
| --- | --- |
| 2026-12-07 | La etiqueta `corte-a-v1` (commit `c95babe`) existe localmente, pero no se pudo publicar: el push de etiquetas se corta y la API de GitHub para crear etiquetas devuelve 403 en esta sesión. |
