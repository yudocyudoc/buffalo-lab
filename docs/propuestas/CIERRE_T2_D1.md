# Cierre técnico y documental de T2/D1 (SPEC-009 0.1.1)

| Campo | Valor |
| --- | --- |
| Fecha | 12 de diciembre de 2026 |
| Autoridad | El investigador. Ratificó el dictamen final de GPT-Web sobre `794c263` y autorizó la fusión y el cierre el 12 de diciembre a las 01:21 UTC |
| Rama de integración | `propuesta-t2`, en `d0f23fd10a5eb3dd1ec4219a13ddacdf14f865d1` (fusión del PR #24) |
| `main` | Sin cambios (`c95babe`) |
| Especificación | [SPEC-009 0.1.1](../specs/SPEC-009-proyeccion-y-adquisicion.md), aprobada; [SPEC-001 0.3.3](../specs/SPEC-001-registro-y-admision.md) (C20–C24) y esquema 0.4.0 |
| Entregas | T2-1: PR #23, cierre en [CIERRE_T2_1.md](CIERRE_T2_1.md). T2-2: PR #24 |

Este informe responde a SPEC-009 §10. Todo lo que afirma está condicionado a la familia declarada de cuatro leyes, a la física de §3, a las premisas registradas y a lecturas **sintéticas de desarrollo**. No es una validación científica externa.

## 1. Capacidades demostradas y condiciones de validez

| Capacidad | Dónde | Condición de validez |
| --- | --- | --- |
| Proyección exacta de F, E y S con testigos, exclusiones (residuo = observado − previsto) y estado computacional explícito | `buffalo_lab/proyeccion.py` (T2-1) | Familia finita y declarada; dominio de niveles {0, 1, 2}; capacidades enteras; tolerancia 0; enumeración completa. Si se interrumpe, no hay certificado (T2-20) |
| Admisión de lecturas por capas (integridad, autorización y pertinencia, física, compatibilidad, transporte) | `admitir` | La solicitud identifica el ensayo exacto (u, s_m). Se evalúan las premisas de la solicitud y de la lectura, con la declaración separada del estado |
| Separación entre el cálculo contrafactual y la conclusión autorizada | `alcance.conclusion_autorizada`; en la reconstrucción, `autorizacion` | Una premisa física refutada, o a verificar y desconocida, bloquea la conclusión y la adquisición, pero no borra el cálculo |
| Diseño de una adquisición: particiones, W, selección lexicográfica (W, costo), coóptimas, abstención | `disenar` | Menú declarado con costo y disponibilidad. Sin beneficio estricto (W < \|S\|) no recomienda. Lo desconocido no es costo cero |
| Persistencia sin registro paralelo ni artefactos opacos | Esquema 0.4.0, `registro_proyeccion.py` | Cuatro tipos con campos declarados. El registro recalcula cada proyección (C24) |
| Una adquisición por episodio, solicitud antes que lectura, linaje y presupuesto | C21–C23 | La solicitud sale de la proyección vigente. Solo autoriza una lectura su `solicitud_ref`, registrada antes que ella. El costo se consume al registrar la solicitud |
| Idempotencia y conflicto | `incorporar_lectura`, C23 | Misma identidad y mismo cuerpo sellado: el recibo original y el linaje original, aunque cambie el contexto o se reabra el expediente. Cuerpos distintos: conflicto, y no se usa ninguno |
| Reapertura y reconstrucción sin datos externos | `reconstruir`, línea de órdenes | Solo lee el expediente. Coincide con el evaluador en memoria para 4 leyes × presupuestos 0, 1 y 3. Distingue la autorización histórica de la vigente (contrato vigente y confirmado) |

## 2. Resultados por caso y comparador

### 2.1 Aceptación (expectativas fijadas antes del producto)

- **Expectativas transcritas.** Son 38 casos, de T2-01 a T2-24, con subcasos; están en `tests/t2/expectativas_d1.json`. No son independientes: las transcribió el implementador desde la SPEC.
- **Oráculo r1 de GPT-web.** Tiene 35 registros; es independiente del implementador en código y autoría, no de la SPEC. Su `verificar.py` reproduce las expectativas byte a byte, y el contraste coincide.
- **Contraste externo con `corte.py` de Astra.** Coincide en lo que cubre: s_q = 6 y objetivo en signos.

### 2.2 Comparadores (SPEC-009 §8)

Datos: [`t2_d1/resultados_d1.json`](t2_d1/resultados_d1.json), generado con `python docs/propuestas/t2_d1/resultados_d1.py .` sobre `d0f23fd`. Cada rama es la lectura que generaría cada ley; la política no la ve.

| Presupuesto | s_m | Sin adquirir | Basal | Más costosa factible | Minimax (producto) |
| --- | --- | --- | --- | --- | --- |
| 0 | 6 | S = {−1, +1}, costo 0 | u0, costo 0, S = {−1, +1} | u0, costo 0, S = {−1, +1} | Se abstiene (u0 no informa), costo 0 |
| 1 | 6 | S = {−1, +1} | u0: no informa | u1, costo 1: resuelve en las 4 ramas | u1, costo 1: resuelve en las 4 ramas |
| 3 | 6 | S = {−1, +1} | u0: no informa | u2, costo 3: resuelve en las 4 ramas | u1, costo 1: resuelve en las 4 ramas |
| 1 | 1 | S = {−1, +1} | u0: no informa | u1, costo 1: no informa | Se abstiene (ninguna acción con W < 2), costo 0 |
| 3 | 1 | S = {−1, +1} | u0: no informa | u2, costo 3: resuelve solo si la ley es A0 | Se abstiene (peor caso W = 2), costo 0 |

En ningún escenario ni rama hubo falso descarte ni certificación falsa. Con presupuesto 1 y s_m = 6, la referencia fuera de presupuesto es u2.

**Tabla manual.** Con cuatro leyes, la inspección manual da las mismas elecciones y costos que minimax en todos los escenarios. **No se atribuye ventaja al producto frente a la tabla manual**, ni en resultado ni en costo. Su aporte en D1 es otro: las mismas decisiones quedan registradas, con linaje, recálculo verificable y diagnósticos de admisión y de autorización, que la tabla no conserva (SPEC-009 §9, puerta de aceptación).

**Conocimiento negativo del escenario presupuesto 3, s_m = 1.** La política más costosa paga 3 y solo resuelve una de las cuatro ramas. Minimax se abstiene porque el criterio es de peor caso, sin probabilidades. Cuál es preferible depende de las preferencias del investigador, y D1 no las modela.

## 3. Conocimiento positivo y negativo

**Positivo** (evidencia dentro del alcance):
- Con una lectura discriminante (u1, s_m = 6), el signo queda identificado en las cuatro ramas sin descartar ninguna ley compatible.
- La cota física 0 ≤ z ≤ s, con d + z = s, se cumple en las 84 combinaciones (T2-23). Es una prueba finita; el argumento general por `min` queda aparte.
- Las restricciones se recalculan desde el expediente reabierto y coinciden con el evaluador en memoria.

**Negativo** (no se demuestra, o se observó que no basta):
- Aplicar el contrato científico no garantiza que lo haga el adaptador de persistencia. Tres revisiones encontraron fronteras: el nombre de una solicitud registrada después autorizaba una lectura; un contrato pendiente o superado seguía operando en la caché y en el informe; la admisión que figuraba en un recibo no se comprobaba; una reentrega idéntica cambiaba el linaje.
- Más filas basales (u0) nunca identifican el signo en esta familia.
- Con disponibilidad material s_m = 1, ninguna acción garantiza separación en el peor caso.
- No se observó ningún sistema real.

## 4. Revisiones independientes, con reproducción antes y después

| Revisión | SHA revisado | Hallazgos | Corrección | Reproducción |
| --- | --- | --- | --- | --- |
| GPT-Web, T2-1 (1.ª) | `c5ce817` | H1: solicitud ↔ lectura y recibo del episodio. H2: premisa física bloqueante. H3: región de otra pregunta. H4: acción sin stock o fuera del dominio | `6038241` | [`revision_gpt_antes_despues.txt`](t2_d1/revision_gpt_antes_despues.txt), `reproducir_revision_gpt.py` |
| GPT-Web, T2-1 (2.ª) | `6038241` | La región no estaba ligada a la física ni a las premisas | `09e1558` | Prueba `test_H2_H3_region_con_otro_contexto_fisico` (falla en `6038241`) |
| GPT-Web, T2-2 (1.ª) | `4585a01` | GPT-T2P-H1: autorización retroactiva por nombre. H2: contrato no confirmado o superado en la reconstrucción y la caché. H3: admisión del recibo | `8dae748` | [`antes_4585a01.json`](t2_d1/antes_4585a01.json) → [`despues.json`](t2_d1/despues.json); `reproducir.py`; [pruebas nuevas sobre 4585a01](t2_d1/pruebas_nuevas_sobre_4585a01.txt) |
| GPT-Web, T2-2 (2.ª) | `8dae748` | Remanente H1 × T2-21: una reentrega idéntica cambiaba el linaje | `794c263` | [`remanente_antes_8dae748.json`](t2_d1/remanente_antes_8dae748.json) → [`remanente_despues.json`](t2_d1/remanente_despues.json); `reproducir_remanente.py` |
| GPT-Web, dictámenes finales | `09e1558`, `794c263` | Favorables, ratificados por el investigador | — | Reviews del PR #23 y del PR #24 |

El control positivo de H2 encontró además un fallo lateral: una versión nueva del contrato reutilizaba las identidades de la anterior. Se corrigió en `8dae748`.

## 5. Aceptación, mutaciones y regresiones

| SHA | Run de Actions | Trabajos | Pruebas | Mutaciones |
| --- | --- | --- | --- | --- |
| `c5ce817` (T2-1, 1.er candidato) | 48880826007 | 32/32 | 359/359 | t2.json 17/17 |
| `6038241` | 48885178509 | 32/32 | 366/366 | t2.json 25/25 |
| `09e1558` (T2-1, final) | 48888431242 | 32/32 | 367/367 | t2.json 26/26 |
| `4585a01` (T2-2, 1.er candidato) | 48894044772 | 33/33 | 387/387 | t2_2.json 25/25 |
| `8dae748` | 48904477259 | 33/33 | 393/393 | t2_2.json 32/32 |
| `794c263` (T2-2, final) | 48908785914 | 33/33 | 396/396 (339 T0/T1 + 28 aceptación T2 + 29 persistencia) | t2_2.json 34/34 |

En todos los runs: validador correcto (86 casos con 0.4.0), r3 y r4 verificados, réplica de r3 sin diferencias, y r1 y `corte.py` intactos. Las mutaciones de T1 no se repitieron. Los componentes compartidos que tocó T2-2 (`registro.py`, `validacion.py`, el esquema y el validador) pasaron toda la batería anterior. Cambiaron dos expectativas existentes, por la versión 0.4.0, y está documentado.

Un mutante detectado mide la sensibilidad de las pruebas a ese cambio concreto, no la fiabilidad del producto (MEM-19).

## 6. SHA, entorno, comandos y referencias

- **Entorno de CI:** Python 3.13, PySD 3.15.0 y jsonschema 4.26.0 (`.github/requirements-ci.txt`). Workflow `.github/workflows/pruebas.yml`, con los trabajos `aceptacion-T2`, `persistencia-T2` y `validador`, y mutaciones por fragmentos.
- **Entorno local de las comprobaciones rápidas:** Python 3.13.18, sin PySD.
- **Comandos:**
  - Pruebas: `python -m pytest tests/test_aceptacion_t2.py tests/test_persistencia_t2.py`.
  - Validador: `python scripts/validate.py`.
  - Recorrido: `python -m buffalo_lab.registro_proyeccion recorrido DIR --contrato-json tests/t2/caso_banco_material.json --ley A1`.
  - Reconstrucción: `python -m buffalo_lab.registro_proyeccion reconstruir DIR`.
  - Comparadores: `python docs/propuestas/t2_d1/resultados_d1.py .`.
  - Mutaciones: `python tests/mutaciones/ejecutar.py tests/mutaciones/t2_2.json`.
- **Referencias congeladas:**
  - `oraculo/spec009_t2_d1/r1` (GPT-web).
  - `oraculo/spec009_t2_d1/astra_fase3` (`corte.py` sha256 `dd144d53…`, `contrato_corte.json` sha256 `5ddc4721…`).
  - `oraculo/spec008_t0_t1` r3 y r4.
  - El linter científico, sin cambios.
- **Candidatos históricos:** `c5ce817`, `6038241`, `09e1558`, `4585a01`, `8dae748` y `794c263`. Se conservan en la historia de `propuesta-t2`, porque las fusiones son merges y no squash. Los scripts y salidas de reproducción están en [`t2_d1/`](t2_d1/). Comprobado sobre `d0f23fd`: los seis son ancestros de `propuesta-t2`.
- **Memoria científica:** v1.2 (MEM-20 a MEM-26 y nota de resultado en §7), fuera del repositorio como v1.1, en los archivos del proyecto: `t2/BUFFALO_LAB_MEMORIA_CIENTIFICA_Y_REGLAS_V1_2.md`. La v1.1 se conserva sin cambios.

## 7. Costos

**Medidos:**
- Tiempo de CI por trabajo en el run final:
  - `aceptacion-T2`: 1,7 s en T2-1.
  - `persistencia-T2`: entre 3,1 y 4,9 s, según el run.
  - El total del workflow está dominado por la regresión de T1 (`aceptacion-T1`, unos 680 s).
- Comparadores en local: 20 combinaciones en 0,006 s.
- Llamadas pagadas, proveedores y simulaciones físicas nuevas: cero, como pide §10.

**No medidos:**
- Memoria.
- Tiempo humano de revisión. Hubo cinco revisiones diferenciales de GPT-Web, pero no hay medición fiable de su duración.
- Tokens del implementador.

No se declara ninguna ganancia de rendimiento. Con una tabla de cuatro filas, D1 no exige ventaja temporal (§8).

## 8. Límites de integridad, generalización y transferencia

- **Integridad:**
  - Los hashes acreditan identidad de bytes, no verdad empírica.
  - El recibo se verifica frente a la cadena: resultado, revisión, hash, referencias, admisión, condición y limitaciones. Sus avisos no están encadenados y no se les atribuye integridad.
  - No hay firma ni sellado de tiempo externos.
  - Una lectura con el sello alterado se rechaza al entrar. Sus bytes quedan en la bitácora, que tampoco está encadenada.
- **Generalización:** no hay ruido, el dominio no es continuo, no hay calibración ni familias mayores que cuatro leyes, y las lecturas son sintéticas. «Sintética de desarrollo» no equivale a «observación de campo». La ceguera de la política es de diseño de prueba, no de un experimento real (§7.4).
- **Transferencia:** no se probó en otro sistema. La falta de transporte da una conclusión condicionada al régimen original.
- **Pruebas de software frente a evidencia científica:** las pruebas, mutaciones y oráculos verifican el contrato de D1. No validan el modelo del banco de material ni identifican mecanismos (`mecanismo_identificado` es siempre `false`).

## 9. Capacidades diferidas, sin corte asignado

- Las capacidades diferidas del programa según SPEC-009 0.1.1, punto 4: tramos temporales de T1, `solo_delta`, agregación múltiple, R06a, relación múltiple y derivación automática de condiciones.
- T3: retiro, restauración, ATMS y selección adaptativa.
- Fuera de alcance según §10: ruido, dominio continuo, búsqueda de topologías, proponentes LLM, integración de simuladores, interfaz, servicios y transferencia real.
- El ensayo retrospectivo con el linter congelado es una investigación separada, no una compuerta de este cierre.

## 10. Decisión

T2/D1 queda **cerrado técnicamente** en `propuesta-t2` (`d0f23fd`), dentro del alcance y con los límites anteriores. Este documento se presenta a GPT-Web para revisión. No se inicia T3 ni se toca `main` sin una autorización expresa del investigador.
