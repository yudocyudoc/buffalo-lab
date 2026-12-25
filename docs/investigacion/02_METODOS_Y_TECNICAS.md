# 2. Métodos y técnicas de investigación

[Metodología](README.md) · [Caso de Julia](03_PROTOCOLO_CAFETERIA.md) · [Auditoría](04_TRANSPARENCIA_Y_AUDITORIA.md)

**Guía de selección para revisión.** El investigador elige la técnica más sencilla capaz de responder la pregunta y deja explícito por qué resulta adecuada. Las técnicas siguientes son opciones. La inclusión de una herramienta aquí no acredita su implementación en Buffalo.

## 1. Del fenómeno a una medida defendible

### Observación del proceso y entrevistas

Seguir una unidad real durante su recorrido. Confrontar el procedimiento declarado con lo que ocurre bajo presión. Preguntar al personal por decisiones concretas, excepciones y señales que utiliza para actuar. «¿Qué hiciste la última vez que crecieron ambas filas?» permite recuperar una regla que podría faltar en los registros.

Distinguir un testimonio, un evento observado y una inferencia. Una entrevista puede revelar un mecanismo candidato. Su frecuencia y su impacto requieren contraste.

### Reconciliación de fuentes

Definir entidad, granularidad, identificador, zona horaria, significado de cada sello y posibles duplicados. Examinar qué eventos llegan a cada instrumento, qué comparten y qué podrían omitir simultáneamente. Revisar una muestra de coincidencias y de registros huérfanos.

Si P reúne folios del punto de venta y C folios de comandas, el conteo de la unión es:

```text
compras con huella = |P| + |C| − |P ∩ C|
```

Vale para compras si un folio identifica una compra válida, no se reutiliza y las comandas consideradas corresponden a pagos. Si además cada compra deja al menos una huella, la unión recupera el total. Folios sin huecos no cubren operaciones que jamás recibieron número. Una discrepancia entre fuentes tampoco determina por sí sola cuál falló.

### Identificación parcial y sensibilidad a faltantes

Cuando los supuestos solo permiten acotar una cantidad, reportar el conjunto compatible. Si se observaron 181 socios activos y faltan 258 tickets, entre cero y 258 personas adicionales podrían ser socios distintos. El intervalo 181–439 requiere como máximo un socio por ticket, identificación completa en el resto y ninguna desaparición conjunta adicional. Limitar por el tamaño del padrón si se conoce.

Si el objetivo es comparar dos periodos, calcular qué omisión diferencial invertiría el signo. Un rango de posibilidades no equivale a un intervalo de confianza. Si las pérdidas se concentran durante los picos, imputar el promedio de periodos tranquilos puede sesgar la respuesta. Explorar pérdidas selectivas por hora, producto y canal.

## 2. Separar fluctuación, cambio y tendencia

### Comportamiento de referencia

Mostrar la serie original junto a resúmenes de distinta resolución. Conservar el mismo día de inicio al comparar semanas y documentar los cortes. Separar número de compras, importe, visitas y personas únicas. Dos periodos con distinto número de días requieren indicar si se comparan totales o tasas.

El calendario puede generar periodicidad. Una oscilación endógena requiere proponer un mecanismo de acumulación, decisión y demora que produzca ese comportamiento. Buscar su huella en otras variables. Inspeccionar autocorrelación residual y estabilidad por periodos antes de interpretar ciclos.

### Cambios de nivel en recuentos diarios

Para cantidades enteras por día, una regresión de Poisson con enlace logarítmico es una referencia interpretable. Con diferente duración de apertura, considerar una exposición apropiada o modelar franjas equivalentes. Si las primeras horas concentran la demanda, dividir simplemente por horas puede ser inadecuado.

```text
log(media diaria) = calendario + clima + tendencia opcional + β × transición(t)
cambio relativo condicionado al modelo = exp(β) − 1
```

