# SPEC-006 · Discriminabilidad, envolventes y contraste de reproducción

| Campo | Valor |
| --- | --- |
| Estado | Borrador |
| Versión | 0.1 |
| Depende de | SPEC-001 (registro), SPEC-002 (modelos admitidos), SPEC-003 (corridas y C5), SPEC-005 (entregas y predicciones), esquema del expediente 0.2.0 |
| Corte vertical A | Pasos 4 y 5 |
| Principios de arquitectura | 5 (abstenerse es válido), 6 (hipótesis rivales vivas hasta que la evidencia las separe), 4 (compatibilidad observacional no es validez) |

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
| Estimar parámetros (calibrar) | La función LLM formula supuestos derivados de las entregas y la persona los confirma; esta especificación no calibra |
| Elegir el experimento | La función LLM propone y la persona decide (SPEC-005 R07 y R10); la tabla solo informa |
| Intervalos de confianza estadística | No se calculan: las envolventes dependen de los escenarios explorados |
| Contrastar el resultado del experimento | SPEC-005 R13 |

## 3. Definiciones

- **Escenario:** una combinación de valores de parámetros y un perfil de llegadas.
- **Perfil de llegadas:** la serie de pedidos aceptados de 60 minutos con que se alimenta un modelo. Cada perfil cita su origen: una jornada de una fuente, o un supuesto que describe una transformación justificada de jornadas observadas.
- **Plan de exploración:** el conjunto de escenarios que se van a correr, registrado antes de calcular nada (R01).
- **Envolvente:** para una hipótesis, una intervención y una métrica, el intervalo [mínimo, máximo] del delta (intervención menos referencia) sobre todas las corridas del plan. Está condicionada a esos escenarios; no es un intervalo de confianza.

## 4. Requisitos

### Plan de exploración

**R01. Plan registrado antes de calcular.** Antes de un procedimiento de las secciones siguientes se registra una `decision` de clase `avance`, el **plan**, que puede formular la función LLM y conserva su autor. Su `derivado_de` incluye los modelos, los supuestos y las fuentes que usa. Su enunciado describe, y su justificación razona:

- qué modelos se corren (las versiones exactas, una o más por hipótesis);
- los valores de cada parámetro: cada supuesto acotado al menos en su mínimo y en su máximo, más los puntos interiores que se quieran; cada supuesto con valor fijo, en ese valor;
- los perfiles de llegadas y el origen de cada uno;
- las intervenciones del menú del contrato que se exploran, con sus valores de los parámetros de intervención;
- para la reproducción, la tolerancia: 0 por defecto, porque las entregas son censos exactos; otra exige justificación.

Para que sus escenarios se puedan reconstruir, el plan guarda esa misma información en forma estructurada en un artefacto JSON en `artefactos/<sha256>`, y su enunciado cita el hash. Un procedimiento sin plan, o con un plan que omite el mínimo o el máximo de un supuesto acotado o un perfil sin origen, se rechaza con `SPEC006-PLAN`.

**R02. Corridas del plan.** Cada escenario del plan se corre con el ejecutor de SPEC-003 y queda registrado como corrida. Las corridas de un plan pueden registrarse en un solo lote. Su `derivado_de` incluye el plan, de modo que sus limitaciones se propagan a todo lo que dependa de ellas.

### Aporte informativo de una entrega

**R03. Qué puede distinguir una entrega.** Una fuente informa sobre una hipótesis solo a través de observables que, por un sistema de observación, corresponden a fenómenos que el modelo de esa hipótesis representa con variables que el modelo calcula. Los observables que corresponden a entradas del modelo (las constantes de rol `aceptados` de SPEC-002) no distinguen hipótesis, porque todos los modelos los reciben iguales. Si una fuente no tiene ningún observable que distinga, un motor registra por cada hipótesis una `evaluacion_hipotesis` empírica `insuficiente`, con `discriminante: false`, `base_refs` hacia la fuente, sus sistemas de observación y los modelos, y una nota que lo explica. Si tiene alguno, corresponde el contraste de R04.

### Contraste de reproducción

**R04. Reproducción de las entregas.** Para cada modelo del plan y cada escenario de reproducción, el motor corre el modelo con los pedidos aceptados de cada jornada como perfil y compara, minuto a minuto, cada observable que distingue (R03) con la variable que le corresponde. Por hipótesis:

| Si | Estado de la evaluación | `discriminante` |
| --- | --- | --- |
| Algún escenario del plan reproduce todas las jornadas dentro de la tolerancia | `compatible` | `true` solo si todas las rivales quedan `contradicho`; si no, `false` |
| Ningún escenario del plan las reproduce | `contradicho` | Igual regla |

La evaluación cita en `base_refs` las corridas y las fuentes, e informa la máxima desviación encontrada.

**R05. Lo que dice y no dice la reproducción.** La nota de cada evaluación de R04 debe decir:

- que es compatibilidad observacional y no identifica el mecanismo;
- que está condicionada a los escenarios del plan, y que un `contradicho` puede deberse a escenarios insuficientes y no solo al modelo;
- si algún parámetro del escenario viene de un supuesto derivado de la misma fuente con que se compara, que la reproducción es dentro de la muestra.

### Envolventes y tabla de discriminabilidad

**R06. Cifras de envolvente.** Para cada hipótesis, intervención explorada y métrica, el motor registra una `cifra`:

