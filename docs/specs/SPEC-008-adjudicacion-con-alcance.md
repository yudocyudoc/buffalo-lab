# SPEC-008 · Adjudicación con alcance (T0/T1)

| Campo | Valor |
| --- | --- |
| Estado | Cerrada en 0.2.4 (cierre de T0/T1 ratificado por el investigador el 11 de diciembre de 2026; [acta](../propuestas/CIERRE_T0_T1.md)) |
| Versión | 0.2.4 |
| Depende de | SPEC-001 0.3.1 → 0.3.2, SPEC-003 0.3 → 0.3.1, SPEC-005 0.2 → 0.3, SPEC-006 0.3 → 0.4, SPEC-007 0.1.1 → 0.2, esquema del expediente 0.2.0 → 0.3.0 → 0.3.1, esquema del compromiso 0.1.1 → 0.2.0. Todos los cambios del expediente son aditivos; los deltas están en [`docs/propuestas/deltas/`](../propuestas/deltas/) |
| Corte vertical | Corrige los pasos 4, 6 y 7 del corte A; prepara el corte B (modelos parciales y dinámica, T2/T3) |
| Principios de arquitectura | 4 (compatibilidad observacional no es validez), 5 (abstenerse es válido), 6 (rivales vivas hasta que la evidencia las separe) y los principios rectores del investigador del 8 de diciembre de 2026 (sección 1) |
| Origen | Registro de defectos de la investigación `caf-411eee5c4607` (rama `investigacion-caf-411eee5c4607`, commit `d931a34`): L1–L6, D1, O1, O2, defectos 1–4. Auditorías independientes de Astra, fases 1 a 3 (C1–C6, contraejemplo de E4), y auditoría científica del PR 6 (`cd3041a`, 10 de diciembre de 2026; citada como AST-PR6). Trazabilidad completa en [`T0_T1_TRAZABILIDAD.md`](../propuestas/T0_T1_TRAZABILIDAD.md) |

**Cambios 0.2.3 → 0.2.4 (11 de diciembre de 2026, correcciones finales de T1 tras el dictamen científico de Astra sobre el PR 21, `a9b71bd`).** Recoge las decisiones D1–D6 ratificadas por el investigador. Los oráculos r3 y r4 se conservan congelados como referencias históricas y no hay r5. Las expectativas históricas afectadas se registran en el anexo de trazabilidad (§11.3) sin alterar sus resultados originales:

1. *Universo de las premisas (D1).* El universo de cada comprobación del vocabulario contrastable lo fijan los grupos (brazo, jornada) declarados en `contexto_comun.entradas.perfiles` antes del contraste. No lo fijan los datos recibidos, la intersección de brazos presentes, la máscara de E3/E4 ni la desaparición de grupos completos. Una fuente legítimamente parcial declara un universo menor en el contexto. Dentro del universo, un contraejemplo refuta aunque falten datos, y sin contraejemplo una obligación pendiente deja la comprobación `no_evaluable`. Un universo no vacío sin observaciones también es `no_evaluable`. Un universo vacío es `sin_instancias`: como premisa equivale a desconocida y nunca aporta evidencia positiva. Las observaciones fuera del universo no alteran el resultado (R12). En las comparaciones entre brazos, un brazo no declarado deja pendiente la obligación de su jornada y sus filas no se leen (precisión del 11 de diciembre, escenarios F1–F8).
2. *Igualdad del estado inicial entre brazos (D2).* Se añade al vocabulario `contexto_comun.estado_inicial_igual_entre_brazos`, distinta de la igualdad de entradas y de la coherencia observacional de cada estado inicial declarado (`contexto_comun.estado_inicial_declarado`). P1 de los lemas de G05 y G06 («mismas llegadas y mismo estado inicial») se traduce en dos premisas contrastables. La traducción completa de P1–P5 está en el anexo (§4).
3. *G06 (D3).* Bajo las premisas exactas del lema, el máximo positivo de los cierres de la referencia es condición necesaria y suficiente para que las trayectorias completas difieran. Se elimina «no necesaria». T1 sigue usando solo la implicación suficiente, y el esquema de justificaciones no cambia.
4. *Trazabilidad de las premisas (D4).* Cada comprobación registra su soporte en el detalle: fuente, universo esperado, operandos, observaciones recibidas y comprobadas, pendientes, contraejemplos y resultado. Son lecturas auxiliares de las premisas, separadas de su declaración, y no entran en la cobertura de E4.
5. *Aceptación dirigida (D5).* `tests/test_aceptacion_t1.py` recoge los 19 escenarios del experimento de jornadas omitidas, los controles de estados iniciales y los controles nuevos.
6. *Pertinencia entre instancias (precisión del 11 de diciembre de 2026, dictamen diferencial de Astra sobre `c27e8c2`).* Se distinguen la disponibilidad de la evidencia, la autorización para usarla y su pertinencia para la instancia concreta de la conclusión. Una observación autorizada y una justificación válida no bastan si se aplican a otra instancia de la afirmación. La pertinencia de R11a incluye ahora la correspondencia entre la instancia de la condición y la de la conclusión que autoriza el lema. En G05, la jornada del predicado es la del Δ que mide E3. En G06, es una de las jornadas cuyas trayectorias compara E4. El lema sigue siendo reutilizable con una sola justificación registrada. Una aplicación a otra instancia es una justificación no pertinente (R11.2): E6 se abstiene y E3 conserva su resultado. No se rechaza en T0, porque la pertinencia ya es un nivel de la adjudicación y el rechazo en T0 no aporta nada contractual. Aceptación: las cuatro variantes del paquete de reproducción de Astra (G05-I) y los controles de G06 (G06-I).

**Cambios 0.2.2 → 0.2.3 (10 de diciembre de 2026, corrección tras la auditoría científica de Astra sobre el PR 6, `cd3041a`).** Recoge las decisiones D1–D7 aprobadas por el investigador, con las precisiones del revisor, y las correcciones H2, H3a–H3d, H4 y la del ejecutor. El expediente, el oráculo r3 y los materiales de la auditoría no se modifican retroactivamente. La semántica que cambia respecto de r3 está en la matriz [`T0_T1_CAMBIOS_0.2.3.md`](../propuestas/T0_T1_CAMBIOS_0.2.3.md), que sirve de base al delta independiente r4 del oráculo. El oráculo r3 no era un programa defectuoso: ejecutaba fielmente decisiones que la auditoría mostró insuficientes.

1. *Modelos compartidos entre rivales (D6; AST-PR6 H1).* En un compromiso con alguna afirmación por la vía E4, un mismo modelo no puede figurar en dos rivales: `SPEC008-COMPROMISO` como **restricción de representación de T1**. No es un juicio científico sobre la familia: una representación matemática puede corresponder a varias explicaciones, y dos hipótesis que comparten modelo con dominios distintos pueden ser distinguibles. La relación múltiple entre modelos e hipótesis queda para T2. Un rechazo de representación no cuenta como evidencia contra ninguna hipótesis (R01b, R16; K22).
2. *Una predicción por rival en la vía E3 de una atribución (H2, A5).* La separación por E3 se formula por rival. El compromiso designa exactamente una predicción por rival en una atribución con vía E3. La regla no limita las predicciones que conserva el expediente ni las afirmaciones `prediccion_escalar` (R11.5, R11b; K23).
3. *Justificación en tres niveles (D1, A1).* Se distinguen la acreditación documental, la pertinencia y la comprobación matemática, que T1 nunca realiza. La justificación registrada declara el predicado exacto que autoriza, las premisas requeridas, su carácter (necesaria o suficiente) y la conclusión. La pertinencia exige que el predicado de la condición sea idéntico al autorizado, que estén todas las premisas requeridas y que la conclusión coincida con la afirmación. Una referencia válida no se presenta como demostración verificada (R11a; K25).
4. *Premisas declaradas (D1, A2; H3c).* El compromiso declara cada premisa como `asumida` o `a_verificar`, con su ámbito (familia o hipótesis). Las premisas del vocabulario contrastable de T1 se contrastan siempre con la evidencia autorizada, cualquiera que sea su declaración, y el resultado se registra por premisa. Una desconocida nunca pasa a asumida si se declaró `a_verificar`. Una refutada impide la inferencia que depende de ella. Una premisa de una hipótesis no se extiende a la familia. La precedencia de R04a se conserva (R11, R11a; K26).
5. *Unidades y comprobaciones exhaustivas (H3a, H3d).* La unidad del predicado debe ser la de los observables del agregado, porque T1 no convierte unidades. Una comprobación de E7 que encuentra un contraejemplo da `no_cumple`, aunque falten datos en otro punto (R11a, R12; K24, K27).
6. *Fila Δ y testigos (H4, A4).* Para un testigo, la Δ tiene tres modos: directa (`delta_<metrica>`), derivada de observables autorizados o fuera de alcance. Una Δ fuera de alcance nunca excluye. Una afirmación con `metrica` cuya máscara no cubre la Δ se rechaza. Se comprueban el caso discriminante K28b (tolerancia 0) y el control K28c (tolerancia 1 por entrega y 0 en Δ) (R01a, R08; K28).
7. *Prerrequisitos por agregado y lecturas auxiliares (D2, A3; H5).* Cada agregado exige solo la información que matemáticamente necesita. E2 conserva su evaluación propia. Una condición autoriza la lectura auxiliar de las celdas exactas que necesita, y se distinguen los observables de E3, los de las condiciones y los de E4 (R06a, R11a, R13; K29).
8. *Preferencia solo predictiva con parámetros libres por jornada (D3, A5; H6).* Una atribución solo por la vía E3 puede dar `cumple` con `naturaleza: solo_predictiva` aunque los parámetros sean libres por jornada. No implica constancia paramétrica ni atribución estructural. Con la vía E4, E6 se abstiene porque esa vía no certifica la constancia, no porque falte una realización compartida (R08, R11; K30).
9. *Conflicto entre vías (D4, A5).* Si E3 y E4 apuntan a rivales distintas, E6 es `abstencion` antes que `parcial` y conserva el resultado de cada vía, con el estado de exclusión de cada rival en E4 (R11.5; K31).
10. *Ámbito temporal de T1 (D5).* En T1 el predicado se refiere a la jornada completa. Los tramos de minutos quedan para T2 (R11a, sección 2).
11. *Restricción del ejecutor.* No se declara la necesidad de entradas independientes cuando las series observadas y declaradas de los dos brazos coinciden (R08; K32).
12. *Jornada de la máscara sin escenario (caso pendiente del PR 5).* Solo puede figurar como `sin_escenario`. Sus filas cuentan como esperadas y no evaluadas (R08, R13; K33).

