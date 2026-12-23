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

Eso responde por qué pasó algo, y el motor entra aunque la cuenta ya vea un hecho. Si la pregunta es cuánto y cuándo, la cierra la cuenta, sin motor:

```powershell
python -m prototipos.inferencia.investigar carpeta_del_caso --inicio 2027-01-04 --pregunta describir --sobre registrado
```

Proyectar una intervención, como contratar, todavía no se puede.

La carpeta trae `ventas.csv`, `respuestas.json` y `fuentes/*.csv`. El motor elige cada paso: preguntar, pedir una fuente o cerrar. Solo abre una fuente si decide pagarla.

- **Cuenta rápida** (`cuenta.py`): antes de simular, dice qué serie cambió, cuándo y cuánto, y en qué punto del recorrido empieza. No atribuye causas. Va en el informe junto al resultado del motor, y avisa si no coinciden.
- **Firme o posible:** una conclusión es firme solo si la fuente que la muestra directamente la confirma (tickets contra comandas, entradas, fila a igual afluencia) y no hay sospecha de un mecanismo ausente. Si no, sale como posible, con el motivo. El registro no depende de la sospecha, porque se cuenta compra por compra.
- **Tres niveles que no se mezclan:**
  - `observado`: lo que dicen los registros. «Del 24 de mayo al 12 de junio, las entradas: -15 % frente al resto del periodo».
  - `cambios_de_comportamiento`: si eso es otro comportamiento o una racha. Es firme si no cabe en la fluctuación propia del negocio, no depende de una sola semana, no es del tamaño que causa la lluvia sin haberla mirado y, en las entradas, todas las explicaciones en pie lo necesitan. Si no, dice «sin evidencia suficiente» y por qué; si lo que falta es historia, dice cuántas semanas harían falta.
  - `conclusiones` y `causas_posibles_de_que_entre_menos_gente`: la explicación.
- **La fluctuación propia de cada negocio** (`fluctuacion.py`): de sus semanas salen cuánto se mueve y cuánto se parece una semana a la anterior. Con eso se simulan negocios que fluctúan igual y en los que nada cambió, y se cuenta cuántos muestran por azar algo tan marcado. Con poca historia el parecido se conoce mal, así que la conclusión tiene que valer con todos los valores que las semanas admiten. Hay tres respuestas: es un cambio, cabe en su fluctuación habitual, o falta historia. Una semana suelta muy mala no cuenta como cambio; dos seguidas, sí.
- **Afirmar y averiguar piden evidencia distinta** (`senal.py`): si las últimas semanas están por debajo de lo suyo y no se puede afirmar un cambio, `conviene_investigar` compara lo que podría perderse mientras se espera con lo que cuesta averiguarlo. Si faltan el margen o el costo, los pregunta, y mientras dice hasta cuánto valdría la pena gastar. Nunca lo llama cambio. Parte de tres supuestos que van en el informe: 1 de cada 10 negocios tiene una baja antes de mirar sus datos, la espera son 13 semanas y averiguar a tiempo evita la mitad de la pérdida.
- **Hasta dónde llega** (`hasta_donde_llega`): sin señal que atender, señal, cambio respaldado o causa respaldada, con lo que sigue en cada caso. Para evaluar qué hacer no hace falta una causa respaldada si todas las explicaciones en pie llevan a la misma decisión; Buffalo todavía no lo comprueba solo.
- **Para qué sirve cada dato:** `que_medir` dice por separado qué aporta si ya existe el historial y qué aporta si se empieza a medir hoy: resolver la duda, reducirla, una investigación futura o una línea base. Contar hoy a la gente que pasa no explica una baja de hace tres meses.
- **Un indicador puede mejorar mientras el sistema empeora:** si se atiende más lento, los clientes se van, llegan menos y la fila se acorta. Una fila que no crece no descarta la espera. Hay una prueba permanente de este caso.
- **Preguntas** (`cuestionario.py`): cerradas, sobre los puntos que recorre una compra (llegar, entrar, esperar, pedir, pagar, preparar, registrar), empezando por los que los datos no descartan. «Otro» se anota sin interpretar.
- **Lo que alguien recuerda** (`diario.py`): se vuelve una hipótesis con fecha y solo se concluye si otra fuente la respalda. Si dice que algo empezó y sigue, se compara con la cuenta y con la fecha que pide cada explicación en pie: respaldado, compatible, contradicho o no respaldado.
- **Escala diaria:** lo que queda en pie por semanas se vuelve a probar día por día. Tickets y comandas son las mismas compras, y su variación compartida se descuenta una vez.
- **Fila:** se compara a igual afluencia. Si creció, no descarta nada. Si no creció, quita solo las explicaciones que exigen una fila bastante mayor, contando que con menos gente en el día la fila baja sola.
- **Si nada encaja:** `lo_que_mas_se_acerca` dice en qué coinciden las explicaciones que menos fallan. Orienta la búsqueda; no es una causa.
- **Cierre:** cierra cuando lo que falta no cambia la conclusión, o dice qué sigue sin separarse.

