# buffalo-lab

Especificación del expediente de investigación de Buffalo-MX.

El documento rector es *Buffalo-MX — Arquitectura de investigación*. Este repositorio contiene el esquema del expediente, las especificaciones de capacidades, ejemplos sintéticos y la implementación mínima del registro del expediente (SPEC-001): un registro local y persistente, en un solo proceso, sin servicios. No contiene motores, agentes ni despliegues.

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
| `buffalo_lab/validacion.py` | Validación estructural: esquema y contratos C1 a C3 y C12 a C15 |
| `buffalo_lab/registro.py` | Registro local del expediente según SPEC-001 v0.3 |
| `tests/test_registro.py` | Criterios de aceptación A01 a A31 de SPEC-001 |
| `buffalo_lab/conformidad/` | Batería de conformidad de PySD: semántica pública del contrato y modelo pareado de prueba |
| `buffalo_lab/compuerta_modelos.py` | Compuerta mínima de modelos según SPEC-002 (se instala con `instalar(registro)`) |
| `tests/test_compuerta_modelos.py` | Criterios de aceptación E01 a E14 de SPEC-002 |
| `buffalo_lab/ejecutor.py` | Ejecutor local de corridas según SPEC-003 v0.2 |
| `tests/test_ejecutor.py` | Criterios de aceptación D01 a D14 de SPEC-003 |
| `tests/test_conformidad_pysd.py` | Conformidad temporal de PySD (requiere `pip install pysd`) |
| `prototipos/inferencia/` | Prototipo de SPEC-010: biblioteca de piezas e inferencia inversa; requiere numpy y scipy |
| `prototipos/contratacion/` | Primera investigación completa: ¿conviene contratar para las horas pico? Requiere numpy |
| `scripts/validate.py` | Valida los ejemplos y ejecuta las pruebas del validador |

## Validar los ejemplos

En PowerShell o en cualquier terminal con Python 3.10 o posterior:

```powershell
python -m pip install jsonschema
python scripts/validate.py
python -m unittest discover -s tests -v
```

El registro guarda cada expediente en un directorio con `cabecera.json` y `operaciones.jsonl` (una línea por lote registrado o por propuesta rechazada). Al abrirlo recalcula la cadena de hashes y se niega a cargar un archivo alterado.