1. Definir fechas candidatas, observaciones mínimas a ambos lados y explicaciones alternativas, incluido ningún cambio.
2. Comparar salto, transición gradual y tendencia. Optimizar el inicio de cada forma por separado. Fijar todas las rampas al día elegido por el salto favorece a este último.
3. Contrastar distintas representaciones plausibles de lluvia, estacionalidad y días especiales. Comparar devianzas solo sobre la misma respuesta y muestra. Penalizar complejidad y documentar el tratamiento de las fechas buscadas.
4. Examinar residuos, sobredispersión, dependencia temporal, días influyentes y cambios de cobertura. Una corrección de dispersión aislada no resuelve autocorrelación ni selección de fechas.
5. Probar el procedimiento en otro tramo temporal. Si se requiere incertidumbre sobre la fecha o el tamaño, repetir **toda** la selección en réplicas que respeten la dependencia y comprobar su cobertura con casos conocidos. Si la serie es demasiado corta, declarar esa limitación.

Ajustar con el historial hasta una fecha y usar después lluvia efectivamente observada evalúa una predicción condicionada. Para evaluar un pronóstico operativo hacen falta los datos disponibles en el momento de emitirlo. Si se conocía el desenlace, el ejercicio es retrospectivo.

## 3. Modelar stocks, flujos y decisiones

Un stock queda definido por su unidad y frontera. Su balance en un intervalo utiliza acumulaciones de flujos en esa misma unidad.

```text
pendientes finales = pendientes iniciales + pedidos pagados
                    − pedidos entregados − pedidos cancelados
```

Si se dispone de tasas por minuto, integrarlas en el intervalo. No sumar bebidas con pedidos ni usar personas como si fueran tickets. Comprobar cantidades negativas, simultaneidad, frontera del cierre, duplicados, demoras y condiciones extremas.

| Pregunta | Representación inicial | Cuándo ampliar |
|---|---|---|
| ¿Cuánto trabajo se acumuló? | Balance de entradas y salidas | Si se desconoce una salida, acotarla y medirla si cambia la respuesta. |
| ¿Cómo se deteriora o recupera la demanda? | Dinámica de sistemas con reglas de decisión, memoria y retardos | Si grupos de clientes responden distinto, separar cohortes o agentes. |
| ¿Quién espera por qué recurso? | Eventos discretos con recursos, prioridades y tareas | Si hay efectos posteriores sobre visitas, acoplar la operación a la dinámica de demanda. |
| ¿Cuántos socios permanecen activos? | Ventana móvil de 28 días y conjuntos de identificadores | Si la pregunta es retención, estimar retornos por cohorte y tratar el fin de observación como censura. |

La ventana de 28 días es una definición de actividad. Un cliente puede entrar y salir varias veces. La demora de 28 días puede producir oscilaciones del indicador sin un cambio equivalente en la conducta. Repetir con otras ventanas defendibles y distinguir socios de todos los visitantes.

## 4. Resolver mecanismos superpuestos

### Fatiga de la persona y pérdida de rendimiento de la máquina

Aunque el tiempo total se mida sin error, dos mecanismos que cambian juntos pueden quedar confundidos. Distinguir la duración del trabajo, las tareas realizadas, el tiempo desde el último mantenimiento y la recuperación térmica. Establecer si las operaciones ocurren en serie o en paralelo. En paralelo puede dominar el recurso más lento.

| Hipótesis | Contraste que ayuda | Qué sigue confundido |
|---|---|---|
| Fatiga humana | Mismo equipo y producto antes y después de un relevo | Habilidad de quien entra, descanso previo y cambio de carga |
| Degradación de la máquina | Misma persona y receta antes y después del mantenimiento | El mantenimiento puede coincidir con limpieza y menor demanda |
| Interacción | Comparar ambos factores cruzados con repeticiones | Sin combinaciones observadas falta soporte para separar efectos |
| Cambio en los pedidos | Comparar recetas y tamaños equivalentes | La selección de productos puede responder a demora o faltantes |

