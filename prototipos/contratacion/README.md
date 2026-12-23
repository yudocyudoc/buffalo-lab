# Prototipo: ¿me conviene contratar para las horas pico?

Primera investigación de Buffalo de principio a fin: pregunta del dueño, cuenta rápida, modelos rivales, dato que cambiaría la decisión, proyección fijada, aplicación, comparación y revisión. Sin modelo de lenguaje. Usa las piezas de la biblioteca de `prototipos/inferencia/` sin modificarlas.

> **La decisión cambió después de medir.** Las cifras de «Medición» y el caso 104 son de `20b9257`, que no contaba a los clientes que vuelven al decidir. La versión actual sí los cuenta y tiene su propia medición, más abajo: contrata de más.

```powershell
python -m pip install numpy
python -m prototipos.contratacion.investigar 104 carpeta             # hasta fijar la primera proyección
python -m prototipos.contratacion.investigar 104 carpeta --aplicar   # aplica lo fijado, compara, revisa y fija lo siguiente
python -m unittest tests.test_contratacion -v
```

El número es la semilla de un negocio sintético. Un caso tarda unos 20 segundos. `--aplicar` se repite hasta que no quede nada por aplicar. Lo que hace falta para conectar otro negocio está en [CONTRATO.md](CONTRATO.md).

## El modelo del día

```mermaid
flowchart LR
    A[Llegan grupos] --> B[(Grupos en caja)]
    A -. ven la fila y siguen de largo .-> X[No entran]
    B --> C[Cobro] -- × pedidos por grupo --> E[(Pedidos en barra)]
    B -. se cansan .-> D[Abandonan]
    E --> F[Preparación] --> G[Entregados]
    H[Manos en caja] -.-> C
    I[Manos, equipo y espacio en barra] -.-> F
```

