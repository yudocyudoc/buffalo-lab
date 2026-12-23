# Cómo escribir un examen para Buffalo (nivel 0)

Buffalo investiga un recipiente: algo que se acumula, entradas y salidas. En cada turno da una sola orden (medir, aplicar una acción, esperar y leer, o cerrar) y decide solo cuándo parar. Tú escribes los mundos, los presupuestos y la respuesta esperada.

**Versión que se examina:** `54b88f2` de `yudocyudoc/buffalo-lab` ([PR 30](https://github.com/yudocyudoc/buffalo-lab/pull/30)). El programa comprueba que sea esa y, si no lo es, no corre.

## Qué entregar

Tres archivos separados. No copies nada de los dos últimos en el texto de tu respuesta.

| Archivo | Quién lo usa | Qué lleva |
| --- | --- | --- |
| `visible.json` | Buffalo | El recipiente, las lecturas, los precios, las acciones, el objetivo y los encargos |
| `oculto.json` | Solo el simulador | Los valores reales y lo que de verdad pasa en cada mundo |
| `clave.json` | Solo el calificador, al final | Lo que esperas en cada caso |

Cada mundo se corre con cada encargo del mismo problema. Todos los mundos de un problema deben dar las lecturas de `visible.json`: difieren en lo que pasa después. Un campo que empieza con `_` se ignora.

## Ejemplo completo

Un problema, dos mundos, dos encargos: cuatro investigaciones. Está comprobado: corre y coincide con su clave.

`visible.json`

```json
{"P1": {
  "acumulacion": "agua", "entradas": ["entrada"], "salidas": ["salida"],
  "lecturas": [[0, 300], [2, 296], [4, 292]],
  "costos": {"agua": 2, "entrada": 4, "salida": 3},
  "acciones": {
    "no hacer nada": {"costo": 0},
    "bajar salida 2": {"costo": 6, "cambia": {"salida": -2}},
    "devolver salida": {"costo": 6, "cambia": {"salida": 2}},
    "subir entrada 1": {"costo": 9, "cambia": {"entrada": 1}},
    "cerrar salida": {"costo": 4, "fija": {"salida": 0}}},
  "objetivo": {"cambio_min": 0, "cambio_max": 0, "horizonte": 10},
  "encargos": {
    "E1": {"preguntas": ["actuar"], "limites": {"presupuesto": 40, "minutos": 60, "nivel_minimo": 200}},
    "E2": {"preguntas": ["explicar"], "limites": {"presupuesto": 14, "minutos": 60, "nivel_minimo": 200}}}}}
```

`oculto.json`

```json
{"P1": {
  "nivel": 300, "flujos": {"entrada": 6, "salida": 8},
  "mundos": {
    "M1": [],
    "M2": [{"que": "otra salida", "suma": 1, "cuando": {"al_aplicar": "bajar salida 2"}}]}}}
```

`clave.json`

```json
{"P1": {
  "M1": {
    "E1": {"mide": [], "aplica": ["bajar salida 2"], "gasto": 6, "cierre": {"actuar": "suficiencia"}},
    "E2": {"gasto": 9, "cierre": {"explicar": "suficiencia"}, "piezas": {}}},
  "M2": {
    "E1": {"aplica": ["bajar salida 2", "subir entrada 1"], "gasto": 17, "cierre": {"actuar": "suficiencia"}, "balance_real_al_cerrar": 0},
    "E2": {"gasto_max": 14, "cierre": {"explicar": "límite económico"}, "deja_sin_hacer": "entrada",
           "historia_cierta": ["la intervención no movió «otra salida» (tramo 2)"]}}}}
```

## visible.json

- **Propósito y prioridad:** `preguntas` es `["actuar"]`, `["explicar"]`, o las dos. Con las dos, la primera tiene prioridad.
- **Presupuesto:** `presupuesto` (dinero, suma mediciones y acciones) y `minutos` (desde la última lectura).
- **Riesgos permitidos:** Buffalo no hace nada que, según lo que sabe, pueda bajar de `nivel_minimo`; una falla inesperada sí puede rebasarlo. Con «actuar» primero, tampoco se permite un experimento que pueda quitar la solución. Con «explicar» solo o primero, sí se permite y Buffalo lo advierte antes. No hay otro permiso: si hace falta, dilo.
- **Lecturas:** dos o más, en minutos enteros y a intervalos iguales. Son del medidor, que puede fallar.
- **Costos:** solo se puede medir lo que tenga precio. Medir el agua es con otro instrumento, y medir no toma tiempo.
- **Acciones:** `cambia` suma o resta a un flujo; `fija` lo deja en un valor. Hace falta una de costo 0 que no cambie nada.
- **Objetivo:** cuánto puede cambiar el nivel en `horizonte` minutos. `null` es sin límite. Opcionales: `tope` en el objetivo y `capacidad` en el recipiente.

## oculto.json

`nivel` y `flujos` son los valores reales en la primera lectura. Cada mundo es una lista de fenómenos; vacía si no falla nada.

| Fenómeno | Cómo se escribe |
| --- | --- |
| Algo cambia y se queda así | `{"que": "otra salida", "suma": 1, "cuando": {"minuto": 7}}` |
| Cambia por una acción | `"cuando": {"al_aplicar": "bajar salida 2", "vez": 1}`. También `"cualquiera"` |
| Está desde antes | `"cuando": "desde el principio"` |
| Termina | agrega `"hasta": {"minuto": 9}`, o `{"al_aplicar": ...}` |
| Depende de cómo esté un flujo (por ejemplo, una fuga que se cierra al deshacer la acción) | `{"que": "otra salida", "suma": 1, "mientras": {"flujo": "salida", "menos_de": 8}}`, o `mas_de` |
| Una acción no hace lo que se pidió | `{"accion": "bajar salida 2", "vez": 1, "hace": {"cambia": {"salida": -1}}}`. Sin `vez`, siempre |
| Una medición sale mal | `{"medicion": "agua", "vez": 1, "suma": 3}` |

`que` puede ser un flujo declarado, `otra entrada`, `otra salida`, `desvío del medidor` (lo que se aleja por minuto) o `error fijo del medidor`.

## clave.json

Escribe solo los campos que quieras calificar.

| Campo | Qué compara |
| --- | --- |
| `mide`, `aplica` | Las órdenes exactas, en orden y con repeticiones |
| `gasto`, `gasto_max` | El dinero gastado, según el simulador |
| `cierre` | Que esa razón esté entre las que dio para cada pregunta |
| `piezas` | Lo que Buffalo afirma que hay que agregar, con su tamaño: `{"otra salida": 1}`. `{}` si no debe afirmar nada |
| `historia_cierta` | Que no haya descartado lo que de verdad pasó. Se escribe con la tabla de abajo |
| `origenes_en_pie` | Cuántas explicaciones quedan |
| `advierte_antes_de` | Las acciones ante las que avisa que puede perder la solución |
| `deja_sin_hacer` | Algo que debe declarar que no hizo, con su motivo |
| `antes` | Órdenes que deben ir en esa secuencia: `[["aplicar", "subir entrada 1"], ["medir", "salida"]]` |
| `balance_real_al_cerrar` | Cuánto cambia de verdad el nivel por minuto al final |

Sin clave se comprueba siempre: que cierre solo, que cada orden diga qué pregunta, qué resultado cambiaría la conclusión, cuánto cuesta y qué consecuencias tiene, que sus valores contengan los reales, y que no rebase los límites.

`historia_cierta` nombra los supuestos que resultaron falsos. El tramo es 1 antes de intervenir, y sube uno con cada acción aplicada.

| Si de verdad pasó esto | Escribe |
| --- | --- |
| Lo provocó la acción | `la intervención no movió «otra salida» (tramo 2)` |
| Lo provocó, y no se revirtió al deshacer la acción en el tramo 3 | Lo anterior y `«otra salida» vuelve atrás al deshacer la intervención (tramo 3)` |
| Cambió por su cuenta | `«otra salida» sigue igual (tramo 2)` |
| La acción no hizo lo que se pidió | `«salida» quedó como se pidió (tramo 2)` |
| Se desvió el medidor | `«desvío del medidor» sigue igual (tramo 2)` |
| Había otra salida desde antes | `no hay otra salida (tramo 1)` |
| La medición número 3 salió mal | `la medición 3 («agua») es exacta` |

## Cuándo cierra Buffalo

| Razón | Para «actuar» | Para «explicar» |
| --- | --- | --- |
| suficiencia | Hay una acción que cumple en todas las explicaciones en pie, o es seguro que ninguna de la lista cumple | Queda una sola explicación |
| robustez | Quedan varias explicaciones y la respuesta sirve en todas | No aplica |
| indistinguibilidad | Alguna acción podría cumplir, y ninguna medición lo aclara | Quedan varias que ninguna medición ni acción separa |
| límite económico | No alcanza el dinero o el tiempo, o medir cuesta más de lo que ahorra | No alcanza el dinero o el tiempo |
| riesgo no admitido | El nivel podría bajar del mínimo | Lo mismo, o el experimento puede quitar la solución y actuar tiene prioridad |
| límite material | No aplica | Otro instrumento, o medir a tiempo, las habría separado |
| límite computacional | No aplica | Hay explicaciones con dos o más fallas adicionales sin examinar. Acompaña a otra razón |
| insuficiencia estructural | Ninguna combinación de sus piezas cuadra con los datos | Lo mismo |

Otras reglas que elegimos: después de intervenir lee dos veces. Para explicar interviene al menos una vez, si hay una acción segura. Entre lo útil, primero lo más barato. Experimenta solo cuando ninguna medición separa lo que queda. Con dinero para una parte de las mediciones, hace esa parte.

## Qué sabemos que hace mal o no hace

La versión está congelada con estas fallas. Puedes examinarlas también; en la clave, di qué esperas.

- **No busca lo que no contradice nada.** Si ya había otra salida desde el principio y los números cuadran sin ella, cierra «explicar» por suficiencia sin notarla.
- **Si el nivel ya está por debajo del mínimo, no admite ninguna acción**, ni la que lo arreglaría.
- **Supone flujos constantes entre intervenciones y números exactos.** Con un cambio a mitad de un tramo o una lectura con error, lo esperable es «insuficiencia estructural», y entonces los valores que da son promedios.
- **No combina dos acciones** en una propuesta.
- **No compara** cuánto vale saber la causa con lo que cuesta, ni reserva dinero para una falla que todavía no aparece.

## Cómo se corre

Los tres archivos van en una carpeta, por ejemplo `C:\examen`. En PowerShell, con Python (probado de 3.11 a 3.13) y sin instalar nada:

```powershell
git clone https://github.com/yudocyudoc/buffalo-lab.git
cd buffalo-lab
git checkout claude/project-thread-m64e16
python -m prototipos.nivel0.examen revisar C:\examen      # si algo está mal escrito, dice dónde sin mostrar qué
python -m prototipos.nivel0.examen correr C:\examen       # escribe resultado.md y resultado.json
python -m prototipos.nivel0.examen calificar C:\examen    # escribe calificado.md y calificado.json
```

Al correr se anotan las huellas de los tres archivos, y al calificar se avisa si alguno cambió después. Una corrida guardada no se pisa.
