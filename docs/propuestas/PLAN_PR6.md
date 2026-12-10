# Plan del PR 6 de T0/T1 · E5 registrado, atribución con E6 y E7, Δ en E4, y ejecución en GitHub Actions

Documento de plan, 10 de diciembre de 2026, sobre `propuesta-t0-t1` en `017b4c6` (PR 5 y PR 5.1 fusionados). **Solo plan:** el PR 6 se implementa tras la autorización expresa del investigador. Después del PR 6 interviene Astra.

## 1. Alcance

### Entra (científico, SPEC-008 0.2.2)

1. **E5 registrado (R10).** Hoy E5 se calcula como componente (PR 5, Q1) y la adjudicación lo deja `fuera_de_alcance`. Pasa a registrarse en `adecuacion` y en `atribucion` cuando el compromiso declara testigos para la afirmación. Sin testigos: `fuera_de_capacidad`. Registra campos estructurados: `alcance`, `testigos_indistinguibles` y `testigos_no_excluidos`.
2. **Atribución registrada.** Deja de dar `SPEC008-OPERACION` (Q5). Exige E1, E2, E3 o E4 según sus observables, y E6 (R02).
3. **Δ como fila de E4** (`delta_en_E4`, decisión Q6 del PR 5). Para cada realización, Δentregados_total se calcula con las corridas de ambos brazos de esa misma realización y se compara con el Δ observado, con la tolerancia comprometida. Incluye el testigo `solo_delta` (G10b, K21c).
4. **E6 (R11, R11a, precedencia de R04a):**
   - condiciones informativas con predicado estructurado sobre `entregados_total`, `pendientes_final` y `pendientes_maximo` de un brazo, con operadores `>`, `>=`, `=` y `!=`, sin evaluación libre;
   - justificación con alcance y premisas (`verificada` o `asumida`);
   - comprobación (`se_cumple`, `no_se_cumple` o `no_evaluable`);
   - premisas `verificada` refutadas por E2 o E7;
   - separación por E3, por E4 o por ambas;
   - `relativa_a_puntos_explorados` cuando una rival solo está excluida en una muestra;
   - campos `favorece`, `condicionada_a`, `alcance` y momentos (R15a; K11: E6 `retrospectiva`).
5. **E7 (R12).** Los predicados de `aplicabilidad` con forma comprobable se evalúan; los demás quedan `desconocido` dentro de `parcial`. Transporte `fuera_de_capacidad`. Se señalan los perfiles de entradas distintos de los del plan (C4).
6. **Invariantes del contrato para E5–E7.** Mismo estilo que H3, sin recalcular:
   - estados y campos coherentes con su precedencia;
   - `favorece` ∈ rivales de la familia;
   - `identificada_frente_a_testigos` solo con E5 `cumple` y separación por E4 exhaustiva;
   - condiciones citadas = condiciones del compromiso;
   - el uso autorizado acompaña a E6;
   - K20 sin E5–E7.

### Regresiones

| Regresión | Qué se espera |
| --- | --- |
| G02 | E5 `no_cumple`, E6 `preferencia_condicionada` |
| G05 | E6 `abstencion` por `pendientes_final` de referencia = 0 |
| G06 | E6 a favor de PER, condicionado por `pendientes_maximo` > 0 |
| G06b | E5 `cumple`, E6 `identificada_frente_a_testigos`, con uso `diagnostico_matematico` |
| G10b | E6 a lo sumo `preferencia_condicionada`, con `en_valores_alcanzados: false` en `condicionada_a` |
| G11 | E5 con y sin testigo |
| K05, R16 | Simetría de E5 y E6 |
| K06, K12 | E6 por R04a: `abstencion` «dato no autenticado» |
| K11 | E6 `retrospectiva` |
| K14 | Condición sin justificación → `abstencion` |
| K16 | Testigo compatible sin rival compatible → E5 `no_evaluado` |
| K21 | Búsqueda incompleta de testigos → E5 `parcial` |
| Controles A del oráculo | Los que tocan premisas y separación |

Q5 se renombra: la atribución ya se registra.

