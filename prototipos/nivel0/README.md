# Nivel 0: un recipiente de agua

El problema más pequeño en el que Buffalo puede hacer una investigación completa y nosotros saber, sin usar Buffalo, si la hizo bien: una acumulación, flujos constantes y mediciones exactas.

```powershell
python -m prototipos.nivel0               # la investigación, contada en una página; la fuga la provoca la intervención
python -m prototipos.nivel0 agua ajena    # la fuga iba a ocurrir de todos modos
python -m prototipos.nivel0 cafeteria     # el mismo problema con otros nombres (o justicia)
python -m unittest discover -s tests -t . -p "test_nivel0*.py"   # las 171 pruebas; unos cinco minutos, sin instalar nada
```

## Cómo trabaja

| Archivo | Qué hace |
| --- | --- |
| `nucleo.py` | Escribe las ecuaciones del problema. Cada una lleva anotado qué hay que suponer para creerla |
| `algebra.py` | Entre qué valores puede estar una cantidad, con fracciones exactas |
| `../atms.py` | El ATMS de IGC (`16b1c04`), sin cambios: en qué supuestos se apoya cada conclusión y cuáles no pueden ir juntos |
| `mundo.py` | El recipiente del ejemplo. El núcleo no lo lee |

El modelo mínimo tiene todos los supuestos puestos. Una **molécula** es lo que queda suelto al retirar uno: una salida que nadie declaró, un flujo que cambió solo o que la intervención movió, una acción que no quedó como se pidió, un medidor que se desvía, una medición equivocada. No hay reglas escritas a mano que digan qué causa corresponde a qué síntoma.

