# M5. Modelado y simulación

[Serie de metodología](README.md) · [M4. Huellas](M4_HIPOTESIS_Y_HUELLAS.md) · [Métodos, secciones 3 y 5](../02_METODOS_Y_TECNICAS.md) · [SPEC-002](../../specs/SPEC-002-compuerta-de-modelos.md) · [SPEC-006](../../specs/SPEC-006-discriminabilidad.md)

**Propósito.** Construir el modelo más simple que permita contestar una pregunta de decisión o separar hipótesis, comprobar que reproduce lo observado y usarlo para predecir qué pasaría con cada alternativa, con rangos que reflejen lo que no sabemos.

**Cuándo se usa.** Solo cuando la pregunta exige proyectar, comparar acciones que no se han probado o explicar una trayectoria. Si un balance o una tabla contestan, no se modela.

**Ejemplo calculado (revisión 2).** [`modelo_colas.py`](../../../scripts/modelo_colas.py) construye el modelo del investigador solo con `datos/`. Su predicción quedó registrada en el commit `2351691` antes de correr el experimento en el mundo con [`experimento_mundo.py`](../../../scripts/experimento_mundo.py). Salidas en [`salidas/`](salidas/). La sección 7 presenta el contraste.

**Contaminación declarada.** Este ejemplo no es ciego. Quien construyó el modelo ya conocía las cifras E06 (2.93 y 4.56 minutos) y había leído partes del generador de SDSC sobre registros y sensor, aunque no su modelo de colas. El ejemplo demuestra el procedimiento, no la capacidad predictiva de Buffalo. Para eso hace falta un segundo mundo cuya verdad el investigador no lea (documento 6, sección 9).

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Pregunta de decisión (M1) e hipótesis vivas (M4) | Un modelo por hipótesis, con unidades, frontera y supuestos acotados |
| Datos reconstruidos (M2) con sellos de tiempo | Contraste de reproducción con datos reservados |
| Capacidades del local: puestos, máquinas, horarios | Predicción por alternativa, con envolvente por hipótesis |
| | Lista de supuestos de los que depende la recomendación |

## 2. Paso 1: elegir la representación

| Pregunta | Representación inicial | Ejemplo en la cafetería |
|---|---|---|
| ¿Dónde se acumula el trabajo y qué pasa al mover a alguien? | Eventos discretos: llegadas, colas, recursos con horario | Caja y barra con sus personas, estaciones de espresso |
| ¿Cómo responde la demanda a la experiencia a lo largo de semanas? | Dinámica de sistemas: stocks de clientes, memoria, retardos | Clientes habituales, ocasionales, frecuencia de visita |
| ¿Ambas cosas? | Acoplar: la operación diaria alimenta la memoria que cambia las llegadas | Espera de hoy que reduce visitas dentro de tres semanas |

Se empieza por la más simple que contesta. Se amplía solo si un contraste lo exige.

## 3. Paso 2: escribir el modelo con unidades y frontera

Para cada stock: unidad, qué lo aumenta, qué lo reduce, valor inicial y de dónde sale. Para cada parámetro: valor o rango, y su procedencia (medido, estimado de datos, supuesto acotado, supuesto sin base). Comprobaciones mínimas antes de correr:

- Coherencia de unidades: no sumar bebidas con pedidos ni personas con tickets.
- Condiciones extremas: sin llegadas, la fila se vacía; sin personal en barra, no hay entregas.
- Balance: pendientes finales = iniciales + entradas − salidas, en cada corrida.

## 4. Paso 3: estimar parámetros desde los registros

En la cafetería, los sellos de tiempo dan buena parte de los parámetros:

| Parámetro | Fuente | Cuidado |
|---|---|---|
| Llegadas por franja y día | Unión de folios (M2), corregida por el sensor si hay abandono | Las compras no son llegadas: faltan quienes se fueron |
| Tiempo de preparación por bebida | Comandas: emisión a cierre | El cierre de pantalla puede no ser la entrega; incluye espera en cola de barra |
| Tiempo de cobro | POS con minuto, insuficiente | Necesita observación o un sello con segundos |
| Personal por puesto y hora | Turnos | Turnos programados frente a presencia real |
| Abandono | Sensor menos compras, si el sensor está calibrado | Sin calibración, es un supuesto acotado |

