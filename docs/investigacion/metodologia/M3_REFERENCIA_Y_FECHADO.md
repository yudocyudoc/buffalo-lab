# M3. Comportamiento de referencia y fechado de cambios

[Serie de metodología](README.md) · [M2. Reconstrucción](M2_RECONSTRUCCION_REGISTROS.md) · [Métodos, sección 2](../02_METODOS_Y_TECNICAS.md)

**Propósito.** Sobre la serie reconstruida en M2, establecer qué excede la variación habitual, cuándo empezó, de qué tamaño es y con qué forma, separando lo que los datos identifican de lo que no.

**Cuándo termina.** Cuando cada cambio candidato tiene fecha con rango, tamaño con rango y forma declarada como identificada o no identificada, y se ha comprobado con al menos una serie independiente.

**Ejemplo calculado.** [`scripts/fechado_cambios.py`](../../../scripts/fechado_cambios.py) y [`scripts/socios_activos.py`](../../../scripts/socios_activos.py) sobre `datos/caso-01` de SDSC en 450abb1. Requieren `pandas` y `statsmodels`. Solo leen `datos/`.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Serie reconstruida de M2, con su cobertura | Especificación registrada antes de ajustar |
| Calendario, festivos, clima | Fecha, tamaño y forma de cada cambio, con rango |
| Fechas de cambios internos conocidos (M1, pregunta 7) | Qué quedó identificado y qué no |
| Serie independiente (sensor, otra fuente) | Contraste retrospectivo y con la serie independiente |

## 2. Paso 1: registrar la especificación antes de ajustar

Se escribe y se fecha antes de ver resultados:

- **Respuesta:** compras diarias reconstruidas (unión de folios de M2). No el POS, que tiene la falla de junio.
- **Muestra de selección:** del 4 de enero al 6 de junio. El tramo posterior se reserva para contraste.
- **Covariables:** día de la semana, festivo, log(1 + lluvia), temperatura máxima, y los cambios internos conocidos con su fecha: precios del 19 de abril (capuchino, latte y latte de avena) y plantilla del 8 de marzo.
- **Formas en competencia:** sin cambio; tendencia lineal; escalón; rampas de 7, 14, 28 y 56 días. **Cada forma busca su propio inicio**, del 1 de febrero al 23 de mayo, con al menos dos semanas a cada lado.
- **Modelo:** regresión de Poisson con enlace logarítmico, con revisión de dispersión y autocorrelación.
- **Serie independiente:** entradas del sensor, que no comparte folio con caja ni comandas.

**Por qué importa registrarla antes.** Con una muestra y muchas formas posibles, siempre aparece alguna que ajusta. Registrar antes limita esa libertad y permite que otro analista repita exactamente lo mismo.

## 3. Paso 2: ajustar y comparar formas

Resultados sobre la unión de folios, 154 días:

| Forma | Devianza | Inicio elegido | Cambio | Dispersión |
|---|---:|---|---:|---:|
| Sin cambio | 202.4 | | | 1.45 |
| Tendencia lineal | 192.1 | | | 1.38 |
| **Escalón** | **148.4** | 10 de mayo | −15.4 % | 1.07 |
| Rampa de 7 días | 148.6 | 7 de mayo | −16.0 % | 1.07 |
| Rampa de 14 días | 148.6 | 2 de mayo | −17.1 % | 1.07 |
| Rampa de 28 días | 152.8 | 29 de abril | −18.4 % | 1.10 |
| Rampa de 56 días | 158.3 | 30 de abril | −28.9 % | 1.14 |

Lectura:

- **Hay un cambio.** Sin cambio y tendencia quedan muy por detrás (más de 40 puntos de devianza), y la dispersión cae a cerca de 1 en cuanto se incluye el cambio. La tendencia lineal no es la explicación.
- **Escalón, rampa de 7 y rampa de 14 días son prácticamente equivalentes** (148.4, 148.6, 148.6). Los datos no dicen si el cambio fue de un día para otro o en dos semanas.
- La autocorrelación de residuos es baja (0.09 a un día, 0.05 a siete). El supuesto de independencia del modelo es razonable aquí.

**Coherencia con E03.** El documento 3 reportó un cambio cerca del 10 de mayo y un efecto de alrededor de −17 %, con devianzas de 147.1 para el escalón y 149.9 para una rampa de siete días con inicio libre. Esta especificación da la misma fecha y un efecto de −15 a −17 % según la forma. Las devianzas no coinciden exactamente porque la especificación de E03 no quedó registrada. La conclusión cualitativa se sostiene: la ventaja del escalón sobre la rampa es despreciable.

## 4. Paso 3: incertidumbre de la fecha, repitiendo toda la selección

Un intervalo calculado con la fecha ya elegida subestima la incertidumbre, porque ignora que la fecha se eligió con los mismos datos. Por eso se repite **toda** la búsqueda en réplicas: se generan 200 series con el modelo de escalón ajustado y en cada una se vuelve a buscar la fecha y a comparar escalón contra rampa de 14 días.

| Resultado | Valor |
|---|---|
| Fecha del escalón, percentiles 5, 50 y 95 | 8, 10 y 13 de mayo |
| Cambio, percentiles 5, 50 y 95 | −18.6 %, −15.7 %, −12.6 % |
| Réplicas generadas con escalón en que el escalón gana a la rampa | 84 % |

