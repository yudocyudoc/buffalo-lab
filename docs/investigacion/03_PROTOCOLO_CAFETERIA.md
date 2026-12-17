# 3. Protocolo de investigación · La cafetería de Julia

[Metodología](README.md) · [Métodos](02_METODOS_Y_TECNICAS.md) · [Auditoría](04_TRANSPARENCIA_Y_AUDITORIA.md) · [Conversación con la dueña](05_EXPERIENCIA_PROPIETARIO.md)

**Estado.** Caso didáctico retrospectivo, abierto y sintético. Esta edición documenta el diseño y recoge hallazgos comunicados en exploraciones previas. No registra una ejecución nueva, una auditoría concluida ni una prueba ciega. Las cifras permiten discutir el razonamiento. Para presentarlas como verificadas se necesita la evidencia indicada en el documento 4.

**Origen.** [SDSC, caso 01, revisión 450abb1](https://github.com/yudocyudoc/SDSC/tree/450abb1e07e2d1f3e00b84422b6bd171a63d7722/datos/caso-01). Las fechas de 2027 pertenecen al mundo simulado. Este caso es independiente del [corte A reservado](../CORTE_VERTICAL_A.md). No emplea entregas ni consume el presupuesto de aquel protocolo.

## I. Conversación inicial

> «En junio vendimos menos. A veces veo fila. Podría pasar a una barista a cobrar o invertir en publicidad. ¿Qué conviene hacer?»

Julia es ficticia. El equipo conduce una conversación breve sobre qué vio, desde cuándo, qué desea recuperar, qué consecuencias quiere evitar y qué registros existen. De sus respuestas retiene tres objetivos distintos. Recuperar compras, cuidar el tiempo de entrega y determinar si la intervención se paga. Julia no tiene que explicar qué causó el problema.

### Preguntas que asume el investigador

1. ¿Bajaron las compras, el dinero cobrado o la cobertura del registro?
2. ¿Cuándo cambió la actividad y qué parte excede la variación habitual?
3. ¿Cambió el tráfico, la frecuencia de visita o la capacidad de completar pedidos?
4. ¿Mover personal reduce el tiempo completo o traslada el trabajo pendiente?
5. ¿Qué medida es defendible y qué resultado justificaría revertirla?

Son preguntas relacionadas. Identificar una falla informática no resuelve el problema de atención. Demostrar una mala reasignación no explica por sí mismo la caída previa.

## II. Mínimo de evidencia y primera intervención del equipo

| Pregunta | Para empezar | Si falta |
|---|---|---|
| ¿Dónde se atasca el trabajo? | Relato de una jornada y secuencia de tareas | El investigador observa un turno autorizado y devuelve un dibujo corregible. |
| ¿Cuántas compras hay? | Folio estable y fecha, con otra fuente para revisar cobertura | Reportar comprobantes observados. Pedir acceso autorizado a cierres, sin solicitar reconstrucción manual. |
| ¿Cuánto dinero se perdió? | Importes, devoluciones, descuentos y conciliación independiente | Informar monto registrado y escenarios de valoración. Evitar afirmar ingreso perdido. |
| ¿Cuándo cambió la operación? | Días comparables a ambos lados, horarios, calendario y contexto | Acotar la fecha o dejarla abierta. No convertir la primera observación en inicio del fenómeno. |
| ¿Se van los clientes? | Identificadores seudónimos estables y cobertura temporal conocida | Estudiar visitas agregadas. Para recurrencia, proponer una muestra consentida independiente. |
| ¿Conviene intervenir? | Acción precisa, referencia, daño admisible, capacidad y costo | Limitar la recomendación a lo que pueda evaluarse. No inferir rentabilidad desde tiempo ahorrado. |

El equipo obtiene y transforma los registros autorizados. Si el local solo dispone de cortes de caja, el alcance inicial será más pequeño. La falta de registros origina una tarea de investigación del equipo, no una nueva obligación cotidiana del establecimiento.

## III. Reconstruir las compras antes de explicar su caída

Una fila del POS representa una línea de venta. Una comanda representa una bebida. Para el recuento se toman folios distintos, se comprueba si el mismo folio cambia de fecha y se cuentan una sola vez los que aparecen en ambas fuentes.

**Antecedente E01.** Recuento descrito en los análisis previos, por ventanas completas de 14 días.

| Periodo | POS | Solo comandas | Unión | Entradas del sensor |
|---|---:|---:|---:|---:|
| 5–18 abril | 2,747 | 7 | 2,754 | 2,715 |
| 24 mayo–6 junio | 2,132 | 7 | 2,139 | 2,070 |
| 7–20 junio | 1,897 | 257 | 2,154 | 2,110 |
| 21 junio–4 julio | 1,996 | 1 | 1,997 | 1,934 |

La primera ventana es una referencia anterior. Las últimas tres son consecutivas. La caja registra una caída de 11.0 % entre las dos ventanas centrales, mientras la unión sube 0.7 %. Después la caja recupera 5.2 % y la unión baja 7.3 %. Esto basta para cuestionar una decisión basada en el POS aislado.

**Antecedente E02.** Al comparar 4–31 de mayo con 1–28 de junio, faltan 517 tickets en la comparación de caja. La cobertura diferencial explica 252 y quedan 265 compras con huella menos. El 48.7 % pertenece exclusivamente a esa comparación. Con 265 compras adicionales invisibles en junio frente a mayo, la diferencia reconstruida desaparecería.

**Límite.** La unión supone folios válidos, sin duplicaciones ni anulaciones no registradas. Sin evidencia de cobertura completa es un mínimo. El sensor tiene error. Dividir compras entre entradas no da una conversión fiable si incluso se observan más compras que entradas.

**Dinero.** El equipo debe contrastar los cierres. Las comandas permiten valorar bebidas a precio de lista, pero pueden faltar otros artículos y descuentos. No recomendar una inversión a partir de ingresos imputados como si fueran cobros comprobados.

## IV. Buscar el cambio sin imponer junio

**Antecedente E03.** En las exploraciones anteriores, los recuentos diarios reconstruidos y el sensor indicaron un cambio alrededor del 10 de mayo. Un ajuste con fechas de personal, precios y cambio de mayo arrojó aproximadamente −17 %. La fecha y la amplitud dependen de la especificación.

El futuro contraste debe incluir ausencia de cambio, tendencia, escalón y rampas con inicio propio. En la revisión anterior la devianza del salto fue 147.1 y la de una transición de siete días con inicio libre fue 149.9. Cuando se obligó a la rampa a empezar el mismo día del salto fue 161.3. La ventaja del salto se había exagerado.

Un ajuste retrospectivo hasta el 6 de junio, usando el calendario y la lluvia posteriormente observada, esperaba unas 2,173 compras del 7 al 20. Se reconstruyeron 2,154. El POS mostró 1,897. Es un contraste de coherencia con información conocida. No acredita capacidad de pronóstico en vivo.

**Revisión del juicio.** Es defendible investigar un cambio anterior a junio. Siguen abiertas la velocidad de transición, la causa específica y la existencia de deterioro adicional después del 20 de junio. El descenso de una ventana no basta para declarar una tendencia.

## V. Modelo dinámico inicial

```mermaid
flowchart TD
    A["Personas que llegan"] --> B["Personas en espera"]
    B --> C["Atención en caja"]
    B --> D["Salida sin compra"]
    C -. "Puede generar un pedido" .-> E["Pedidos pagados pendientes"]
    E --> F["Entregas completas"]
    B -. "Fila visible" .-> G["Decisión de mover personal"]
    G -. "Cambia capacidad" .-> C
    G -. "Cambia capacidad" .-> F
    E -. "Demora" .-> H["Experiencia y memoria"]
    H -. "Puede modificar el regreso" .-> A
```

Las conexiones punteadas representan relaciones de información o cambios de unidad. La memoria es una hipótesis latente. El modelo de campo debe distinguir la terminación de la bebida, el cierre de pantalla y la entrega efectiva. Si importa el espacio, introducir asientos ocupados con entradas y salidas propias. SDSC no mide ese stock.

### Un balance observable y un límite de identificación

**Antecedente E04.** Definimos socio activo a una fecha como quien tiene al menos una compra identificada en los últimos 28 días, incluido el corte. Entre el 9 de mayo y el 6 de junio, el recuento descrito pasó de 229 a 195 por 84 entradas y 118 salidas del grupo. Incluye reactivaciones.

| Corte | Observados | Folios sin POS | Intervalo condicional |
|---|---:|---:|---:|
| 9 mayo | 229 | 11 | 229–240 |
| 6 junio | 195 | 13 | 195–208 |
| 4 julio | 181 | 258 | 181–439 |

Con las condiciones del [método de identificación parcial](02_METODOS_Y_TECNICAS.md), el primer descenso es de al menos 21. Para el segundo cambio las bandas se superponen. Si la identificación de socios también falla en tickets presentes, retirar esas cotas. Buscar registros de recompensas independientes. La salida de la ventana tampoco equivale a una pérdida permanente del cliente.

## VI. Hipótesis vivas y trabajo que inicia Buffalo

| Explicación | Qué la pone en dificultad | Juicio provisional | Siguiente trabajo del equipo |
|---|---|---|---|
| H1. Todo proviene del POS | El sensor y la unión también bajaron antes | Insuficiente para la historia completa | Conciliar tickets y cobros por fecha y canal. |
| H2. El clima o el calendario explican toda la caída | El cambio persiste en varios ajustes | Contribución plausible, magnitud incierta | Probar especificaciones y días comparables. |
| H3. Precios y competencia redujeron visitas | Una causa puede ocultar o amplificar la otra | Ambas compatibles, sin atribución definitiva | Fechar precios, aperturas y promociones. Comparar productos y exposición. |
| H4. La experiencia pasada deterioró el regreso | Menor demanda puede aliviar la fila actual | Abierta, aun si hoy se atiende rápido | Reconstruir demoras pasadas y retornos de cohortes con cobertura estable. |
| H5. El local pierde compras por falta de espacio | La caja no registra búsquedas fallidas de asiento | Fuera de la evidencia disponible | Medir ocupación, permanencia y salidas antes de impulsar demanda. |

**Orden de trabajo propuesto.** Primero, conciliación de fuentes existentes. Luego, investigación documental del barrio alrededor de la fecha candidata. El investigador buscaría directorios como DENUE, avisos públicos, obras, aperturas y cambios de transporte. Distinguir fecha de alta, fecha de publicación y fecha de operación efectiva. Una primera reseña no fecha por sí sola una apertura.

Si hace falta trabajo de campo, el equipo seleccionaría dos puntos comparables por flujo y accesibilidad. Como exploración inicial, observaría tres días hábiles y un sábado en ventanas de 15 minutos a las 8:30, 13:00 y 17:00. Contaría paso peatonal, entradas, fila y disponibilidad de mesas. Un radio de 500 m es un punto de búsqueda, no una frontera demostrada del mercado. Sin observaciones históricas no reconstruiremos retrospectivamente el tráfico de mayo.

Si persiste la duda sobre el regreso, el equipo diseñaría y administraría una encuesta breve, incluyendo a quienes se fueron sin comprar y, cuando sea viable y autorizado, a antiguos socios. Preguntaría por última visita, alternativa elegida y motivo. Registrar selección, rechazos e incentivos. Un descuento puede alterar la conducta que queremos medir.

## VII. Dos experimentos distintos

### Experimento explicativo en el mundo sintético

**Antecedente E05.** En la semilla original, el evaluador comunicó estos contrastes de compras en junio calendario. Se mantienen las demás reglas y se retira cada cambio desde su origen.

| Política de precios | Sin competidor | Con competidor |
|---|---:|---:|
| Anterior | 5,765 | 4,836 |
| Aumento | 5,511 | 4,568 |

Con la referencia sin ambos cambios, 1,197 compras menos se descomponen en 929 por competencia, 254 por precio y 14 por combinación adicional en la escala de pérdidas. Entre cinco semillas, el término conjunto osciló de −60 a +62. No sostener un signo estable para la interacción.

El evaluador conoce los mecanismos programados. El investigador que solo recibe ventas y sensor no puede nombrar al competidor con esa certeza. Esta comparación es entre versiones de junio, no entre mayo y junio.

### Experimento de decisión en el mundo sintético

**Antecedente E06.** Medias exploratorias de cinco semillas emparejadas. Se cambia la asignación de 7 a 13 de lunes a sábado. Tiempo de quienes llegan en esa ventana y compran. Las compras incluyen todos los días entre el 5 de julio y el 1 de agosto.

| Política | Hasta pagar, min | Pago a entrega, min | Total, min | Compras en 28 días |
|---|---:|---:|---:|---:|
| Habitual | 1.17 | 1.76 | 2.93 | 3,838 |
| Mover una barista a caja | 0.94 | 3.62 | 4.56 | 3,474 |
| Añadir personal en caja | 0.95 | 1.84 | 2.80 | 3,859 |
| Añadir personal en barra | 1.19 | 1.54 | 2.73 | 3,880 |

La reasignación mejora el indicador visible y empeora la espera completa. La magnitud depende de quién queda en barra. Si cambian los compradores, las medias comparan poblaciones distintas. La contratación exige estimar margen, salarios y costos adicionales. No se simuló la publicidad.

**Antecedente E07.** En una comparación con reversión programada, tras una semana se devolvió la barista a la barra. En la segunda semana, el servicio tardó aproximadamente 167 segundos frente a 171 en la referencia, pero hubo 944 visitas frente a 1,006. La recuperación de la velocidad puede preceder a la recuperación de las visitas. La diferencia no identifica por separado memoria, hábito y recomendaciones.

## VIII. Cómo se trasladaría a un establecimiento real

**Diseño propuesto, sin ejecutar.** En un local donde el equipo ya alterna entre puestos, investigar si proteger la preparación durante el pico mejora el servicio. Si el equipo nunca cambia de puesto, reformular la prueba. No introducir una rutina perjudicial solo para verificar la simulación.

| Momento orientativo | Trabajo de Buffalo y del investigador | Decisión |
|---|---|---|
| Primera semana | Observar carga inicial, llegadas, caja, entrega completa, calidad, abandonos y descansos. Medir esfuerzo y cobertura. | Si el trabajo pendiente se acumula en otra etapa, revisar la hipótesis. |
| Antes de intervenir | Elegir referencia, turnos elegibles, asignación, mejora mínima, daños, plazo y tamaño necesario según variación entre turnos. | La dueña decide si autoriza una prueba reversible. |
| Semanas 2 y 3, si hay soporte | Emparejar turnos por día y franja. Sortear habitual o barra protegida dentro del par si es viable. El equipo registra cambios, incidencias y tareas interrumpidas. | Revisar daños durante la operación. Volver atrás si se supera el límite acordado. |
| Días 28 y 56, adaptables | Revisar demora, compras, cobertura, margen, retorno y costos de medición. Buscar consecuencias retardadas. | Adoptar, modificar, detener o prolongar observación. Dejar abierta la atribución de largo plazo si hay arrastre. |

**Predicción refutable.** Si el problema dominante es la interrupción de la preparación, deberían bajar los pendientes y el tiempo de pago a entrega, sin empeorar de forma intolerable las salidas previas al pago. Si solo baja la fila de caja, la hipótesis de mejora integral pierde respaldo.

Una espera 30 segundos mayor fue una referencia didáctica en el ensayo de reversión. No se transfiere como umbral comercial, estadístico o de seguridad. Una semana de referencia tampoco garantiza suficiente potencia.

## IX. Cierre provisional y reapertura

El equipo entrega tres respuestas separadas. Reconciliar la caja antes de valorar la pérdida económica. Mantener la capacidad de preparación en este escenario. Investigar la reducción de visitas sin atribuirla todavía a una causa externa concreta.

Si la preparación tiene holgura verificable, reabrir la alternativa de caja. Si la ocupación limita la entrada, investigar rotación y experiencia antes de atraer demanda. Si aparecen cobros sin folio, retirar la afirmación de cobertura completa. Si la prueba mejora el servicio pero no el regreso, revisar el vínculo entre ambos.

La siguiente revisión debe dejar visible qué aprendimos, qué decisión cambió y qué evidencia justificaría dejar de investigar. Julia recibe la [devolución breve](05_EXPERIENCIA_PROPIETARIO.md). El detalle técnico permanece accesible para auditoría.
