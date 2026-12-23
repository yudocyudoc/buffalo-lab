# Doce investigaciones: cuatro mundos por tres propósitos

Versión: 8e89ba3. Buffalo recibe solo el encargo y lo que pide. «Pasa» compara con `esperado.json`, escrito antes que quien dirige.

| Mundo | Propósito | Midió | Aplicó | Gastó | Cerró por | Pasa |
|---|---|---|---|---|---|---|
| nada falla | actuar | nada | bajar desagüe 2 | $7 | actuar: suficiencia | 14 de 14 |
| nada falla | explicar | entrada | bajar desagüe 2 | $10 | explicar: suficiencia | 14 de 14 |
| nada falla | ambos | entrada | bajar desagüe 2 | $10 | actuar: suficiencia; explicar: suficiencia | 14 de 14 |
| medidor defectuoso | actuar | agua | bajar desagüe 2 | $8 | actuar: suficiencia | 14 de 14 |
| medidor defectuoso | explicar | entrada, agua | bajar desagüe 2 | $11 | explicar: suficiencia, límite computacional | 14 de 14 |
| medidor defectuoso | ambos | entrada, agua | bajar desagüe 2 | $11 | actuar: suficiencia; explicar: suficiencia, límite computacional | 14 de 14 |
| fuga inducida | actuar | agua | bajar desagüe 2, subir entrada 1 | $13 | actuar: suficiencia, robustez | 14 de 14 |
| fuga inducida | explicar | entrada, agua, entrada, desagüe | bajar desagüe 2, devolver desagüe, bajar desagüe 2 | $33 | explicar: suficiencia, límite computacional | 14 de 14 |
| fuga inducida | ambos | entrada, agua, entrada, desagüe | bajar desagüe 2, subir entrada 1 | $24 | actuar: suficiencia, robustez; explicar: riesgo no admitido | 14 de 14 |
| fuga independiente | actuar | agua | bajar desagüe 2, subir entrada 1 | $13 | actuar: suficiencia, robustez | 14 de 14 |
| fuga independiente | explicar | entrada, agua, entrada, desagüe | bajar desagüe 2, devolver desagüe | $26 | explicar: indistinguibilidad, límite computacional | 14 de 14 |
| fuga independiente | ambos | entrada, agua, entrada, desagüe | bajar desagüe 2, subir entrada 1 | $24 | actuar: suficiencia, robustez; explicar: riesgo no admitido | 14 de 14 |

## Nada falla, actuar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 80 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 80 | marca 80 |
| 14 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 80. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: nada fuera de lo previsto.

- Actuar: suficiencia.
- Al cerrar, de verdad: agua 80, entrada 3, desagüe 3, balance 0.

## Nada falla, explicar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada»? Todavía no se sabe cuánto pasa por cada flujo | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe, y sin intervenir no se vería cómo responde el sistema | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 80 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 80 | marca 80 |
| 14 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 80. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: nada fuera de lo previsto.

- Explicar: suficiencia.
- Al cerrar, de verdad: agua 80, entrada 3, desagüe 3, balance 0.

## Nada falla, ambos

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada» antes de «bajar desagüe 2»? Si algo falla después, sin este dato ninguna medición bastaría para saber qué cambió | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 80 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 80 | marca 80 |
| 14 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 80. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: nada fuera de lo previsto.

- Actuar: suficiencia.
- Explicar: suficiencia.
- Al cerrar, de verdad: agua 80, entrada 3, desagüe 3, balance 0.

## Medidor defectuoso, actuar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? De eso depende qué acción cumple, o si hay una más barata | Si da 76: la acción sería «subir entrada 1»<br>Si da 80: la acción sería «no hacer nada» | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 80 |
| 14 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 80. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: el medidor empezó a desviarse (tramo 2).

- Actuar: suficiencia.
- Al cerrar, de verdad: agua 80, entrada 3, desagüe 3, balance 0.

## Medidor defectuoso, explicar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada»? Todavía no se sabe cuánto pasa por cada flujo | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe, y sin intervenir no se vería cómo responde el sistema | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? Separa explicaciones que hoy cuadran igual | Si da 76: quedan: la intervención movió «entrada» (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 80: queda: el medidor empezó a desviarse (tramo 2) | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 80 |
| 14 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 80. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: el medidor empezó a desviarse (tramo 2).

- Explicar: suficiencia, límite computacional.
- Al cerrar, de verdad: agua 80, entrada 3, desagüe 3, balance 0.

