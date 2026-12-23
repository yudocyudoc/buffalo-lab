# Contrato entre la investigación y un negocio

Lo que Buffalo necesita de un negocio, real o sintético, para investigar «¿me conviene contratar a otra persona en las horas pico?». Son datos fijos y cuatro operaciones. Es lo único que ve: nada de esto trae parámetros, causas ni resultados de un evaluador. `casos.NegocioSintetico` es una implementación de ejemplo.

El mundo, sus parámetros y la evaluación son de quien lo construye. Aquí solo se acuerda qué se puede observar y qué se puede cambiar. El adaptador para SDSC está en [`sdsc/`](sdsc/README.md).

## Datos fijos: `negocio`

El día se divide en cuartos de hora. Son 32 (8 horas) en los negocios propios y 52 (13 horas) en SDSC; todas las listas tienen el mismo largo.

| Campo | Qué es |
| --- | --- |
| `pregunta` | La pregunta del dueño, con sus palabras |
| `pico` | Lista de verdadero o falso: qué cuartos de hora son pico. Un solo tramo seguido; con dos picos, se investiga uno por vez |
| `personal` | `{"caja": [...], "barra": [...]}`: personas por cuarto de hora. Al menos una en cada puesto |
| `turno_movible` | `{"puesto", "desde", "hasta"}` si hay un turno que se podría mover al pico, en cuartos de hora; `None` si no |
| `horas_minimas_turno` | Lo más corto que se puede contratar |
| `costo_turno` | Pesos por día de una persona más, con todo |
| `costo_observar_dia` | Pesos por día de alguien que observe |
| `margen_ticket` | `[bajo, alto]`: pesos que deja un ticket después de insumos |
| `espera_extra_aceptable` | Minutos que el dueño acepta que empeore la espera completa |
| `dias_en_juego` | Opcional. Días de trabajo sobre los que se hacen las cuentas; 78 si no se dice |
| `costo_deshacer` | Opcional. Pesos de terminar una contratación que no resultó; 0 si no se dice. Con 0, contratar y corregir a las cuatro semanas sale barato y probar antes casi nunca se paga |

Un negocio puede precisar más. Todo esto es opcional, y sin ello nada cambia:

| Campo | Qué es |
| --- | --- |
| `opciones` | `{nombre: {"personal", "costo", "hace"}}`. Si está, se comparan esas y ninguna otra. Las contrataciones empiezan por `contratar`. `costo` son los pesos por día de esa opción, según sus horas; `costo_turno` queda solo para la tolerancia |
| `remotos` | Opcional. Pedidos por cuarto de hora que entran directo a la barra, sin pasar por la puerta, la fila ni la caja, en la misma unidad que `pedidos_grupo`. Con él, `tickets` trae solo los que pasan por la caja. Se toman como fijos: el cambio no los aumenta ni los reduce |
| `fuentes` | `{nombre: {"da": [...], "dias", "observadores"}}`: mediciones que juntan varias de las de abajo |
| `ruido_tickets` | Cuánto varían los tickets del pico entre días iguales, en veces la raíz de su media |
| `cambio_de_demanda` | Parte de los tickets del pico que puede moverse por causas ajenas al comparar con registros |
| `cobertura_salidas` | Qué parte del pico cubre el conteo de `se_van` |
| `pendientes_sin_empezar` | Los pendientes no incluyen lo que ya se está preparando |
| `no_mide_desistir` | Nadie cuenta a quienes miran y siguen. La investigación calcula desde cuántos cambiaría la decisión |
| `contar_al_seguir` | Se puede contar el pico después de aplicar un cambio |
| `rangos`, `error_cronometro` | Rangos de partida y error de los tiempos |

Si el negocio tiene topes, `limites()` devuelve lo que queda: `{"dias", "avances", "fuentes"}`.

## `registros()`

Lo que ya existe, sin costo ni demora. Al menos dos semanas de días comparables, todos con el `personal` de arriba.

