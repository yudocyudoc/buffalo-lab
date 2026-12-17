# M4. Hipótesis rivales y huellas

[Serie de metodología](README.md) · [M3. Fechado](M3_REFERENCIA_Y_FECHADO.md) · [Diseño del piloto, sección 5](../06_DISENO_PILOTO.md)

**Propósito.** Para cada cambio fechado en M3, enumerar las explicaciones rivales, escribir antes del contraste qué huella dejaría cada una, contrastarlas con los datos y clasificar cada explicación como descartada, viva, apoyada o indistinguible de otra.

**Cuándo termina.** Cuando cada explicación tiene un estado con su evidencia, y cada par indistinguible tiene identificada la observación que lo separaría. Ese par pasa a M6.

**Ejemplo calculado.** [`scripts/huellas.py`](../../../scripts/huellas.py) sobre `datos/caso-01` de SDSC en 450abb1. Solo lee `datos/`.

**Advertencia sobre este ejemplo.** Las huellas de la sección 3 se escribieron en este documento después de calcular las tablas. El ejemplo ilustra el procedimiento, pero **no cumple el requisito de registro previo**. En un caso real, la tabla de huellas se registra con fecha antes de correr el script.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Cambios fechados de M3 con su rango | Lista de explicaciones rivales con autor |
| Hipótesis del dueño (M1) | Tabla de huellas registrada antes del contraste |
| Datos desagregados por dimensión | Estado de cada explicación con su evidencia |
| Evidencia documental fechada, si existe | Pares indistinguibles y la observación que los separaría |

## 2. Paso 1: enumerar explicaciones

Reglas:

1. **Siempre incluir** «no hubo cambio» y «falla de registro». M2 y M3 pueden haberlas descartado ya; se dejan anotadas con su evidencia.
2. **Incluir las del dueño** con su autor, sin darles prioridad.
3. **Cubrir cuatro familias:** instrumento (registro, medición), entorno (clima, calendario, zona, competencia), decisiones internas (precio, menú, personal, horario) y dinámica propia del sistema (servicio lento que erosiona el regreso, capacidad).
4. **Explicaciones combinadas** cuando dos pueden coexistir.
5. **Buscar la alternativa que contradiga a la favorita.** Si el equipo no encuentra ninguna, lo declara y anota qué familias revisó.

Para el cambio del 10 de mayo en el caso de Julia:

| ID | Explicación | Familia |
|---|---|---|
| R0 | Falla de registro | Instrumento |
| X1 | Clima o calendario | Entorno |
| X2 | Apertura de un competidor | Entorno |
| X3 | Menos gente en la zona: cierre de oficinas, obra, cambio de transporte | Entorno |
| I1 | Subida de precios del 19 de abril, con efecto retardado | Decisión interna |
| I2 | Deterioro de calidad o de servicio | Decisión interna o dinámica |
| I3 | Falta de producto o insumos | Operación |

## 3. Paso 2: escribir las huellas

Para cada explicación, qué debería verse en cada dimensión disponible. La pregunta guía es: si esta fuera la única causa, ¿dónde caería más y dónde nada?

| ID | Días | Franjas | Productos | Socios frente a no socios | Otras fuentes |
|---|---|---|---|---|---|
| R0 | Cualquiera | Cualquiera | Cualquiera | Igual | El sensor no cae |
| X1 | Días de lluvia o festivos | | | Más en ocasionales | Desaparece al ajustar por clima |
| X2 | Todos | Más en franjas en que compite | Más en café que en comida, si el competidor solo vende café | Más en ocasionales al principio | Sensor cae |
| X3 | **Solo o sobre todo entre semana**, si es población de oficinas | Mañana y comida | Todos | Más en quienes vienen por trabajo | Sensor cae |
| I1 | Todos | Todos | **Más en lo que subió de precio**, si el efecto es por producto | Más en sensibles al precio | Importe por ticket sube |
| I2 | Todos | Más en picos si es servicio | Más en bebidas preparadas | **Más en frecuentes**, que notan el cambio | Reseñas bajan, espera sube |
| I3 | Días de faltante | | **Concentrado en productos faltantes** | | Inventario en cero |

## 4. Paso 3: contrastar

Ventanas de cuatro semanas completas a cada lado del cambio: del 12 de abril al 9 de mayo y del 10 de mayo al 6 de junio. Se usa el POS, que no tiene falla en ese tramo. Para cada dimensión se prueba si el cambio difiere entre categorías, con una prueba de razón de verosimilitud en un modelo de Poisson con interacción periodo × categoría.

| Dimensión | Cambio por categoría | ¿Difiere entre categorías? |
|---|---|---|
| Día | Lunes a viernes −18.4 %, sábado −19.0 %, domingo −22.4 % | No (p = 0.86) |
| Franja | Entre −13.3 % (9 a 11) y −24.8 % (14 a 17) | No (p = 0.28) |
| Cliente | Socio −16.7 %, no socio −19.0 % | No (p = 0.61) |
| Pago | Efectivo −21.5 %, tarjeta −17.2 % | No (p = 0.23) |
| Artículo, unidades | Entre −8.0 % (latte de avena) y −26.0 % (té) | No (p = 0.51) |
| Reseñas | 4.21 estrellas antes (76), 4.29 después (59) | No bajan |
| Inventario | Avena, chocolate y té llegan a cero en ambos periodos | Faltantes previos al cambio, no nuevos |

