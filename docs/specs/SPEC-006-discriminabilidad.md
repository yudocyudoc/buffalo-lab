# SPEC-006 · Discriminabilidad, envolventes y contraste de reproducción

| Campo | Valor |
| --- | --- |
| Estado | Aprobada |
| Versión | 0.4 |
| Depende de | SPEC-001 (registro), SPEC-002 (modelos admitidos), SPEC-003 0.3 (corridas, C5 y contexto de plan), SPEC-005 (entregas y predicciones), esquema del expediente 0.3.0 (`incertidumbre.valores_alcanzados`); SPEC-008 0.2.2 (los cambios d y e sirven a sus planes de diagnóstico) |
| Corte vertical A | Pasos 4 y 5 |
| Principios de arquitectura | 5 (abstenerse es válido), 6 (hipótesis rivales vivas hasta que la evidencia las separe), 4 (compatibilidad observacional no es validez) |

**Cambios 0.4 (T0/T1, delta `docs/propuestas/deltas/SPEC-006-0.4.md`, aprobado por el investigador con P1–P5):**

- (a) R04 juzga la reproducción frente a todas las jornadas recibidas de la fuente contrastada. Distingue jornadas recibidas, completas y evaluadas. Una jornada recibida y no evaluada, incluida una recibida de forma parcial, impide `compatible` y obliga a `insuficiente`.
- (b) R05 calcula «dentro de la muestra» con el linaje transitivo y registra la ruta versionada.
- (c) R06 y R07: toda envolvente nueva registra sus valores alcanzados, y R07 los comprueba por igualdad exacta.
- (d) y (e) R01: escenarios de diagnóstico con testigos y alcance del dominio. Implementados en el PR 5 de T0/T1 (`buffalo_lab/diagnostico.py`; formato en R01).

Las evaluaciones y envolventes históricas no se recalculan. La regla de `insuficiente` por cobertura incompleta es de SPEC-006 y no se extiende a E4 de SPEC-008, que tiene su propia cobertura de filas (SPEC-008 R13).

**Cambios 0.3 (revisión acotada del commit 67e7bdb; aprobada con dos precisiones: brazos declarados en el plan, SPEC-003 R14, y verificación del conjunto exacto de combinaciones, R01):** el plan debe incluir todas las hipótesis rivales y `discriminante: true` exige la evaluación completa de todas (R01, R04, F11e a F11h); una corrida fallida, inválida o pendiente no es evidencia contra una hipótesis: si ningún escenario válido reproduce y quedan escenarios sin evaluar, la evaluación es `insuficiente` (R04); no se producen envolventes desde planes incompletos (R07); los escenarios son el producto cartesiano explícito de valores y perfiles (R01); las corridas que alimentan esta especificación pasan las garantías de SPEC-003 0.3 R13 y R14 (R02); el plan declara el número exacto de corridas (R01) e identifica su artefacto en un campo estructurado `contenido.artefacto` de la `decision`, que el esquema 0.1.0 no tiene y se añade al 0.2.0 (sección 7); el contexto de plan del ejecutor queda especificado en SPEC-003 0.3 R12, incluida en este mismo cambio.

**Cambios 0.2 (revisión retrospectiva del commit 34c1c99):** regla conjunta de `discriminante` y caso "ninguna reproduce" (R04); qué significa reproducir las jornadas y correspondencia temporal (R04); la envolvente debe cubrir todos los escenarios del plan (R07); dependencias de ejecución cerradas: cómo cita la corrida al plan, solo perfiles observados en esta versión y entrega del esquema 0.2.0 (R02, sección 7); frase obligatoria sobre la jornada 6 (R06); calibración aceptada con sus condiciones (sección 2).

## 1. Propósito

Responder, con corridas trazables, tres preguntas del recorrido:

1. **¿Qué aporta una entrega?** Si los datos recibidos pueden, en principio, distinguir las hipótesis (paso 4).
2. **¿Cada modelo es compatible con lo observado?** Contraste de reproducción de E1 y E2 (paso 4).
3. **¿Qué experimento separaría las hipótesis?** Envolventes de lo que predice cada hipótesis para cada intervención y métrica, y la tabla que las compara (paso 5).

