# 6. Diseño del piloto con propietarios

[Metodología](README.md) · [Métodos](02_METODOS_Y_TECNICAS.md) · [Caso de Julia](03_PROTOCOLO_CAFETERIA.md) · [Auditoría](04_TRANSPARENCIA_Y_AUDITORIA.md) · [Conversación con la dueña](05_EXPERIENCIA_PROPIETARIO.md)

**Estado.** Propuesta de diseño para revisión. Nada de lo descrito aquí se ha ejecutado. Los plazos son supuestos de diseño, no mediciones. Las cifras del caso de Julia siguen en estado *exploración previa, pendiente de reproducción* (documento 4) y este documento no cambia ese estado.

Este documento responde a seis preguntas del diseño:

1. Qué ofrece el piloto a un dueño y qué no.
2. Qué preguntas puede contestar, según la información disponible.
3. Cuánto tiempo lleva y cuánto tiempo le cuesta al dueño.
4. Qué información conviene pedir, por prioridad.
5. Con qué técnicas establecidas se distingue un evento de otro.
6. Qué se hace y cómo se decide cuando dos eventos no se pueden distinguir.

Al final propone los requisitos para que el ejemplo sintético sea realista y la lista de correcciones que los documentos 3 a 5 necesitan antes de una primera ejecución de principio a fin.

---

## 1. Qué ofrece el piloto

**Oferta en una frase.** Tomamos una preocupación concreta de tu negocio, la convertimos en una pregunta que se pueda contestar, revisamos la información que ya existe, distinguimos las explicaciones posibles y te devolvemos qué sabemos, qué no, qué haríamos y qué observación cambiaría la recomendación.

| Ofrece | No ofrece |
|---|---|
| Separar un problema de registro de un cambio real de actividad | Pronósticos de ventas como cifra segura |
| Fechar cuándo cambió algo y con qué incertidumbre | Atribuir una caída a una causa externa sin evidencia fechada |
| Localizar dónde se acumula la espera (caja, barra, entrega, mesas) | Garantía de que una medida funcionará en tu local |
| Comparar alternativas, incluida «seguir igual», antes de tocar un turno real | Auditoría contable o fiscal |
| Diseñar una prueba pequeña y reversible, con límites de daño y condiciones de parada | Encuestas o registros que tu personal tenga que llenar |
| Decir explícitamente cuándo la evidencia no alcanza y qué haría falta | Porcentajes de confianza sin base |

**Tres tipos de respuesta, nunca mezclados.** Cada afirmación que recibe el dueño lleva una etiqueta:

| Etiqueta | Significado | Ejemplo |
|---|---|---|
| Registrado | Sale de contar registros, con su definición | «La caja muestra 1,897 compras del 7 al 20 de junio» |
| Estimado | Sale de un modelo estadístico, con sus supuestos | «El cambio de nivel está entre finales de abril y mediados de mayo» |
| Simulado | Sale de un modelo del local, no del local | «En la simulación, mover a la barista alarga la espera total» |
| Pendiente | Hipótesis viva, con la observación que la resolvería | «La competencia puede explicar parte de la caída; falta fechar su apertura» |

---

## 2. Qué preguntas puede contestar, según la información

La capacidad del piloto depende sobre todo de qué registros existen. Se ofrece al dueño un menú por niveles, para que sepa desde el principio qué alcance es realista.

