# SPEC-003 · Corridas locales y cifras simuladas

| Campo | Valor |
| --- | --- |
| Estado | Aprobada |
| Versión | 0.3.1 |
| Depende de | SPEC-001 (registro), SPEC-005 (contrato del mundo y forma de las predicciones) |
| Corte vertical A | Pasos 2, 4 y 5 |
| Principios de arquitectura | 2 (el software garantiza), 4 (integridad computacional distinta de validez empírica) |

**Cambios 0.3.1 (aditivo; PR 5 de T0/T1, decisión Q4 aprobada por el investigador el 10 de diciembre de 2026):** una serie de entrada tomada de una fuente con columna `brazo` declara además el brazo cuyo valor usa (`brazo`, valor de esa columna). R05 comprueba la serie contra las filas de ese brazo, y exige el brazo si la fuente tiene esa columna (y lo rechaza si no la tiene), con `SPEC003-ORIGEN`. R12 lo incluye en la correspondencia con el escenario. Una serie de una fuente sin columna `brazo` no cambia. **Restricciones vigentes del ejecutor pareado**, documentadas y no extendidas: una sola serie de entrada para ambos brazos (R08), reloj de 60 pasos de un minuto (R11) y estado inicial 0 en las colas de los modelos del expediente. Un contexto que exija entradas independientes por brazo, otro reloj u otro estado inicial queda fuera de capacidad de este ejecutor (SPEC-008 E4 `fuera_de_capacidad`); no es una exclusión.

**Cambios 0.3 (los pide SPEC-006 R02 y la revisión de los commits 2ce0b65 y 67e7bdb):** dos garantías sobre la corrida efectiva, necesarias antes de producir envolventes: restricciones de cada cola en la trayectoria realmente ejecutada (R13, `SPEC003-COLA`) y deltas recalculados desde los dos brazos, con la identidad de los brazos declarada en el plan antes de ejecutar (R14, `SPEC003-DELTA`; precisión de la aprobación), porque la corrida de neutralidad solo comprueba que los deltas valen 0 cuando los brazos son iguales. Además, contexto de plan opcional en la corrida (R12, `SPEC003-PLAN`). Criterios D15 a D20. El ejecutor comprueba que la corrida es la que el plan prevé para el escenario citado, agrega el plan al `derivado_de` y guarda el plan y el escenario en el artefacto de resultados. Efecto sobre los hashes: el contexto forma parte del artefacto y, por tanto, de su hash (R04, R07); una corrida sin contexto no lleva el campo y conserva el hash que tenía con 0.2. Es aditivo: no cambia ninguna otra regla.

**Cambios 0.2 (revisión del commit badbb18):** la conformidad exige pruebas ejecutadas y aprobadas (R01); C5 verifica también escenario y unidad (R09); el código ejecutado corresponde al archivo identificado por su hash (R10); se separa la conformidad del motor de la de cada modelo (sección 3); se documentan los 60 intervalos y 61 estados (R11).

## 1. Propósito

Ejecutar localmente los modelos del expediente, registrar cada corrida con todo lo necesario para reproducirla y registrar cifras simuladas que coincidan con lo que la corrida produjo (contrato C5 del esquema). Es la defensa directa contra una cifra atribuida a una simulación que no la produjo.

## 2. Alcance

**Incluye:** el motor y su conformidad; el ejecutor de corridas; los artefactos de modelos y resultados; el modelo pareado que exige SPEC-005; el registro de cifras simuladas y el contrato C5.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| Formular modelos y admitirlos | La función LLM formula; SPEC-002 define la compuerta |
| Barridos y envolventes | SPEC-006, que usa corridas de esta especificación |
| Calibración, optimización, Simlin, OpenModelica, simulación cruzada | No las necesita el corte A |

## 3. Motor

**PySD 3.15.0**, ejecutado localmente en Python, con modelos en formato Vensim (`.mdl`). La elección está condicionada a la conformidad temporal (R01).

### Resultado de la conformidad (7 de diciembre de 2026)