| Clave | Forma | Si falta |
| --- | --- | --- |
| `tickets` | Días × cuartos de hora: tickets cobrados, por hora de pago | Indispensable. Un día con falla de registro se deja fuera completo |
| `entradas` | Igual: personas que cruzan la puerta, con los errores del sensor | `None`. La investigación sigue sin ella |
| `dia_semana` | Una lista: qué día es cada fila, de 0 a 6. Con ella cada día se compara con los del mismo día | Se compara con el promedio |
| `pedidos` | Una lista: cuántos pedidos lleva cada ticket | Indispensable, salvo que `negocio` traiga `pedidos_grupo` y `lote` |

## `preguntar(clave)`

Lo que el dueño cree. Sin costo. Puede estar equivocado: la investigación lo guarda como dicho por él, no como medido, y lo retira si después nada cuadra.

- `"cabe_otra_en_barra"` devuelve `"sí"`, `"no"` o `"no sé"`.

## `observar(fuente, dias=3)`

Días nuevos con la operación de siempre. Devuelve `None` si el negocio no puede darlo; la investigación lo anota y sigue con otra fuente.

| Fuente | Devuelve | Demora |
| --- | --- | --- |
| `"contar_fila"` | Por día, `{"formados", "pendientes"}`: promedio en el pico de grupos formados (sin contar al que paga) y de pedidos pendientes | 3 días |
| `"contar_salidas"` | Por día, `{"se_van", "miran"}`: grupos que un observador notó que dejaron la fila, o que miraron desde la puerta y siguieron de largo | 3 días |
| `"cronometrar"` | `{"cobro": [...], "preparacion": [...]}`: unos 40 tiempos de cada uno, en minutos por persona | 1 día |

**`se_van` y `miran` no son el número exacto de grupos que se van.** Son lo que alguien alcanzó a notar. La investigación supone que nota entre la mitad y todos. Cualquiera de las dos puede venir en `None`.

## `probar(accion, personal, dias, alternar=True, contar=True)`

Aplica un cambio y devuelve lo que pasó. `None` si el dueño no lo acepta; la investigación lo anota y compara lo que queda.

- `accion`: el nombre del cambio, de la tabla de abajo.
- `personal`: las personas por cuarto de hora con el cambio, igual que en `negocio`. Alguien recién contratado va aparte, en `caja_nuevo` o `barra_nuevo`, porque al principio rinde menos.
- `alternar`: un día sin el cambio y otro con él. Si es falso, todos los días llevan el cambio.
- `contar`: hay alguien observando el pico. Si es falso, solo se necesitan los tickets.

Devuelve una lista con un elemento por día:

| Clave | Qué es | Si falta |
| --- | --- | --- |
| `con` | Si ese día llevaba el cambio | Indispensable |
| `tickets_pico` | Tickets cobrados en el pico | Indispensable |
| `formados`, `pendientes` | Como en `contar_fila` | `None` |
| `se_van` | Como en `contar_salidas` | `None` |

| Cambio | Qué se hace |
| --- | --- |
| `mover_a_caja`, `mover_a_barra` | En el pico, una persona pasa de un puesto al otro |
| `horario_caja`, `horario_barra` | El turno movible se pone en el pico, en ese puesto |
| `contratar_caja`, `contratar_barra` | Una persona más, en un turno que cubre el pico |

No existe el cambio que dejaría un puesto vacío.

## Lo que la investigación entrega

Para que un evaluador la califique sin que ella vea la verdad:

- `proyeccion_1.json`, `proyeccion_2.json`…: lo que espera de cada cambio, escrito con su huella antes de aplicarlo.
- `investigacion.json`: cada paso, con lo que pidió, lo que costó y la decisión. La conclusión es una de cinco: `cambiar`, `conviene_mantener`, `nada_compensa`, `falta_evidencia` o `sin_modelo`. Las dos últimas no son una recomendación de dejar todo igual y conviene calificarlas aparte.

## Lo que hoy no cabe

Una misma persona que cobra y prepara a la vez, dos picos el mismo día, mesas, ventas para llevar en otra fila, comprar equipo y cambios de demanda durante la investigación. Si el mundo los tiene, la investigación puede quedarse sin modelo o equivocarse; sería útil saber cuál de las dos cosas hace.