**Cambios 0.2.1 → 0.2.2 (9 de diciembre de 2026, corrección documental tras la revisión del oráculo independiente, PR 1).** Incorpora las seis decisiones de contrato ratificadas por el investigador sobre las precisiones P1–P7 del oráculo (anexo de trazabilidad, sección 8). Sin motores, servicios, campos ni ontología nueva; ningún resultado numérico cambia:

1. *Dominio vacío y búsqueda incompleta (P1).* «Ninguna realización compatible» no es «todas excluidas»: el dominio vacío exige un certificado de incompatibilidad por cada realización. `sin_supervivientes_en_busqueda_incompleta` exige además al menos un vector ejecutado, certificado en todos los ejecutados y una búsqueda de realizaciones incompleta; la cobertura de filas incompleta no lo activa (R09; G07, K03, A13, A22, A23).
2. *Testigos y dependencias (P2).* La dependencia de E6 respecto de E4 en R04a se refiere a la E4 de las rivales. Un testigo pendiente o limitado reduce E5 y el alcance de E6; no anula la separación entre rivales ya resueltas (R04a; K21, A06, A19).
3. *Permutación frente a autenticación (P3).* K06 comprueba invariancia de los cálculos E2–E5; E1 y E6 se rigen por R04a. Una reserialización no es una certificación externa (R16; K06, K12, K12_empirico).
4. *Precedencia en E6 (P4).* Integridad interna fallida → no se calcula; huella externa fallida o E2 `no_cumple` → E6 `abstencion`, conservando los cálculos permitidos; dominio vacío certificado → E6 `no_cumple`, aunque falte o no se cumpla la condición informativa o E3 no se haya evaluado; después, las demás reglas de R11. El rechazo certificado de la familia no es una atribución causal (R04a, R09, R11; A03, A04, G04b, A12, K15).
5. *Observable ausente (P5).* La regla específica de R08 («no recibido» → `no_evaluado`) prevalece sobre `parcial` de la precedencia general para un modelo sin certificado; un certificado vector por vector en otro observable recibido sigue dando `no_cumple` (R04, R08; K03, A07).
6. *Sin cambio (P6, P7).* K20 y la preferencia solo predictiva de G10b se mantienen.
7. *Explicitación derivada de los controles del oráculo.* Sin separación en R11.5 (más de una rival compatible, vías E3 y E4 que favorecen rivales distintas, o una sola predicción en la vía E3), E6 es `abstencion` (A17, A18, A20). Es lo que el oráculo revisado ejecuta; se recoge para que el contrato no dependa de una interpretación. Ratificado por el investigador al aprobar el PR 1, conservando las precedencias anteriores.

**Cambios 0.2 → 0.2.1 (9 de diciembre de 2026, corrección documental tras la revisión favorable de 0.2).** Seis ajustes puntuales, sin motores, servicios ni ontología nueva:

1. *Exclusión incompleta de una rival.* Una rival `no_cumple` solo en los puntos explorados de una muestra no cuenta como excluida para E6: E6 queda `parcial` con `alcance: relativa_a_puntos_explorados` (R08, R11; K17).
2. *Existencia frente a enumeración.* Se distinguen propiedades existenciales (una realización compatible basta) y universales (exclusión, identificación, dominio vacío). La completitud del conjunto de vectores compatibles se deriva de `cobertura_realizaciones`; no se añade campo (R04, R08, `SPEC008-ALCANCE`; K18).
3. *Origen de los datos.* La integridad documental (E1) se separa del origen (`empirico`, `simulado`, `sintetico`), derivado de la procedencia, el soporte y las limitaciones existentes. `empirico_sin_huella_externa` solo se asigna a fuentes de origen empírico. Se precisa el fallo de integridad interna (R04a, R05; K19, K20).
4. *Testigos y cobertura.* E5 solo es `cumple` si todos los testigos declarados quedan excluidos de forma comprobada y exhaustiva en los observables de la afirmación; se distingue «ningún testigo compatible encontrado» de «todos los testigos excluidos». Sin rival compatible, E5 no emite identificación (R10; G06b, K21).
5. *Justificación de G06.* La demostración del anexo cubre estados iniciales iguales, nulos o no; se declara que `pendientes_maximo` es el máximo sobre los cierres (anexo, sección 4).
6. *Regresiones.* Nuevas G06b, G10b, K17–K21; G10 comprueba la prohibición de inferir adecuación estructural desde la envolvente; los fixtures sintéticos llevan `uso_autorizado: diagnostico_matematico`.

**Cambios 0.1 → 0.2 (9 de diciembre de 2026).** Revisión con las tres decisiones ratificadas por el investigador, las correcciones de la sección 6 del documento de continuidad del 8 de diciembre y los cuatro cambios de redacción aceptados por el investigador el mismo día (nombre `valores_alcanzados`, testigos sin cambio de esquema, precedencia de E1 sobre E6 con G04/G04b, justificación matemática de las condiciones de G05 y G06). Las cifras de C1–C6 y G08 fueron verificadas por un revisor contra el paquete original de Astra (anexo, sección 3):

1. *Testigos (decisión D-1, ratificada).* El rol `testigo` lo asigna el compromiso a un modelo existente; no es una propiedad del modelo ni una clase nueva, ni una hipótesis rival ficticia. Se especifica qué declara cada testigo y se distinguen rivales compatibles de testigos compatibles (R01, R10). El esquema ya admite un modelo sin `hipotesis_refs`; la restricción está en SPEC-006 R01, que se adapta para planes de diagnóstico (delta de SPEC-006).
2. *Condiciones informativas (D-2, ratificada).* Se separan declaración, justificación matemática y comprobación de cumplimiento (R11, R11a). El vocabulario de T0/T1 es mínimo, no un límite arquitectónico. G05 y G06 usan condiciones distintas con alcances distintos.
3. *Costo (D-3, ratificada).* Presupuesto operativo provisional de 600 s para G02; no es criterio de validez y agotarlo no descarta modelos (R19).
4. *Soporte y envolvente.* Cuatro nociones separadas: valores alcanzados por el plan, realización compatible en el contexto observado, exclusión de puntos explorados y exclusión exhaustiva. E3 puede favorecer una predicción; nunca identifica un mecanismo por sí sola (R07, R14).
5. *Cobertura de realizaciones.* Independiente de la cobertura de filas. El dominio declara si es finito y exhaustivo o una muestra. «Sin supervivientes» en búsqueda incompleta no es dominio vacío. Se separa «ninguna rival compatible» de «ninguna realización compatible» (R08, R09). La contradicción conjunta se certifica con vectores y residuos, sin exigir una fila imposible para todos.
6. *Dependencias entre evaluaciones.* Tabla de qué se calcula aunque falle otra evaluación y qué uso científico queda autorizado (R04a). Un fallo de huella externa no impide el diagnóstico matemático; impide presentar el dato como empírico autenticado.
7. *E5 estructurado.* El alcance de la conclusión (`preferencia_condicionada`, `identificada_frente_a_testigos`) es un campo, no solo una nota (R10, R11).
8. *Temporalidad.* Momentos separados de predicción, compromiso, regla adjudicadora y diagnóstico; el orden del registro no acredita desconocimiento previo (R15a).
9. *Estados y precedencia.* Se resuelve K03 frente a R08/R13; máscara explícitamente parcial; contradicción demostrada en un subconjunto; precedencia de estados y de fallos operativos (R04, R13).
10. *Linaje.* Ruta transitiva versionada por fuente; advertencia de posible reutilización, sin afirmar dependencia estadística (R17).
11. *Nombre del campo de soporte.* `incertidumbre.soporte` (0.1) chocaba con el `soporte` del esquema (estado lógico ATMS). Pasa a `incertidumbre.valores_alcanzados`.
12. *Identificadores de regresión.* Las regresiones de historia pasan de H01–H03 a **HX01–HX03** para no confundirlas con los hallazgos H01–H12 de Astra, que se citan como `AST-H01`… Se añaden K08–K16.

## 1. Propósito

En el corte A, una sola marca (`compatible` / `contradicho` / `discriminante`) mezcló preguntas distintas: si la entrega es íntegra, si es físicamente coherente, si el número observado cayó en el intervalo sellado, si los modelos reproducen lo observado, si la evidencia identifica la explicación, si favorece a una rival y si la conclusión se aplica fuera de la jornada observada. Esta especificación separa esas preguntas y obliga a que cada conclusión declare **qué afirma, sobre qué observables y con qué condiciones**.

No es una corrección universal hacia «contrastar toda la trayectoria». Una predicción escalar puede acertar aunque el modelo falle como explicación estructural, y eso debe poder registrarse tal cual. Lo que esta especificación prohíbe es que una evaluación diga más de lo que su alcance comprometió, y que lo recibido y no evaluado quede invisible. Las observaciones y el acierto escalar se conservan aunque caiga el modelo.

Principios rectores del proyecto (decisión del investigador; no dependen de T1):

1. Buffalo-Lab construye, investiga, contrasta, proyecta y revisa modelos de sistemas.
2. No es obligatorio construir modelos completos, pero se intenta al menos un modelo mínimo cuando sea científicamente justificable.
3. El desconocimiento se representa explícitamente, sin completar artificialmente el modelo.
4. El conocimiento modelado se acumula y evoluciona entre investigaciones.
5. El LLM y los componentes deterministas participan de forma complementaria.
6. El conocimiento válido sobrevive a la revisión de los modelos que contribuyeron a obtenerlo.

T0/T1 implementa una parte pequeña de estos principios (3, 5 y 6, en el alcance del corte A). T1 no demuestra identificación general ni transporte a otros contextos.

## 2. Alcance

**Dentro:**

