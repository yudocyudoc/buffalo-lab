# SPEC-002 · Compuerta mínima de modelos

| Campo | Valor |
| --- | --- |
| Estado | Aprobada |
| Versión | 0.1.2 |
| Depende de | SPEC-001 (registro y admisión), SPEC-003 (motor, artefactos y conformidad del motor), SPEC-005 (semántica declarada del mundo) |
| Corte vertical A | Paso 2 (y, a través de la admisión de los modelos, pasos 4 y 5) |
| Principios de arquitectura | 2 (el software garantiza), 3 (las compuertas controlan admisibilidad, no cómo se construye), 4 (integridad, especificación y validez empírica son garantías distintas) |

**Cambios 0.1.2 (segunda revisión del PR #7):** los roles se comparan por la variable del archivo a la que resuelven, no por el identificador del manifiesto, de modo que dos identificadores con el mismo nombre no cuentan como dos colas (R01); un modelo es pareado solo si declara variables de delta con la relación `representa`, el mismo criterio del ejecutor (SPEC-003 R08), y otra relación con una métrica no lo convierte en pareado (R01). Criterio E16 ampliado.

**Cambios 0.1.1 (revisión retrospectiva del PR #7):** precisiones que la implementación necesitaba para cumplir 0.1. Un modelo es pareado si declara variables de delta (SPEC-003 R08), y entonces declara exactamente dos colas distintas que comparten `aceptados` (R01); dos colas no pueden declarar la misma variable de `pendientes` o `entregados` (R01); el rol `aceptados` debe ser una constante real del archivo (R01); cada admisión y cada reevaluación vuelve a leer y verificar el artefacto (R05); una salida no finita en una cola rechaza la corrida con `SPEC002-NO-FINITO` (R08).

## 1. Propósito

Hasta ahora ningún modelo puede quedar admitido, porque SPEC-001 no les asigna compuerta de admisión. Esta especificación define la compuerta mínima que el corte A necesita: comprueba que un modelo concreto es computacionalmente íntegro y que respeta las restricciones físicas y temporales que el mundo declara en E0. Es la **conformidad de cada modelo**, distinta de la conformidad del motor (SPEC-003, sección 3).

La compuerta no prefiere un mecanismo, no impone una forma funcional y no dice si el modelo describe el mundo. Admitir un modelo significa que puede usarse para explorar y predecir; su validez empírica se contrasta después, con datos.

## 2. Alcance

**Incluye:** las verificaciones de integridad y de conformidad con la semántica declarada; las sondas con que se ejercita el modelo; la declaración de roles que las hace posibles; la confirmación por persona para modelos; un aviso para corridas con conteos no enteros.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| Contrastar un modelo con E1 o E2 (reproducción de las entregas) | SPEC-006: es compatibilidad observacional, no admisión |
| Decidir qué mecanismo es correcto | El contraste del experimento (SPEC-005) y el investigador |
| Reconocimiento general de mecanismos del catálogo | Fuera del corte A |
| Formular modelos | La función LLM, con confirmación del investigador |

## 3. Lo que la compuerta exige y lo que no

| Exige (declarado en E0 o en SPEC-003) | No exige |
| --- | --- |
| Que cada jornada empiece sin pendientes | Que el servicio sea `MIN(capacidad, disponibles)` |
| Que los pendientes cumplan el balance: cierre = inicio + aceptados − entregados | Que se sirva todo lo disponible cuando hay capacidad |
| Que no se entregue más de lo disponible en el minuto (pendientes al inicio más aceptados del minuto) | Una capacidad constante en el tiempo |
| Que los conteos no sean negativos | Ningún mecanismo concreto (MAQ, PER u otro) |
| Que los conteos sean enteros cuando las entradas y los parámetros lo son | Que el modelo reproduzca E1 o E2 |
| Paso de 1 minuto, Euler, 0 a 60 (SPEC-003 R02) | |

Por ejemplo, un modelo en el que lo aceptado en un minuto no puede servirse hasta el siguiente respeta todas las restricciones de la izquierda: la compuerta lo admite. Si es una mala hipótesis, lo mostrarán los datos, no la compuerta.

## 4. Requisitos

### Declaración del modelo

**R01. Roles de cola.** Cada cola de servicio del modelo se declara en `mecanismos_declarados` con `mecanismo: "cola_de_servicio"` y estos roles, que apuntan a variables del manifiesto:

| Rol | Tipo de variable en el manifiesto |
| --- | --- |
| `pendientes` | `stock` |
| `aceptados` | `constante` (la serie de pedidos aceptados que recibe la corrida) |
| `entregados` | `flujo` |

Un modelo es pareado si declara variables de delta de las métricas con el mismo criterio que el ejecutor (SPEC-003 R08): una variable con correspondencia `representa` a un fenómeno cuyo nombre es una métrica. Otras relaciones (`aproxima`, `agrega`, `relacionada`) no declaran un delta. Un modelo pareado declara exactamente dos colas, una por brazo, con el mismo `aceptados`. Un modelo simple puede declarar una sola cola. Los roles se comparan por la variable del archivo a la que resuelven, no por el identificador del manifiesto: dos colas no pueden resolver `pendientes` ni `entregados` a la misma variable del archivo, y la variable de rol `aceptados` debe ser una constante del archivo, no una variable calculada. Cualquier incumplimiento hace fallar la verificación de conformidad.

**R02. Manifiesto completo.** Todas las variables de nivel (stocks) del archivo deben estar en el manifiesto. Un stock no declarado hace fallar la verificación de integridad: nada que acumule estado puede quedar fuera de lo que el expediente describe.

**R03. Valores para las sondas.** Para ejercitar el modelo, cada constante del archivo, salvo las de rol `aceptados` y los controles de tiempo, debe tener en el manifiesto una correspondencia con un fenómeno que tenga un `supuesto` en el `supuesto_refs` del modelo, con valor o con intervalo. Si alguna no lo tiene, las verificaciones de conformidad devuelven `no_evaluado` y el modelo queda pendiente; no se inventan valores.

### Sondas

**R04. Sondas fabricadas.** La compuerta ejercita el modelo con series de llegadas fabricadas, nunca con datos del mundo:

| Sonda | Pedidos aceptados por minuto |
| --- | --- |
| S0 | 0 en los 60 minutos |
| S1 | 1 en los 60 minutos |
| S2 | 10 en los 60 minutos |
| S3 | 12 en los minutos 0 a 9 y 0 después |
| S4 | Enteros de 0 a 8 generados con semilla fija |

Cada sonda se corre dos veces: con cada supuesto acotado en su mínimo y con cada uno en su máximo; los supuestos con valor usan su valor. Las corridas de sonda se hacen con el ejecutor de SPEC-003, pero no se registran como corridas del expediente: solo sus verificaciones quedan en la admisión.

### Verificaciones

**R05. Integridad computacional** (compuerta `modelo_integridad`, garantía `integridad`, obligatoria, de admisión). Pasa si:

- el archivo existe en el almacén y su contenido coincide con su hash, y PySD lo traduce (SPEC-003 R10);
- la configuración es la de SPEC-003 R02;
- el manifiesto es completo (R02) y sus nombres existen en el archivo;
- todas las corridas de sonda terminan y todas las variables del manifiesto son finitas en todos los tiempos.

Falla si alguna de estas condiciones no se cumple. Devuelve `no_evaluado` si el motor no tiene conformidad aprobada (SPEC-003 R01). Las dos compuertas de un modelo comparten el cálculo solo dentro de una misma evaluación; cada admisión y cada reevaluación vuelve a leer el artefacto y a verificar su hash.

**R06. Conformidad con la semántica declarada** (compuerta `modelo_conformidad`, garantía `especificacion`, obligatoria, de admisión). Para cada cola declarada y cada corrida de sonda, con *P* = pendientes, *A* = aceptados, *E* = entregados y *t* de 0 a 59:

- **condición inicial:** P(0) = 0;
- **balance:** P(t+1) = P(t) + A(t) − E(t);
- **disponibilidad:** 0 ≤ E(t) ≤ P(t) + A(t);
- **no negatividad:** P(t) ≥ 0 en los 61 estados;
- **conteos enteros:** si la sonda y todos los valores de parámetros usados son enteros, P y E son enteros en todos los tiempos;
- **roles:** los de R01, con sus tipos.

Pasa si todo se cumple; falla con el detalle de la primera violación por regla; devuelve `no_evaluado` en el caso de R03 o si la integridad no pasó. Las comparaciones usan una tolerancia de 1e-9.

**R07. Confirmación por persona.** Esta especificación agrega `modelo` a los tipos de la compuerta de confirmación por persona de SPEC-001 R11. Un modelo formulado por la función LLM queda pendiente hasta que el investigador lo reevalúa, aunque las verificaciones de R05 y R06 pasen. Es compatible con SPEC-001 R09: el modelo queda admitido solo si las tres compuertas obligatorias de admisión pasan.

**R08. Conteos no enteros y salidas no finitas en corridas.** Una corrida cuyo modelo tiene colas declaradas y cuyos resultados contienen un valor no finito en `pendientes` o `entregados` se rechaza en la entrada con `SPEC002-NO-FINITO`. Si los valores son finitos pero no enteros, se registra con un aviso `SPEC002-CONTEO`. No es un error, porque los parámetros de una corrida pueden ser no enteros a propósito; pero el aviso queda en el recibo y SPEC-006 no puede usar esa corrida para una predicción sin declararlo.

## 5. Diagnósticos y verificaciones

| Código o verificador | Significado |
| --- | --- |
| `modelo_integridad` | Verificación de R05 en la admisión |
| `modelo_conformidad` | Verificación de R06 en la admisión |
| `SPEC002-CONTEO` | Aviso de conteos no enteros en una corrida (R08) |
| `SPEC002-NO-FINITO` | Corrida con salidas no finitas en una cola (R08) |

## 6. Criterios de aceptación

Con modelos y sondas fabricados para desarrollo; ningún dato del mundo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| E01 | El modelo pareado de prueba de SPEC-003 con sus roles y supuestos | La persona lo propone | Integridad y conformidad pasan; queda `admitido` | R01, R03 a R07 |
| E02 | El mismo modelo | Lo propone la función LLM | Integridad y conformidad pasan, la confirmación queda `no_evaluado`; `pendiente` hasta que la persona lo reevalúa, y entonces `admitido` | R07 |
| E03 | Un modelo cuyo archivo no coincide con su hash, o con paso 0.25 | Se propone | `modelo_integridad` falla; `rechazado` | R05 |
| E04 | Un modelo con un stock que no está en el manifiesto | Se propone | `modelo_integridad` falla | R02, R05 |
| E05 | Un modelo cuyo pendiente empieza en 3 | Se propone | `modelo_conformidad` falla por condición inicial | R06 |
| E06 | Un modelo cuyo stock integra `Aceptados − Entregados − 1` | Se propone | Falla por balance | R06 |
| E07 | Un modelo con `Entregados = Capacidad` sin límite de disponibilidad | Se propone | Falla por disponibilidad y por no negatividad | R06 |
| E08 | Un modelo con `Entregados = 0.5 * Capacidad`, entradas y parámetros enteros | Se propone | Falla por conteos enteros | R06 |
| E09 | Un modelo en el que lo aceptado no se sirve hasta el minuto siguiente | Se propone | Ambas verificaciones pasan: la compuerta no impone la forma del servicio | Sección 3 |
| E10 | Un modelo sin `cola_de_servicio` declarada, o con el rol `entregados` apuntando a un stock | Se propone | Falla por roles | R01, R06 |
| E11 | Un modelo con una constante sin supuesto que la respalde | Se propone | Conformidad `no_evaluado`; `pendiente` | R03 |
| E12 | Un motor sin conformidad aprobada | Se propone un modelo correcto | Integridad `no_evaluado`; `pendiente` | R05 |
| E13 | Un modelo admitido y parámetros no enteros | El ejecutor registra una corrida | Se registra con el aviso `SPEC002-CONTEO` | R08 |
| E14 | Cualquiera de los anteriores | Se revisa el expediente | Ninguna corrida de sonda aparece como corrida registrada; sus resultados solo constan en las verificaciones | R04 |
| E15 | Un modelo propuesto por la función LLM y pendiente | Se altera su archivo y la persona lo reevalúa | `rechazado` | R05 |
| E16 | Un modelo pareado cuyo brazo intervenido empieza con pendientes | Se declara solo la cola de referencia, la misma cola dos veces, o una segunda cola con identificadores distintos que resuelven a las variables de referencia | `rechazado` por roles en los tres casos; con las dos colas correctas, `rechazado` por condición inicial; el archivo correcto queda admitido. Un modelo simple con una cola queda admitido, también si una de sus variables tiene una relación `relacionada` con una métrica | R01 |
| E17 | Un modelo cuyo `aceptados` es una variable calculada en el archivo | Se propone | `rechazado` por roles | R01 |
| E18 | Un modelo admitido que produce un valor no finito con un parámetro intermedio | El ejecutor corre con ese parámetro | `rechazado_en_entrada`, `SPEC002-NO-FINITO`, sin excepción | R08 |

## 7. Preguntas abiertas

1. **Supuestos de las constantes de intervención.** Con R03, los incrementos del menú de intervenciones también necesitan un supuesto. Es coherente (el valor viene del contrato), pero puede ser más natural que esas constantes citen la fuente E0. No se propone cambiarlo en el corte A.
2. **Combinaciones de supuestos.** Las sondas usan dos combinaciones (todos en mínimo y todos en máximo). Con más de un supuesto acotado, algunas violaciones podrían aparecer solo en combinaciones mixtas. Para el corte A, con pocos parámetros, se considera suficiente.
