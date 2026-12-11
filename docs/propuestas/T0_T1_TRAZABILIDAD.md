# T0/T1 · Anexo de trazabilidad de SPEC-008 (0.2 → 0.2.3)

Documento de revisión, 9 de diciembre de 2026. Vincula cada requisito y regresión de [SPEC-008 0.2](../specs/SPEC-008-adjudicacion-con-alcance.md) con su fuente verificable. No duplica las auditorías: las cita.

## 1. Fuentes

| Fuente | Ubicación | Estado de verificación |
| --- | --- | --- |
| Registro de defectos de la investigación `caf-411eee5c4607` | `expedientes/caf-411eee5c4607/REGISTRO_DE_DEFECTOS.md`, rama `investigacion-caf-411eee5c4607`, commit `d931a34` | Leído el 2026-12-09 |
| Cierre de la investigación (r878) | Commit `0ae4aa6593d517dc510c41b7ba0438c7562e4238` de la misma rama | Referenciado; no modificado |
| Datos de E4 | `expedientes/caf-411eee5c4607/entregas/E4_experimento.csv`, commit `d931a34` | Agregados y filas recalculados el 2026-12-09 (sección 3) |
| Software del corte A | `main`, commit `c95babee0fd55aadfe7726c8cb113af93011cc53` | Versiones de las SPEC confirmadas el 2026-12-09 |
| Propuesta de Astra, fase 3 | `buffalo-lab-propuesta-fase-3.zip`, SHA-256 `9b1e7e5bce2798b6feda47e2daa8162b5f4a393de0bec2f1645c772ecb877e00`; contiene A–E, LEEME, datos, guiones, `evidencia/fase2.zip` y dentro `fase1/auditoria-publica.zip` | No está en este repositorio. El hash procede del documento de continuidad del 8 de diciembre. El revisor del investigador recuperó el paquete de la fase 1 incluido en la fase 2, comprobó los 25 archivos de su manifiesto SHA-256 y contrastó C1–C6 contra el informe, los guiones y las salidas originales (sección 3). El ZIP completo de la fase 3 no se reverificó en esta revisión |
| Documento de continuidad | `BUFFALO_LAB_CONTINUIDAD_T0_T1.md` (8 de diciembre de 2026), entregado por el investigador | Resumen de traspaso; las fuentes originales prevalecen |

Los mundos de transferencia, el caso D y los demostradores de Astra no son validaciones ciegas. Los hallazgos de Dot sobre el artículo de sciforum y Zenodo (M34, LateReranking) son material reportado y parcialmente recontado en la fase 3; son contexto para T2/T3, no validación ni alcance de T1.

## 2. Hallazgos y su efecto en SPEC-008

| ID | Qué dice (resumen) | Fuente | Requisitos | Regresiones |
| --- | --- | --- | --- | --- |
| L1 | R04 no publica el conjunto completo de parámetros compatibles | Registro, L1 | R08 | G02 |
| L2 | Las envolventes cubren el plan completo; restringirlas exige un plan nuevo calibrado | Registro, L2 | R14 (sin cambio normativo; se conserva la procedencia de la selección) | — |
| L3 (+ corrección) | Valores alcanzados de PER {50, 51, 76, 77, 84, 89}: 34 de 40 enteros de [50, 89] no alcanzados | Registro, L3 y su corrección; AST-H05/C4 | R07, R14 | G10 |
| L4 | Δentregados_total = pendientes_final_ref − pendientes_final_int; sin saldo final de referencia, Δ = 0 bajo cualquier mecanismo | Registro, L4; AST-H01/C1 | R11, R11a | G05 |
| L5 | MAQ estricta y colimitación (3, 3) son equivalentes bajo +personal | Registro, L5; AST-H02/C5 | R01a, R10, R11 | G02, G11 |
| L6 | Un E4 alterado en dos minutos con iguales agregados pasa importador, R13 y criterio (b) | Registro, L6; contraejemplo de fase 2 | R05, R06, R08, R09 | G03, G04, G04b |
| D1 | Cuatro simulaciones directas fuera del procedimiento, posteriores a E4 | Registro, D1 | R15 | G02 (canal de diagnóstico) |
| Defecto 1 | Rótulo de disposición en la sección 4 del informe | Registro, defecto 1 | Delta SPEC-007 (2) | HX02 |
| Defecto 2 | Formato de plantillas (punto doble, párrafos) | Registro, defecto 2 | Delta SPEC-007 (3) | HX02 |
| Defecto 3 | Linaje directo pierde la advertencia con un salto intermedio | Registro, defecto 3; AST-H04/C3 | R17 | G09 |
| Defecto 4 | R04 cubre el plan, no la entrega | Registro, defecto 4; AST-H03/C2 | R08, R13 | G07, G08 |
| O1 | Costo de registro creciente (805 s para 700 corridas) | Registro, O1; AST-H07 | R19 | K09 |
| O2 | `pendientes_maximo` responde si hubo cola en algún cierre; el total solo si queda cola al final | Registro, O2; AST-H06 | R11a | G06 |
| AST-H12 | CRLF alteró diez artefactos en Windows; con `core.autocrlf=false` se restituyen los 813 hashes | Registro, incidencias del entorno | R18 (portabilidad separada de corrección) | K12, HX01–HX03 |
| C6 | Estados iniciales 0/1/5: 180 entregados, saldos 83/84/88; frontera, política y capacidad física no se confunden | Continuidad §4 (fase 1, INFORME §10) | R06 | G12 |
| A02, A06 (Astra, documento E) | Siete evaluaciones y cobertura; soporte exacto o cota etiquetada; prohibido concluir por dominio vacío | Continuidad §3; propuesta, sección 1 | R02, R04, R09, R14 | G04 |

## 3. Verificaciones y su naturaleza

Se distinguen tres clases de comprobación. Ninguna sustituye al oráculo independiente del PR 1, y nadie ha reejecutado el canal nativo completo de Buffalo-Lab para estas cifras.

| Clase | Qué significa |
| --- | --- |
| **R-ind** | Recálculo independiente con una recurrencia entera, sin usar `buffalo_lab` |
| **D-arch** | Comprobación documental contra salidas nativas archivadas (informes, guiones, salidas de Astra o del expediente), sin reejecutarlas |
| **M** | Integridad de bytes contra un manifiesto SHA-256 |

| Verificación | Clase | Quién | Resultado |
| --- | --- | --- | --- |
| Paquete de Astra fase 1 (dentro de fase 2): 25 archivos del manifiesto | M | Revisor del investigador | Coinciden |
| E4 original: 263 aceptados, 180 entregados, saldo final 83, máximo 84 en ambos brazos; brazo intervenido reproducido con capacidad 3 en 60 filas; capacidades 4 y 5 fallan en 57 | R-ind | Redactor (guion local no versionado, sobre `E4_experimento.csv` en `d931a34`) | Confirmado |
| E4 alterado (entregados 2 y 4 en los minutos 0 y 1; saldos 2 y 1): mismos agregados; capacidad 3 falla en 2 filas, 4 y 5 en 57 | R-ind | Redactor | Confirmado |
| C1: seis llegadas iniciales; capacidades efectivas 3 y 4; seis entregados por brazo; pendientes finales 0; máximos 3 y 2 | R-ind | Redactor y revisor | Confirmado |
| C3: construcción de procedencia indirecta y omisión del aviso «dentro de la muestra» | D-arch | Revisor | Confirmado en la salida original archivada |
| C4: valores alcanzados {50, 51, 76, 77, 84, 89}; perfil de cuatro llegadas por minuto produce +60 | R-ind (y contraste con el informe de fase 1) | Revisor | Confirmado |
| C5: MAQ estricta y colimitación mantienen capacidad efectiva 3 bajo PER, con trayectorias observacionalmente equivalentes | R-ind | Revisor | Confirmado |
| C6: colas iniciales 0, 1 y 5 → 180 entregados; pendientes finales 83, 84 y 88 | R-ind | Redactor y revisor | Confirmado |
| G08 (C2): desviaciones por capacidad (2: 0/60; 3: 60/0; 4: 119/42; 5: 126/42); mejor conjunta MAQ 60, PER 119; ningún vector compartido reproduce ambas jornadas | R-ind con el fixture de `tests/test_analisis.py` en `c95babe` | Revisor | Confirmado |
| C1–C6 frente al informe, los guiones y las salidas de la fase 1 | D-arch | Revisor | Coinciden |
| Oráculo independiente r3 (`oraculo/spec008_t0_t1/`): 76 entradas, 56 pruebas, manifiesto de 38 archivos, salidas reproducidas byte a byte | M y ejecución | Revisor del oráculo (Claude), 2026-12-09 | Coinciden |
| Anclas numéricas del oráculo (E4, E4 alterado, C1, C2/G08, C4, C6) | R-ind, guion propio que no importa el oráculo | Revisor del oráculo | Coinciden con la matriz y con el oráculo |

## 4. Justificación de las condiciones informativas de G05 y G06

Premisas comunes (P1–P4): (P1) mismas llegadas aₜ y mismo estado inicial Q₀ en ambos brazos; (P2) servicio codicioso dₜ = min(Qₜ + aₜ, c); (P3) capacidad constante en cada brazo durante la jornada; (P4) la intervención no reduce la capacidad efectiva: c′ ≥ c.

**Lema de monotonía.** Bajo P1–P4, Q′ₜ ≤ Qₜ para todo t. Por inducción: Q′₀ = Q₀; si Q′ₜ ≤ Qₜ, entonces Q′ₜ₊₁ = max(Q′ₜ + aₜ − c′, 0) ≤ max(Qₜ + aₜ − c, 0) = Qₜ₊₁.

**Condición de G05 (vía E3 sobre Δentregados_total): `pendientes_final` de referencia > 0.** Por conservación, en cada brazo la suma de entregas es Q₀ + Σaₜ − Q_final; con P1, Δ = Q_final − Q′_final. Si Q_final = 0, por el lema Q′_final = 0 y Δ = 0 con cualquier mecanismo: el total no informa (L4). La condición es necesaria para que Δ pueda separar rivales. Que también sea suficiente cuando c′ > c es el resultado de O2/AST-H06; aquí solo se usa la parte necesaria, que basta para abstenerse en G05. Premisas en G05: P1 se contrasta en los datos como dos premisas del vocabulario (igualdad de entradas e igualdad del estado inicial entre brazos; 0.2.4, D2); P2–P4 son supuestos de la familia declarada, marcados `asumida`. Sin la igualdad inicial la identidad no vale: en general ΔD = (Q′₀ − Q₀) + Σ(a′ − a) + Q_final − Q′_final (contraejemplo de Astra: Q₀ = (0, 2), c = c′ = 2, Δ = 2 procede solo del inicio).