- un **compromiso científico** mínimo (T0) que declara afirmaciones con alcance antes de una adjudicación;
- una **adjudicación** que emite siete evaluaciones separadas por afirmación: integridad, coherencia física, coincidencia predictiva, adecuación, identificabilidad frente a testigos, atribución condicionada y aplicabilidad;
- cobertura de filas (esperadas, recibidas, evaluadas) y cobertura de realizaciones (esperadas, ejecutadas, fallidas, pendientes);
- adecuación con parámetros compartidos cuando el compromiso lo declara;
- momentos separados de predicción, compromiso, regla y diagnóstico;
- condiciones informativas declaradas, justificadas y comprobadas, y abstención;
- tratamiento explícito del dominio compatible vacío, conservando el dato;
- linaje de calibración directo e indirecto a nivel de fuente;
- valores alcanzados distintos de la envolvente;
- regresiones con E4 original, E4 alterado, C1–C6 y controles de interfaz;
- compatibilidad de lectura con el expediente cerrado y sus vistas históricas.

**Fuera, y a qué etapa corresponde:**

| Fuera de T0/T1 | Etapa |
| --- | --- |
| Modelos parciales (regiones desconocidas, funciones parcialmente conocidas, realizaciones finitas) | T2 |
| Extensión dinámica mínima (stock en varios períodos, función compartida desconocida, dependencia del estado) | T2/T3 |
| Derivación automática de condiciones informativas y búsqueda de testigos | T2 (motor finito) y T4 |
| Vocabulario de condiciones más allá de los tres agregados de un brazo | Versión nueva justificada por un caso de aceptación |
| Relación múltiple entre modelos e hipótesis en la vía E4 (un modelo compartido por varias rivales) | T2 (restricción de representación de T1, R01b) |
| Predicados por tramo de minutos (ámbito temporal distinto de la jornada completa) | T2 (R11a) |
| Cotas con observaciones incompletas (por ejemplo, `pendientes_maximo > k` demostrado por una lectura parcial) | T2 (R06a) |
| Inversión exacta de restricciones, consultas de factibilidad (CP-SAT u otras) y otros motores matemáticos | Etapa específica posterior; no en T1 |
| Linaje por filas, transformaciones, roles de uso de datos y retractación con revisión de justificaciones | T3 |
| Optimización del costo del registro (O1) | T3 |
| Composición de modelos, IR común, análisis estructural antes de simular | T4 |
| Medición de la contribución del LLM frente a comparadores | T5 (el LLM participa como proponente desde T2) |
| Transporte a otros contextos, ruido, leyes probabilísticas | T4–T6 |

## 3. Definiciones

- **Compromiso.** Documento estructurado registrado en el expediente que declara las afirmaciones que se adjudicarán, su alcance y sus reglas. Puede proponerlo la función LLM; lo confirma una persona (SPEC-001 R11).
- **Afirmación.** Proposición con un **tipo** (`prediccion_escalar`, `adecuacion` o `atribucion`), un conjunto de **observables comprometidos** y, si es de atribución, una o más **condiciones informativas**.
- **Observable comprometido.** Par (observable de una fuente, máscara) donde la máscara fija brazos, jornadas y minutos que la afirmación promete explicar. Lo que no está en la máscara está fuera del alcance de esa afirmación. Una máscara puede ser **explícitamente parcial** (no cubre toda la fuente); eso es legítimo, pero la conclusión no se extiende a lo no enmascarado.
- **Cobertura de filas.** Por observable comprometido: filas **esperadas** (la máscara), **recibidas** (presentes en la fuente) y **evaluadas** (efectivamente comparadas). Además, **recibidas fuera de alcance**: filas presentes que ninguna afirmación compromete.
- **Realización.** Un modelo de la familia (rival o testigo) con un vector de valores de sus parámetros.
- **Cobertura de realizaciones.** Por afirmación: realizaciones **esperadas** (las del dominio declarado), **ejecutadas** (con corrida registrada), **fallidas** (rechazadas o con error operativo) y **pendientes** (sin corrida). Es independiente de la cobertura de filas.
- **Dominio de búsqueda.** Conjunto de vectores que se exploran, con su **alcance**: `finito_exhaustivo` (el dominio declarado es finito y se recorre completo) o `muestra` (subconjunto de un dominio mayor o no enumerado).
- **Vector compartido.** Asignación única de valores a los parámetros de un modelo que debe satisfacer a la vez todas las filas evaluadas de una afirmación. Un compromiso puede declarar parámetros **libres por jornada**; entonces la adecuación se etiqueta así.
- **Momentos.** Para cada elemento que interviene (predicción, compromiso, regla adjudicadora, corrida de diagnóstico): `prospectivo` si se registró en una revisión anterior a la importación de la fuente contrastada, `retrospectivo` en otro caso. Se calculan del orden de revisiones (R15a).
- **Valores alcanzados.** Conjunto finito de valores que producen los escenarios de un plan para una cifra. La **envolvente** es [mínimo, máximo] de ese conjunto. Ninguna de las dos es una garantía prospectiva ni el conjunto de valores posibles del sistema.
- **Testigo.** Rol que un compromiso asigna a un modelo registrado (con o sin hipótesis asociada) para mostrar que una alternativa reproduce los observables comprometidos y difiere en la conclusión examinada (por ejemplo, la colimitación de L5). El rol pertenece al compromiso, no al modelo: el mismo modelo puede ser testigo en un compromiso y no en otro. Un testigo no es una rival y no entra en la regla de rivales de SPEC-006 R01.
- **Condición informativa.** Tres partes separadas: un **predicado** estructurado sobre lo observado, una **justificación matemática** con premisas y alcance, y la **comprobación** de que el predicado se cumple. Solo el conjunto hace informativa una evaluación.
- **Dominio compatible vacío.** Con cobertura de realizaciones completa sobre un dominio `finito_exhaustivo`, ninguna realización de la familia (rivales y testigos) satisface las filas evaluadas de una afirmación de adecuación o atribución.

## 4. Requisitos

### 4.1 Compromiso científico mínimo (T0)

**R01. Registro del compromiso.** Antes de adjudicar se registra un compromiso: una `decision` de clase `compromiso` (esquema 0.3.0) cuyo `contenido.artefacto` es un JSON con exactamente estos campos obligatorios:

| Campo | Contenido |
| --- | --- |
| `pregunta` | Texto y referencia a la `ficha_problema` que la contiene |
| `familia` | `rivales`: referencias exactas a las hipótesis rivales y a sus modelos (`id@version`). `testigos` (opcional): lista según R01a |
| `contexto_comun` | Entradas impuestas comunes a todas las realizaciones (por ejemplo, la serie de aceptados), estado inicial y reloj (paso, horizonte, correspondencia flujo/estado de SPEC-006 R04) |
| `afirmaciones` | Lista; cada una con `id`, `tipo`, `observables` (con máscara), `parametros` (`compartidos` o `libres_por_jornada`), `dominio` (vectores y alcance `finito_exhaustivo` o `muestra`), `prediccion_refs` cuando es escalar y `condiciones_informativas` cuando es de atribución (R11a) |
| `regla_aceptacion` | Tolerancia por observable (0 por defecto en censos exactos) e intervalos cerrados |
| `fuentes` | Fuentes que se adjudicarán y, si existe, la huella declarada por un tercero (por ejemplo, el custodio) |
| `roles_datos` | Para cada fuente: si se usó para calibrar, para seleccionar candidatos o solo para contrastar |
| `aplicabilidad` | Predicados declarados (por ejemplo, «llegadas idénticas en ambos brazos», «sin pendientes al inicio») con la forma de comprobarlos, o `desconocido` |

Son ocho campos obligatorios de primer nivel. Un campo obligatorio ausente o con referencias inexistentes se rechaza con `SPEC008-COMPROMISO`. Un campo que exija interpretación verbal para resolverse es un defecto de la especificación, no del compromiso (criterio T0). Si la revisión de G01–G12 exige más de unos 12 campos obligatorios, se revisa el diseño antes del PR 4 (propuesta, sección 7).

**R01a. Declaración de un testigo.** Cada testigo declara: `modelo_ref` (`id@version`, un modelo registrado que pasó la compuerta de SPEC-002), `afirmacion_ref` (la afirmación cuya conclusión examina), `observables` (subconjunto de los observables comprometidos de esa afirmación, y en una afirmación con `metrica` también el observable `delta_<metrica>`; un testigo no amplía el alcance), `dominio` (vectores y alcance), `conclusion_diferente` (qué diría la afirmación si el testigo fuera la explicación) y `base` (`equivalencia` si se aporta una prueba de equivalencia observacional en esos observables, o `contraejemplo` si se aporta un vector concreto; con referencia a la justificación o al artefacto). Un testigo cuyo `modelo_ref` sea también el modelo de una rival se rechaza con `SPEC008-COMPROMISO`. Un testigo se juzga solo en sus `observables`. La Δ tiene tres modos de alcance para él (R08): **directa** si declara `delta_<metrica>`, que se contrasta sin exigirle reproducir las filas primitivas (es el testigo «solo Δ» de G10b y K21c); **derivada** si sus observables primitivos cubren, dentro de la máscara y en los dos brazos de la jornada, todo lo que el agregado necesita (R06a); **fuera de alcance** en cualquier otro caso. Una Δ fuera de alcance nunca es un certificado de exclusión (AST-PR6 H4; K28b).

**R01b. Modelos de la familia (restricción de representación de T1).** Si alguna afirmación del compromiso usa la vía E4, cada `modelo_ref` figura como máximo en una rival. Un modelo citado por dos rivales se rechaza con `SPEC008-COMPROMISO` y este motivo: «restricción de representación de T1: la vía E4 asocia cada modelo a una sola hipótesis». No es una afirmación sobre la familia ni sobre el sistema. Compartir una representación matemática es legítimo, y dos hipótesis con el mismo modelo y dominios distintos pueden ser distinguibles. T1 no sabe representarlo y lo dice en lugar de resolverlo por el orden de las rivales (AST-PR6 H1, R16). En un compromiso sin vía E4 la restricción no se aplica, y las afirmaciones por la vía E3 pueden comprometerse en un compromiso aparte. Un rechazo de representación no cuenta como evidencia contra ninguna hipótesis. La relación múltiple entre modelos e hipótesis queda para T2.

**R02. Afirmaciones con alcance.** Cada tipo de afirmación exige un subconjunto de evaluaciones. Una evaluación no exigida por ninguna afirmación se registra como `fuera_de_alcance`, nunca como `cumple`. El contraste completo de trayectorias **no** es una condición universal: una `prediccion_escalar` se adjudica con E1–E3 aunque la trayectoria esté disponible; las filas recibidas y no comprometidas aparecen como «recibidas fuera de alcance».

