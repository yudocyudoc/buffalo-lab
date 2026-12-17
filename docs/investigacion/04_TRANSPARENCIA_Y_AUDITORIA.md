# 4. Transparencia, reproducibilidad y auditoría

[Metodología](README.md) · [Métodos](02_METODOS_Y_TECNICAS.md) · [Caso de Julia](03_PROTOCOLO_CAFETERIA.md)

**Estado inicial.** Esta es una propuesta de procedimiento y un inventario de evidencia pendiente. Los cinco documentos por sí solos no certifican los cálculos. Esta rama documental no incorpora código, datos nuevos, automatizaciones ni actas de ejecución. El paquete anterior y las conversaciones no sustituyen una réplica versionada.

## 1. Qué debe poder preguntar un tercero

- ¿Cuál fue la pregunta inicial y quién decidió reformularla?
- ¿Qué se conocía cuando se eligieron los métodos y se hicieron las predicciones?
- ¿Qué dato sostiene cada afirmación? ¿Qué persona o instrumento lo produjo?
- ¿Qué se excluyó y qué cambiaría si se incluyera?
- ¿Cómo se distinguen observación, estimación, simulación y juicio?
- ¿Puede otro analista obtener el resultado y entender sus límites sin consultar el chat?
- ¿Qué recomendación se retiró o modificó y por qué?

Una auditoría completa distingue tres asuntos. La reproducción comprueba que el procedimiento arroja las mismas cifras. La revisión metodológica examina si esas cifras responden a la pregunta. La validación en campo comprueba si la recomendación funciona bajo las condiciones de uso.

## 2. Frontera y procedencia

