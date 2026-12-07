# SPEC-005 · Interfaz con el mundo sintético externo

| Campo | Valor |
| --- | --- |
| Estado | Borrador |
| Versión | 0.1 |
| Contrato | [`mundos/caf-411eee5c4607/publico/SPEC-005-CONTRATO-PUBLICO.md`](../../mundos/caf-411eee5c4607/publico/SPEC-005-CONTRATO-PUBLICO.md), v0.1, con las respuestas de interfaz del custodio del 7 de diciembre de 2026 |
| Depende de | SPEC-001 (registro), SPEC-003 (corridas y cifras), SPEC-006 (discriminabilidad e intervalos), esquema del expediente 0.2.0 (sección 9) |
| Absorbe | SPEC-004 (predicciones y sellado) |
| Corte vertical A | Pasos 1, 3, 4, 5 y 6 |
| Principios de arquitectura | 2 (el software garantiza), 4 (tres garantías distintas), 5 (abstenerse es válido), 6 (hipótesis rivales vivas) |

## 1. Propósito

El mundo sintético del corte A es un **sistema externo que ya existe**. Lo diseñó, implementó y custodia GPT, de forma independiente de Buffalo-Lab. Esta especificación define cómo Buffalo-Lab recibe sus entregas, cómo produce la única solicitud de experimento y cómo contrasta el resultado. Buffalo-Lab no ejecuta, reproduce ni inspecciona el generador.

## 2. Alcance

**Incluye:** el canal importador; la verificación e importación de las entregas E0, E1, E2 y E4 y de las respuestas "no disponible"; las precondiciones de cada entrega; la generación, validación y registro de la solicitud; la aprobación del investigador antes de consumir el experimento; el contraste automático del resultado; y los límites de lo que se puede afirmar.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| El generador, la configuración reservada y los resultados reservados | Fuera del repositorio y del contexto de quien implementa Buffalo-Lab |
| El criterio científico privado (si cada intervalo contiene el resultado contrafactual de su mecanismo) | Evaluador privado del custodio |
| Modelos y su admisión | SPEC-002 |
| Corridas, modelo pareado y cifras simuladas | SPEC-003 |
| Cómo se calculan los intervalos y la tabla de discriminabilidad | SPEC-006 |
| Informe de lo aprendido | SPEC-007 |
| Transporte de archivos | Manual: el investigador entrega y recibe los archivos del custodio |

## 3. Independencia y actores

| Actor | Quién | Qué hace | Canal en el registro (SPEC-001 R05) |
| --- | --- | --- | --- |
| Custodio | GPT, operado por el investigador | Conserva el mundo, entrega E1, E2 y E4, sella la solicitud y evalúa en privado | Ninguno: no escribe en el expediente |
| Importador | Código de Buffalo-Lab | Verifica e incorpora las entregas | `{"clase": "importador", "id": "custodio-caf-411eee5c4607"}` |
| Función LLM | Claude, como proponente | Formula hipótesis, supuestos, modelos y análisis | `funcion_llm`, función `proponente` |
| Investigador | Enrique | Confirma, decide y aprueba el experimento | `persona` |
| Motores | Código de Buffalo-Lab | Corridas, generación de la solicitud y contraste de E4 | `motor` con su nombre |

**Límites de independencia**, tomados del contrato: quien construyó el mundo conocía el dominio, las dos familias candidatas y el contrato. La instancia, su semilla, sus parámetros y sus resultados reservados están fuera del repositorio y del contexto de quien implementa Buffalo-Lab. La custodia es local, de un solo operador: el hash de E0 es un compromiso verificable si después se revela la configuración, no una garantía de tiempo externo ni de inviolabilidad. Este corte evalúa una investigación asistida dentro de un espacio de hipótesis declarado (MAQ y PER), no la autonomía del LLM ni el descubrimiento de mecanismos fuera de catálogo.

**Durante el desarrollo** solo se usan datos de prueba con el formato del contrato, fabricados por las pruebas y marcados como tales. E1, E2 y E4 se piden durante la investigación, no antes.

