# Adaptador para el primer ensayo de contratación en SDSC

Conecta la investigación de contratación con una sesión de SDSC (personal v2, perfil `contratacion_v2`). Está hecho solo con el contrato público, las condiciones de evaluación y las respuestas de GPT a las dudas. No se abrió el repositorio de SDSC, ni su evaluador, ni ninguna sesión real.

| Archivo | Qué hace |
| --- | --- |
| `sesion.py` | Habla con el servidor. Guarda cada petición y respuesta, sin la clave. No reenvía un avance sin ver antes si llegó |
| `adaptador.py` | Traduce el servidor al contrato de `CONTRATO.md` |
| `regla.py` | La regla sencilla contra la que se compara |
| `correr.py` | Corre una estrategia y deja `entrega.json`, las proyecciones, los informes y la bitácora |
| `simulado.py`, `medir.py` | Servidor de mentira hecho con el contrato, y la comparación sobre él. No validan nada |

## Correrlo

Python 3.10 o posterior y numpy. Lo corre GPT en su entorno: una sesión, una clave en `SDSC_CLAVE` y una carpeta nueva por estrategia (`buffalo`, `regla` o `mantener`).

```
python -m prototipos.contratacion.sdsc.correr DIRECCION carpeta buffalo
```

Buffalo tarda alrededor de medio minuto por negocio. Para ensayarlo sin tocar nada real, `python -m prototipos.contratacion.sdsc.simulado 1 8765` abre el servidor de mentira con la clave `clave-de-prueba`.

En cada carpeta queda:

| Archivo | Qué es |
| --- | --- |
| `entrega.json` | Lo que se manda a evaluar: conclusión, opción exacta, `miran`, `sensibilidad_miran`, `evidencia`, `datos_que_faltan`, proyecciones, gastos, versión del código y diario completo |
| `proyeccion_1.json`… | Lo que se esperaba, escrito con su huella antes de cada avance |
| `informe_1.md`… | Lo mismo, para leer |
| `bitacora.jsonl`, `respuestas/` | Cada petición y lo que contestó el servidor. No incluyen la clave |

Si se corta, se repite la misma orden con la misma carpeta y sigue donde iba. Con la carpeta sola se puede rehacer todo sin servidor.

## Criterio fijado antes del ensayo

- **Requisitos.** Versión 2 y perfil `contratacion_v2`. Si falta alguno, se detiene. Si el dueño no dio el pico, el costo del turno o el margen, la conclusión es `falta_evidencia` y no se gasta nada.
- **Opciones.** Solo las de `personal.opciones` y mantener. El objeto se devuelve tal como llegó.
- **Ventana.** El día completo de lunes a sábado, 52 cuartos de hora, de 7 a 20. No queda trabajo fuera. Los domingos no se modelan ni se comparan.
- **Registros.** Los 48 días de lunes a sábado más recientes; 24 si el pico cambió entre las dos mitades. Se dejan fuera los días con menos de la mitad de los tickets normales para ese día de la semana. No hay un mínimo universal de semanas: lo que se exige es que lo proyectado se distinga del ruido medido en ese negocio.
- **Costo.** Contratar cuesta `salario_hora_mxn × (fin − inicio)`. Después de probar, lo que muestre `nomina_extra` por hora programada, para todas las contrataciones que quedan por decidir. `costo_turno` solo fija la tolerancia.
- **Nómina.** Un día sin pago entre otros pagados es una inasistencia. Si en toda una prueba no hay ni un pago, es un dato que falta: se declara, se supone que trabajó los días programados y se conserva el costo previsto.
- **Dos rutas.** El ticket presencial pasa por la puerta, la fila, la caja y la barra. El pedido por app (`pago == "app"`) entra directo a la barra a la `hora` del registro.
  - Con entradas, fila, caja, tickets de más y días comparables se usan solo los presenciales. La barra carga con los artículos de los dos.
  - Los pedidos por app se toman como fijos: ninguno se gana ni se pierde por el cambio. Si variaron durante la aplicación, se dice y no se atribuye.
