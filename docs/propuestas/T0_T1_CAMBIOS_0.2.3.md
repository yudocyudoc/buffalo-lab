# T0/T1 · Matriz de cambios semánticos de SPEC-008 0.2.2 → 0.2.3 (base del delta r4 del oráculo)

Documento de revisión, 10 de diciembre de 2026. Acompaña a [SPEC-008 0.2.3](../specs/SPEC-008-adjudicacion-con-alcance.md). Origen: la auditoría científica de Astra sobre el PR 6 (`cd3041a`, citada como AST-PR6), la revisión de Claude y las decisiones D1–D7 aprobadas por el investigador con las precisiones del revisor (anexo de trazabilidad, sección 11).

## 1. Para qué sirve y reglas del delta r4

- **Destinatario:** quien construya el delta r4 del oráculo (GPT), una instancia distinta de la que implementa el producto.
- **r3 queda intacto** (`oraculo/spec008_t0_t1/`, manifiesto incluido) como evidencia histórica. El r4 es un **delta**: cubre solo las reglas cuya semántica cambia (sección 2) y deja el resto del oráculo como está. Ubicación sugerida: `oraculo/spec008_t0_t1/r4/`, con su propio manifiesto. Puede reutilizar funciones de r3 por copia o importación dentro del oráculo, sin modificarlas.
- **Independencia:** como en r3, Python estándar, sin importar `buffalo_lab` y sin leer el código de producto del PR 21. El producto tampoco importa el oráculo.
- **Resultados esperados:** las cifras de los casos están en la matriz de regresiones, sección 2.7, como hasta ahora con la SPEC. El r4 debe derivarlas de forma independiente. Si discrepa, se corrige primero la especificación.
- **Datos de partida:** los casos de la auditoría están conservados sin cambios fuera del repositorio (`auditoria-astra-cd3041a/`, con `contrastar.py` y los registros). Se citan como datos, no como referencia de resultados.

## 2. Reglas cuya semántica cambia respecto de r3 (las cubre el r4)

| # | Regla 0.2.3 | r3 hoy | 0.2.3 | Función de r3 afectada | Casos (sección 2.7) |
|---|---|---|---|---|---|
| S1 | **R06a, prerrequisitos por agregado (D2; H5)** | `aggregate` solo produce agregados de grupos con entregados **y** pendientes en todas las filas. Si falta un stock intermedio, se pierden el total, el final y el máximo | Cada agregado se calcula con lo que necesita: total ← todos los entregados; final ← pendientes en h−1; máximo ← todos los pendientes. Cada consumidor (E3, las condiciones y la Δ observada) trata el agregado ausente como no evaluable. E2 no cambia | `aggregate`, `metrics`, y donde se consume `deltas`/`ag` | K29a–c |
| S2 | **R11, parámetros libres por jornada (D3; H6)** | `attribution` devuelve `abstencion` («parámetros no compartidos») con cualquier vía | Con la vía E4: `abstencion`, sin cambio. Solo con la vía E3: la separación predictiva sigue valiendo, con `cumple`, `naturaleza: solo_predictiva`, `preferencia_condicionada`, y la nota de que no hay constancia paramétrica | `attribution` | K30a–b |
| S3 | **R11.5, conflicto entre vías antes que parcial (D4)** | Con E3 → hb y E4 → ha compatible, pero hb excluida solo en la muestra: `parcial` que favorece a ha | `abstencion` por conflicto. Conserva `resultados_por_via` = {E3: favorece hb; E4: compatible ha, rivales_no_excluidas [hb]}. Con exclusión exhaustiva, `abstencion` como ahora, y también con `resultados_por_via` | `attribution` (orden de los retornos) | K31a–b |
| S4 | **R11 paso 4 y R11a, premisas declaradas (D1; H3c)** | Las condiciones reciben `premisas_refutadas` (booleano). No hay premisas desconocidas | Las premisas se declaran `asumida` o `a_verificar`. Una `a_verificar` resulta `verificada`, `refutada` o `desconocida`. Refutada → `abstencion` (sin cambio). Desconocida → `abstencion` («premisa a verificar sin resultado»). Una asumida sin evidencia en contra no bloquea y figura en `premisas_asumidas`. Si E7 o E2 la refutan, queda `refutada` → `abstencion`, porque asumir no inmuniza. El motor nunca convierte una desconocida en asumida. Se conserva la precedencia de R04a | `condition`, `attribution` (entradas de la condición) | K26a–d |
| S5 | **R11 paso 2 y R11a, justificación en tres niveles (D1)** | `justificacion_valida` (booleano) | Hay tres niveles: `acreditacion_documental` (válida o no), `pertinencia` y `comprobacion_matematica` (siempre `no_realizada` en T1). La pertinencia es la coherencia entre el alcance **propio** de la justificación registrada (`via`, `agregado_condicion`, `objeto`), la condición (vía, agregado) y la afirmación (métrica en la vía E3, o `trayectorias` en la E4). No vale el alcance que le atribuye el compromiso. Basta que la acreditación o la pertinencia fallen para que la respuesta sea `abstencion`. E6 lleva los tres niveles en `condicionada_a` | `condition`, `attribution` | K25a–b |
| S6 | **R08, fila Δ por modelo (H4)** | `compare_model` aplica `include_delta` a todos los modelos, testigos incluidos | La fila Δ se aplica a un modelo solo si sus filas esperadas (las de un testigo: sus observables dentro de la máscara) cubren en ambos brazos lo que necesita el agregado (R06a). Si la máscara de la afirmación no lo cubre, el compromiso se rechaza en T0 (fuera del oráculo) | `compare_model`, `vector_compare` | K28a–b (K28b es el caso discriminante con tolerancia 0) |

