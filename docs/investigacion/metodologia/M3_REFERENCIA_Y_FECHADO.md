# M3. Comportamiento de referencia y fechado de cambios

[Serie de metodología](README.md) · [M2. Reconstrucción](M2_RECONSTRUCCION_REGISTROS.md) · [Métodos, sección 2](../02_METODOS_Y_TECNICAS.md)

**Propósito.** Sobre la serie reconstruida en M2, establecer qué excede la variación habitual, cuándo se manifestó, de qué tamaño es y con qué forma, separando lo que los datos identifican de lo que no.

**Cuándo termina.** Cuando cada cambio candidato tiene fecha de manifestación con rango, tamaño con rango y forma declarada como identificada o no identificada; cuando se ha comprobado con al menos una serie independiente; y cuando cada causa candidata con fecha conocida se ha contrastado **con su retardo declarado**.

**Ejemplo calculado.** [`fechado_cambios.py`](../../../scripts/fechado_cambios.py), [`retardo_precio.py`](../../../scripts/retardo_precio.py) y [`socios_activos.py`](../../../scripts/socios_activos.py) sobre `datos/caso-01` de SDSC en 450abb1. Salidas versionadas en [`salidas/`](salidas/). Requieren `pandas`, `statsmodels` y `scipy`. Solo leen `datos/`.

**Revisión 2.** Corrige la primera versión tras la revisión de Astra: las réplicas no repetían todo el procedimiento, el rango de fechas estaba sobreafirmado y la prueba de aro sobre el precio ignoraba el retardo.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Serie reconstruida de M2, con su cobertura | Especificación registrada antes de ajustar |
| Calendario, festivos, clima | Fecha de manifestación, tamaño y forma, con rango |
| Fechas de cambios internos conocidos (M1, pregunta 7) | Qué quedó identificado y qué no |
| Serie independiente (sensor, otra fuente) | Contraste retrospectivo y con la serie independiente |
| | Para cada causa candidata: compatibilidad según su retardo |

## 2. Paso 1: registrar la especificación antes de ajustar

- **Respuesta:** compras diarias reconstruidas (unión de folios de M2).
- **Muestra de selección:** del 4 de enero al 6 de junio. El tramo posterior se reserva.
- **Covariables:** día de la semana, festivo, log(1 + lluvia), temperatura máxima, y los cambios internos conocidos: precios del 19 de abril (capuchino, latte y latte de avena) y plantilla del 8 de marzo.
- **Formas en competencia:** sin cambio; tendencia lineal; escalón; rampas de 7, 14, 28 y 56 días. Cada forma busca su propio inicio del 1 de febrero al 23 de mayo.
- **Regla de elección entre formas:** devianza + 2k, con k = 0 (sin cambio), 1 (tendencia), 2 (escalón: efecto y fecha) y 3 (rampa: efecto, fecha y duración).
- **Incertidumbre:** se repite **el procedimiento completo** (todas las formas, toda la ventana, la misma regla) en réplicas generadas desde varios modelos ajustados, no solo desde el elegido.
- **Serie independiente:** entradas del sensor.

En este ejemplo, la especificación se escribió antes de la primera corrida, pero la revisión 2 añadió la regla de elección y los generadores después de conocer los resultados. Eso se declara.

## 3. Paso 2: ajustar y comparar formas

Unión de folios, 154 días:

| Forma | Devianza | Criterio | Inicio | Cambio |
|---|---:|---:|---|---:|
| Sin cambio | 202.4 | 202.4 | | |
| Tendencia lineal | 192.1 | 194.1 | | |
| **Escalón** | 148.4 | **152.4** | 10 may | −15.4 % |
| Rampa de 7 días | 148.6 | 154.6 | 7 may | −16.0 % |
| Rampa de 14 días | 148.6 | 154.6 | 2 may | −17.1 % |
| Rampa de 28 días | 152.8 | 158.8 | 29 abr | −18.4 % |
| Rampa de 56 días | 158.3 | 164.3 | 30 abr | −28.9 % |

Con el cambio, la dispersión cae de 1.45 a 1.07 y la autocorrelación de residuos es baja (0.09 a un día, 0.05 a siete). La tendencia lineal queda muy atrás. **Hay un cambio de nivel.** Su forma es la pregunta de la sección siguiente.