| Elemento | Origen y alcance |
|---|---|
| Registros observables | [SDSC, datos/caso-01 en 450abb1](https://github.com/yudocyudoc/SDSC/tree/450abb1e07e2d1f3e00b84422b6bd171a63d7722/datos/caso-01). Ocho tablas sintéticas. Fechas del negocio del 4 de enero al 4 de julio de 2027. |
| Definiciones y limitaciones | [SPEC-001 de SDSC](https://github.com/yudocyudoc/SDSC/blob/450abb1e07e2d1f3e00b84422b6bd171a63d7722/docs/specs/SPEC-001-mundo-barrio-cafeteria.md). Parámetros supuestos. |
| Evaluador | [Configuración](https://github.com/yudocyudoc/SDSC/blob/450abb1e07e2d1f3e00b84422b6bd171a63d7722/casos/caso-01.json) y [simulador](https://github.com/yudocyudoc/SDSC/blob/450abb1e07e2d1f3e00b84422b6bd171a63d7722/sdsc/mundo.py). Permiten intervenir en el mundo sintético. No usar como descubrimientos del investigador. |
| Exploraciones previas | Informe de junio, archivo investigar_junio.py aportado por Claude y demostración previa. Hay conocimiento compartido de los mecanismos. Falta reunir su código exacto, salidas y procedencia en una revisión aprobada. |
| Expediente de Buffalo | [Esquema y límites del registro](../ESQUEMA_EXPEDIENTE.md) y [procedimiento del corte A](../PROCEDIMIENTO_INVESTIGACION_A.md). Este caso no declara conformidad con esos contratos ni utiliza el mundo reservado. |

En una investigación futura, la parte analítica solo recibe las fuentes autorizadas. Quien ya vio las respuestas puede desarrollar el método o revisar un ejemplo. Para medir descubrimiento independiente se necesita otro caso con respuestas reservadas, control de acceso y predicciones conservadas antes de revelar el desenlace.

## 3. Mapa de afirmaciones del caso

Cada fila apunta a una afirmación del [protocolo](03_PROTOCOLO_CAFETERIA.md). Todas están en estado **exploración previa, pendiente de reproducción documental en GitHub**. Las columnas describen cómo se podría comprobar o impugnar cada una.

| ID | Insumos y operación | Resultado a contrastar | Condición que limita o invalida |
|---|---|---|---|
| E01 | POS y comandas, conjuntos de ticket_id por fecha. Examinar huecos, duplicados y reutilización. Sensor por fecha. | 7–20 junio, 1,897 folios de caja y 257 adicionales. | Una comanda sin cobro o una compra sin folio cambia el significado de la unión. Revisar los casos discordantes. |
| E02 | Repetir E01 en dos ventanas inclusivas de 28 días. Separar el cambio de cobertura del cambio de la unión. | 517 = 252 + 265. | El porcentaje es específico de las ventanas. Variar inicio y horizonte. |
| E03 | Contexto, POS, comandas y sensor. Modelo diario y búsqueda de transición. Precios y turnos para fechas candidatas. | Señal alrededor del 10 de mayo, efecto condicionado cercano a −17 % y comparación retrospectiva de junio. | Fecha seleccionada en la misma muestra, dependencia temporal y covariables omitidas. Repetir la búsqueda por cada forma. |
| E04 | socio_id, fecha y folios sin POS. Conjuntos activos de 28 días consecutivos. | 229 + 84 − 118 = 195. Revisar también límites 229–240, 195–208 y 181–439. | Si se omiten identificadores aun con ticket, el extremo superior puede ser demasiado bajo. |
| E05 | Evaluador, cuatro variantes precio × competencia. Mismos días y semillas dentro del contraste. | Junio de la semilla original, 5,765, 4,836, 5,511 y 4,568 compras. Interacción de pérdidas de 14. | El signo depende de la definición. Separar el resultado de una semilla del rango en todas. |
| E06 | Evaluador, operación habitual, traslado y dos refuerzos. Tiempo por visita compradora y compras por periodo. | 2.93 frente a 4.56 minutos de promedio en habitual y traslado. | Comprobar personal efectivo, esperas censuradas, composición de compradores y exclusiones. |
| E07 | Evaluador, referencia, traslado permanente y reversión tras siete días. | En semana 2, 944 frente a 1,006 visitas en reversión y referencia. | Igualdad de trayectorias hasta revertir. No confundir una reversión programada con una política aprendida por Buffalo. |

Para el importe de caja, conservar cantidad, precio unitario, anulaciones, notas y conciliación. Valorar bebidas a precio de lista es una reconstrucción hipotética. Para socios, conservar la distinción entre personas únicas y número de entradas o salidas del grupo.

## 4. Especificaciones para una réplica posterior

### Registros

- Verificar commit del origen e integridad de cada entrada. Documentar codificación, moneda, unidades, calendario, granularidad, huso horario disponible y transformación de fechas.
- Registrar filas recibidas, duplicadas, huérfanas, sin llave, descartadas y finalmente utilizadas. Mantener originales sin editar. Un campo ausente conserva el estado desconocido.
- Validar mismo folio y fecha entre fuentes. Si hay anomalías, mostrar cuánto cambian las cifras al excluir o reinterpretar esos registros. Revisar la cobertura por día, franja y cambio de sistema.
- Conservar el registro diario y los denominadores de cada comparación. Mostrar también el resultado con caja sola, la unión y la señal del sensor.

### Cambio de nivel

Separar el análisis de 182 días del corte de 154 días que termina el 6 de junio. En cada fuente buscar la fecha con su propio ajuste. Documentar la rejilla exacta, los días descartados en ambos extremos, el tratamiento de empates y qué se hace con recuentos cero. El antecedente utilizó indicadores de día semanal, festivo laboral o de fin de semana y lluvia en milímetros.

Mantener separados el modelo de un cambio libre y el ajuste conjunto con 8 de marzo, 19 de abril y 10 de mayo. No trasladar el coeficiente de uno a la predicción del otro. Si se usa una puntuación de información, declarar la penalización por fechas buscadas y parámetros, así como si la búsqueda fue secuencial o exhaustiva. Conservar también las curvas alternativas y los residuos.

El primer programa comparó rampas con el inicio fijo. La revisión permitió desplazar su comienzo. Registrar los dos resultados y el motivo de la corrección. Un intervalo calculado con fecha fija excluye incertidumbre de selección. Si no se cuantifica esa incertidumbre, no informar precisión confirmatoria.

### Simulación

- Revisión SDSC 450abb1. Semillas 20270104 a 20270108. La primera corresponde al caso comunicado a Julia, las demás cambian barrio e historial. No tratarlas como cinco mediciones de la misma tienda real.
- E05 elimina desde el origen la entrada de competencia, el alza de precios o ambas. Conservar los demás cambios. Comparar compras, no líneas de venta, del 1 al 30 de junio. Publicar las cuatro celdas por semilla.
- E06 prolonga hasta el 1 de agosto. Desde el 5 de julio, mover E03 de barra a caja de 7 a 13 o añadir E08 en caja o barra con ritmo 1.05, sin turno dominical adicional. Mantener la referencia original. Verificar los turnos realizados y sus horas, además del plan.
- Medir de llegada a pago y de pago a entrega completa. Para tiempos incluir a compradores que llegaron de lunes a sábado entre 7 inclusive y 13 excluida. Para visitas y compras incluir las jornadas completas y domingos. Reportar salidas sin compra, n por condición y diferencias por semilla antes de promediar. Distinguir media de percentiles por semilla del percentil conjunto.
- E07 termina el traslado el 11 de julio inclusive. Comparar semanas completas con referencia y traslado permanente hasta el 1 de agosto. Registrar en qué semillas se habría superado el umbral didáctico y si las dos ramas coinciden antes de revertir.

## 5. Ruta de auditoría en GitHub propuesta para una fase posterior

| Momento | Evidencia que debe conservar el equipo |
|---|---|
| Antes de explorar | Pregunta, autores, acceso previo, fuentes disponibles, autorización, criterio para decidir y presupuesto de trabajo. |
| Antes de contrastar | Versión del protocolo, hipótesis, desenlaces, ventanas, reglas de exclusión, referencia, daño, análisis alternativos y evidencia reservada. |
| Al ejecutar | Commit de código, entorno y dependencias fijadas, huellas SHA-256 de insumos, parámetros y semillas, registros de fallos, pruebas y salidas legibles por máquina. |
| Al revisar | Enlace permanente a ejecución y resultados, informe por afirmación, comparación con referencia, desacuerdos, cambios solicitados y revisión humana identificada. |
| Al decidir | Recomendación condicionada, alternativas descartadas, autoridad que aprueba, límites, fecha de revisión y señales de parada. |
| Al actualizar | Nueva evidencia, dependencias afectadas, diferencias frente al informe anterior y motivo para sostener, limitar o retirar cada conclusión. |

La futura ejecución en GitHub debe fijar la revisión exacta de datos y código. Un enlace a una rama móvil o una captura verde no basta. Conservar además una copia versionada de los resultados esenciales y sus huellas, ya que los registros temporales pueden caducar. Las pruebas deben contrastar cifras recalculadas con invariantes y controles independientes, no limitarse a confirmar que existe un informe.

Para un negocio real, este repositorio público solo debería contener el procedimiento y ejemplos sintéticos o agregados autorizados. Mantener datos de clientes, accesos, entrevistas y material identificable fuera del repositorio público. Un auditor autorizado puede revisar los originales en un espacio restringido. Verificar una huella comprueba igualdad de bytes, no exactitud de la captura ni licitud de uso.

## 6. Revisión y retractación

**Ejemplo.** Se descubre que el sistema de comandas también genera pedidos de prueba. E01 deja de acreditar que cada folio adicional fue una compra. Se revisan E02 y E03 con y sin esos folios. Se retiran las cotas E04 que dependían de ellos. El recuento independiente del sensor puede conservarse. E05 a E07 siguen describiendo el simulador, aunque su pertinencia para el local deba reevaluarse.

Un revisor debería poder reconstruir la trayectoria completa desde el dato hasta la recomendación, incluida la versión que se corrigió. Si no puede hacerlo, la afirmación queda identificada como pendiente. No se delega la reconstrucción al propietario.