La batería `buffalo_lab/conformidad/bateria.py` compara PySD con la semántica pública del contrato (`buffalo_lab/conformidad/semantica.py`: aceptación, servicio y conteo al cierre; jornada que empieza vacía), usando el modelo pareado de prueba `buffalo_lab/conformidad/cola_pareada.mdl` y solo datos fabricados. `tests/test_conformidad_pysd.py` la ejecuta dentro de las pruebas del repositorio.

| Prueba | Casos | Resultado |
| --- | --- | --- |
| Casos fabricados | 15: sin llegadas, sin saturación, saturado desde el inicio, ráfaga y vaciado, llegada en el último minuto, capacidades iguales, capacidad fraccionaria y 8 aleatorios; ambos brazos | Coincide minuto a minuto en entregados y pendientes, y en los tres agregados y sus deltas |
| Capacidad variable por minuto | Serie de capacidad como parámetro | Coincide |
| Servicio del mismo minuto | Un pedido aceptado en *t* se sirve en *t* | Coincide |
| Determinismo | Dos corridas iguales | Salidas idénticas |

**Verificación de la batería:** si el servicio se formula sin los pedidos aceptados del minuto (`MIN(Capacidad, Pendientes / TIME STEP)`), que es el error habitual al pasar de eventos discretos a dinámica de sistemas, las pruebas fallan desde el minuto 0.

**Condiciones de validez:** la conformidad vale para paso de 1 minuto, integración de Euler, y servicio formulado como `MIN(capacidad, pendientes / TIME STEP + aceptados)`. Fuera de esas condiciones no está comprobada.

**Lo que no prueba:** que algún modelo describa el mundo. La semántica de referencia solo codifica reglas públicas del contrato; no contiene mecanismos, parámetros ni datos reservados.

### Conformidad del motor frente a conformidad de cada modelo

Son cosas distintas y se comprueban en lugares distintos:

| | Conformidad del motor | Conformidad de un modelo |
| --- | --- | --- |
| Pregunta | ¿PySD ejecuta con la semántica temporal declarada una formulación que la respeta? | ¿Este modelo concreto respeta las restricciones físicas y temporales del mundo? |
| Cómo | Batería con el modelo de prueba y datos fabricados | Compuerta sobre cada modelo: balance, no negatividad, orden de eventos, conteos enteros, reproducción de las entregas |
| Dónde | Esta especificación (R01) | SPEC-002 |

Una corrida registrada por esta especificación acredita que el motor es conforme, que la corrida es reproducible y, desde 0.3, que en esa corrida concreta cada cola declarada respeta las restricciones físicas (R13) y que los deltas declarados coinciden con los recalculados desde los brazos (R14). No acredita que el modelo respete el mundo. En particular, esta especificación no rechaza una corrida cuyos conteos no sean enteros: eso es el aviso de SPEC-002 R08.

### Tiempo: 60 intervalos y 61 estados

Una jornada tiene 60 intervalos de operación (minutos 0 a 59) y 61 estados (t = 0 a 60). El estado en *t* es el que hay al inicio del minuto *t*; el flujo en *t* es lo que ocurre durante el minuto *t* (aceptación y servicio). El estado en t = 60 es el cierre del minuto 59: no hay minuto 60 ni servicio adicional. Las métricas del contrato se leen así: `entregados_total` y `pendientes_maximo` resumen los minutos 0 a 59 y se leen en los estados acumulados en t = 60; `pendientes_final` es el estado en t = 60.

## 4. Requisitos

### Motor

**R01. Conformidad previa, ejecutada y aprobada.** El ejecutor ejecuta la batería de conformidad al iniciarse, con la versión instalada de PySD, y no corre ningún modelo si no fue ejecutada y aprobada. Una batería que no se pudo ejecutar (por ejemplo, porque PySD no está instalado) o que se omitió no acredita conformidad. Cada artefacto de resultados registra la versión de PySD, el hash de la batería y su resultado. Si la versión instalada no es la fijada, la batería debe pasar igual; si falla o no se ejecuta, no hay corridas hasta diagnosticar la causa (`SPEC003-MOTOR`). Una prueba omitida en la suite del repositorio por falta de PySD tampoco acredita conformidad.

