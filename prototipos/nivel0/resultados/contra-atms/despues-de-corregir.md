# Tabla rápida contra ATMS, después de corregir

Versión examinada: `1cc0801`, con las cinco correcciones. La comparación es la misma de [informe.md](informe.md), que examina `f0f4d52` y no se modifica. El ATMS (`prototipos/atms.py`) no se tocó, y el programa no usa la comparación.

## R01–R10 y S01–S10: 105 estados con una intervención o ninguna

| | `f0f4d52` | `1cc0801` |
|---|---:|---:|
| Afirmaciones comparadas | 556 | 658 |
| Desacuerdos de la tabla con su propio límite | 8 | **0** |
| Otros desacuerdos con el ATMS | 0 | 0 |
| Afirmaciones que «aguantan una falla más» y caen con dos | 60 | 84 |
| … y caen con tres | 13 | 13 |

Lo que sigue perdiéndose no es un error, es el precio del límite, y ahora se dice en la respuesta: en 16 de los 105 estados hay explicaciones con dos fallas más, o con más, que no se listan.

## 180 problemas al azar

En curso. Son semillas distintas de las de `informe.md` (60000 a 60179).