| Tipo | Evaluaciones exigidas | Evaluaciones posibles |
| --- | --- | --- |
| `prediccion_escalar` | E1, E2, E3 | E7 |
| `adecuacion` | E1, E2, E4 | E5, E7 |
| `atribucion` | E1, E2, E3 o E4 según sus observables, E6 | E5, E7 |

**R03. Autoría y canal.** La función LLM puede proponer el compromiso con el canal `funcion_llm`; queda pendiente hasta que una persona lo confirme. Ningún campo presupone un autor humano. La adjudicación la registra solo `motor/adjudicacion`. Ninguna regla de adjudicación lee nombres de mecanismos (`MAQ`, `PER`) ni constantes del caso para decidir estados (R16).

### 4.2 Vocabulario, precedencia y dependencias

**R04. Vocabulario común.** Cada evaluación registra `estado`, `momentos`, `cobertura_filas`, `cobertura_realizaciones` (cuando aplica), `uso_autorizado`, `base_refs` y `nota`. Estados:

| Estado | Significado |
| --- | --- |
| `cumple` | La propiedad se comprobó en todas las filas exigidas. Si la propiedad es **existencial** (E4 por modelo: «existe un vector compatible»), basta una realización con cobertura de filas completa. Si es **universal** (exclusión de un modelo, E5 identificada, dominio vacío), se exige además cobertura de realizaciones completa sobre un dominio `finito_exhaustivo` |
| `no_cumple` | Se comprobó y falla; se registra el certificado (fila con residuo, vector o testigo) que lo muestra. Puede emitirse con cobertura incompleta si el fallo está demostrado en las filas evaluadas; entonces `cobertura_completa: false` y la nota no afirma nada sobre las filas no evaluadas |
| `parcial` | Faltan filas o realizaciones exigidas y no hay fallo demostrado; nunca se resume como `cumple` |
| `abstencion` | La condición que hace informativa la evaluación falta, no está justificada, no es evaluable o no se cumple |
| `no_evaluado` | Exigida pero sin ninguna base para calcularla: ninguna fila exigida recibida, o ninguna corrida ejecutada; la nota dice por qué |
| `fuera_de_alcance` | Ninguna afirmación la exige |
| `fuera_de_capacidad` | T1 no puede calcularla con lo declarado (por ejemplo, identificabilidad sin testigos); no equivale a «sin contraejemplos» |

*Precedencia.* Para una evaluación exigida se aplica la primera fila que corresponda: (1) `fuera_de_capacidad`; (2) `no_evaluado` si no hay ninguna fila o realización evaluada; (3) `abstencion` (solo E6, o E5/E7 cuando su condición falta); (4) `no_cumple` si hay un certificado de fallo en lo evaluado; (5) `parcial` si la cobertura de filas es incompleta sin fallo demostrado, o si la propiedad es universal y quedan realizaciones pendientes o fallidas; (6) `cumple`. Sobre un dominio `muestra` ejecutado completo, un `no_cumple` se emite como exclusión de los puntos explorados (R08), y una propiedad universal positiva (E5 identificada, dominio vacío) no puede darse por `cumple`. Una propiedad existencial demostrada no pasa a `parcial` por quedar realizaciones pendientes: lo pendiente se informa en `cobertura_realizaciones`. Excepción específica de R08: si un observable comprometido no se recibió en absoluto, un modelo sin certificado de fallo queda `no_evaluado` («no recibido»), no `parcial`, aunque haya filas evaluadas de otro observable (A07).

*Fallos operativos.* Un error de ejecución, un dato mal formado o un tiempo agotado son salidas `SPEC008-OPERACION`, no estados científicos. Dejan las realizaciones afectadas como `fallidas` o `pendientes` y, por la precedencia, la evaluación queda en `parcial` o `no_evaluado`; nunca en `no_cumple` por esa causa (R19).

*Máscara explícitamente parcial.* La cobertura se mide contra la máscara, no contra la fuente. Una máscara parcial con cobertura completa puede dar `cumple`; la nota indica que la conclusión no se extiende a las filas recibidas fuera de alcance.

**R04a. Origen, integridad y dependencias entre evaluaciones.**

*Origen.* La adjudicación deriva, sin que nadie lo declare, el `origen` de cada fuente a partir de campos existentes: `empirico` si la registró el canal importador (SPEC-005 R01) con `procedencia.tipo = importado` y soporte EVIDENCED, y su cierre de dependencias no tiene la limitación `ficticio`; `simulado` si su procedencia o su cierre incluye corridas (`procedencia.tipo = simulado`); `sintetico` en cualquier otro caso (fixtures declarados, copias alteradas, fuentes marcadas `ficticio`). Integridad y origen son independientes: un fixture íntegro sigue siendo sintético.

*Uso autorizado.* Se calcula de origen y E1:

| Origen | E1 | `uso_autorizado` |
| --- | --- | --- |
| `empirico` | `cumple` con huella externa | `empirico_autenticado` |
| `empirico` | `cumple` solo con integridad interna | `empirico_sin_huella_externa` |
| `empirico` | `no_cumple` frente a la huella externa | `diagnostico_matematico`; E6 `abstencion` «dato no autenticado» |
| `simulado` o `sintetico` | `cumple` (interna o externa) | `diagnostico_matematico` |
| `simulado` o `sintetico` | `no_cumple` frente a una huella externa que el compromiso le atribuye | `diagnostico_matematico`; E6 `abstencion` «dato no autenticado» (G04b) |
| cualquiera | `no_cumple` en integridad interna | ninguno (ver abajo) |

Con `diagnostico_matematico`, los resultados de E2–E6 (incluidos certificados, dominio vacío y una E6 `cumple` o `no_cumple`) se conservan íntegros como resultados matemáticos sobre esos datos, pero no se presentan como evidencia empírica. Un fixture sintético íntegro puede así demostrar insuficiencia estructural de una familia sin adquirir condición de observación. La excepción es una fuente que falla frente a la huella externa que el compromiso le atribuye: los bytes no son los que se dicen, y E6 queda en `abstencion`; sus demás resultados se conservan como diagnóstico matemático.

*Fallo de integridad interna.* Si los bytes no coinciden con su propio `artefacto.sha256`, no se sabe qué datos se están evaluando: E1 `no_cumple` («integridad interna»), E2–E7 `no_evaluado` con ese motivo, salida `SPEC008-OPERACION`, y ningún resultado matemático se conserva. El registro de SPEC-001 ya se niega a abrir un expediente alterado; este caso cubre artefactos leídos de una copia o fuera del registro.

*Dependencias.* Cada evaluación se calcula aunque otra falle, salvo lo indicado:

| Si… | Se sigue calculando | Uso autorizado / efecto |
| --- | --- | --- |
| E1 `no_cumple` frente a la huella externa | E2–E7 sobre los bytes recibidos | Según la tabla de uso autorizado |
| E1 `no_cumple` en integridad interna | Nada | E2–E7 `no_evaluado`; `SPEC008-OPERACION` |
| E2 `no_cumple` (incoherencia física o premisa del contexto violada) | E3, E4, E5, E7 | E4 puede encontrar vectores que ajustan, pero el ajuste no borra el incumplimiento; E6 queda `abstencion` con la regla o premisa violada |
| E4 con `dominio_compatible_vacio` | E3 (conserva su resultado), E7 | E6 `no_cumple` (R09) |
| E5 `no_cumple` (testigo indistinguible) | E6 | E6 solo puede dar `cumple` con `alcance: preferencia_condicionada` (R11) |
| E3 o la E4 de una rival `parcial` / `no_evaluado` | E1, E2, E5, E7 | E6 queda `parcial` (o `no_evaluado`) si depende de esa evaluación; nunca `cumple`. La E4 de un testigo no es una dependencia de la separación: un testigo pendiente o limitado deja E5 `parcial` y restringe el alcance de E6 (R10, R11) |

*Precedencia en E6.* Se aplica la primera regla que corresponda: (1) integridad interna fallida → E2–E7 `no_evaluado`; (2) E1 `no_cumple` frente a la huella externa atribuida → `abstencion` «dato no autenticado»; (3) E2 `no_cumple` → `abstencion` con la regla o premisa violada; (4) `dominio_compatible_vacio` → `no_cumple` «familia declarada sin realización compatible», aunque la condición informativa falte o no se cumpla, o E3 sea `no_evaluado`; (5) los pasos de R11. En (2)–(4) los cálculos permitidos se conservan. La condición informativa sirve para separar rivales, no para demostrar que ninguna realización satisface lo observado; el `no_cumple` de (4) rechaza la familia en ese alcance y no atribuye ningún mecanismo.

### 4.3 Las siete evaluaciones

**R05. E1 · Integridad documental.** Por fuente: el SHA-256 de los bytes coincide con `artefacto.sha256` (SPEC-005 R03) y, si el compromiso registra una huella declarada por un tercero, también con ella. Sin huella externa, `cumple` con nota «solo integridad interna». E1 no dice nada del origen de los datos (R04a). La comparación con una huella acredita identidad de bytes respecto de una referencia confiada; no acredita que el mundo generó esos datos, ni detecta una copia sintética físicamente admisible que nunca fue observación (L6).

**R06. E2 · Coherencia física.** Por fuente y brazo: las reglas de SPEC-005 R15 (conservación, no negatividad, entregas no mayores que lo disponible, estado inicial declarado, agregados del recibo iguales a los del CSV, entradas idénticas entre brazos cuando el contexto común lo declara). E2 no comprueba capacidad ni ninguna ley de un modelo: una serie puede ser coherente y no reproducible por ningún modelo (L6). E2 tampoco confunde frontera, política y capacidad física (C6).

**R06a. Agregados y sus prerrequisitos.** Cada agregado de un brazo y una jornada se calcula en cuanto se dispone de lo que matemáticamente necesita, sin exigir el resto de la fila ni la coherencia completa de la fuente:

| Agregado | Necesita | Observable comprometido mínimo |
| --- | --- | --- |
| `entregados_total` | Entregados de todos los minutos 0..h−1 | `entregados` |
| `pendientes_final` | Pendientes al cierre del minuto h−1 | `pendientes` |
| `pendientes_maximo` | Pendientes de todos los cierres 0..h−1 | `pendientes` |

Un agregado sin sus prerrequisitos no tiene valor. Sus consumidores (E3, las condiciones informativas, la Δ observada de la fila Δ y la exigencia de observables de una afirmación con `metrica`) tratan ese valor como no evaluable, sin afectar a los demás agregados del mismo brazo. E2 conserva su evaluación propia: un grupo con datos faltantes puede dejar E2 `parcial` y tener un agregado calculado (AST-PR6 H5). Las cotas con lecturas parciales, por ejemplo una lectura mayor que k que demuestra `pendientes_maximo > k`, quedan para T2.