**Condición de G06 (vía E4 sobre trayectorias): `pendientes_maximo` de referencia > 0, con c′ > c (P5: aumento efectivo de capacidad, holgura positiva).** Definición usada: `pendientes_maximo` es el máximo de los cierres Qₜ₊₁, t = 0…59; no incluye el estado inicial Q₀. P1 exige Q₀ = Q′₀, nulo o no.

Por P2, el cierre de referencia del minuto t es positivo si y solo si Qₜ + aₜ > c (el servicio se satura). Sea t* el primer minuto saturado de la referencia. Para t < t*, la referencia entrega todo lo disponible y cierra en 0; por el lema, el brazo intervenido también cierra en 0. Por tanto, al abrir t* las dos colas son iguales: Q₀ = Q′₀ si t* = 0 (por P1), y 0 = 0 si t* > 0. Con la misma cola de apertura Q y las mismas llegadas a, la referencia entrega c y el intervenido min(Q + a, c′) > c, porque Q + a > c y c′ > c: las trayectorias difieren en t*.

Recíprocamente, si ningún minuto de la referencia se satura, la referencia entrega Qₜ + aₜ en cada minuto y cierra en 0; el intervenido, con capacidad mayor y la misma cola de apertura (Q₀ en t = 0 y 0 después, por el lema), entrega lo mismo. Las trayectorias coinciden.

Bajo P1–P5 la condición es suficiente (y también necesaria) para que las trayectorias difieran, con estados iniciales iguales nulos o no nulos. El resultado esperado de G06 no cambia (en C1, Q₀ = 0). Fuera de esas premisas no se afirma nada. En G06, P5 es parte de la hipótesis PER examinada (holgura h ≥ 1), no un hecho verificado; se marca `asumida`.

Ninguna de las dos condiciones se generaliza a ruido, abandono, capacidad variable ni a otras políticas de servicio (O2).

**Traducción de P1–P5 al contrato registrado (0.2.4, D2).** La demostración, el enunciado registrado, las premisas requeridas, su ámbito, su declaración y resultado y la conclusión autorizada deben concordar. La justificación registrada de G05 (L4) y la de G06 (O2) declaran como premisas requeridas exactamente las filas que se indican.

| Premisa del anexo | Premisa registrada | Naturaleza | Ámbito | Declaración en los compromisos | G05 | G06 |
| --- | --- | --- | --- | --- | --- | --- |
| P1a · mismas llegadas aₜ | `contexto_comun.entradas_identicas_entre_brazos` | observacional (pares del universo declarado) | familia | `a_verificar` | sí | sí |
| P1b · mismo estado inicial Q₀ | `contexto_comun.estado_inicial_igual_entre_brazos` | declarativa + observacional (minuto 0 por conservación) | familia | `a_verificar` | sí | sí |
| P2 · servicio codicioso | «Servicio codicioso» | supuesto de modelo | familia | `asumida` | sí | sí |
| P3 · capacidad constante en cada brazo | «Capacidad constante en cada brazo durante la jornada» | supuesto de modelo | familia | `asumida` | sí | sí |
| P4 · c′ ≥ c | «La intervención no reduce la capacidad efectiva» | supuesto de modelo | familia | `asumida` | sí | implicada por P5 |
| P5 · c′ > c (holgura positiva) | «Aumento efectivo de capacidad bajo la intervención (holgura positiva)» | parte de la hipótesis PER | hipótesis PER | `asumida` | no | sí |

La coherencia observacional de cada estado inicial declarado (`contexto_comun.estado_inicial_declarado`) no es una premisa del lema. Se comprueba cada grupo con su propio Q₀, así que puede cumplirse con Q₀ distintos entre brazos. Por eso no sustituye a P1b. Las trayectorias completas (jornada entera) y los observables del agregado los exigen R06a y R11a (T1 fija la jornada completa). Las conclusiones autorizadas no cambian: G05, vía E3 con la métrica `entregados_total` y carácter necesaria; G06, vía E4 con trayectorias y carácter suficiente, aunque la demostración también da la necesidad bajo P1–P5. T1 no verifica las demostraciones (`comprobacion_matematica: no_realizada`), y una premisa refutada impide la inferencia aunque se haya declarado asumida.

**Límite conocido.** T1 contrasta las premisas que la justificación registrada declara como requeridas. Si una justificación se registrara con una traducción incompleta del lema (por ejemplo, sin P1b), T1 no podría detectarlo, porque no tiene demostrador. Lo que T1 sí garantiza es que un compromiso que cita la justificación sin declarar alguna de sus premisas requeridas no supera la pertinencia (IN08).

## 5. Decisiones ratificadas por el investigador

Ratificadas el 9 de diciembre de 2026, con estas precisiones del investigador. La ratificación no aprueba la especificación completa ni autoriza implementar.

| ID | Decisión | Precisión del investigador | Requisitos |
| --- | --- | --- | --- |
| D-1 | Testigos: referencia a un modelo existente con rol `testigo` en el compromiso; sin clase ontológica nueva ni hipótesis rival ficticia | El rol pertenece al compromiso científico, no al modelo de manera permanente | R01, R01a, R10; delta SPEC-006 (d) |
| D-2 | Condiciones informativas: comparaciones estructuradas (`>`, `>=`, `=`, `!=`) sobre `entregados_total`, `pendientes_final`, `pendientes_maximo` de un brazo; sin evaluación de expresiones libres | Es el vocabulario mínimo de T0/T1, no una limitación arquitectónica permanente. Es obligatorio distinguir declaración, justificación matemática y comprobación de cumplimiento | R11, R11a |
| D-3 | O1: 600 s de presupuesto operativo provisional para G02 | No es un criterio de validez científica. Agotarlo no permite descartar modelos pendientes de evaluación | R04, R19 |

## 6. Cambios de redacción aceptados por el investigador (9 de diciembre de 2026)

Ver también la sección 7 para la corrección 0.2.1.

| # | Cambio | Precisión del investigador | Dónde |
| --- | --- | --- | --- |
| 1 | `incertidumbre.valores_alcanzados` en lugar de `incertidumbre.soporte` | Evita la colisión semántica con el soporte epistemológico y ATMS | SPEC-008 R14; delta del esquema |
| 2 | Testigos sin modificar el esquema | La relajación de SPEC-006 R01 se limita a los planes de diagnóstico correspondientes, sin debilitar los requisitos de los planes de predicción | SPEC-008 R11 (párrafo final); delta SPEC-006 (d) |
| 3 | Precedencia de E1 sobre E6; separación G04/G04b | El fixture sintético íntegro debe poder demostrar insuficiencia estructural sin presentarse como observación empírica autenticada; los resultados matemáticos se conservan aunque E1 impida la atribución empírica | SPEC-008 R04a, R09; matriz G04, G04b |
| 4 | Justificación matemática de las condiciones de G05 y G06 | Conservar su alcance, premisas y condiciones de aplicabilidad | SPEC-008 R11a; sección 4 de este anexo |

## 7. Corrección documental 0.2.1 (9 de diciembre de 2026)

Ajustes pedidos por el investigador tras la revisión favorable de 0.2. No cambian el alcance ni añaden motores, servicios u ontología.

| # | Ajuste | Dónde | Regresiones que lo distinguen |
| --- | --- | --- | --- |
| 1 | Exclusión de puntos explorados no es exclusión exhaustiva para E6 | SPEC-008 R08, R11, `SPEC008-ALCANCE` | K17 frente a G02 (PER excluida exhaustivamente) |
| 2 | Existencia de una realización compatible frente a enumeración completa | SPEC-008 R04, R08, `SPEC008-ALCANCE` | K18 frente a G02 |
| 3 | Integridad documental frente a origen (`empirico`, `simulado`, `sintetico`), derivado de procedencia, soporte y limitación `ficticio`; fallo de integridad interna | SPEC-008 R04a, R05 | K19 frente a G04; K20 |
| 4 | Testigos: exclusión comprobada de todos frente a «ninguno encontrado»; sin rival compatible no hay identificación | SPEC-008 R10, R11 | G06b frente a K21; K16 |
| 5 | Demostración de G06 con estados iniciales iguales nulos o no | Sección 4 | G06 (resultado sin cambio) |
| 6 | Envolvente: prohibición de inferir adecuación estructural | SPEC-008 R07, R14 | G10, G10b |

## 8. Oráculo independiente y corrección documental 0.2.2 (9 de diciembre de 2026)

**Oráculo.** Astra agotó su cuota de procesamiento; el investigador autorizó que GPT construyera el oráculo a partir de SPEC-008 0.2.1 (`0d6a5f6`). GPT también había revisado la especificación, así que la revisión del oráculo la hizo otra instancia (Claude), con recálculo independiente de las anclas numéricas. Tuvo tres rondas:

| Versión | Dictamen | Correcciones |
| --- | --- | --- |
| r1 (51 entradas, 40 pruebas) | Aceptable con correcciones | D1: K06 con huella autocalculada presentada como autenticación empírica. D2: indicador de búsqueda incompleta fuera del supuesto de R09. D3: precedencias de E6 no declaradas. D4: cuatro reglas no ejercitadas (5 de 18 mutaciones sobrevivían) |
| r2 (66 entradas, 46 pruebas) | Aceptable con una corrección | C1: ningún caso cubría la fila 3 de R04a (una mutación que daba `empirico_autenticado` a un dato con huella fallida sobrevivía). Recomendados: nueve controles más |
| r3 (76 entradas, 56 pruebas) | Sin impedimentos materiales | `oraculo.py` y las fuentes idénticos a r2; los 66 resultados comunes, idénticos. Se detectan las 34 mutaciones del revisor y las 18 del autor |

Los dictámenes y los informes de revisión se conservan dentro del paquete (`DICTAMEN_PR1_oraculo*.md`, `REVISION_R2.md`, `REVISION_R3.md`). El oráculo es una referencia de comparación: `buffalo_lab` no lo importa y no se ejecuta en la batería del producto.

**Decisiones ratificadas por el investigador (9 de diciembre de 2026)** sobre las precisiones del oráculo, incorporadas en SPEC-008 0.2.2:

| # | Decisión | Dónde | Regresiones |
| --- | --- | --- | --- |
| P1 / D2 | Dominio vacío solo con un certificado de incompatibilidad por realización; `sin_supervivientes_en_busqueda_incompleta` exige búsqueda incompleta real, al menos un vector ejecutado y certificados en todos los ejecutados | R09 | G07, K03, K10, A01, A13, A22, A23 |
| P2 | La dependencia de E6 en R04a es la E4 de las rivales; un testigo pendiente reduce E5 y el alcance de E6, no anula la separación | R04a | K21, A06, A19 |
| P3 / D1 | K06: invariancia de los cálculos E2–E5; E1 y E6 según R04a. Una permutación no es una certificación externa | R16, matriz K06 | K06, K12, K12_empirico |
| P4 / D3 | Precedencia en E6: integridad interna; huella externa o E2 (`abstencion`); dominio vacío certificado (`no_cumple`, aunque falte la condición o E3 sea `no_evaluado`); después R11. El rechazo de la familia no es atribución causal | R04a, R09, R11 | A03, A04, G04b, A12, K15 |
| P5 | Observable totalmente ausente: un modelo sin certificado queda `no_evaluado` (regla específica de R08), no `parcial`; un certificado en otro observable da `no_cumple` | R04, R08 | K03, A07 |
| P6 / P7 | Sin cambio: K20 y la preferencia solo predictiva de G10b | — | K20, G10b |

**Explicitación derivada.** R11.5 recoge que sin separación (más de una rival compatible, vías en conflicto o una sola predicción en la vía E3) E6 es `abstencion` (A17, A18, A20, A05). No era una de las seis decisiones: describe lo que el oráculo ya ejecuta. El investigador lo ratificó al aprobar el PR 1, conservando las precedencias anteriores.