**G12** sigue con la cobertura pendiente decidida en el PR 5 (A08/G12): el ejecutor no admite estados iniciales distintos de 0. Su parte de E2 ya está probada.

Los valores esperados se transcriben del oráculo r3, como en los PR anteriores; el producto no lo importa.

### Entra (ejecución: GitHub Actions como infraestructura predeterminada)

Por indicación del investigador, el flujo de Actions va dentro del PR 6. Es su primer commit, para que toda la verificación del PR 6 se ejecute ya en Actions. No se abre un PR separado de infraestructura. Diseño en la sección 3.

### No entra

- SPEC-005 0.3 y SPEC-007 0.2 (PR 7).
- Mutaciones por requisito y registro del corte (PR 8).
- La caché de validación estructural.
- Cambios en el oráculo, el expediente histórico o `main`.
- Adaptar las mutaciones históricas no aplicables o sin detección limpia. Siguen documentadas en `RENDIMIENTO_PR51.md` y en la §9 de la trazabilidad, igual que el caso pendiente de revisión científica (jornada declarada ejecutada sin corrida ni escenario).

## 2. Diseño científico (resumen)

- **Cálculo.** `adjudicacion.calcular` incorpora `_calcular_atribucion`, que reutiliza E1–E4 y el componente E5 del PR 5. La precedencia de E6 sigue R04a en este orden:
  1. integridad interna;
  2. huella externa o E2 `no_cumple` → `abstencion`;
  3. dominio vacío certificado → `no_cumple` (R09);
  4. condiciones R11.1–R11.4;
  5. separación R11.5.

  Cada paso queda en la nota y en campos estructurados.
- **Condiciones informativas.**
  - El compromiso ya las admite: esquema `compromiso-0.1`, `condiciones_informativas` con `via`, `predicado` y `justificacion`.
  - La comprobación se hace sobre los agregados de la fuente con las funciones existentes (`agregados`); no se añade un intérprete de expresiones.
  - La justificación es un elemento `justificacion` del expediente (ya existe en el esquema) o una referencia al anexo.
- **Δ en E4.**
  - El Δ simulado se obtiene de las dos corridas de la misma realización y del mismo vector. Con `libres_por_jornada` se aplica por combinación, como en H1.
  - Una realización sin alguna de sus dos corridas deja la fila de Δ sin evaluar.
- **E7.** Solo se evalúan los predicados declarados con forma de comprobación sobre los datos; no hay búsqueda.

## 3. Ejecución en GitHub Actions

El repositorio es público: los ejecutores Linux estándar no tienen coste y admiten trabajos en paralelo (hasta 20 simultáneos en una cuenta gratuita).

### 3.1 Flujo `pruebas.yml`

- **Disparadores:** `push` a `propuesta-t0-t1` y a `claude/**`, `pull_request` contra `propuesta-t0-t1` y `workflow_dispatch`. Este último lleva entradas para elegir los manifiestos de mutación y el número de fragmentos.
- **Concurrencia:** se cancela una ejecución anterior del mismo ref.
- **Entorno fijado:**
  - Python 3.13 y PySD 3.15.0, con un archivo de restricciones `requirements-ci.txt` generado a partir del entorno de referencia;
  - `actions/checkout` con `fetch-depth: 0`, para que las HX encuentren `0ae4aa6`. Si falta, las pruebas ya hacen `fetch` del SHA, y fallan si no está.
- **Trabajos:**
  1. **`validador`:** `scripts/validate.py`; comprobación del oráculo contra `MANIFIESTO.sha256`; `--collect-only` con la lista de identificadores de prueba.
  2. **`bateria` (matriz), siempre en frío (P3):** un trabajo por cada clase pesada de `test_diagnostico.py` (E4Original, E4Alterado, C1, C2, Cobertura, Compromiso), uno para `test_adjudicacion.py`, uno para `test_analisis.py` y `test_mundo.py`, y uno para el resto. El trabajo `resumen` falla si la unión no es exactamente la lista de identificadores recogida, o si hay algún skip.
  3. **`mutaciones`:** se ejecuta en `workflow_dispatch` y en los commits que se presentan a revisión.
     - Un trabajo `preparacion` construye una vez el almacén de instantáneas (línea base en modo `escritura`) y lo sube como artefacto.
     - N fragmentos lo descargan y ejecutan su parte en modo `lectura`. `ejecutar.py` recibe `--fragmento i/N` y `--almacen-previo`.
     - Un trabajo `agregado` une los resultados y exige que todas las mutaciones queden detectadas o en una de las clases documentadas.
     - Las instantáneas no se reutilizan entre ejecuciones distintas: se preparan en cada ejecución, de modo que el tiempo total incluye la preparación y no hay instantáneas obsoletas.
  4. **`resumen`:** une los resultados y publica una tabla en el resumen del trabajo.

