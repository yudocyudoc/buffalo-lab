# M4. Hipótesis rivales y huellas

[Serie de metodología](README.md) · [M3. Fechado](M3_REFERENCIA_Y_FECHADO.md) · [Diseño del piloto, sección 5](../06_DISENO_PILOTO.md)

**Propósito.** Para cada cambio fechado en M3, enumerar las explicaciones rivales, escribir antes del contraste qué huella dejaría cada una, contrastarlas con los datos y asignar a cada explicación un estado con su evidencia y con la capacidad del instrumento para evaluarla.

**Cuándo termina.** Cuando cada explicación tiene un estado de la sección 5, y cada par indistinguible o explicación no evaluable tiene identificada la observación que lo resolvería. Lo que importe para una decisión pasa a M6.

**Ejemplo calculado.** [`huellas.py`](../../../scripts/huellas.py) y [`retardo_precio.py`](../../../scripts/retardo_precio.py) sobre `datos/caso-01` de SDSC en 450abb1. Salidas en [`salidas/`](salidas/).

**Revisión 2.** Corrige la primera versión tras la revisión de Astra: trataba la ausencia de diferencias significativas como prueba de homogeneidad, no tenía un estado para «no evaluable», descartaba el precio sin declarar su retardo y la devolución al dueño afirmaba descartes que la tabla técnica no sostenía.

**Advertencia.** Las huellas de la sección 3 se escribieron después de ver las tablas. El ejemplo ilustra el procedimiento pero **no cumple el registro previo**.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Cambios fechados de M3, con rango y forma no identificada | Lista de explicaciones rivales con autor y ficha temporal |
| Hipótesis del dueño (M1) | Tabla de huellas registrada antes del contraste |
| Datos desagregados por dimensión | Estado de cada explicación con su evidencia y la potencia del contraste |
| Evidencia documental fechada, si existe | Pares indistinguibles, explicaciones no evaluables y la observación que los resolvería |

## 2. Paso 1: enumerar explicaciones con su ficha temporal

Reglas:

1. Incluir siempre «no hubo cambio» y «falla de registro».
2. Incluir las del dueño con su autor, sin prioridad.
3. Cubrir cuatro familias: instrumento, entorno, decisiones internas y dinámica propia del sistema.
4. Incluir combinaciones cuando dos explicaciones pueden coexistir.
5. Buscar la alternativa que contradiga a la favorita.
6. **Para cada explicación, declarar la ficha temporal de M3, sección 7**: fecha del evento, exposición, retardo, forma de propagación, manifestación esperada y persistencia.

| ID | Explicación | Familia | Ficha temporal |
|---|---|---|---|
| R0 | Falla de registro | Instrumento | Sin retardo; abrupta |
| X1 | Clima o calendario | Entorno | Sin retardo; se revierte |
| X2 | Apertura de un competidor | Entorno | Fecha desconocida; retardo de días a semanas mientras se conoce; rampa |
| X3 | Menos gente en la zona | Entorno | Fecha desconocida; abrupto si es obra o cierre |
| I1 | Subida de precios del 19 de abril | Decisión interna | Evento conocido; retardo de semanas; distribuido salvo evidencia en contrario |
| I2 | Deterioro de calidad o servicio | Interna o dinámica | Fecha desconocida; retardo de semanas a través del regreso |
| I3 | Falta de producto o insumos | Operación | Sin retardo en el producto afectado |

## 3. Paso 2: escribir las huellas

| ID | Días | Franjas | Productos | Socios frente a no socios | Otras fuentes |
|---|---|---|---|---|---|
| R0 | Cualquiera | Cualquiera | Cualquiera | Igual | El sensor no cae |
| X1 | Lluvia, festivos | | | Más en ocasionales | Desaparece al ajustar por clima |
| X2 | Todos | Más donde compite | Más en café si solo vende café | Más en ocasionales al principio | Sensor cae |
| X3 | Más entre semana si es población de oficinas | Mañana y comida | Todos | Más en quienes vienen por trabajo | Sensor cae |
| I1 | Todos | Todos | Más en lo que subió, **si actúa por elección de producto**; homogéneo si actúa por decisión de visita | Más en sensibles al precio | Inicio no anterior al 19 abr |
| I2 | Todos | Más en picos si es servicio | Más en bebidas preparadas | Más en frecuentes | Reseñas bajan, espera sube |
| I3 | Días de faltante | | Concentrado en faltantes | | Inventario en cero |