El método no es nuevo: es el diagnóstico con ATMS de de Kleer y Williams, [*Diagnosing multiple faults*](https://www.fs.isy.liu.se/Edu/Courses/DocDiagnos/CourseMaterial/deKleer_Williams_1987.pdf) (1987).

## Las pruebas

`tests/test_nivel0.py` tiene las diez pruebas con respuestas hechas a mano, y `tests/nivel0_referencia.py` genera problemas al azar (una o dos entradas, una o dos salidas) y los resuelve con fórmulas cerradas, sin importar nada del núcleo. Se escribieron y se guardaron antes que el núcleo (commit `b174593`).

Dos respuestas hechas a mano estaban incompletas y se corrigieron después de ver la salida del núcleo; la cuenta de cada una está en la prueba:

- P07: la contradicción también exige suponer que no había una entrada sin declarar que se cortó al actuar.
- P09: con dos cambios a la vez hay tres parejas que cuadran, no una.

## Los casos A a J

`tests/test_nivel0_casos.py` cambia las condiciones del mismo recipiente. Se resolvieron a mano y se corrieron primero con el núcleo sin tocar: [resultados/primera-corrida-casos.txt](resultados/primera-corrida-casos.txt) (14 comprobaciones pasaron, 4 fallaron y 14 pedían algo que no sabía hacer). Después se amplió el núcleo.

| Pregunta | Operación |
| --- | --- |
| ¿Qué ocurrió? | `cambio_registrado` (lo que marca el medidor) y `cambio_fisico` (lo que cambió el agua) |
| ¿Por qué pudo ocurrir? | `explicaciones`, `alternativas`, `sin_pieza`; en palabras, `relato.contar` |
| ¿Qué hizo directamente la intervención? | `efecto()` |
| ¿Qué pudo provocar? | `efecto(total=True)`, `sin_intervenir`, `beneficio` |
| ¿Se logró el objetivo? | `se_cumplio` |
| ¿Qué falta para saberlo? | `que_medir`, `esperado`, `que_probar`, `de_que_depende` |

Regla: el cambio observado no se atribuye a la intervención. Lo que cambió a la vez en otro lado pudo provocarlo ella o no, y las dos posibilidades quedan en pie hasta que un experimento las separe.

Una respuesta hecha a mano de E era falsa y se corrigió: la entrada vieja que se corta ya no cuadra cuando el desagüe se mide en 3. En las diez pruebas anteriores cambiaron las respuestas donde ahora importa si la intervención provocó el cambio; la más seria es que cerrar el desagüe después de la contradicción ya no se da por seguro, porque puede agrandar la fuga.

Pasar estos casos después de corregir no mide generalización: sus respuestas ya se conocían. La primera corrida es la línea base y no se modifica.

## Los mismos hechos con otro origen

GPT preparó diez casos nuevos y los comparó con sus respuestas: 8 pasan y 2 son parciales. Es la segunda línea base, con la versión `de927c7`, y no se modifica: [resultados/casos-gpt-1](resultados/casos-gpt-1/comparacion.md). Los dos parciales (R01 y R06) afirmaban quién provocó una fuga sin poder saberlo.

La causa era general: se quedaba con la explicación de menos fallas también cuando otra contaba exactamente los mismos hechos con otro origen. Ahora hay dos reglas distintas:

- **Mismos hechos, distinto origen.** Ninguna medición las separaría, así que quedan en pie, con el efecto que tendría la intervención en cada una y la acción más barata si fuera la cierta (`Decision.segun`). Solo repetir la intervención las distancia, y nunca del todo: al aplicarla la coincidencia no pide ninguna falla más, al revertirla pide una y al repetirla, dos. Desde dos (`COINCIDENCIAS`) deja de estar en pie y se declara: `coincidencias` dice cuántas fallas pide, y qué efecto y qué acción tendría. Dos es una elección, no un resultado. Estas historias se construyen directamente, sin límite de fallas.
- **Hechos distintos.** Se prefieren las de menos fallas. Es un supuesto y se declara: `alternativas` da las que cuadran con una falla más, y `Decision.si_hay_otra_falla` dice si la acción elegida aguantaría.

Que un flujo tocado no quede como se pidió tiene también dos historias: el ajuste falló, o funcionó y otro cambio lo movió. Son dos supuestos, porque el efecto de la intervención es distinto en cada una.

Que lo provocado vuelva atrás al deshacer la intervención es ahora un supuesto que se puede retirar: un daño que no se revierte.

Las pruebas están en `tests/test_nivel0_origen.py` y se escribieron antes que el cambio. Al ver la salida corregí una respuesta mía incompleta (al repetir la intervención sin que vuelva la fuga, faltaban las historias en que otra entrada la tapa) y cuatro pruebas viejas que afirmaban un origen. Los casos de GPT son ya de desarrollo: que pasen no mide generalización.

## Qué se sabe y por qué se para

`cierre.py` termina cada investigación con dos cosas:

- **Tabla de afirmaciones** sobre el sistema, más una fila para la acción recomendada: en qué se apoya cada una, qué la invalida y qué cambiaría si fuera falsa. No hay porcentaje de confianza y la tabla no decide si se sigue.
- **Razones de cierre**, por separado para actuar y para explicar, y qué queda pendiente si algún resultado todavía cambiaría la respuesta:

| Razón | Cuándo la pone |
| --- | --- |
| suficiencia | hay una acción asegurada, o está asegurado que ninguna cumple; para explicar, queda una sola explicación |
| robustez | quedan varias explicaciones y la decisión es la misma en todas |
| indistinguibilidad | ni las mediciones ni las acciones de la lista separan explicaciones que importan |
| límite económico | medir daría con algo más barato, pero cuesta más de lo que ahorra |
| límite material | otro instrumento, o una medición hecha a tiempo, las habría separado |
| insuficiencia estructural | ninguna pieza alcanza |
| límite computacional | hay explicaciones con dos fallas más, o con más, que no se examinaron. Nunca es la única razón |

Al cerrar la explicación dice además qué casualidades da por supuesto que no ocurrieron (`supone`), con cuántas fallas más, y hasta dónde buscó (`busqueda`). «Aguanta una falla más» es todo lo que la tabla puede decir de una afirmación: siempre hay un número de fallas que la tumba.

`contra_atms.py` compara esa tabla con el ATMS completo en problemas pequeños; el programa no lo usa. Resultado antes de corregir S02 y S06: `resultados/contra-atms/informe.md`. Después: `resultados/contra-atms/despues-de-corregir.md`.

### Qué invalida una afirmación

Son tres preguntas, y contestar la primera no contesta las otras:

| Pregunta | Qué responde |
| --- | --- |
| ¿Cuántas fallas más que la explicación preferida la invalidan? | El número menor, y todas las historias con ese número. Se busca sin límite. Cero quiere decir que ya es falsa en una explicación en pie |
| ¿Qué tan plausibles son esas fallas? | «Desconocida», siempre: ningún dato del caso dice qué tan seguido ocurren ni si varias comparten una causa |
| ¿Qué pasa si nos equivocamos? | Si cambia solo la explicación, también la intervención, o si el objetivo podría no cumplirse. El costo es «desconocido», siempre: el caso trae el precio de medir y de actuar, no el de fallar |

La consecuencia es la de las historias con menos fallas; con más podría ser peor. La acción recomendada siempre es «condicionada»: puede fallar al aplicarla, y aparte se cuenta cuántas fallas harían falta solo con lo que ya ocurrió. Una falla que hoy vale cero no se cuenta.

Las respuestas de `correr.py` conservan `para_actuar` y `para_explicar`: si hace falta, mirando hasta una falla más.

Las pruebas (`tests/test_nivel0_invalida.py`) se escribieron antes. Tres respuestas mías se corrigieron al ver la salida, y la cuenta de cada una está en la prueba.

### Cómo se probó el cierre

Las pruebas (`tests/test_nivel0_cierre.py`) se escribieron antes. Dos respuestas mías se corrigieron al ver la salida: que la fuga de R01 no dependía de ningún supuesto, y que en R06 estaba asegurado que ninguna acción cumple.

## Casos en archivo

```powershell
python -m prototipos.nivel0.correr carpeta-con-casos respuestas.json
```

Lee todos los `.json` de la carpeta y anota lo que Buffalo responde tras cada paso. El formato está en [ejemplos/fuga.json](ejemplos/fuga.json) y se explica al principio de `correr.py`. La respuesta esperada va en otro archivo, fuera del repositorio.

## Quién dirige

En los casos en archivo, los pasos los escribimos nosotros. `dirigir.py` quita eso: recibe el encargo (qué se pregunta, con qué prioridad, presupuesto, minutos y nivel mínimo) y da una orden por turno: medir, aplicar, esperar y leer, o cerrar. El núcleo no cambió. Cada orden lleva qué pregunta, qué resultado cambiaría la conclusión, cuánto cuesta y qué consecuencias tiene.

```powershell
python -m prototipos.nivel0.doce prototipos/nivel0/resultados/doce/otra-corrida
```

Corre cuatro mundos que empiezan igual (nada falla, medidor que se desvía, fuga inducida, fuga independiente) por tres propósitos (actuar, explicar, ambos con prioridad en actuar). Un simulador aparte contesta solo lo que se le pide. Lo esperado (`doce/esperado.json`, commit `3641708`) se guardó antes de que existiera `dirigir.py` (`1bbfafa`), y las reglas se probaron en otro recipiente (`tests/test_nivel0_dirigir.py`).

- [Primera corrida](resultados/doce/primera-corrida.md), sin tocar: 10 de 12 sin diferencias. Las otras dos eran un error del calificador, que leía mal el orden esperado. Al leer las actas apareció uno de Buffalo: anunciaba que el experimento dejaría una sola explicación, y podían quedar dos o tres.
- [Segunda corrida](resultados/doce/segunda-corrida.md), con los dos errores corregidos: mismas órdenes, mismos cierres, 12 de 12. Repetidas sobre `6fc828b`, las órdenes son las mismas.

Lo que decidí al escribirlo y se puede cambiar:

- Una acción basta para «actuar» si cumple en todas las explicaciones en pie. Al cerrar se dice con cuántas fallas más caería: en las ocho que piden actuar, una.
- «Explicar» incluye intervenir una vez. Sin eso los cuatro mundos son idénticos: se mide la entrada y se cierra.
- Un experimento que puede quitar una solución se advierte. Solo se hace si actuar no tiene prioridad sobre explicar.
- Se leen dos marcas tras cada intervención. En estos cuatro mundos bastaba una; la segunda sirve para notar que un flujo no es constante.
- En «ambos», la entrada se mide antes de actuar ($3). En estos cuatro mundos no cambió ninguna conclusión: es un seguro para cuando falla la entrada o el desagüe no obedece.

`examen.py` corre a Buffalo con mundos y presupuestos que escriba otra persona, con lo oculto y la clave en archivos aparte. El formato, las reglas de cierre y las fallas conocidas están en [EXAMEN.md](EXAMEN.md). Solo corre la versión congelada, `54b88f2`.

Límites que se vieron: no combina acciones, así que tras el experimento en la fuga independiente no encuentra cómo dejar de perder agua, aunque dos acciones seguidas sí lo lograrían. No compara el valor de saber la causa con lo que cuesta: respeta límites y prioridades. La clave y el programa son del mismo autor.

## ¿Deduce estructura?

No. «Otra entrada», «otra salida» y «desvío del medidor» están escritas en `nucleo.py` desde el principio, en cero. Buffalo elige cuál activar y calcula su tamaño. Con flujos constantes esas dos salidas y entradas alcanzan para cualquier flujo que falte, porque son lo que le sobra o le falta al balance; no dicen qué es ni dónde está. Cuando ningún flujo constante cuadra (P10 y J), reconoce que sus piezas no alcanzan, pero no propone una nueva.

## Lo que esto no demuestra

- El mundo es el que el núcleo supone. Que pase las pruebas no dice que sirva para un negocio, donde los flujos cambian con la hora y las mediciones fallan.
- Solo encuentra causas que estén en su lista de moléculas. Si la causa es otra, la nombra con la pieza que más se le parece o dice que no cuadra.
- Elige entre las acciones y mediciones que se le dan; no las inventa. El núcleo tampoco propone esperar y volver a medir, que a veces sería más barato; `dirigir.py` solo espera tras intervenir.
- Las explicaciones que cuentan otros hechos se buscan hasta con una falla más que la más corta. Si hay otras, lo dice, pero no las lista.
- Que dos cambios a la vez en el mismo flujo se tapen justo no deja rastro. Después de cualquier intervención se declara como supuesto, sin nombrar cuáles.
- Cuenta fallas como si cada una fuera independiente. Tres pueden venir de una sola causa común.
- Cuando hay varias formas de explicar una contradicción, toma las que retiran menos supuestos. Es una preferencia, no una prueba: dos fallas a la vez pueden dar los mismos números que una.
- Cambiar los nombres demuestra que el núcleo no los mira. No demuestra que una cafetería se comporte como un recipiente.
- La referencia y el núcleo no comparten código, pero los escribió el mismo autor.
- Con flujos que no son constantes no concluye nada más que el promedio. Eso es el nivel 1.
