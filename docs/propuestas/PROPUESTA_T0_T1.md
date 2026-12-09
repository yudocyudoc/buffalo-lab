# Propuesta T0/T1 · Adjudicación con alcance

Documento de revisión, 8 de diciembre de 2026; actualizado el 9 de diciembre para SPEC-008 0.2. Acompaña al borrador [`SPEC-008`](../specs/SPEC-008-adjudicacion-con-alcance.md). No autoriza implementación. Rama documental desde `main` en `c95babe`; solo contiene documentación.

**Documentos del PR 0:** SPEC-008 0.2 (con changelog), esta propuesta, la [matriz de regresiones](T0_T1_REGRESIONES.md), el [anexo de trazabilidad](T0_T1_TRAZABILIDAD.md) y los [deltas](deltas/) de SPEC-001, 003, 005, 006, 007 y del esquema. Las decisiones D-1 (testigos), D-2 (condiciones informativas) y D-3 (O1) fueron ratificadas por el investigador el 9 de diciembre (anexo, sección 5); la especificación completa sigue pendiente de aprobación.

## 1. Qué se adopta de la propuesta de Astra (fase 3) y qué no

| Nivel | Decisión |
| --- | --- |
| Principios rectores (investigador) | Adoptados como propósito del proyecto; no dependen de T1 (SPEC-008, sección 1) |
| Dirección arquitectónica | Provisional: B como arquitectura objetivo, A como primera vía de integración, C limitado a fragmentos exactos y D como comparador, con las condiciones de abandono de Astra |
| T0/T1 | Contrato mínimo (compromiso) y adjudicación con siete evaluaciones, dentro de Buffalo-Lab |
| Trece tipos de objeto y ocho responsabilidades de Astra (documento A) | No se implementan en T0/T1. Solo se toman cuatro piezas: afirmación con alcance, cobertura por observable, momento y testigo declarado. El resto (regiones desconocidas, puertos, conexiones, regímenes, justificaciones tipadas) se decide en T2–T4 con pruebas |
| Registro de decisiones E de Astra | De «adoptar ahora» se toman A02 (siete evaluaciones y cobertura) y A06 (soporte exacto o cota etiquetada; prohibido concluir por dominio vacío). A01, A03, A04, A05, A07 y A08 pasan a requisitos de T2/T3 o a principios ya declarados |

## 2. Inventario de cambios en las especificaciones

| Especificación (versión actual) | Versión propuesta | Cambio semántico | Regresiones |
| --- | --- | --- | --- |
| Esquema del expediente 0.2.0 | 0.3.0 | Aditivo: `decision.clase` admite `compromiso`; nuevo tipo `adjudicacion` (evaluaciones E1–E7, cobertura, momento, `dominio_compatible_vacio`); `incertidumbre.valores_alcanzados` opcional en intervalos (en 0.1 se llamaba `soporte`, nombre que ya usa el estado ATMS). Ningún campo existente cambia de significado | HX01; validador con casos nuevos y los 59 casos actuales sin cambios |
| SPEC-001 0.3.1 | 0.3.2 | Contratos para los tipos nuevos: el canal de `adjudicacion` es `motor/adjudicacion`; una adjudicación no versiona elementos existentes (SPEC-008 R18). Sin cambios en admisión ni limitaciones | HX01, HX03; batería de registro actual |
| SPEC-002 0.1.2 | Sin cambio | Los testigos usan la misma compuerta de modelos | Batería actual |
| SPEC-003 0.3 | 0.3.1 | El contexto de plan admite escenarios `diagnostico` (entradas tomadas de una fuente ya importada, por ejemplo los aceptados de E4). Mismas garantías de C5, colas y deltas | Batería de conformidad; una corrida de diagnóstico con las entradas de E4 reproduce su hash |
| SPEC-005 0.2 | 0.3 | R13 se conserva para leer la historia. Un contraste nuevo de E4 se registra como adjudicación de SPEC-008 con una afirmación escalar mínima, y el informe deja de leer `discriminante` como si fuera una atribución. L4 queda cubierta por E6 (condición informativa). R15 alimenta E2 sin cambiar | G01–G06; los casos actuales de SPEC-005 siguen pasando |
| SPEC-006 0.3 | 0.4 | (a) R04: cobertura frente a las jornadas de la fuente; una jornada recibida y no evaluada impide `compatible` (defecto 4). (b) Linaje transitivo de calibración (defecto 3). (c) Envolventes con valores alcanzados (corrección de L3). (d) Escenarios `diagnostico` en el plan, sin envolventes ni predicciones, que admiten modelos con rol de testigo sin `hipotesis_ref`. (e) Alcance del dominio de diagnóstico | G07–G10; casos F01–F11 actuales; las evaluaciones históricas no se recalculan |
| SPEC-007 0.1.1 | 0.2 | Sección 6: siete evaluaciones con alcance, cobertura y momento. Corrige el defecto 1 (rótulo de la sección 4 por clase de decisión) y el defecto 2 (puntuación y párrafos del comentario). Plantillas versionadas: un informe registrado se regenera con su plantilla (nueva R08) | HX02 (SHA-256 `e264ea01…b8a1d4` con la plantilla 0.1.1); G01–G06 en el informe nuevo |
| SPEC-008 | 0.2 (nueva; 0.1 fue el primer borrador) | Compromiso y adjudicación | Toda la sección 6 de SPEC-008 y la matriz de regresiones |

