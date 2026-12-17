# M6. Decisión y diseño de pruebas

[Serie de metodología](README.md) · [M4. Huellas](M4_HIPOTESIS_Y_HUELLAS.md) · [M5. Modelado](M5_MODELADO_Y_SIMULACION.md) · [Diseño del piloto, sección 6](../06_DISENO_PILOTO.md)

**Propósito.** Con las hipótesis vivas y las predicciones disponibles, decidir qué recomendar, si vale la pena obtener más evidencia y, si se propone una prueba en el local, diseñarla para que pueda contestar.

**Cuándo termina.** Cuando el dueño tiene una recomendación con alcance, alternativas, límites de daño, señales de parada y fecha de revisión; o cuando autorizó o rechazó una prueba con predicciones registradas.

**Ejemplo calculado.** [`scripts/tamano_prueba.py`](../../../scripts/tamano_prueba.py) sobre `datos/caso-01` de SDSC en 450abb1.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Estado de cada hipótesis (M4) y pares indistinguibles | Tabla de decisión: alternativa × hipótesis |
| Predicciones por alternativa e hipótesis (M5), si las hay | Recomendación con su alcance y su punto de cambio |
| Límites de daño y presupuesto del dueño (M1) | Diseño de prueba con predicciones registradas, si se propone |

## 2. Paso 1: tabla de decisión

Filas: alternativas, siempre con «seguir igual». Columnas: hipótesis vivas. Celdas: resultado esperado y si viola algún límite de daño.

Ejemplo con Julia, con los estados de M4:

| Alternativa | Si X2 (competidor) | Si X3 (menos tráfico en la zona) | ¿Viola un límite? |
|---|---|---|---|
| Seguir igual | Nivel de compras bajo y estable | Igual | No |
| Pasar una barista a caja | Espera total mayor (experimento E06 en el mundo) | Igual | Sí: tiempo total |
| Publicidad | Puede recuperar clientes si se diferencia del competidor | Llega a menos gente; efecto menor | Desconocido; no se simuló |
| Investigación documental de la zona | Encuentra la apertura | Encuentra la obra o el cierre, o nada | No; cuesta trabajo del equipo |

## 3. Paso 2: aplicar el árbol de decisión

El árbol del documento 6, sección 6, aplicado a este caso:

1. **¿X2 y X3 recomiendan la misma acción sobre el personal?** Sí: en ambas, pasar una barista a caja empeora la espera total sin atacar la causa. Decisión: no mover personal. La causa queda abierta y no hace falta resolverla para esta decisión.
2. **¿Recomiendan la misma acción sobre la publicidad?** No necesariamente. Con un competidor, una campaña que diferencie puede tener sentido; con menos tráfico, rinde menos. **La distinción sí es decisiva para la publicidad.**
3. **¿Hay una observación que separe y cueste menos que equivocarse?** Sí: la investigación documental de la zona (M4, sección 5). Se propone primero.
4. Si la investigación documental no resuelve, la publicidad se trata como una apuesta y se aplica la decisión robusta: una campaña pequeña, acotada en tiempo y con una métrica definida antes, o esperar.

## 4. Paso 3: valor de la información, sin inventar probabilidades

Cuando hay probabilidades y pérdidas defendibles, se estima cuánto bajaría la pérdida esperada si se conociera la respuesta y se compara con el costo de averiguarla. En un piloto con un negocio pequeño casi nunca las hay. Entonces la comparación es cualitativa y se hace en una tabla:

| Observación | ¿Separa las hipótesis? | ¿Cambia una decisión? | Costo para el local | Demora | Perturbación |
|---|---|---|---|---|---|
| Investigación documental | Probablemente, si hubo apertura u obra | Sí, la de publicidad | Ninguno | Días | Ninguna |
| Conteo de paso peatonal | Solo hacia adelante | Sí | Ninguno si lo hace el equipo | Semanas | Mínima |
| Encuesta a socios inactivos | Sí, si responden | Sí | Bajo, con consentimiento | Semanas | Puede incomodar |

No se fabrican porcentajes. Si el equipo pone un número, dice de dónde sale.

## 5. Paso 4: diseñar una prueba en el local