- **Unidades.** En la barra se cuentan tickets medios de las dos rutas. El tiempo por ticket es el tiempo por artículo del cronómetro multiplicado por los artículos por ticket.
- **Fotos del pico.** Doce por hora. La parte del pico que cubren los `se_van` se calcula con las filas que lleguen; con doce es todo.
- **Cuándo observar.** Contar el pico y cronometrar 3 o 6 días (5 puntos), si vale más de lo que cuesta. El sensor se pide siempre, porque sus 2 puntos no cuestan pesos y no quitan otra medición. Se guardan 3 puntos para contar después de aplicar.
- **Cuándo parar.** Cuando ninguna medición ni prueba ahorra más de lo que cuesta, contando la demora, sobre 78 días. Los puntos, los días y los avances son tres topes separados: lo que no cabe en alguno no se considera.
- **Prueba o aplicación.** Prueba alterna de 12 días solo si paga su costo. Si no, se aplica seguido hasta 24 días y se compara con los registros del mismo día de la semana.
- **Demanda que cambia.** Al aplicar seguido se descuenta del pico el 70 % de lo que variaron los tickets fuera del pico, y se suma un 2 % de duda. No protege de algo que solo ocurra en el pico.
- **Días especiales.** Semana Santa y los descansos obligatorios de México (`dia_especial`) no se usan como referencia ni se comparan. En los ensayos de marzo de 2027, la última semana bajaba sola y Buffalo lo tomaba como fracaso del cambio.
- **Espera.** Se descarta la opción que empeore la espera completa más de lo que el dueño acepta en la mitad o más de alguna explicación.
- **Aprendizaje.** Se supone que alguien nuevo rinde como los demás tras 18 días trabajados. Cada informe separa lo que daría al empezar de lo que daría después.
- **Quienes miran y siguen.** Se declara `"miran": "desconocido"` y no se toma como cero. En cada caso se calcula si cambiaría la decisión:
  - Cada modelo en pie propone cuántos podrían ser. Se reparten en seis tramos y en cada uno se decide otra vez con la misma regla. Si la decisión cambia entre dos tramos, ahí está el umbral; si no cambia, se dice que aguanta en todo el intervalo.
  - De cada tramo se informa cuántos comprarían con el cambio, cuántos vienen de los que hoy dejan la fila, cuántos tickets más cabrían después y los pesos por día. Un ticket se cuenta en un solo origen.
  - Se repite la decisión suponiendo que ninguno de ellos comprara.
  - Se dice qué conteo en la puerta lo pondría a un lado u otro del umbral y cuántos pesos valdría, y desde cuántos tickets se vería en las ventas.
  - Si no hay modelo o faltan datos del dueño, dice qué falta.
- **Conclusión.** `cambiar`, `conviene_mantener`, `nada_compensa`, `falta_evidencia` o `sin_modelo`. Las dos últimas no llevan opción. La entrega dice además `depende_de` (piezas y avisos que cambiarían la decisión), `piezas_revisadas`, `haria_falta`, `lo_distinguiria` y `etapas`.
- **Banco.** `banco.py` sortea negocios en SDSC, corre Buffalo por HTTP y calcula lo que de verdad habría dado cada opción. Semillas pares para ajustar, impares para medir.

## La regla sencilla

Usa los mismos datos, opciones y topes, y no simula.

1. Cuenta el pico tres días (3 puntos). Si ni la fila ni los pedidos pendientes llegan a 0.5 en promedio, mantiene. El umbral empezó en 2; se bajó porque en negocios propios era el que más favorecía a la regla.
2. Refuerza el puesto que más acumula. Si es la barra y el dueño dice que no cabe otra persona, mantiene.
3. Elige la opción publicada que cubre más horas del pico en ese puesto. A igual cobertura: mover un turno, luego reasignar (solo si en el otro puesto se acumula menos de 1), luego contratar por las horas que cuesten menos.
4. La aplica dos semanas seguidas y cuenta el pico (3 puntos).
5. La deja si los tickets de más pagan su costo y la espera no crece más de lo que acepta el dueño. Si no, mantiene. Si no lo pagan pero la espera bajó, mantiene con `falta_evidencia`: dos semanas no descartan a los clientes que tardan en volver.

