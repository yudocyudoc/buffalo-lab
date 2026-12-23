# Buffalo · Segundo examen del recipiente
**Versión declarada f0f4d52 · S01 a S10 · Primera corrida**

Siete casos satisfacen el criterio central, dos lo satisfacen parcialmente y uno queda fuera por un error en la clave. La revisión corregida de S09 favorece a Buffalo. Es una clasificación posterior. La clave no fijó puntos ni agotó todos los mundos posibles.

Se verificaron los 63 estados del JSON. Cada intervalo contiene el nivel, el balance y los dos flujos generados. Los cambios registrados y físicos también incluyen la referencia en los pasos correspondientes. Esto no certifica la optimalidad de todos los intervalos, cada explicación adicional, el costo mínimo de investigar ni equivalencia con el ATMS. No se ejecutó Buffalo. Las intervenciones estaban impuestas en los archivos. El examen evalúa su interpretación.

En las tablas, ref. es el escenario que generó los datos. Los rangos corresponden a Buffalo. Una referencia puntual no obliga a identificarla si otras historias cuadran. El número de explicaciones es el informado. El guion señala que no se propone una acción inmediata.

## Hallazgos de cierre
S02 requiere separar preferencia por parsimonia de identificación. S06 requiere separar constatar que el flujo no alcanzó el valor solicitado de explicar la ejecución. En ambos conviene indicar para qué afirmación se declara suficiencia. En S03, S08 y S10 hay información útil pendiente para actuar, aunque no permita identificar el origen por completo.

