# SPEC-003 · Corridas locales y cifras simuladas

| Campo | Valor |
| --- | --- |
| Estado | Borrador |
| Versión | 0.1 |
| Depende de | SPEC-001 (registro), SPEC-005 (contrato del mundo y forma de las predicciones) |
| Corte vertical A | Pasos 2, 4 y 5 |
| Principios de arquitectura | 2 (el software garantiza), 4 (integridad computacional distinta de validez empírica) |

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

La batería `tests/test_conformidad_pysd.py` compara PySD con la semántica pública del contrato (`conformidad/pysd/semantica.py`: aceptación, servicio y conteo al cierre; jornada que empieza vacía), usando el modelo pareado de prueba `conformidad/pysd/cola_pareada.mdl` y solo datos fabricados.

| Prueba | Casos | Resultado |
| --- | --- | --- |
| Casos fabricados | 15: sin llegadas, sin saturación, saturado desde el inicio, ráfaga y vaciado, llegada en el último minuto, capacidades iguales, capacidad fraccionaria y 8 aleatorios; ambos brazos | Coincide minuto a minuto en entregados y pendientes, y en los tres agregados y sus deltas |
| Capacidad variable por minuto | Serie de capacidad como parámetro | Coincide |
| Servicio del mismo minuto | Un pedido aceptado en *t* se sirve en *t* | Coincide |
| Determinismo | Dos corridas iguales | Salidas idénticas |

**Verificación de la batería:** si el servicio se formula sin los pedidos aceptados del minuto (`MIN(Capacidad, Pendientes / TIME STEP)`), que es el error habitual al pasar de eventos discretos a dinámica de sistemas, las pruebas fallan desde el minuto 0.

**Condiciones de validez:** la conformidad vale para paso de 1 minuto, integración de Euler, y servicio formulado como `MIN(capacidad, pendientes / TIME STEP + aceptados)`. Fuera de esas condiciones no está comprobada.

**Lo que no prueba:** que algún modelo describa el mundo. La semántica de referencia solo codifica reglas públicas del contrato; no contiene mecanismos, parámetros ni datos reservados.

## 4. Requisitos

### Motor

**R01. Conformidad previa.** El ejecutor no corre ningún modelo si la batería de conformidad no pasó con la versión instalada de PySD. Si la versión instalada no es la fijada, debe volver a pasar la batería antes de la primera corrida y registrar la nueva versión; si falla, no hay corridas hasta diagnosticar la causa (`SPEC003-MOTOR`).

**R02. Condiciones de la corrida.** Toda corrida usa paso de 1 minuto, integración de Euler, tiempo inicial 0 y final 60. El ejecutor rechaza un modelo cuya configuración difiera (`SPEC003-CONFIGURACION`).

### Artefactos

**R03. Modelo identificado por su contenido.** El archivo `.mdl` de un modelo se guarda en el directorio del expediente, en `artefactos/<sha256>`, y su hash es el `artefacto.sha256` del elemento `modelo`. Los nombres del manifiesto de variables deben existir en el archivo; si no, `SPEC003-MANIFIESTO`.

**R04. Resultados reproducibles.** Los resultados de una corrida se guardan como un JSON en `artefactos/<sha256>`, con: hash del modelo, versión del motor, configuración, valor y origen de cada parámetro, cada serie de entrada con su origen, y la salida de cada variable del manifiesto en cada tiempo. Su hash es el `resultados.sha256` de la `corrida`.

### Corridas

**R05. Origen de cada parámetro y entrada.** Cada parámetro y cada serie de entrada debe citar su origen: un `supuesto` (con su valor o con un valor dentro de su intervalo, si está acotado) o una `fuente` con el observable y la jornada usados. Un parámetro sin origen se rechaza con `SPEC003-ORIGEN`. Los orígenes van en el `derivado_de` de la corrida, de modo que sus limitaciones se propagan (SPEC-001 6.2).