## 4. Paso 3: incertidumbre del procedimiento completo

Se generan 200 series desde cada uno de tres modelos ajustados a los datos y en cada una se repite todo el procedimiento. Se reporta la forma elegida, la fecha de inicio de esa forma y la **fecha media** del cambio (inicio más la mitad de la duración).

| Si la verdad fuera… | Forma elegida | Inicio, p5–p95 | Fecha media, p5–p95 | Cambio, p5–p95 |
|---|---|---|---|---|
| Escalón el 10 may | Escalón 96 % | 7–12 may | 8–12 may | −18.7 a −12.4 % |
| Rampa de 14 días desde el 2 may | Escalón 47.5 %, rampa 14 25 %, rampa 28 19.5 % | 20 abr–12 may | 3–13 may | −23.9 a −13.1 % |
| Rampa de 56 días desde el 30 abr | Rampa 56 46 %, escalón 31 %, rampa 28 18.5 % | 10 abr–19 may | 4–31 may | −36.6 a −11.3 % |

Lectura:

1. **Que el procedimiento elija el escalón en los datos reales es evidencia débil a favor del escalón.** Ese resultado aparece el 96 % de las veces si la verdad es un escalón, pero también el 47.5 % si es una rampa de dos semanas y el 31 % si es una de ocho.
2. **La forma no está identificada.** No se puede afirmar si el cambio fue abrupto o se extendió varias semanas.
3. **La fecha que mejor se sostiene es la fecha media, no el inicio:** entre principios y finales de mayo según la forma verdadera. El inicio podría estar desde mediados de abril.
4. **El tamaño depende de la forma:** de alrededor de −12 % a más de −30 %.

**Límite.** Las réplicas suponen un proceso de Poisson con las covariables del modelo. Si hay estructura omitida, la incertidumbre real es mayor. Una alternativa complementaria es remuestrear bloques semanales de residuos.

## 5. Paso 4: serie independiente

Con el sensor, la misma especificación elige el escalón el 10 de mayo (−16.8 %), con la rampa de 14 días prácticamente empatada (criterio 143.1 frente a 143.5). El sensor no comparte folio con caja ni comandas. **El cambio de mayo no es un artefacto de registro.**

## 6. Paso 5: contraste retrospectivo

Con el escalón ajustado hasta el 6 de junio y el clima observado después, el modelo espera 2,156 compras del 7 al 20 de junio. La unión reconstruida tiene 2,154 y el POS 1,897. Es un contraste de coherencia, no un pronóstico: usa lluvia que ya ocurrió.

## 7. Paso 6: causas candidatas con fecha conocida y su retardo

**Regla corregida.** Una causa con fecha conocida no se descarta por no coincidir con la fecha del cambio. Se declara para cada una:

| Elemento | Pregunta |
|---|---|
| Fecha del evento | ¿Cuándo ocurrió? |
| Fecha de exposición | ¿Cuándo empezaron a notarlo los clientes? |
| Retardo esperado | ¿Cuánto tarda en cambiar la conducta? ¿Es un retraso puro o distribuido? |
| Forma de propagación | ¿Escalón tras el retraso, rampa, decaimiento exponencial? |
| Fecha de manifestación | ¿Cuándo debería verse en los registros agregados? |
| Persistencia | ¿Se revierte sola? |

La prueba de aro solo es válida con esa especificación. «El precio no puede explicar un cambio que **empezó antes** del 19 de abril» sí es una prueba de aro. «El precio no explica un cambio que se manifestó tres semanas después» no lo es, porque un retardo de tres semanas es plausible en la decisión de volver.

### El precio del 19 de abril, contrastado con retardo

Tres familias de modelos sobre la unión de folios:

| Modelo | Devianza | Efecto del precio | Escalón de mayo |
|---|---:|---|---|
| A. Precio inmediato + escalón de mayo | 148.4 | −1.5 % [−5.2, +2.4] | −15.4 % |
| B. Solo precio, con rampa de 7 a 56 días desde el 19 abr | 161.1 a 200.2 | −10 % a −23 % | |
| C. Precio con rampa de 7 a 56 días + escalón de mayo | 148.5 a 148.9 | de −0.3 % [−4.5, +4.1] a −3.3 % [−12.8, +7.4] | −14 % a −16 % |