## 4. Paso 3: contrastar, con la potencia del contraste a la vista

Ventanas: del 12 de abril al 9 de mayo y del 10 de mayo al 6 de junio, solo POS. Cambio por categoría ajustado por día de la semana, festivo, lluvia y temperatura, con intervalo al 95 %. Para productos se cuentan tickets que contienen el producto, no unidades, porque las unidades de un ticket no son independientes. Se reporta también la **diferencia mínima detectable** entre dos categorías típicas (potencia 0.8, alfa 0.05), en puntos porcentuales y de forma aproximada.

| Dimensión | Cambio por categoría, rango de estimaciones | Heterogeneidad | Diferencia mínima detectable |
|---|---|---|---|
| Día | −16.2 % (lun–vie) a −21.4 % (sábado) | p = 0.57 | ≈ 25 puntos |
| Franja | −11.5 % (9–11) a −23.3 % (14–17) | p = 0.25 | ≈ 16 puntos |
| Cliente | −15.0 % (socio) a −17.4 % (no socio) | p = 0.61 | ≈ 14 puntos |
| Pago | −15.5 % (tarjeta) a −19.9 % (efectivo) | p = 0.24 | ≈ 12 puntos |
| Producto | −6.7 % (latte de avena) a −23.1 % (té) | p = 0.63 | ≈ 28 puntos |

**Lectura corregida.** No encontrar diferencias significativas **no demuestra que la caída sea homogénea**. Demuestra que, con cuatro semanas a cada lado, no se detectan diferencias menores a unos 12 a 28 puntos según la dimensión. Diferencias de 10 o 15 puntos, que pueden ser comercialmente importantes, pasarían inadvertidas.

Tres productos tienen intervalos que incluyen cero: latte de avena [−19.2 %, +7.7 %], chocolate [−21.4 %, +6.8 %] y sandwich [−25.3 %, +7.6 %]. No se puede afirmar que bajaron. Dos de ellos, avena y chocolate, son insumos que llegan a cero en el inventario. Queda abierto si un cambio de abasto los afectó en sentido contrario.

**Reseñas:** 4.21 estrellas antes (76) y 4.29 después (59). Diferencia +0.08 [−0.17, +0.33]. Una caída de un cuarto de estrella sería compatible con el intervalo.

**Precio, diferencias en diferencias** (22 mar–18 abr frente a 19 abr–9 may, tickets con bebidas que subieron frente al resto): efecto diferencial −0.1 % [−7.6 %, +8.1 %]. Este contraste solo evalúa un efecto por elección de producto.

## 5. Paso 4: estados de cada explicación

### Estados

| Estado | Significado |
|---|---|
| Incompatible | Contradice una condición necesaria comprobada, con su ficha temporal declarada |
| Debilitada | La evidencia es menos compatible de lo que la explicación predice, sin contradecirla |
| Compatible | Puede producir lo observado |
| Apoyada | Supera un contraste que podía perder y que discrimina frente a sus rivales |
| Indistinguible | Comparte predicciones con otra explicación en todos los observables disponibles |
| No evaluable | El instrumento o los datos no tienen capacidad para contrastarla |

Un estado se asigna a una explicación **como causa única** o **como contribución**, y se dice cuál.

### Clasificación para el cambio de mayo

| ID | Como causa única | Como contribución | Evidencia y límite |
|---|---|---|---|
| R0 | **Incompatible** | Incompatible | El sensor, que no comparte folio, cae igual (M3) |
| X1 | **Incompatible** | Compatible | El cambio persiste con clima y calendario en el modelo |
| I1 precio | **Incompatible con retardo distribuido; indistinguible con retraso puro de unas tres semanas** | **Compatible**, hasta unos −15 % | M3, sección 7. Sin efecto por elección de producto, pero ese contraste no evalúa el efecto sobre visitas. En socios, no evaluable |
| I2 calidad o servicio | **Debilitada** | Compatible | Reseñas sin caída detectable, pero el intervalo admite un cuarto de estrella. La caída en socios no es mayor, pero la diferencia detectable es de 14 puntos. Falta medir la espera: no evaluable con estos registros (M2: los cierres de comanda no miden espera) |
| I3 faltantes | **Debilitada** | Compatible | Los faltantes existen antes y después. Diferencias por producto no evaluables por debajo de unos 28 puntos |
| X3 oficinas | **Debilitada** | Compatible | Sábado y domingo caen al menos lo mismo que entre semana, con diferencia detectable de 25 puntos |
| X3 tráfico general | **Compatible** | Compatible | Nada la contradice |
| X2 competidor | **Compatible** | Compatible | Nada la contradice |
| X2 frente a X3 general | **Indistinguibles** con estos registros | | Ambas predicen una caída sin concentración marcada, visible en el sensor |

