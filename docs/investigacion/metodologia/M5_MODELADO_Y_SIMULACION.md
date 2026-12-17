# M5. Modelado y simulación

[Serie de metodología](README.md) · [M4. Huellas](M4_HIPOTESIS_Y_HUELLAS.md) · [Métodos, secciones 3 y 5](../02_METODOS_Y_TECNICAS.md) · [SPEC-002](../../specs/SPEC-002-compuerta-de-modelos.md) · [SPEC-006](../../specs/SPEC-006-discriminabilidad.md)

**Propósito.** Construir el modelo más simple que permita contestar una pregunta de decisión o separar hipótesis, comprobar que reproduce lo observado y usarlo para predecir qué pasaría con cada alternativa, con rangos que reflejen lo que no sabemos.

**Cuándo se usa.** Solo cuando la pregunta exige proyectar, comparar acciones que no se han probado o explicar una trayectoria. Si un balance o una tabla contestan, no se modela.

**Estado del ejemplo.** Sin ejemplo calculado todavía. La sección 7 explica por qué las cifras E06 del documento 3 no sirven como ejemplo de esta fase y qué habría que hacer.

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

## 7. Observación crítica sobre el caso de Julia: modelo del investigador frente a mundo

Las cifras E06 del documento 3 (2.93 frente a 4.56 minutos al pasar una barista a caja) se obtuvieron corriendo **el simulador de SDSC**, es decir, el propio mundo sintético. En una cafetería real eso equivale a hacer el cambio en el local y medirlo: es un **experimento en el mundo**, no una predicción de un modelo.

El documento 5 lo presenta como «pudimos probar el cambio en una simulación antes de tocar un turno real». Con un dueño real, el equipo no tendrá el simulador del mundo. Tendrá solo su propio modelo, construido con los registros, y ese modelo puede equivocarse.

Para que el ejemplo sea fiel a lo que el piloto puede ofrecer, el orden correcto es:

1. El equipo construye su modelo de colas desde `datos/` (comandas, turnos, POS), sin leer el simulador.
2. Predice el efecto de pasar una barista a caja, con su envolvente, y **registra la predicción**.
3. Solo entonces se corre el experimento en SDSC (equivalente a la prueba en campo).
4. Se compara: ¿cayó el resultado dentro de la envolvente? Si no, se revisa el modelo (M7).

Esa comparación es la que mide si el piloto puede prometer «lo probamos antes de tocar tu turno». Mientras no se haga, el documento 5 debería decir que el resultado proviene del mundo simulado y no de un modelo del equipo.

## 8. Lo que se entrega al dueño de esta fase

> «Armamos un modelo de cómo fluye el trabajo en tu local con tus propios registros. Antes de usarlo, comprobamos que reproduce semanas que no usamos para construirlo. Según el modelo, pasar a una barista a caja haría que paguen antes pero reciban su bebida después, entre X y Y minutos más en total, según supuestos que todavía no podemos medir. Si quieres más certeza, la forma de obtenerla es una prueba corta y reversible.»

## 9. Errores que esta fase evita

| Error | Control |
|---|---|
| Modelar cuando un balance basta | Justificar la representación por la pregunta |
| Usar la simulación del mundo como si fuera el modelo del equipo | Separar modelo del investigador y experimento en el mundo |
| Calibrar cada día por separado | Un solo conjunto de parámetros para todos los periodos |
| Presentar una envolvente como intervalo de confianza | Declarar que depende de los escenarios explorados |
| Imponer las ventas observadas como entrada cuando la demanda depende de la espera | Declarar qué variables son exógenas |
| Optimizar una métrica parcial | Tiempo total y daños fuera del indicador principal |
