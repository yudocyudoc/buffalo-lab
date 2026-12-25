# M6. Decisión y diseño de pruebas

[Serie de metodología](README.md) · [M4. Huellas](M4_HIPOTESIS_Y_HUELLAS.md) · [M5. Modelado](M5_MODELADO_Y_SIMULACION.md) · [Diseño del piloto, sección 6](../06_DISENO_PILOTO.md)

**Propósito.** Con las hipótesis vivas y las predicciones disponibles, decidir qué recomendar, si vale la pena obtener más evidencia y, si se propone una prueba en el local, diseñarla para que pueda contestar.

**Cuándo termina.** Cuando el dueño tiene una recomendación con alcance, alternativas, límites de daño, señales de parada y fecha de revisión; o cuando autorizó o rechazó una observación o prueba con predicciones registradas.

**Ejemplo calculado.** [`tamano_prueba.py`](../../../scripts/tamano_prueba.py) sobre `datos/caso-01` de SDSC en 450abb1. Salida en [`salidas/tamano_prueba.txt`](salidas/tamano_prueba.txt).

**Revisión 2.** Corrige la primera versión tras la revisión de Astra: la recomendación sobre el personal se apoyaba en el resultado del mundo (E06) y no en una predicción del equipo; el cálculo de tamaño usaba pares de semanas consecutivas que compartían mañanas.

**Regla de procedencia.** Una recomendación solo puede apoyarse en evidencia que el equipo tendría con un dueño real: registros, observaciones, modelos propios y pruebas autorizadas. Los resultados del evaluador o del simulador del mundo sirven para auditar la recomendación después, nunca para justificarla.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Estados de cada hipótesis (M4) | Tabla de decisión: alternativa × hipótesis, con la procedencia de cada celda |
| Predicciones del modelo propio por alternativa (M5) | Recomendación con su alcance y su punto de cambio |
| Límites de daño y presupuesto del dueño (M1) | Diseño de observación o prueba con predicciones registradas |

## 2. Paso 1: tabla de decisión

Filas: alternativas, siempre con «seguir igual». Columnas: hipótesis vivas. Cada celda dice de dónde sale.

| Alternativa | Si X2 (competidor) | Si X3 (menos tráfico en la zona) | Procedencia | ¿Viola un límite? |
|---|---|---|---|---|
| Seguir igual | Nivel bajo y estable | Igual | Registros (M3) | No |
| Pasar una barista a caja | Espera total mayor: +0.55 a +4.24 min | Igual; sigue siendo mayor con 20 % menos llegadas | **Modelo propio (M5)**, envolvente ancha | Sí, tiempo total |
| Publicidad | Puede recuperar clientes si se diferencia | Rinde menos: llega a menos gente | Razonamiento; no modelado | Desconocido |
| Observar 2 o 3 mañanas | Mide cobro y preparación | Igual | Diseño | No |
| Investigación documental de la zona | Encuentra la apertura | Encuentra obra o cierre, o nada | Diseño | No |

## 3. Paso 2: aplicar el árbol de decisión

1. **¿X2 y X3 recomiendan la misma acción sobre el personal?** Sí. Las dos actúan sobre esta decisión a través del volumen de llegadas, y el modelo propio da una espera total mayor con la barista en caja en todo el rango explorado de llegadas (M5, sección 7.5). La causa queda abierta y no hace falta resolverla para esta decisión.
2. **¿Con qué fuerza?** El signo es robusto en el modelo. La magnitud no: la envolvente va de medio minuto a más de cuatro. Además, el modelo no se pudo contrastar con observaciones de espera antes de predecir. **Recomendación provisional: conservar la asignación actual mientras se mide la capacidad de cada etapa.**
3. **¿Recomiendan la misma acción sobre la publicidad?** No necesariamente. La distinción entre X2 y X3 sí es decisiva para esta pregunta.
4. **¿Hay una observación que separe y cueste menos que equivocarse?** Sí, la investigación documental de la zona. Se propone primero.
5. Si no resuelve, la publicidad se trata como una apuesta: campaña pequeña, acotada en tiempo y con una métrica definida antes, o esperar.

## 4. Paso 3: valor de la información, sin inventar probabilidades

| Observación | ¿Qué resuelve? | ¿Cambia una decisión? | Costo para el local | Demora | Perturbación |
|---|---|---|---|---|---|
| Investigación documental | X2 frente a X3, si hubo apertura u obra | Sí, la de publicidad | Ninguno | Días | Ninguna |
| Observar 2 o 3 mañanas | Tiempo de cobro, preparación y espera real; contraste de reproducción del modelo | Afina la de personal; reduce la envolvente | Ninguno si observa el equipo | 1 semana | Mínima |
| Conteo de paso peatonal | X2 frente a X3, hacia adelante | Sí | Ninguno | Semanas | Mínima |
| Encuesta a socios inactivos | Motivos, incluido el precio | Sí | Bajo, con consentimiento | Semanas | Puede incomodar |
| Validez de las 257 comandas huérfanas | Si junio fue pérdida real (M2) | Sí, la valoración económica | Ninguno; requiere cortes de caja | Días | Ninguna |