## 3. Garantías: qué da el contrato mínimo y qué no

| Garantía | Con T0/T1 | Requiere componentes posteriores |
| --- | --- | --- |
| Una conclusión no excede su alcance declarado | Sí (R02, R04, R13) | — |
| Lo recibido y no evaluado es visible | Sí (cobertura) | Linaje por filas (T3) |
| Acierto prospectivo distinguido de diagnóstico | Sí (momento por orden de revisiones) | Fechado externo independiente (fuera de alcance) |
| Adecuación con parámetros compartidos | Sí, sobre los valores del plan de diagnóstico | Dominios continuos o búsqueda exhaustiva certificada (T2/T4) |
| Dominio vacío sin conclusiones vacías y con el dato intacto | Sí (R09) | Revisión automática de las justificaciones afectadas (T3) |
| Abstención por condición informativa | Sí, si la condición está declarada | Derivación automática de la condición (motor finito en T2; deductivo en T4) |
| Identificabilidad | Solo frente a testigos declarados | Búsqueda de testigos (T2/T4) |
| Aplicabilidad | Solo predicados comprobables sobre los datos | Transporte a contextos nuevos (T4–T6) |
| Calibración dentro de la muestra | A nivel de fuente, directa e indirecta | Roles por filas y transformaciones (T3) |
| Valores alcanzados frente a envolvente | Sí, en planes finitos | Conjuntos alcanzables certificados en dominios grandes (T4) |
| El conocimiento sobrevive a la caída de un modelo | Parcial: E3 y los datos sobreviven a un dominio vacío | Modelo de justificaciones y retractación (T3) |

## 4. ¿V como componente nuevo o como funciones?

**Propuesta: funciones en un módulo nuevo, `buffalo_lab/adjudicacion.py`, con actor `motor/adjudicacion` y un contrato instalado al abrir el registro**, igual que `analisis` (SPEC-006) o `informe` (SPEC-007). No hace falta un servicio, un proceso ni una interfaz entre componentes.

Fronteras que el módulo debe respetar desde el principio, para no cerrar la vía B:

- V no registra corridas: las pide al ejecutor mediante el plan de diagnóstico;
- V no decide disposiciones ni elige la rival de menor error;
- las reglas de E1–E7 no leen nombres de mecanismos ni constantes de la cafetería; lo específico del caso entra por el compromiso y por un adaptador (`mundo.py` para E2).

**Cuándo convertirlo en componente:** cuando un segundo caso de otra familia (el caso D de Astra o la extensión dinámica de T2) necesite las mismas evaluaciones sin las constantes de la cafetería. Si para entonces el módulo no se puede reutilizar sin bifurcarlo, eso es una señal de abandono de su generalidad (sección 7).