| Nivel de información | Qué es | Preguntas contestables | Preguntas que quedan fuera |
|---|---|---|---|
| **A. Cortes de caja diarios** | Total cobrado y número de tickets por día | ¿Bajó el número de tickets o el ticket promedio? ¿Hay un cambio de nivel o solo variación habitual? ¿Coincide con clima o calendario? | Hora del problema, producto, cuello de botella, clientes que dejan de venir |
| **B. Exportación del punto de venta por ticket** | Folio, fecha y hora, artículos, precios, descuentos, anulaciones, forma de pago | Todo lo de A, más: ¿en qué franja y en qué productos cayó? ¿Hay huecos o duplicados de registro? ¿Coincide con un cambio de precio? | Tiempos de espera, abandono, cohortes de clientes |
| **C. B más comandas o pantalla de cocina, y horarios del personal** | Hora de pedido, de preparación y de entrega; quién trabajaba en qué puesto | Todo lo anterior, más: ¿dónde se acumula el trabajo? ¿Qué pasa al mover a alguien de puesto? Reconciliación entre dos fuentes | Por qué no regresan los clientes |
| **D. C más identificador de cliente** | Tarjeta de lealtad, app o seudónimo estable | Todo lo anterior, más: ¿vienen menos los frecuentes o llegan menos nuevos? ¿Cuántos clientes siguen activos? | Motivo de la decisión de cada cliente sin preguntarle |
| **E. Observación o encuesta autorizada** | Conteos de paso, fila y mesas; encuesta breve | Tráfico de la zona, ocupación, abandono antes de pagar, alternativa elegida | Reconstruir el pasado que nadie observó |

**Regla de honestidad.** Si el dueño solo tiene nivel A, el piloto lo dice en la primera reunión y ofrece contestar las preguntas de ese nivel o subir de nivel con una observación concreta. No se promete un diagnóstico de nivel C con datos de nivel A.

### Catálogo de preguntas tipo para una cafetería

| Pregunta del dueño | Pregunta investigable | Nivel mínimo |
|---|---|---|
| «Vendimos menos» | ¿Bajaron las compras, el importe o la cobertura del registro? ¿Desde cuándo? | A, mejor B |
| «A veces hay fila» | ¿En qué etapa se acumula el trabajo y en qué franjas? | C |
| «¿Pongo a alguien más a cobrar?» | ¿Mover personal reduce la espera completa o la traslada? | C, con simulación |
| «¿Invierto en publicidad?» | ¿Hay capacidad para atender más demanda en las horas en que llegaría? | C, más E para mesas |
| «Abrieron un café enfrente» | ¿Coincide la fecha de apertura con un cambio, y en qué productos o franjas? | B, más investigación documental |
| «Subí precios, ¿me afectó?» | ¿Cayó más lo que subió de precio que lo que no? | B |
| «Ya no veo a los de siempre» | ¿Cuántos clientes frecuentes siguen activos y cuántos probablemente se fueron? | D |

---

## 3. Cuánto tiempo lleva

Los plazos son orientativos y dependen del acceso, del volumen y del nivel de información. Se separan el tiempo del equipo y el tiempo del dueño, porque al dueño le importa sobre todo el segundo.

| Fase | Duración orientativa | Tiempo del dueño | Entregable |
|---|---|---|---|
| 0. Conversación inicial | 1 reunión | 15 a 20 min | Pregunta acordada, nivel de información, qué requiere autorización |
| 1. Acceso y reconstrucción | 1 a 2 semanas | 20 a 30 min para dar accesos | Inventario de fuentes, problemas de registro detectados, comportamiento de referencia |
| 2. Distinguir explicaciones | 1 a 2 semanas | 0 | Hipótesis vivas y descartadas, con la evidencia de cada una |
| 3. Devolución intermedia | 1 reunión | 30 min | Qué sabemos, qué no, qué observación o prueba valdría la pena |
| 4. Observación o prueba, solo si se autoriza | 2 a 8 semanas | 10 min por semana para revisar límites | Resultado frente a predicciones registradas antes de empezar |
| 5. Recomendación | 1 reunión | 30 min | Recomendación con alcance, alternativas, señales de parada y fecha de revisión |

**Resumen para el dueño.** Sin prueba en campo, de 3 a 5 semanas y unas 2 horas de su tiempo en total. Con prueba, añadir de 4 a 8 semanas, porque los efectos sobre el regreso de clientes tardan más que los efectos sobre la fila (antecedente E07 del documento 3).

