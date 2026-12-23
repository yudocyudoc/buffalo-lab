# Tabla rápida contra ATMS

Versión examinada: `f0f4d52`, sin corregir nada. Comparación: `58b5e30` y siguientes, en `prototipos/nivel0/contra_atms.py`. Lo que contaba como error y como pérdida se escribió y se guardó antes de la corrida completa.

## Qué se comparó

- **285 estados con una intervención o ninguna**: 105 de los casos R01–R10 y S01–S10, y 180 problemas al azar con hasta tres fallas a la vez. Son 1,982 afirmaciones.
- **La referencia**: todos los conjuntos mínimos de supuestos que sostienen cada afirmación, y todas las contradicciones, en el ATMS de IGC, sin límite de fallas.
- **Los estados con dos o tres intervenciones** (R01, R06, S02, S04, S08 y S10) se examinaron de otra forma: listando todo lo que cuadra con dos fallas más. Ahí el ATMS completo tarda demasiado (ver Costo).
- **La referencia también se comprobó**: en 8 problemas se revisaron una por una las 131,072 combinaciones de supuestos. Ninguna diferencia.

Límite: los dos métodos usan las mismas ecuaciones y la misma aritmética. Esto comprueba la búsqueda, no si las ecuaciones describen bien el recipiente. S06 muestra por qué importa.

## 1. ¿Qué considera demostrado cada método?

En esto coinciden. Diferencias en las 1,982 afirmaciones:

| Pregunta | Diferencias |
|---|---:|
| En qué explicaciones se sostiene cada afirmación | 0 |
| Qué supuesto, él solo, la tumba | 0 |
| Si le basta con su propia medición | 0 |
| Si la acción está asegurada en las explicaciones en pie | 0 |
| Qué explicaciones hay hasta con una falla más | 0 |
| Lo que la tabla da por fuera de duda, ¿aguanta una falla más? | **30** |

Las 30, en 20 estados, son errores de la tabla rápida frente a su propio límite. Ejemplo, R10 tras medir la entrada: dice «no está en duda», pero basta con que esa medición esté mal. Causa: cuando ya hay algo que explicar, no prueba a sumarle una falla suelta. En una copia con ese cambio desaparecen las 30.

La diferencia de fondo es de significado. **«No está en duda» solo quiere decir «aguanta una falla más».** En los 256 casos en que la tabla lo dice con razón, el ATMS halla cómo tumbar la afirmación: con dos fallas más en 194 y con tres en 62.

## 2. ¿Qué alternativas desaparecen al limitar la búsqueda?

- Con una intervención o ninguna quedan fuera 4,927 explicaciones, repartidas en 131 de los 285 estados. Necesitan entre dos y cinco fallas más.
- Todas ellas cuentan hechos distintos de los preferidos. Ninguna cuenta los mismos hechos con otro origen.
- Con tres intervenciones sí aparecen de esas: 4 en S02, 1 en S08 y 1 en S10 (con dos intervenciones, ninguna en los seis casos). **Estas son las graves**, porque ninguna medición las separa y la regla de Buffalo dice que entre ellas no se prefiere ninguna. El límite incumple esa regla.

## 3. ¿Cuándo cambia una recomendación?

- **Si se conserva la preferencia por menos fallas: nunca en lo examinado.** La acción elegida es la misma con límite y sin él, porque esa regla solo mira las explicaciones con menos fallas. En S02, S08 y S10 tampoco cambia con las historias ocultas.
- **Si se exigiera que la acción cumpla en todas las explicaciones compatibles: siempre.** En los 190 estados con decisión tomada hay alguna combinación que la tumba. Buffalo no recomendaría nunca nada, ni concluiría que ninguna acción sirve. La preferencia es inevitable; lo que falta es declararla.
- En 161 de esos 190 basta una falla más, dentro del límite. **En los otros 29 hacen falta dos o tres, y la tabla no dice cuántas.**
- La columna «hace falta para actuar» sí cambia: 51 afirmaciones marcadas «sí» son prescindibles según el ATMS, si se admiten dos fallas más o tres.