## 5. Integración: rama de desarrollo de Buffalo-Lab frente a demostrador independiente

| Criterio | Rama de desarrollo de Buffalo-Lab | Demostrador independiente |
| --- | --- | --- |
| Reutiliza registro, ejecutor, importador, compuertas e informe | Sí | No; reimplementa o simula |
| Prueba el contrato contra la historia real (r869–r878) | Sí, con copias de desarrollo | Solo con exportaciones |
| Riesgo para el cierre anterior | Controlable: cambios aditivos, plantillas versionadas, HX01–HX03 como puerta de fusión | Nulo |
| Independencia de la verificación | Baja si el mismo autor escribe implementación y pruebas | Alta |
| Costo | Menor, pero arrastra O1 | Mayor si se quiere paridad |

**Propuesta: integración en una rama de desarrollo, con un oráculo independiente que no es producto.**

- La implementación entra en Buffalo-Lab (preferencia del investigador): módulo nuevo, cambios aditivos, el cierre anterior intacto.
- Los resultados esperados de la sección 6 de SPEC-008 los produce un oráculo en Python estándar, sin importar `buffalo_lab`, escrito antes de la implementación. Idealmente lo escribe otra persona o Astra, a partir de la especificación y no del código.
- **Volvería al demostrador** si preservar el cierre exige tocar rutas congeladas del corte A, o si el compromiso no se puede expresar sin cambios incompatibles del esquema.

## 6. Secuencia de PR pequeños

Cada PR se fusiona solo con aprobación explícita y con la batería completa en verde, incluidas HX01–HX03.

| PR | Contenido | Puerta |
| --- | --- | --- |
| 0 | Esta propuesta, SPEC-008 0.2, matriz de regresiones, anexo de trazabilidad y deltas de SPEC-001/003/005/006/007 y del esquema como borradores | Aprobación de la especificación |
| 1 | Fixtures (E4 original, E4 alterado, C1–C6, K01–K21) y oráculo independiente con sus resultados esperados. Sin código de producción | Revisión del oráculo por una segunda persona |
| 2 | Esquema 0.3.0 y validador; prueba de compatibilidad HX01–HX03 | HX01–HX03 en verde; los 59 casos actuales sin cambios |
| 3 | SPEC-006 0.4, parte 1: cobertura de R04, linaje transitivo y soporte en envolventes | G07–G10; F01–F11 actuales |
| 4 | `adjudicacion.py`: validación del compromiso (T0), E1–E3, cobertura, momento, vocabulario de estados | G01, G03, G10, K03, K04, K07, K11, K12, K13, K19, K20 |
| 5 | Plan de diagnóstico (SPEC-003 0.3.1, SPEC-006 0.4 d) y E4 con vectores compartidos y dominio vacío | G02 (E4), G04, G04b, G07, G08, K01, K02, K08, K09, K10, K15, K17, K18 |
| 6 | E5 (testigos declarados), E6 (condición informativa) y E7 (predicados) | G02, G05, G06, G06b, G10b, G11, G12, K05, K06, K14, K16, K21 |
| 7 | SPEC-005 0.3 (contraste de E4 como adjudicación) y SPEC-007 0.2 (sección 6, defectos 1 y 2, plantillas versionadas) | HX02; informe nuevo de G02 y G04 |
| 8 | Mutaciones por requisito, repetición del caso cerrado en una copia de desarrollo y registro del corte (como `REGISTRO_CORTE_A.md`) | Todas las mutaciones detectadas; registro aprobado |

## 7. Riesgos y condiciones de abandono