**Nota sobre S6.** La observación de Claude en b721b37 (con tolerancia 0, reproducir los pendientes de **ambos** brazos implica reproducir la Δ) solo vale cuando el testigo cubre los dos brazos. El revisor aportó un caso discriminante con tolerancia 0, que pasa a ser K28b. La afirmación compromete los entregados de ambos brazos (así que supera la admisión de la Δ) y los pendientes solo de la referencia. El testigo declara solo los pendientes, con capacidad 2 en ambos brazos, y reproduce exactamente (3, 1). Su Δ simulado es 0 frente a 1 observado. La Δ no puede excluirlo: E5 queda `parcial`, sin identificación. El r4 y el producto deben ejecutar este caso.

## 3. Cambios del producto o de la admisión que no tocan el oráculo

Se comprueban con pruebas del producto y, cuando la representación difiere, con casos de frontera en `tests/test_frontera_oraculo.py`.

| # | Regla 0.2.3 | Por qué no cambia el oráculo | Regresión |
|---|---|---|---|
| P1 | R01b: modelo compartido entre rivales con la vía E4 → `SPEC008-COMPROMISO` (restricción de representación de T1) | El oráculo identifica cada rival por un modelo y no modela la admisión T0 | K22a–b |
| P2 | R11b: una predicción por rival en una atribución con vía E3 | El oráculo indexa las predicciones por rival, que es exactamente la regla nueva. Caso de frontera: «una predicción por rival» | K23a–c |
| P3 | R11a: unidad del predicado igual a la de sus observables | Admisión | K24 |
| P4 | R12: comprobaciones de E7 exhaustivas (entradas idénticas; perfiles del plan) | El E7 de r3 solo compara los perfiles declarados | K27a–b |
| P5 | R08: capacidad del ejecutor con series idénticas sin exigirlo | El oráculo no modela el ejecutor | K32 |
| P6 | R08 y R13: jornada de la máscara sin escenario → solo `sin_escenario` | Es una correspondencia entre el detalle y el plan, que el oráculo no modela | K33 |

## 4. Reglas sin cambio

Todo lo demás de r3 (R04a, R09, R10, E1–E5 salvo S1 y S6, momentos y linaje) conserva la semántica. Las regresiones G01–G12, K01–K21 y A01–A23 conservan sus resultados esperados, salvo que alguno use una configuración que 0.2.3 rechaza en T0. Si ocurre, el r4 lo señala y la especificación decide.

Casos conocidos donde el **producto** cambia sin que cambie el oráculo:
- **A20** (una sola predicción en la vía E3). En el producto, con una familia de dos rivales, pasa a rechazarse en T0 por R11b. El oráculo conserva su `abstencion`, porque no modela la admisión.
- **Fixtures de justificación** (decisiones de clase `otra`). Pasan a `justificacion_matematica`, con alcance estructurado.
- **Premisas.** Pasan de textos a objetos declarados. Las que hoy son «verificadas» por coincidencia de texto se declaran `a_verificar`, y las demás, `asumida`. Los resultados de G05, G06 y K14 no cambian.