### 3.2 Resultados asociados al SHA exacto

- Cada trabajo sube un artefacto `<trabajo>-<sha>` con:
  - `procedencia.json`: SHA, `run_id`, intento, trabajo, ejecutor, versiones de Python y PySD, `pip freeze`, inicio y fin;
  - JUnit XML;
  - la medición de P5 (`BUFFALO_MEDICION`);
  - los registros completos;
  - los JSON de mutaciones;
  - los artefactos experimentales que produzcan las pruebas (detalles de adjudicación de las regresiones G).
- `resumen` produce `resumen-<sha>.json` con el estado de cada trabajo y las cifras agregadas.
- **Conservación:** los artefactos duran como máximo 90 días en un repositorio público. Para conservarlos de forma permanente, propongo una rama huérfana `resultados-ci`, con `resultados/<sha>/` por ejecución, escrita por el flujo con `contents: write`. Solo se archivarían las ejecuciones de `propuesta-t0-t1` y de los HEAD presentados a revisión, no las de cada empuje (decisión Q4).

### 3.3 Reparto de trabajo

- **En el entorno de Claude:** solo implementación, razonamiento, depuración puntual y pruebas rápidas (selecciones con `-k` de segundos o pocos minutos).
- **En Actions:** la batería, las mutaciones y cualquier medición. Claude lee los resultados por la API REST (ejecuciones, trabajos, artefactos) e informa citando el `run_id` y el SHA.

## 4. Decisiones para el investigador

| | Pregunta | Propuesta |
|---|---|---|
| Q1 | ¿E5 registrado también en `adecuacion`? | Sí, cuando hay testigos para la afirmación (R02, columna opcional); sin testigos, `fuera_de_capacidad` |
| Q2 | Δ en E4 | Fila `delta_en_E4` por realización, con las corridas de ambos brazos del mismo vector; sin una de ellas, fila sin evaluar |
| Q3 | Justificación de una condición | Elemento `justificacion` del expediente o referencia al anexo; la comprobación solo con los agregados existentes |
| Q4 | Conservación permanente de resultados | Rama huérfana `resultados-ci` para `propuesta-t0-t1` y los HEAD de revisión, más artefactos de 90 días para todo lo demás |
| Q5 | Mutaciones en Actions | En `workflow_dispatch` y en los HEAD presentados a revisión, no en cada empuje; almacén preparado dentro de cada ejecución |
| Q6 | G12 | Se mantiene la cobertura pendiente (A08/G12); no se amplía el ejecutor en el PR 6 |
| Q7 | Fragmentación de la batería | Por clase pesada de `test_diagnostico.py` y por archivo para el resto, con la comprobación de la unión de identificadores |

## 5. Verificación del PR 6 (toda en Actions)

- Batería completa en verde en el SHA exacto del HEAD: mismos identificadores más los nuevos, sin skips, HX01–HX03 incluidas.
- Validador y oráculo r3 intactos.
- Manifiesto `tests/mutaciones/pr6.json` con mutaciones para cada requisito nuevo (R10, R11, R11a, R12, Δ en E4 e invariantes): todas detectadas, salvo equivalentes documentados.
- Sin cambios en el oráculo, el expediente histórico ni `main`.
- Presentación en un PR en borrador contra `propuesta-t0-t1`, con los enlaces a las ejecuciones de Actions y a los resultados archivados de ese SHA. No se fusiona sin la autorización expresa del investigador.