## 4. ¿Cuándo declara suficiencia antes de tiempo?

| Caso | Causa | ¿Lo arregla el ATMS completo? |
|---|---|---|
| S02 | Límite de búsqueda: la coincidencia exige dos fallas más | Sí, o subir el límite a dos |
| S06 | Falta una pieza: un solo supuesto mezcla «el ajuste falló» con «funcionó y algo lo tapó» | **No** |

**S02**, en una copia con el límite en dos:

| | Límite actual | Límite en dos |
|---|---|---|
| Historias en pie | 1 | 5 |
| Efecto total | +2 | entre +2 y +4 |
| Nivel sin intervenir | 100 | entre 92 y 100 |
| Cierre para explicar | suficiencia | indistinguibilidad; queda probar C ($3) |
| Tiempo | 0.7 s | 6.8 s |

**S06**, separando ese supuesto en dos en otra copia:

| | Tabla rápida | ATMS completo |
|---|---|---|
| Piezas actuales | 1 explicación, suficiencia | 1 explicación |
| Supuesto separado | 2 explicaciones, indistinguibilidad | 2 explicaciones |

- El cierre cuenta explicaciones y no mira si el efecto quedó determinado. Por eso no comunica la incertidumbre que el cálculo conserva (efecto entre 0 y 3).
- Hay además un error directo: a «¿qué medir para saber cuánto hizo la intervención?» responde «nada», cuando no lo sabe.
- No es exclusivo de S06. En los 180 problemas al azar, 31 cierran por suficiencia habiendo una falla, y en 12 de ellos el efecto no está determinado, siempre por este supuesto.

## Una consecuencia que conviene decidir

La coincidencia nunca se elimina, solo se encarece. En S02:

| Tras | Fallas que añade la coincidencia |
|---|---:|
| Aplicar A | 0 |
| Revertir A | 1 |
| Repetir A | 2 |

Y vale también para una intervención normal. En S01, «el ajuste falló y el desagüe bajó solo lo mismo» cuadra con todos los datos. Si Buffalo no pudiera cerrar mientras quede una coincidencia, no cerraría nunca, ni siquiera S01.

Propuesta: mostrarla siempre, con cuántas coincidencias exige, y cerrar solo como «suficiente si se acepta que no hubo esas coincidencias».

## Los tres estados de conocimiento

| Estado | Qué haría falta para afirmarlo |
|---|---|
| No hay otra explicación compatible | Agotar la búsqueda. Solo vale para las piezas que Buffalo conoce |
| No encontré otra hasta N fallas más | Decir N |
| No busqué más allá de N | Razón de cierre «límite computacional» |

Hoy el JSON no distingue ninguno de los tres. Coincido con añadir «límite computacional». S06 muestra que hace falta una advertencia más: agotar la búsqueda no descubre una historia para la que no hay pieza.

## Costo

| | Tabla rápida | ATMS completo |
|---|---:|---:|
| 285 estados, hasta una intervención | 2 minutos | 75 minutos |
| El peor estado | — | 5 minutos y medio |
| S04, dos intervenciones, solo las contradicciones | — | 4 minutos y medio |
| S02, tres intervenciones, solo las contradicciones | — | sin terminar en 20 minutos |

Tiempos con varios procesos a la vez en la misma máquina; sirven para comparar, no como medida exacta.

## Corrección que propongo, todavía sin hacer

1. Separar en dos el supuesto de los flujos que la intervención toca (S06).
2. Construir directamente las historias con los mismos hechos y otro origen, sin depender del límite, y decir cuántas coincidencias exige cada una (S02).
3. Que el cierre distinga los tres estados y añada «límite computacional», con N a la vista.
4. Corregir la respuesta sobre qué medir para saber cuánto hizo la intervención.
5. Corregir los 30 desacuerdos de la tabla con su propio límite.

La 1 cambiará respuestas de casos que hoy pasan, porque «el desagüe no quedó como se pidió» se dividirá en dos. El ATMS queda como referencia: la comparación se puede repetir con cada versión.
