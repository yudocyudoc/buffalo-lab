# Prototipo: biblioteca de piezas e inferencia inversa

Dados unos datos observados, dice qué combinaciones de mecanismos conocidos pueden producirlos. Implementa [SPEC-010](../../docs/specs/SPEC-010-piezas-e-inferencia.md). No pasa a `buffalo_lab/` hasta que termine la revisión de la arquitectura; hoy nada del paquete lo importa.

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
| `cambio_entorno` | entorno | Desde una fecha entra menos (o más) gente; el efecto se completa con un retardo. No dice por qué: menos paso por la calle, menos captación (que puede ser interna) y un competidor son la misma pieza, porque estos observables no los separan. | ninguna |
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

## Investigar un caso completo, sin modelo de lenguaje

```powershell
python -m prototipos.inferencia.investigar carpeta_del_caso --inicio 2027-01-04 --salida informe.json
```

La carpeta trae `ventas.csv`, `respuestas.json` y `fuentes/*.csv`. El motor elige cada paso: preguntar, pedir una fuente o cerrar. Solo abre una fuente si decide pagarla.

- **Preguntas** (`cuestionario.py`): cerradas, sobre los puntos que recorre una compra (llegar, entrar, esperar, pedir, pagar, preparar, registrar), empezando por los que los datos no descartan. «Otro» se anota sin interpretar.
- **Lo que alguien recuerda** (`diario.py`): se vuelve una hipótesis con fecha y solo se concluye si otra fuente la respalda.
- **Escala diaria:** lo que queda en pie por semanas se vuelve a probar día por día. Tickets y comandas son las mismas compras, y su variación compartida se descuenta una vez.
- **Fila:** se compara a igual afluencia. Si no creció, debilita las explicaciones que exigen atender más lento.
- **Cierre:** cierra cuando lo que falta no cambia la conclusión, o dice qué sigue sin separarse.

No lee la terminal ni el estado de cuenta. Las respuestas abiertas hay que pasarlas a las opciones cerradas a mano.

## Investigar por turnos

```powershell
python -m prototipos.inferencia.turno caso.json --salida turno.json
```

Con dos series diarias (tickets e importe) dice qué explicaciones caben, qué preguntar gratis, qué fuente pedir y qué separaría, o que no puede concluir. Las fuentes y sus costos están en `catalogo_ensayo_02.json`. Pregunta solo los supuestos cuya respuesta cambia la conclusión.

## Resultados

Versión congelada en el commit `475024a`, huella `6a2df3e21fb6`.

**Los cuatro casos del ensayo 02**, con las respuestas que ya había dado el encargado: concluye los cuatro sin ayuda, con 10 puntos y 6 preguntas. Es desarrollo, no validación: el motor se corrigió conociendo su verdad.

**16 casos nuevos** de `casos_diarios.py` (200–215), medidos una sola vez y sin correcciones posteriores. Salida en `resultados/casos_diarios_200_215.jsonl`:

| Resultado | Casos | Cuáles |
| --- | --- | --- |
| Acierta y cierra | 7 | Los 2 sin cambios, los 2 de registro, los 2 de menos gente y 1 de clientes que se van por la espera |
| Acierta en parte | 3 | Los 2 de tarjetas, donde además deja abierto un cambio que no hay en las piezas, y 1 de espera |
| No concluye | 5 | Los 2 de recuerdo falso, los 2 de obra temporal y 1 de espera, donde dice que ninguna explicación encaja |
| Afirma algo falso | 1 | Los clientes se iban por la espera y afirmó una baja propia de la demanda (206) |

Gasta 3.9 puntos y hace 1.5 preguntas por caso. El campo `acierta` de la salida cuenta 12 porque da por bueno no afirmar nada en los de recuerdo falso; la tabla es más estricta. No se comparó la fecha estimada con la verdadera.

Los casos los escribió el mismo autor que el motor. Hace falta un mundo ajeno para validar.

**Versión anterior** (commit `07f357e`, huella `cb7247048328`), 24 casos semanales de `casos_externos.py` (5000–5023): la combinación verdadera quedó entre las compatibles en 13 de 16; 0 falsas alarmas de mecanismo ausente y 3 sospechas; lo detectó en 4 de 8 cuando faltaba; 0 de 7 piezas afirmadas falsas. No se repitió con la versión actual.

Los demás archivos de `resultados/` son de la primera versión, que solo se probó con su propio simulador; sus cifras ya no describen al motor.

## Límites

- Si falta una pieza, otras pueden imitarla. Lo delata a veces el aviso de sospecha y la lista de alternativas con causa desconocida, no siempre.
- Con espera entre los datos las tolerancias son amplias, porque la forma real de la curva no se conoce. Un refuerzo pequeño de personal pasa inadvertido.
- Una pieza débil aparece como «no exigida», que no quiere decir ausente.
- Un cambio que empieza y termina, como una obra, no tiene pieza: el motor lo sospecha y no lo nombra.
- Puede tomar por baja de demanda a los clientes que se van por la espera.
- Una baja lenta por lluvia le parece un cambio del negocio. En los casos 203, 204, 211 y 212 las entradas bajaron de 4 a 9 % y la lluvia explica cerca de la mitad o más; gastó los puntos en otras fuentes y no llegó a pedir el contexto.
- Un problema de pocos días se detecta si alguien lo recuerda o si se aparta mucho de lo normal; en ese caso solo queda anotado.
- Con una conclusión en pie pide a veces cortes o sensor que el negocio no tiene: no sabe de antemano qué hay disponible.
- Los rangos de los parámetros son juicios de partida, sin datos de un negocio real.

## Aislamiento

Las piezas se eligieron desde la teoría y los documentos de este repositorio. No se abrieron el repositorio SDSC, la evaluación de los mundos de prueba ni su nota. Hay tres exposiciones que conviene conocer:

- M4 y M5 mencionan mecanismos del **primer** mundo de SDSC (competidor, precio, y compras que caen al empeorar la espera). Hay piezas equivalentes en la biblioteca.
- El mensaje de GPT que encargó este trabajo describe el bucle fila, personal y pérdida de clientes, que también está.
- La memoria del proyecto deja ver el nombre de una rama de los mundos nuevos, que menciona salón y delivery. No se añadió ninguna pieza por eso.

## Congelar antes de una prueba

Cada resultado lleva `ronda.huella_biblioteca`, el hash de las piezas, el motor, el cuestionario, la investigación y el catálogo. Para una prueba válida se anota antes de abrir los datos.