Los tres son procedimientos generales. Ninguna regla de esta especificación menciona un mecanismo concreto: la insuficiencia de información y la capacidad discriminante tienen que resultar del análisis, no de la especificación.

## 2. Alcance

**Incluye:** el plan de exploración; los tres procedimientos; las cifras de envolvente que usan las predicciones de SPEC-005; la tabla de discriminabilidad; los contratos que verifican todo lo anterior.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| Estimar parámetros (calibrar) | La función LLM formula el supuesto estimado como elemento versionado, con procedencia derivada de la fuente (por ejemplo E2), y la persona lo confirma; la evaluación que lo use declara la reproducción dentro de la muestra (R05). Esta especificación no calibra |
| Elegir el experimento | La función LLM propone y la persona decide (SPEC-005 R07 y R10); la tabla solo informa |
| Intervalos de confianza estadística | No se calculan: las envolventes dependen de los escenarios explorados |
| Contrastar el resultado del experimento | SPEC-005 R13 |

## 3. Definiciones

- **Escenario:** una combinación de valores de parámetros y un perfil de llegadas.
- **Perfil de llegadas:** la serie de pedidos aceptados de 60 minutos con que se alimenta un modelo. En esta versión, cada perfil es una jornada observada de una fuente, citada por fuente, observable y jornada. Los perfiles transformados quedan fuera de esta versión (pregunta abierta 1).
- **Plan de exploración:** el conjunto de escenarios que se van a correr, registrado antes de calcular nada (R01).
- **Envolvente:** para una hipótesis, una intervención y una métrica, el intervalo [mínimo, máximo] del delta (intervención menos referencia) sobre todas las corridas del plan. Está condicionada a esos escenarios; no es un intervalo de confianza.

## 4. Requisitos

### Plan de exploración

**R01. Plan registrado antes de calcular.** Antes de un procedimiento de las secciones siguientes se registra una `decision` de clase `avance`, el **plan**, que puede formular la función LLM y conserva su autor. Su `derivado_de` incluye los modelos, los supuestos y las fuentes que usa. Su enunciado describe, y su justificación razona:

- qué modelos se corren (las versiones exactas, una o más por hipótesis), con al menos uno por cada hipótesis rival: toda hipótesis del expediente cuyo `mecanismo_propuesto` sea un mecanismo declarado en E0, cualquiera que sea su disposición. En el corte A son las de `MAQ` y `PER` (SPEC-005 R04). Suspender o archivar una hipótesis no la saca del plan;
- los valores de cada parámetro: cada supuesto acotado al menos en su mínimo y en su máximo, más los puntos interiores que se quieran; cada supuesto con valor fijo, en ese valor;
- los perfiles de llegadas: cada uno, una jornada observada de una fuente;
- las intervenciones del menú del contrato que se exploran, con sus valores de los parámetros de intervención;
- para la reproducción, la tolerancia: 0 por defecto, porque las entregas son censos exactos; otra exige justificación.

Para que sus escenarios se puedan reconstruir, el plan guarda esa misma información en forma estructurada en un artefacto JSON en `artefactos/<sha256>`, en el formato de escenarios de SPEC-003 R12, y la `decision` lo identifica en su campo `contenido.artefacto` (esquema 0.2.0); el enunciado puede citar también el hash, pero ninguna regla lo lee del texto. El artefacto enumera **cada combinación declarada** como un escenario con identificador propio, sin agruparlas ni resumirlas, e indica si el escenario es de reproducción o de predicción.

**Escenarios y tamaño del plan.** Los escenarios de reproducción de cada modelo son el **producto cartesiano** de los valores seleccionados de cada uno de sus parámetros por los perfiles previstos; los de predicción, ese producto por las intervenciones exploradas. El plan no selecciona subconjuntos de ese producto. Se verifica el **conjunto exacto** de combinaciones, no solo su número: cada combinación del producto aparece exactamente una vez, de modo que una combinación duplicada no puede compensar otra omitida. El artefacto declara además los brazos de cada modelo pareado (SPEC-003 R14). El enunciado declara el número exacto de corridas, separado en reproducción y predicción, y ese número debe coincidir con el de escenarios del artefacto. Para la reproducción es la suma, sobre los modelos del plan, del producto del número de valores de cada parámetro por el número de jornadas: con dos modelos, cinco jornadas y dos parámetros de dos valores cada uno, 2 × 2 × 2 × 5 = **40** corridas; con tres valores por parámetro, 2 × 3 × 3 × 5 = **90**. La predicción multiplica además por las intervenciones exploradas.