Una prueba solo se propone si la decisión depende de algo que los registros y el modelo no pueden contestar, y si es reversible. Elementos obligatorios, registrados antes de empezar:

| Elemento | Contenido |
|---|---|
| Unidad de asignación | El turno o la franja, no la bebida. Muchas bebidas de un turno no son observaciones independientes |
| Comparación | Pares de franjas comparables: mismo día de la semana y horario. Sorteo dentro del par si es viable |
| Métrica principal | Una sola, definida con su instrumento |
| Métricas de daño | Las que el dueño fijó en M1, con su umbral de parada |
| Predicción por hipótesis | Qué resultado espera cada hipótesis viva, con su rango (M5) |
| Tamaño | Calculado con la variación entre pares, el efecto mínimo que importa y el riesgo aceptado |
| Duración y revisión | Fechas, y quién revisa los daños durante la prueba |
| Vuelta atrás | Cómo y cuándo se revierte |

### Cálculo de tamaño con los datos de SDSC

Franja de 7 a 13 h, de lunes a sábado, del 10 de mayo al 6 de junio. Pares: mismo día de la semana en semanas consecutivas. Alfa 0.05 bilateral, potencia 0.8.

| Métrica | Variación entre pares | Efecto que se quiere detectar | Pares necesarios |
|---|---|---|---|
| Compras de la franja | DE de la diferencia en logaritmo: 0.269 | 10 % | ≈ 63 |
| | | 15 % | ≈ 30 |
| Emisión a cierre de comanda | DE de la diferencia: 2.85 min | 1 minuto | ≈ 64 |
| | | 30 segundos | ≈ 255 |

Consecuencias para el diseño:

1. **Las compras no sirven como métrica principal de una prueba corta.** Sesenta pares de mañanas son más de cinco meses de lunes a sábado. Las compras se vigilan como daño, no como resultado.
2. **El sello de cierre de comandas no sirve como medida de espera.** En M2 se detectó que los baristas cierran comandas en lote (70.5 % de los cierres comparten segundo y barista), y además varía mucho entre días. La prueba necesita su propio instrumento: observación directa de una muestra de pedidos, o un registro de entrega con sello real.
3. **Una o dos semanas de prueba, como sugiere el documento 3, solo bastan para efectos grandes** sobre una métrica bien medida. El cálculo debe rehacerse con la variación del instrumento real antes de proponer la prueba al dueño.

Supuestos del cálculo: aproximación normal, pares independientes, y variación de un periodo de cuatro semanas con solo 18 pares disponibles. La estimación de la variación es en sí misma incierta.

## 6. Paso 5: la recomendación

Forma de la recomendación, en este orden:

1. Qué hacer ahora y por qué, en una frase.
2. Bajo qué hipótesis vale y cuál la invertiría: el punto de cambio.
3. Qué se descartó y por qué.
4. Señales de parada y fecha de revisión.
5. Qué evidencia, si aparece, cambiaría la recomendación.

**Ejemplo con Julia:**

> «Por ahora, no muevas a nadie de la barra: en lo que pudimos comprobar, la gente pagaría antes pero recibiría su café después. Antes de gastar en publicidad, déjanos averiguar qué cambió en la zona alrededor del 10 de mayo; nos toma unos días y no te cuesta nada. Si resulta que abrió otro café, tiene sentido pensar en una campaña pequeña que destaque lo tuyo, con una fecha para evaluarla. Si lo que bajó es la gente que pasa por la calle, la publicidad rinde menos y conviene pensar en otra cosa. Revisamos contigo en dos semanas.»

## 7. Errores que esta fase evita

| Error | Control |
|---|---|
| Investigar una causa cuya respuesta no cambia la decisión | Paso 1 del árbol |
| Elegir la hipótesis favorita cuando las vivas recomiendan cosas distintas | Tabla de decisión con todas las hipótesis |
| Prueba sin potencia para la métrica elegida | Cálculo de tamaño con la variación real |
| Medir con un instrumento que no mide lo que dice | Validar la métrica contra M2 |
| Contar bebidas como observaciones independientes | Unidad de asignación: turno o franja |
| Probar algo perjudicial solo para confirmar el modelo | Reversibilidad y límites de daño del dueño |