No lee la terminal ni el estado de cuenta. Las respuestas abiertas hay que pasarlas a las opciones cerradas a mano.

## Investigar por turnos

```powershell
python -m prototipos.inferencia.turno caso.json --salida turno.json
```

Con dos series diarias (tickets e importe) dice qué explicaciones caben, qué preguntar gratis, qué fuente pedir y qué separaría, o que no puede concluir. Las fuentes y sus costos están en `catalogo_ensayo_02.json`. Pregunta solo los supuestos cuya respuesta cambia la conclusión.

## Resultados

### Cuánta historia hace falta

`medir_fluctuacion.py` simula negocios con una fluctuación conocida. El tamaño de la caída va en veces lo que el negocio se mueve de una semana cualquiera a su promedio: una baja de 25 % son 8 veces en un negocio que se mueve 3 %, y 2.5 veces en uno que se mueve 10 %.

| Negocios simulados, 1000 por casilla | 13 semanas | 26 | 52 | 104 |
| --- | --- | --- | --- | --- |
| **Nada cambia y Buffalo diría cambio** | | | | |
| Rachas cortas o medias (parecido de 0 a 0.8) | 0–1 % | 0–2 % | 0–2 % | 0–1 % |
| Rachas muy largas (0.95) | 4 % | 3 % | 2 % | 1 % |
| Además, una o dos semanas malísimas al azar | 6–14 % | 5–9 % | 3–6 % | 2–4 % |
| **Hay un cambio de 5 veces y lo reconoce** | | | | |
| De golpe y sigue (parecido 0.5) | 48 % | 83 % | 97 % | 100 % |
| Dura 5 semanas (0.5) | 48 % | 96 % | 99 % | 100 % |
| Dura 3 semanas (0.5) | 69 % | 91 % | 98 % | 99 % |
| Gradual en 8 semanas (0.5) | 5 % | 22 % | 49 % | 93 % |
| Gradual en 8 semanas, en un negocio de rachas largas (0.8) | 11 % | 27 % | 30 % | 51 % |

- **Esto solo vale para una pregunta:** ¿cambió respecto a su fluctuación habitual? Con menos de 20 semanas no la responde, porque unas semanas malas lo engañarían hasta en 1 de cada 7 negocios. No es un requisito para usar Buffalo: el motor, los registros, los problemas de pocos días y las causas se investigan igual, y otra pregunta, como si la caja se satura, puede avanzar con observaciones de unos días.
- Con 26 alcanza para una caída brusca y grande para ese negocio. Para una baja lenta hace falta un año o más, y con rachas largas puede no bastar con dos.

### Señales que conviene investigar, `afee6d2`

600 negocios nuevos (50000–54792), una sola vez, con el criterio en `resultados/protocolo_senales.md`. Todos los mínimos se cumplieron.

| | Buffalo | Solo si afirma un cambio | Regla sencilla: 10 % menos en 4 semanas |
| --- | --- | --- | --- |
| Investiga sin que nada cambiara, de 300 | 38 | 3 | 44 |
| Lo que cuestan esas falsas | $101,400 | $13,500 | $206,900 |
| Investiga bajas en curso, de 148 | 133 | 53 | 137 |
| Investiga bajas que ya terminaron, de 152 | 13 | 0 | 13 |
| Pesos netos por negocio | 17,730 | 7,802 | 17,634 |
| Pesos netos por negocio, si solo 1 de cada 10 tuviera un cambio | 3,276 | 1,524 | 2,975 |