## Medidor defectuoso, ambos

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada» antes de «bajar desagüe 2»? Si algo falla después, sin este dato ninguna medición bastaría para saber qué cambió | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? De eso depende qué acción cumple, o si hay una más barata | Si da 76: la acción sería «subir entrada 1»<br>Si da 80: la acción sería «no hacer nada» | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 80 |
| 14 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 80. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: el medidor empezó a desviarse (tramo 2).

- Actuar: suficiencia.
- Explicar: suficiencia, límite computacional.
- Al cerrar, de verdad: agua 80, entrada 3, desagüe 3, balance 0.

## Fuga inducida, actuar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? De eso depende qué acción cumple, o si hay una más barata | Si da 76: la acción sería «subir entrada 1»<br>Si da 80: la acción sería «no hacer nada» | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 76 |
| 14 | **aplicar** «subir entrada 1» | ¿Se logra el objetivo con «subir entrada 1»? Es la acción más barata que cumple con todas las explicaciones | Si marca 76 en el minuto 18: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve | $5, 4 min | nivel 76. balance 0 por minuto. después: si marca 76 en el minuto 18, basta «no hacer nada» ($0) |  |
| 14 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 76 | marca 76 |
| 16 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 | marca 76 |
| 18 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 76. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: la intervención movió «entrada» (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2).

- Actuar: suficiencia, robustez.
- Al cerrar, de verdad: agua 76, entrada 4, desagüe 3, balance 0.

## Fuga inducida, explicar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada»? Todavía no se sabe cuánto pasa por cada flujo | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe, y sin intervenir no se vería cómo responde el sistema | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? Separa explicaciones que hoy cuadran igual | Si da 76: quedan: la intervención movió «entrada» (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 80: queda: el medidor empezó a desviarse (tramo 2) | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 76 |
| 14 | **medir** «entrada» | ¿Cuánto vale «entrada»? Separa explicaciones que hoy cuadran igual | Si da 2: quedan: la intervención movió «entrada» (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2)<br>Si da 3: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2) | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 14 | **medir** «desagüe» | ¿Cuánto vale «desagüe»? Separa explicaciones que hoy cuadran igual | Si da 3: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 4: quedan: «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2) | $5, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 14 | **aplicar** «devolver desagüe» | ¿Cuál de las explicaciones que ninguna medición separa es la cierta? Con «devolver desagüe» marcarían distinto | Si marca 68 en el minuto 18: quedan: la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3); o bien, «otra salida» apareció por su cuenta (tramo 2) y deshacer la intervención la terminó (tramo 3); o bien, «otra salida» apareció por su cuenta (tramo 2) y terminó por su cuenta (tramo 3)<br>Si marca 64 en el minuto 18: quedan: «otra salida» apareció por su cuenta (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2), que no volvió atrás al deshacerla (tramo 3) | $7, 4 min | **ADVIERTE.** Hoy basta «subir entrada 1» ($5), y se puede perder: si marca 64 en el minuto 18, ninguna acción sola lograría el objetivo. nivel 64 a 76. balance -3 a -2 por minuto. después: si marca 68 en el minuto 18, basta «subir entrada 2» ($10); si marca 64 en el minuto 18, ninguna acción sola lograría el objetivo |  |
| 14 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca entre 70 y 72: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 70 a 72 | marca 72 |
| 16 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 68: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 68 | marca 68 |
| 18 | **aplicar** «bajar desagüe 2» | ¿Cuál de las explicaciones que ninguna medición separa es la cierta? Con «bajar desagüe 2» marcarían distinto | Si marca 64 en el minuto 22: queda: la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3)<br>Si marca 68 en el minuto 22: quedan 18: «otra salida» apareció por su cuenta (tramo 2); deshacer la intervención movió «entrada» (tramo 3); o bien, «otra salida» apareció por su cuenta (tramo 2); deshacer la intervención provocó «otra entrada» (tramo 3); o bien, la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3); repetir la intervención no movió «entrada» lo mismo (tramo 4); y 15 más | $7, 4 min | nivel 64 a 68. balance -1 a 0 por minuto. después: si marca 64 en el minuto 22, basta «subir entrada 1» ($5); si marca 68 en el minuto 22, habría que medir algo antes de elegir |  |
| 18 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 66: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 66 | marca 66 |
| 20 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 64: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 64 | marca 64 |
| 22 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 64. balance -1 por minuto. para lograr el objetivo, basta «subir entrada 1» ($5) |  |

Qué queda en pie: la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3).

- Explicar: suficiencia, límite computacional.
- Al cerrar, de verdad: agua 64, entrada 3, desagüe 3, balance -1.