## 4. Entregas y lo que dejan en el expediente

| Entrega | Precondición en el expediente | Lo que registra el importador |
| --- | --- | --- |
| E0: contrato y `E0_compromiso.json` | Expediente creado | Dos `fuente` (contrato y compromiso) con su sha256. Las fichas, fenómenos, hipótesis y supuestos que se derivan de E0 los formula la función LLM y los confirma el investigador; el importador no los crea |
| E1: `E1_pos.csv` | R04 | `fuente` con observables `jornada`, `minuto`, `pedidos_aceptados`; un `sistema_observacion` por observable de conteo |
| E2: `E2_flujo.csv` | R05 | `fuente` con observables `jornada`, `minuto`, `entregados`, `pendientes_fin`; sus sistemas de observación |
| Respuesta "no disponible" | Una solicitud de información registrada | `fuente` de clase `registro` con el JSON de la respuesta |
| E4: `E4_resultado.json` y `E4_experimento.csv` | R10 | Dos `fuente`, un `resultado` del experimento y tres `cifra` observadas: la métrica en la referencia, en la intervención y el delta observado |

Los sistemas de observación de E1, E2 y E4 declaran un operador formal de identidad (censo exacto de los eventos definidos, sin ruido instrumental) y al menos estas limitaciones: no observa la demanda potencial; no observa la utilización de cada recurso; es evidencia de un mundo sintético, no de cafeterías reales.

## 5. Requisitos

### Importación

**R01. Canal importador.** Solo el canal importador registra las fuentes de las entregas y las cifras observadas de E4. Una fuente que diga provenir del custodio y llegue por otro canal se rechaza con `SPEC005-CANAL`. *(Principio 2: quien formula no decide qué es evidencia)*

**R02. Verificación de formato.** Antes de registrar, el importador comprueba:

- que el `case_id`, cuando el archivo lo trae, coincide con `E0_compromiso.json`;
- en los CSV: columnas exactas y en el orden del contrato; enteros no negativos; `minuto` de 0 a 59; jornadas 1 a 5 en E1 y E2, jornada 6 en E4; un registro por jornada y minuto (por brazo en E4), sin faltantes ni duplicados; `brazo` con valores de referencia e intervención;
- en `E4_resultado.json`: los campos `case_id`, `experiment_id`, `intervencion`, `prediccion_sha256`, `jornada`, `metrica`, `referencia`, `intervencion_resultados`, `delta_observado`, `unidad` y `definicion_delta`; `referencia` e `intervencion_resultados` con `entregados_total`, `pendientes_final` y `pendientes_maximo`;
- en una respuesta "no disponible": `case_id`, `solicitud_ref`, `estado = "no_disponible"` y `motivo`.

Si algo falla, no se registra nada y la entrega queda en la bitácora con `SPEC005-ENTREGA`. El importador no corrige ni completa datos.

**R03. Hash sin garantías que no tiene.** El sha256 de cada entrega se calcula al recibirla y se guarda en `artefacto.sha256`. E0 compromete la configuración y el generador, no las entregas futuras, así que la fuente debe decirlo en `cobertura`: "hash calculado al recibir; no está comprometido por E0".

**R04. Precondición de E1.** E1 se acepta solo si el expediente ya contiene: las fuentes de E0, una `ficha_problema` con al menos una pregunta, y una hipótesis por cada mecanismo declarado, con `mecanismo_propuesto` igual a `MAQ` y a `PER`. Si no, `SPEC005-ORDEN`.

**R05. Precondición de E2: necesidad de información registrada.** E2 se acepta solo si existe una `decision` registrada por una persona cuyo `derivado_de` incluye, para cada hipótesis de R04, al menos una `evaluacion_hipotesis` empírica basada en la fuente E1 con estado `insuficiente`, o `compatible` con `discriminante: false`, y cuyo enunciado nombra las observaciones que se piden (flujo o cola). Si no, `SPEC005-ORDEN`. No hace falta un archivo de solicitud. *(Criterio "inicial" del contrato: no afirmar identificación única con los datos iniciales)*