**Historial necesario.** Para fechar un cambio hace falta información a ambos lados. Como supuesto de diseño, pedir idealmente 6 meses o más de registros diarios, incluido un tramo claramente anterior a la preocupación. Con menos de unas 8 semanas antes del cambio, la estacionalidad semanal y el efecto del clima quedan mal estimados y la fecha se reporta como abierta.

---

## 4. Qué información pedir

Se pide por prioridad. Cada solicitud declara qué haríamos si el resultado fuera alto, bajo o ambiguo (metodología, paso 5). Si ninguna respuesta cambiaría la investigación, no se pide.

### 4.1 Preguntas al dueño en la primera conversación

Las cinco del documento 5 se mantienen. Se añaden tres, porque sin ellas el equipo no puede decidir:

1. ¿Qué te preocupa de lo que ha estado pasando?
2. ¿Cuándo empezaste a notarlo?
3. ¿Qué te gustaría recuperar o mejorar?
4. ¿Qué te parecería inaceptable empeorar?
5. ¿Qué información ya guarda tu negocio?
6. **¿Qué harías distinto según lo que encontremos?** Si la respuesta es «nada», la pregunta está mal elegida.
7. **¿Qué cambió en los últimos meses, aunque parezca menor?** Precios, menú, horarios, personal, proveedor, máquina, sistema de cobro, obras, promociones.
8. **¿Cuánto estarías dispuesto a gastar o arriesgar en una prueba?** Fija el límite de daño y de costo.

La pregunta 7 no le pide un diagnóstico. Le pide fechas que el equipo luego verifica.

### 4.2 Información por prioridad

| Prioridad | Información | Para qué sirve | Si falta |
|---|---|---|---|
| Imprescindible | Exportación del punto de venta por ticket, con hora, artículos, anulaciones y descuentos | Recuento, franjas, productos, precios | Bajar a nivel A con cortes de caja |
| Imprescindible | Calendario de cambios internos con fecha: precios, menú, horarios, personal, equipo | Candidatos a fecha de cambio | Reconstruir desde los registros y verificar con el dueño |
| Alta | Comandas o pantalla de cocina con sellos de tiempo | Segunda fuente para reconciliar y medir etapas | Observación de un turno autorizado |
| Alta | Horarios y puestos del personal | Capacidad por etapa | Preguntar por la regla habitual y verificarla en una observación |
| Alta | Cortes de caja y depósitos de terminal o banco | Contrastar el dinero cobrado | Reportar monto registrado y escenarios, sin afirmar ingreso perdido |
| Media | Identificador de lealtad o app | Retención y cohortes | Estudiar visitas agregadas |
| Media | Contador de entradas, si existe | Tráfico independiente de la caja | Conteos de campo prospectivos |
| Media | Capacidad física: asientos, máquinas, molinos, puestos | Límites del modelo | Visita breve del equipo |
| Contexto | Reseñas, redes, eventos de la zona, obras | Indicios fechados de causas externas | Investigación documental del equipo |

**Lo que no se pide.** Formatos nuevos para el personal, bitácoras diarias, reconstrucciones manuales o datos personales identificables de clientes. Los datos de clientes se usan seudonimizados y fuera del repositorio público (documento 4, sección 5).

---

## 5. Cómo se distingue un evento de otro

«Evento» tiene dos sentidos en el piloto, y confundirlos es la fuente principal de enredos:

- **Evento de registro.** Qué representa una fila: una línea de venta, un ticket, una bebida, una visita, una persona. Una compra puede dejar varias filas y una persona que se va sin comprar no deja ninguna.
- **Evento causal.** Qué pasó en el mundo: una falla del sistema de cobro, una subida de precio, la apertura de un competidor, un cambio de personal, lluvia.

El orden es fijo: **primero se establece qué es cada evento de registro, después se discute qué evento causal lo produjo.** Una caída en la caja que resulta ser una falla de registro no necesita explicación causal.