- **Dos acumulaciones, con unidades distintas:** grupos en caja y pedidos en barra. Las personas solo aparecen al comparar con el sensor de entradas.
- **La capacidad limita las ventas.** Más manos en caja pueden pasar la congestión a la barra.
- **Hay fila aunque en promedio sobre capacidad**, porque la gente llega de forma irregular. La salida de cada stock se satura con lo acumulado. La idea es de [Wang, Tipper y Banerjee (1996)](https://ieeexplore.ieee.org/abstract/document/497901/) y la curva, de [Sakasegawa (1977)](https://link.springer.com/article/10.1007/BF02532775).
- **Quien mira la fila y no entra no deja registro.** Decide por los grupos formados y los pedidos que nadie ha empezado. Contar también los empezados hacía creer que otra persona recupera clientes donde casi nadie espera, y Buffalo contrataba de más. Quien entra y se cansa deja una entrada sin ticket.
- **Las llegadas no se conocen.** Para cada explicación se calcula cuántas harían falta para producir los tickets observados.
- **Los clientes que vuelven entran en la decisión** (`clientes.py`): la espera del día alimenta las piezas `espera_aleja` y `recomendacion` de la biblioteca, con sus ecuaciones y sus rangos. Cada modelo supone una reacción distinta, incluida la de que nadie cambie sus visitas.

### Comprobación

`comprobar.py` lo compara con una simulación grupo por grupo (`eventos.py`), 400 días en 8 situaciones, con los mismos parámetros. Cifras del pico, en `resultados/modelo_contra_eventos.json`:

| Situación | Ventas perdidas, grupo por grupo | Este modelo | Capacidad como simple tope |
| --- | --- | --- | --- |
| Holgado | 1.5 | 0.8 | 0.0 |
| Caja casi al límite | 7.8 | 8.4 | 0.0 |
| Dos cajas casi al límite | 5.5 | 5.3 | 0.0 |
| Caja rebasada | 23.6 | 28.9 | 18.1 |
| Barra rebasada | 22.1 | 27.3 | 19.1 |

Las ventas salen con una diferencia de entre −7 % y +1 %. Con la capacidad rebasada exagera la pérdida entre 15 % y 25 %. Por eso «cuánta fila añade el azar» es un parámetro con rango, y toda comparación con lo medido lleva un 25 % de margen por error del modelo.

Tratar la capacidad como un tope, `min(capacidad, lo que hay)`, no sirve para esta pregunta: cerca del límite dice que no se pierde nadie.

**En OpenModelica.** `modelica/Jornada.mo` tiene las mismas ecuaciones, escritas aparte y resueltas con otro método. En 68 situaciones (las 8 de arriba y 60 al azar), las ventas del día difieren como mucho 0.1 grupos, menos del 0.1 %, y la diferencia baja al afinar el paso. Las cuentas están bien hechas. Esa comparación es anterior a dos cambios, los pedidos por app y que quien mira la barra solo cuente los pedidos sin empezar; `Jornada.mo` ya lleva el segundo, pero no se ha vuelto a correr. Eso no dice que el modelo se parezca a un negocio; para eso está la tabla de arriba.

```powershell
python -m prototipos.contratacion.modelica.comparar ruta\a\omc.exe salida.json
```

## El recorrido

| Paso | Qué hace | Archivo |
| --- | --- | --- |
| Cuenta rápida | Ventas que hay que recuperar para pagar el turno, frente a lo máximo que otra persona podría cobrar. Si ni el máximo alcanza, contratar deja de compararse | `cuenta.py` |
| Modelos rivales | Frena la caja; frena la barra por falta de manos; frena la barra por equipo o espacio; casi no se pierde a nadie. Cada uno dice qué lo haría caer | `modelos.py` |
| Opciones | No hacer nada, mover a alguien de puesto, mover un turno flojo al pico, contratar para caja o para barra | `modelos.py` |
| Seguir o parar | Cuánto vale cada medición y cada prueba, frente a actuar ya | `decidir.py` |
| Proyección | Se escribe con su huella antes de aplicar nada. `--aplicar` se niega a seguir si cambió | `investigar.py` |
| Comparación y revisión | Qué explicación se sostiene, cuál se corrige y cuál cae. Si lo ocurrido lleva a otro cambio, ese también se proyecta y se sigue | `investigar.py` |
| Clientes que vuelven | Pesos de cada opción en todo el plazo, con los que vuelven o dejan de volver por la espera | `clientes.py` |
| Revisión obligatoria | Antes de cerrar enciende cada pieza de la biblioteca en su rango y vuelve a decidir | `revision.py` |

### Cómo decide

Todo se cuenta en pesos sobre un mismo plazo, 78 días de trabajo si el dueño no dice otro. Para cada opción calcula cuánto se dejaría de ganar si la verdad fuera otra, y se queda con la que menos pierde en el peor rival. Un rival no pesa menos por aparecer en pocos candidatos. Si seguir como se opera ahora pierde menos de una cuarta parte del turno por día, no se cambia nada. No son probabilidades.

**Por etapas.** Un cambio se aplica con un día de revisión y un corte de tickets, elegidos para perder lo menos posible en el rival peor. Antes de ese día no se quita por falta de ventas, salvo que alguien haya contado y la espera no bajara, o que quitarlo ya no pueda costar más de lo tolerado. Quitarlo ese día es prudencia: no prueba que nadie fuera a volver.

**Nada queda fuera en silencio.** `revision.TRATO` dice qué se hace con cada pieza. Si encender una cambia la decisión, si no se pudo evaluar o si falta en esa lista, no pueden salir en firme `nada_compensa` ni `conviene_mantener`: sale `falta_evidencia`, con `depende_de`. Lo mismo pasa con quienes miran y siguen de largo y con una demanda que se mueve por su cuenta.

La conclusión es una de cinco:

| Conclusión | Quiere decir |
| --- | --- |
| `cambiar` | Un cambio compensa |
| `conviene_mantener` | En el pico casi no se pierde a nadie |
| `nada_compensa` | Puede que se pierdan ventas, pero ningún cambio paga lo que cuesta |
| `falta_evidencia` | Hay modelos, pero llevan a decisiones distintas y ninguna medición disponible paga su costo |
| `sin_modelo` | Ningún modelo reproduce lo observado. **No recomienda nada** y dice qué no cuadra |

### Cuándo deja de investigar

Compara dos caminos en pesos del plazo que queda:

- **Actuar ya**, mirar los tickets de las primeras 24 jornadas, que no cuestan nada, y corregir si hace falta.
- **Investigar primero**: pagar a quien observa, perder los días que tarda y, en una prueba, el sueldo y el aprendizaje de quien se contrata.

Una medición se hace si ahorra dinero en la explicación más desfavorable **y** en el promedio de todas. Observar va antes que probar. Cuando nada ahorra, para.

### Un solo criterio al comparar

La versión anterior usaba dos: la proyección fallaba si varias medidas caían fuera de sus bandas, y la explicación seguía en pie si alguna versión suya encajaba con un margen más ancho. **Se contradecían:** en las semillas 500 a 547, de 18 explicaciones que no sostuvieron su proyección, 10 siguieron en pie, en 9 de 29 pruebas. El caso 538 era uno.

Ahora hay una definición de ruido y un umbral. Antes de aplicar, cada explicación dice en qué parte de sus versiones encajaría el resultado si fuera cierta. Después:

- **Se sostiene** si encaja en al menos esa parte.
- **Cae** si encaja en menos y a otra no le pasa. No vuelve.
- **Se corrige** si el resultado sorprende a todas: no sirve para elegir entre ellas, y quedan solo las versiones que lo reproducen. También se retira lo que el dueño dijo y nadie comprobó.
- Si ninguna versión lo reproduce, es `sin_modelo`. Un cambio que ya está dando dinero se deja puesto.

## Un caso completo

[`resultados/caso_104/`](resultados/caso_104/). La proyección se publicó en el commit `20b9257`, antes de aplicar nada. Es un caso ya visto durante el desarrollo.

1. Contratar exige recuperar de 6 a 8 tickets diarios de 74.
2. Cronometró un día: 1.6 minutos por pedido. Frena la barra. Quedaban en pie que falten manos, que no quepa nadie más o que casi no se pierda a nadie.
3. Ni contar la fila ni probar dos semanas pagaban lo que cuestan. Propuso contratar para barra, seguir los tickets y corregir.
4. En 24 días los tickets subieron 0.4. **Conclusión: ningún cambio compensa.** En la verdad de ese negocio el límite era el equipo.

Ese camino supone que terminar una contratación no cuesta nada. Si cuesta, hay que decirlo en `costo_deshacer`.

## Medición

Código congelado en `20b9257`, con el [criterio escrito antes](resultados/criterio_700_795.md). 96 negocios nuevos (700 a 795), medidos una sola vez y sin corregir después; detalle en `resultados/medicion_700_795.jsonl`. **Los generó el mismo autor que el modelo: esto no valida nada.**

| Quién decide | Exactas | Toleradas | Malas | No decide | Pesos netos por caso en 78 días |
| --- | --- | --- | --- | --- | --- |
| Buffalo | 72 | 6 | 5 | 13 | 26,365 |
| Versión anterior | 76 | 6 | 3 | 11 | 21,653 |
| Regla sencilla: contar la fila tres picos y reforzar donde haya más | 74 | 8 | 14 | 0 | 23,755 |
| Buffalo sin medir nada | 18 | 11 | 55 | 12 | 3,378 |
| No hacer nada nunca | 34 | 11 | 51 | 0 | 0 |
| Contratar para caja sin investigar | 12 | 0 | 84 | 0 | −3,459 |
| Lo mejor posible, sabiéndolo desde el primer día | 96 | | | | 29,042 |

Los pesos ya descuentan observar, probar, la demora, el aprendizaje y los cambios que hubo que corregir. «No decide» son 12 `falta_evidencia` y 1 `sin_modelo`: no cuentan como aciertos.

- **Frente a la regla sencilla:** 2,610 pesos más por caso (intervalo del 95 %: 882 a 4,338). Acierta lo exacto tantas veces como ella; la ventaja viene de equivocarse menos. La regla no corrige después de aplicar, y Buffalo sí.
- **Frente a su versión anterior:** 4,711 más (2,950 a 6,472), **aunque aquella acertaba lo exacto un poco más a menudo.** Investigaba más de lo que valía la pena: una prueba en 59 de 96 negocios, que cambió la decisión en 6.

### Cuánto vale investigar

| | Resultado en 96 negocios |
| --- | --- |
| Medir (cronometrar, contar la fila o a los que se van) | 1.3 mediciones y 2.8 días por caso. Cambió la primera decisión en 67. Con demora y correcciones costó 1,157 pesos y dejó 310 por día: se recupera en 4 días |
| Probar dos semanas antes de aplicar | 6 pruebas. Cambiaron la decisión en 1. **Ninguna pagó su costo:** en promedio perdieron 5,217 pesos frente a no hacerlas |

- **Por qué no pagan las pruebas:** aplicar el cambio y mirar los tickets enseña casi lo mismo y no cuesta. Eso vale mientras deshacerlo sea barato.
- **Lo que esto no mide.** Los negocios y el modelo comparten autor. Una prueba casi no puede descubrir aquí que el modelo está equivocado, y ese puede ser su mayor valor con un dueño real. **No se sigue que experimentar no sirva.**

### Según el plazo

Las semillas 700 a 747, con el plazo que fijaría el dueño:

| Plazo, en días de trabajo | Mediciones por caso | Pruebas en 48 negocios | Se recupera en | Pesos frente a la regla sencilla |
| --- | --- | --- | --- | --- |
| 26 | 1.25 | 0 | 2 días | +1,229 (147 a 2,311) |
| 78 | 1.33 | 5 | 5 días | +3,147 (−22 a 6,317) |
| 156 | 1.46 | 11 | 7 días | +5,077 (−1,456 a 11,609) |

Con más plazo investiga más, como debe. Las 16 pruebas perdieron dinero también aquí. Con 48 negocios, la ventaja sobre la regla solo es clara a 26 días.

### Si terminar una contratación cuesta

Con 30 turnos de costo por deshacerla, en las semillas 500 a 547 (ya de desarrollo), hizo 10 pruebas en vez de 7. Pagó una de las 10. Frente a la regla sencilla ganó 4,428 pesos más por caso; sin ese costo, 4,614. Que contratar sea más difícil de deshacer hace que pruebe un poco más, pero no cambia el resultado de fondo.

### Coherencia

- Ninguna explicación que cayó siguió en pie. En la versión anterior, en estos mismos negocios, 21 de 41.
- La verdadera cayó por error en 3 de 82 comparaciones y las falsas cayeron en 42 de 146.
- Al final la verdadera seguía en pie en 89 de 96, sola en 24.

### Clientes que regresan

En esa versión, si la espera alejara clientes en el extremo más fuerte que se supuso, la decisión sería otra en 23 de 96, y no se usaba para decidir. Ese era el error que se corrigió después.

## Medición de la versión actual: contrata de más

`da01874` en SDSC, 40 negocios sorteados (semillas impares 1001 a 1079) que no se usaron para ajustar, corridos una vez. En unos la espera afecta el regreso y en otros no. Detalle en [`sdsc/resultados/medicion_1001_1079.jsonl`](sdsc/resultados/medicion_1001_1079.jsonl).

| | Buffalo | Regla sencilla | No hacer nada |
| --- | --- | --- | --- |
| Decisión buena, o casi igual de buena | 27 | 36 | 34 |
| Contrató de más, con pérdida | 9 | 0 | 0 |
| Dejó pasar un cambio que convenía | 3 | 4 | 6 |
| Contrató, pero no la mejor opción | 1 | 0 | 0 |
| Pesos por caso en 91 días, con lo que costó probar | −1,661 | +88 | 0 |

- Frente a no hacer nada: entre −4,294 y +1,308 pesos por caso (intervalo del 95 %). Frente a la regla: −1,749 (−4,250 a +1,064). No está probado que sea peor, y tampoco hay señal de que sea mejor.
- **En el ajuste parecía resuelto:** 0 de 19 contrataciones de más y 2,922 pesos por caso. No se sostuvo.
- 8 de las 9 contrataciones de más ocurrieron donde a la gente casi no le importa esperar. Donde le importa como en SDSC sin tocar (13 negocios), ganó 3,799 por caso y la regla 0.
- En 14 de sus 15 contrataciones la decisión dependía de cuántos miran la fila y siguen de largo, que nadie contó.
- Los pesos suponen que lo contratado se queda los 91 días. Si se respeta la revisión acordada, la pérdida sumada de esas 15 contrataciones baja de 60,949 a cerca de 29,000; es una estimación.
- Dijo «nada compensa» en firme en 10 negocios y se equivocó en 2.

## Qué dice contar la fila

`fila.py`, 400 negocios al azar con distinta afluencia, personal, ritmo, paciencia y errores al contar (`resultados/que_dice_la_fila.json`):

- **Dice dónde frena:** acierta en 84 %, y en 95 % si un puesto está claramente más cargado que el otro. Se sostiene con poca y mucha afluencia (81 % y 87 %).
- **No dice cuánta gente se va.** Con la misma fila, de 4 a 8 esperando, se pierde entre el 2 % y el 26 %, según la paciencia. Hay que contar a los que se van.

## En otro mundo: SDSC

[`sdsc/`](sdsc/README.md) conecta esta investigación con las sesiones de SDSC, con sus topes de puntos, días y avances. Para eso el código cambió después de medir en `20b9257`:

- Compara solo las opciones que publica el negocio, si las publica, con el costo de cada una, y respeta los límites que ponga.
- Admite pedidos que van directo a la barra sin pasar por la fila ni la caja, como los de una app. Si no los hay, nada cambia.
- Descuenta los cambios de demanda ajenos a lo aplicado cuando el negocio los informa.
- Al calcular lo que vale seguir un cambio, si ningún modelo explica lo ocurrido, supone que se queda solo si da dinero. Antes suponía que se quedaba siempre.
- Si nadie contó a quienes miran y siguen de largo, calcula desde cuántos cambiaría la decisión (`puerta.py`).

En 16 de los 96 negocios medidos (700 a 715), el código actual termina con la misma decisión y los mismos pesos que el congelado. No se volvió a medir con negocios nuevos.

## Límites

- **Contratar se trata como algo que se puede deshacer** a las cuatro semanas, sin costo si no se dice otro.
- **El caso 708 se quedó sin modelo** porque el rango de partida no admite preparar un pedido en menos de 0.4 minutos, y ahí eran 0.35. No se corrigió después de medir.
- **Los tickets apenas ven efectos pequeños.** En el caso 104, 24 días distinguían unos 6 tickets diarios, y contratar se paga con 6 a 8.
- **Cuánto aleja la espera no se ha medido en ningún negocio real.** Se recorre un rango amplio, y a menudo ni 78 días de tickets lo separan con claridad.
- **Los rangos de partida y los umbrales son juicio**, no medición.
- **Fuera del modelo:** mesas, inventario, quien cobra y prepara a la vez, y la compra de equipo como opción.
- **La demanda del pico se toma como fija** en lo inmediato y a corto plazo.