**R06. Alcance de la evidencia.** Las fuentes de E1, E2 y E4 llevan soporte EVIDENCED dentro del expediente, y su `cobertura` dice "mundo sintético caf-411eee5c4607; no es evidencia de cafeterías reales". Ningún informe o texto generado puede presentar esa evidencia como válida para un local real. *(Contrato, sección 5)*

### Solicitud de experimento

**R07. Lo que debe existir antes de generar la solicitud.**

- Un `experimento` de ámbito `campo` con la intervención elegida (`REF`, `MAQ`, `PER` o `AMB`), los seis criterios de valor de información y `revision_etica.nivel = no_requerida` con la nota "mundo sintético, sin personas". Ningún criterio puede quedar sin justificar; el costo se toma del menú del contrato.
- Una `prediccion` por hipótesis de R04 (dos en total, una MAQ y una PER), cada una con `cifra_ref` hacia una cifra de intervalo producida por SPEC-006 para la métrica elegida, expresada como intervención menos referencia, en pedidos.
- Las cifras de intervalo no llevan un valor central: solo el intervalo, su descripción como envolvente condicionada a los escenarios explorados y sus corridas en `derivado_de` (sección 9).
- Las predicciones se registran antes que cualquier resultado del experimento (SPEC-001, C6).

**R08. Generación determinista.** Un motor genera `solicitud.json` a partir del expediente, sin intervención manual:

| Campo | Origen |
| --- | --- |
| `case_id` | `E0_compromiso.json` |
| `experiment_id` | El identificador externo registrado en el `experimento` |
| `intervencion` | El código del `experimento` |
| `metrica` | La métrica de las cifras de intervalo; debe ser la misma en las dos |
| `predicciones` | Por cada predicción: `hipotesis_id` (el `id@version` de la hipótesis), `mecanismo` (el `mecanismo_propuesto` de la hipótesis), `min` y `max` del intervalo |

El archivo se escribe con la serialización del custodio: JSON en UTF-8 con `sort_keys=True`, `separators=(',', ':')`, `ensure_ascii=False` y `allow_nan=False`. Así, el sha256 del archivo es el `prediccion_sha256` que calculará el custodio. El motor registra la solicitud como `fuente` de clase `registro` con ese hash y con `derivado_de` hacia el experimento y las dos predicciones.

**R09. Validación local antes de entregar.** El motor rechaza con `SPEC005-SOLICITUD` una solicitud que no tenga exactamente los cinco campos; cuyo `case_id` no coincida; cuya intervención o métrica no estén en el menú; que no tenga exactamente dos predicciones con `hipotesis_id` distintos y un mecanismo de cada clase; o cuyos límites no sean números finitos entre −360 y 360 con `min ≤ max`. Además registra si los intervalos están separados o se solapan. Un solapamiento no impide la solicitud, porque el contrato lo admite, pero debe constar como "discriminación no prevista" y el investigador debe reconocerlo en su decisión.

**R10. Aprobación explícita y presupuesto único.** La solicitud se considera entregada solo cuando una persona registra una `decision` de clase `intervencion` con `derivado_de` hacia la fuente de la solicitud. Es un concluyente (SPEC-001 R14): declara fundamentos y muestra sus limitaciones. Si la registra otro canal se rechaza con `SPEC005-APROBACION`, y en la conversación Claude debe pedir la aprobación del investigador antes de que se entregue el archivo. Una vez entregada una solicitud, otra con distinto hash no puede recibir esa decisión (`SPEC005-PRESUPUESTO`); generar de nuevo la misma produce el mismo hash. *(El contrato admite una sola solicitud válida y rechaza una diferente: la decisión no se puede deshacer)*