**R07. E3 · Coincidencia con la predicción sellada.** Por predicción citada: dos resultados separados, `en_envolvente` (intervalo cerrado, como SPEC-005 R13) y `en_valores_alcanzados` (el valor observado pertenece a los valores alcanzados del plan, R14). El estado es `cumple` si está en la envolvente; la nota dice si además está entre los valores alcanzados. Estar fuera de la envolvente da `no_cumple` para esa predicción y excluye solo dentro del dominio del plan que la produjo. E3 informa **preferencia predictiva** entre predicciones; nunca afirma que exista una realización compatible en el contexto observado (eso es E4) ni identifica un mecanismo. Su momento es el de la predicción (R15a).

**R08. E4 · Adecuación a los observables comprometidos.** Por realización del dominio de cada rival y testigo: las corridas reproducen, dentro de la tolerancia, **todas** las filas evaluadas de los observables comprometidos, en todas las jornadas y brazos de la máscara, con un vector compartido (o por jornada si así se declaró). Se registra:

- el **conjunto completo** de vectores compatibles por modelo (resuelve L1);
- para cada vector incompatible, al menos una fila con su residuo. La contradicción conjunta se certifica así, vector por vector; no se exige una fila que ninguna realización reproduzca (C2);
- la cobertura de filas y la de realizaciones, con el alcance del dominio.

Estados por modelo:

- `cumple` (existencial): al menos un vector con cobertura de filas completa reproduce. Si quedan realizaciones pendientes o fallidas, o el dominio es una `muestra`, la lista de vectores compatibles es una enumeración parcial: se informa así, derivado de `cobertura_realizaciones`, y no infringe `SPEC008-ALCANCE`. Solo con cobertura de realizaciones completa sobre un dominio `finito_exhaustivo` la lista es el conjunto completo de L1;
- `no_cumple`: todos los vectores del dominio se ejecutaron y todos fallan (con certificado por vector). Es **exclusión exhaustiva** si el dominio es `finito_exhaustivo`, y **exclusión de los puntos explorados** si es una `muestra`; la nota dice cuál, derivado del alcance del dominio, y la segunda no excluye el modelo fuera de esos puntos;
- `parcial`: ningún vector ejecutado reproduce y quedan filas o realizaciones sin evaluar.

Un fallo demostrado en cualquier fila evaluada excluye ese vector aunque falten otras filas, porque más filas no pueden deshacerlo (K15). Con `libres_por_jornada`, la evaluación lo dice y E6 no puede usarla para atribuir un mecanismo de parámetros constantes: con la vía E4, E6 es `abstencion`. Una atribución solo por la vía E3 conserva su preferencia predictiva (R11). Si un observable comprometido no se recibió en absoluto, el estado de un modelo sin certificado es `no_evaluado` con motivo «no recibido» (prevalece sobre `parcial`); un modelo con certificado por vector en otro observable recibido queda `no_cumple` (K03, A07).

La evaluación agrega dos indicadores separados: `rival_compatible` (alguna rival tiene vector compatible) y `realizacion_compatible` (alguna rival o testigo lo tiene). Un testigo compatible sin rival compatible no favorece a ninguna rival.

*Fila Δ (atribución con `metrica`).* Para cada realización y cada jornada con los dos brazos en la máscara, el Δ del agregado simulado en ambos brazos de la misma corrida se compara con el Δ observado, con la tolerancia `delta_<metrica>`. Un residuo es un certificado que excluye ese vector. Una fila Δ sin Δ observado (R06a) queda pendiente: impide la compatibilidad y nunca excluye. Para una rival, la Δ entra siempre, porque sus filas esperadas son las de la afirmación. Una afirmación con `metrica` cuya máscara no cubre en ambos brazos los observables mínimos de R06a se rechaza con `SPEC008-COMPROMISO`, porque la Δ excedería lo comprometido. Para un testigo, la Δ sigue los tres modos de R01a: **directa** (declara `delta_<metrica>`), **derivada** (sus observables primitivos dentro de la máscara cubren lo que necesita el agregado en ambos brazos) o **fuera de alcance**. En los modos directo y derivado, un residuo de Δ excluye el vector aunque cada fila individual esté dentro de su tolerancia (K28c). Fuera de alcance, la Δ no se compara (K28b). Coincidir en una proyección estricta deja el vector `indeterminado`, nunca compatible con la afirmación completa.

*Jornada de la máscara sin escenario.* Si el plan de diagnóstico no tiene escenario para una jornada de la máscara efectiva de un modelo, esa jornada figura en el detalle como `sin_escenario`, sin corrida citada. Cualquier otro estado es `SPEC008-ALCANCE`. Sus filas cuentan como esperadas y no evaluadas (R13), de modo que ningún vector puede ser compatible. Un certificado en otra jornada sigue excluyendo al vector (K15). Un plan que no cubre toda la máscara es legítimo, pero su cobertura queda incompleta.

*Capacidad del ejecutor.* Una afirmación cuyo contexto el ejecutor pareado no puede representar deja E4 `fuera_de_capacidad`, sin exclusión. Que el compromiso no exija entradas idénticas no es, por sí solo, un motivo: si las series observadas y los perfiles declarados de los dos brazos coinciden en una jornada, basta una serie para esa jornada.

**R09. Dominio compatible vacío.** `dominio_compatible_vacio: true` solo si, para una afirmación de `adecuacion` o `atribucion`, el dominio de todas las realizaciones (rivales y testigos) es `finito_exhaustivo`, todas se ejecutaron y ninguna es compatible. «Ninguna compatible» no equivale a «todas excluidas»: cada realización necesita su certificado de incompatibilidad (R08). Si la búsqueda de realizaciones es incompleta (quedan realizaciones fallidas o pendientes, o el alcance es `muestra`), se ejecutó al menos un vector y todos los ejecutados tienen certificado de incompatibilidad, se registra `sin_supervivientes_en_busqueda_incompleta: true` y `dominio_compatible_vacio: false`: no es dominio vacío. Ese indicador no se activa por cobertura de filas incompleta, por vectores ejecutados sin certificado ni cuando no se ejecutó ninguno (G07, K03, A13, A22, A23). Los modelos con todas sus realizaciones ejecutadas pueden quedar `no_cumple` («en los puntos explorados» si es una muestra); los que tienen realizaciones pendientes quedan `parcial`; E6 no puede dar `cumple` (R11). Con dominio vacío:

- la fuente y sus cifras conservan su admisión y no se modifican;
- E3 conserva su resultado (el acierto escalar puede seguir siendo cierto);
- E6 vale `no_cumple` con motivo «familia declarada sin realización compatible», salvo que E1 sea `no_cumple` frente a una huella externa o E2 sea `no_cumple`, en cuyo caso prevalece la `abstencion` de R04a y el dominio vacío queda como diagnóstico matemático; ninguna rival se favorece por menor error. El `no_cumple` precede a la condición informativa y a E3 `no_evaluado` (precedencia en E6, R04a);
- la nota enumera los certificados de incompatibilidad y propone revisar familia, sensor, intervención o datos.

Ninguna conclusión se deriva de un dominio vacío por verdad vacía (A06 de Astra).

**R10. E5 · Identificabilidad frente a testigos declarados.** En este orden:

1. sin testigos declarados para la afirmación, `fuera_de_capacidad`;
2. si ninguna rival es compatible en E4, `no_evaluado` con motivo «ninguna rival compatible: no hay conclusión que identificar»; E5 nunca emite una identificación positiva en ese caso;
3. si algún testigo cumple E4 en los observables comprometidos y su `conclusion_diferente` contradice la de la afirmación, `no_cumple` con `testigos_indistinguibles: [testigo@v…]`;
4. si algún testigo no está **excluido de forma comprobada** (tiene realizaciones pendientes o fallidas, su dominio es una `muestra`, o su evaluación tiene cobertura de filas incompleta en los observables comprometidos sin un fallo demostrado en cada vector), `parcial` con `testigos_no_excluidos: [testigo@v…]` y la nota «ningún testigo compatible encontrado en lo explorado»; esto no es exclusión;
5. si todos los testigos declarados están excluidos exhaustivamente (`no_cumple` en E4 sobre un dominio `finito_exhaustivo` con cobertura de realizaciones completa), `cumple` con `alcance: identificada_frente_a_testigos` («frente a los testigos declarados», nunca identificación general).

T1 no busca testigos por sí mismo. Un testigo no se evalúa en observables fuera de la afirmación (R01a).

**R11. E6 · Atribución condicionada dentro de la familia.** Solo para afirmaciones de `atribucion`. Tras las reglas (1)–(4) de la precedencia en E6 (R04a), requiere, en este orden:

1. una condición informativa declarada para cada vía de separación que use la afirmación (R11a); si falta, `abstencion`;
2. su justificación con acreditación documental válida y pertinencia: el predicado de la condición es idéntico al que la justificación registrada autoriza, las premisas declaradas incluyen todas las que la justificación requiere, su conclusión coincide con la vía y la métrica de la afirmación, y la instancia del predicado corresponde a la de esa conclusión (R11a; 0.2.4, pertinencia entre instancias). Si no, `abstencion`. La comprobación de pertinencia es documental. La comprobación matemática de la justificación no la hace T1, y E6 nunca la presenta como hecha;
3. la comprobación del predicado sobre lo observado: si no se cumple o no es evaluable, `abstencion` (resuelve L4 y C1);
4. ninguna premisa refutada ni ninguna premisa `a_verificar` desconocida, con el resultado registrado **por premisa** y no por el estado global de E7. Si alguna premisa de ámbito `familia`, declarada `a_verificar` o `asumida`, está refutada por los datos (R11a), `abstencion` con la premisa en la nota: queda impedida la inferencia que depende de ella. Si alguna `a_verificar` es desconocida (comprobación sin resultado o no evaluable), `abstencion` con el motivo «premisa a verificar sin resultado». Una premisa desconocida no se convierte en asumida: asumir es una declaración del compromiso. La refutación de una premisa de ámbito `hipotesis` impide las inferencias que dependen de ella, pero por sí sola no excluye estructuralmente a esa hipótesis (R11a);
5. separación según los observables comprometidos: en E3 (la predicción de una rival contiene el valor observado y las de todas las demás rivales lo dejan fuera; cada rival cita exactamente una predicción, R11b) o en E4 (una rival compatible y todas las demás con **exclusión exhaustiva**), o en ambas si se comprometieron ambas. Si en la vía E4 alguna otra rival solo está excluida en los puntos explorados de una muestra, o queda `parcial`, E6 es `parcial` con `alcance: relativa_a_puntos_explorados`, `favorece` limitado a los escenarios examinados y la lista de rivales no excluidas; no es atribución estructural ni identificación. Sin separación, E6 es `abstencion`: más de una rival compatible en la vía E4, rivales distintas favorecidas por las vías E3 y E4, o ninguna o varias rivales con la predicción dentro en la vía E3. El conflicto entre vías se comprueba en cuanto se conoce la rival compatible de E4, **antes** del `parcial` por exclusión incompleta: si E3 favorece a una rival y la única compatible en E4 es otra, E6 es `abstencion` aunque alguna rival solo esté excluida en los puntos explorados. Esa `abstencion` conserva `resultados_por_via`: la rival que favorece E3, la rival compatible de E4 y el estado de exclusión de cada otra rival en E4 (`exhaustiva`, `puntos_explorados` o `no_resuelta`). Así se distingue una rival compatible con alternativas todavía abiertas (K31a) de una separación certificada exhaustivamente en la vía E4 que contradice a E3 (K31b);
6. `dominio_compatible_vacio` falso y las restricciones de R04a.