Lo que no se puede estimar se declara como supuesto acotado con mínimo y máximo, y entra así al plan de exploración (SPEC-006 R01).

## 5. Paso 4: contraste de reproducción

Un modelo reproduce si, con **un mismo** conjunto de parámetros, reproduce todos los periodos de contraste dentro de la tolerancia declarada. Ajustar cada día con parámetros distintos no cuenta (SPEC-006 R04).

- Se reserva un tramo que no se usó para estimar.
- Se compara con una referencia sencilla: repetir el día equivalente de la semana anterior. Si el modelo no mejora esa referencia, no se usa para predecir.
- Reproducir no es identificar. Varias hipótesis pueden reproducir lo mismo (compatibilidad observacional). Eso se declara.

## 6. Paso 5: predecir por alternativa e hipótesis

Para cada alternativa, incluida seguir igual, y para cada hipótesis viva, se corre el plan completo de escenarios: producto cartesiano de los valores de cada supuesto acotado, perfiles de llegada observados y semillas emparejadas. El resultado es una **envolvente**: el rango del efecto sobre los escenarios explorados. No es un intervalo de confianza.

Métricas mínimas para una decisión de personal en cafetería: tiempo hasta pagar, tiempo de pago a entrega, tiempo total, pendientes en barra, abandono, compras. **El tiempo total manda sobre los tiempos parciales**, porque una medida puede mejorar la fila visible y empeorar la entrega.

## 7. Ejemplo: modelo del investigador frente a experimento en el mundo

### 7.1 Por qué hacía falta

Las cifras E06 del documento 3 salieron del simulador de SDSC, es decir, del propio mundo. Con un dueño real eso equivale a hacer el cambio en el local y medirlo: es un **experimento en el mundo**, no una predicción. El documento 5 lo presentaba como «pudimos probar el cambio en una simulación antes de tocar un turno real». Para que esa frase sea cierta, el equipo tiene que predecir con su propio modelo y la predicción tiene que sobrevivir al experimento.

### 7.2 Modelo del investigador

Colas FIFO de caja y barra, de 7:00 a 14:00, lunes a sábado. Parámetros estimados de los registros:

| Parámetro | Estimación | Fuente y cuidado |
|---|---|---|
| Llegadas | Perfil por bloques de 5 min del sensor, 21 jun–4 jul; 86.5 entradas de 7 a 13 h por día | Las compras de esa franja (89.9 por día) superan las entradas. El sensor pierde al menos 4 %: escala acotada entre 1.04 y 1.12 |
| Cobro | Intervalos entre emisiones consecutivas de un cajero con 2 o más en fila según el sensor; mediana 56 s (n = 374) | El sensor de fila tiene lecturas falsas: puede incluir tiempo ocioso |
| Preparación | Intervalo entre cierres consecutivos de un barista cuando el lote tiene una sola bebida que ya esperaba; mediana 79 s (n = 480), de 45 s (té) a 113 s (latte de avena) | Evita los cierres en lote de M2. Escala acotada entre 0.85 y 1.15 |
| Ritmo de una barista en caja | Sin datos | Acotado entre 1.0 y 1.3 veces el de un cajero |
| Bebidas por ticket | 86.4 % una, 13.6 % dos | Comandas |

Supuestos fijos: un barista prepara una bebida a la vez, nadie abandona, y **la demanda es exógena**. El modelo no predice compras futuras.

### 7.3 Predicción registrada antes del experimento

Envolvente sobre 12 escenarios (2 × 3 × 2) con 30 semillas emparejadas cada uno, llegadas de 7 a 13 h:

| Métrica, minutos | Habitual | Barista a caja |
|---|---|---|
| Hasta pagar | 1.59 a 1.73 | 1.12 a 1.24 |
| Pago a entrega | 1.29 a 1.84 | 2.28 a 6.53 |
| Total | 2.93 a 3.51 | 3.48 a 7.76 |
| **Diferencia en total** | | **+0.55 a +4.24** |