- De las 95 bajas en curso que el detector no afirma, la señal rescata 80.
- Contra la regla sencilla la ventaja es chica: empatan en esta mezcla de casos. Buffalo gana unos $300 por negocio cuando los cambios son raros, porque sus falsas cuestan la mitad: descarta las que saldrían más caras de averiguar que lo que está en juego.
- Si averiguar evitara solo la cuarta parte de la pérdida, el orden es el mismo: 8,195, 3,625 y 8,003.

### Medición de `f01af5b`

Una sola vez, con semillas nuevas y el criterio en `resultados/protocolo_fluctuacion.md`.

**La cuenta, en 400 negocios** (32000–35192), desde casi quietos hasta con rachas intensas y largas:

| | Regla de 28 días | Fluctuación propia |
| --- | --- | --- |
| Nada cambia y lo llama cambio, de 200 | 33 | **7** |
| Hay un cambio y lo reconoce, de 200 | **140** | 65 |

De los otros 135 cambios reales: en 87 dice que falta historia, en 40 no ve nada, en 7 dice que cabe en su fluctuación habitual y en 1 (32448) señaló otra cosa, una subida de 15 % en otras fechas que era una racha. En negocios que se mueven menos de 5 % reconoce 37 de 53, contra 40 de la regla anterior.

**32 investigaciones completas** (30000–30031, con `--recuerdos`):

| Nota | Resultado |
| --- | --- |
| Describir: variaciones informadas que coinciden con los registros | 61 de 61 |
| Reconocer un cambio que existe | 15 de 20 firmes; en 4 pide más historia y en 1 llama cambio, además, a otra serie |
| Llamar cambio a algo que no lo es, donde nada dura | **2 de 12; el criterio admitía 1** |
| La causa | 8 identificadas, 14 entre las posibles, 2 solo como lo más cercano, 0 falsas |
| La espera entre las causas, en clientes que se van por ella | 4 de 4 |

Los falsos: dos semanas malas seguidas por casualidad (30016), un problema de tarjetas de pocos días que tomó por un cambio de dos semanas en la forma de pago (30027) y, en un caso de falla de registro bien identificado, una baja de 7 % en las compras que no existe (30017).

**16 investigaciones completas en negocios con fluctuación propia** (36000–36120): en los 8 donde nada cambia no llama cambio a nada. De los 8 cambios reales reconoce 2, en 4 pide más historia y 2 no los detecta. Ninguna causa falsa en firme.

Resultados en `resultados/fluctuacion_*.jsonl`, `resultados/medicion_f01af5b_30000_30031.jsonl` y `resultados/senales_50000.jsonl`.

### Medición de `51a0a98`

Una sola vez, con semillas nuevas y sin ajustar nada después. El protocolo se subió antes de correr, en `7c0f825`.

**32 casos como los anteriores** (16000–16031, con `--recuerdos`):

| Nota | Resultado |
| --- | --- |
| Describir: variaciones informadas que coinciden con los registros | 54 de 54 |
| Reconocer un cambio que existe | 19 de 20 |
| Llamar cambio a algo que no lo es | 0 de 12 |
| Identificar la causa | 9 de 24; en otros 8 queda entre las posibles y en 7 ni la nombra |
| Afirmar una causa falsa | 0 de 32 |

El cambio que no reconoció es una obra de 26 días (16031). De los 7 donde no nombra la causa, 3 son clientes que se van por la espera: la lista de causas posibles no la incluye. En otros 3 casos de espera ninguna explicación de la biblioteca encaja.

**Qué costaba el límite de 28 días** (`medir_limite.py` en `7c0f825`; después lo sustituye `medir_cambios.py`). Con la cuenta sola, en 400 casos:

| Qué pasa | Casos | Lo describe | Lo llama cambio |
| --- | --- | --- | --- |
| Cambio real de 7 a 13 días | 32 | 3 | 1 |
| Cambio real de 14 a 20 días | 24 | 4 | 1 |
| Cambio real de 21 a 27 días | 48 | 37 | 7 |
| Cambio real de 28 a 34 días | 33 | 32 | 31 |
| Cambio real de 35 a 48 días | 63 | 58 | 58 |
| Rachas habituales, sin ningún cambio | 200 | 47 | **45** |