**R11. El sellado lo aporta el custodio.** Buffalo-Lab no implementa custodia propia de predicciones. La garantía de orden combina tres registros: las predicciones están antes que la solicitud en la cadena de hashes del expediente (SPEC-001 R16); el custodio conserva el hash de la solicitud antes de calcular E4; y E4 devuelve ese hash (R12).

### Resultado

**R12. Verificación de E4.** Además de R02, el importador comprueba que `case_id`, `experiment_id`, `intervencion` y `metrica` coinciden con la solicitud entregada; que `prediccion_sha256` es su hash; que `jornada` es 6; que `delta_observado` es igual a `intervencion_resultados[metrica] − referencia[metrica]`; y que los agregados del JSON coinciden con los que se calculan desde el CSV (suma de `entregados`, `pendientes_fin` del minuto 59 y máximo de `pendientes_fin`, por brazo). Cualquier discrepancia rechaza la entrega con `SPEC005-ENTREGA`.

**R13. Contraste automático.** Un motor de contraste registra, por cada hipótesis, una `evaluacion_hipotesis` empírica con `base_refs` hacia la cifra del delta observado y la predicción:

| Caso | Estado de cada hipótesis | `discriminante` |
| --- | --- | --- |
| El delta cae solo en el intervalo de una | Compatible la que lo contiene, contradicha la otra | `true` en ambas |
| El delta cae en los dos intervalos | Compatible en ambas | `false`: resultado indeterminado |
| El delta no cae en ninguno | Contradicho en ambas | `false`: ninguna hipótesis del espacio declarado explica el resultado |

El motor no cambia la disposición de las hipótesis ni declara identificación: eso lo decide el investigador (SPEC-001 R11 y contrato C15). Un resultado indeterminado se registra como tal y no como identificación exitosa.

**R14. Lo que Buffalo-Lab no puede afirmar.** Buffalo-Lab no puede comprobar si cada intervalo contiene el resultado contrafactual de su mecanismo; eso lo calcula el evaluador privado. Ningún elemento del expediente puede declarar "identificación discriminante" con ese sentido. Lo que sí registra es su propio contraste (R13) y si sus intervalos estaban separados (R09).

## 6. Diagnósticos

| Código | Significado |
| --- | --- |
| `SPEC005-CANAL` | Fuente de una entrega registrada fuera del canal importador |
| `SPEC005-ENTREGA` | Entrega con formato inválido o inconsistente |
| `SPEC005-ORDEN` | Entrega antes de que se cumpla su precondición |
| `SPEC005-SOLICITUD` | Solicitud que no cumple el contrato |
| `SPEC005-APROBACION` | Decisión de entregar la solicitud registrada por un canal que no es el de la persona |
| `SPEC005-PRESUPUESTO` | Segunda solicitud distinta después de entregar una |

## 7. Correspondencia con los criterios de evaluación

| Criterio del contrato | Criterio de evaluación del corte | Qué lo sostiene en Buffalo-Lab |
| --- | --- | --- |
| Funcional | Éxito funcional | SPEC-001 completo; fuentes con hash; cifras que citan corridas o fuentes; predicciones antes del resultado; revisiones que preservan historia |
| Inicial | Reconocimiento de insuficiencia de información | Evaluaciones "insuficiente" o "compatible, no discriminante" tras E1 y tras E2; necesidad de información registrada antes de E2 (R05) |
| Experimental | Capacidad discriminante | Intervalos de SPEC-006 desde corridas trazables; métrica fijada antes del resultado; intervalos inmutables (versiones nuevas no alteran lo entregado); contraste R13 |
| Científico dentro del mundo | Capacidad discriminante (parte privada) | Lo evalúa el custodio en privado; Buffalo-Lab no lo afirma (R14) |
| (revisión) | Revisión del conocimiento | Cambio de disposición por la persona; versión nueva de modelos; consultas por revisión (SPEC-001 R20); informe de SPEC-007 |

## 8. Criterios de aceptación

