# SPEC-010 · Biblioteca de piezas e inferencia inversa

| Campo | Valor |
| --- | --- |
| Estado | Aprobada el 22 de diciembre de 2026. Falta recoger las preguntas, los turnos y la investigación completa añadidos después, que se describen en el README del prototipo. No se amplía hasta terminar la revisión de la arquitectura |
| Versión | 0.1 |
| Depende de | Nada en esta versión. Para integrarse necesitará SPEC-001 (registro), SPEC-002 (compuerta) y SPEC-003 (corridas) |
| Proceso | Pasos 4, 5 y 6 del proceso de investigación; no pertenece al corte vertical A |
| Prototipo | [`prototipos/inferencia/`](../../prototipos/inferencia/README.md), fuera del paquete a propósito |

## 1. Propósito

Dados unos datos observados, con su error de medición, responder qué combinaciones de mecanismos conocidos pueden producirlos. El resultado es un conjunto de modelos compatibles, no un modelo. También debe poder responder que los datos no permiten distinguir y que las piezas conocidas no alcanzan.

## 2. Alcance

**Incluye:** la biblioteca de piezas y su núcleo común; la búsqueda sobre todas las combinaciones hasta un tamaño declarado; el conjunto compatible, los descartes con su evidencia y la procedencia de cada pieza; qué dato separaría a los modelos en pie.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| Proponer una pieza nueva cuando la biblioteca no alcanza | Nivel 3b del piloto: solo se registra lo que se proponga |
| Colas dentro de una jornada | Modelos de SPEC-002; aquí la espera responde a la carga del día |
| Leer caja, comandas o sensor y estimar su error | Reconstrucción de registros (M2) |
| Decidir si un dato compensa su costo | Decisión del investigador entre los pasos 6 y 7 |
| Probabilidad de cada modelo | No se calcula |

## 3. Definiciones

- **Pieza:** un mecanismo causal completo con sus stocks, retardos y rangos. Tiene un parámetro de intensidad cuyo valor neutro la apaga.
- **Núcleo:** lo que comparten todos los modelos. Lo que está en él nunca es una conclusión de los datos.
- **Estructura:** el núcleo y un conjunto de piezas. Si A contiene a B, el modelo B es A con las piezas sobrantes en neutro.
- **Compatible:** existe un solo juego de parámetros, dentro de los rangos, que reproduce todos los observables a la vez dentro del error declarado, y ninguna otra estructura los reproduce mejor de lo que el azar permite.
- **Mínima:** compatible, y sin ninguna estructura compatible contenida en ella.

## 4. Requisitos

**R01. Pieza completa.** Cada pieza debe declarar su cadena causal, su realimentación, sus parámetros con unidad, rango y neutro, y las entradas externas que necesita.

**R02. Balance y neutro.** El stock de clientes debe cumplir su balance en cada paso, y una pieza en neutro no debe alterar ninguna salida, sean cuales sean sus demás parámetros.

**R03. Entrada.** Cada observable debe traer su error de medición. Un observable sin error, un nombre desconocido o una serie de largo distinto se rechazan.

**R04. Enumeración.** Deben probarse todas las combinaciones de piezas evaluables hasta el tamaño declarado. Antes de declarar insuficiencia se prueba un tamaño más.

**R05. Pieza no evaluable.** Si falta la entrada de una pieza, o ningún observable responde a ella, se informa como no evaluable y no se cuenta como descartada.

**R06. Descarte con evidencia.** Cada estructura descartada debe citar el motivo, la prueba, el observable y los días donde más falla y, si la supera otra, cuál.

**R07. Procedencia.** Una pieza es `inferida` solo si ninguna estructura sin ella sigue en pie; se cita la mejor que no la tenía y por qué cayó. Es `abierta` si aparece en alguna mínima pero no en todas las compatibles, y `no exigida` si sobra en todas. No exigida no significa ausente. Los supuestos del núcleo se listan aparte, como puestos por construcción.

**R08. Veredicto.** Exactamente uno de cuatro: `nucleo_basta`, `una_combinacion`, `no_distinguible`, `biblioteca_insuficiente`. El último debe acompañarse de lo que hay que revisar antes de ampliar: el dato, su error y la búsqueda.

**R08b. Sospecha.** Si un cambio sin causa conocida explica los datos con menos parámetros que la mejor mínima, el resultado debe avisar que pueden estar imitando a un mecanismo ausente. Es un aviso y no cambia el veredicto.

**R09. Qué los distingue.** Con más de una mínima, se comparan las trayectorias que cada una admite para mediciones nuevas del mismo periodo, para la espera sin cambios y para intervenciones reversibles, y se informa qué pares separa cada opción. Si ninguna los separa, la lista queda vacía.

**R10. Congelado.** Cada resultado debe llevar el hash de las piezas y del motor, la semilla, el tamaño explorado y el cómputo usado. La misma semilla debe dar el mismo resultado.

## 5. Criterios de aceptación

En `tests/test_inferencia.py`, con casos fabricados para desarrollo:

| # | Dado | Entonces | Verifica |
| --- | --- | --- | --- |
| I01 | El núcleo sin piezas ni cambios de entrada | Todas las series son constantes | R02 |
| I02 | Parámetros al azar en todo el rango | Balance de clientes exacto; salidas finitas y no negativas | R02 |
| I03 | Cada pieza en neutro con sus otros parámetros cambiados | Salidas idénticas | R02 |
| I04 | Datos de dos piezas conocidas con observables suficientes | `una_combinacion`, con esas dos | R04, R06, R07 |
| I05 | Una caída permanente vista solo en la caja | `no_distinguible` entre entorno y registro, y pide un conteo independiente | R08, R09 |
| I06 | Datos sin cambios | `nucleo_basta` | R08 |
| I07 | Un ciclo de demanda, que ninguna pieza produce | `biblioteca_insuficiente` | R08 |
| I08 | Falta la serie de precios | La pieza de precio queda no evaluable | R05 |
| I09 | La misma semilla dos veces | El mismo resultado | R10 |
| I11 | Una pérdida súbita de clientes que ninguna pieza produce | Ninguna pieza queda afirmada | R08b |
| I10 | Entradas inválidas | Error explícito | R03 |

## 6. Preguntas abiertas

1. **Integración.** El prototipo simula con numpy para probar miles de juegos de parámetros. Para que una conclusión entre en el expediente, cada mínima tendría que exportarse a `.mdl` y pasar por la compuerta de SPEC-002 y el ejecutor de SPEC-003.
2. **Error correlacionado.** Se suponen errores independientes entre semanas. Si no lo son, el sistema avisará de insuficiencia sin que falte una pieza.
3. **Rangos.** Los de esta versión son juicios de partida, sin datos de un negocio. Un rango mal puesto también produce insuficiencia.