**Ninguna explicación está apoyada.** Ninguna superó un contraste que discrimine frente a sus rivales.

### Observaciones que resolverían lo abierto

| Abierto | Observación | Qué separa | Costo |
|---|---|---|---|
| X2 frente a X3 | Investigación documental: directorios, avisos, reseñas fechadas de negocios cercanos, obras | Fecha de una apertura frente a una obra o cierre | Bajo; trabajo del equipo |
| X2 frente a X3 | Conteo de paso peatonal frente al local y en un punto de comparación | Paso igual con menos entradas, frente a menos paso | Medio; solo hacia adelante |
| I1 como contribución | Encuesta breve a socios inactivos sobre precio | Motivo declarado | Medio; requiere consentimiento |
| I2 servicio | Observación de la espera real en dos o más mañanas | Espera actual frente a la referencia | Medio; no reconstruye el pasado |
| Diferencias pequeñas por categoría | Más semanas de datos | Diferencias menores a 15 o 25 puntos | Tiempo |

## 6. Comparación con el evaluador, solo para auditoría

El documento 3 registra (E05) que el evaluador programó un competidor y una subida de precio, con unas 929 compras de junio atribuibles a la competencia y 254 al precio en la semilla original. El investigador no tiene esa información y no se usa para clasificar. Sirve para auditar:

- El procedimiento corregido mantiene vivos competidor y precio como contribución. Correcto.
- La primera versión descartaba el precio «como causa del inicio» por fecha. Con la ficha temporal, eso no se sostiene. El error lo detectó la revisión, no el procedimiento: falta una regla que lo hubiera impedido, y la sección 2, regla 6, la añade.
- Las diferencias en diferencias por producto no detectaron el efecto del precio. Si en SDSC el precio actúa sobre la decisión de visitar, ese contraste no podía verlo. El supuesto debe declararse.

Esta comparación no mide descubrimiento independiente: el equipo conocía los mecanismos de SDSC.

## 7. Lo que se entrega al dueño de esta fase

> «La caída de mayo aparece en todos los días, horas, productos y tipos de cliente que pudimos revisar, y también en el contador de la puerta. Eso la separa de un problema de registro o del clima. Con cuatro semanas de datos no podemos ver diferencias menores a unos 15 o 25 puntos entre grupos, así que no podemos descartar que algo afecte más a ciertos productos o clientes. La subida de precios de abril no basta para explicarla sola, pero pudo contribuir. Una baja de calidad o de servicio, faltantes o menos oficinas parecen menos probables, sin estar descartadas. Lo que más encaja es que llegó menos gente: porque abrió otra opción cerca o porque pasa menos gente por la zona. Con tus registros no podemos separarlas. Lo siguiente es buscar qué abrió o qué cambió alrededor, que es trabajo nuestro y no te cuesta nada.»

## 8. Errores que esta fase evita

| Error | Control |
|---|---|
| Quedarse con la primera explicación plausible | Cuatro familias y la alternativa que contradice a la favorita |
| Tomar la ausencia de significancia como homogeneidad | Diferencia mínima detectable junto a cada contraste |
| Descartar una causa por fecha sin declarar su retardo | Ficha temporal obligatoria |
| Confundir «causa única incompatible» con «sin efecto» | Estado separado como causa única y como contribución |
| Ver patrones en diferencias que son ruido | Prueba de heterogeneidad antes de interpretar una categoría |
| Ajustar la huella al resultado | Registro previo de la tabla de huellas |
| Concluir que el precio no influyó porque no hay efecto por producto | Declarar el supuesto de la técnica |
| Decirle al dueño más de lo que dice la tabla técnica | La devolución usa los mismos estados |