Usa el mismo costo que Buffalo: por horas al elegir y el de la nómina al decidir. Cuenta solo tickets presenciales, con la misma corrección por cambios de demanda. La espera suma la fila entre los tickets presenciales y los pendientes entre todos.

## Qué permite distinguir el presupuesto

Lo más pequeño que se vería en las ventas del pico, con 2.5 desviaciones, y ventas que varían 1.2 veces lo que daría el puro azar:

| Tickets por pico | Dos semanas alternas (6 y 6 días) | 12 días seguidos contra 48 de registro | 24 días seguidos contra 48 de registro |
| --- | --- | --- | --- |
| 60 | 13 | 8 | 7 |
| 100 | 17 | 11 | 9 |
| 150 | 21 | 14 | 12 |

En los negocios de mentira un turno se paga con 3 a 5 tickets por día. **Con 28 días las ventas no pueden confirmar una contratación que apenas se paga, y alternar días lo empeora.** Por eso la decisión se apoya en la fila, los pendientes, los que se van y los tiempos, y las ventas sirven para descartar efectos grandes que no aparecen.

## Prueba en negocios propios

24 negocios de `simulado.py`. Los hizo el mismo autor con el mismo tipo de mecanismos que supone Buffalo, y se usaron para corregir fallos: **no valida nada ni anticipa el resultado en SDSC.**

GPT encontró tres supuestos falsos que el servidor de mentira compartía con el adaptador, y por eso ninguna prueba los vio. Ahora el servidor separa las causas de seis en seis: sin cambios, con pedidos por app, con contrataciones de 6 horas además de las de 4, y con las dos cosas. Los mismos negocios, con el código congelado antes (`faf6331`) y con el de ahora:

| | Exactas | Toleradas | Malas | No decide | Pesos por caso en 78 días, si se aplicara desde el primero | Pesos de observar |
| --- | --- | --- | --- | --- | --- | --- |
| Buffalo, antes | 14 | 0 | 6 | 4 | 61,233 | 600 |
| **Buffalo, ahora** | 22 | 0 | 1 | 1 | 81,110 | 806 |
| Regla, antes | 16 | 1 | 7 | 0 | 69,317 | 1,800 |
| **Regla, ahora** | 18 | 1 | 5 | 0 | 70,089 | 1,800 |
| Lo mejor posible | 24 | | | | 84,932 | |

**Qué decisiones cambiaron.** Buffalo, 9 de 24. La regla, 2 de 24.

| Negocios | Buffalo, antes | Buffalo, ahora | Regla |
| --- | --- | --- | --- |
| Sin cambios (0 a 5) | | Ninguna | Ninguna |
| Con pedidos por app (6 a 11) | 6 y 11: sin modelo | 6: contratar en caja. 11: mover un turno a barra. Las dos, la mejor | Ninguna |
| Con contrataciones de 6 horas (12 a 17) | 12 y 13: contratar 6 horas | 12 y 13: contratar 4 horas en el mismo puesto, la mejor | 13: de 6 a 4 horas |
| Con las dos cosas (18 a 23) | 18 y 20: sin modelo. 19, 21 y 22: contratar 6 horas | 18, 19, 21 y 22: contratar 4 horas, la mejor. 20: falta evidencia; lo mejor era mantener | 19: de 6 a 4 horas |

- El trato de los pedidos por app era lo grave: dejaba a Buffalo sin modelo en 4 de 12. El costo por turno le hacía elegir el turno largo del puesto correcto, que perdía de 8,000 a 14,000 pesos en el plazo.
- Suponer dos fotos por hora no cambió ninguna decisión en los seis negocios donde era lo único distinto: la cobertura ya se recalculaba con las filas recibidas.
- Buffalo sigue fallando en el 10: el dueño dice que en la barra no cabe otra persona, y sí cabe.
- Con 24 negocios, la diferencia con la regla no es concluyente.
- Corregido también en el servidor de mentira: vendía pan que nadie preparaba. GPT confirmó que todo lo que se vende se prepara.