**Planes de diagnóstico (0.4 d y e; implementados en el PR 5).** Un plan de diagnóstico, vinculado a una afirmación de un compromiso de SPEC-008, tiene escenarios `tipo: diagnostico`:

- sus entradas proceden de una fuente ya recibida;
- no produce envolventes ni predicciones;
- no se le exigen los extremos de los supuestos acotados si el compromiso declara el dominio;
- puede incluir modelos sin `hipotesis_ref` cuando el compromiso que cita el plan les asigna el rol de testigo. Esos modelos no cuentan como rivales ni participan en la regla conjunta de R04 (SPEC-008 R01a, R15).

El plan de diagnóstico declara el alcance de su dominio: `finito_exhaustivo` o `muestra` (SPEC-008 R08, R09).

*Formato y vínculo (PR 5, decisiones Q2–Q4).* El artefacto declara `"clase": "diagnostico"`, `compromiso_ref` (referencia versionada del compromiso) y `afirmacion_ref` (identificador local de la afirmación dentro de él). El compromiso se registra antes y el plan lo cita (no al revés, para evitar una circularidad: la admisión de modelos sin hipótesis depende de los testigos del compromiso). `derivado_de` lleva solo referencias a elementos: el compromiso, la fuente, los modelos y los supuestos de origen. Hay un único plan vigente por afirmación; las versiones anteriores del mismo plan se conservan. Además:

- `modelos` son exactamente los de la familia de la afirmación (los de sus rivales y sus testigos), cada uno con su `rol`, la `hipotesis_ref` solo en las rivales, la constante de entrada, el supuesto de origen de cada parámetro e `intervencion` (orígenes y valores de la referencia y del código del plan). Son modelos pareados (SPEC-003 R08) y el plan declara sus `brazos` (SPEC-003 R14);
- `dominio` copia el del compromiso para cada modelo: vectores, en su orden, y alcance. Cada valor está dentro de su supuesto (SPEC-003 R05); no se exigen los extremos. Un dominio finito de valores no agota el intervalo del supuesto;
- `perfiles` son jornadas de la fuente adjudicada con `fuente_ref`, `observable_id` (la columna de entradas del contexto común), `jornada` y `brazo` (el de referencia: el modelo pareado recibe una sola serie, SPEC-003 0.3.1). El plan puede omitir jornadas recibidas; entonces E4 no puede tener cobertura completa;
- `intervencion` es un código del menú: el del experimento de la afirmación si su máscara compromete el brazo intervenido, y la referencia en otro caso;
- `escenarios` son exactamente el producto modelo × vector × perfil, con el índice del vector, sus valores y los de la intervención del plan, y `conteo` su número.

Un plan de diagnóstico no produce contrastes, envolventes, evaluaciones de hipótesis ni predicciones (`SPEC006-PLAN`). Los planes de predicción conservan todos los requisitos anteriores sin debilitarlos: un plan de predicción con un modelo sin `hipotesis_ref` sigue rechazándose con `SPEC006-PLAN`.

Un procedimiento sin plan, o con un plan que omite una hipótesis rival, el mínimo o el máximo de un supuesto acotado, o que tiene un perfil que no sea una jornada observada de una fuente, cuyo número declarado de corridas no coincide con el artefacto, o cuyos escenarios no son exactamente el producto cartesiano (con una combinación duplicada, omitida o ajena a él), se rechaza con `SPEC006-PLAN`.