### 5.1 Principio general: cada explicación deja una huella distinta

Dos explicaciones se distinguen cuando predicen patrones diferentes en algún observable. La técnica central es escribir, **antes de mirar los datos**, la huella que dejaría cada explicación en varias dimensiones a la vez: fecha, forma del cambio, franja horaria, producto, tipo de cliente y fuentes independientes. Esto corresponde al emparejamiento de patrones de la investigación de casos y a las pruebas de *process tracing*.

Huellas esperadas en la cafetería:

| Explicación | Fecha | Forma | Franja y producto | Fuentes independientes |
|---|---|---|---|---|
| Falla de registro | Coincide con cambio de sistema o configuración | Salto abrupto | Cualquiera, a veces un canal o terminal | La caja cae y las comandas o el sensor no |
| Clima o calendario | Coincide con lluvia, vacaciones, puentes | Se revierte al cambiar el factor | Más fuerte en visitas ocasionales | Caja, comandas y sensor caen juntos |
| Subida de precio | Fecha del cambio de lista | Escalón, a veces con rebote | Más fuerte en productos que subieron | Cae importe por artículo afectado, no necesariamente tráfico |
| Competidor | Apertura efectiva, no fecha de alta | Escalón o rampa | Más fuerte en productos y franjas que compiten | Cae el sensor y los clientes ocasionales |
| Servicio lento | Coincide con cambio de personal o equipo | Rampa con retardo | Picos de demanda | Sube la espera antes de caer las visitas |
| Falta de espacio | Coincide con más permanencia o eventos | Techo en horas pico | Consumo en local, no para llevar | Entradas sin compra en picos |

Si dos explicaciones tienen la misma huella en todas las dimensiones disponibles, **no se distinguen con esos datos**. Eso se declara (sección 6).

### 5.2 Técnicas establecidas por tipo de confusión

| Confusión | Técnica establecida | Qué entrega | Supuesto que la puede invalidar |
|---|---|---|---|
| ¿Una fila es una compra? ¿Falta registro? | Reconciliación de fuentes por identificador; minería de procesos para seguir cada pedido desde que se toma hasta que se entrega | Unión de folios, huérfanos y duplicados; secuencia real de etapas | Folios reutilizados, pedidos de prueba, anulaciones no registradas |
| ¿Cuántas compras no quedaron en ninguna fuente? | Continuidad de la secuencia de folios; **captura-recaptura con dos fuentes** (estimador de Chapman) cuando las fuentes son de origen distinto | Operaciones numeradas faltantes; estimación de compras que ninguna fuente vio | Exige fuentes independientes. Caja y comandas comparten folio y no lo son (ver [M2](metodologia/M2_RECONSTRUCCION_REGISTROS.md)). Si fallan juntas, el estimador subestima; reportarlo como cota inferior |
| Faltan datos y no se sabe cuáles | Identificación parcial (Manski) | Intervalo compatible, no un punto | Supuestos sobre el mecanismo de pérdida |
| ¿Cambio real o variación habitual? | Gráficos de control y CUSUM sobre recuentos diarios ajustados por calendario | Señal de cambio con tasa de falsas alarmas conocida | Autocorrelación y sobredispersión no modeladas |
| ¿Cuándo cambió? | Detección de puntos de cambio (PELT, Bai y Perron) y regresión segmentada de Poisson o binomial negativa (series de tiempo interrumpidas) | Fecha candidata con rango, forma del cambio | Seleccionar la fecha en la misma muestra que la evalúa; repetir toda la selección en réplicas (documento 2, sección 2) |
| ¿Fue el precio o la demanda general? | Diferencias en diferencias por producto: artículos que subieron frente a los que no | Efecto diferencial del precio | Sustitución entre productos dentro del local |
| ¿Fue un factor externo de la zona? | Series de comparación: tráfico peatonal, otra sucursal, días equivalentes; control sintético si hay varias unidades comparables | Contrafactual de lo que habría pasado sin el evento | Que la unidad de comparación también resienta el evento |
| ¿Dónde está el cuello de botella? | Ley de Little (trabajo pendiente = tasa × tiempo), utilización por etapa, acumulación de pendientes | Etapa que limita y cuánto | Sellos de tiempo que no corresponden a la etapa que dicen medir |
| ¿Fatiga o máquina? ¿Personal o equipo? | Diseño factorial o cruzado, con bloques por carga y turno (documento 2, sección 4) | Efecto de cada factor e interacción | Coincidencia del relevo con la congestión |
| ¿El cliente se fue o solo no ha vuelto? | Análisis de cohortes con censura (Kaplan-Meier); modelos de compra no contractual tipo BG/NBD | Probabilidad de que un cliente siga activo, por cohorte | Identificador incompleto o que cambia de definición |
| ¿Cuál de varias explicaciones causales? | *Process tracing*: pruebas de aro, pistola humeante y doblemente decisivas | Qué explicación sobrevive una prueba que podía perder | Evidencia fechada de mala calidad |
| ¿Qué intervención distinguiría dos mecanismos? | Envolventes de predicción por hipótesis e intervención (SPEC-006) | Intervención cuyas predicciones no se superponen | Escenarios explorados insuficientes; la envolvente no es un intervalo de confianza |

