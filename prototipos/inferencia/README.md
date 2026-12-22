# Prototipo: biblioteca de piezas e inferencia inversa

Dados unos datos observados, dice qué combinaciones de mecanismos conocidos pueden producirlos. Implementa el borrador [SPEC-010](../../docs/specs/SPEC-010-piezas-e-inferencia.md). Está fuera de `buffalo_lab/` porque la especificación no está aprobada; nada del paquete lo importa.

## Usarlo

```powershell
python -m pip install numpy scipy
python -m prototipos.inferencia prototipos/inferencia/ejemplo.json --salida resultado.json
python -m unittest tests.test_inferencia -v
```

Una inferencia prueba 130 combinaciones y tarda unos 20 segundos. El formato de entrada está en la clase `Problema` de `inferencia.py`.

## Las piezas

El núcleo tiene clientes activos (stock), visitas, carga por persona y espera. Sobre él se combinan hasta tres piezas, cuatro si con tres nada encaja:

| Pieza | Familia | Qué hace | Realimentación |
| --- | --- | --- | --- |
| `cambio_entorno` | entorno | Desde una fecha llega menos (o más) gente por algo externo; el efecto se completa con un retardo. Un competidor y un cambio de tráfico en la zona son la misma pieza: con estos observables no se separan. | ninguna |
| `precio_con_retardo` | demanda | El cliente percibe el precio con retraso y ajusta su frecuencia de visita. | ninguna |
| `espera_aleja` | demanda | La espera se acumula en una percepción; al empeorar, los clientes activos se pierden antes. Con menos clientes baja la carga y mejora la espera. | balance: espera -> pérdida de clientes -> menos carga -> menos espera |
| `encargado_ajusta` | decision | El encargado mira la fila y mueve el personal hacia lo que cree necesario, con retardo. | balance sola; con espera_aleja puede reforzar la caída: menos fila -> menos personal -> más espera |
| `recomendacion` | demanda | Los clientes activos atraen a otros hasta agotar un mercado potencial. | refuerzo con límite: más clientes -> más ingresos de clientes, hasta saturar |
| `abandono_en_fila` | operacion | Parte de quienes entran se va sin comprar, más cuanto mayor es la espera. | ninguna (quien se va ya cargó la fila) |
| `fatiga` | operacion | La sobrecarga sostenida se acumula como fatiga y baja el rendimiento del personal. | la fatiga alarga la espera; con espera_aleja se modera sola |
| `desgaste_equipo` | operacion | El equipo pierde rendimiento con el uso y lo recupera con el mantenimiento registrado. | balance débil: menos visitas -> menos desgaste |
| `falla_registro` | instrumento | Durante un tramo la caja deja de registrar una fracción de las compras. El negocio no cambia. | ninguna |

Fuera de la biblioteca, a sabiendas: inventario y faltantes, varios grupos de clientes, ciclos propios de la demanda, eventos temporales, umbrales y cambios del servicio. Competidor y menor tráfico son una sola pieza porque estos observables no los separan.

## Qué responde

| Veredicto | Significa |
| --- | --- |
| `nucleo_basta` | Los datos no exigen ninguna pieza |
| `una_combinacion` | Una sola combinación mínima encaja, entre las exploradas |
| `no_distinguible` | Encajan varias; dice qué dato o intervención las separaría |
| `biblioteca_insuficiente` | Ninguna encaja; dice dónde fallan y qué revisar antes de ampliar |

Además, un aviso de sospecha cuando hacen falta tres piezas o más a la vez, porque juntas pueden imitar a una que falta.

## Resultados con casos propios

Dos tandas de 48 casos sorteados por `casos.py`, con semillas no usadas durante el desarrollo. Uno de cada tres lleva un mecanismo ajeno.

| | Semillas 1000–1047 | Semillas 2000–2047 |
| --- | --- | --- |
| La combinación verdadera quedó entre las compatibles | 32 de 32 | 32 de 32 |
| Piezas dadas por inferidas que no estaban | 0 de 19 | 0 de 30 |
| Avisos de insuficiencia sin faltar nada | 0 de 32 | 0 de 32 |
| Insuficiencia reconocida cuando faltaba una pieza | **9 de 16** | **10 de 16** |
| Insuficiencia o sospecha | no medida: la regla salió de esta tanda | 12 de 16 |
| Sospecha sin faltar nada | no medida | 4 de 32, todas con tres piezas reales |
| Pares de modelos que el dato recomendado separó | 13 de 13 | 5 de 5 |

La tanda 1000 se corrió con la biblioteca congelada en el commit `63183cd`. Después se añadió solo el aviso de sospecha. En seis casos se repitió la búsqueda con unas cinco veces más cómputo y el conjunto compatible fue idéntico.

De los 6 casos no reconocidos en la tanda 2000, 4 tenían un cambio en el servicio que solo afecta a la espera, y la espera no estaba entre los datos: no había rastro que ver. En los otros 2, varias piezas imitaron un colapso por umbral. Ambos llevaron aviso de sospecha.

## Límites

- **Cuando falta una pieza y otras la imitan, el sistema afirma piezas falsas como inferidas.** Pasó en el caso 2023: tres inferidas que no estaban. «Inferida» vale solo si la biblioteca alcanza.
- **La prueba es favorable.** Los casos salen del mismo simulador que hace la inferencia y el error de medición es exactamente el declarado. Con un generador ajeno lo normal es que salga peor.
- Con datos ambiguos el conjunto es grande: puede haber decenas de combinaciones compatibles. Lo legible son las mínimas.
- Una pieza débil pasa inadvertida. Aparece como «no exigida», que no quiere decir ausente.
- Los rangos de los parámetros son juicios de partida, sin datos de un negocio real.
- Las envolventes con que se recomienda el siguiente dato cubren lo explorado, no todo lo posible.
- Las colas de cada minuto no están: la espera responde a la carga del día.

## Aislamiento

Las piezas se eligieron desde la teoría y los documentos de este repositorio. No se abrieron el repositorio SDSC, la evaluación de los mundos de prueba ni su nota. Hay tres exposiciones que conviene conocer:

- M4 y M5 mencionan mecanismos del **primer** mundo de SDSC (competidor, precio, y compras que caen al empeorar la espera). Hay piezas equivalentes en la biblioteca.
- El mensaje de GPT que encargó este trabajo describe el bucle fila, personal y pérdida de clientes, que también está.
- La memoria del proyecto deja ver el nombre de una rama de los mundos nuevos, que menciona salón y delivery. No se añadió ninguna pieza por eso.

## Congelar antes de una prueba

Cada resultado lleva `ronda.huella_biblioteca`, el hash de `piezas.py` e `inferencia.py`. Para una prueba válida se anota antes de abrir los datos.