### 7.4 Resultado del experimento en el mundo

Cinco semillas emparejadas de SDSC, del 5 de julio al 1 de agosto. Reproduce exactamente E06:

| Métrica, minutos | Habitual | Barista a caja | ¿Dentro de la envolvente? |
|---|---:|---:|---|
| Hasta pagar | 1.17 | 0.94 | **No**: el modelo sobreestima en unos 0.2 a 0.5 min |
| Pago a entrega | 1.76 | 3.62 | Sí |
| Total | 2.93 | 4.56 | Sí, la habitual en el borde inferior |
| Diferencia en total | | +1.63 (de +1.36 a +2.01 por semilla) | Sí |
| Compras en 28 días | 3,838 | 3,474 (−9.5 %) | **No predicho**: el modelo supone demanda exógena |

### 7.5 Qué se aprende

1. **La dirección y el orden de magnitud se predijeron sin usar el mundo.** Pasar una barista a caja acorta el cobro y alarga la espera total. Esa parte de la recomendación ya no descansa en E06.
2. **La envolvente es demasiado ancha para decidir magnitudes:** de +0.55 a +4.24 minutos. Lo que más la abre es la escala de llegadas y la de preparación. Medir esos dos parámetros en el local reduciría la incertidumbre más que cualquier otra cosa.
3. **El tiempo de cobro está sesgado hacia arriba.** La explicación más probable es que el sensor marque fila cuando no la hay, de modo que los intervalos incluyen tiempo ocioso. Es un error de medición que el modelo heredó. Se corrige midiendo el cobro directamente.
4. **El supuesto de demanda exógena falla en 28 días:** en el mundo, las compras caen 9.5 % con la barista en caja. Para preguntas de más de unos días, el modelo de colas debe acoplarse a un modelo de regreso de clientes.
5. **Faltó el contraste de reproducción del paso 4.** Los registros no tienen un observable válido de espera con el que comparar el modelo antes de predecir: el cierre de comandas no mide entrega y el sensor de fila es ruidoso. El modelo se usó sin esa comprobación, y por eso el sesgo del cobro solo apareció al comparar con el mundo. En un local real, la observación de dos o tres mañanas cumple esa función.
6. **Robustez frente a las causas de mayo.** Competidor y menos tráfico en la zona actúan sobre esta decisión solo a través del volumen de llegadas. Con las llegadas 20 % por debajo del nivel actual, el modelo sigue dando una espera total mayor con la barista en caja: +0.62 minutos de media, con días entre −0.57 y +2.35. Con 20 % más, +1.99. La recomendación sobre el personal no depende de cuál de las dos causas sea cierta, mientras la demanda se mantenga en ese rango.

## 8. Lo que se entrega al dueño de esta fase

> «Armamos un modelo de cómo fluye el trabajo en tu local con tus propios registros. Según ese modelo, pasar a una barista a caja haría que la gente pague entre 20 y 35 segundos antes pero reciba su bebida después: en total, entre medio minuto y cuatro minutos más, según cuánto tarde realmente cada bebida, que tus registros no miden bien. Por eso, por ahora, te recomendamos no moverla. Si quieres más precisión, lo siguiente es observar dos o tres mañanas para medir cobro y preparación; no hace falta cambiar nada en tu operación.»

## 9. Errores que esta fase evita

| Error | Control |
|---|---|
| Modelar cuando un balance basta | Justificar la representación por la pregunta |
| Usar la simulación del mundo como si fuera el modelo del equipo | Separar modelo del investigador y experimento en el mundo |
| Calibrar cada día por separado | Un solo conjunto de parámetros para todos los periodos |
| Presentar una envolvente como intervalo de confianza | Declarar que depende de los escenarios explorados |
| Imponer las ventas observadas como entrada cuando la demanda depende de la espera | Declarar qué variables son exógenas |
| Optimizar una métrica parcial | Tiempo total y daños fuera del indicador principal |