**R06. Canal.** Solo el canal del ejecutor (`motor`, id `pysd`) registra corridas y cifras simuladas. Una función LLM puede pedir una corrida, pero no registrarla ni escribir su resultado (`SPEC003-CANAL`).

**R07. Determinismo.** Repetir una corrida con el mismo modelo, parámetros y entradas produce un artefacto de resultados con el mismo hash. Si no, `SPEC003-DETERMINISMO` y la corrida no se registra.

### Modelo pareado

**R08. Estructura del modelo pareado.** Un modelo usado para predicciones de SPEC-005 contiene los dos brazos (referencia e intervención) alimentados con la misma serie de pedidos aceptados, y tres variables de delta, una por métrica del contrato, que en el tiempo final valen intervención menos referencia. Cada variable de delta declara en el manifiesto la correspondencia `representa` con el fenómeno de su métrica. Si falta una, o si los brazos no comparten la entrada, `SPEC003-PAREADO`.

### Cifras simuladas

**R09. Contrato C5.** Una cifra con procedencia `simulado` se registra solo si su valor es exactamente el que el artefacto de su corrida contiene para su variable, en su periodo, con su estadístico. Para las métricas del contrato el estadístico es `final`: el valor de la variable en el tiempo final, que resume los minutos 0 a 59. Una discrepancia se rechaza con `C5`.

## 5. Diagnósticos

| Código | Significado |
| --- | --- |
| `SPEC003-MOTOR` | Motor sin conformidad comprobada para la versión instalada |
| `SPEC003-CONFIGURACION` | Paso, método u horizonte distintos de R02 |
| `SPEC003-MANIFIESTO` | Variable del manifiesto ausente del archivo del modelo |
| `SPEC003-ORIGEN` | Parámetro o entrada sin origen en el expediente |
| `SPEC003-CANAL` | Corrida o cifra simulada registrada fuera del canal del ejecutor |
| `SPEC003-DETERMINISMO` | Dos ejecuciones iguales con resultados distintos |
| `SPEC003-PAREADO` | Modelo pareado incompleto o con entradas distintas por brazo |
| `C5` | Cifra simulada que no coincide con su corrida |

## 6. Criterios de aceptación

Con datos fabricados para desarrollo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| D01 | PySD 3.15.0 | Se ejecuta la batería de conformidad | Pasa | R01 |
| D02 | Una versión de PySD distinta y la batería alterada para fallar | Se pide una corrida | `SPEC003-MOTOR` | R01 |
| D03 | Un modelo con paso 0.25 | Se pide una corrida | `SPEC003-CONFIGURACION` | R02 |
| D04 | Un manifiesto con una variable inexistente en el `.mdl` | Se pide una corrida | `SPEC003-MANIFIESTO` | R03 |
| D05 | Un parámetro sin supuesto ni fuente | Se pide una corrida | `SPEC003-ORIGEN` | R05 |
| D06 | Una corrida válida | Se registra | Corrida con autor `motor/pysd`, artefacto de resultados con su hash y orígenes en `derivado_de` | R04, R05, R06 |
| D07 | Una corrida | La función LLM intenta registrar una corrida o una cifra simulada | `SPEC003-CANAL` | R06 |
| D08 | Una corrida registrada | Se repite con lo mismo | Mismo hash de resultados | R07 |
| D09 | Un modelo pareado sin la variable de delta de una métrica, y otro con entradas distintas por brazo | Se pide una corrida | `SPEC003-PAREADO` en ambos | R08 |
| D10 | Una corrida registrada | Se registra una cifra con un valor distinto del artefacto, y otra con el valor correcto | `C5` la primera; la segunda se registra | R09 |

## 7. Preguntas abiertas

1. **Capacidades fraccionarias.** El contrato cuenta pedidos enteros. Si un modelo usa capacidades fraccionarias, sus salidas pueden no ser enteras. Es una decisión de formulación del modelo, no del motor; SPEC-002 decidirá si la compuerta lo señala.
2. **Tamaño de los resultados.** Guardar todas las variables en cada minuto es pequeño para este corte (60 tiempos). No se prevé compresión.
