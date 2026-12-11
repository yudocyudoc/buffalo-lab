# T0/T1 · Matriz de cambios semánticos de SPEC-008 0.2.2 → 0.2.3 (base del delta r4 del oráculo; versión definitiva tras A1–A5)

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
| S1 | **R06a, R11a y R13: prerrequisitos por agregado y lecturas auxiliares (D2, A3; H5)** | `aggregate` solo produce agregados de grupos con entregados **y** pendientes en todas las filas. Las condiciones leen la fuente sin una regla de alcance | Cada agregado se calcula con lo que necesita: total ← todos los entregados; final ← pendientes en h−1; máximo ← todos los pendientes. Hay tres usos de los observables: **E3** (el agregado de la métrica), **condiciones y premisas** (lecturas auxiliares de las celdas exactas que autoriza el predicado, aunque estén fuera de la máscara) y **E4** (la máscara). Sin una celda auxiliar, la condición es `no_evaluable` y E6 se abstiene, pero E3 conserva su resultado. E2 no cambia | `aggregate`, `metrics`, `condition` y donde se consume `deltas`/`ag` | K29a, K29b-1, K29b-2, K29c |
| S2 | **R11, parámetros libres por jornada (D3, A5; H6)** | `attribution` devuelve `abstencion` («parámetros no compartidos») con cualquier vía | Con la vía E4: `abstencion`, con el motivo «la vía E4 con parámetros libres por jornada no certifica la constancia». No afirma que no exista una realización compartida. Conserva los ajustes de E4 y, si se calculó, la preferencia de E3 en `resultados_por_via`. Solo con la vía E3: `cumple`, `naturaleza: solo_predictiva`, `preferencia_condicionada`, y una nota sin constancia paramétrica | `attribution` | K30a–b |
| S3 | **R11.5, conflicto entre vías antes que parcial (D4, A5)** | Con E3 → hb y E4 → ha compatible, pero hb excluida solo en la muestra: `parcial` que favorece a ha | `abstencion` por conflicto. `resultados_por_via` = {E3: la rival favorecida; E4: la rival compatible y el estado de exclusión de cada otra rival (`exhaustiva`, `puntos_explorados`, `no_resuelta`)}. Distingue K31a (alternativas abiertas) de K31b (separación exhaustiva en E4 opuesta a E3) | `attribution` (orden de los retornos y salida) | K31a–b |
| S4 | **R11 paso 4 y R11a, premisas (D1, A2; H3c)** | Las condiciones reciben `premisas_refutadas` (booleano). No hay premisas desconocidas ni ámbitos | Cada premisa tiene `declaracion` (`asumida` o `a_verificar`) y `ambito` (`familia` o hipótesis). Las del **vocabulario contrastable** (entradas idénticas, estado inicial declarado, perfiles del plan) se contrastan **siempre** con la evidencia autorizada, cualquiera que sea su declaración. Resultado por premisa: `verificada`, `refutada` o `desconocida`. Una refutada de familia → `abstencion`. Una desconocida → `abstencion` si se declaró `a_verificar`, y asumida si se declaró `asumida`. Fuera del vocabulario, solo `asumida`. Una premisa de hipótesis no se extiende a la familia: su refutación impide las inferencias que dependen de ella, sin excluir por sí sola la hipótesis. Se conserva la precedencia de R04a | `condition`, `attribution` (entradas de la condición) | K26a–f |
| S5 | **R11 paso 2 y R11a, justificación (D1, A1)** | `justificacion_valida` (booleano) | Hay tres niveles: `acreditacion_documental`, `pertinencia` y `comprobacion_matematica` (siempre `no_realizada`). La justificación registrada declara el **predicado exacto** que autoriza, las **premisas requeridas** (con ámbito), el **carácter** (`necesaria` o `suficiente`) y la **conclusión** (vía y objeto). La pertinencia exige identidad del predicado, inclusión de las premisas requeridas en las declaradas y coincidencia de la conclusión con la afirmación. Si falla, `abstencion`. Una condición necesaria no se interpreta como suficiente: su carácter se registra en `condicionada_a` y la separación la decide R11.5 | `condition`, `attribution` | K25a–c |
| S6 | **R01a y R08, la Δ para los testigos (H4, A4)** | `compare_model` aplica `include_delta` a todos los modelos. Hay `solo_delta` para el testigo limitado | Para un testigo, tres modos: **directa** (declara `delta_<metrica>`: se contrasta la Δ sin exigirle las filas primitivas; corresponde a `solo_delta`), **derivada** (sus observables primitivos dentro de la máscara cubren lo que necesita el agregado en ambos brazos) y **fuera de alcance** (no se compara y nunca excluye). En los modos directo y derivado, un residuo de Δ excluye el vector aunque cada fila esté dentro de su tolerancia. Una Δ exigida sin dato queda pendiente. Coincidir en una proyección estricta deja el vector `indeterminado`. Para las rivales, la Δ entra siempre (la admisión garantiza la cobertura) | `compare_model`, `vector_compare` | K28b–d |

**Nota sobre S6.** K28b (tolerancia 0, el testigo solo compromete los pendientes de la referencia, Δ fuera de alcance → no excluye) y K28c (Δ derivada, tolerancia 1 por entrega y 0 en Δ → excluye) son los dos lados de la regla. El r4 debe demostrar que sabe omitir la comparación indebida y que conserva la decisiva.

## 3. Cambios del producto o de la admisión que no tocan el oráculo

Se comprueban con pruebas del producto y, cuando la representación difiere, con casos de frontera en `tests/test_frontera_oraculo.py`. Los casos de frontera conservan el **motivo** del rechazo en T0. Un rechazo de admisión o de representación no cuenta como evidencia contra ninguna hipótesis, y no cambia el alcance científico de lo que sí se adjudica.

| # | Regla 0.2.3 | Por qué no cambia el oráculo | Regresión |
|---|---|---|---|
| P1 | R01b: modelo compartido entre rivales con la vía E4 → `SPEC008-COMPROMISO` (restricción de representación de T1; las afirmaciones E3 pueden comprometerse aparte) | El oráculo identifica cada rival por un modelo y no modela la admisión T0 | K22a–b |
| P2 | R11b: el compromiso designa una predicción por rival en una atribución con vía E3; las copias del expediente no alteran la designación | El oráculo indexa las predicciones por rival, que es exactamente la regla nueva. Caso de frontera: «una predicción por rival» | K23a–c |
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