Con el motor completo: de 12 cambios de menos de 28 días describe 8 y no llama cambio a ninguno; de 12 negocios con rachas, llama cambio a la racha en 3.

- El límite casi no protege. Las rachas que engañan duran más de 28 días (la mediana es de 70), así que solo evita 2 de 47. A cambio deja fuera 35 de los 44 cambios cortos que la cuenta sí había visto.
- El 0 de 12 de la primera tabla no contradice esto: en esos casos las semanas flojas son sueltas. Un negocio cuyas semanas buenas y malas vienen juntas engaña a la cuenta, porque compara contra semanas barajadas y barajar rompe las rachas.
- Los cambios de menos de 21 días casi siempre pasan inadvertidos: 7 descritos de 56. La nota de descripción no lo refleja, porque solo revisa lo que se informa.
- Cuánto fluctúa un negocio real no se sabe. Las rachas simuladas (de 5 a 12 % por semana, con persistencia de 0.5 a 0.8) son un supuesto.

Resultados en `resultados/medicion_51a0a98_16000_16031.jsonl` y `resultados/limite_28_dias_*.jsonl`.

### Comparación de tres versiones en casos ya vistos

Calificada en los 64 casos ya vistos (200–215, 7000–7015 y 9000–9031), con la misma vara para las tres versiones. Es desarrollo. Las cifras de aciertos que se publicaron antes usaban otra vara y no se comparan con estas.

| | `d1ae7ea` | `4c6b7f7` | Actual |
| --- | --- | --- | --- |
| **Describir:** variaciones informadas que coinciden con los registros | 107 de 107 | 107 de 107 | 107 de 107 |
| **Reconocer un cambio,** de 40 casos que lo tienen | 15 | 34 | 39 |
| Llama cambio a algo que no lo es, en los 64 | 0 | 2 | 0 |
| **Identificar la causa,** de 48 casos que la tienen | 23 | 20 | 20 |
| La causa verdadera queda entre las posibles | 5 | 25 | 25 |
| Afirma una causa falsa, en los 64 | 1 | 1 | 1 |

- La identificación de la causa **no ha mejorado**. Baja de 23 a 20 porque ya no afirma como causa que «entra menos gente».
- Los 28 días se fijaron después de ver las dos rachas (204 y 9017) y ninguna obra simulada dura menos de 25. El cero de falsos cambios está favorecido por eso.
- La nota de descripción compara lo informado con los registros crudos, con 5 puntos de margen. Es fácil de cumplir: detecta errores de cálculo, no dice si se describió lo que importaba.
- Todavía no se califican la elección de evidencia ni la recomendación de intervenciones.

En 38 de los casos no se volvió a correr el motor: ahí no bajan las entradas, sus pasos y conclusiones no cambian, y los cambios los da la cuenta. En 6 de ellos se comprobó contra la corrida completa. Detalle en `resultados/tres_notas_64_casos.jsonl`.

### Versión medida `d1ae7ea`

Congelada, huella `ff29fa0d090c`.

**32 casos nuevos** de `casos_diarios.py` (9000–9031, con `--recuerdos`), medidos una sola vez y sin correcciones posteriores. Salida en `resultados/casos_diarios_9000_9031.jsonl`:

| Qué pasaba | Acierta | Se abstiene | Afirma algo falso |
| --- | --- | --- | --- |
| Nada | 4 | 0 | 0 |
| Falla de registro | 4 | 0 | 0 |
| Problema de tarjetas de pocos días | 4 | 0 | 0 |
| Espera que hace perder compras | 3 | 1 | 0 |
| Nada, y un recuerdo falso | 1 | 2 | 1 |
| Entra menos gente | 1 | 3 | 0 |
| Clientes que se van por la espera | 0 | 4 | 0 |
| Obra temporal | 0 | 4 | 0 |
| **Total** | **17** | **14** | **1** |

Acertar es afirmar en firme lo que pasaba y nada más; sin nada que encontrar, es decir que no hay señal. En 5 casos deja además una conclusión posible, y en 3 de ellos es falsa. Gasta 4.2 puntos y hace 1.7 preguntas por caso.

La **regla simple** de la revisión de arquitectura, sin motor y con todas las fuentes a la vista, acierta 23 de los mismos 32 y afirma algo falso en 5. Sus umbrales se fijaron después de leer el generador.