| Riesgo | Señal medible | Decisión |
| --- | --- | --- |
| Sobreajuste a la cafetería | E1–E7 necesitan código específico de colas fuera del adaptador | Retirar la pretensión de generalidad de V y tratarlo como adaptador de la familia |
| Dependencia de nombres | Falla K05 | Bloquear la fusión |
| Alteración de la historia | Falla HX01, HX02 o HX03 | Bloquear la fusión; si no se puede evitar sin tocar rutas congeladas, pasar al demostrador |
| Contrato que exige interpretación verbal | Dos lectores no obtienen las mismas salidas de G01–G12 a partir del compromiso | Simplificar o eliminar el campo (criterio T0) |
| Desacuerdo entre oráculo e implementación | Una regresión discrepa sin explicación en la especificación | Detener; corregir la especificación antes que el código |
| Abstención excesiva | G06 (C1 con trayectorias) termina en abstención | Revisar E6; un motor que siempre se abstiene fracasa |
| Costo (O1) | Adjudicar G02 con su plan de diagnóstico en el entorno de referencia supera 600 s (D-3, ratificada); el doble de la sesión 17 solo como advertencia con cargas comparables | Medir por etapa (ejecución, validación, persistencia, adjudicación). Agotar el presupuesto no descarta modelos (SPEC-008 R19). No iniciar la optimización del registro de T3 dentro de T1 |
| Crecimiento del contrato | Más de unos 12 campos obligatorios en el compromiso | Revisar antes del PR 4 |

## 8. Decisiones que permanecen pendientes

- Representación de modelos parciales y regiones desconocidas (T2).
- Si `adjudicacion` sustituye a `evaluacion_hipotesis` (SPEC-008, pregunta 1). La representación de testigos en T0/T1 quedó decidida (D-1); su representación general es de T2.
- Forma de la justificación de una condición informativa (SPEC-008, pregunta 2).
- Motores matemáticos: enumerador finito, normalizador, SMT o álgebra simbólica (T2/T4, documento E de Astra, I03).
- ATMS, justificaciones tipadas bajo demanda o recálculo con instantáneas (T3, I02).
- Linaje por filas y roles de uso de datos (T3).
- Persistencia e índices; costo del registro (T3, O1).
- Interfaces entre motores y la conversión de V en componente (sección 4).
- Protocolo del proponente LLM: herramientas, contratos y registro de propuestas (T2, sección 9).
- Ruido, tolerancias no nulas y leyes probabilísticas (T4–T6).
- Transporte y aplicabilidad a contextos nuevos (T4–T6).

## 9. Hoja de ruta posterior

| Etapa | Objetivo | Incluye |
| --- | --- | --- |
| T2 | Modelos parciales, adquisición activa y **extensión dinámica mínima** | (a) El caso D de Astra como regresión estática. (b) Un caso dinámico mínimo: un stock que evoluciona durante varios períodos, con entradas y salidas; una función parcialmente desconocida compartida entre períodos; salida que depende del estado anterior; observaciones con distinta capacidad informativa (por ejemplo, stock final frente a salida por período, en saturación y fuera de ella); proyecciones condicionadas; retractación de una lectura y revisión. (c) **El LLM como proponente real**: propone estructuras, testigos, condiciones informativas y adquisiciones por el canal `funcion_llm`, con herramientas delimitadas, sin autoridad para certificar sus propuestas |
| T3 | Retractación, selección adaptativa y costo del registro | Justificaciones tipadas frente a recálculo y ATMS acotado; linaje por filas; O1 |
| T4 | Composición y matemática antes de simular | Fragmento exacto de IR, reconocimiento de balances (Mathematical Foundations) y composición (IGC) como generadores de candidatos, con certificados |
| T5 | Medir la contribución del LLM | Comparación ciega con experto sin LLM, catálogo y uno o dos proponentes, mismo comprobador y mismo presupuesto. T5 mide; no introduce el LLM |
| T6 | Transferencia | Mundos W1–W5 con custodio y evaluador independientes, motor y reglas congelados |

**Reglas para el LLM desde T2.** Las pruebas unitarias, los oráculos y las regresiones no dependen de llamadas a un LLM: usan propuestas grabadas como fixtures. Las llamadas reales viven en ensayos marcados, no en la batería. En T0/T1 no se añaden llamadas, pero el compromiso ya admite autoría `funcion_llm` y confirmación humana (SPEC-008 R03), y ningún campo presupone un autor humano.

