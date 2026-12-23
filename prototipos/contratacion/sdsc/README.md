# Adaptador para el primer ensayo de contratación en SDSC

Conecta la investigación de contratación con una sesión de SDSC (personal v2, perfil `contratacion_v2`). Está hecho solo con el contrato público y las condiciones de evaluación. No se abrió el repositorio de SDSC, ni su evaluador, ni ninguna sesión real.

| Archivo | Qué hace |
| --- | --- |
| `sesion.py` | Habla con el servidor. Guarda cada petición y respuesta, sin la clave. No reenvía un avance sin ver antes si llegó |
| `adaptador.py` | Traduce el servidor al contrato de `CONTRATO.md` |
| `regla.py` | La regla sencilla contra la que se compara |
| `correr.py` | Corre una estrategia y deja `entrega.json`, las proyecciones, los informes y la bitácora |
| `simulado.py`, `medir.py` | Servidor de mentira hecho con el contrato, y la comparación sobre él. No validan nada |

## Correrlo en Windows

Hace falta Python 3.10 o posterior y Git. En PowerShell, una sola vez:

```powershell
git clone https://github.com/yudocyudoc/buffalo-lab.git
cd buffalo-lab
git checkout COMMIT_CONGELADO        # está en el PR 28
python -m pip install numpy
```

Ensayo sin tocar nada real. En una ventana se deja abierto el servidor de mentira y en otra se corre Buffalo:

```powershell
python -m prototipos.contratacion.sdsc.simulado 1 8765
```

```powershell
$env:SDSC_CLAVE = "clave-de-prueba"
python -m prototipos.contratacion.sdsc.correr http://127.0.0.1:8765 entregas\ensayo-buffalo buffalo
```

Con el servidor de GPT es igual, cambiando dirección y clave. **Cada estrategia necesita su propia sesión, su clave y una carpeta nueva:**

```powershell
$env:SDSC_CLAVE = "clave de la sesión de Buffalo"
python -m prototipos.contratacion.sdsc.correr DIRECCION_1 entregas\negocio01-buffalo buffalo

$env:SDSC_CLAVE = "clave de la sesión de la regla"
python -m prototipos.contratacion.sdsc.correr DIRECCION_2 entregas\negocio01-regla regla
```

La tercera estrategia es `mantener`. Buffalo tarda alrededor de medio minuto por negocio. En cada carpeta queda:

| Archivo | Qué es |
| --- | --- |
| `entrega.json` | Lo que se manda a evaluar: conclusión, opción exacta, `miran`, `sensibilidad_miran`, `evidencia`, proyecciones, gastos, versión del código y diario completo |
| `proyeccion_1.json`… | Lo que se esperaba, escrito con su huella antes de cada avance |
| `informe_1.md`… | Lo mismo, para leer |
| `bitacora.jsonl`, `respuestas/` | Cada petición y lo que contestó el servidor. No incluyen la clave |

Si se corta, se repite la misma orden con la misma carpeta y sigue donde iba. Con la carpeta sola se puede rehacer todo sin servidor.

## Criterio fijado antes del ensayo

- **Requisitos.** Versión 2 y perfil `contratacion_v2`. Si falta alguno, se detiene. Si el dueño no dio el pico, el costo del turno o el margen, la conclusión es `falta_evidencia` y no se gasta nada.
- **Opciones.** Solo las de `personal.opciones` y mantener. El objeto se devuelve tal como llegó.
- **Ventana.** El día completo de lunes a sábado, 52 cuartos de hora, de 7 a 20. No queda trabajo fuera. Los domingos no se modelan ni se comparan.
- **Registros.** Los 48 días de lunes a sábado más recientes; 24 si el pico cambió entre las dos mitades. Se dejan fuera los días con menos de la mitad de los tickets normales para ese día de la semana. No hay un mínimo universal de semanas: lo que se exige es que lo proyectado se distinga del ruido medido en ese negocio.
- **Unidades.** En la barra se cuentan tickets. El tiempo por ticket es el tiempo por artículo del cronómetro multiplicado por los artículos por ticket.
- **Cuándo observar.** Contar el pico y cronometrar 3 o 6 días (5 puntos), si vale más de lo que cuesta. El sensor se pide siempre, porque sus 2 puntos no cuestan pesos y no quitan otra medición. Se guardan 3 puntos para contar después de aplicar.
- **Cuándo parar.** Cuando ninguna medición ni prueba ahorra más de lo que cuesta, contando la demora, sobre 78 días. Los puntos, los días y los avances son tres topes separados: lo que no cabe en alguno no se considera.
- **Prueba o aplicación.** Prueba alterna de 12 días solo si paga su costo. Si no, se aplica seguido hasta 24 días y se compara con los registros del mismo día de la semana.
- **Demanda que cambia.** Al aplicar seguido se descuenta del pico el 70 % de lo que variaron los tickets fuera del pico, y se suma un 2 % de duda. No protege de algo que solo ocurra en el pico.
- **Espera.** Se descarta la opción que empeore la espera completa más de lo que el dueño acepta en la mitad o más de alguna explicación.
- **Aprendizaje.** Se supone que alguien nuevo rinde como los demás tras 18 días trabajados. Cada informe separa lo que daría al empezar de lo que daría después.
- **Quienes miran y siguen.** Se declara `"miran": "desconocido"` y no se toma como cero. En cada caso se calcula si cambiaría la decisión:
  - Cada modelo en pie propone cuántos podrían ser. Se reparten en seis tramos y en cada uno se decide otra vez con la misma regla. Si la decisión cambia entre dos tramos, ahí está el umbral; si no cambia, se dice que aguanta en todo el intervalo.
  - De cada tramo se informa cuántos comprarían con el cambio, cuántos vienen de los que hoy dejan la fila, cuántos tickets más cabrían después y los pesos por día. Un ticket se cuenta en un solo origen.
  - Se repite la decisión suponiendo que ninguno de ellos comprara.
  - Se dice qué conteo en la puerta lo pondría a un lado u otro del umbral y cuántos pesos valdría, y desde cuántos tickets se vería en las ventas.
  - Si no hay modelo o faltan datos del dueño, dice qué falta.