**R02. Condiciones de la corrida.** Toda corrida usa paso de 1 minuto, integración de Euler, tiempo inicial 0 y final 60. El ejecutor rechaza un modelo cuya configuración difiera (`SPEC003-CONFIGURACION`).

### Artefactos

**R03. Modelo identificado por su contenido.** El archivo `.mdl` de un modelo se guarda en el directorio del expediente, en `artefactos/<sha256>`, y su hash es el `artefacto.sha256` del elemento `modelo`. Los nombres del manifiesto de variables deben existir en el archivo; si no, `SPEC003-MANIFIESTO`.

**R04. Resultados reproducibles.** Los resultados de una corrida se guardan como un JSON en `artefactos/<sha256>`, con: hash del modelo, versión del motor, configuración, valor y origen de cada parámetro, cada serie de entrada con su origen, y la salida de cada variable del manifiesto en cada tiempo. Si la corrida tiene contexto de plan (R12), el artefacto guarda además `plan` con la referencia al plan y el identificador del escenario; en una corrida sin contexto el campo no existe (no se escribe vacío ni nulo). Su hash es el `resultados.sha256` de la `corrida`.

### Corridas

**R05. Origen de cada parámetro y entrada.** Toda constante del modelo distinta de los controles de tiempo debe recibir un valor explícito en la corrida; no se usan los valores que traiga el archivo. Un nombre que no sea una constante del modelo se rechaza con `SPEC003-PARAMETRO`. Cada parámetro y cada serie de entrada debe citar su origen: un `supuesto` (con su valor o con un valor dentro de su intervalo, si está acotado) o una `fuente` con el observable y la jornada usados (y el brazo, si la fuente tiene columna `brazo`: 0.3.1). Un parámetro sin origen se rechaza con `SPEC003-ORIGEN`. Los orígenes van en el `derivado_de` de la corrida, de modo que sus limitaciones se propagan (SPEC-001 6.2).

**R06. Canal.** Solo el canal del ejecutor (`motor`, id `pysd`) registra corridas y cifras simuladas. Una función LLM puede pedir una corrida, pero no registrarla ni escribir su resultado (`SPEC003-CANAL`).

**R07. Determinismo.** Repetir una corrida con el mismo modelo, parámetros, entradas y contexto de plan (o sin él) produce un artefacto de resultados con el mismo hash. La misma corrida con contexto de plan y sin él produce hashes distintos, porque el contexto es parte del artefacto. Si no, `SPEC003-DETERMINISMO` y la corrida no se registra.

### Modelo pareado

**R08. Estructura del modelo pareado.** Un modelo usado para predicciones de SPEC-005 contiene los dos brazos (referencia e intervención) alimentados con la misma serie de pedidos aceptados, y tres variables de delta, una por métrica del contrato, que en el tiempo final valen intervención menos referencia. Cada variable de delta declara en el manifiesto la correspondencia `representa` con el fenómeno de su métrica, que se identifica porque su `nombre` es el código de la métrica del contrato. Que los brazos comparten la entrada se comprueba con una **corrida de neutralidad**: con los parámetros de intervención en sus valores neutros declarados, todos los deltas deben valer 0 en todos los estados. Si falta una variable o la neutralidad falla, `SPEC003-PAREADO`.

### Cifras simuladas

**R09. Contrato C5.** Una cifra con procedencia `simulado` se registra solo si:

- su `valor` es exactamente el que el artefacto de su corrida contiene para su variable, con su estadístico;
- su `escenario` es el de la corrida;
- su `unidad` es la que el manifiesto declara para la variable;
- su `periodo` es el de la jornada (minutos 0 a 59) y su estadístico es `final`, que lee el estado en t = 60 (sección 3). Es el único estadístico que necesita el corte A.

