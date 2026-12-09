# Delta · Esquema del expediente 0.2.0 → 0.3.0

**Aplicado en el PR 2 de T0/T1** (`schema/expediente.schema.json` 0.3.0, `docs/ESQUEMA_EXPEDIENTE.md`). Además de S1–S3, el PR 2 añade el contrato C19 (valores alcanzados dentro del intervalo) y la comprobación SPEC008-COMPROMISO, y el enum `version_esquema` 0.2.0/0.3.0 (decisión A de Enrique). Se conserva como registro del cambio propuesto.

Borrador documental, 9 de diciembre de 2026. Requerido por [SPEC-008 0.2](../../specs/SPEC-008-adjudicacion-con-alcance.md), sección 7. No modifica `schema/expediente.schema.json` en esta rama: describe el cambio que hará el PR 2.

**Versión de partida confirmada:** `schema/expediente.schema.json` en `main` (`c95babe`) declara «Versión 0.2.0».

## Cambios (todos aditivos)

| # | Cambio | Motivo |
| --- | --- | --- |
| S1 | `c_decision.clase` admite `compromiso`. Una decisión de clase `compromiso` exige `artefacto` (JSON del compromiso de SPEC-008 R01) | SPEC-008 R01 |
| S2 | Tipo nuevo `adjudicacion` (`c_adjudicacion`): `compromiso_ref`, `afirmacion_id`, `evaluaciones` (objeto con claves `E1`…`E7`; cada una con `estado`, `momentos`, `cobertura_filas`, `cobertura_realizaciones`, `uso_autorizado`, `base_refs`, `nota` y los campos estructurados de E3–E6), `dominio_compatible_vacio`, `sin_supervivientes_en_busqueda_incompleta`, `rival_compatible`, `realizacion_compatible`, y por fuente el `origen` derivado (`empirico`, `simulado`, `sintetico`; SPEC-008 0.2.1 R04a). El origen se calcula de `procedencia`, `soporte` y la limitación `ficticio` existentes; no se añade ningún campo a `c_fuente`. La completitud del conjunto de vectores compatibles y el carácter exhaustivo de una exclusión se derivan de `cobertura_realizaciones` y del alcance del dominio; no tienen campo propio. El detalle por evaluación puede ir en un `artefacto` con hash, como el plan de SPEC-006 | SPEC-008 R04, R08–R11 |
| S3 | `incertidumbre.valores_alcanzados` (arreglo de números, opcional, solo cuando `forma = intervalo`) | SPEC-008 R14 |

## Cambio de nombre respecto de SPEC-008 0.1

La 0.1 proponía `incertidumbre.soporte`. El esquema ya usa `soporte` para el estado lógico ATMS de todo elemento (`$defs/soporte`: ASSUMED, BOUNDED, SIMULATED, EVIDENCED, NO_APLICA). Reutilizar el nombre dentro de `incertidumbre` habría mezclado «qué valores produjo el plan» con «qué estado lógico tiene el elemento». Se propone `valores_alcanzados`.

## Lo que no cambia

- Ningún campo existente cambia de significado ni de obligatoriedad.
- `c_modelo.hipotesis_refs` ya es opcional en 0.2.0: un modelo sin hipótesis es válido. Los testigos (SPEC-008 R01a) no requieren cambio de esquema; la restricción está en SPEC-006 R01 (ver su delta).
- No se crea un tipo `testigo` ni se marca un modelo como testigo: el rol vive en el compromiso (decisión D-1).

## Compatibilidad y pruebas

- Todo expediente válido con 0.2.0 es válido con 0.3.0 (HX01).
- Los 59 casos actuales de `scripts/validate.py` siguen pasando sin cambios (comprobado en `main` el 2026-12-09: 59 líneas `OK`).
- Casos nuevos del validador: decisión `compromiso` sin artefacto (rechazo), `adjudicacion` mínima válida, `valores_alcanzados` con `forma` distinta de `intervalo` (rechazo).