**32 casos ya vistos** (200–215 y 7000–7015), usados para corregir: 15 aciertos, 17 abstenciones y 0 falsas.

**Los cuatro casos del ensayo 02:** concluye los cuatro en firme, con 11 puntos y 6 preguntas. Es desarrollo, no validación.

Los casos los escribió el mismo autor que el motor. Hace falta un mundo ajeno para validar.

**Versión `475024a`**, 16 casos nuevos (200–215): 7 aciertos completos, 3 en parte, 5 sin concluir y 1 falsa. En otros 16 (7000–7015), corridos por la revisión, afirmó algo falso en 7.

**Versión anterior** (commit `07f357e`, huella `cb7247048328`), 24 casos semanales de `casos_externos.py` (5000–5023): la combinación verdadera quedó entre las compatibles en 13 de 16; 0 falsas alarmas de mecanismo ausente y 3 sospechas; lo detectó en 4 de 8 cuando faltaba; 0 de 7 piezas afirmadas falsas. No se repitió con la versión actual.

Los demás archivos de `resultados/` son de la primera versión, que solo se probó con su propio simulador; sus cifras ya no describen al motor.

## Qué piezas se distinguen

`distinguibles.py` fabrica datos con las propias ecuaciones del motor y cuenta en cuántos de 6 sorteos se reconoce cada pieza. Es un caso favorable: en un negocio real se distinguirá menos.

- Con tickets, comandas y entradas solo se reconocen con seguridad `falla_registro` y `abandono_en_fila`.
- `encargado_ajusta` necesita los turnos reales; `espera_aleja` y `recomendacion`, los clientes activos.
- `cambio_entorno` y `precio_con_retardo` se confunden con una sola subida de precio, aunque se conozca su fecha. Con un precio que sube y vuelve, y clientes activos, se reconocen en 6 y 4 de 6.
- `desgaste_equipo` se confunde con `fatiga` si no hay un mantenimiento registrado; con él se reconoce en 5 de 6.
- `fatiga` no se reconoce de forma fiable con ninguno de estos datos.

```powershell
python -m prototipos.inferencia.distinguibles distinguibles.jsonl 6
```

La traducción de cada pieza a moléculas de Hines está en [este documento](https://claude.ai/artifact/CbMXDNKU9m9tu2pjdhzJxD).

## Límites

- Si falta una pieza, otras pueden imitarla. Lo delata a veces el aviso de sospecha y la lista de alternativas con causa desconocida, no siempre.
- Con espera entre los datos las tolerancias son amplias, porque la forma real de la curva no se conoce. Un refuerzo pequeño de personal pasa inadvertido.
- Una pieza débil aparece como «no exigida», que no quiere decir ausente.
- Un cambio que empieza y termina, como una obra, no tiene pieza: el motor lo sospecha y no lo nombra.
- Reconoce que entra menos gente, pero no por qué.
- Con 26 semanas, una baja lenta casi nunca se distingue de una racha larga: Buffalo pide más historia. Pedir más historia supone que el negocio fluctuaba antes igual que ahora, y no descuenta la temporada: con más de un año habrá que separarla.
- Dos semanas malas seguidas por casualidad pasan por un cambio.
- La fila a igual afluencia es una pista por comprobar con distintas afluencias, horarios, productividad y errores. No basta para llamar cambio a nada. Hasta `abc1368` descartaba por error a los clientes que se van por la espera: comparaba ratos con la misma gente sin contar que el día tenía menos.
- No distingue a los clientes que se van por la espera de una baja propia de la demanda. Deja las dos abiertas.
- Un recuerdo falso puede coincidir con una casualidad: en el 9020 las tarjetas bajaron 28 % dos días por azar y lo dio por bueno, aunque las ventas no bajaron.
- La cuenta rápida también falla: en el 9012 vio una subida de 12 % que nadie puso, en el 9030 no vio nada y en el 9017 tomó tres semanas flojas de junio por el principio del cambio.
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

Cada resultado lleva `ronda.huella_biblioteca`, el hash de las piezas, el motor, la cuenta, el cuestionario, la investigación y el catálogo. Para una prueba válida se anota antes de abrir los datos.