La relajación de SPEC-006 R01 para incluir testigos sin hipótesis se limita a los planes de diagnóstico que cita un compromiso; los planes de predicción conservan íntegros sus requisitos (todas las rivales, extremos de supuestos acotados, producto cartesiano).

Con `libres_por_jornada` y vía E4, E6 es `abstencion` con el motivo «la vía E4 con parámetros libres por jornada no certifica la constancia». No se afirma que no exista una realización compartida: lo que falta es certificarla. Se conservan los ajustes obtenidos en E4 y, si la afirmación también usa la vía E3 y se calculó, su preferencia en `resultados_por_via`. Solo por la vía E3, la separación predictiva sigue valiendo con `naturaleza: solo_predictiva`, y la nota dice que no afirma constancia de parámetros ni atribución estructural (AST-PR6 H6).

Si se cumple, `cumple` con campos estructurados: `favorece` (`hip@v`), `condicionada_a` (familia, condiciones, premisas verificadas y asumidas, y por condición los tres niveles de su justificación) y `alcance`: `preferencia_condicionada` si E5 es `no_cumple`, `parcial`, `no_evaluado` o `fuera_de_capacidad`, o si la separación es solo por E3; `identificada_frente_a_testigos` solo si E5 es `cumple` y la separación incluye E4 con exclusión exhaustiva de las demás rivales. El `uso_autorizado` de R04a acompaña siempre a E6. Un predicado verdadero sin justificación no autoriza ninguna conclusión causal. E6 no cambia la disposición de ninguna hipótesis (SPEC-001 R11, C15).

**R11a. Condición informativa.** Cada condición declara:

- **Predicado** (estructurado; sin expresiones libres ni evaluación de código): `brazo`, `jornada`, `agregado`, `operador` (`>`, `>=`, `=`, `!=`), `valor`, `unidad`. **En T1 el ámbito temporal es la jornada completa**, y el observable se deduce del agregado (R06a). Un predicado sobre un tramo de minutos, como «saldo del primer paso > 0», no es representable en T1 y queda para T2, igual que un campo `ambito_temporal` (D5; AST-PR6). La `unidad` es la unidad declarada de los observables con que se calcula el agregado. T1 no convierte unidades: si no coinciden, `SPEC008-COMPROMISO` (AST-PR6 H3a). El vocabulario mínimo de T0/T1 son los agregados de un brazo `entregados_total`, `pendientes_final` y `pendientes_maximo`. Es un mínimo para este corte, no un límite de la arquitectura: un agregado u operador nuevo se añade con una versión de la especificación y un caso de aceptación que demuestre la necesidad.
- **Justificación** (`ref` a una `decision` de clase `justificacion_matematica`, esquema del expediente 0.3.1). La decisión registrada lleva el enunciado matemático y su **propio alcance estructurado**: el **predicado exacto que autoriza** (`brazo`, `agregado`, `operador`, `valor`), las **premisas requeridas** (por identificador del vocabulario contrastable o por texto exacto, con su ámbito), el **carácter** de la condición (`necesaria`, como en G05, o `suficiente` bajo sus premisas, como en G06) y la **conclusión** autorizada (`via` `E3` con la métrica de la afirmación como `objeto`, o `via` `E4` con `objeto: trayectorias`). El compromiso cita la justificación y declara sus premisas, pero no declara el alcance. La adjudicación registra tres niveles separados (D1):
  - *acreditación documental*: la referencia existe, está vigente y es de la clase exigida. No vale una decisión de otra clase, en particular la que registra un compromiso (AST-PR6 H3b);
  - *pertinencia*: coherencia documental entre la justificación registrada, la condición y la afirmación. El predicado de la condición debe ser **idéntico** al autorizado (T1 no razona sobre umbrales equivalentes ni más fuertes), las premisas que declara el compromiso deben incluir todas las requeridas con su ámbito, y la conclusión debe coincidir con la vía y la métrica de la afirmación. **Correspondencia de instancia (0.2.4):** además, la instancia de la condición debe ser la instancia de la conclusión que el lema autoriza. En la vía E3 (G05), la jornada del predicado es la jornada del Δ que mide E3. Una condición verdadera sobre otra jornada no dice nada de ese Δ. En la vía E4 (G06), la jornada del predicado debe estar entre las jornadas cuyas trayectorias compara E4, que son las que tienen los dos brazos en la máscara de algún observable comprometido. No se impone una jornada única a E4, y la adjudicación registra la correspondencia (`instancia`) y cómo compromete la afirmación las trayectorias de esa jornada (completas o parciales, con su tolerancia). Esa proyección es información: el lema se enuncia para trayectorias completas y exactas y no se extiende automáticamente a proyecciones parciales ni a tolerancias. La condición matemática de informatividad no sustituye a la separación que acredita E4. El lema es reutilizable y no se registra una justificación por jornada: lo que se comprueba es que se aplica con el mismo índice. Las celdas del predicado pueden quedar fuera de la máscara (lecturas auxiliares). Una aplicación a otra instancia es una justificación no pertinente, con la precedencia de R11.2 (G05-I, G06-I). Así no puede citarse una justificación auténtica para un predicado distinto del que demuestra, como `pendientes_final_ref = 0` con la justificación de G05, cuyo lema prueba que entonces Δ = 0 con cualquier mecanismo (K25c). Una condición `necesaria` que se cumple no se interpreta como suficiente: la separación la decide R11.5, y E6 registra el carácter en `condicionada_a`. La pertinencia no es una lectura ni una verificación del enunciado;
  - *comprobación matemática*: siempre `no_realizada` en T1. El motor no verifica demostraciones, y E6 nunca presenta una referencia válida como demostración verificada.
- **Premisas.** Cada una se declara en el compromiso con `declaracion` (`asumida` o `a_verificar`) y `ambito` (`familia`, o `hipotesis` con las hipótesis a las que pertenece). T1 tiene un **vocabulario cerrado de premisas contrastables**, identificadas por las comprobaciones que ya sabe hacer: `contexto_comun.entradas_identicas_entre_brazos`, `contexto_comun.estado_inicial_declarado` (coherencia del minuto 0 de cada grupo con su estado inicial declarado), `contexto_comun.estado_inicial_igual_entre_brazos` (0.2.4) y `perfiles_del_plan:<plan_ref>`. **Universo (0.2.4, D1):** cada comprobación se extiende a los grupos declarados en `contexto_comun.entradas.perfiles` (para las comparaciones entre brazos, a cada jornada con algún grupo declarado, con el par de brazos en ella), fijados antes del contraste. El **universo de obligaciones** se distingue del **conjunto de observaciones autorizadas**: solo son observaciones autorizadas las de los grupos declarados. Exigir el par para comprobar una igualdad entre brazos no autoriza leer un brazo no declarado. Si un brazo de una jornada no está declarado, la obligación comparativa de esa jornada queda pendiente y sus datos no verifican ni refutan la premisa (ni la igualdad de entradas ni la de estados iniciales), aunque figuren en la fuente. Esto no modifica las reglas físicas de E2, que evalúan la fuente entera (R06), ni las precedencias de R04a. La **igualdad del estado inicial** distingue dos procedencias: la declaración (estados iniciales declarados distintos son un contraejemplo declarativo) y la observación (por conservación, el estado inicial que implica el minuto 0 de cada brazo es pendientes − entradas + entregados; dos estados implicados distintos son un contraejemplo observacional). La igualdad declarada no basta para verificarla: solo se verifica con el minuto 0 completo en ambos brazos de cada jornada del universo y estados implicados iguales. Una premisa del vocabulario se **contrasta siempre** con la evidencia autorizada disponible (E2, E7 y las lecturas de la fuente que esa comprobación necesita), aunque se haya declarado `asumida` y aunque no figure en `aplicabilidad`. Su resultado se registra por premisa: `verificada`, `refutada` (existe un contraejemplo, aunque falten datos en otro punto) o `desconocida`. Una refutada lo está con cualquier declaración, porque asumir no inmuniza contra la evidencia. Una desconocida da `abstencion` si se declaró `a_verificar` y queda asumida si se declaró `asumida`. Una premisa fuera del vocabulario solo puede declararse `asumida`; declararla `a_verificar` es `SPEC008-COMPROMISO`. Solo el compromiso puede marcar una premisa como asumida, y el motor nunca convierte una desconocida en asumida (D1; AST-PR6 H3c). Una premisa de ámbito `hipotesis` (por ejemplo, P5 de G06, el aumento efectivo de capacidad, que pertenece a PER) no se extiende a la familia. Se registra bajo esa hipótesis en `condicionada_a`, y su refutación impide las inferencias que dependen de ella sin excluir por sí sola la hipótesis (K26e, K26f). **Soporte (0.2.4, D4):** el detalle registra, por premisa contrastada, la fuente, el universo esperado, los operandos, las observaciones recibidas y comprobadas, las obligaciones pendientes, los contraejemplos y el resultado, sin incorporarlos a la cobertura de E4. En `perfiles_del_plan`, un perfil declarado fuera del plan se registra como discordancia declarativa y no sustituye a la observación.
- **Lecturas auxiliares.** El predicado de una condición autoriza la lectura de las celdas exactas que su agregado necesita por R06a (por ejemplo, el cierre de la referencia en h−1), aunque estén fuera de la máscara. Lo mismo vale para las celdas que necesitan las comprobaciones de las premisas del vocabulario. Los modelos no tienen que reproducir esas celdas, que no cuentan en la cobertura de filas ni en E4, y la adjudicación las registra en `lecturas_auxiliares`. Se distinguen tres usos de los observables: los que **calculan E3** (el agregado de la métrica), los que **comprueban condiciones y premisas** (lecturas auxiliares) y los que **deben reproducirse en E4** (la máscara). Si falta una celda auxiliar, la condición es `no_evaluable` y E6 se abstiene, pero E3 conserva su resultado (K29b-2).
- **Comprobación**: el motor evalúa el predicado sobre la fuente y registra el valor observado y el resultado (`se_cumple`, `no_se_cumple`, `no_evaluable`).