Una discrepancia se rechaza con `C5`. El contrato se aplica a toda propuesta, venga del canal que venga.

**R10. El código ejecutado es el del archivo identificado.** Antes de cada corrida, el ejecutor lee el `.mdl` desde `artefactos/<sha256>`, comprueba que su contenido tiene ese hash y lo traduce de nuevo con PySD en un directorio temporal propio. No reutiliza traducciones previas ni archivos `.py` que existan junto al modelo. Si el contenido no coincide con el hash, `SPEC003-ARTEFACTO`.

**R12. Contexto de plan.** Una corrida puede pedirse con un contexto de plan: la referencia a una `decision` registrada que actúa como plan y el identificador de uno de sus escenarios. El plan identifica su artefacto JSON en el campo estructurado `contenido.artefacto` de la `decision` (esquema 0.2.0; ver SPEC-006, sección 7), guardado en `artefactos/<sha256>` con una lista `escenarios`; el ejecutor no extrae el hash del texto del enunciado. Una `decision` sin ese campo no sirve como plan (`SPEC003-PLAN`). En el artefacto, para este requisito, cada escenario declara al menos `id`, `modelo_ref`, el valor de cada parámetro y, para cada serie de entrada, la fuente, el observable, la jornada y, si la fuente tiene columna `brazo`, el brazo (0.3.1). Otras especificaciones (SPEC-006 R01) pueden añadir campos. Con contexto, el ejecutor:

1. lee el artefacto que indica `contenido.artefacto` y comprueba su hash (`SPEC003-ARTEFACTO` si no coincide);
2. comprueba que el escenario existe y que la corrida pedida es exactamente la que declara: el mismo modelo, los mismos parámetros con los mismos valores, ni más ni menos, y las mismas fuente, observable y jornada para cada serie. Si no, `SPEC003-PLAN` y la corrida no se registra;
3. agrega el plan al `derivado_de` de la corrida y guarda el plan y el identificador de escenario en el artefacto de resultados (R04).

Así, quien lea la corrida puede confiar en que corresponde al escenario que dice, sin volver a compararla con el plan.

**R13. Restricciones de cada cola en la corrida efectiva.** Las sondas de SPEC-002 comprueban un modelo en valores fabricados; una corrida usa otros parámetros y otras series. Por eso, en toda corrida de un modelo que declara colas de servicio (SPEC-002 R01), el ejecutor comprueba sobre la trayectoria realmente ejecutada, con la serie de `aceptados` que recibió la corrida:

- **finitud:** todas las variables del manifiesto son finitas en todos los tiempos;
- **condición inicial:** `pendientes` vale 0 en t = 0;
- **balance:** `pendientes[t+1] = pendientes[t] + aceptados[t] − entregados[t]`, para t = 0 a 59;
- **disponibilidad:** `0 ≤ entregados[t] ≤ pendientes[t] + aceptados[t]`;
- **no negatividad:** `pendientes[t] ≥ 0` en los 61 estados.

La tolerancia es 1e-9, la misma de SPEC-002. Si alguna falla, `SPEC003-COLA` y la corrida no se registra. Los conteos no enteros no son una violación (D13).

**R14. Deltas recalculados con brazos declarados.** La identidad de los brazos se declara antes de ejecutar; no se infiere de cuál cambia, porque un modelo incorrecto que modificara solo el brazo de referencia invertiría la identidad. El artefacto del plan (R12) declara, para cada modelo pareado que usa, sus brazos en un objeto `brazos` indexado por la referencia del modelo: `{"<modelo_ref>": {"referencia": {"pendientes": <id>, "entregados": <id>}, "intervencion": {"pendientes": <id>, "entregados": <id>}}}`, con identificadores del manifiesto. En una corrida con contexto de plan de un modelo pareado (R08), el ejecutor:

1. **verifica la declaración:** cada brazo corresponde exactamente a una de las dos colas declaradas del modelo (SPEC-002 R01), y son colas distintas. Si falta la declaración o no corresponde, `SPEC003-PLAN`;
2. **verifica la referencia:** la trayectoria del brazo de referencia declarado (`pendientes` y `entregados`) en la corrida efectiva es idéntica a la de la corrida de neutralidad, porque no depende de los parámetros de intervención. Si cambia, `SPEC003-PAREADO`;
3. **recalcula** los tres deltas con la orientación declarada, intervención menos referencia: `entregados_total` como la diferencia de las sumas de `entregados` en t = 0 a 59; `pendientes_final` como la diferencia de `pendientes` en t = 60; `pendientes_maximo` como la diferencia de los máximos de `pendientes` en t = 1 a 60 (conteos de cierre);
4. **compara** cada delta recalculado con el valor de su variable de delta en t = 60. Si alguna diferencia supera 1e-9, `SPEC003-DELTA` y la corrida no se registra.

Una corrida de un modelo pareado sin contexto de plan no tiene brazos declarados y no se le aplica R14. Por eso no puede alimentar las envolventes ni las predicciones: SPEC-006 R02 exige contexto de plan.

**R11. Intervalos y estados en los resultados.** El artefacto de resultados guarda los flujos con 60 valores (t = 0 a 59) y las demás variables con 61 valores (t = 0 a 60). No guarda flujos en t = 60, porque no hay operación en ese instante.

## 5. Diagnósticos

| Código | Significado |
| --- | --- |
| `SPEC003-MOTOR` | Motor sin conformidad comprobada para la versión instalada |
| `SPEC003-CONFIGURACION` | Paso, método u horizonte distintos de R02 |
| `SPEC003-MANIFIESTO` | Variable del manifiesto ausente del archivo del modelo |
| `SPEC003-ORIGEN` | Parámetro o entrada sin origen en el expediente, o con un valor que no corresponde a su origen |
| `SPEC003-PARAMETRO` | Parámetro que no es una constante del modelo |
| `SPEC003-ARTEFACTO` | Archivo del modelo cuyo contenido no coincide con su hash |
| `SPEC003-CANAL` | Corrida o cifra simulada registrada fuera del canal del ejecutor |
| `SPEC003-DETERMINISMO` | Dos ejecuciones iguales con resultados distintos |
| `SPEC003-PAREADO` | Modelo pareado incompleto, con entradas distintas por brazo, o cuyo brazo de referencia declarado cambia con los parámetros de intervención |
| `SPEC003-COLA` | Corrida con una salida no finita o en la que una cola viola la condición inicial, el balance, la disponibilidad o la no negatividad |
| `SPEC003-DELTA` | Corrida de un modelo pareado en la que una variable de delta no coincide con el delta recalculado desde los brazos |
| `SPEC003-PLAN` | Corrida con contexto de plan cuyo escenario no existe, que no coincide con lo que el escenario declara, o de un modelo pareado sin brazos declarados o con brazos que no corresponden a sus colas |
| `C5` | Cifra simulada que no coincide con su corrida |

## 6. Criterios de aceptación

