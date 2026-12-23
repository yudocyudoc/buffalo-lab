# Prototipo: ¿me conviene contratar para las horas pico?

Primera investigación de Buffalo de principio a fin: pregunta del dueño, cuenta rápida, modelos rivales, dato que cambiaría la decisión, proyección fijada, prueba, comparación y revisión. Sin modelo de lenguaje. No usa ni modifica el motor de `prototipos/inferencia/`.

```powershell
python -m pip install numpy
python -m prototipos.contratacion.investigar 104 carpeta            # hasta fijar la proyección
python -m prototipos.contratacion.investigar 104 carpeta --probar   # prueba, comparación y revisión
python -m unittest tests.test_contratacion -v
```

El número es la semilla de un negocio sintético. Un caso tarda unos 20 segundos.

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
- **Quien mira la fila y no entra no deja registro.** Quien entra y se cansa deja una entrada sin ticket.
- **Las llegadas no se conocen.** Para cada explicación se calcula cuántas harían falta para producir los tickets observados.
- **Mediano plazo aparte** (`regreso.py`): espera percibida y clientes activos, por días. No se ha medido y se informa como hipótesis, entre dos extremos.

### Comprobación

`comprobar.py` lo compara con una simulación grupo por grupo (`eventos.py`), 400 días en 8 situaciones, con los mismos parámetros. Cifras del pico, en `resultados/modelo_contra_eventos.json`:

| Situación | Ventas perdidas, grupo por grupo | Este modelo | Capacidad como simple tope |
| --- | --- | --- | --- |
| Holgado | 1.9 | 1.1 | 0.1 |
| Caja casi al límite | 8.1 | 8.9 | 0.1 |
| Dos cajas casi al límite | 5.8 | 5.7 | 0.1 |
| Caja rebasada | 24.0 | 29.1 | 18.2 |
| Barra rebasada | 23.9 | 29.3 | 20.5 |

Las ventas salen con una diferencia de entre −7 % y +1 %. Con la capacidad rebasada exagera la pérdida entre 15 % y 24 %. Por eso «cuánta fila añade el azar» es un parámetro con rango, y toda comparación con lo medido lleva un 25 % de margen por error del modelo.

Tratar la capacidad como un tope, `min(capacidad, lo que hay)`, no sirve para esta pregunta: cerca del límite dice que no se pierde nadie.

## El recorrido

| Paso | Qué hace | Archivo |
| --- | --- | --- |
| Cuenta rápida | Ventas que hay que recuperar para pagar el turno, frente a lo máximo que otra persona podría cobrar. Cierra sola si ni el máximo alcanza | `cuenta.py` |
| Modelos rivales | Frena la caja; frena la barra por falta de manos; frena la barra por equipo o espacio; casi no se pierde a nadie. Cada uno dice qué lo haría caer | `modelos.py` |
| Opciones | No hacer nada, mover a alguien de puesto, mover un turno flojo al pico, contratar para caja o para barra | `modelos.py` |
| Dato que cambiaría la decisión | Simula qué mostraría cada fuente en cada rival, cuánto quedaría por perder y si eso paga su costo. Dice si resuelve, reduce o sirve de poco | `decidir.py` |
| Proyección | Se escribe con su huella antes de la prueba. `--probar` se niega a seguir si cambió | `investigar.py` |
| Comparación y revisión | Dice qué rival no sostuvo su proyección. Si nada encaja, retira primero lo que alguien dijo y nadie comprobó | `investigar.py` |

**Cómo decide.** Para cada opción calcula cuánto se dejaría de ganar por día si la verdad fuera otra, y se queda con la que menos pierde en el peor rival. Un rival no pesa menos por aparecer en pocos candidatos. Si no hacer nada pierde menos de una cuarta parte del turno, gana no hacer nada. No son probabilidades.

## Un caso completo

[`resultados/caso_104/`](resultados/caso_104/) es la primera semilla desde 100 en la que Buffalo recomendaba contratar. La proyección se publicó en un commit antes de correr la prueba.