Lectura:

1. **Un retardo distribuido (rampa) desde el 19 de abril, por sí solo, ajusta mucho peor** que un cambio en mayo: al menos 13 puntos de devianza más. Como explicación única con propagación gradual, el precio es **incompatible** con la serie observada.
2. **Un retraso puro de unas tres semanas seguido de un escalón es indistinguible** de «algo ocurrió alrededor del 10 de mayo»: produce la misma serie. Los datos agregados no pueden separarlos. Lo que lo hace menos plausible es el mecanismo: un retraso idéntico para todos los clientes es raro en decisiones de visita, que suelen repartirse en el tiempo. Eso es un argumento, no una medición.
3. **Como contribución, el precio sigue siendo compatible:** con retardos largos, su intervalo llega a −15 % (rampa de 56 días: −3.0 % [−15.0, +10.6]).

**Clientes frecuentes.** Si el precio actúa por la intención de regreso, debería notarse en los socios. En los tickets con socio, el mejor escalón está el 19 de mayo (−15.6 %). Un precio con retardo por sí solo ajusta algo peor que el escalón (devianza 110 a 115 frente a 107), con un efecto del precio de −11 % a −23 %. Con unos 30 tickets de socio por día, la serie es demasiado ruidosa para discriminar. **Estado: no evaluable con esta fuente.**

**Advertencia técnica.** Cuando la búsqueda prueba un inicio exactamente en el 19 de abril o el 8 de marzo, el regresor del cambio es idéntico a la covariable y el modelo no puede separarlos. El script excluye esas fechas. Es el caso general de indistinguibilidad: **dos eventos con la misma fecha de manifestación y la misma forma dejan la misma huella en una serie agregada.**

## 8. Paso 7: clientes frecuentes y ventana de actividad

**Antecedente E04, reproducido.** Socio activo a una fecha: al menos una compra identificada en los 28 días anteriores.

| Corte | Observados | Folios sin POS en la ventana | Intervalo condicional |
|---|---:|---:|---:|
| 9 de mayo | 229 | 11 | 229–240 |
| 6 de junio | 195 | 13 | 195–208 |
| 4 de julio | 181 | 258 | 181–439 |

Los flujos dependen de la definición. Comparando solo los cortes, entre el 9 de mayo y el 6 de junio entraron 68 socios y salieron 102. El documento 3 reporta 84 y 118, que incluyen a quienes salieron y volvieron dentro del periodo. La diferencia neta es la misma, −34.

**Control de identificación.** La proporción de tickets con socio se mantiene entre 16.4 % y 17.2 % de enero a junio. Una caída de socios activos no se explica por menos identificación.

## 9. Lo que se entrega al dueño de esta fase

> «La caída que notaste en junio fue en buena parte un problema de la caja. Pero hay otra caída real durante mayo: la vemos en tus registros y en el contador de la puerta, en el orden de 15 % a 20 % menos compras por día de lo esperable para la temporada y el clima. No sabemos si fue de golpe o en varias semanas, ni si empezó a mediados de abril o en mayo. La subida de precios de abril no basta para explicarla sola, salvo que la gente hubiera reaccionado toda a la vez tres semanas después, lo que es poco probable; pero pudo contribuir. Lo siguiente es buscar qué más cambió.»

## 10. Errores que esta fase evita

| Error | Control |
|---|---|
| Comparar meses con distinto número de días o fines de semana | Modelo diario con día de la semana |
| Fijar el inicio de todas las formas en la fecha del escalón | Cada forma busca su inicio |
| Reportar la fecha elegida sin la incertidumbre de selección | Réplicas del procedimiento completo |
| Generar réplicas solo desde el modelo elegido | Varios generadores plausibles |
| Reportar la fecha de una forma cuando ganó otra | Fecha de la forma elegida en cada réplica |
| Declarar una forma porque ganó por poco | Frecuencia con que gana bajo cada verdad |
| Descartar una causa por no coincidir en fecha sin declarar su retardo | Ficha temporal de cada causa |
| Tomar un cambio de registro por un cambio de actividad | Serie independiente |