**Las cuatro pruebas de *process tracing***, porque ordenan la evidencia cualitativa y documental (fechas de apertura, reseñas, testimonios):

| Prueba | Si la explicación la pasa | Si la falla | Ejemplo |
|---|---|---|---|
| Paja en el viento | Gana algo de plausibilidad | Pierde algo | «Clientes mencionan el café nuevo en reseñas» |
| Aro | Sigue viva, sin confirmarse | Queda descartada | «El competidor abrió antes del cambio». Si abrió después, no explica el inicio |
| Pistola humeante | Queda fuertemente apoyada | Sigue viva | «Los clientes frecuentes que dejaron de venir aparecen en la lista del competidor» (requiere consentimiento) |
| Doblemente decisiva | Confirma y descarta rivales | Descarta | Rara en un negocio pequeño; no prometerla |

### 5.3 Procedimiento operativo del piloto

1. **Definir unidades.** Para cada fuente: qué es una fila, qué identifica el folio, qué reloj usa, qué canal cubre. Resultado: diccionario de eventos de registro.
2. **Reconciliar.** Unión de fuentes, huérfanos, duplicados y, si hay dos fuentes, captura-recaptura como cota. Resultado: serie reconstruida con su cobertura.
3. **Comportamiento de referencia.** Series diaria y por franja, ajustadas por calendario y clima. Resultado: qué excede la variación habitual.
4. **Lista de explicaciones rivales**, incluida «no hubo cambio» y «falla de registro», cada una con su huella escrita antes de contrastar. Resultado: tabla de huellas registrada con fecha.
5. **Contrastar huella por huella** con la técnica de la tabla 5.2. Resultado: por explicación, *descartada*, *viva*, *apoyada* o *indistinguible de X*.
6. **Si quedan indistinguibles**, pasar a la sección 6.

---

## 6. Qué se hace cuando no se puede distinguir

No distinguir dos explicaciones es un resultado, no un fracaso. El error es elegir una por preferencia o por ser la primera que se nos ocurrió. El piloto sigue este árbol de decisión:

```mermaid
flowchart TD
    A["Dos explicaciones dejan la misma huella<br>en los datos disponibles"] --> B{"¿Recomiendan la misma acción?"}
    B -- "Sí" --> C["Actuar con esa acción.<br>Registrar que la causa sigue abierta."]
    B -- "No" --> D{"¿Existe una observación o prueba<br>cuyas predicciones se separen?"}
    D -- "Sí" --> E{"¿Su costo y riesgo son menores<br>que el de equivocarse?"}
    E -- "Sí" --> F["Proponer la observación o prueba.<br>El dueño decide."]
    E -- "No" --> G["Elegir la acción robusta"]
    D -- "No" --> G
    G --> H["Acción reversible, límites de daño,<br>señales de parada y fecha de revisión"]
```