- `variable`: la variable de delta de esa métrica en el modelo pareado (SPEC-003 R08);
- `escenario`: la intervención frente a la referencia, por ejemplo `MAQ-menos-REF`;
- `periodo`: minutos 0 a 59; `unidad`: `pedidos`; `estadistico`: `final`;
- sin `valor`; `incertidumbre.forma = intervalo`, con `minimo` y `maximo` iguales al mínimo y al máximo del delta final en las corridas del plan para esa hipótesis e intervención;
- `procedencia.tipo = derivado`, con `derivado_de` hacia esas corridas y el plan;
- `incertidumbre.descripcion`: cuántos escenarios y cuáles perfiles se usaron, que es una envolvente condicionada a ellos y no un intervalo de confianza, y que la jornada predicha no se ha observado.

**R07. Contrato de la envolvente.** Una cifra de envolvente se registra solo si sus límites coinciden exactamente con los que se recalculan desde las corridas que cita; si todas esas corridas pertenecen al mismo plan, usan modelos de la misma versión de hipótesis y tienen la misma intervención; y si, cuando alguna de ellas tiene el aviso `SPEC002-CONTEO`, la descripción lo declara. Si no, `SPEC006-ENVOLVENTE`. Los límites no se ajustan a mano: para cambiarlos hay que cambiar el plan.

**R08. Tabla de discriminabilidad.** Una consulta devuelve, para cada intervención y métrica del plan, las envolventes de cada hipótesis, si están separadas o se solapan, y el costo de la intervención según el contrato. Es una vista derivada de las cifras; no se registra aparte. El experimento (SPEC-005 R07) cita las cifras en que se basa su elección.

### Canal y neutralidad

**R09. Canal.** Solo el canal `motor/analisis` registra las evaluaciones de R03 y R04 y las cifras de R06. La función LLM puede formular el plan y proponer la interpretación, pero no registrar estos resultados (`SPEC006-CANAL`).

**R10. Sin resultado programado.** Las reglas de esta especificación deben dar resultados simétricos si se intercambian las etiquetas de las hipótesis: ninguna puede depender de qué mecanismo se llame MAQ o PER.

## 5. Diagnósticos

| Código | Significado |
| --- | --- |
| `SPEC006-PLAN` | Procedimiento sin plan, o plan sin los extremos de un supuesto acotado o con un perfil sin origen |
| `SPEC006-ENVOLVENTE` | Límites que no coinciden con las corridas citadas, corridas mezcladas, o aviso de conteos no declarado |
| `SPEC006-CANAL` | Resultado de esta especificación registrado fuera del canal `motor/analisis` |

## 6. Criterios de aceptación

Con modelos, entregas y planes fabricados para desarrollo; ningún dato del mundo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| F01 | Corridas sin plan | Se pide una envolvente | `SPEC006-PLAN` | R01 |
| F02 | Un plan que omite el máximo de un supuesto acotado, y otro con un perfil sin origen | Se ejecuta | `SPEC006-PLAN` en ambos | R01 |
| F03 | Un plan válido | Se ejecuta | Corridas registradas con el plan en su `derivado_de`; el artefacto del plan reconstruye los escenarios | R01, R02 |
| F04 | El plan de F03 | Se calculan las envolventes | Una cifra por hipótesis, intervención y métrica, sin `valor`, con límites iguales al mínimo y máximo de las corridas, y la descripción completa; valida contra el esquema 0.2.0 | R06 |
| F05 | Una envolvente correcta | Se propone otra con un límite movido a mano | `SPEC006-ENVOLVENTE` | R07 |
| F06 | Corridas de dos hipótesis, de dos intervenciones o de fuera del plan | Se propone una envolvente que las mezcla | `SPEC006-ENVOLVENTE` | R07 |
| F07 | Una corrida del plan con el aviso `SPEC002-CONTEO` | Se propone una envolvente que no lo declara | `SPEC006-ENVOLVENTE` | R07 |
| F08 | Envolventes de un plan con cuatro intervenciones | Se consulta la tabla | Una fila por intervención y métrica, con separación o solapamiento y costo; la referencia sin cambio da envolventes iguales | R08 |
| F09 | Una fuente fabricada cuyo único observable corresponde a la entrada de los modelos | Se evalúa su aporte | `insuficiente` para cada hipótesis, `discriminante: false`, con la nota | R03 |
| F10 | Entregas fabricadas, un modelo que las reproduce con un escenario del plan y otro que no | Se contrasta | El primero `compatible`, el segundo `contradicho`; `discriminante: true` en ambos | R04 |
| F11 | Dos modelos que reproducen las entregas | Se contrasta | Ambos `compatible`, `discriminante: false` | R04 |
| F12 | Un escenario con un supuesto derivado de la fuente contrastada | Se contrasta | La nota declara compatibilidad observacional, dependencia de los escenarios y reproducción dentro de la muestra | R05 |
| F13 | Resultados válidos | La función LLM intenta registrarlos | `SPEC006-CANAL` | R09 |
| F14 | Los casos F09 a F11 | Se repiten con las etiquetas de las hipótesis intercambiadas | Resultados simétricos | R10 |

## 7. Lo que esta especificación exige a otras

| A quién | Qué |
| --- | --- |
| Esquema 0.2.0 | `cifra.valor` opcional cuando `incertidumbre.forma = intervalo` (ya aprobado en SPEC-005) |
| SPEC-005 | Sus predicciones citan cifras de R06; su experimento cita las cifras en que basa la elección |

## 8. Preguntas abiertas

1. **Perfiles para la jornada 6.** Usar las jornadas observadas como perfiles es la opción mínima. Si la jornada 6 queda fuera de ese rango, la envolvente puede no contener el resultado aunque el mecanismo sea correcto. La especificación exige declararlo, pero no impone perfiles adicionales; la decisión queda en el plan.
2. **Tamaño del plan.** Con dos hipótesis, cuatro intervenciones, dos extremos por supuesto acotado y cinco perfiles, el plan tiene del orden de cien a doscientas corridas pequeñas. Se considera manejable para el corte A.