Una condición de una vía no sirve para otra: la condición del total no es una condición universal. Ejemplos normativos (justificaciones en el anexo de trazabilidad, sección 4):

- *Vía E3 sobre Δentregados_total (G05):* `pendientes_final` del brazo de referencia `> 0`. Premisas: mismas entradas (`contexto_comun.entradas_identicas_entre_brazos`) y mismo estado inicial (`contexto_comun.estado_inicial_igual_entre_brazos`) en ambos brazos, las dos contrastables; servicio codicioso; la intervención no reduce la capacidad efectiva. Bajo ellas, Δentregados_total = pendientes_final_ref − pendientes_final_int, de modo que con saldo final de referencia cero el total no puede responder (L4, AST-H01). La jornada del predicado es la del Δ (0.2.4): el cierre de otra jornada no informa sobre él (G05-I).
- *Vía E4 sobre trayectorias (G06):* `pendientes_maximo` del brazo de referencia `> 0`. Premisas: capacidad constante, servicio codicioso, mismas entradas y estado inicial, aumento efectivo de capacidad bajo la intervención (holgura positiva). Bajo ellas, si en algún cierre de la referencia queda cola, la trayectoria del brazo intervenido difiere (O2, AST-H06). Bajo esas premisas exactas, con trayectorias completas de ambos brazos, la condición es necesaria y suficiente para que las trayectorias difieran (anexo, §4). T1 solo usa la implicación suficiente. El resultado no se extiende a otras físicas, observaciones parciales, tolerancias, capacidades variables ni regímenes no contemplados por la demostración. La jornada del predicado es una de las que compara E4 (0.2.4, G06-I).

**R11b. Predicciones de una atribución por la vía E3.** En una afirmación de `atribucion` con vía E3, el compromiso **designa** exactamente una predicción del experimento comprometido para cada rival de la familia. Las copias o versiones adicionales que haya en el expediente no alteran esa designación. Una rival sin predicción o con varias se rechaza con `SPEC008-COMPROMISO`, porque la comparación quedaría sin una rival (la «rival silenciosa») o dependería del número de documentos (AST-PR6 H2). La regla solo rige la adjudicación comparativa de E6. El expediente puede conservar cualquier número de predicciones por rival, y una afirmación `prediccion_escalar` puede citar varias. Agregar varias predicciones de una rival con una regla comprometida queda para T2.

**R12. E7 · Aplicabilidad.** Cada predicado declarado en `aplicabilidad` con forma de comprobación sobre los datos se evalúa (`cumple`/`no_cumple`); los demás quedan `desconocido` dentro de una evaluación `parcial`. Una comprobación recorre todo su universo, que son los grupos declarados en el contexto (0.2.4, D1, R11a). Las observaciones fuera de él no alteran el resultado. Un universo vacío es `sin_instancias`, nunca `cumple`. Si encuentra un contraejemplo (por ejemplo, un par de entradas recibidas y distintas, o un grupo completo fuera de los perfiles del plan), el resultado es `no_cumple`, aunque falten datos en otro punto. Solo sin contraejemplo y con obligaciones pendientes, incluido un grupo declarado entero sin datos, es `no_evaluable` (AST-PR6 H3d; 0.2.4, EQ-02). El transporte a contextos no observados es `fuera_de_capacidad` en T1. Un perfil de entradas distinto de los del plan se señala aquí (C4).

### 4.4 Cobertura, valores alcanzados, diagnóstico y tiempo

**R13. Cobertura de filas.** La adjudicación registra, por afirmación y observable, las cuatro listas de la sección 3 de forma compacta (rangos por brazo y jornada). Una jornada o fila recibida y no evaluada aparece explícitamente. Casos: ninguna fila exigida recibida → `no_evaluado` (K03); recibidas que no cubren las esperadas → `parcial` (defecto 4, C2), salvo fallo demostrado en lo evaluado → `no_cumple` con `cobertura_completa: false` (K15); filas fuera de la máscara → «recibidas fuera de alcance», sin efecto en ningún estado (K04), salvo las celdas exactas que una condición o una premisa del vocabulario autorizan como lectura auxiliar (R11a). Esas celdas solo afectan a esa condición o premisa.

**R14. Valores alcanzados, envolvente y exclusión.** Toda envolvente de SPEC-006 0.4 lleva sus valores alcanzados (esquema 0.3.0, `incertidumbre.valores_alcanzados`). La adjudicación distingue y nombra por separado:

| Noción | Qué dice | Quién la produce |
| --- | --- | --- |
| Valores alcanzados del plan | Qué valores produjo el plan finito | SPEC-006 0.4 |
| Realización compatible en el contexto observado | Existe un vector que reproduce lo observado con las entradas observadas | E4 (plan de diagnóstico) |
| Exclusión de puntos explorados | Los vectores ejecutados no reproducen | E4 con `muestra` |
| Exclusión exhaustiva | Ningún vector del dominio finito reproduce | E4 con `finito_exhaustivo` completo |

Un valor dentro de la envolvente y fuera de los valores alcanzados es «coincidencia con la envolvente sin valor alcanzado» (corrección de L3, C4, G10). Ninguna de estas nociones es una garantía prospectiva.

**R15. Diagnóstico posterior formal.** Las corridas que necesita E4 sobre una fuente ya recibida se registran con un **plan de diagnóstico** de SPEC-006 0.4 (escenarios de tipo `diagnostico`, cuyas entradas proceden de esa fuente, que pueden incluir modelos con rol de testigo) y con el ejecutor de SPEC-003. No reescriben la solicitud ni las predicciones y no cambian disposiciones. Lo que en el corte A fue la desviación D1 pasa a ser un procedimiento registrado; las simulaciones de D1 no se admiten retroactivamente.

**R15a. Momentos.** Cada evaluación registra por separado `momento_prediccion` (E3), `momento_compromiso`, `momento_regla` (la versión de la regla adjudicadora o del plan de diagnóstico) y `diagnostico: true|false`. Reglas:

- una predicción anterior a la fuente con un compromiso posterior da E3 `prospectivo` en la predicción, pero la atribución de E6 es `retrospectiva` (K11);
- E4 con plan de diagnóstico es siempre `retrospectivo`;
- E6 es `prospectiva` solo si predicción, compromiso y regla son anteriores a la fuente;
- el orden de revisiones del registro no acredita desconocimiento previo de los datos ni una fecha externa; la nota de toda evaluación `prospectiva` lo dice. El fechado externo independiente queda fuera de alcance.

### 4.5 Linaje, simetría, historia y costo

**R16. Simetría.** Intercambiar las etiquetas de las hipótesis, el orden de las rivales, el orden de los brazos en la fuente o el orden de los modelos en el compromiso debe producir resultados intercambiados de forma correspondiente, sin otro cambio. Un compromiso que T1 no puede representar sin depender del orden se rechaza en T0 (R01b), en lugar de resolverse por el orden. Una regla que dependa de un nombre de mecanismo se rechaza en revisión (heredado de SPEC-006 R10).

**R17. Linaje de calibración.** Para cada parámetro de cada modelo evaluado, el motor recorre la procedencia (`fuente_ref` y `derivado_de`, transitivamente, sin ciclos) de su origen y registra la **ruta versionada** (`id@version` de cada salto). Si alcanza una fuente contrastada en la misma afirmación, la evaluación lleva la advertencia «posible reutilización dentro de la muestra», con `directo` (un salto) o `indirecto` (más de uno). Resuelve el defecto 3 y C3. La advertencia es conservadora y documental: no afirma dependencia estadística por coincidencia de referencias, ni presume independencia por identificadores distintos. La granularidad es la fuente; filas, transformaciones, justificaciones y retractación son de T3.

**R18. Historia y compatibilidad.** La adjudicación es aditiva:

- no modifica ni versiona elementos existentes (evaluaciones de SPEC-005 R13 o SPEC-006 R04, predicciones, decisiones, informes);
- un expediente válido con esquema 0.2.0 sigue siendo válido con 0.3.0 y se abre con la misma revisión y el mismo hash de estado, sin diagnósticos nuevos por el mero cambio de versión;
- la vista de una revisión anterior a la adjudicación es idéntica a la de antes;
- los informes ya registrados se regeneran byte a byte con la plantilla con que se generaron (SPEC-007 0.2, R08 nueva).

**R19. Presupuesto operativo (O1).** La adjudicación de G02 con su plan de diagnóstico tiene, en el entorno de referencia, un presupuesto operativo provisional de **600 s** de reloj. El doble del tiempo de la sesión 17 de la investigación se usa solo como advertencia si las cargas son comparables. La medición se desglosa en ejecución, validación, persistencia y adjudicación. El presupuesto no es un criterio de validez científica: agotarlo produce `SPEC008-OPERACION`, deja las realizaciones no ejecutadas como `pendientes` y no permite descartar ningún modelo pendiente de evaluación. Superarlo no autoriza optimizar el registro dentro de T1 (eso es T3).

## 5. Diagnósticos