**Aprobación del PR 1 (9 de diciembre de 2026).** El investigador aprobó el candidato definitivo (PR #11, commit `fe5d53b`). GPT recalculó los identificadores Git de los 39 archivos del paquete r3 y coinciden con los del repositorio. Ratificó expresamente: (1) el punto 7 del changelog de 0.2.2; (2) versionar `resultados/salidas.json` como referencia experimental congelada; (3) la protección de los artefactos del oráculo mediante `.gitattributes`; (4) las seis decisiones anteriores. Con ello concluye la revisión técnica y normativa del oráculo; la batería no se amplía salvo que aparezca una discrepancia material durante la implementación.

**Aprobación del PR 2 (9 de diciembre de 2026).** GPT emitió dictamen favorable sobre el PR #12 (commit `8f5d2c2`). El investigador ratificó que la decisión de clase `compromiso` sea admisible por la compuerta de confirmación por persona (SPEC-001 0.3.2): es una consecuencia necesaria de C18 y conserva el comportamiento de las decisiones ordinarias. La confirmación humana del compromiso no constituye validación científica de sus conclusiones futuras. Antes de fusionar pidió dos comprobaciones, ya hechas:

1. `test_C17_permite_elementos_nuevos_en_el_lote` registra una adjudicación junto con una justificación nueva, además de dos adjudicaciones en el mismo lote.
2. Se ejecutó la batería completa con PySD 3.15.0 (la versión registrada en las corridas del expediente histórico), en un entorno virtual aislado y sin cambiar las dependencias del producto: 151 pruebas superadas, ninguna omitida y ningún fallo. `test_mundo` superó sus 20 pruebas y `test_analisis` sus 22. Las 53 omisiones anteriores se debían todas a `skipIf(pysd is None)`.

Se conservan HX01–HX03, los 73 controles del validador y la integridad del oráculo r3 (38 archivos, 76 entradas byte a byte, 56 pruebas). Las 18 mutaciones dirigidas siguen detectadas.

**PR 3 (SPEC-006 0.4, parte 1).** El investigador aprobó el plan del PR 3 (P1–P5) con estas precisiones:

- **P1.** Los datos fabricados se ajustan sin cambiar los resultados esperados de F01–F14. Se añade un control negativo: una fuente con tres jornadas y un plan que solo evalúa dos.
- **P2.** `insuficiente` ante cobertura incompleta, solo en SPEC-006 y no en E4. Se distinguen jornadas recibidas, completas y evaluadas, y una jornada parcial sigue visible (con su control). La compatibilidad es existencial y no combina vectores.
- **P3.** Linaje en anchura, coincidencia por id, control de ciclos, y una nota con la fuente alcanzada y la contrastada versionadas.
- **P4.** `sorted(set(deltas))` con igualdad exacta, obligatorio al registrar cualquiera que sea la cabecera y tolerado en lectura histórica.
- **P5.** SPEC-006 0.4 con los cambios a–e; d y e quedan pendientes del PR 5.

Los controles G07-S6 a G10-S6 son de SPEC-006 y no implementan E3, E4 ni E7.

**Cierre del PR 3 y autorización del PR 4 (10 de diciembre de 2026).** GPT emitió dictamen favorable sobre el PR #13 tras el incremento `e891350` (advertencia de valores alcanzados obligatoria al registrar y mensaje de cobertura en F05), y aprobó el plan del PR 4 (PR #14, commit `ba94e54`) con las decisiones Q1–Q7 y tres precisiones: E3 por predicción en el artefacto de detalle, controles A08 y A09, y tres clases de falta. El investigador autorizó fusionar el PR #13 en `propuesta-t0-t1` (fusión `1767b57`) e implementar el PR 4 en un PR separado del documental, sin anticipar E4–E7 y conservando el expediente histórico, el oráculo r3 y `main`.

**PR 4 (compromiso estructurado, E1–E3, cobertura, momentos y vocabulario).** Implementación en `buffalo_lab/adjudicacion.py` y `schema/compromiso-0.1.schema.json`; pruebas en `tests/test_adjudicacion.py`. Cómo se recoge cada decisión:

- **Q1.** Esquema JSON versionado más validación referencial, instalada como contrato (`adjudicacion.instalar`). Las pruebas abren el registro con los contratos instalados como en el producto, y `adjudicar()` vuelve a validar el compromiso, incluso uno que entró sin el contrato.
- **Q2.** Roles de brazo, columnas físicas y perfiles de entradas declarados en `contexto_comun`, con máscara explícita por observable. La cobertura separa las filas usadas para agregados (E3) de las evaluadas como trayectoria (E4, PR 5); las filas fuera de toda máscara se informan aparte (`recibidas_fuera_de_mascara`) y no cambian ningún estado.
- **Q3.** Con una envolvente sin `valores_alcanzados`, `en_valores_alcanzados` se omite por predicción y en el resumen, y la nota declara el desconocimiento.
- **Q4.** `momento_regla` es el momento del compromiso; la nota registra la versión del código (`VERSION_CODIGO`) sin atribuirle antigüedad. Como el compromiso cita sus fuentes, en T1 siempre es posterior a ellas: compromiso y regla resultan retrospectivos.
- **Q5.** Solo se registran adjudicaciones de `prediccion_escalar`; adecuación y atribución dan `SPEC008-OPERACION` y no registran nada. K03, K13 (cobertura) y K11 (momentos) se prueban como componentes o sobre una predicción escalar; K20 conserva la precedencia de la integridad interna.
- **Q6.** G01 normativo registra los bytes exactos de E4 por el canal importador con procedencia `importado`; el control de procedencia histórica usa las fuentes originales (procedencia `declarado`) y da origen `sintetico`. Las huellas del custodio son constantes de las pruebas transcritas de `sesion_17_e4.py` en `0ae4aa6` (líneas 4–6) y contrastadas con ese texto, nunca con los bytes de E4.
- **Q7.** E2 es una función pura que devuelve certificados; el control de equivalencia con `mundo.comprobar_coherencia` sobre E4 original (y sobre una variante incoherente) no es una demostración general.
- **Precisiones.** El detalle por predicción, los certificados de E2, la cobertura y los momentos van en el artefacto de detalle de la adjudicación (con hash); los campos de resumen siguen el esquema 0.3.0 sin cambios. Ausencia de datos da `no_evaluado` o `parcial`; un dato mal formado da `SPEC008-OPERACION` con E2 y E3 `no_evaluado`; una violación física da `no_cumple` con certificado.

**Decisiones de implementación que conviene revisar.**

1. *E3 sin agregado.* Si la jornada no está completa en ambos brazos, el delta no se puede calcular y E3 queda `no_evaluado` (como el oráculo), no `parcial`: con filas parciales no hay agregado de la jornada que comparar.
2. *Resumen de E3.* `estado` es `cumple` si alguna predicción citada está en su envolvente (como el oráculo); `en_envolvente` es la misma disyunción; `en_valores_alcanzados` es `true` si alguna predicción tiene el valor entre sus valores alcanzados, `false` si todas los registran y ninguna lo tiene, y se omite en otro caso.
3. *Uso autorizado con varias fuentes.* La adjudicación de una predicción escalar evalúa la fuente contrastada y su recibo; el uso global es el más restrictivo de los dos.
4. *Grupo sin contexto.* Un brazo y jornada presentes en la fuente sin perfil declarado no generan un certificado por falta de contexto. Versión revisada en el incremento (ver abajo): se examinan las reglas que no dependen del contexto y la cobertura de E2 se mide sobre los grupos declarados.
5. *Máscara de una predicción escalar.* Cada observable debe cubrir la misma jornada completa en ambos brazos, que es el dominio del agregado.

**Dictamen sobre `7931af2` e incremento (10 de diciembre de 2026).** GPT emitió dictamen favorable condicionado. Aprobó D1–D5 con estas precisiones: D2, explicitar en la nota que el resumen es auxiliar y existencial; D3, conservar origen y uso por fuente; D4, la falta de contexto no es violación pero no impide comprobar las propiedades que no dependen de él; D5, la máscara de jornada completa es una restricción de los agregados de jornada de T1 y no de las predicciones escalares en general. El incremento, en el mismo PR, resuelve:

- **H1. Correspondencia de E3.** Una predicción escalar declara `experimento_ref`, y cada predicción citada debe ser de ese experimento. La cifra debe tener la unidad de los observables comprometidos, que la fuente debe declarar, y el periodo de la máscara en la escala del reloj (inicio, fin y unidad de tiempo). Control: con una observación de 30 minutos y el mismo delta que G01 (0), el compromiso se rechaza. No se exige que el perfil observado sea uno de los explorados (E7). El sellado se clasifica por predicción en el artefacto de detalle y en la nota: `sellada_conforme_spec005_r11` cuando el compromiso declara la solicitud y el acuse, y se comprueba que la predicción es anterior a la solicitud, que la solicitud es anterior a la fuente, que el acuse del custodio devuelve el hash de la solicitud y que la solicitud contiene esa predicción con el mismo intervalo; `anterior_sin_sellado_acreditado` en otro caso; `comparacion_diagnostica` si la predicción es posterior a la fuente. El booleano `sellada` del registro se informa, pero no basta por sí solo. En G01 normativo el sellado queda acreditado por `fuente-solicitud-1@1` y el `prediccion_sha256` de E4; en G10 (`sellada: false`, sin solicitud) la predicción es anterior sin sellado acreditado.
- **H2. E2 por prerrequisitos.** Cada regla se comprueba en cuanto se tienen sus datos: un valor negativo recibido es una violación aunque falten otros valores de la fila; el balance y la disponibilidad necesitan el estado anterior (en el minuto 0, el estado inicial declarado). En los grupos sin perfil declarado se examinan la negatividad y, desde el segundo minuto con estado conocido, el balance y la disponibilidad; una violación allí da `no_cumple`. La cobertura de E2 se mide sobre los grupos que declara el contexto común, de modo que un grupo no declarado y sin violación no vuelve `parcial` a E2. Esto corrige la versión anterior de D4 (que daba `parcial`) para cumplir R13 y K04: las filas fuera de la máscara no cambian ningún estado salvo por una violación física demostrada en la fuente, que E2 certifica porque su alcance es la fuente (R06).
- **H3. Invariantes del registro.** El contrato comprueba en cada adjudicación propuesta, sin recalcularla, que la afirmación existe y es de un tipo adjudicable en T1 (`SPEC008-COMPROMISO` o `SPEC008-OPERACION`), que E1–E3 no quedan fuera de alcance y E4–E7 no llevan resultados (`SPEC008-ALCANCE`), que el uso autorizado es único y no es empírico con fuentes no empíricas, y que un uso `ninguno` (K20) deja E2–E7 `no_evaluado`, sin campos de resultado. Se prueba con propuestas directas al registro sobre un compromiso válido.
- **K04.** Control nuevo con contexto fijo (solo la jornada 6) y la jornada 5 fuera de la máscara: E3 idéntico; E2 sin cambio, que lista la jornada 5 como grupo sin contexto; y con una violación en la jornada 5, E2 `no_cumple` y E3 idéntico.

**Dictamen diferencial sobre `20b899a` y cierre (10 de diciembre de 2026).** GPT aprobó H2 y el control de K04 con contexto fijo. Precisiones resueltas en el incremento final:

- **D4 (decisión de GPT).** Vuelve `parcial` cuando la fuente trae grupos sin contexto declarado y no hay violación demostrada: E2 evalúa la fuente entera (R06), mientras que E3 se mide sobre la máscara de la afirmación. K04 protege E3 frente a filas adicionales; no obliga a declarar completa la coherencia física de toda la fuente. Se conservan las comprobaciones que no dependen del contexto y la precedencia de `no_cumple` cuando hay certificado. Esto sustituye lo dicho sobre D4 y K04 en el párrafo anterior.
- **H1b. Sellado.** Además de lo anterior, la solicitud debe derivar (`procedencia.derivado_de`) de la referencia exacta de la predicción y del experimento de la afirmación, y declarar el mismo `experiment_id`, la intervención del experimento y la métrica de la afirmación. El acuse debe haber llegado por el canal importador del custodio (SPEC-005 R01) y declarar lo mismo. Si algo falla, la predicción queda como anterior sin sellado acreditado y la comparación matemática se conserva. Controles: solicitud que no deriva de las predicciones, solicitud con otra métrica y acuse cuyo hash sí coincide, y acuse registrado por una persona.
- **H3b. Invariantes.** El contrato comprueba además que los orígenes registrados son los que deriva `origen_de`, que las fuentes adjudicadas son exactamente la que exige la afirmación y su recibo, que E4–E7 fuera de alcance no llevan campos de resultado (solo estado, uso y nota) y que no aparecen los indicadores estructurados de nivel superior de E4–E6. No recalcula la adjudicación.

**Cierre del PR 4 (10 de diciembre de 2026).** Dictamen final de GPT favorable sobre `d76087980bcab5f9949848ab7dfc2ddc0fb4f936` y fusión ratificada por el investigador. PR #15 fusionado en `propuesta-t0-t1` con el commit de integración `35c245202b7bf2cd450e64883ec50d930a7e0296`. Estado verificado en `d760879`: 37 pruebas de adjudicación, batería completa con PySD 3.15.0 201 passed sin skips, 46/46 mutaciones detectadas, validador 73 OK, oráculo r3 reproducido byte a byte. `main` sin cambios (`c95babe`).

**Autorización del PR 5 (10 de diciembre de 2026).** GPT aprobó el plan del PR 5 (PR #16, `bcb493f`) con las decisiones Q1–Q9, las correcciones C1–C2 y las precisiones matemáticas recogidas en [`PLAN_PR5.md`](PLAN_PR5.md), sección 3. El investigador autorizó implementarlo en un PR separado desde la rama de integración, con la condición de detenerse ante una discrepancia matemática material entre la especificación, el oráculo y el producto, sin anticipar el PR 6 ni optimizar la validación.

**PR 5 (planes de diagnóstico, E4, realizaciones compatibles, exclusiones y testigos).** Implementación en `buffalo_lab/diagnostico.py` (nuevo), `adjudicacion.py`, `analisis.py` y `ejecutor.py`; pruebas en `tests/test_diagnostico.py` (42) y ajustes de `tests/test_adjudicacion.py`; modelos de prueba en `tests/fixtures/modelos/`. Cómo se recoge cada decisión:

- **Q1.** `diagnostico.evaluar_e5` aplica R10 en orden y se prueba como componente frente a los casos del plan; en la adecuación registrada E5 queda `fuera_de_alcance`. La adjudicación escalar del PR 4 no cambia.
- **Q2.** El plan es una `decision` de clase `avance` con `"clase": "diagnostico"`, `compromiso_ref` versionado y `afirmacion_ref` local; su `derivado_de` lleva el compromiso, la fuente, los modelos y los supuestos. El contrato de SPEC-006 rechaza un segundo plan vigente para la misma afirmación (una versión nueva del mismo plan sí se admite); la adjudicación conserva `SPEC008-OPERACION` si aun así encontrara dos. SPEC-006 dice ahora «vinculado a».
- **Q3.** Si la máscara compromete el brazo intervenido, la afirmación cita `experimento_ref` y el plan usa su intervención; si no, la del plan es la referencia. En cada corrida se comparan los parámetros efectivos con los del escenario; si difieren, la realización es `fallida` con su diagnóstico.
- **Q4.** Delta SPEC-003 0.3.1 en R05 y R12 (perfil con `brazo`; el ejecutor filtra la serie por brazo). Restricciones documentadas: una sola serie de entrada, 60 pasos de un minuto y estado inicial 0. Si el compromiso exige otra cosa, E4 queda `fuera_de_capacidad` con la nota «limitación del ejecutor pareado, no exclusión matemática», sin indicadores. El ejecutor no se extiende.
- **Q5.** El estado lógico de cada vector (`incompatible` con certificado, `compatible`, `indeterminado`) se separa de la ejecución de sus realizaciones (`ejecutada`, `pendiente`, `fallida`). Los certificados de una jornada se conservan aunque otra jornada del mismo vector esté pendiente o haya fallado. Los diagnósticos de fallos se guardan por `escenario_id` en el artefacto de detalle.
- **Q6.** E4 solo sobre trayectoria (entregados y pendientes por brazo y minuto). Un testigo con un subconjunto estricto de observables puede quedar excluido por sus certificados, pero nunca es compatible.
- **Q7.** EMPATE (m = p) y un segundo testigo pasan la compuerta real de SPEC-002 sobre copias; los supuestos de diagnóstico [2, 5] se registran también en las copias. El dominio finito comprometido no excluye el resto del intervalo. G12 y A08 son cobertura pendiente.
- **Q8.** `conclusion_diferente` no se interpreta; las notas dicen que un testigo compatible no refuta a ninguna rival.
- **Q9.** Cada familia de casos se registra una vez en una instantánea y cada prueba trabaja sobre su copia. Medición abajo. Sin optimizar el registro.
- **C1.** `origenes` solo lleva fuentes; el contrato rechaza otra cosa. Plan y corridas van en `base_refs` de E4 y en `derivado_de`.
- **C2.** Los cuatro indicadores van en el nivel superior del contenido de la adecuación y el contrato comprueba que el detalle por modelo los sostiene, sin recalcular las corridas.
- **Precisiones.** Ningún modelo de la familia puede tener un dominio sin vectores (sin verdad vacía). La enumeración es completa solo con dominio `finito_exhaustivo` y sin vectores pendientes, fallidos ni indeterminados. Con `libres_por_jornada` se informan los conjuntos compatibles por jornada y sus combinaciones (hasta 64, con el número total), sin afirmar constancia. E2 `no_cumple` no bloquea E4 ni cambia el uso.

**Interpretaciones y decisiones de implementación que conviene revisar.**

1. *R08 literal con pendientes.* Un vector con certificado y otra realización pendiente es `incompatible` pero no está «ejecutado». Un modelo cuyos vectores tienen todos certificado y alguno está pendiente queda `parcial`, no `no_cumple`, y no cuenta para el dominio vacío.
2. *`alcance_por_modelo`.* Revisión aditiva 0.1.1 del esquema del compromiso para dar a un modelo un alcance distinto del general (por ejemplo, una rival `muestra` en K17). No estaba en el plan.
3. *`experimento_ref`.* Se exige cuando la máscara compromete el brazo intervenido, no por el mero hecho de que la fuente tenga dos brazos (el plan decía «adecuación con dos brazos»). Con solo el brazo de referencia la intervención no influye en las filas comparadas y el plan debe usar la referencia.
4. *Valor fuera de su supuesto.* El plan se rechaza con `SPEC006-PLAN` antes de correr: el dominio del plan debe ser copia exacta del compromiso y sus valores estar dentro de sus supuestos. El plan preveía `SPEC003-ORIGEN`, que sigue dando el ejecutor si se le llega a pasar.
5. *Orden de estados de un modelo.* `cumple` si hay un vector compatible; `no_cumple` si todos los vectores están ejecutados y certificados; `no_evaluado` si un observable comprometido no se recibió o no se evaluó ninguna fila; `parcial` en otro caso.
6. *Testigos.* Su dominio está sujeto a las mismas reglas que el de las rivales: al menos un vector, sin repetidos y solo vectores de ese testigo.

**Adaptaciones (no son reproducciones exactas del oráculo).** K16: rivales MAQ (c = 2) y PER (c = 4) con los supuestos [2, 5] y EMPATE como testigo. A01/A13/A23: MAQ como modelo A; la fuente conserva las entradas de los 60 minutos y deja vacíos los observables de los minutos 20–59, porque la corrida necesita la entrada completa. K21c: testigo que declara solo `entregados`. Los fixtures C1, C2, K03, K06, K15 y A08 sí tienen los bytes del oráculo (SHA-256 comprobado en las pruebas).

**Coincidencia con el oráculo.** Los estados de E4 por modelo, los indicadores y el E5 componente coinciden con `salidas.json` en los casos de la matriz 2.6 no adaptados. No se encontró ninguna discrepancia matemática material.

**Verificación del PR 5.** Batería completa con PySD 3.15.0: 243 passed, sin skips (24 min 11 s; 42 pruebas de `test_diagnostico.py`, 37 de `test_adjudicacion.py`). Validador 73 OK. Oráculo r3 reproducido byte a byte (38 archivos, 76 entradas); sin cambios en `oraculo/`, en el expediente histórico ni en `main`. Mutaciones: 66 de 66 detectadas por pruebas dirigidas (`/mnt/project-files/t0-t1/mutaciones_pr5.py`), más 3 equivalentes documentadas en el script: la exigencia de ejecución para «compatible» (la cobertura completa ya la implica), la invariante C1 (el validador C3 rechaza antes) y la exclusión mutua de dominio vacío y «sin supervivientes» (el esquema 0.3.0 la prohíbe antes).

**Medición (Q9).** Por clase de pruebas, en la batería completa: corridas PySD con su registro 37–142 s (unos 2,3 s por corrida), validación y persistencia de compromisos y planes 5–22 s, adjudicación 11–24 s, registro de los testigos por la compuerta de SPEC-002 4–5 s y batería de conformidad PySD 0,3–0,4 s. El tiempo de PySD y el de registro de cada corrida no se separaron, y el copiado de instantáneas no se midió aparte. No se optimizó nada.

**Dictamen sobre `e4ac29a` e incremento (10 de diciembre de 2026).** GPT emitió revisión favorable condicionada a tres correcciones. Ratificó las cinco decisiones que se pedía revisar: R08 literal, con el certificado lógico separado de la ejecución incompleta; `alcance_por_modelo` aditivo; `experimento_ref` condicionado al brazo intervenido; `SPEC006-PLAN` para parámetros fuera de sus supuestos; y las adaptaciones como tales, con A08 y G12 pendientes. El incremento, en el mismo PR, resuelve:

- **H1. Parámetros libres por jornada.** Con `libres_por_jornada` la realización comprometida es una combinación de un vector por jornada, no un vector compartido. `diagnostico.resumen_realizaciones` cuenta las combinaciones compatibles, certificadas e indeterminadas, y las ejecutadas sin certificado, con productos de cardinalidades por jornada, sin materializarlas. La enumeración completa y el indicador «sin supervivientes» usan ese resumen. Solo se enumeran las primeras 64 combinaciones compatibles y su número total sale del producto. Contraejemplo del dictamen, con dominio finito y en muestra, sobre una fuente C2 con los observables de la jornada 2 vacíos desde el minuto 30: los dos vectores compartidos tienen certificado, pero una combinación libre queda indeterminada. Por tanto no hay enumeración completa ni «sin supervivientes».
- **H2. Sobrescritura de parámetros.** En el plan, los parámetros del dominio, los de la intervención y la constante de entrada deben ser conjuntos disjuntos. Cada supuesto de intervención debe existir y figurar en `derivado_de`. Si el compromiso declara el recibo de la fuente, el experimento y la intervención que declara el recibo deben ser los del experimento citado y los del plan. Controles: claves coincidentes, entrada como parámetro, supuesto de intervención fuera del linaje, recibo con otra intervención y recibo de otro experimento; control positivo con el recibo histórico.
- **H3. Correspondencia entre detalle y compromiso.** El contrato comprueba, sin recalcular corridas, lo siguiente:
  - los modelos del detalle son exactamente la familia de la afirmación, con su rol, hipótesis, alcance, parámetros y vectores en el orden del compromiso;
  - los escenarios de cada vector son los del plan;
  - las corridas del detalle son las vigentes del plan y figuran en `base_refs`;
  - cada escenario figura como ejecutado solo si tiene corrida, y una fallida con corrida solo con su diagnóstico (Q3);
  - las corridas citadas por jornada son del plan;
  - las jornadas son las de la máscara;
  - las filas esperadas son las de la máscara;
  - el resumen de realizaciones corresponde a los vectores.

  Tras un fallo de integridad interna (K20) no se conserva ningún indicador de E4. Controles de propuesta directa: familia recortada a la rival excluida con un dominio vacío internamente coherente, vector omitido, corrida ajena u omitida, corrida fuera de `base_refs`, escenario con corrida declarado pendiente, cobertura y alcance alterados, jornada ajena, resumen de realizaciones alterado y K20 con indicadores.

**Verificación del incremento.** Batería completa con PySD 3.15.0: 245 passed, sin skips (31 min; 44 pruebas de `test_diagnostico.py`). Validador 73 OK. Oráculo r3 byte a byte; sin cambios en `oraculo/`, en el expediente histórico ni en `main`. Mutaciones de las correcciones: 19 nuevas (H1–H3) y 3 ajustadas al código nuevo. Se detectan todas salvo una, que pasa a ser equivalente: `not hay` en «sin supervivientes», porque desde H1 una realización compatible está ejecutada y sin certificado. Las otras 62 mutaciones del PR 5 se verificaron sobre `e4ac29a`, y sus textos siguen aplicando al código nuevo.

**Dictamen diferencial sobre `f2c2468` y cierre de H3 (10 de diciembre de 2026).** GPT aprobó H1 y H2 (incluida la equivalencia de la mutación `not hay`) y pidió cerrar H3 con cambios mínimos:

- cada `corrida_ref` del detalle debe ser la corrida vigente del escenario exacto (modelo, vector, jornada), y una jornada evaluada debe citarla. Control: referencias legítimas del mismo plan intercambiadas entre dos vectores;
- las jornadas y los escenarios se comprueban respecto de la máscara efectiva de cada modelo o testigo. Los escenarios del plan en jornadas fuera de esa máscara se listan aparte (`escenarios_fuera_de_mascara`), no se evalúan y no cuentan como pendientes. Control: plan con las jornadas 1 y 2 y máscara de la jornada 1, y propuesta que los declara dentro;
- en K20 el artefacto de detalle solo conserva la identificación, E1 y las operaciones fallidas. Control: K20 sin indicadores superiores pero con el detalle de E4. El artefacto de detalle es opcional en el esquema; si la adjudicación no lo declara, no hay detalle que comprobar, y si lo declara y no se puede leer, se rechaza.

El investigador autorizó fusionar el PR 5 tras aplicar este cierre con sus pruebas.

**Lo que sigue pendiente.** E5 registrado, E6, E7, la atribución y Δ en E4 (PR 6); el ejecutor con entradas independientes por brazo, estado inicial distinto de 0 u otro reloj (cobertura pendiente de A08 y G12, sin PR asignado); el presupuesto real de O1 y K09 (PR 7); la integración (PR 8).

## 9. PR 5.1: infraestructura de pruebas (10 de diciembre de 2026)

El investigador ratificó el cierre del PR 5 (fusionado en `502c898`), aprobó la versión 2 del plan del PR 5.1 (`31a93d8`, P1–P5) y autorizó implementarlo en un PR separado. El incremento solo toca infraestructura de pruebas: `tests/instantaneas.py`, `tests/medicion.py`, `tests/conftest.py`, `tests/mutaciones/` y los ayudantes de `tests/test_diagnostico.py`. No cambia `buffalo_lab/`, el oráculo, el expediente histórico ni `main`, ni ninguna expectativa de las pruebas.

**Pendiente de revisión científica: jornada declarada ejecutada sin corrida ni escenario.** En el contrato (`_correspondencia_e4`), una entrada de `por_jornada` con estado ejecutado (compatible, incompatible o indeterminado) y sin `corrida_ref` se acepta si la jornada no tiene escenario en el plan: la corrida esperada (ninguna) coincide con la citada (ninguna). Es probable que solo pueda darse cuando la máscara efectiva incluye una jornada que el plan no cubre; no se ha comprobado si la validación del plan lo impide en todos los casos. Lo que debería exigirse en ese caso (rechazo, `no_evaluado` o cobertura pendiente) es una decisión científica, no de infraestructura. Por indicación del investigador queda registrado y el producto no se modifica en este incremento.

**Verificación del PR 5.1.** Los resultados y su desglose están en [`rendimiento/RENDIMIENTO_PR51.md`](rendimiento/RENDIMIENTO_PR51.md).

- Batería integral en frío con PySD 3.15.0: los mismos 246 identificadores que en `502c898`, 246 passed, sin skips, 218 subpruebas.
- Mutaciones del PR 5 consolidadas sobre el código definitivo: 86 detectadas y 4 equivalentes en las dos modalidades, con los 90 mutantes idénticos (clasificación, pruebas que fallan y motivo).
- Tiempo de pared, incluida la preparación de las instantáneas: 74,1 min en frío y 33,1 min con reutilización (−55,3 %).
- PR 2–4: 80 mutantes idénticos en las dos modalidades: 76 detectadas, 2 no aplicables y 2 sin detección limpia. Estas cuatro quedan pendientes de decisión.
- Sin cambios en `buffalo_lab/`, `schema/`, `oraculo/`, el expediente histórico ni `main`.

## 10. PR 6: E5 registrado, atribución con E6 y E7, fila Δ en E4 y GitHub Actions (10 de diciembre de 2026)

El investigador ratificó Q1–Q7 del plan (`docs/propuestas/PLAN_PR6.md`), con Q4 simplificada: los resultados se conservan solo como artefactos nativos de Actions durante 90 días, sin almacenamiento permanente. Autorizó la implementación sin otra revisión del plan.

**Ejecución.** Toda la verificación del PR 6 se ejecuta en GitHub Actions (`.github/workflows/pruebas.yml`). Hay un validador, una batería repartida en fragmentos con la comprobación de la unión de identificadores, y mutaciones por fragmentos sobre un almacén de instantáneas preparado en la misma ejecución. Cada artefacto lleva el SHA exacto y su procedencia. Los resúmenes y los fallos se publican también como anotaciones, legibles por la API sin descargar artefactos. Las mutaciones se lanzan con `workflow_dispatch` o con un mensaje de commit que contiene `[mutaciones`. Por defecto solo `pr6.json`: las del PR 5.1 no se repiten.

**Decisiones de implementación (para revisión).**

1. *Vías de separación.* La vía E3 existe si la atribución cita predicciones; la vía E4, si su dominio tiene vectores. Con la vía E3, la atribución se valida como una predicción escalar: métrica, experimento y máscara de jornada completa. Con la vía E4, se valida como una adecuación. Son errores del compromiso (`SPEC008-COMPROMISO`):
   - una atribución sin ninguna vía;
   - una condición de una vía que la afirmación no usa (R11a: una condición de una vía no sirve para otra);
   - un predicado sobre un grupo sin perfil de entradas;
   - testigos de una atribución sin vía E4.

   Que falte la condición de una vía usada no invalida el compromiso: E6 se abstiene (R11.1).
2. *Justificación válida (Q3).* La referencia debe ser un elemento vigente de tipo `justificacion` o `decision`; las pruebas usan decisiones con el enunciado del §4. Una fuente u otra versión no vigente no valen: K14 da abstención por R11.2. El esquema 0.1 del compromiso lista las premisas como texto. Una premisa es `verificada` si coincide literalmente con un predicado de aplicabilidad que E7 comprueba sobre los datos, y `asumida` en otro caso. Una premisa verificada con E7 `no_cumple` está refutada (R11.4).
3. *Orden de E6.* Es el del oráculo r3 y el de la precedencia de R04a:
   1. dato no autenticado;
   2. E2 `no_cumple`;
   3. dominio compatible vacío;
   4. R11.1–R11.4, por vía y en ese orden;
   5. parámetros libres por jornada;
   6. vía E3: sin agregado → `no_evaluado`; una sola predicción → abstención; exactamente una predicción en su envolvente, separación;
   7. vía E4: varias rivales compatibles → abstención; ninguna → `no_cumple` si todas tienen exclusión exhaustiva, si no `parcial` (o `no_evaluado`); otra rival sin exclusión exhaustiva → `parcial` con `relativa_a_puntos_explorados`;
   8. vías en conflicto → abstención;
   9. `cumple`, con alcance `identificada_frente_a_testigos` solo con separación por E4 y E5 `cumple`.

   Las rivales se comparan por hipótesis.
4. *Campos sin lugar en el esquema 0.3.0.* `naturaleza` (`estructural_condicionada` o `solo_predictiva`), `rivales_no_excluidas` y `en_valores_alcanzados` van dentro de `condicionada_a`, que es un objeto abierto, junto con la familia, las vías, las condiciones comprobadas y las premisas asumidas y verificadas. El momento de la atribución no tiene campo propio en `momentos`. Se deriva y se comprueba en el contrato: es retrospectiva si hay vía E4 (`diagnostico: true`) o si predicción, compromiso o regla son posteriores a la fuente. Se escribe en la nota y en el detalle (`momentos.atribucion`).
5. *E7 (R12).* Hay un vocabulario cerrado de comprobaciones sobre los datos:
   - `contexto_comun.entradas_identicas_entre_brazos`: entradas iguales minuto a minuto en cada jornada con ambos brazos;
   - `perfiles_del_plan:<plan_ref>`: cada perfil observado debe estar entre los perfiles del plan, leídos de las fuentes que el plan cita (C4).

   Cualquier otra comprobación, o la forma `desconocido`, queda «desconocido» y da `parcial`. Sin predicados, E7 queda fuera de alcance. E7 solo se calcula en la atribución. El transporte se declara fuera de capacidad en la nota.
6. *E5 registrado (Q1).* Se registra en la adecuación y en la atribución con vía E4:
   - sin testigos, `fuera_de_capacidad`;
   - con testigos y sin plan, `no_evaluado`;
   - con E4 fuera de capacidad del ejecutor, `fuera_de_capacidad`.
7. *Fila Δ (Q2).* Solo en la atribución con vía E4 y métrica declarada, en cada jornada cuya máscara comprende los dos brazos. El Δ simulado sale de los dos brazos de la misma corrida, y el observado de los agregados de la jornada completa. La tolerancia es la del observable `delta_<metrica>` (por defecto 0). Un residuo es un certificado del vector. Una fila Δ sin Δ observado queda sin evaluar e impide la compatibilidad. La adecuación no lleva fila Δ: su resultado no cambia respecto al PR 5.
8. *Invariantes del contrato (E5–E7).* Se comprueban sin recalcular:
   - E5 es el que deriva el detalle por modelo de E4;
   - la precedencia de R04a frente a E1, E2 y el dominio vacío;
   - `favorece` es una rival de la familia;
   - la identificación exige E5 `cumple` y vía E4;
   - E6 `cumple` por E4 exige una sola rival compatible, la favorecida, y exclusión exhaustiva de las demás;
   - `condicionada_a` cita exactamente las vías, la familia y las condiciones del compromiso;
   - una E6 sin favorecida no lleva alcance;
   - los momentos de E6 corresponden a sus vías;
   - E7 está presente si y solo si hay predicados de aplicabilidad.

**Desviaciones respecto del plan.**

- El testigo `solo_delta` no se implementa: el esquema 0.1 del compromiso no tiene ese campo. K21c conserva la adaptación del PR 5 (testigo con un subconjunto de observables), y G10b se prueba por la vía E3.
- El flujo no se dispara en `pull_request`, para no duplicar las ejecuciones de cada empuje en una rama `claude/**`.

**Adaptaciones de las regresiones frente a las entradas del oráculo.**

- Las envolventes históricas de `0ae4aa6` no registran valores alcanzados (son anteriores a R14). En G02, K05, K06 y K11, `en_valores_alcanzados` se omite donde el oráculo da `true`.
- K05 se prueba invirtiendo el orden de rivales, predicciones y vectores (R16), no renombrando los mecanismos.
- A18 usa predicciones fabricadas sobre C4 en conflicto con la vía E4.

## 11. Auditoría científica del PR 6 (AST-PR6) y corrección documental 0.2.3 (10 de diciembre de 2026)

**Fuentes.** La auditoría científica independiente de Astra sobre `cd3041a` (PR 21) llegó como un paquete con el dictamen, las predicciones previas, el script de contraste y los registros. Se conserva sin cambios fuera del repositorio. La revisión de Claude contrastó cada hallazgo con el código: confirmó H1–H6 y añadió C1 (el parcial precede al conflicto entre vías) y C2 (el esquema no tiene el ámbito temporal de R11a). El dictamen del revisor (GPT) se emitió sobre esa revisión, sin una ejecución independiente del producto. El investigador aprobó D1–D7 con las precisiones del revisor.

**Decisiones aprobadas (10 de diciembre de 2026).**

| # | Decisión | Precisión aprobada | Dónde |
| --- | --- | --- | --- |
| D1 | Justificaciones | Distinguir acreditación documental, pertinencia respecto del predicado y la vía, y comprobación matemática. No presentar una referencia válida como demostración. Una premisa desconocida o no evaluable no pasa a asumida: solo es asumida si el compromiso lo declara. Una refutada impide la atribución | R11, R11a |
| D2 | Prerrequisitos por agregado | Cada cálculo exige solo lo que matemáticamente necesita. E2 conserva su evaluación. Se revisan todos los consumidores (máscaras, condiciones, fila Δ) | R06a, R08 |
| D3 | Preferencia solo predictiva con parámetros libres | No implica constancia paramétrica ni atribución estructural | R08, R11 |
| D4 | Conflicto entre vías antes que parcial | Conservar los resultados de ambas vías aunque E6 se abstenga | R11.5 |
| D5 | Ámbito temporal | Ajustar R11a a lo representado en T1 (jornada completa) y registrar el resto para T2 | R11a, sección 2 |
| D6 | Modelo compartido entre rivales | Rechazo provisional con la vía E4 como **restricción de representación de T1**, sin declarar inválida la familia. La relación múltiple entre modelos e hipótesis debe poder representarse más adelante | R01b, sección 8 |
| D7 | Implementación | En el PR 21, consolidada, con verificación en GitHub Actions. La fusión depende de la revisión diferencial de Astra | — |

También se aprobaron H2 (la exigencia de una predicción por rival se limita a la adjudicación comparativa de E6 por la vía E3), H3a–H3d, H4, la restricción del ejecutor y el caso pendiente del PR 5 (sección 9). No se amplía la infraestructura, no se implementan motores de inversión ni de factibilidad y no se inicia T2.

**Interpretaciones de redacción de Claude (a confirmar en la revisión de 0.2.3).**

1. *Premisa desconocida → `abstencion`.* D1 prohíbe convertirla en asumida, pero no dice el estado resultante. Se elige `abstencion`, porque R04 define la abstención como el estado en que «la condición que hace informativa la evaluación […] no está justificada [o] no es evaluable». Una premisa de la justificación sin resultado es exactamente eso.
2. *Elemento específico de justificación.* Se usa una `decision` de clase nueva `justificacion_matematica` (esquema 0.3.1, aditivo). No se usa el elemento `justificacion` del ATMS, cuya forma (antecedentes y consecuente) no representa un enunciado matemático. La pertinencia se comprueba sobre el alcance que declara el compromiso (`via`, `agregado`); el motor no lee el enunciado.
3. *Esquema del compromiso 0.2.0.* Alcance estructurado y premisas declaradas. Rompe la compatibilidad con 0.1.x, lo que se acepta porque no hay compromisos registrados fuera de las pruebas de T0/T1.
4. *H4 y admisión.* El caso de Astra lo cierra la regla de admisión de R08: una máscara que no cubre la Δ se rechaza. La regla por modelo se conserva como defensa. Con tolerancia 0, entradas idénticas y E2 `cumple`, reproducir los pendientes de ambos brazos implica reproducir la Δ (matriz de cambios, nota de S6).
5. *Caso pendiente del PR 5.* Solo se admite `sin_escenario` para una jornada de la máscara sin escenario. Un plan que no cubre toda la máscara sigue siendo legítimo, con cobertura incompleta.

**Precisiones del revisor sobre b721b37 (11 de diciembre de 2026), aprobadas por el investigador.** Se confirman las interpretaciones 1 y 2, y la 3 se corrige así:

- *Interpretación 1, confirmada con una precisión.* Una premisa asumida no se inmuniza frente a la evidencia que la refuta: si E7 o E2 la contradicen, queda `refutada` y E6 se abstiene. La precedencia de R04a se conserva (K26d).
- *Interpretación 2, aprobada con una precisión.* La clase `justificacion_matematica`, el esquema 0.3.1 y el compromiso 0.2.0 quedan aprobados. Además, la justificación registrada debe llevar su propio alcance estructurado, y la pertinencia se comprueba entre la justificación, la condición y la afirmación. No basta el alcance que le atribuye el compromiso que la cita. No se introduce un verificador de demostraciones (K25b).
- *Interpretación 4, corregida.* El revisor aportó un contraejemplo con tolerancia 0 a la observación de Claude: la afirmación compromete los entregados de ambos brazos y los pendientes solo de la referencia, y el testigo declara solo los pendientes. La afirmación supera la admisión de la Δ, y el testigo no puede quedar excluido por ella. Pasa a ser K28b, que deben ejecutar el r4 y el producto.

**Revisión diferencial de Astra sobre `8f6b064` y decisiones A1–A5 (11 de diciembre de 2026).** Astra señaló cuatro cuestiones de contrato de gravedad alta, todas confirmadas por Claude contra los documentos, y precisiones sobre R01b, R11b, S2 y S3. Su criterio de cierre de T1 es que un tercero pueda derivar del contrato cuándo conservar un acierto, cuándo admitir una preferencia condicionada y qué evidencia autoriza excluir una alternativa. El investigador aprobó A1–A5 con las precisiones del revisor:

- **A1. Pertinencia hasta el predicado.** Contraejemplo: G05 con `= 0` y la misma justificación. La justificación registrada declara el predicado exacto, las premisas requeridas, el carácter y la conclusión. Se exige identidad del predicado. Una condición necesaria no se interpreta como suficiente. La comprobación es documental (K25c).
- **A2. Premisas contrastables siempre.** Contraejemplo: una asumida sin comprobación de aplicabilidad que elude la refutación. Hay un vocabulario cerrado y se contrastan siempre que exista evidencia autorizada. Resultado y ámbito por premisa. Una premisa de una hipótesis no se extiende a la familia, y su refutación impide la inferencia que depende de ella sin excluir por sí sola la hipótesis (K26e, K26f).
- **A3. Lecturas auxiliares.** K29b era ambiguo frente a R13. El predicado autoriza la lectura de las celdas exactas que necesita, y se distinguen los observables de E3, los de las condiciones y los de E4 (K29b-1, K29b-2).
- **A4. Tres modos de la Δ para un testigo.** Directa, derivada y fuera de alcance. Una Δ fuera de alcance nunca excluye. Lo cubren K28b y el control positivo K28c (tolerancia 1 por entrega, 0 en Δ), además de K28d.
- **A5. Precisiones secundarias.** R01b: E3 aparte y un rechazo que no es evidencia. R11b: designación. S2: «no certifica la constancia». S3: estado de exclusión por rival.

**Oráculo.** r3 no se modifica: ejecutaba fielmente decisiones que la auditoría mostró insuficientes. Las reglas que cambian (S1–S6 de [`T0_T1_CAMBIOS_0.2.3.md`](T0_T1_CAMBIOS_0.2.3.md)) se comprobarán con un delta r4 independiente. Las demás son de admisión o del producto, y las cubren las pruebas K22–K33 (matriz de regresiones, sección 2.7).

### 11.1 Delta r4 del oráculo (11 de diciembre de 2026)

GPT construyó el delta independiente r4 sobre 9c2cfd5. Se copia en `oraculo/spec008_t0_t1/r4/` sin modificar r3 ni ningún archivo del paquete. El producto no lo importa.

- `verificar.py`: 13 archivos del manifiesto verificados, 4 salidas regeneradas byte a byte, 24/24 pruebas y 9/9 mutaciones detectadas.
- `replay_r3.py`: los 38 archivos de r3 coinciden con los hashes fijados; las 76 entradas históricas se reproducen y, contrastadas con 0.2.3, ninguna cambia de estado científico (tampoco E2). Diferencias no científicas: K03 y A07 recuperan `entregados_total` = 180 en ambos brazos (S1). Casos frontera: K21c (testigo `solo_delta` sin métrica en la afirmación; en 0.2.3 se rechaza en T0 y la prueba del producto debe reescribirse con métrica), A20_prediccion_unica y A22_todo_pendiente (R11b los rechaza en el producto; sus datos deben completarse allí). La mayoría de los casos usan justificaciones sintéticas de compatibilidad como adaptación.
- Corrección documental única: **K28d**. R08 impide acreditar la compatibilidad también de las rivales cuando falta una Δ exigida; sin rival compatible, R10.2 da E5 `no_evaluado`. El testigo conserva `indeterminado` y la Δ pendiente.
- r4 añade un control más discriminante para K25c (`K25c_G05_predicado_verdadero`): fuente histórica C1 de G05 con el predicado invertido, que sí se cumple.
- Observación de redacción en el DICTAMEN de r4: dice que en K28d «MAQ conserva su residuo de flujo», pero la salida muestra MAQ `indeterminado` sin certificados. No afecta a ningún estado.

### 11.2 Implementación consolidada de 0.2.3 en el PR 21 (11 de diciembre de 2026)

Autorizada por el investigador sobre 2db7766. Implementa S1–S6, P1–P6 y A1–A5 contra el contrato aprobado y el oráculo r4, que no se modifica. Los resultados de Actions (batería, contrastes r3/r4, fronteras y mutaciones) se asocian al SHA del commit y se informan en el PR.

**Producto.** `adjudicacion.py` 0.4: prerrequisitos por agregado con lecturas auxiliares (S1); abstención por libres por jornada solo con vía E4 y `resultados_por_via` (S2); conflicto entre vías antes del parcial, con exclusión exhaustiva, de puntos explorados o no resuelta (S3); premisas con declaración y ámbito, contraste siempre de las del vocabulario (incluido `contexto_comun.estado_inicial_declarado`) y abstención por premisa refutada o a verificar sin resultado (S4); justificación de clase `justificacion_matematica` con acreditación, pertinencia contra su alcance y `comprobacion_matematica: no_realizada` (S5, A1); R01b, R11b, unidad del predicado, comprobaciones exhaustivas de E7 e invariante `sin_escenario` (P1–P4, P6). `diagnostico.py`: modos de Δ directa, derivada y fuera de alcance del testigo, proyección estricta indeterminada y jornadas de la Δ directa en la máscara efectiva (S6, A4); limitación de entradas independientes solo si los brazos difieren (P5). Esquemas: `compromiso-0.2.schema.json` (0.2.0; 0.1 se conserva sin uso) y expediente 0.3.1 (alcance de la justificación y `resultados_por_via`).

**Fronteras.** K21c: la afirmación incorpora la métrica y el testigo declara solo `delta_entregados_total` (representación de T1 del `solo_delta` de r3); se conserva la propiedad examinada (testigo no excluido, E5 parcial, E6 preferencia condicionada). A20: la configuración original se rechaza en T0 (R11b, MAQ sin predicción) y se añade el control admitido con las dos predicciones (E6 cumple PER); la propiedad de r3 (una sola predicción no separa) se conserva con una familia de una sola rival, que cumple R11b (E6 abstención). A22: la comprobación original de realizaciones pendientes se conserva en `test_diagnostico.py`; se añade la atribución con las dos predicciones (E3 cumple, E4 no_evaluado, E6 parcial «rivales no resueltas», como r3). K03 y A07: `entregados_total` = 180 en ambos brazos, consecuencia esperada de S1.

**Errata registrada (K28d).** El DICTAMEN de r4 dice que en K28d «MAQ conserva su residuo de flujo»; la salida congelada de r4 muestra MAQ `parcial`, con el vector `indeterminado` y sin certificados. Los materiales congelados no se modifican; vale la salida.

**Discrepancias con r4 y su origen.**

1. *Estado del modelo testigo en K28d.* Producto `no_evaluado`; r4 `parcial`. Origen: regla del producto desde el PR 5 (un modelo sin ninguna fila evaluada es `no_evaluado`); en K28d la fila Δ es la única del testigo y queda sin evaluar. En ambos el vector es `indeterminado`, la Δ queda pendiente y E4, E5 y E6 coinciden. No se ajusta ni el oráculo ni el producto.
2. *E6 sin rival compatible en E4 y todas sin evaluar.* r4 da `parcial` («rivales no resueltas») siempre que alguna rival no esté excluida exhaustivamente. El producto da `parcial` en ese caso, salvo cuando la vía E4 es la única y ninguna rival tiene filas evaluadas, en que da `no_evaluado` (precedencia R04 (2) del producto desde cd3041a, sin base que comparar). Ningún caso de r3 ni de r4 ejerce esa combinación; con la vía E3 presente (A22) coinciden.
3. *Precedencia de la premisa a verificar sin resultado frente a E3 sin agregado.* Se sigue r4 (la premisa primero): la prueba que comprobaba E3 sin agregado declara ahora la premisa `asumida` y añade el caso `a_verificar` con abstención.

**Adaptaciones de las regresiones nuevas** (`tests/test_regresiones_023.py`). `perfiles_del_plan:p` de r4 se representa con el plan registrado `plan-e2@1`, cuyos perfiles no contienen los observados. S3_no_resuelta deja pendiente un segundo vector de MAQ (capacidad 3) porque MAQ@6 no representa el vector (2, 3). K28_directa_igual no se reproduce: ningún modelo testigo registrado tiene capacidades (2, 3). `test_faltas_ausencia` (prueba del PR 4): sin los pendientes de la referencia, E3 pasa de `no_evaluado` a `cumple` por S1.

**Mutaciones.** `tests/mutaciones/pr6.json` regenerado: 13 mutaciones dejaron de aplicar porque el código que mutaban cambió y se sustituyen por equivalentes sobre el código nuevo; se añaden las de S1–S6, P1–P6 y A1–A5. En la primera ejecución sobrevivieron 3 de 79: dos mutaban constantes de S1 que `agregados()` no usa (se sustituyen por mutaciones sobre `agregados()` y sobre la lectura auxiliar) y la de «una sola predicción», que solo es alcanzable con una familia de una rival (se añade ese control a A20) (generador en los archivos del proyecto, `t0-t1/generar_mutaciones_pr6_023.py`).

### 11.3 Correcciones finales de T1: SPEC-008 0.2.4 (11 de diciembre de 2026)

Las autorizó el investigador tras el dictamen científico de Astra sobre `a9b71bd` y el contraste independiente (experimento de jornadas omitidas y `inicios_distintos.py`, en los archivos del proyecto, `t0-t1/jornadas-omitidas-a9b71bd/`). Decisiones D1–D6. No hay r5: los oráculos r3 y r4 se conservan congelados y sus pruebas y contrastes siguen ejecutándose sin cambios.

**Producto** (`adjudicacion.py` 0.5):

- D1: las tres comprobaciones existentes recorren el universo declarado. Se añade el resultado `sin_instancias`, que como premisa es desconocida.
- D2: comprobación `contexto_comun.estado_inicial_igual_entre_brazos`.
- D4: soporte por premisa en `condiciones[].premisas[].soporte` y `lecturas_premisas` del detalle. El contenido registrado no cambia de forma. `condicionada_a` conserva `{premisa, declaracion, resultado}`.

**Interpretaciones a confirmar:**

1. En las comparaciones entre brazos, el universo es cada jornada con algún grupo declarado, con el par de brazos. Si el contexto declara un solo brazo de una jornada, el par sigue exigiéndose, de modo que la premisa queda pendiente.
2. El estado inicial observacional de un brazo es pendientes − entradas + entregados del minuto 0, por la conservación de E2. Es una identidad de la frontera, no una ley de modelo.
3. En los compromisos de las pruebas, la igualdad inicial lleva la misma declaración que la igualdad de entradas (las dos mitades de P1).
4. La discordancia declarativa de `perfiles_del_plan` se registra en el soporte y en el motivo, pero no cambia el resultado observacional.

**Expectativas históricas afectadas** (registradas sin alterar los resultados originales de r3/r4 ni del experimento):

- Experimento sobre `a9b71bd`: los 8 escenarios que diferían (EQ-02/03/04, EQ-10, INI-02/03, PLA-02/03) dan ahora lo esperado. EQ-04 e INI-03 se resuelven con D1.
- El contraejemplo de inicios distintos daba E6 `cumple` a favor de PER en `a9b71bd`. Ahora da abstención (paso 4, igualdad inicial refutada por la declaración) y E3 se conserva.
- G10b y la variante S4 de entradas idénticas asumidas: `premisas_verificadas` incluye ahora también la igualdad inicial. E6 no cambia.
- En r3/r4, todo caso que exija la vía E3 o E4 de G05/G06 requiere ahora, en el producto, la premisa de igualdad inicial en la justificación registrada. Los oráculos no la conocen, y sus salidas quedan como referencia histórica. En los fixtures transcritos (Q₀ = 0 en ambos brazos, minuto 0 completo) queda verificada, por lo que ningún estado transcrito cambia.

**Aceptación dirigida.** `tests/test_aceptacion_t1.py` contiene 25 pruebas (con subcasos):

- EQ-01–EQ-11 (EQ-11 es nuevo: una jornada no declarada con entradas distintas no altera la premisa).
- INI-01–INI-04 y PLA-01–PLA-05.
- IN01–IN08: inicios distintos, iguales nulos, iguales no nulos con la misma capacidad, iguales no nulos con capacidades distintas (control nuevo), igualdad declarada sin minuto 0 completo, contraejemplo observacional con precedencia de R04a y omisión de la igualdad inicial en el compromiso.
- `sin_instancias`.

**Mutaciones.** `tests/mutaciones/pr6.json` se regeneró con `t0-t1/generar_mutaciones_pr6_024.py`: 92 mutaciones. Se retiraron 4 cuyo código se reescribió y se sustituyeron por equivalentes; se añadieron 12 de D1, D2 y D4.

**Ratificación y precisión del 11 de diciembre de 2026 (candidato `e2d5092`).** El investigador dio dictamen favorable a D1–D5 y ratificó las cuatro interpretaciones con estas precisiones:

1. Toda comparación entre brazos exige el par completo, y exigir el par no autoriza leer un brazo no declarado.
2. La reconstrucción del estado inicial por conservación se aprueba, bajo la frontera física vigente y con procedencia explícita.
3. La misma declaración para las dos mitades de P1 vale solo para los fixtures actuales. Cada premisa conserva su declaración independiente.
4. La discordancia declarativa se registra aparte, y se conservan las precedencias de E2 y E6.

Además, acepta el límite de T1 sin demostrador.

El contraste dirigido (`t0-t1/brazo-no-declarado-e2d5092/`) mostró que, en `e2d5092`, la comprobación de entradas idénticas leía el brazo no declarado de una jornada que tenía otro brazo declarado. Con él verificaba (F1, E6 `cumple` sobre datos no comprometidos) o refutaba (F3, F6, F7). La igualdad inicial también refutaba con el minuto 0 de ese brazo (F5, F6).

**Corrección mínima autorizada.** Las dos comprobaciones distinguen ahora el universo de obligaciones del conjunto de observaciones autorizadas (`observaciones_autorizadas` en el soporte). Un brazo no declarado deja pendiente la obligación de su jornada (`brazos_no_declarados`, motivo «par pendiente por brazo no declarado»), y sus filas no se leen. E2 y R04a no cambian.

Aceptación: `test_F1_a_F5…`, `test_F6_F7…` y `test_F8…` en `tests/test_aceptacion_t1.py`. Se añaden dos mutaciones de esta frontera.

Resultado esperado de los escenarios: F1–F5 dan abstención por «premisa a verificar sin resultado» y nunca por premisa refutada, con E3 conservado. En F6, con las dos mitades de P1 asumidas, E6 conserva la preferencia condicionada y solo el estado inicial declarado figura como verificado. F7 verifica los perfiles del plan sin leer el brazo. F8 no lee la jornada no declarada.

Expectativa histórica afectada: los resultados de F1, F3, F5, F6 y F7 en `e2d5092` (documentados en el contraste) cambian a los indicados. Los oráculos r3 y r4 no cambian, y las pruebas que transcriben sus casos siguen pasando sin modificaciones (batería en Actions sobre el SHA candidato).

**Pertinencia entre instancias (11 de diciembre de 2026, dictamen diferencial de Astra sobre `c27e8c2`).** El dictamen mostró que la G05 aceptaba como pertinente el cierre de la referencia de otra jornada. Con jornadas 6 y 11 declaradas, máscara en la jornada 6 y 9 pedidos en un solo minuto (capacidades 2 y 3), la condición sobre la jornada 11 se declaraba coherente. En la variante directa (pulso al minuto 0 en la jornada 6), E6 daba `cumple` a favor de MAQ con Δ = 0, apoyado en el saldo final 7 de la jornada 11. El paquete de reproducción se conserva congelado, sin modificar, en `t0-t1/astra-diferencial-c27e8c2/`.

El investigador aceptó el hallazgo y fijó la distinción entre disponibilidad de la evidencia, autorización para usarla y pertinencia para la instancia concreta de la conclusión.

*Decisión normativa (R11a, R11.2).* La pertinencia incluye la correspondencia entre la instancia de la condición y la de la conclusión autorizada por el lema:

- En la vía E3 (G05), la jornada del predicado es la jornada del Δ que mide E3 (`jornada_e3`, la de la máscara).
- En la vía E4 (G06), la jornada del predicado es una de las jornadas cuyas trayectorias compara E4 (`jornadas_trayectorias`: las que tienen ambos brazos en la máscara de algún observable).

Una aplicación a otra instancia es una justificación no pertinente, con el motivo «instancia: …». Por R11.2, E6 se abstiene, y E3 y E2 conservan su resultado. La justificación registrada es la misma para cualquier jornada: no hay una por jornada, ni un motor de unificación, ni un lenguaje nuevo. La correspondencia se registra en `justificacion.instancia` (`jornada_condicion` y `jornada_conclusion` o `jornadas_conclusion`).

*Alternativa descartada.* El rechazo en T0 (`SPEC008-COMPROMISO`) no se adopta. No hay razón contractual para preferirlo: la pertinencia ya es un nivel de la adjudicación con su precedencia, y T0 no conoce el resultado de E3 que hay que conservar.

*Proyección y tolerancia en G06 (ratificado por el investigador el 11 de diciembre de 2026, 19:37 UTC).* Además de la jornada, se registra en `instancia.proyeccion`, por observable, si la máscara cubre las trayectorias de esa jornada completas en ambos brazos (`completa`) y con qué tolerancia. La completitud de la proyección y la tolerancia se registran, pero por sí mismas no son requisitos adicionales de pertinencia documental. Se distinguen expresamente tres cosas:

1. La divergencia de trayectorias completas exactas que demuestra el lema de G06.
2. La correspondencia entre la instancia de la condición y la instancia de la conclusión.
3. La separación efectivamente acreditada por E4, bajo las máscaras, observaciones y tolerancias comprometidas.

G06 no garantiza que una proyección parcial o con tolerancia conserve la divergencia. Tampoco implica que esas proyecciones sean necesariamente incapaces de discriminar rivales. Se conservan K28c, Q2 (fila Δ) y los controles del puerto 5.

*Lecturas auxiliares.* Siguen permitidas fuera de la máscara. La correspondencia se exige sobre el índice de jornada, no sobre la presencia de las celdas en la máscara.

*Aceptación (`tests/test_aceptacion_t1.py`).*

- `test_G05_cuatro_variantes_de_Astra` usa los datos de `dias.py`, con los sha256 de los CSV comprobados contra el paquete. Resultados:
  - Directo, condición en la jornada 6: `abstencion` en el paso 3 (condición no satisfecha, saldo 0).
  - Directo, jornada 11: `abstencion` en el paso 2 (no pertinente).
  - Inverso, jornada 6: `cumple` a favor de PER, preferencia condicionada.
  - Inverso, jornada 11: `abstencion` en el paso 2.
  - En las cuatro, E2 da `cumple` y E3 da `cumple` con jornada 6 y Δ 0 (directo) o 1 (inverso).
- `test_G06_controles_de_instancia` (componente, sobre `evaluar_justificacion` con `dec-just-o2` registrada) cubre:
  - jornada pertinente;
  - jornada ajena (incluida una jornada con un solo brazo en la máscara) → incoherente;
  - E4 con dos jornadas, con la condición pertinente sobre cualquiera de ellas;
  - lectura auxiliar de `pendientes_maximo` con la máscara solo sobre `entregados`;
  - proyección parcial y con tolerancia, registradas.

*Mutaciones.* Se añaden cuatro al regenerador:

- jornada E3 ignorada;
- jornada E4 ignorada;
- E4 admite jornadas con un solo brazo;
- E4 impone una jornada única.

*Expectativa histórica afectada.* En `c27e8c2`, la variante directa con la condición en la jornada 11 daba E6 `cumple` a favor de MAQ, y la inversa con la jornada 11 daba `abstencion` por condición no satisfecha. Ahora las dos se abstienen por falta de pertinencia (paso 2). Las otras dos variantes no cambian. Los oráculos r3 y r4 no cambian, y las pruebas que transcriben sus casos no se modifican.

*Candidato funcional.* `ce4e68420ce59b498eacecfae475f4ea260cfcf6`, validado en Actions (run 48855529243, 30 trabajos en verde):

- batería: 339 de 339 pruebas, sin skips ni fallos;
- validador, r3 y r4: OK;
- `replay_r3`: 76 de 76 casos, sin diferencias;
- mutaciones: 98 de 98 detectadas.

El informe consolidado está en `t0-t1/candidato-ce4e684/INFORME.md`. Los commits posteriores a `ce4e684` son exclusivamente documentales.

*Límites que permanecen (reconocidos expresamente en el informe consolidado).*

1. La nueva correspondencia de instancia de G06 se ha contrastado solo a nivel de componente (`evaluar_justificacion`), no mediante una adjudicación completa nueva con PySD. Las adjudicaciones completas de G06 que ya existían siguen pasando con condiciones pertinentes, pero ninguna ejerce una condición ajena.
2. En G06, la completitud de la proyección y la tolerancia solo se registran. La separación bajo proyecciones parciales o con tolerancia la decide E4, y el lema no se extiende a esos casos.
3. Sin demostrador, T1 no detecta una justificación registrada con una traducción incompleta del lema. Es un límite aceptado.
4. La correspondencia de instancia se exige sobre el índice de jornada, el único índice de instancia que representa T1. Los tramos de minutos quedan para T2.