**R02. Corridas del plan.** Cada escenario del plan se corre con el ejecutor de SPEC-003 y queda registrado como corrida. Se pide con contexto de plan (SPEC-003 0.3 R12): el ejecutor comprueba que la corrida es la que declara el escenario, agrega el plan a su `derivado_de` y registra el identificador del escenario en su artefacto. Así sus limitaciones se propagan y R04 y R07 pueden confiar en la cobertura declarada sin volver a comparar cada corrida con el plan. Una corrida registrada pasó además las garantías de SPEC-003 0.3 sobre la corrida efectiva: restricciones de cada cola (R13) y deltas recalculados desde los brazos (R14). Un escenario cuya corrida el ejecutor rechazó, por cualquier diagnóstico, o que no se ha corrido, queda **sin evaluar**. Las corridas de un plan pueden registrarse en un solo lote.

### Aporte informativo de una entrega

**R03. Qué puede distinguir una entrega.** Una fuente informa sobre una hipótesis solo a través de observables que, por un sistema de observación, corresponden a fenómenos que el modelo de esa hipótesis representa con variables que el modelo calcula. Los observables que corresponden a entradas del modelo (las constantes de rol `aceptados` de SPEC-002) no distinguen hipótesis, porque todos los modelos los reciben iguales. Si una fuente no tiene ningún observable que distinga, un motor registra por cada hipótesis una `evaluacion_hipotesis` empírica `insuficiente`, con `discriminante: false`, `base_refs` hacia la fuente, sus sistemas de observación y los modelos, y una nota que lo explica. Si tiene alguno, corresponde el contraste de R04.

### Contraste de reproducción

**R04. Reproducción de las entregas.**

*Qué significa reproducir.* Una hipótesis reproduce las entregas si existe una misma versión de su modelo y un mismo conjunto de valores de parámetros del plan con el que, cambiando únicamente el perfil observado de cada jornada, se reproducen **todas** las jornadas dentro de la tolerancia. Ajustar cada jornada con parámetros distintos no cuenta como reproducir.

*Correspondencia temporal* (SPEC-003, sección 3): `entregados[t]` de la entrega se compara con el flujo del modelo en el minuto *t* (t = 0 a 59), y `pendientes_fin[t]` con el estado del modelo en *t + 1*, de modo que el cierre del minuto 59 se compara con el estado en t = 60. En general, cada observable que distingue (R03) se compara con la variable que le corresponde según el sistema de observación, con esta misma regla para flujos y estados.

*Jornadas de la fuente (0.4 a).* La reproducción se juzga frente a **todas las jornadas recibidas de la fuente contrastada**, no solo las del plan. Para cada fuente se distinguen tres conjuntos de jornadas:

- **recibidas:** alguna fila trae valor de algún observable que distingue;
- **completas:** la serie de 60 minutos de cada observable que distingue está entera;
- **evaluadas:** comparadas efectivamente con las corridas de un conjunto de parámetros.

Una jornada recibida pero incompleta sigue siendo visible: no se puede evaluar, y por tanto impide concluir que la cobertura es completa. Un perfil del plan que la fuente contrastada no trae en absoluto es un error del plan (`SPEC006-PLAN`), como en 0.3.

*Estado de cada hipótesis.* Una corrida fallida, inválida o pendiente no es evidencia contra una hipótesis. La compatibilidad es existencial: basta un conjunto compartido de parámetros que reproduzca todas las jornadas recibidas, y que otros conjuntos queden sin evaluar no la invalida. Las jornadas reproducidas por conjuntos distintos no se combinan.

| Si | Estado |
| --- | --- |
| Algún conjunto de parámetros del plan tiene registradas las corridas de todas sus jornadas, evalúa todas las jornadas recibidas de la fuente y las reproduce | `compatible` |
| Todos los escenarios de reproducción de la hipótesis tienen corrida registrada, cada conjunto evalúa todas las jornadas recibidas y ningún conjunto reproduce | `contradicho` |
| Ningún conjunto reproduce y queda al menos un escenario sin evaluar, o alguna jornada recibida (completa o no) queda sin evaluar | `insuficiente`. La nota lista los escenarios sin evaluar con su motivo, y las jornadas recibidas, completas, evaluadas y no evaluadas. Vale aunque los conjuntos ya fallen en las jornadas evaluadas, porque esta especificación no tiene una marca de cobertura incompleta |