### 6.1 Reglas de cada rama

**Misma acción.** Si clima y competidor llevan ambos a «no invertir todavía en publicidad», no hace falta separarlos para decidir. Se registra la pregunta explicativa como abierta y se cierra la de decisión. Esto ahorra investigación cuyo resultado no cambiaría nada.

**Acción distinta y hay discriminante.** Se buscan intervenciones u observaciones cuyas predicciones por hipótesis no se superpongan (SPEC-006: envolventes y tabla de discriminabilidad). Antes de hacerla se registran las predicciones de cada hipótesis. Para elegir entre varias, se compara su capacidad de separar, costo, demora, perturbación del local y exposición de datos. Si hay probabilidades y pérdidas defendibles, se estima el valor esperado de la información. Si no las hay, la comparación es cualitativa y no se fabrican porcentajes.

**Acción distinta y no hay discriminante, o es demasiado caro.** Se elige con un criterio de decisión robusta:

| Criterio | Cuándo usarlo | Qué hace |
|---|---|---|
| Acción sin arrepentimiento | Existe una acción aceptable bajo todas las explicaciones | Elegirla |
| Mínimo arrepentimiento máximo | Hay pérdidas estimables por escenario | Elegir la acción cuyo peor arrepentimiento es menor |
| Satisfacción de límites | Hay daños intolerables definidos por el dueño | Descartar toda acción que viole un límite en algún escenario plausible |
| Reversibilidad | El costo de equivocarse es alto | Preferir la acción que se puede deshacer pronto y barato |
| Statu quo vigilado | Ninguna acción es claramente mejor | Mantener y vigilar con señales de cambio predefinidas |

### 6.2 Hipótesis de trabajo cuando la causa queda abierta

Cuando dos causas quedan indistinguibles, el piloto no se detiene. Trabaja con hipótesis explícitas que tienen tres propiedades:

1. **Conjunta, no exclusiva.** Si precio y competidor coinciden en fecha, la hipótesis de trabajo es «ambos contribuyen, en proporción desconocida». Se reporta el rango de proporciones compatibles, no una sola.
2. **Condicionada a la acción.** Se elige la hipótesis bajo la cual equivocarse es más costoso para la acción preferida y se diseña el seguimiento para detectarla primero.
3. **Con fecha de vencimiento.** Cada hipótesis abierta lleva la observación que la resolvería y cuándo se revisa. Si nadie puede pagar esa observación, queda registrada como límite del conocimiento, no como hallazgo.

### 6.3 Ejemplo con Julia, en lenguaje para la dueña

> «En el ejemplo, la subida de precios y la apertura del café de enfrente ocurrieron en fechas cercanas. Con las ventas no podemos separar cuánto pesó cada una. Para tu decisión inmediata no hace falta: en los dos casos, conservar a la barista en la barra y no invertir todavía en publicidad es lo prudente. Si quisieras saber si conviene bajar precios, eso sí cambia según la causa. Entonces te propondríamos comparar los productos que subieron con los que no, que ya está en tus registros, y si eso no basta, una prueba corta y reversible en algunos días.»

En el mundo sintético el evaluador conoce la descomposición (antecedente E05: 929 compras atribuibles a competencia y 254 a precio en una semilla). **El investigador no la conoce** y no debe presentarla como hallazgo. Sirve para comprobar después si el procedimiento acotó bien.

---

## 7. Cómo responde el piloto: estructura de cada respuesta

Cada respuesta al dueño sigue la misma forma, para que lo realista no se confunda con lo seguro:

