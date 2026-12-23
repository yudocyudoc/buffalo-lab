# Tabla rápida contra ATMS, después de corregir

La comparación es la de [informe.md](informe.md), que examina `f0f4d52` y no se modifica. El ATMS (`prototipos/atms.py`) no se tocó y el programa no usa la comparación. Los dos métodos comparten las ecuaciones: esto comprueba la búsqueda, no si las ecuaciones describen bien el recipiente.

## Las cinco correcciones (`1cc0801`)

Los mismos 285 estados de la primera vez, con una intervención o ninguna: 105 de R01–R10 y S01–S10, y 180 problemas al azar (semillas 60000 a 60179).

| | `f0f4d52` | `1cc0801` |
|---|---:|---:|
| Afirmaciones comparadas | 1,982 | 2,405 |
| Desacuerdos de la tabla con su propio límite | 30 | **0** |
| Otros desacuerdos con el ATMS | 0 | 0 |
| «Aguanta una falla más» y cae con dos | 194 | 274 |
| «Aguanta una falla más» y cae con tres | 62 | 62 |
| Estados con explicaciones de dos fallas más, o de más, que no se listan | 131 | 131 |

En los 180 problemas al azar, cierres de la explicación por suficiencia cuando hubo una falla:

| | `f0f4d52` | `1cc0801` |
|---|---:|---:|
| Cierran por suficiencia | 31 | 19 |
| … sin que el efecto de la intervención esté determinado | 12 | **0** |

Lo que sigue sin listarse no es un error, es el precio del límite. Ahora la respuesta lo dice.

## Cuántas fallas invalidan cada afirmación (`5d6d274`)

La tabla cuenta sin límite cuántas fallas más hacen falsa cada afirmación, y la recomendación con lo que ya ocurrió. El ATMS lo calcula por otro camino, desde sus etiquetas.

| | Estados | Afirmaciones | Diferencias |
|---|---:|---:|---:|
| R01–R10 y S01–S10 | 105 | 658 | 0 |
| Problemas al azar que no se habían usado (semillas 61000 a 61059) | 60 | 540 | 0 |

Las fallas que solo pueden ocurrir al aplicar la acción no están en esta comparación: se comprueban con respuestas hechas a mano en `tests/test_nivel0_invalida.py`.

## Una cifra del primer informe que estaba mal

`informe.md` dice que en 161 de los 190 estados con decisión basta una falla más para que deje de estar asegurada. Ese número contaba fallas que valen cero: que la intervención «movió» un flujo que no se movió. Sin ellas son **121**; en los otros 69 hacen falta dos o tres. En los veinte casos lo calculó también el ATMS; en los 180 problemas al azar, solo la tabla.

## Costo

En los 285 estados, la tabla tardó 4 minutos y el ATMS completo, 2 horas y 9 minutos de cálculo, con varias corridas a la vez. Un solo problema puede tomarle más de doce minutos.
