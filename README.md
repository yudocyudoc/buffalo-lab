# buffalo-lab

Especificación del expediente de investigación de Buffalo-MX.

El documento rector es *Buffalo-MX — Arquitectura de investigación*. Este repositorio contiene, por ahora, solo especificación: el esquema del expediente, los contratos que el esquema no puede expresar y ejemplos sintéticos que lo ejercitan. No contiene motores, agentes ni runtime.

## Reglas del repositorio

- Los repositorios existentes (buffalo-01, igc-modular, mathematical-foundations) no se fusionan aquí. Se conectarán con adaptadores.
- Una pieza de otro repositorio entra solo cuando el corte vertical la necesita, con sus pruebas y con su procedencia (repositorio y commit de origen).
- El lenguaje del runtime no está decidido. El esquema es JSON Schema para no depender de él.

## Contenido

| Ruta | Qué es |
| --- | --- |
| `docs/CORTE_VERTICAL_A.md` | Recorrido funcional del primer corte vertical; las especificaciones se subordinan a él |
| `docs/specs/` | Especificaciones de capacidades, con sus reglas e índice |
| `docs/ESQUEMA_EXPEDIENTE.md` | Decisiones de diseño del esquema, contratos fuera del esquema y preguntas abiertas |
| `schema/expediente.schema.json` | Esquema del expediente, JSON Schema 2020-12 |
| `examples/cafeteria-a-minimo.json` | Expediente sintético mínimo del caso A de la cafetería; todos sus valores son ficticios |
| `scripts/validate.py` | Valida los ejemplos contra el esquema |

## Validar los ejemplos

En PowerShell o en cualquier terminal con Python 3.10 o posterior:

```powershell
python -m pip install jsonschema
python scripts/validate.py
```
