# Prototipo: biblioteca de piezas e inferencia inversa

Dados unos datos observados, dice qué combinaciones de mecanismos conocidos pueden producirlos. Implementa [SPEC-010](../../docs/specs/SPEC-010-piezas-e-inferencia.md). Pasará a `buffalo_lab/` después del ensayo; hoy nada del paquete lo importa.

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

## Investigar por turnos

```powershell
python -m prototipos.inferencia.turno caso.json --salida turno.json
```

Con dos series diarias (tickets e importe) dice qué explicaciones caben, qué preguntar gratis, qué fuente pedir y qué separaría, o que no puede concluir. Las fuentes y sus costos están en `catalogo_ensayo_02.json`. Pregunta solo los supuestos cuya respuesta cambia la conclusión.

## Resultados

La versión congelada para el ensayo 02 (commit `07f357e`, huella `cb7247048328`), con 24 casos nuevos (5000–5023) de `casos_externos.py`, que usa otras fórmulas, grupos, semanas atípicas y variación semanal:

| | |
| --- | --- |
| La combinación verdadera quedó entre las compatibles | 13 de 16 |
| Dijo que faltaba un mecanismo sin que faltara | 0 de 16, y lo sospechó en 3 |
| Dijo que faltaba cuando faltaba | 4 de 8, y lo sospechó en 1 |
| Piezas afirmadas que eran falsas | 0 de 7 |

Es una tanda pequeña. Una versión casi igual, con otros 24 casos (4000–4023), dio 12 de 16, 1 falsa alarma, 5 de 8 y 2 piezas afirmadas falsas de 7. Estos casos los escribió el mismo autor que el motor y traen más series que las dos con que empieza el ensayo 02.

Los archivos de `resultados/` son de la primera versión, que solo se probó con su propio simulador; sus cifras ya no describen al motor.

## Límites

- Si falta una pieza, otras pueden imitarla. Lo delata a veces el aviso de sospecha y la lista de alternativas con causa desconocida, no siempre.
- Con espera entre los datos las tolerancias son amplias, porque la forma real de la curva no se conoce. Un refuerzo pequeño de personal pasa inadvertido.
- Una pieza débil aparece como «no exigida», que no quiere decir ausente.
- Trabaja por semanas: lo que dura menos de una semana se aparta como semana atípica y se pregunta.
- Los rangos de los parámetros son juicios de partida, sin datos de un negocio real.

## Aislamiento

Las piezas se eligieron desde la teoría y los documentos de este repositorio. No se abrieron el repositorio SDSC, la evaluación de los mundos de prueba ni su nota. Hay tres exposiciones que conviene conocer:

- M4 y M5 mencionan mecanismos del **primer** mundo de SDSC (competidor, precio, y compras que caen al empeorar la espera). Hay piezas equivalentes en la biblioteca.
- El mensaje de GPT que encargó este trabajo describe el bucle fila, personal y pérdida de clientes, que también está.
- La memoria del proyecto deja ver el nombre de una rama de los mundos nuevos, que menciona salón y delivery. No se añadió ninguna pieza por eso.

## Congelar antes de una prueba

Cada resultado lleva `ronda.huella_biblioteca`, el hash de las piezas, el motor, el turno y el catálogo. Para una prueba válida se anota antes de abrir los datos.