| Código | Cuándo |
| --- | --- |
| `SPEC008-COMPROMISO` | Compromiso incompleto, con referencias inexistentes, con una afirmación sin observables, con un testigo mal declarado o que amplía el alcance, o con una condición informativa fuera del vocabulario. En 0.2.3, además: un modelo compartido entre rivales con vía E4 (restricción de representación, R01b); una rival sin predicción, o con varias, en una atribución con vía E3 (R11b); la unidad del predicado distinta de la de sus observables; una premisa `a_verificar` fuera del vocabulario contrastable de T1; un observable `delta_<metrica>` de un testigo de una afirmación sin `metrica`; una afirmación con `metrica` cuya máscara no cubre lo que la Δ necesita (R08) |
| `SPEC008-ALCANCE` | Una evaluación con estado distinto de `fuera_de_alcance` sin afirmación que la exija; `cumple` con cobertura de filas incompleta; `cumple` de una propiedad universal (exclusión, E5 identificada, dominio vacío) con cobertura de realizaciones incompleta o dominio `muestra`; o E6 con `alcance` distinto de `relativa_a_puntos_explorados` apoyada en una exclusión no exhaustiva |
| `SPEC008-SIMETRIA` | Resultado no correspondiente al permutar etiquetas u orden |
| `SPEC008-CANAL` | Adjudicación registrada por un canal distinto de `motor/adjudicacion` |
| `SPEC008-HISTORIA` | Una operación de adjudicación modifica un elemento existente o altera una vista histórica |
| `SPEC008-OPERACION` | Fallo operativo (ejecución, datos mal formados, presupuesto agotado); no es un estado científico |

## 6. Criterios de aceptación (regresiones)

La matriz completa, con resultados esperados, fuentes y requisitos cubiertos, está en [`T0_T1_REGRESIONES.md`](../propuestas/T0_T1_REGRESIONES.md). Los resultados esperados los ejecuta el oráculo independiente de [`oraculo/spec008_t0_t1/`](../../oraculo/spec008_t0_t1/) (revisión r3: recurrencia entera en Python estándar, sin importar `buffalo_lab`, escrita antes de la implementación y revisada por otra instancia). Sus precisiones P1–P7 quedaron incorporadas en 0.2.2. Si el oráculo discrepa de esta tabla, se corrige primero la especificación. El oráculo es una referencia de comparación, no código de producto: el código de `buffalo_lab` no lo importa. Los fixtures sintéticos se marcan como tales y nunca se presentan como observaciones históricas.

Resumen:

| ID | Entrada | Lo que comprueba |
| --- | --- | --- |
| G01 | E4 original, afirmación escalar | E1–E3 con momento prospectivo; trayectoria recibida fuera de alcance |
| G02 | E4 original, atribución con Δ y trayectorias, testigo de colimitación | E4 con conjunto de vectores, E5 `no_cumple`, E6 `preferencia_condicionada` |
| G03 | E4 alterado, escalar | E1 frente a huella; E3 igual a G01 |
| G04 | E4 alterado, atribución | Dominio vacío exhaustivo; E3 conserva el acierto; E6 `no_cumple` |
| G04b | E4 alterado con huella del custodio | Dominio vacío como diagnóstico matemático; E6 `abstencion` por dato no autenticado |
| G05 | C1, atribución solo con Δ | E6 `abstencion` por `pendientes_final` de referencia = 0 |
| G06 | C1, atribución con trayectorias | E6 a favor de PER condicionado por `pendientes_maximo` de referencia > 0 |
| G06b | C1 con testigo de colimitación excluido exhaustivamente | E5 `cumple`; E6 `identificada_frente_a_testigos`, con uso `diagnostico_matematico` |
| G07 / G08 | C2, una o dos jornadas | `parcial` frente a contradicción conjunta certificada |
| G09 | C3 | Linaje indirecto con ruta |
| G10 | C4 (+60) | Dentro de la envolvente, fuera de los valores alcanzados; no se infiere adecuación estructural |
| G10b | C4, atribución solo con Δ | E6 a lo sumo `preferencia_condicionada`; E4 `fuera_de_alcance` |
| G11 | C5 | E5 con y sin testigo |
| G12 | C6 | Estado inicial distinto del declarado |
| K01–K07 | Controles v0.1 | Vector compartido, por jornada, no recibido, fuera de máscara, simetría, orden, retrospectivo |
| K08–K16 | Controles v0.2 | Corrida faltante, presupuesto agotado, búsqueda por muestra, momentos mixtos, E1 falla en fixture, máscara parcial, condición sin justificación, contradicción en subconjunto, testigo compatible sin rival |
| K17–K21 | Controles v0.2.1 | Exclusión de puntos explorados frente a exhaustiva, existencia frente a enumeración, integridad frente a origen, fallo de integridad interna, búsqueda incompleta de testigos |
| K12_empirico, A01–A23 | Controles v0.2.2 del oráculo | Fila 3 de R04a (dato empírico con huella fallida); precedencias P1–P5; reglas de E2, origen, temporalidad, premisas y separación (matriz, sección 2.4) |
| K22–K33 | Controles v0.2.3 (auditoría AST-PR6) | Modelo compartido entre rivales, una predicción por rival, unidad del predicado, tres niveles de la justificación, premisas declaradas, comprobación exhaustiva, fila Δ y testigos, agregados por prerrequisito, preferencia solo predictiva con parámetros libres, conflicto entre vías, capacidad del ejecutor y jornada sin escenario (matriz, sección 2.7). Las reglas cuya semántica cambia respecto del oráculo r3 las comprobará el delta independiente r4 |
| EQ-01–EQ-11, INI-01–INI-04, PLA-01–PLA-05, IN01–IN08, F1–F8 | Aceptación dirigida 0.2.4 (`tests/test_aceptacion_t1.py`) | Universo declarado de las premisas, grupos ausentes, contraejemplos con huecos, asunción sin verificación, discordancia declarativa, igualdad del estado inicial (declarativa y observacional) y su omisión en la justificación |
| G05-I, G06-I | Pertinencia entre instancias 0.2.4 (`tests/test_aceptacion_t1.py`) | Cuatro variantes del paquete de Astra (directo o inverso, condición en la jornada 6 u 11); controles de G06: jornada pertinente, jornada ajena, E4 con varias jornadas, lectura auxiliar fuera de la máscara y proyección parcial o con tolerancia |
| HX01–HX03 | Expediente cerrado | Apertura en r878, informe histórico, vista en r871 |

Además, cada requisito de la sección 4 tiene al menos una mutación del código que la batería debe detectar (como en `docs/REGISTRO_CORTE_A.md`).

## 7. Lo que esta especificación exige a otras

| Especificación | Cambio | Delta |
| --- | --- | --- |
| Esquema 0.3.0 | `decision.clase` admite `compromiso`; tipo nuevo `adjudicacion`; `incertidumbre.valores_alcanzados` opcional cuando `forma = intervalo` | [`ESQUEMA-0.3.0.md`](../propuestas/deltas/ESQUEMA-0.3.0.md) |
| SPEC-001 0.3.2 | Contratos y campos de dependencia de los tipos nuevos; canal `motor/adjudicacion` | [`SPEC-001-0.3.2.md`](../propuestas/deltas/SPEC-001-0.3.2.md) |
| SPEC-003 0.3.1 | Contexto de plan con escenarios `diagnostico` | [`SPEC-003-0.3.1.md`](../propuestas/deltas/SPEC-003-0.3.1.md) |
| SPEC-005 0.3 | R13 se conserva para lectura histórica; un contraste nuevo de E4 se registra como adjudicación | [`SPEC-005-0.3.md`](../propuestas/deltas/SPEC-005-0.3.md) |
| SPEC-006 0.4 | Escenarios `diagnostico` con testigos; cobertura de R04 frente a la fuente; linaje transitivo; valores alcanzados en envolventes | [`SPEC-006-0.4.md`](../propuestas/deltas/SPEC-006-0.4.md) |
| SPEC-007 0.2 | Siete evaluaciones en el informe; defectos 1 y 2; plantillas versionadas | [`SPEC-007-0.2.md`](../propuestas/deltas/SPEC-007-0.2.md) |
| Esquema 0.3.1 | `decision.clase` admite `justificacion_matematica`, con `enunciado` y `alcance` estructurado (`predicado` autorizado, `premisas_requeridas`, `caracter`, `conclusion`). Es aditivo; sirve para las justificaciones de las condiciones informativas (R11a) | [`ESQUEMA-0.3.1.md`](../propuestas/deltas/ESQUEMA-0.3.1.md) |
| Esquema del compromiso 0.2.0 | La justificación de una condición es `{ref, premisas}`, sin alcance propio (el alcance está en la justificación registrada); premisas como objetos `{premisa, declaracion: asumida \| a_verificar, ambito}`; observable `delta_<metrica>` para testigos (R01a). Rompe la compatibilidad con 0.1.x, pero no hay compromisos registrados fuera de las pruebas de T0/T1 | En esta especificación (R11a) |
| SPEC-002 | Sin cambio: los testigos pasan la misma compuerta de modelos | — |

## 8. Preguntas abiertas

Resueltas en 0.2 por decisión del investigador: representación de testigos (D-1), vocabulario de condiciones (D-2), umbral de costo (D-3). Quedan:

1. **¿Sustituye `adjudicacion` a `evaluacion_hipotesis` a largo plazo?** En T1 conviven: las evaluaciones existentes se leen; las nuevas conclusiones se registran como adjudicaciones. Decidir tras T3.
2. **Forma de la justificación de una condición.** Propuesta: elemento `justificacion` existente del esquema, con `antecedentes` hacia las premisas verificadas. Alternativa: sección del artefacto del compromiso. Decidir en la revisión del PR 2 (esquema), con G05 y G06 como casos. *Resuelta en 0.2.3:* una `decision` de clase `justificacion_matematica` con su propio alcance estructurado (predicado autorizado, premisas requeridas, carácter y conclusión). El compromiso declara las premisas, que deben incluir las requeridas. El elemento `justificacion` del ATMS (antecedentes y consecuente) no corresponde a un enunciado matemático (R11a).
3. **Precedencia de `no_cumple` con cobertura incompleta en E4.** La sección 4.2 la permite cuando el fallo está demostrado; queda por confirmar con el oráculo que ninguna regresión necesita la regla contraria. *Resuelta en 0.2.2:* el oráculo confirma la regla (G07 con PER, K15); ninguna regresión necesita la contraria.
4. **Relación múltiple entre modelos e hipótesis (T2).** Cómo representar un modelo compatible con varias hipótesis, y dos hipótesis que comparten modelo con dominios distintos, sin depender del orden. En T1 se rechaza con la vía E4 como restricción de representación (R01b).