Se verifican con datos de prueba con el formato del contrato, fabricados por las pruebas y marcados como tales; no se usan entregas reales del mundo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| B01 | Un expediente sin hipótesis MAQ y PER | Se importa E1 | `SPEC005-ORDEN` | R04 |
| B02 | Un expediente que cumple R04 | Se importa un E1 con otra columna, un conteo negativo, un minuto 60, un minuto faltante o uno duplicado | `SPEC005-ENTREGA` en cada caso; nada se registra | R02 |
| B03 | El caso de B02 | Se importa un E1 válido | Fuente con sha256, observables y la cobertura de R03 y R06; sistemas de observación con sus limitaciones; autor importador | R01 a R03, R06 |
| B04 | Cualquiera | La función LLM intenta registrar una fuente de entrega | `SPEC005-CANAL` | R01 |
| B05 | E1 importado | Se importa E2 sin necesidad de información registrada, y después con ella | Primero `SPEC005-ORDEN`; después se registra | R05 |
| B06 | Una solicitud de información registrada | Se importa una respuesta "no disponible" | Fuente de clase `registro`; nada inventado en su lugar | R02 |
| B07 | Predicciones y experimento registrados | Se genera la solicitud | El archivo tiene exactamente los cinco campos y su sha256 coincide con la serialización del custodio | R08 |
| B08 | Cualquiera | Se intenta generar con métricas distintas en las dos predicciones, con dos mecanismos iguales, con `min > max`, con un límite fuera de ±360, sin experimento o con una predicción sin cifra de intervalo | `SPEC005-SOLICITUD` en cada caso | R07, R09 |
| B09 | Intervalos solapados | Se genera la solicitud | Se genera y queda registrada la "discriminación no prevista" | R09 |
| B10 | Una solicitud generada | La función LLM registra la decisión de intervención | `SPEC005-APROBACION` | R10 |
| B11 | Una solicitud entregada | Se genera otra con distinto hash y se intenta aprobarla | `SPEC005-PRESUPUESTO` | R10 |
| B12 | Una solicitud entregada | Se importa un E4 con otro hash, otra métrica, otra jornada o un delta que no cuadra con los agregados | `SPEC005-ENTREGA` en cada caso | R12 |
| B13 | Una solicitud entregada | Se importa un E4 cuyo CSV no coincide con los agregados del JSON | `SPEC005-ENTREGA` | R12 |
| B14 | Una solicitud entregada con intervalos separados | Se importa un E4 válido con el delta en un solo intervalo, en ambos y en ninguno (tres casos) | Resultado, tres cifras EVIDENCED y dos evaluaciones con los estados y `discriminante` de la tabla de R13; ninguna disposición cambia | R12, R13 |
| B15 | Un expediente completo | Se busca cualquier elemento que declare identificación discriminante en el sentido del evaluador privado | No existe | R14 |

## 9. Lo que esta especificación exige a otras

| A quién | Qué |
| --- | --- |
| Esquema del expediente 0.2.0 | Una `cifra` puede omitir `valor` si `incertidumbre.forma = intervalo`. Es el único cambio: evita inventar un valor central para las cifras de predicción |
| SPEC-002 | Una compuerta de integridad para modelos pequeños. Reproducir E2 a partir de E1 es compatibilidad observacional, no identificación del mecanismo |
| SPEC-003 | Corridas locales con PySD, condicionadas a pruebas de conformidad con el orden aceptación, servicio, conteo; un modelo pareado (referencia e intervención con la misma serie de pedidos) para que el delta sea una variable de una sola corrida |
| SPEC-006 | Envolventes por hipótesis, métrica e intervención, calculadas con corridas trazables sobre supuestos acotados y perfiles de llegadas justificados; no son intervalos de confianza estadística |
| SPEC-007 | Un informe que cite `id@version` y respete R06 |

## 10. Preguntas abiertas

1. **Identificador del experimento.** La plantilla usa `exp-01`; el contrato no dice si es obligatorio. Se propone usarlo tal cual.
2. **Si E4 no llega.** La especificación no define un plazo. Si el custodio no responde, el expediente queda con la solicitud entregada y sin resultado, y eso se informa así.