*Regla conjunta.* El motor evalúa a la vez todas las hipótesis del plan, que son todas las rivales (R01), y registra en un mismo lote una evaluación por hipótesis rival, todas citando el mismo plan. Si el lote omite la evaluación de una rival, no se registra ninguna (`SPEC006-INCOMPLETO`). `discriminante` vale `true` en todas solo si exactamente una hipótesis es `compatible` y todas las demás son `contradicho`, es decir, con la evaluación completa de cada rival; en cualquier otro caso, incluido cualquier `insuficiente`, vale `false` en todas:

| Resultado conjunto | `discriminante` en todas |
| --- | --- |
| Exactamente una `compatible` y las demás `contradicho` | `true` |
| Dos o más `compatible` | `false` |
| Ninguna `compatible` y todas `contradicho` | `false` |
| Alguna `insuficiente` (en cualquier combinación) | `false` |

La evaluación cita en `base_refs` las corridas y las fuentes, e informa la máxima desviación del mejor conjunto de parámetros.

**R05. Lo que dice y no dice la reproducción.** La nota de cada evaluación de R04 debe decir:

- que es compatibilidad observacional y no identifica el mecanismo;
- que está condicionada a los escenarios del plan, y que un `contradicho` puede deberse a escenarios insuficientes y no solo al modelo;
- si el linaje de algún parámetro o de algún origen de la intervención alcanza la fuente con que se compara, que la reproducción es posiblemente dentro de la muestra (0.4 b). El linaje se recorre en anchura por `procedencia.fuente_ref` y `procedencia.derivado_de`, de forma transitiva y sin repetir nodos (control de ciclos). La coincidencia es por `id` de la fuente, en cualquier versión. La nota da:
  - el origen;
  - la ruta versionada más corta (`id@version` de cada salto);
  - `directo` (un salto) o `indirecto` (más de uno);
  - la fuente alcanzada y la fuente contrastada con sus referencias versionadas;
  - si la coincidencia es exacta o entre versiones distintas.

  La advertencia es conservadora: no afirma dependencia estadística ni presume independencia. La granularidad es la fuente.

### Envolventes y tabla de discriminabilidad

**R06. Cifras de envolvente.** Para cada hipótesis, intervención explorada y métrica, el motor registra una `cifra`:

- `variable`: la variable de delta de esa métrica en el modelo pareado (SPEC-003 R08);
- `escenario`: la intervención frente a la referencia, por ejemplo `MAQ-menos-REF`;
- `periodo`: minutos 0 a 59; `unidad`: `pedidos`; `estadistico`: `final`;
- sin `valor`; `incertidumbre.forma = intervalo`, con `minimo` y `maximo` iguales al mínimo y al máximo del delta final en las corridas del plan para esa hipótesis e intervención;
- `incertidumbre.valores_alcanzados` (0.4 c): el conjunto de deltas finales de esas corridas, ordenado y sin duplicados. Es obligatorio en toda envolvente nueva, cualquiera que sea la versión de cabecera del expediente. Las envolventes registradas antes de 0.4 no lo tienen y se siguen leyendo;
- `procedencia.tipo = derivado`, con `derivado_de` hacia esas corridas y el plan;
- `incertidumbre.descripcion`: cuántos escenarios y cuáles perfiles se usaron; que es una envolvente condicionada a ellos y no un intervalo de confianza; y, literalmente, la frase: «si la jornada 6 presenta un perfil fuera de los explorados, el delta puede quedar fuera de la envolvente aun con el mecanismo correcto». Desde 0.4 añade que un valor dentro del intervalo puede no estar entre los valores alcanzados; esta advertencia es obligatoria al registrar una envolvente nueva (`SPEC006-ENVOLVENTE`) y no se exige en lectura histórica.

**R07. Contrato de la envolvente.** No se producen envolventes desde planes incompletos: si algún escenario de predicción de esa hipótesis e intervención quedó sin evaluar (R02), no se registra ninguna envolvente para ellas, ni provisional ni parcial. Para seguir hay que registrar una nueva versión del plan, cuya justificación explique el cambio. Una cifra de envolvente se registra solo si:

- **cubre el plan completo:** cita exactamente las corridas de todos los escenarios que el plan prevé para esa hipótesis e intervención, ni una menos ni una de fuera; por ejemplo, si los deltas del plan son 0, 4 y 10, una envolvente que cite solo las dos primeras corridas se rechaza aunque [0, 4] coincida con ellas;
- sus límites coinciden exactamente con el mínimo y el máximo del delta final de esas corridas;
- si declara `valores_alcanzados`, coinciden exactamente con el conjunto ordenado y sin duplicados de esos deltas: un valor de más, de menos, cambiado, repetido o desordenado se rechaza. Al registrar una envolvente nueva el campo es obligatorio;
- todas usan modelos de la misma versión de hipótesis y la misma intervención;
- su descripción contiene la frase de R06 y, si alguna corrida tiene el aviso `SPEC002-CONTEO`, lo declara.

Si no, `SPEC006-ENVOLVENTE`. Los límites no se ajustan a mano: para cambiarlos hay que cambiar el plan.

**R08. Tabla de discriminabilidad.** Una consulta devuelve, para cada intervención y métrica del plan, las envolventes de cada hipótesis, si están separadas o se solapan, y el costo de la intervención según el contrato. Es una vista derivada de las cifras; no se registra aparte. El experimento (SPEC-005 R07) cita las cifras en que se basa su elección.

### Canal y neutralidad

**R09. Canal.** Solo el canal `motor/analisis` registra las evaluaciones de R03 y R04 y las cifras de R06. La función LLM puede formular el plan y proponer la interpretación, pero no registrar estos resultados (`SPEC006-CANAL`).

**R10. Sin resultado programado.** Las reglas de esta especificación deben dar resultados simétricos si se intercambian las etiquetas de las hipótesis: ninguna puede depender de qué mecanismo se llame MAQ o PER.

## 5. Diagnósticos

| Código | Significado |
| --- | --- |
| `SPEC006-PLAN` | Procedimiento sin plan, o plan que omite una hipótesis rival o los extremos de un supuesto acotado, con un perfil que no es una jornada observada, o con un número de corridas declarado distinto del de escenarios |
| `SPEC006-INCOMPLETO` | Lote de R04 que no trae la evaluación de cada hipótesis rival |
| `SPEC006-ENVOLVENTE` | Envolvente de un plan con escenarios sin evaluar, que no cubre todos los escenarios del plan, con límites o valores alcanzados que no coinciden, nueva y sin valores alcanzados o sin su advertencia, con corridas mezcladas, sin la frase de R06 o con un aviso de conteos no declarado |
| `SPEC006-CANAL` | Resultado de esta especificación registrado fuera del canal `motor/analisis` |

## 6. Criterios de aceptación