Con datos fabricados para desarrollo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| D01 | PySD 3.15.0 | Se inicia el ejecutor | La batería se ejecuta y pasa; el certificado queda en los resultados de cada corrida | R01 |
| D01b | PySD no importable | Se inicia el ejecutor y se pide una corrida | `SPEC003-MOTOR`: una batería no ejecutada no acredita conformidad | R01 |
| D02 | Una batería que falla | Se pide una corrida | `SPEC003-MOTOR` | R01 |
| D03 | Un modelo con paso 0.25 | Se pide una corrida | `SPEC003-CONFIGURACION` | R02 |
| D04 | Un manifiesto con una variable inexistente en el `.mdl` | Se pide una corrida | `SPEC003-MANIFIESTO` | R03 |
| D05 | Un parámetro sin supuesto ni fuente, una constante del modelo sin valor explícito, un valor fuera del intervalo de su supuesto, una serie distinta de la de su fuente, y un nombre que no es constante del modelo | Se pide una corrida | `SPEC003-ORIGEN` en los cuatro primeros, `SPEC003-PARAMETRO` en el último | R05 |
| D06 | Una corrida válida | Se registra | Corrida con autor `motor/pysd`, artefacto de resultados con su hash y orígenes en `derivado_de` | R04, R05, R06 |
| D07 | Una corrida | La función LLM intenta registrar una corrida o una cifra simulada | `SPEC003-CANAL` | R06 |
| D08 | Una corrida registrada | Se repite con lo mismo | Mismo hash de resultados | R07 |
| D09 | Un modelo pareado sin la variable de delta de una métrica, y otro con entradas distintas por brazo | Se pide una corrida | `SPEC003-PAREADO` en ambos | R08 |
| D10 | Una corrida registrada | Se registra una cifra con un valor distinto del artefacto, y otra con el valor correcto | `C5` la primera; la segunda se registra | R09 |
| D11 | Una corrida registrada | Se propone una cifra con el valor correcto pero otro escenario, otra unidad, otro periodo u otro estadístico | `C5` en cada caso | R09 |
| D12 | Un modelo registrado | Se altera su archivo en `artefactos/`; y, por separado, se corren dos modelos de contenido distinto | `SPEC003-ARTEFACTO` en el primero; en el segundo, cada corrida refleja su propio contenido | R10 |
| D13 | Un modelo con capacidad fraccionaria cuyos conteos no son enteros | Se corre | Se registra: SPEC-003 no juzga la conformidad del modelo | Sección 3 |
| D14 | Una corrida registrada | Se leen sus resultados | Flujos con 60 valores y demás variables con 61; el estado en t = 60 es el cierre del minuto 59 calculado con la semántica de referencia | R11 |
| D15 | El modelo, parámetros y entradas de D06, y el hash de resultados que produce la implementación 0.2, fijado en la prueba | Se corre sin contexto de plan con la implementación 0.3 | El artefacto no tiene el campo `plan` y su hash es el fijado | R04, R07, R12 |
| D16 | Un plan registrado y uno de sus escenarios | Se corre dos veces con ese contexto | Mismo hash las dos veces; el plan está en `derivado_de` y el escenario en el artefacto; el hash difiere del de la misma corrida sin contexto | R07, R12 |
| D17 | Un plan registrado con un escenario válido | Se pide con ese identificador una corrida con un parámetro de otro valor, otra con un parámetro de más, otra con otra jornada, otra con otro modelo, otra con un identificador inexistente, otra cuyo plan es una `decision` sin `contenido.artefacto`, y otra de un modelo pareado cuyo plan no declara sus brazos o declara como brazo variables que no son de una cola | `SPEC003-PLAN` en las siete y ninguna se registra; con el artefacto del plan alterado, `SPEC003-ARTEFACTO` | R12 |
| D18 | Un modelo admitido por SPEC-002 que, con un valor de parámetro intermedio que no prueban las sondas, produce un valor no finito, pendientes negativos o un balance roto | Se corre con ese valor | `SPEC003-COLA` y la corrida no se registra; con los valores de las sondas, se registra | R13 |
| D19 | Tres modelos pareados que pasan la corrida de neutralidad, corridos con contexto de plan y brazos declarados: uno cuyo delta de `pendientes_maximo` se calcula con el valor final en lugar del máximo, otro cuyos deltas son referencia menos intervención, y otro correcto | Se corren con una intervención que cambia el brazo intervenido | `SPEC003-DELTA` en los dos primeros; el tercero se registra | R14 |
| D20 | Un modelo pareado en el que el parámetro de intervención modifica solo el brazo declarado como referencia, y otro en el que modifica los dos | Se corren con esa intervención y contexto de plan | `SPEC003-PAREADO` en ambos: la identidad declarada no se invierte | R14 |

## 7. Preguntas abiertas

1. **Tamaño de los resultados.** Guardar todas las variables en cada minuto es pequeño para este corte (60 tiempos). No se prevé compresión.