La última fila es la clave. **Aun cuando la verdad de la réplica es un escalón, el procedimiento elige la rampa en 16 de cada 100 casos.** Con una diferencia observada de 0.2 puntos de devianza, la forma no está identificada.

**Límite.** Estas réplicas suponen que el modelo es correcto: Poisson, covariables completas, independencia. Si hay estructura omitida, el rango real es más amplio. Una alternativa más robusta es remuestrear bloques semanales de residuos.

## 5. Paso 4: contrastar con una serie independiente

La misma especificación aplicada a las entradas del sensor:

| Forma | Devianza | Inicio | Cambio |
|---|---:|---|---:|
| Sin cambio | 202.8 | | |
| Escalón | 139.1 | 10 de mayo | −16.8 % |
| Rampa de 14 días | 137.5 | 2 de mayo | −18.8 % |

El sensor no comparte folio con caja ni comandas, y da la misma fecha y un tamaño parecido. Por eso el cambio de mayo **no es un artefacto de registro**: lo ven dos instrumentos independientes. Aquí la rampa queda ligeramente por delante, lo que refuerza que la forma no está identificada.

## 6. Paso 5: contraste retrospectivo

Con el modelo de escalón ajustado hasta el 6 de junio, más el calendario y la lluvia observados después:

| 7 a 20 de junio | Compras |
|---|---:|
| Esperado por el modelo | 2,156 |
| Unión reconstruida | 2,154 |
| POS | 1,897 |

La unión coincide con lo esperado si el nivel posterior a mayo se mantuvo. La caída del POS en junio es la falla de registro de M2, no un nuevo cambio de actividad. **Esto es un contraste de coherencia, no un pronóstico**: se usó la lluvia que de hecho ocurrió. El documento 3 reportó 2,173 con una especificación no registrada.

## 7. Paso 6: candidatos de fecha conocidos, y lo que no se puede separar

Los cambios internos fechados entran como covariables. Eso permite una **prueba de aro**: una causa cuya fecha no coincide con el cambio no puede explicar el inicio.

| Candidato | Fecha | Resultado |
|---|---|---|
| Cambio de plantilla | 8 de marzo | No coincide con el cambio. No explica el inicio en mayo |
| Subida de precios de bebidas con leche | 19 de abril | Efecto sobre compras totales de −1.5 %, con intervalo [−5.2 %, +2.4 %]. No coincide con el 10 de mayo. No explica el inicio |
| Algo no registrado alrededor del 10 de mayo | 8 a 13 de mayo | Vivo. Con estos datos no tiene nombre |

**Advertencia técnica.** Cuando la búsqueda prueba un inicio exactamente en el 19 de abril o el 8 de marzo, el escalón es idéntico a la covariable y el modelo no puede separarlos. Esto no es un error del programa. Es el caso general de indistinguibilidad: **dos eventos con la misma fecha y la misma forma dejan la misma huella en una serie agregada.** Se separan solo con otra dimensión, por ejemplo, productos afectados frente a no afectados (M4).

## 8. Paso 7: clientes frecuentes y ventana de actividad

**Antecedente E04, reproducido.** Socio activo a una fecha: al menos una compra identificada en los 28 días anteriores, incluido el corte.

| Corte | Observados | Folios sin POS en la ventana | Intervalo condicional |
|---|---:|---:|---:|
| 9 de mayo | 229 | 11 | 229–240 |
| 6 de junio | 195 | 13 | 195–208 |
| 4 de julio | 181 | 258 | 181–439 |

Las cifras coinciden con el documento 3. **Los flujos dependen de la definición.** Comparando solo los dos cortes, entre el 9 de mayo y el 6 de junio entraron 68 socios y salieron 102. El documento 3 reporta 84 y 118. La diferencia neta es la misma, −34. La diferencia de 16 en cada flujo corresponde a personas que salieron y volvieron a entrar dentro del periodo, que E04 cuenta y la comparación de cortes no. Ambas son válidas. Se declara cuál se usa.

**Control de la identificación.** La proporción de tickets con socio se mantiene entre 16.4 % y 17.2 % de enero a junio. Si hubiera cambiado, una caída de socios activos podría deberse a menos identificación y no a menos visitas. Julio (14.9 %) tiene solo cuatro días.

## 9. Lo que se entrega al dueño de esta fase

> «La caída que notaste en junio fue un problema de la caja. Pero hay otra caída real, alrededor del 10 de mayo: desde entonces hay entre 13 % y 19 % menos compras por día que lo esperable para la temporada y el clima. La vemos tanto en tus registros como en el contador de la puerta, así que no es un error de registro. No coincide con la subida de precios de abril ni con el cambio de personal de marzo. No podemos saber todavía si fue de golpe o en un par de semanas, ni qué la causó. Eso es lo siguiente que investigamos.»

## 10. Errores que esta fase evita

| Error | Control |
|---|---|
| Comparar meses calendario con distinto número de días o de fines de semana | Modelo diario con día de la semana |
| Atribuir al clima o al calendario lo que no lo es, o al revés | Covariables explícitas |
| Fijar el inicio de todas las formas en la fecha del escalón | Cada forma busca su propio inicio |
| Reportar la fecha elegida sin su incertidumbre de selección | Réplicas que repiten toda la búsqueda |
| Declarar una forma porque ganó por décimas | Frecuencia con que gana en réplicas de forma conocida |
| Tomar un cambio de registro por un cambio de actividad | Serie independiente |
| Confundir menos identificación con menos clientes | Proporción de tickets con socio por mes |