- **Conclusión.** `cambiar`, `conviene_mantener`, `nada_compensa`, `falta_evidencia` o `sin_modelo`. Las dos últimas no llevan opción.

## La regla sencilla

Usa los mismos datos, opciones y topes, y no simula.

1. Cuenta el pico tres días (3 puntos). Si ni la fila ni los pedidos pendientes llegan a 0.5 en promedio, mantiene. El umbral empezó en 2; se bajó porque en negocios propios era el que más favorecía a la regla.
2. Refuerza el puesto que más acumula. Si es la barra y el dueño dice que no cabe otra persona, mantiene.
3. Elige la opción publicada que cubre más horas del pico en ese puesto. A igual cobertura: mover un turno, luego reasignar (solo si en el otro puesto se acumula menos de 1), luego contratar.
4. La aplica dos semanas seguidas y cuenta el pico (3 puntos).
5. La deja si los tickets de más pagan su costo y la espera no crece más de lo que acepta el dueño. Si no, mantiene.

Los tickets de la regla reciben la misma corrección por cambios de demanda.

## Qué permite distinguir el presupuesto

Lo más pequeño que se vería en las ventas del pico, con 2.5 desviaciones, y ventas que varían 1.2 veces lo que daría el puro azar:

| Tickets por pico | Dos semanas alternas (6 y 6 días) | 12 días seguidos contra 48 de registro | 24 días seguidos contra 48 de registro |
| --- | --- | --- | --- |
| 60 | 13 | 8 | 7 |
| 100 | 17 | 11 | 9 |
| 150 | 21 | 14 | 12 |

En los negocios de mentira un turno se paga con 3 a 5 tickets por día. **Con 28 días las ventas no pueden confirmar una contratación que apenas se paga, y alternar días lo empeora.** Por eso la decisión se apoya en la fila, los pendientes, los que se van y los tiempos, y las ventas sirven para descartar efectos grandes que no aparecen.

## Prueba en negocios propios

24 negocios de `simulado.py`, con el código congelado. Los hizo el mismo autor con el mismo tipo de mecanismos que supone Buffalo, y se usaron para corregir fallos: **no valida nada ni anticipa el resultado en SDSC.**

| Quién decide | Exactas | Toleradas | Malas | No decide | Pesos por caso en 78 días, si se aplicara desde el primero | Pesos de observar |
| --- | --- | --- | --- | --- | --- | --- |
| Buffalo | 21 | 0 | 1 | 2 | 44,664 | 656 |
| Regla sencilla | 18 | 2 | 4 | 0 | 38,399 | 1,875 |
| Lo mejor posible | 24 | | | | 45,830 | |

- Las 2 abstenciones cuentan aquí como mantener. Con 24 negocios la diferencia no es concluyente.
- **Cuánto depende de quienes miran y siguen.** Dándole ese dato a Buffalo, la decisión cambió en 2 de 24: una mejoró y otra empeoró. Sin el dato, encontró un umbral en 5, y en los otros 19 la decisión aguanta en todo lo que los datos permiten.
- El umbral es del modelo. Que aguante en todo el intervalo no prueba que el modelo sea el correcto.
- Fallos que esto destapó y se corrigieron: un cambio de demanda durante la aplicación pasaba por efecto del cambio; los días en que el refuerzo falta contaban como trabajados en la precisión; la cuenta de clientes que regresan se rompía con esperas enormes.

Detalle en `resultados/`.


## Lo que el contrato no dice y aquí se supuso

Cada punto cambia un número. Si la respuesta es otra, se corrige el adaptador antes del ensayo.

1. **Sensor.** ¿Cómo se llama la columna del conteo, y trae historial o solo lo posterior a habilitarlo? Se busca `entradas`, `personas` o `cantidad`, y se usa si trae los días del registro.
2. **Hora en `pos`.** ¿Trae minutos? Si solo trae la hora, los tickets se reparten por igual entre sus cuartos.
3. **Pedidos remotos.** ¿Aparecen en `pos`, y cómo se reconocen? Se supone que todo ticket pasa por la caja y por la barra.
4. **Artículos sin preparación.** ¿Hay artículos que no pasan por la barra? ¿Cuáles? Se supone que todos pasan.
5. **Lote.** ¿Lo prepara una sola persona de principio a fin? Se supone que sí, y que `minutos` es tiempo de esa persona.
6. **`costo_turno`.** ¿Vale igual para una opción de 4 horas que para una de 6? Se cobra entero en cualquier contratación.
7. **`mover_turno` y `reasignar`.** ¿`inicio` y `fin` son el turno nuevo completo al mover, y solo el tramo que cambia de puesto al reasignar? ¿`puesto` es siempre el destino? Se supone que sí a todo.
8. **`pico`.** ¿Son dos fotos por hora? Se cuenta qué parte del pico cubren los `se_van` según las filas que lleguen.
9. **`nomina_extra`.** ¿Una ausencia no deja fila, o la deja en cero? Se aceptan las dos; esos días no cuentan como días con el cambio.
10. **Turnos pasados.** ¿El historial se generó con los mismos turnos que publica `personal.turnos`? Se supone que sí.
