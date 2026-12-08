# Registro de cierre · Implementación funcional del corte vertical A

**Commit de referencia:** `0706d31` en `main` (fusión del PR #9, cabeza `fdc904f`), más las precisiones de cierre de la rama `cierre-corte-a` (informe con notas, limitaciones y justificación; aclaración del paso 7). El investigador dio por completada la implementación funcional del corte A el 7 de diciembre de 2026.

**Entorno de verificación:** Python 3.13.18, PySD 3.15.0. La batería de conformidad del motor se ejecuta y pasa en cada corrida de la suite.

**Datos:** solo fixtures fabricados para desarrollo. No se pidió E1 ni E2 y no se accedió al mundo reservado.

## Especificaciones implementadas

| Especificación | Versión | Módulo |
| --- | --- | --- |
| Esquema del expediente | 0.2.0 | `schema/expediente.schema.json`, `buffalo_lab/validacion.py` |
| SPEC-001 Registro y admisión | 0.3.1 | `buffalo_lab/registro.py` |
| SPEC-002 Compuerta de modelos | 0.1.2 | `buffalo_lab/compuerta_modelos.py` |
| SPEC-003 Corridas y cifras | 0.3 | `buffalo_lab/ejecutor.py`, `buffalo_lab/conformidad/` |
| SPEC-005 Mundo externo | 0.2 | `buffalo_lab/mundo.py`, `buffalo_lab/contrato.py` |
| SPEC-006 Discriminabilidad | 0.3 | `buffalo_lab/analisis.py` |
| SPEC-007 Explicación mínima | 0.1.1 | `buffalo_lab/informe.py` |

## Pruebas

Suite completa (`python -m unittest discover -s tests`): **131 pruebas, OK**, sin omisiones. Validador de ejemplos (`python scripts/validate.py`): **59 casos, OK**.

| Archivo | Pruebas | Qué cubre |
| --- | --- | --- |
| `test_registro.py` | 36 | SPEC-001: A01 a A31, regresiones y persistencia |
| `test_compuerta_modelos.py` | 19 | SPEC-002: E01 a E14 y regresiones R1 a R4 |
| `test_ejecutor.py` | 19 | SPEC-003: D01 a D20 |
| `test_conformidad_pysd.py` | 2 | Batería de conformidad del motor |
| `test_analisis.py` | 22 | SPEC-006: F01 a F14 (F14 repite los casos con etiquetas intercambiadas) |
| `test_mundo.py` | 20 | SPEC-005: B01 a B15, B08b y B11b |
| `test_informe.py` | 11 | SPEC-007: G01 a G08, G03b, G09 y distinción de entregas |
| `test_corte_a.py` | 2 | Recorrido integral, pasos 1 a 7, con el mecanismo verdadero de máquina y de personal |

## Mutaciones

Cada mutación desactiva o altera una regla y se comprueba que alguna prueba falla.

| Ámbito | Detectadas | Observación |
| --- | --- | --- |
| SPEC-002 (implementación inicial) | 6 de 6 | Más 4 regresiones de la revisión retrospectiva que fallaban con el código anterior |
| SPEC-003 0.3 (R12 a R14) | 8 de 8 | La de comparación de series necesitó una jornada adicional en el fixture para llegar a R12 |
| SPEC-006 0.3 | 16 de 16 | La de plan incompleto reveló un rechazo por excepción y no por la regla; se corrigió |
| SPEC-005 0.2 | 21 de 22 | La no detectada (disponibilidad) es redundante: con conteos enteros no negativos, el balance la implica |
| SPEC-007 0.1.1 | 9 de 9 | La de cita posterior necesitó la prueba G03b |
| Correcciones de integración del PR #9 | 2 de 2 | B08b (envolvente verificada) y B11b (presupuesto por historial) fallaban con el código anterior |

## Lo que demuestra y lo que no

- **Demuestra** que el recorrido funciona de principio a fin con los contratos instalados, y que en dos mundos de prueba inventados las reglas dan los resultados que se siguen de esos mundos, comprobados de forma explícita en `tests/test_corte_a.py`.
- **El paso 7 demuestra versionado y readmisión**, no una revisión matemática sustantiva: la versión nueva del modelo solo cambia un campo declarativo (`rama`) y conserva ecuaciones, supuestos y parámetros.
- **No demuestra** nada sobre el mundo reservado ni sobre cafeterías reales. Los mundos de prueba, sus parámetros, planes, elecciones y predicciones no se reutilizan en la investigación ([procedimiento](PROCEDIMIENTO_INVESTIGACION_A.md), regla 1).