1. **Lo que preguntaste**, en una frase.
2. **Lo que encontramos**, con etiqueta (registrado, estimado, simulado, pendiente).
3. **Lo que no sabemos y por qué**, con la explicación rival que sigue viva.
4. **Qué haríamos**, con la alternativa de seguir igual.
5. **Qué nos haría cambiar de opinión**, con una observación concreta.
6. **Cuánto cuesta averiguarlo**, en tiempo del equipo y del local.

Ejemplo con el caso de Julia:

| Elemento | Contenido |
|---|---|
| Pregunta | ¿Vendimos menos en junio? |
| Encontramos | *Registrado:* del 7 al 20 de junio la caja tiene 1,897 compras y las comandas 257 folios más que no aparecen en caja. *Estimado:* sumando ambas fuentes sin duplicar, 2,154, frente a 2,139 en las dos semanas anteriores. *Estimado:* hay un cambio de nivel anterior, alrededor de mayo, cuya fecha exacta depende del modelo. |
| No sabemos | Si los 257 folios fueron compras cobradas. Por qué bajó la actividad desde mayo. |
| Haríamos | No reaccionar a la caída de junio como si fuera de clientes. Conciliar cobros. Investigar mayo. |
| Cambiaríamos si | Los cierres de caja muestran que esos pedidos no se cobraron, o hay pedidos de prueba en comandas. |
| Costo | Una a dos semanas del equipo con acceso a cierres y depósitos. Cero tiempo del personal. |

Las cifras de caja, comandas y unión ya están reproducidas con un script versionado ([M2](metodologia/M2_RECONSTRUCCION_REGISTROS.md)). La fecha de mayo está reproducida en [M3](metodologia/M3_REFERENCIA_Y_FECHADO.md). Las cifras simuladas (E05 a E07) siguen pendientes.

---

## 8. Requisitos de realismo del ejemplo sintético

Un mundo sintético es útil si reproduce las dificultades reales, no si da números bonitos. Requisitos mínimos para el generador del ejemplo:

| Propiedad | Por qué importa | Cómo se fija |
|---|---|---|
| Dos picos diarios y patrón semanal | Sin ellos no hay cuello de botella ni estacionalidad que separar | Parámetro supuesto, declarado, idealmente calibrado con datos autorizados de un local |
| Sobredispersión de recuentos diarios | Poisson puro subestima la incertidumbre | Binomial negativa o mezcla, con parámetro declarado |
| Efecto de clima con días atípicos | Obliga a ajustar antes de fechar | Serie de lluvia realista o histórica pública |
| Varias filas por compra, anulaciones, descuentos, folios de prueba | Es la fuente real de confusión entre evento de registro y compra | Generar el proceso de registro aparte del proceso de compra |
| Sensor con error estructurado | Grupos, personal, repartidores y entradas repetidas | Error declarado por tipo, no ruido simétrico |
| Canales sin entrada física | Pedidos por aplicación o para recoger | Si no se modelan, el sensor no puede tener menos entradas que compras |
| Identificador de cliente incompleto | La lealtad nunca cubre a todos | Tasa de identificación que puede variar con la carga |
| Dos causas externas con fechas cercanas | Fuerza el caso indistinguible de la sección 6 | Explícito en el diseño del mundo |
| Respuestas reservadas | Sin custodia, el ejercicio mide memoria, no método | Mismo esquema que el corte A: generador custodiado y entregas autorizadas |

**Defectos actuales a corregir.** En la tabla E01 del documento 3, el sensor registra menos entradas que compras reconstruidas en las cuatro ventanas (por ejemplo, 2,070 entradas y 2,139 compras). La causa está en el generador de SDSC: casi todas las visitas terminan en compra (98.6 % en la verdad del caso) y el sensor pierde el 4 % de las entradas y cuenta doble el 1.5 %. Además, en 26 semanas solo hay 4 abandonos de fila y 107 personas que se van al ver la fila, de modo que la espera casi no cuesta ventas inmediatas. Es probable que ambas proporciones sean poco realistas; falta una referencia verificada para fijarlas.

