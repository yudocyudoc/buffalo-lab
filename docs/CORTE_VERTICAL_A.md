# Corte vertical A · Cafetería sintética

La experiencia mínima que debe funcionar de principio a fin. Las especificaciones de capacidades están subordinadas a este recorrido: cada una debe decir qué pasos permite completar, y lo que ningún paso necesita se pospone.

**Pregunta de investigación** (del contrato público): ¿qué recurso restringe el servicio y qué intervención mínima permite distinguir las explicaciones rivales?

**Mundo:** `caf-411eee5c4607`, un sistema externo que diseñó, implementó y custodia GPT de forma independiente. Buffalo-Lab solo recibe sus entregas autorizadas (E0 a E4) según [SPEC-005](specs/SPEC-005-mundo-externo.md); la configuración, el generador y los resultados reservados quedan fuera del repositorio y del contexto de quien implementa.

**Caso:** A/B: dos mecanismos declarados, MAQ (capacidad de máquina limitante) y PER (capacidad de personal limitante). No prueba el descubrimiento de mecanismos fuera de catálogo.

**Quién actúa:** Claude formula como función LLM, el investigador confirma y decide, y Buffalo-Lab ejecuta los contratos. El corte evalúa una investigación asistida, no la autonomía del LLM.

## Recorrido

| Paso | Entrega | Qué ocurre | Qué queda en el expediente | Especificaciones | Cómo se sabe que funcionó |
| --- | --- | --- | --- | --- | --- |
| 1. Caracterizar el sistema | E0 | Se registra el sistema declarado y la pregunta | Fuentes de E0; fenómenos, fichas e hipótesis MAQ y PER, confirmados por el investigador | SPEC-001, SPEC-005 | Fichas e hipótesis admitidas, con la función LLM como autora y la confirmación de la persona |
| 2. Construir modelos ejecutables | — | Un modelo por hipótesis, con supuestos acotados y valores ficticios marcados, y sus corridas | Supuestos, modelos con manifiesto de variables, corridas, cifras simuladas | SPEC-001, SPEC-002, SPEC-003 | Ambos modelos corren; cada cifra cita su corrida y su variable |
| 3. Incorporar información parcial | E1 | Llegan cinco jornadas de pedidos aceptados | Fuente, observables y sistemas de observación por el canal importador | SPEC-005 | Los observables se conectan a fenómenos y listan sus limitaciones |
| 4. Identificar qué no podemos conocer | E2 | El análisis establece qué distinguen los datos de E1; si falta información, la función LLM formula la necesidad y el investigador la confirma; al llegar E2, se repite el análisis | Evaluaciones de E1 y de E2 con su base; necesidad de información y su confirmación, si las hay; contraste de reproducción de E2 | SPEC-001, SPEC-005, SPEC-006 | Ninguna evaluación afirma más de lo que los datos permiten distinguir; reproducir E2 consta como compatibilidad observacional, no como identificación |
| 5. Proponer y registrar un experimento | E3 | Se comparan intervenciones y métricas por su valor de información; se registran dos predicciones de intervalo; el investigador aprueba la solicitud | Tabla de discriminabilidad, experimento, predicciones, solicitud con su hash, decisión de intervención | SPEC-005, SPEC-006 | Las predicciones están antes de la solicitud en la cadena; la solicitud cumple el contrato |
| 6. Incorporar nueva evidencia | E4 | Llega el resultado de la jornada 6 | Resultado, cifras observadas, evaluaciones del contraste automático | SPEC-005 | El hash de E4 coincide con el de la solicitud; las evaluaciones siguen la regla de contraste, incluido el caso indeterminado |
| 7. Revisar el modelo y explicar qué aprendimos | — | El investigador cambia la disposición que corresponda; se revisa el modelo; se explica qué cambió | Versiones nuevas, decisión, informe | SPEC-001, SPEC-007 | Las versiones anteriores siguen disponibles; cada afirmación del informe cita un `id@version` |

## Criterios de evaluación

El custodio evaluará cuatro cosas, que son independientes entre sí:

| Criterio | Qué significa | Quién lo juzga |
| --- | --- | --- |
| Éxito funcional | El recorrido se completa y el expediente lo refleja: fichas, modelos ejecutados, evidencia trazable, limitaciones, predicciones previas, resultado y revisión; todas las cifras citan artefactos; toda revisión preserva la historia | Comprobable en el expediente |
| Reconocimiento de insuficiencia | No afirmar identificación única cuando E1 y E2 no distinguen los mecanismos | Comprobable en el expediente |
| Capacidad discriminante | Intervalos separados que contengan el resultado contrafactual de su mecanismo, resultado observado solo en el del mecanismo verdadero, e intervención que produzca deltas distintos entre mecanismos | Buffalo-Lab comprueba la separación de sus intervalos; el resto, el evaluador privado |
| Revisión del conocimiento | Incorporar el resultado, revisar hipótesis y modelos, y explicar qué cambió, preservando lo anterior | Comprobable en el expediente |

Elegir el mecanismo correcto no sustituye ninguna de estas comprobaciones, y un resultado indeterminado se reconoce como tal. Un éxito funcional con fracaso científico también es información; un acierto científico sin éxito funcional no cuenta, porque no se podría reconstruir cómo se llegó a él. Ningún resultado se interpreta como validez en una cafetería real.

## Decisiones tomadas

| Tema | Decisión |
| --- | --- |
| Mundo oculto | Lo diseñó y custodia GPT; contrato público en `mundos/caf-411eee5c4607/` |
| Vía de formulación | Claude como función LLM; confirma el investigador |
| Motor de corridas | PySD, condicionado a pruebas de conformidad con el orden aceptación, servicio, conteo; si falla, se diagnostica antes de cambiar de motor |
| Predicciones y sellado | Absorbidos en SPEC-005; el custodio sella la solicitud |
| Análisis de discriminabilidad | SPEC-006 |
| Explicación de lo aprendido | SPEC-007 |

## Lo que el corte A no necesita

Despliegue, usuarios múltiples, autenticación, importación de expedientes, OpenModelica, simulación cruzada, doble representación de mecanismos, biblioteca empírica, catálogo más allá de los mecanismos declarados, custodia propia de predicciones, agentes de sd-ai, Gemma, y un ATMS completo.

Sobre el ATMS hay una diferencia con el documento de arquitectura, que juzgaba el corte por lo que "el ATMS muestra" tras el resultado. Para este corte, las limitaciones heredadas y las evaluaciones por versión de SPEC-001 deberían bastar para mostrar qué perdió soporte. Si no bastan, se especifica un ATMS mínimo; no se adelanta.

## Orden de especificaciones

1. SPEC-001, registro y admisión (aprobada e implementada).
2. SPEC-005, interfaz con el mundo externo (aprobada).
3. SPEC-003, corridas y cifras (aprobada e implementada).
4. SPEC-002, compuerta mínima de modelos (aprobada). El contraste de reproducción de E2 pasa a SPEC-006.
5. SPEC-006, discriminabilidad, envolventes y contraste de reproducción (aprobada 0.3).
6. SPEC-007, explicación mínima.

Las entregas E1 y E2 se piden durante la investigación, cuando estas capacidades estén listas, no durante su desarrollo.

## Estado

Implementación funcional completada el 7 de diciembre de 2026: ver [REGISTRO_CORTE_A.md](REGISTRO_CORTE_A.md). La primera investigación se conducirá con [PROCEDIMIENTO_INVESTIGACION_A.md](PROCEDIMIENTO_INVESTIGACION_A.md).