Con modelos, entregas y planes fabricados para desarrollo; ningún dato del mundo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| F01 | Corridas sin plan | Se pide una envolvente | `SPEC006-PLAN` | R01 |
| F02 | Un plan que omite el máximo de un supuesto acotado, otro con un perfil que no es una jornada observada, otro que declara 40 corridas de reproducción con 39 escenarios, y otro con 40 escenarios en el que una combinación está duplicada y otra omitida | Se ejecuta | `SPEC006-PLAN` en los cuatro | R01 |
| F03 | Un plan válido | Se ejecuta | Corridas registradas con el plan en su `derivado_de` y el identificador de escenario en su artefacto; el artefacto del plan reconstruye los escenarios | R01, R02 |
| F04 | El plan de F03 y el esquema 0.3.0 | Se calculan las envolventes | Una cifra por hipótesis, intervención y métrica, sin `valor`, con límites iguales al mínimo y máximo de las corridas, sus valores alcanzados y la descripción con la frase de R06; valida contra el esquema 0.3.0 | R06 |
| F05 | Una envolvente correcta | Se propone otra con un límite movido a mano, y otra sin la frase de R06 | `SPEC006-ENVOLVENTE` en ambas | R07 |
| F05b | Un plan cuyas corridas dan deltas 0, 4 y 10 | Se propone una envolvente [0, 4] que cita solo las dos primeras | `SPEC006-ENVOLVENTE` por cobertura | R07 |
| F06 | Corridas de dos hipótesis, de dos intervenciones o de fuera del plan | Se propone una envolvente que las mezcla | `SPEC006-ENVOLVENTE` | R07 |
| F07 | Una corrida del plan con el aviso `SPEC002-CONTEO` | Se propone una envolvente que no lo declara | `SPEC006-ENVOLVENTE` | R07 |
| F07b | Un plan con un escenario de predicción rechazado por el ejecutor | Se calculan las envolventes de esa hipótesis e intervención | No se registra ninguna (`SPEC006-ENVOLVENTE`); las de otras intervenciones completas sí | R07 |
| F08 | Envolventes de un plan con cuatro intervenciones | Se consulta la tabla | Una fila por intervención y métrica, con separación o solapamiento y costo; la referencia sin cambio da envolventes iguales | R08 |
| F09 | Una fuente fabricada cuyo único observable corresponde a la entrada de los modelos | Se evalúa su aporte | `insuficiente` para cada hipótesis, `discriminante: false`, con la nota | R03 |
| F10 | Entregas fabricadas, un modelo que las reproduce con un conjunto de parámetros del plan y otro que no | Se contrasta | El primero `compatible`, el segundo `contradicho`; `discriminante: true` en ambos | R04 |
| F11 | Dos modelos que reproducen las entregas | Se contrasta | Ambos `compatible`, `discriminante: false` en ambos | R04 |
| F11b | Ningún modelo reproduce las entregas | Se contrasta | Ambos `contradicho`, `discriminante: false` en ambos | R04 |
| F11c | Entregas en las que la cola cambia en el minuto 0 y en el minuto 59 | Se contrasta un modelo que las reproduce | `compatible`: el flujo del minuto *t* se compara con `entregados[t]` y el estado en *t + 1* con `pendientes_fin[t]`, incluido el estado en t = 60 | R04 |
| F11d | Entregas en las que cada jornada se reproduce con un valor de parámetro distinto y ningún valor común reproduce las cinco | Se contrasta | `contradicho` | R04 |
| F11e | Entregas que reproduce el modelo de una hipótesis; un plan que solo incluye esa hipótesis, aunque la rival esté suspendida | Se registra el plan | `SPEC006-PLAN`; no se emite ninguna evaluación con `discriminante: true` | R01, R04 |
| F11f | Un plan con las dos hipótesis; una reproduce y a la otra le falta una corrida de reproducción, sin que ningún conjunto completo la reproduzca | Se aplica la regla conjunta | La primera `compatible`, la segunda `insuficiente` con el escenario sin evaluar en la nota; `discriminante: false` en ambas | R04 |
| F11h | Como F11f, pero la corrida que falta fue rechazada por el ejecutor (por ejemplo, `SPEC003-COLA`) | Se aplica la regla conjunta | Igual que F11f: la corrida rechazada no cuenta como evidencia en contra; la nota da el diagnóstico | R02, R04 |
| F11g | Un plan completo con todas sus corridas | Se propone un lote con la evaluación de una sola hipótesis | `SPEC006-INCOMPLETO` | R04 |
| F12 | Un escenario con un supuesto derivado de la fuente contrastada | Se contrasta | La nota declara compatibilidad observacional, dependencia de los escenarios y reproducción dentro de la muestra | R05 |
| F13 | Resultados válidos | La función LLM intenta registrarlos | `SPEC006-CANAL` | R09 |
| F14 | Los casos F04, F05b, F07b, F08 y F09 a F11h | Se repiten con las etiquetas de las hipótesis intercambiadas | Resultados simétricos en evaluaciones, envolventes y tabla | R10 |
| F15 | Una fuente con tres jornadas completas y un plan que solo evalúa dos | Se contrasta | `insuficiente` en todas; la nota nombra la jornada recibida y no evaluada; frente a una fuente con solo las dos jornadas del plan, la misma hipótesis es `compatible` | R04 (0.4 a) |
| F16 | Una fuente cuya tercera jornada solo trae los primeros 30 minutos | Se contrasta con un plan de tres jornadas y con uno de dos | `insuficiente`; la jornada figura como recibida, no completa, «recibida incompleta» | R04 (0.4 a) |
| F17 | Un conjunto de parámetros reproduce todas las jornadas y otro de la misma hipótesis tiene una corrida pendiente | Se contrasta | `compatible` (semántica existencial) | R04 (0.4 a) |
| G07-S6 | Fuente con capacidad 2 y 3 por jornada (C2); plan solo con la jornada 1 | Se contrasta | Ninguna `compatible`; `insuficiente` con la jornada 2 en la nota, también para la hipótesis que ya falla en la jornada 1 | R04 (0.4 a) |
| G08-S6 | C2 con ambas jornadas | Se contrasta | Las dos `contradicho`, sin combinar vectores; mejor desviación conjunta 60 y 119 | R04 |
| G09-S6 | Un parámetro derivado de un resumen derivado de la fuente contrastada; otro derivado de la fuente directamente; un ciclo; otra versión de la fuente | Se contrasta | «indirecto» y «directo» con la ruta versionada; el ciclo termina sin advertencia; la coincidencia entre versiones se nombra con ambas referencias | R05 (0.4 b) |
| G10-S6 | Un plan con deltas repetidos | Se calculan las envolventes | `valores_alcanzados` es el conjunto ordenado sin duplicados; la descripción añade la frase de los valores alcanzados | R06 (0.4 c) |
| F05c | Una envolvente con valores alcanzados de más, de menos, cambiados, duplicados o desordenados; otra nueva sin el campo, también en un expediente con cabecera 0.2.0 | Se propone | `SPEC006-ENVOLVENTE` en todas | R07 (0.4 c) |
| F05d | Una envolvente registrada antes de 0.4, sin el campo | Se verifica contra su plan (lectura histórica) | Se verifica sin error | R07 (0.4 c) |

