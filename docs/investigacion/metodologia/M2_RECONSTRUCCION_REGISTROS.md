# M2. Reconstrucción de registros

[Serie de metodología](README.md) · [Diseño del piloto](../06_DISENO_PILOTO.md) · [Métodos](../02_METODOS_Y_TECNICAS.md)

**Propósito.** Establecer qué representa cada fila de cada fuente y cuántos eventos reales hay detrás, antes de buscar causas. Una caída en un registro puede ser una caída de actividad, una caída de cobertura o ambas. Esta fase las separa.

**Cuándo termina.** Cuando cada fuente tiene su diccionario de eventos, existe una serie reconstruida con su cobertura declarada y cada discrepancia entre fuentes tiene una explicación o queda abierta con nombre.

**Ejemplo calculado.** Las cifras de este documento salen de [`scripts/reconstruccion_registros.py`](../../../scripts/reconstruccion_registros.py) sobre `datos/caso-01` de [SDSC en 450abb1](https://github.com/yudocyudoc/SDSC/tree/450abb1e07e2d1f3e00b84422b6bd171a63d7722/datos/caso-01). El script se niega a leer otra carpeta que no sea `datos/`. Con ello quedan **reproducidos E01 y E02** del documento 3: coinciden todas las cifras.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Fuentes autorizadas, sin transformar, con su fecha de extracción y huella | Diccionario de eventos por fuente |
| Calendario de cambios de sistema, configuración y canales que conozca el dueño | Tabla de controles de integridad con su resultado |
| Pregunta acordada en M1 | Serie reconstruida por día y franja, con cobertura |
| | Lista de discrepancias: explicadas, abiertas y su efecto sobre cada afirmación |

La fuente original no se modifica. Toda transformación queda en código versionado.

## 2. Paso 1: diccionario de eventos

Para cada fuente se contestan siete preguntas. Si una no tiene respuesta, se anota como supuesto.

| Pregunta | Por qué importa |
|---|---|
| ¿Qué es una fila? | Línea de venta, ticket, bebida, visita y persona son unidades distintas |
| ¿Qué identifica el folio y quién lo asigna? | Decide si se puede cruzar con otra fuente |
| ¿Puede un folio repetirse, reutilizarse o cambiar de fecha? | Duplicados y cortes de día inflan o parten eventos |
| ¿Qué reloj sella la fila y en qué momento del proceso? | Emisión, pago, cierre de pantalla y entrega no son lo mismo |
| ¿Qué cubre? | Canal, artículos, horario, terminal |
| ¿Qué eventos nunca deja? | Quien se va sin pagar no deja ticket |
| ¿Qué errores conocidos tiene? | Pedidos de prueba, anulaciones, conteo doble del sensor |

**En SDSC:**

| Fuente | Fila | Folio | Cubre | No deja |
|---|---|---|---|---|
| `pos` | Línea de venta. 40,126 líneas en 32,586 folios: 1 a 3 líneas por folio | `ticket_id`, asignado al cobrar | Todos los artículos | Visitas sin compra; compras cuyo cobro no quedó registrado |
| `comandas` | Una bebida. 37,282 bebidas en 32,816 folios | `ticket_id` del pedido más `comanda_id` propio | Solo bebidas: no aparecen concha, croissant ni sandwich | Tickets solo de comida |
| `sensor` | Bloque de 5 minutos con entradas y personas en fila | Ninguno | Puerta | Identidad; no se cruza con tickets |

Consecuencia directa: comandas y POS **no cubren la misma población**. Un ticket solo de comida no puede aparecer en comandas. Cualquier comparación entre las dos fuentes se restringe a tickets con al menos una bebida.

## 3. Paso 2: controles de integridad

Controles estándar de auditoría de registros. Cada uno tiene un resultado que cambia algo.

| Control | Qué detecta | Resultado en SDSC | Qué cambia |
|---|---|---|---|
| Folio con más de una fecha | Cortes de día, reapertura de tickets | 0 en POS, 0 en comandas, 0 entre fuentes | Se puede contar por fecha sin ambigüedad |
| Continuidad de la secuencia de folios | Operaciones que recibieron número y no quedaron en ninguna fuente | Unión de 21,090 a 53,987: 32,898 folios distintos, **0 huecos** | La unión cubre toda operación numerada |
| Folios en una sola fuente | Falla de cobertura de una fuente | 82 folios solo en POS, todos tickets solo de comida; 312 solo en comandas | Ver paso 3 |
| Distribución de huérfanos en el tiempo | Distingue falla puntual de ruido | Ver paso 3 | Fecha la falla |
| Sellos de cierre simultáneos por persona | Cierres en lote: el sello no marca el fin de cada tarea | En comandas, el 70.5 % de los cierres registrados comparte segundo y barista con otro; 1,388 bebidas nunca se cierran | El intervalo emisión a cierre **no** mide preparación ni entrega (ver M5 y M6) |
| Distribución de huérfanos por persona y hora | Distingue falla del sistema de falla de una persona | Repartidos entre cinco baristas y todas las horas de apertura | Apunta al sistema, no a una persona |

**Límite del control de secuencia.** Cero huecos acredita que no faltan operaciones *numeradas*. Una venta que nunca recibió folio, por ejemplo un cobro en efectivo sin ticket, no deja hueco. Eso solo se detecta conciliando con el dinero: cortes de caja y depósitos.

## 4. Paso 3: fechar y caracterizar las discrepancias

Los folios que aparecen en comandas y no en POS, por día:

| Periodo | Folios solo en comandas |
|---|---:|
| 25 de mayo a 6 de junio | 0 a 2 por día, 6 en total |
| **7 a 19 de junio** | **8 a 27 por día, 256 en total** |
| 20 de junio | 1 |
| 21 de junio a 4 de julio | 1 en total |

La huella es la de una **falla de registro**: inicio y fin abruptos, una sola fuente afectada, sin relación con una persona ni una franja. El 7 de junio es una fecha observada en los registros, no un supuesto, y es independiente de que la dueña mencione junio.

**Qué acredita una comanda.** Su emisión acredita que se registró un pedido de bebida. No acredita que se preparó, que se entregó ni que se cobró. Una comanda emitida puede ser un pedido preparado y cobrado, preparado y cancelado, emitido y nunca preparado, una cortesía, una prueba del sistema o un error operativo. La primera versión de este documento afirmaba que una comanda prueba que se preparó una bebida; eso excedía la evidencia (revisión de Astra).

**Sensibilidad a la validez de las comandas huérfanas.** Suponiendo válidos los registros del POS y los 7 folios adicionales del periodo anterior:

| Comandas huérfanas del 7 al 20 de junio que fueron compras válidas | Compras estimadas | Frente a 2,139 del periodo anterior |
|---|---:|---:|
| 0 % | 1,897 | −11.3 % |
| 25 % | 1,961 | −8.3 % |
| 50 % | 2,026 | −5.3 % |
| 75 % | 2,090 | −2.3 % |
| 100 % | 2,154 | +0.7 % |

Para igualar el periodo anterior tendría que ser válido el **94.2 %** de las 257. Eso convierte la duda en una pregunta concreta y económicamente relevante: ¿cuántas de esas comandas corresponden a operaciones cobradas? Se contesta con los cortes de caja o los depósitos de esas fechas, y es la siguiente evidencia que conviene pedir.

## 5. Paso 4: serie reconstruida y cobertura

**Antecedente E01, reproducido.** Ventanas completas de 14 días.

| Periodo | POS | Solo comandas | Unión | Entradas del sensor |
|---|---:|---:|---:|---:|
| 5–18 abril | 2,747 | 7 | 2,754 | 2,715 |
| 24 mayo–6 junio | 2,132 | 7 | 2,139 | 2,070 |
| 7–20 junio | 1,897 | 257 | 2,154 | 2,110 |
| 21 junio–4 julio | 1,996 | 1 | 1,997 | 1,934 |

**Antecedente E02, reproducido.** Del 4 al 31 de mayo frente al 1 al 28 de junio, el POS pierde 517 folios y la unión pierde 265. La diferencia de cobertura explica 252.

Regla de decisión que se desprende: **ninguna afirmación sobre la caída de ventas en junio se apoya en el POS solo ni en la unión sola.** Se reporta el rango de la tabla de sensibilidad del paso 3 hasta conciliar con el dinero.

## 6. Paso 5: estimar lo que ninguna fuente vio

### Captura-recaptura con dos listas

Con dos fuentes que registran la misma población, el estimador de Chapman estima el total, incluidos los eventos que ninguna vio:

```text
N̂ = (n₁ + 1)(n₂ + 1) / (m + 1) − 1
```

n₁ y n₂ son los eventos de cada fuente y m los que aparecen en ambas. Exige tres condiciones: misma población, identificación sin error y **captura independiente** entre fuentes.

**En SDSC no aporta información adicional, y conviene entender por qué.** Restringido a tickets con bebida, todos los folios del POS aparecen en comandas (m = n₁). La fórmula devuelve entonces exactamente el tamaño de comandas. Bajo independencia, eso significaría que comandas no pierde nada. Pero la independencia no es creíble: las dos fuentes nacen del mismo pedido y comparten el folio. Si una falla del sistema borrara un pedido de ambas, ninguna lista lo mostraría y el estimador no lo puede ver.

**Cuándo sí sirve.** Con fuentes de origen distinto que se crucen por un identificador común. Por ejemplo, depósitos de la terminal de tarjeta frente a tickets con pago con tarjeta, o un conteo manual de campo frente al sensor en la misma franja. Si las fuentes tienden a fallar juntas, por ejemplo en los picos, el estimador subestima y se reporta como cota inferior.

### Identificación parcial

Cuando no se puede estimar, se acota. Con los supuestos explícitos del documento 2, la cifra de compras se reporta como un intervalo entre lo observado y el máximo compatible. Un intervalo de este tipo no es un intervalo de confianza.

## 7. Paso 6: fuentes que no se cruzan

El sensor no tiene folio. Se usa como **serie independiente de tendencia**, no para calcular conversión. En SDSC registra menos entradas que compras en las cuatro ventanas (por ejemplo, 2,070 entradas y 2,139 compras). Dividir compras entre entradas daría una conversión mayor al 100 %. Con solo `datos/`, el investigador debe concluir que el sensor tiene un error de conteo neto no estimable sin calibración en campo. La calibración se hace con un conteo manual en franjas elegidas, comparado con el sensor en el mismo intervalo.

## 8. Errores que esta fase evita

| Error | Cómo se manifiesta | Control |
|---|---|---|
| Contar líneas como compras | 40,126 líneas no son 40,126 compras | Diccionario de eventos |
| Comparar fuentes con distinta cobertura | Tickets solo de comida «faltan» en comandas | Restringir a la población común |
| Tomar la fecha del dueño como inicio | «Junio fue malo» | Fechar la discrepancia en los registros |
| Leer cero huecos como completitud total | Ventas sin folio | Conciliar con dinero |
| Aplicar captura-recaptura a fuentes dependientes | Estimación que reproduce la lista mayor | Justificar independencia o reportar cota |
| Calcular conversión con un sensor sin calibrar | Conversión mayor al 100 % | Calibrar o usar solo como tendencia |

## 9. Lo que se entrega al dueño de esta fase

Una frase y una tabla. Por ejemplo:

> «Del 7 al 19 de junio, la caja dejó de registrar unos 20 pedidos de bebida por día que sí aparecen en las comandas. Si casi todos se cobraron, en esas dos semanas vendiste lo mismo que en las dos anteriores; si ninguno, vendiste 11 % menos. Para confirmarlo necesitamos ver tus cortes de caja o los depósitos de esas fechas. Antes de junio sí hay una caída que no se explica por el registro, y es lo siguiente que investigamos.»

**Nota de procedencia.** El cierre en lote se detecta solo con `datos/`. El equipo lo confirmó además leyendo el generador de SDSC, algo que un investigador de un caso real no podría hacer.

## 10. Observaciones sobre el realismo de SDSC

Inferencias del equipo, sin referencia externa verificada. Se registran para la próxima versión del generador:

- Solo 82 de 32,898 tickets son solo de comida. En una cafetería real es probable que la proporción sea mayor.
- Los folios del POS y de comandas coinciden en todo excepto la falla programada. Una operación real suele tener anulaciones, pedidos de prueba y cortesías que generan discrepancias de fondo.
- El 16.7 % de los tickets tiene `socio_id`. Si la identificación varía con la carga, el análisis de cohortes de M3 tendrá un sesgo que debe modelarse.