- **Cuánto depende de quienes miran y siguen.** Dándole ese dato a Buffalo, la decisión cambió en 2 de 24: una mejoró y otra empeoró. Sin el dato, encontró un umbral en 5, y en los otros 19 la decisión aguanta en todo lo que los datos permiten.
- El umbral es del modelo. Que aguante en todo el intervalo no prueba que el modelo sea el correcto.

Detalle en `resultados/`.

## Lo que contestó GPT

| Duda | Respuesta | Qué se hizo |
| --- | --- | --- |
| Sensor | `entradas`, personas cada 5 minutos, con historial y sin delivery | Ya era así |
| `mover_turno`, `reasignar` | Turno nuevo completo y solo el tramo; `puesto` es el destino | Ya era así |
| Costo | Salario por hora por las horas de la opción | Corregido |
| Artículos y pedidos remotos | Todo se prepara; los remotos llevan `pago == "app"` | Corregido |
| Hora en `pos` | `HH:MM` | Ya era así |
| Lote | Lo prepara una persona; `minutos` es su duración, con error | Ya era así |
| `pico` | Doce fotos por hora | Corregido |
| `nomina_extra` | Una ausencia no deja fila | Ya era así; una nómina del todo vacía se declara |
| `personal.turnos` | Es el horario habitual; la asistencia real puede diferir | Sin corregir: ver abajo |
| `hasta` | Último día transcurrido | Ya era así |

## Otros supuestos del mismo tipo

El servidor de mentira los comparte con el adaptador, así que pasar las pruebas no dice nada de ellos.

**Probados aparte.** Se rompió cada uno en 8 de los negocios de desarrollo (0, 1, 5, 6, 9, 18, 21 y 23), sin tocar Buffalo ni la regla. Con el servidor sin romper, Buffalo elige lo mejor en los 8 y la regla en 6. Ocho negocios bastan para ver que algo importa, no para medir cuánto.

| Qué se supone | Qué se rompió | Buffalo elige lo mejor | La regla |
| --- | --- | --- | --- |
| El personal de siempre asiste a todos sus turnos | Nadie cubre el 5 % de los turnos | 5 de 8 | 5 de 8 |
| Cada cobro termina en un ticket | El 8 % de los cobros falla y ese grupo se va | 7 de 8 | 5 de 8 |
| Un lote de varios artículos se reparte por igual entre ellos | Hasta 3 artículos juntos, que tardan menos que por separado | 8 de 8 | 6 de 8 |
| `formados` no incluye a quien ya está pagando | Sí lo incluye | 8 de 8 | 6 de 8 |

- **Las faltas del personal habitual son el riesgo mayor.** El contrato no las publica, así que Buffalo compara con días en los que quizá faltó alguien. En un negocio dejó pasar unos 70,000 pesos y en otro se quedó sin modelo.
- El contrato avisa de que el cronómetro incluye cobros que fallan. Buffalo no sabe cuántos: la caja trabaja más de lo que dicen los tickets.
- No se corrigió ninguno. Son límites declarados, no ajustes hechos después de ver un caso.

**Sin probar:**

- Los pedidos por app no se pierden ni se retrasan si la barra se satura, y ninguno nuevo llega por atender más rápido. Si se perdieran, reforzar la barra valdría más de lo que dice Buffalo.
- La `hora` de un pedido por app es cuando entra a la barra. Si fuera la de entrega, la carga se correría unos minutos.
- Un artículo tarda lo mismo sea de app o presencial, y los artículos por ticket son los mismos en el pico que fuera de él.
- Un día en que el refuerzo trabajó solo parte del turno cuenta como un día con el cambio.
- Alguien nuevo rinde como los demás tras 18 días trabajados.