1. Contratar exige recuperar de 6 a 8 tickets diarios de 74.
2. Midió 12 grupos por pico que miran y siguen de largo, casi nadie formado y 7 pedidos pendientes. Frena la barra.
3. Quedaban dos explicaciones con decisiones opuestas: faltan manos, o no cabe nadie más. El dueño no sabía cuál.
4. Propuso probar dos semanas antes de contratar. Los pendientes no bajaron y los tickets no subieron. **Decisión: no contratar.**

En la verdad de ese negocio se iba el 22 % en el pico y otra persona no recuperaba a nadie: el límite era el equipo.

## Medición

Código congelado en `ea16759`. 48 negocios nuevos (500 a 547), medidos una sola vez y sin corregir después; detalle en `resultados/medicion_500_547.jsonl`. **Los generó el mismo autor que el modelo: esto no valida nada.** Después solo cambió la redacción de los informes.

| Capacidad | Resultado |
| --- | --- |
| Describir | Comparar entradas con tickets se equivoca en más de 5 grupos por día en 33 de 48 |
| Detectar cambios | Ve 1 cambio en 48 negocios donde no hubo ninguno. No se probó con cambios reales |
| Nombrar lo que frena | Deja solo el verdadero en 13, lo conserva entre varios en 33 y lo descarta en 2 |
| Elegir evidencia | 1.8 observaciones y 628 pesos por caso. No se comparó con otro orden de pedirlas |
| Decidir | Tabla siguiente |

Buena decisión: deja de ganar menos de una cuarta parte del costo del turno frente a la mejor opción.

| Quién decide | Buenas, de 48 | Deja de ganar por día, en promedio |
| --- | --- | --- |
| Buffalo | 46 | 23 pesos |
| Regla sencilla: contar la fila tres picos y reforzar donde haya más | 40 | 72 |
| No hacer nada nunca | 25 | 403 |
| Entradas menos tickets | 16 | 346 |
| Contratar para caja sin investigar | 8 | 423 |

- **La ventaja sobre la regla sencilla no es concluyente.** En los casos donde difieren, 7 favorecen a Buffalo y 1 a la regla.
- **Las 39 decisiones que dio por firmes fueron buenas.** En 27 seguían en pie varias explicaciones, y todas llevaban a lo mismo.
- **Contratar fue lo mejor en 7 negocios.** En otros 14 también compensaba, pero mover un turno o a alguien de puesto dejaba más. Depende de cómo se generaron: en 23 de los 48 había un turno que se podía mover.
- **La prueba no cambió para bien ni para mal el total:** 46 antes y 46 después. De las 28 explicaciones falsas que llegaron a ella, cayeron 14. Los tickets cayeron en lo proyectado en 26 de 29.
- **Los dos fallos:** en 522 propuso contratar cuando pasar a alguien de la barra a la caja rendía 151 pesos más; en 529 se quedó sin modelos y recomendó no cambiar nada, cuando mover un turno valía 913 pesos por día.

## Qué dice contar la fila

`fila.py`, 400 negocios al azar con distinta afluencia, personal, ritmo, paciencia y errores al contar (`resultados/que_dice_la_fila.json`):

- **Dice dónde frena:** acierta en 84 %, y en 95 % si un puesto está claramente más cargado que el otro. Se sostiene con poca y mucha afluencia (81 % y 87 %).
- **No dice cuánta gente se va.** Con la misma fila, de 4 a 8 esperando, se pierde entre el 2 % y el 26 %, según la paciencia. Hay que contar a los que se van.

## Límites

- **Dos semanas de prueba apenas ven el efecto en ventas.** En el caso 104 solo distinguirían 12 tickets diarios, y contratar se paga con 6 a 8. Por eso también cuenta los que se van y los pendientes.
- **Una prueba así no muestra si los clientes regresan más.** Eso se mira a los 3 y 6 meses, con una línea base tomada antes.
- **Los rangos de partida y los umbrales son juicio**, no medición.
- **Si quedan muy pocos candidatos, deja de buscar** y dice que ningún modelo encaja, aunque pudiera haberlo (529).
- **Fuera del modelo:** mesas, inventario, recomendación entre clientes, quien cobra y prepara a la vez, y la compra de equipo como opción.
- **La demanda del pico se toma como fija** en lo inmediato y a corto plazo.