Un relevo natural ofrece un contraste. Para tratarlo como causal hay que defender que los demás cambios no explican la diferencia. Si los empleados se relevan precisamente cuando hay congestión, el momento del relevo contiene información sobre el problema.

### Diseño factorial

Con dos factores, definir cuatro condiciones comparables y una métrica Y. El término de interacción en la escala aditiva es:

```text
I = Y11 − Y10 − Y01 + Y00
```

Es el cambio en el efecto de un factor al cambiar el otro. Su magnitud depende de la escala y de la referencia. No existe un reparto obligado de la interacción entre los factores. En un simulador, emparejar condiciones por semilla. En campo, bloquear por carga y turno, aleatorizar cuando resulte viable y evitar inducir fatiga o aplazar mantenimiento necesario.

## 5. Calibrar y buscar explicaciones alternativas

- Usar rangos defendibles por medición, capacidad física o experiencia documentada. Indicar qué variables son entradas externas y cuáles responden al sistema. Si la demanda futura depende de la espera, imponer las ventas observadas como entradas puede ocultar el efecto buscado.
- Ajustar varios comportamientos relevantes, por ejemplo pendientes, tiempos y abandonos. Definir unidades, pesos y denominadores. Reservar periodos para contraste y comparar con repetir el día equivalente o con un balance directo.
- Examinar si parámetros distintos producen trayectorias semejantes mediante perfiles, múltiples inicializaciones o conjuntos de ajustes admisibles. Un optimizador fallido no refuta un mecanismo. Una distribución posterior estrecha puede depender de supuestos fuertes.
- Variar parámetros, forma funcional, frontera, reglas y proceso de registro. Separar variabilidad entre semillas del error numérico y de la incertidumbre estructural. Verificar los extremos elegidos durante la búsqueda con réplicas nuevas.
- Distinguir sensibilidad de la cifra, del patrón temporal y de la recomendación. Registrar qué supuesto hace invertir la preferencia, qué actores absorben los daños y cuánto tarda en verse el efecto.

## 6. Elegir una investigación y una acción

Si hay probabilidades y pérdidas justificables, estimar cuánto disminuiría la pérdida esperada al obtener una medición y descontar su costo. Cuando faltan esas bases, comparar cualitativamente capacidad de separar hipótesis, costo, demora, exposición de datos y perturbación del sistema. No fabricar porcentajes de confianza.

En una prueba por turnos, el turno o el par es la unidad de asignación. Muchas bebidas de un turno no sustituyen turnos independientes. Dimensionar la muestra con la variación entre pares, la mejora mínima relevante y el riesgo aceptado. Si la experiencia afecta el regreso durante semanas, el efecto inmediato y el posterior necesitan diseños distintos.

Para una política, comparar beneficio, costo y límites de daño **en los mismos escenarios**. Un beneficio suficiente con daño intolerable bloquea la aprobación. Si no queda ningún escenario admisible, revisar el modelo. Si los escenarios discrepan, informar las condiciones y evaluar una prueba reversible.

## Referencias para profundizar

- [Sterman, 2002, All Models Are Wrong](https://doi.org/10.1002/sdr.261). Revisión de supuestos, límites y sensibilidad estructural.
- [Repenning y Sterman, 2001, Nobody Ever Gets Credit for Fixing Problems that Never Happened](https://web.mit.edu/nelsonr/www/Repenning%3DSterman_CMR_su01_.pdf). Capacidad, mantenimiento y aprendizaje con operadores.
- [Manski, 2005, Partial identification with missing data](https://doi.org/10.1016/j.ijar.2004.10.006). Qué puede defenderse con observaciones faltantes.
- [NIST/SEMATECH, Choosing an experimental design](https://www.itl.nist.gov/div898/handbook/pri/section3/pri3.htm). Bloques, factores e interacciones.
- [Lempert, Popper y Bankes, 2003, Shaping the Next One Hundred Years](https://doi.org/10.7249/MR1626). Decisiones ante futuros plausibles.

Estas fuentes orientan la selección del método. No validan las cifras de la cafetería ni los umbrales del piloto.