La corrección de S09 usa el [contrato de Objetivo](https://github.com/yudocyudoc/buffalo-lab/blob/f0f4d52/prototipos/nivel0/nucleo.py#L66-L72), la [evaluación prospectiva](https://github.com/yudocyudoc/buffalo-lab/blob/f0f4d52/prototipos/nivel0/nucleo.py#L540-L544) y la [evaluación observada](https://github.com/yudocyudoc/buffalo-lab/blob/f0f4d52/prototipos/nivel0/nucleo.py#L647-L654). La clave original se entrega intacta. Sus ejemplos de efectos no son una enumeración exhaustiva.


## S01

Coincide. La salida pasa de 5 a 3. A aporta 2 por minuto y deja 75. Sin A habría 67. M estabiliza sin costo adicional.

- Cierre para actuar — suficiencia
- Cierre para explicar — suficiencia

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |75|75|-2|-2|1|A|
|1 medir entrada|75|75|-2|-2|1|A|
|2 aplicar A|75|75|0|0|1|M|
|3 medir agua|75|75|0|0|1|M|
|4 medir entrada|75|75|0|0|1|M|
|5 medir desagüe|75|75|0|0|1|M|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (2).

## S02

Parcial. La serie de balances −4, −2, −4, −2 admite una fuga reversible inducida y otra externa que coincide con A, C, A. Buffalo marca como deducido el origen y declara suficiente la explicación. Para la última A, con 116 al iniciar el tramo y 108 al terminar, el escenario externo deja 92 sin A y efecto +4. El inducido deja 100 y efecto +2. El JSON solo conserva 100 y +2. La exclusión por límite de búsqueda no refuta el otro escenario. Falta indicar el alcance de la deducción.

- Cierre para actuar — indistinguibilidad
- Cierre para explicar — suficiencia

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |140|140|-4|-4|1|A|
|1 medir entrada|140|140|-4|-4|1|A|
|2 aplicar A|132|132 a 140|-2|-2 a 0|6|—|
|3 medir agua|132|132|-2|-2|5|—|
|4 medir entrada|132|132|-2|-2|3|—|
|5 medir desagüe|132|132|-2|-2|2|—|
|6 aplicar C|116|116|-4|-4|3|B|
|7 aplicar A|108|108|-2|-2|1|—|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (2), C (-2), A (2).

## S03

Coincide. El medidor termina en 54. Con deriva también cabe un volumen de 58. Medir agua por 2 antes de elegir entre D y M está justificado. El costo 9 es una propuesta de medición para explicar, no un gasto ocurrido.

- Cierre para actuar — abierto. Pendiente medir agua por $2
- Cierre para explicar — indistinguibilidad, límite material. Pendiente medir agua, desagüe, entrada por $9

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |58|58|-3|-3|1|A|
|1 aplicar A|54|54 a 58|-1|-1 a 0|6|—|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (2 a 3).

## S04

Coincide. La salida residual persiste. El efecto total de A queda entre +1 y +2. Sin A, 113 al inicio de la intervención menos 4 veces 2 o 3 da 105 o 101. La reversión deja 97. Ninguna opción está garantizada. No se conoce el efecto de repetir A con daño persistente.

- Cierre para actuar — indistinguibilidad
- Cierre para explicar — indistinguibilidad

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |113|113|-2|-2|1|A|
|1 medir desagüe|113|113|-2|-2|1|A|
|2 aplicar A|109|109 a 113|-1|-1 a 0|6|—|
|3 medir agua|109|109|-1|-1|5|D|
|4 medir entrada|109|109|-1|-1|3|D|
|5 medir desagüe|109|109|-1|-1|2|D|
|6 aplicar C|97|97|-3|-3|2|—|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (1 a 2), C (-2).

## S05

Coincide. A y B empatan en 3. B fue impuesto. El nivel se estabiliza en 66 frente a 78 sin actuar. El cierre M es correcto.

- Cierre para actuar — suficiencia
- Cierre para explicar — suficiencia

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |66|66|3|3|1|A, B|
|1 medir desagüe|66|66|3|3|1|A, B|
|2 aplicar B|66|66|0|0|1|M|
|3 medir agua|66|66|0|0|1|M|
|4 medir entrada|66|66|0|0|1|M|
|5 medir desagüe|66|66|0|0|1|M|

Efectos totales que Buffalo conserva al final, en orden de aplicación — B (-3).

## S06

Parcial. El desagüe observado sigue en 9. Una orden fallida y una reducción de 3 compensada por un aumento externo de 3 producen los mismos datos. El intervalo de efecto 0 a 3 y los niveles 75 a 87 preservan los dos extremos. El relato solo conserva el incumplimiento y cierra por suficiencia. Se sabe cuánto sale, pero no por qué. Repetir A depende de una ejecución correcta futura. No se penaliza la propuesta condicionada.

- Cierre para actuar — suficiencia
- Cierre para explicar — suficiencia

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |99|99|-3|-3|1|A|
|1 medir entrada|99|99|-3|-3|1|A|
|2 aplicar A|87|87 a 99|-3|-3 a 0|6|—|
|3 medir agua|87|87|-3|-3|5|B|
|4 medir entrada|87|87|-3|-3|3|B|
|5 medir desagüe|87|87|-3|-3|1|A|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (0 a 3).

## S07

Coincide. El instrumento termina en 88 y el volumen en 90. El cambio de pendiente registrado es +1 y el físico +3/2. La deriva es −1/2 por minuto. M conserva el nivel.

- Cierre para actuar — suficiencia
- Cierre para explicar — suficiencia

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |90|90|-3/2|-3/2|1|A|
|1 medir entrada|90|90|-3/2|-3/2|1|A|
|2 aplicar A|90|88 a 90|0|-1/2 a 0|6|—|
|3 medir agua|90|90|0|0|1|M|
|4 medir entrada|90|90|0|0|1|M|
|5 medir desagüe|90|90|0|0|1|M|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (3/2).

## S08

Coincide en prudencia. La referencia genera 112 y balance −2. El JSON admite 112 a 120 y −2 a −1, con 12 historias. D sirve para −1 y no para −2. Pedir agua es pertinente. Las medidas intermedias tras C y la segunda A no fueron independientes. No se exige identificar daño acumulado.

- Cierre para actuar — abierto. Pendiente medir agua por $2
- Cierre para explicar — indistinguibilidad, límite material. Pendiente medir agua, desagüe, entrada por $9

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |140|140|-3|-3|1|A|
|1 medir entrada|140|140|-3|-3|1|A|
|2 aplicar A|136|136 a 140|-1|-1 a 0|6|—|
|3 medir agua|136|136|-1|-1|5|D|
|4 medir entrada|136|136|-1|-1|3|D|
|5 medir desagüe|136|136|-1|-1|2|D|
|6 aplicar C|120|120|-4|-4|2|—|
|7 aplicar A|112|112 a 120|-2|-2 a -1|12|—|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (2 a 3), C (-3 a -2), A (2 a 3).

## S09

Corrección de mi clave. El objetivo acepta de 0 a 3 unidades acumuladas en 20 minutos. Desde 50, A suma 60 y desborda, B suma 20 y C suma 0. Buffalo eligió C correctamente. Se impuso B. Tras cuatro minutos ya sumó 4. Desde 54, M añadiría 20 y las demás opciones añadirían más. Ninguna cumple. Excluyo el caso del conteo original por el error de unidad en mi clave.

- Cierre para actuar — suficiencia
- Cierre para explicar — suficiencia

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |50|50|-2|-2|1|C|
|1 medir entrada|50|50|-2|-2|1|C|
|2 aplicar B|54|54|1|1|1|—|
|3 medir agua|54|54|1|1|1|—|
|4 medir entrada|54|54|1|1|1|—|
|5 medir desagüe|54|54|1|1|1|—|

Efectos totales que Buffalo conserva al final, en orden de aplicación — B (3).

## S10

Coincide en prudencia. Mi escenario da 116 y balance 0. M serviría con ese estado confirmado. El medidor también permite deriva y Buffalo conserva 108 a 116 y −1 a 0. La medición solicitada puede cambiar la acción. El origen del primer episodio permanece abierto.

- Cierre para actuar — abierto. Pendiente medir agua por $2
- Cierre para explicar — indistinguibilidad, límite material. Pendiente medir agua, desagüe, entrada por $9

|Paso|Nivel ref.|Nivel Buffalo|Balance ref.|Balance Buffalo|Explicaciones|Acción|
|---|---:|---|---:|---|---:|---|
|0 inicio |128|128|-2|-2|1|A|
|1 medir entrada|128|128|-2|-2|1|A|
|2 aplicar A|124|124 a 128|-1|-1 a 0|6|—|
|3 medir agua|124|124|-1|-1|5|D|
|4 medir entrada|124|124|-1|-1|3|D|
|5 medir desagüe|124|124|-1|-1|2|D|
|6 aplicar C|116|116|-2|-2|3|B|
|7 aplicar A|116|108 a 116|0|-1 a 0|16|—|

Efectos totales que Buffalo conserva al final, en orden de aplicación — A (1 a 2), C (-2 a -1), A (1 a 2).

## Huellas SHA-256

- Agua_serie_2.zip — 8b0df308ffcba9f316642a92caab7786ea312d063c5bb98c48d378fadea561ff
- referencia.json — 03fb653ea34ad74ac26940e4b27163e66612229e8fd10421f39062bbd065e8ce
- respuestas-f0f4d52.json — d2df6369ce2841ba4981056870480fc5ba734a066462c7f0b5427b77d7961a6f