---

## 9. Correcciones necesarias antes de la primera ejecución completa

| Documento | Problema | Corrección propuesta |
|---|---|---|
| 3 y 5 | Las cifras E01 a E07 se presentan como hallazgos, pero no están reproducidas | E01, E02 y E04 reproducidos (M2, M3); E03 reproducido en fecha y tamaño con otra especificación (M3). Falta E05 a E07, que además provienen del mundo y no de un modelo del equipo (M5) |
| 5 | «Desde mayo ya llegaba menos gente» se afirma sin la reserva del documento 3, donde la fecha depende de la especificación | Etiquetar como estimado y decir que la fecha está acotada, no fijada |
| 5 | La respuesta sobre plazos es vaga («dependen del volumen») | Usar la tabla de la sección 3 con niveles de información |
| 5 | No explica qué pasa si no se pueden distinguir causas | Añadir el ejemplo de la sección 6.3 |
| 3 | La unión de caja y comandas se trata solo como mínimo | Añadir el control de continuidad de folios (en SDSC, cero huecos) y conciliación con el dinero. Captura-recaptura solo con fuentes independientes, como depósitos de terminal frente a tickets (ver M2) |
| 3 | El evaluador conoce los mecanismos y las exploraciones previas también | Para medir el método, usar un mundo de cafetería custodiado como en el corte A |
| 2 | Faltan técnicas para cohortes de clientes y para evidencia documental | Añadir análisis de cohortes con censura y *process tracing* |

---

## 10. Criterios para decir que el piloto funcionó

| Criterio | Cómo se comprueba |
|---|---|
| El dueño entendió qué recibe | Puede explicar con sus palabras la pregunta, el alcance y lo que quedó abierto |
| No se afirmó más de lo que los datos permiten | Cada afirmación lleva etiqueta y procedencia; en el mundo custodiado, ninguna causa indistinguible se presentó como identificada |
| Las huellas se escribieron antes del contraste | Fechas en el expediente |
| La recomendación sobrevivió a sus rivales o declaró el punto de cambio | Tabla de decisión con todas las explicaciones vivas |
| El costo para el local fue el acordado | Tiempo real del dueño y del personal frente a la estimación |

---

## Referencias para las técnicas añadidas

- Chapman, D. G. (1951). Estimador de captura-recaptura con dos listas. *University of California Publications in Statistics*.
- Killick, R., Fearnhead, P. y Eckley, I. A. (2012). PELT, detección de múltiples puntos de cambio. *Journal of the American Statistical Association*.
- Bai, J. y Perron, P. (1998). Cambios estructurales múltiples en regresión. *Econometrica*.
- Bernal, J. L., Cummins, S. y Gasparrini, A. (2017). Tutorial de series de tiempo interrumpidas. *International Journal of Epidemiology*.
- Abadie, A., Diamond, A. y Hainmueller, J. (2010). Control sintético. *Journal of the American Statistical Association*.
- Little, J. D. C. (1961). Prueba de L = λW. *Operations Research*.
- van der Aalst, W. (2016). *Process Mining: Data Science in Action*. Springer.
- Kaplan, E. L. y Meier, P. (1958). Estimación no paramétrica con observaciones incompletas. *Journal of the American Statistical Association*.
- Fader, P. S., Hardie, B. G. S. y Lee, K. L. (2005). Modelo BG/NBD de compra no contractual. *Marketing Science*.
- Collier, D. (2011). Understanding Process Tracing. *PS: Political Science & Politics*.
- Savage, L. J. (1951). Criterio de mínimo arrepentimiento. *Journal of the American Statistical Association*.

Estas fuentes justifican la elección de cada técnica. No validan cifras del caso ni umbrales del piloto. Las referencias se citaron de memoria y conviene verificar sus datos bibliográficos completos antes de publicar.