Los controles G07-S6 a G10-S6 prueban solo las capacidades de SPEC-006 que SPEC-008 necesita para G07–G10; no implementan E3, E4 ni E7 (PR 4–6 de T0/T1).

## 7. Lo que esta especificación exige a otras

| A quién | Qué |
| --- | --- |
| Esquema 0.3.0 | `incertidumbre.valores_alcanzados` (0.4 c), entregado en el PR 2 de T0/T1. Antes, en 0.2.0, dos cambios aditivos. Primero, `cifra.valor` opcional cuando `incertidumbre.forma = intervalo` (aprobado en SPEC-005). Segundo, aprobado: un campo opcional `artefacto` en el contenido de `decision`, con la misma estructura que en `fuente` y `modelo` (localizador, sha256, formato), para que el plan identifique su artefacto sin depender del texto; las demás decisiones no cambian. Entregado con la implementación de esta especificación, con sus pruebas |
| SPEC-003 0.3 (ejecutor) | Las garantías sobre la corrida efectiva (R13, restricciones de cada cola; R14, deltas recalculados desde los brazos), que deben estar implementadas antes de generar envolventes, y el contexto de plan de R12; todo incluido en este cambio con su nota de versión y los criterios D15 a D20. Sobre el contexto de plan: el ejecutor comprueba la corrida contra el escenario, agrega el plan al `derivado_de` y guarda el escenario en el artefacto. El escenario forma parte del hash de resultados; una corrida sin contexto conserva el hash de 0.2. La implementación de SPEC-006 empieza por la de SPEC-003 0.3 |
| SPEC-005 | Sus predicciones citan cifras de R06; su experimento cita las cifras en que basa la elección |

## 8. Preguntas abiertas

1. **Perfiles transformados.** Esta versión solo admite jornadas observadas como perfiles, que es el plan mínimo aceptado para el corte A. Admitir perfiles transformados (por ejemplo, escalados) exigiría definir cómo se materializan y cómo verifica el ejecutor su procedencia; se deja para una versión posterior si el plan lo necesita.
2. **Tamaño del plan.** Resuelta en R01: el plan declara el número exacto de corridas y se rechaza si no coincide con sus escenarios. El crecimiento es multiplicativo en los valores por parámetro; añadir puntos interiores es una decisión del plan, visible en ese número.