**Por qué la dinámica entra en T2 y no después.** Si T2 y T3 se diseñaran solo con el caso D estático, el contrato quedaría hecho para resolver restricciones sobre un único paso, y la dinámica de sistemas tendría que añadirse luego como excepción. El caso dinámico mínimo obliga desde el principio a que la región desconocida esté ligada en el tiempo (la misma función en todos los períodos) y a que la observación tenga instante y operador.

## 10. Puntos en los que me aparto de los requisitos o los acoto

1. **Identificabilidad (E5) y aplicabilidad (E7) no se pueden evaluar en general en T1.** Propongo los estados explícitos `fuera_de_capacidad` y `desconocido` en lugar de una evaluación aparente. Ofrecer «identificado» sin buscar testigos repetiría el error de la marca `discriminante`.
2. **La condición informativa se declara, se justifica y se comprueba; no se deriva.** Derivarla exige un motor (finito en T2, deductivo en T4). T1 exige predicado, justificación con premisas y comprobación para cualquier atribución: si falta alguna, E6 se abstiene.
3. **El linaje es por fuente, no por filas.** Esto marca «dentro de la muestra» de forma conservadora cuando se calibra con unas jornadas y se contrasta con otras de la misma fuente. Prefiero ese error conservador a omitir el aviso; el linaje por filas es de T3.
4. **Las siete evaluaciones no siempre se calculan.** Para no convertir el contraste de trayectorias en condición universal, cada evaluación solo se calcula si alguna afirmación la exige; las demás quedan `fuera_de_alcance`. A cambio, la cobertura hace visible lo recibido y no evaluado. Así, una atribución apoyada solo en Δ queda permitida, pero se ve que no miró el brazo intervenido (la lección de L6).
5. **La preservación del dato ya la garantiza el registro inmutable.** El requisito se reduce a que la adjudicación no cambie la admisión de fuentes ni de cifras y a registrar `dominio_compatible_vacio`.
6. **Riesgo de complejidad.** Si el compromiso supera unos 12 campos obligatorios o su lectura exige interpretación, lo trato como fallo del diseño (sección 7), no como necesidad de documentación adicional.

## 11. Cambios de esta propuesta para SPEC-008 0.2 (9 de diciembre de 2026)

- Regresiones de historia renombradas a HX01–HX03; hallazgos de Astra citados como `AST-H…`.
- `incertidumbre.soporte` pasa a `incertidumbre.valores_alcanzados`.
- Secuencia de PR: K08–K16 y G04b repartidos en los PR 4 a 6.
- Riesgo de costo: umbral ratificado de 600 s (D-3).
- Divergencias abiertas que debe resolver la revisión del oráculo: precedencia de E1 frente a dominio vacío (G04/G04b), predicciones fixture de C1 y diseño del fixture de K16 (matriz, sección 3). La desviación conjunta de G08 (MAQ 60, PER 119) y las cifras de C1–C6 quedaron verificadas por el revisor (anexo de trazabilidad, sección 3).

## 12. Corrección documental 0.2.1 (9 de diciembre de 2026)

Tras la revisión favorable de SPEC-008 0.2 (commit `74538fd`), seis ajustes puntuales: exclusión incompleta de una rival, existencia frente a enumeración, origen de los datos separado de la integridad, testigos con cobertura, demostración de G06 con estados iniciales no nulos y regresiones G06b, G10b y K17–K21. El detalle está en el changelog de SPEC-008 y en el [anexo de trazabilidad](T0_T1_TRAZABILIDAD.md), sección 7. Con esta corrección concluye la revisión documental; el siguiente paso es el oráculo independiente (PR 1).

## 13. Oráculo independiente (PR 1) y corrección documental 0.2.2 (9 de diciembre de 2026)

El PR 1 incorpora el oráculo independiente en `oraculo/spec008_t0_t1/` (revisión r3, construido por GPT tras agotarse la cuota de Astra, revisado por Claude en tres rondas) y la corrección documental SPEC-008 0.2.2 con las seis decisiones de contrato que el investigador ratificó sobre sus precisiones P1–P7. Sin código de producción. El detalle está en el [anexo de trazabilidad](T0_T1_TRAZABILIDAD.md), sección 8. PR 2–8 no comienzan hasta la aprobación del PR 1.