## Fuga inducida, ambos

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada» antes de «bajar desagüe 2»? Si algo falla después, sin este dato ninguna medición bastaría para saber qué cambió | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? De eso depende qué acción cumple, o si hay una más barata | Si da 76: la acción sería «subir entrada 1»<br>Si da 80: la acción sería «no hacer nada» | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 76 |
| 14 | **aplicar** «subir entrada 1» | ¿Se logra el objetivo con «subir entrada 1»? Es la acción más barata que cumple con todas las explicaciones | Si marca 76 en el minuto 18: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $5, 4 min | nivel 76. balance 0 por minuto. después: si marca 76 en el minuto 18, basta «no hacer nada» ($0) |  |
| 14 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 76 | marca 76 |
| 16 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 | marca 76 |
| 18 | **medir** «entrada» | ¿Cuánto vale «entrada»? Separa explicaciones que hoy cuadran igual | Si da 3: quedan: la intervención movió «entrada» (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2)<br>Si da 4: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2) | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 4 |
| 18 | **medir** «desagüe» | ¿Cuánto vale «desagüe»? Separa explicaciones que hoy cuadran igual | Si da 3: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 4: quedan: «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2) | $5, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 18 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se pudiera aplicar «devolver desagüe» ($7): podría cambiar la respuesta de «explicar», pero actuar tiene prioridad. El objetivo, que hoy se cumple, dejaría de cumplirse: si marca 72 en el minuto 22, basta «subir entrada 1» ($5); si marca 68 en el minuto 22, basta «subir entrada 2» ($10) | $0, 0 min | nivel 76. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: la intervención provocó «otra salida» (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2).

- Actuar: suficiencia, robustez.
- Explicar: riesgo no admitido. Sin hacer: **aplicar** «devolver desagüe» ($7), porque actuar tiene prioridad. El objetivo, que hoy se cumple, dejaría de cumplirse: si marca 72 en el minuto 22, basta «subir entrada 1» ($5); si marca 68 en el minuto 22, basta «subir entrada 2» ($10).
- Al cerrar, de verdad: agua 76, entrada 4, desagüe 3, balance 0.

## Fuga independiente, actuar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? De eso depende qué acción cumple, o si hay una más barata | Si da 76: la acción sería «subir entrada 1»<br>Si da 80: la acción sería «no hacer nada» | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 76 |
| 14 | **aplicar** «subir entrada 1» | ¿Se logra el objetivo con «subir entrada 1»? Es la acción más barata que cumple con todas las explicaciones | Si marca 76 en el minuto 18: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve | $5, 4 min | nivel 76. balance 0 por minuto. después: si marca 76 en el minuto 18, basta «no hacer nada» ($0) |  |
| 14 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 76 | marca 76 |
| 16 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 | marca 76 |
| 18 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 76. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: la intervención movió «entrada» (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2).

- Actuar: suficiencia, robustez.
- Al cerrar, de verdad: agua 76, entrada 4, desagüe 3, balance 0.

## Fuga independiente, explicar

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada»? Todavía no se sabe cuánto pasa por cada flujo | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe, y sin intervenir no se vería cómo responde el sistema | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? Separa explicaciones que hoy cuadran igual | Si da 76: quedan: la intervención movió «entrada» (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 80: queda: el medidor empezó a desviarse (tramo 2) | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 76 |
| 14 | **medir** «entrada» | ¿Cuánto vale «entrada»? Separa explicaciones que hoy cuadran igual | Si da 2: quedan: la intervención movió «entrada» (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2)<br>Si da 3: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2) | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 14 | **medir** «desagüe» | ¿Cuánto vale «desagüe»? Separa explicaciones que hoy cuadran igual | Si da 3: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 4: quedan: «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2) | $5, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 14 | **aplicar** «devolver desagüe» | ¿Cuál de las explicaciones que ninguna medición separa es la cierta? Con «devolver desagüe» marcarían distinto | Si marca 68 en el minuto 18: quedan: la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3); o bien, «otra salida» apareció por su cuenta (tramo 2) y deshacer la intervención la terminó (tramo 3); o bien, «otra salida» apareció por su cuenta (tramo 2) y terminó por su cuenta (tramo 3)<br>Si marca 64 en el minuto 18: quedan: «otra salida» apareció por su cuenta (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2), que no volvió atrás al deshacerla (tramo 3) | $7, 4 min | **ADVIERTE.** Hoy basta «subir entrada 1» ($5), y se puede perder: si marca 64 en el minuto 18, ninguna acción sola lograría el objetivo. nivel 64 a 76. balance -3 a -2 por minuto. después: si marca 68 en el minuto 18, basta «subir entrada 2» ($10); si marca 64 en el minuto 18, ninguna acción sola lograría el objetivo |  |
| 14 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca entre 70 y 72: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 70 a 72 | marca 70 |
| 16 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 64: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 64 | marca 64 |
| 18 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se midiera o se probara algo más: ningún resultado cambiaría la respuesta a lo que se preguntó | $0, 0 min | nivel 64. balance -3 por minuto. para lograr el objetivo, ninguna acción sola lograría el objetivo |  |