**Precio, con diferencias en diferencias.** Del 22 de marzo al 18 de abril frente al 19 de abril al 9 de mayo, antes del cambio de mayo: las bebidas que subieron de precio pasan de 115.2 a 115.4 unidades diarias (+0.2 %); el resto, de 139.0 a 139.0 (+0.1 %). Sin diferencia (p = 0.97).

Límites del contraste: los cambios por categoría están sin ajustar por clima, y el 1 de mayo, festivo, cae en la ventana anterior. Las unidades de un mismo ticket no son independientes. Ninguno de los dos límites cambia la conclusión de homogeneidad, pero un análisis final debería ajustar por ambos.

## 5. Paso 4: clasificar

| ID | Estado | Evidencia |
|---|---|---|
| R0 | **Descartada** | El sensor, independiente de los folios, cae en la misma fecha (M3) |
| X1 | **Descartada como causa principal** | El cambio persiste con clima y calendario en el modelo (M3) |
| I1 | **Descartada como causa del inicio; contribución no descartada** | Prueba de aro: la fecha no coincide (M3). Diferencias en diferencias sin efecto por producto. Pero el efecto agregado del precio estimado en M3 va de −5.2 % a +2.4 %: no se puede descartar un efecto de algunos puntos que actúe sobre la frecuencia de visita y no sobre la elección de producto |
| I2 | **Debilitada** | Reseñas estables; la caída no es mayor en socios frecuentes |
| I3 | **Debilitada** | Los faltantes existen antes y después; la caída no se concentra en esos productos |
| X3 | **Debilitada en su forma de oficinas** | Fines de semana caen igual que entre semana. Sigue viva una pérdida general de tráfico en la zona |
| X2 | **Viva** | Compatible con una caída homogénea si el competidor atrae a todo tipo de cliente |
| X2 frente a X3 general | **Indistinguibles con estos datos** | Ambas predicen una caída homogénea en días, franjas, productos y clientes, visible en el sensor |

**Qué separaría X2 de X3 general:**

| Observación | Qué predice X2 | Qué predice X3 | Costo |
|---|---|---|---|
| Investigación documental: directorios de negocios, avisos, reseñas fechadas del competidor | Apertura cerca del 8 al 13 de mayo | Ninguna apertura; o una obra o cierre fechado | Bajo; trabajo del equipo |
| Conteo de paso peatonal frente al local y en un punto de comparación | Paso igual que antes, menos entradas | Paso menor | Medio; solo prospectivo, no reconstruye mayo |
| Encuesta breve a socios que dejaron de venir | «Voy a otro café» | «Ya no paso por aquí» | Medio; requiere consentimiento |

La primera es la más barata y se hace primero. Si no resuelve, el par pasa a M6 para decidir si vale la pena separarlo.

## 6. Comparación con el evaluador, solo para auditoría

El documento 3 registra (E05) que en el mundo sintético el evaluador programó un competidor y una subida de precio, con unas 929 compras de junio atribuibles a la competencia y 254 al precio en la semilla original. Esa información **no** la tiene el investigador y no se usa para clasificar. Sirve para auditar el método:

- El procedimiento mantuvo viva la competencia y no la descartó. Correcto.
- El procedimiento no pudo distinguir competencia de pérdida general de tráfico con los datos de la cafetería. Correcto: los registros no contienen esa información.
- El efecto del precio del orden de 254 sobre unas 5,765 compras (alrededor de 4 %) cae dentro del intervalo de M3 (−5.2 % a +2.4 %). El procedimiento no lo afirmó ni lo descartó. Correcto.
- Las diferencias en diferencias por producto no detectaron el efecto del precio. **Lección:** esa técnica supone que el precio actúa sobre la elección de producto. Si actúa sobre la decisión de visitar, deja una huella homogénea que se confunde con la de un competidor. Hay que declarar ese supuesto cuando se usa.

Esta comparación vale como desarrollo del método. No mide descubrimiento independiente, porque el equipo conocía los mecanismos de SDSC.

## 7. Lo que se entrega al dueño de esta fase

> «La caída de mayo afecta por igual a todos los días, horas, productos y tipos de cliente, y la vemos también en el contador de la puerta. Eso descarta un problema de registro, de clima, de un producto que faltó o de la calidad, que dejarían huellas más concentradas. La subida de precios de abril no coincide con la fecha, aunque no podemos descartar que haya restado algunos puntos. Lo que queda es que llegó menos gente: o porque abrió otra opción cerca, o porque pasa menos gente por la zona. Con tus registros no se pueden separar. Lo siguiente es buscar qué abrió o qué cambió en la zona alrededor del 10 de mayo, que es trabajo nuestro y no te cuesta nada.»

## 8. Errores que esta fase evita

| Error | Control |
|---|---|
| Quedarse con la primera explicación plausible | Lista con cuatro familias y la alternativa que contradice a la favorita |
| Ver patrones en diferencias que son ruido | Prueba de heterogeneidad antes de interpretar una categoría |
| Ajustar la huella al resultado | Registro previo de la tabla de huellas |
| Concluir que el precio no influyó porque no hay efecto por producto | Declarar el supuesto de la técnica |
| Declarar una causa porque es la única «viva» | Indistinguibilidad explícita con la observación que separaría |
