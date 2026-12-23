# Nivel 0: un recipiente de agua

El problema más pequeño en el que Buffalo puede hacer una investigación completa y nosotros saber, sin usar Buffalo, si la hizo bien: una acumulación, flujos constantes y mediciones exactas.

```powershell
python -m prototipos.nivel0               # la investigación, contada en una página
python -m prototipos.nivel0 cafeteria     # el mismo problema con otros nombres (o justicia)
python -m unittest tests.test_nivel0 -v   # las pruebas; unos 15 segundos, sin instalar nada
```

## Cómo trabaja

| Archivo | Qué hace |
| --- | --- |
| `nucleo.py` | Escribe las ecuaciones del problema. Cada una lleva anotado qué hay que suponer para creerla |
| `algebra.py` | Entre qué valores puede estar una cantidad, con fracciones exactas |
| `../atms.py` | El ATMS de IGC (`16b1c04`), sin cambios: en qué supuestos se apoya cada conclusión y cuáles no pueden ir juntos |
| `mundo.py` | El recipiente del ejemplo. El núcleo no lo lee |

El modelo mínimo tiene todos los supuestos puestos. Una **molécula** es lo que queda suelto al retirar uno: una salida que nadie declaró, un flujo que cambió solo, una acción que no quedó como se pidió, un medidor que se desvía, una medición equivocada. No hay reglas escritas a mano que digan qué causa corresponde a qué síntoma.

El método no es nuevo: es el diagnóstico con ATMS de de Kleer y Williams, [*Diagnosing multiple faults*](https://www.fs.isy.liu.se/Edu/Courses/DocDiagnos/CourseMaterial/deKleer_Williams_1987.pdf) (1987).

## Las pruebas

`tests/test_nivel0.py` tiene las diez pruebas con respuestas hechas a mano, y `tests/nivel0_referencia.py` genera problemas al azar (una o dos entradas, una o dos salidas) y los resuelve con fórmulas cerradas, sin importar nada del núcleo. Se escribieron y se guardaron antes que el núcleo (commit `b174593`).

Dos respuestas hechas a mano estaban incompletas y se corrigieron después de ver la salida del núcleo; la cuenta de cada una está en la prueba:

- P07: la contradicción también exige suponer que no había una entrada sin declarar que se cortó al actuar.
- P09: con dos cambios a la vez hay tres parejas que cuadran, no una.

## Lo que esto no demuestra

- El mundo es el que el núcleo supone. Que pase las pruebas no dice que sirva para un negocio, donde los flujos cambian con la hora y las mediciones fallan.
- Solo encuentra causas que estén en su lista de moléculas. Si la causa es otra, la nombra con la pieza que más se le parece o dice que no cuadra.
- Cuando hay varias formas de explicar una contradicción, toma las que retiran menos supuestos. Es una preferencia, no una prueba: dos fallas a la vez pueden dar los mismos números que una.
- Cambiar los nombres demuestra que el núcleo no los mira. No demuestra que una cafetería se comporte como un recipiente.
- La referencia y el núcleo no comparten código, pero los escribió el mismo autor.
- Con flujos que no son constantes no concluye nada más que el promedio. Eso es el nivel 1.