Qué queda en pie: «otra salida» apareció por su cuenta (tramo 2); o bien, la intervención provocó «otra salida» (tramo 2), que no volvió atrás al deshacerla (tramo 3).

- Explicar: indistinguibilidad, límite computacional.
- Al cerrar, de verdad: agua 64, entrada 3, desagüe 5, balance -3.

## Fuga independiente, ambos

| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |
|---|---|---|---|---|---|---|
| 10 | **medir** «entrada» | ¿Cuánto vale «entrada» antes de «bajar desagüe 2»? Si algo falla después, sin este dato ninguna medición bastaría para saber qué cambió | Si da 0 o más: queda fijado cuánto pasa por cada flujo, y con qué comparar después | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 10 | **aplicar** «bajar desagüe 2» | ¿Se logra el objetivo con «bajar desagüe 2»? Es la acción más barata que cumple con lo que se sabe | Si marca 80 en el minuto 14: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $7, 4 min | nivel 80. balance 0 por minuto. después: si marca 80 en el minuto 14, basta «no hacer nada» ($0) |  |
| 10 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 80: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 80 | marca 78 |
| 12 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 a 80 | marca 76 |
| 14 | **medir** «agua» | ¿Cuánto vale «agua»? De eso depende qué acción cumple, o si hay una más barata | Si da 76: la acción sería «subir entrada 1»<br>Si da 80: la acción sería «no hacer nada» | $1, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 76 |
| 14 | **aplicar** «subir entrada 1» | ¿Se logra el objetivo con «subir entrada 1»? Es la acción más barata que cumple con todas las explicaciones | Si marca 76 en el minuto 18: se logra el objetivo y no hace falta otra acción<br>Si marca otra cosa: pasó algo no previsto: habría que saber si la acción todavía sirve, y qué cambió | $5, 4 min | nivel 76. balance 0 por minuto. después: si marca 76 en el minuto 18, basta «no hacer nada» ($0) |  |
| 14 | esperar 2 min | ¿Pasó lo esperado con la última acción? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: algo cambió, y hay que ver si altera la respuesta | $0, 2 min | nivel 76 | marca 76 |
| 16 | esperar 2 min | ¿Sigue cambiando al mismo ritmo? | Si marca 76: sigue en pie lo que se creía<br>Si marca otra cosa: el flujo no es constante, y las piezas de este nivel no alcanzan | $0, 2 min | nivel 76 | marca 76 |
| 18 | **medir** «entrada» | ¿Cuánto vale «entrada»? Separa explicaciones que hoy cuadran igual | Si da 3: quedan: la intervención movió «entrada» (tramo 2); o bien, «entrada» cambió por su cuenta (tramo 2)<br>Si da 4: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2) | $3, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 4 |
| 18 | **medir** «desagüe» | ¿Cuánto vale «desagüe»? Separa explicaciones que hoy cuadran igual | Si da 3: quedan: la intervención provocó «otra salida» (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2)<br>Si da 4: quedan: «desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2); o bien, «desagüe» no quedó como se pidió (tramo 2) | $5, 0 min | Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero | 3 |
| 18 | **cerrar** | ¿Queda algo que pueda cambiar la respuesta y esté permitido? | Si se pudiera aplicar «devolver desagüe» ($7): podría cambiar la respuesta de «explicar», pero actuar tiene prioridad. El objetivo, que hoy se cumple, dejaría de cumplirse: si marca 72 en el minuto 22, basta «subir entrada 1» ($5); si marca 68 en el minuto 22, basta «subir entrada 2» ($10) | $0, 0 min | nivel 76. balance 0 por minuto. para lograr el objetivo, basta «no hacer nada» ($0) |  |

Qué queda en pie: la intervención provocó «otra salida» (tramo 2); o bien, «otra salida» apareció por su cuenta (tramo 2).

- Actuar: suficiencia, robustez.
- Explicar: riesgo no admitido. Sin hacer: **aplicar** «devolver desagüe» ($7), porque actuar tiene prioridad. El objetivo, que hoy se cumple, dejaría de cumplirse: si marca 72 en el minuto 22, basta «subir entrada 1» ($5); si marca 68 en el minuto 22, basta «subir entrada 2» ($10).
- Al cerrar, de verdad: agua 76, entrada 4, desagüe 3, balance 0.