Si hay probabilidades y pérdidas defendibles, se estima el valor esperado de la información. Si no, la comparación es cualitativa y no se fabrican porcentajes.

## 5. Paso 4: diseñar una prueba en el local

Una prueba solo se propone si la decisión depende de algo que los registros, la observación y el modelo no contestan, y si es reversible. Elementos registrados antes de empezar:

| Elemento | Contenido |
|---|---|
| Unidad de asignación | El turno o la franja, no la bebida |
| Comparación | Pares de franjas comparables: mismo día de la semana y horario. Sorteo dentro del par si es viable |
| Métrica principal | Una sola, con un instrumento validado |
| Métricas de daño | Las que fijó el dueño, con umbral de parada |
| Predicción por hipótesis | Envolvente del modelo propio (M5) |
| Tamaño | Calculado con la variación entre días independientes |
| Duración, revisión y vuelta atrás | Fechas, responsable, procedimiento |

### Cálculo de tamaño, corregido

La primera versión calculaba la variación con diferencias entre semanas consecutivas que compartían mañanas: no eran independientes y además arrastraban clima y calendario. Ahora:

- **Compras:** se modela el logaritmo de las compras de 7 a 13 h, lunes a sábado del 4 de enero al 6 de junio (132 días), con día de la semana, festivo, lluvia, temperatura y el cambio de mayo. La desviación estándar residual es 0.103, con autocorrelación baja (0.06 a un día). Dos días distintos se tratan como independientes; la diferencia de un par tiene varianza 2σ².
- **Espera:** los registros no tienen un instrumento válido (M2). Como valor de planificación se usa la variación entre días del modelo propio: espera total media 3.25 min con una desviación de 0.46 min entre días. **Se recalcula con la medición real de la observación de 2 o 3 mañanas.**

Alfa 0.05 bilateral, potencia 0.8:

| Métrica | Efecto mínimo | Pares de franjas |
|---|---|---:|
| Compras de 7 a 13 h | 10 % | ≈ 19 |
| | 15 % | ≈ 9 |
| Espera total | 1 min | ≈ 4 |
| | 30 s | ≈ 14 |
| | 15 s | ≈ 53 |

Consecuencias:

1. **La espera es una métrica viable para una prueba corta**, si se mide con un instrumento propio. Una diferencia de 30 segundos requiere unas 14 parejas, es decir 28 mañanas: casi cinco semanas de lunes a sábado. Una diferencia de un minuto, unas 4 parejas.
2. **Las compras requieren más tiempo y responden con retardo.** En el mundo, la caída de compras con la barista en caja se acumula durante 28 días (M5). Se vigilan como daño y se evalúan en el seguimiento de M7.
3. **Estos tamaños son de planificación.** Dependen de una variación estimada con el modelo y de supuestos de independencia. La observación previa los corrige.

## 6. Paso 5: la recomendación

Forma, en este orden: qué hacer ahora y por qué; bajo qué hipótesis vale y qué la invertiría; qué se descartó; señales de parada y fecha de revisión; qué evidencia la cambiaría.

**Ejemplo con Julia:**

> «Por ahora, no muevas a nadie de la barra. Nuestro modelo de tu local indica que la gente pagaría antes pero recibiría su café después, aunque todavía no sabemos cuánto: entre medio minuto y cuatro minutos más. Para afinarlo, nos gustaría observar dos o tres mañanas sin cambiar nada. Antes de gastar en publicidad, déjanos averiguar qué cambió en la zona alrededor de mayo; nos toma unos días y no te cuesta nada. Si abrió otro café, tiene sentido pensar en una campaña pequeña que destaque lo tuyo, con fecha para evaluarla. Si lo que bajó es la gente que pasa, la publicidad rinde menos. Y para saber cuánto dinero perdiste en junio necesitamos ver los cortes de caja de esas dos semanas. Revisamos contigo en dos semanas.»

**Qué la cambiaría:** que la observación muestre holgura en barra y espera concentrada antes de pagar; que la demanda suba mucho, lo que agrava el efecto; o que las comandas huérfanas resulten no cobradas.

## 7. Errores que esta fase evita

| Error | Control |
|---|---|
| Justificar una recomendación con resultados del mundo o del evaluador | Regla de procedencia |
| Investigar una causa cuya respuesta no cambia la decisión | Paso 1 del árbol |
| Elegir la hipótesis favorita cuando las vivas recomiendan cosas distintas | Tabla de decisión con todas las hipótesis |
| Afirmar que la acción es robusta sin comprobarlo en cada hipótesis | Robustez explícita en el modelo propio |
| Calcular el tamaño con pares que comparten observaciones | Variación entre días independientes |
| Prueba sin potencia o con un instrumento que no mide lo que dice | Cálculo de tamaño y validación contra M2 |
| Probar algo perjudicial solo para confirmar el modelo | Reversibilidad y límites de daño del dueño |
