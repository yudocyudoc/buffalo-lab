# Rendimiento y equivalencia de la infraestructura de pruebas (PR 5.1 de T0/T1)

Informe del PR 5.1, 10 de diciembre de 2026, sobre `propuesta-t0-t1` en `502c898` (PR 5 fusionado). Aplica el plan aprobado en su versión 2 (`31a93d8`, PR #19, decisiones P1–P5). Solo cambia infraestructura de pruebas; `buffalo_lab/`, el oráculo, el expediente histórico y `main` no cambian.

Los resultados completos de cada pasada están en `pr51/`: un JSON por pasada, con clasificación, pruebas que fallan, motivo, tiempos y eventos del almacén por mutante, y las tablas de comparación.

## 1. Resultado

| | En frío | Con reutilización |
|---|---|---|
| **PR 5: pared total, incluidas línea base y preparación** | **74,1 min** | **33,1 min (−55,3 %)** |
| PR 5: línea base (con reutilización, también la preparación del almacén) | 14,8 min | 12,0 min |
| PR 5: mutaciones (pared, 3 trabajadores) | 59,3 min | 21,1 min |
| PR 5: suma de tiempos por mutante | 175,5 min | 62,5 min |
| PR 5: clasificación | 86 detectadas, 4 equivalentes | 86 detectadas, 4 equivalentes |
| PR 2–4: pared total | 36,9 min | 36,2 min (−1,8 %, sin instantáneas que reutilizar) |
| PR 2–4: clasificación | 76 detectadas, 2 no aplicables, 2 errores | 76 detectadas, 2 no aplicables, 2 errores |

- **Equivalencia de detección (obligatoria).** En el PR 5, los 90 mutantes coinciden en las dos modalidades: misma clasificación, mismas pruebas que fallan y mismo motivo normalizado. En el PR 2–4, los 80 mutantes también coinciden, y el almacén no registró ninguna consulta.
- **Objetivo deseable del 50 %:** alcanzado en el PR 5 (55,3 %), con la preparación de las instantáneas incluida. En el PR 2–4 no hay ahorro que medir, porque sus pruebas no usan instantáneas; esos manifiestos se pasaron en ambas modalidades solo para comprobar que la reutilización no altera nada.
- **Batería integral en frío** con PySD 3.15.0:
  - sobre `502c898`: 246 passed, sin skips, 218 subpruebas (30 min 53 s);
  - con la infraestructura nueva: los mismos 246 identificadores de prueba (comparados con `--collect-only`), 246 passed, sin skips, 218 subpruebas (31 min 12 s).

  La primera medida coincidió en parte con el desarrollo, así que su tiempo no es comparable. La segunda se ejecutó sola.

## 2. Qué se hizo (P1–P5)

- **P1. Manifiestos y ejecutor común** en `tests/mutaciones/`:
  - `pr2.json` a `pr5.json` contienen las 170 mutaciones de los scripts originales sin cambios, con el SHA-256 de cada archivo en su commit de referencia;
  - `ejecutar.py` clasifica en detectada, sobrevive, equivalente, no aplicable o error de infraestructura, y ejecuta sin `-x` para registrar todas las pruebas que fallan;
  - `comparar.py` compara dos pasadas mutante a mutante.
- **P2. Reutilización con invalidación híbrida** (`tests/instantaneas.py`).
  - La clave vincula: el HEAD, la familia (clase y nombre), el código productor, los esquemas, el código de construcción de las pruebas, los fixtures y modelos, la huella del expediente histórico extraído de `0ae4aa6` y el entorno (Python, PySD, NumPy, pandas, xarray).
  - Regla por archivo, con una lista explícita de 32 funciones consumidoras que se excluyen de la huella: evaluación de E1–E5, indicadores, resúmenes, adjudicación e invariantes del contrato sobre adjudicaciones. La lista se revisó a mano y, al publicar, se vigila con `sys.monitoring` que ninguna se ejecute durante la construcción. Esa vigilancia ya detectó un error real durante el desarrollo: la medición envolvía funciones y confundía sus códigos; se corrigió con `inspect.unwrap`.
  - Instantáneas inmutables: publicación atómica, archivos en solo lectura, manifiesto con la huella del árbol y de los datos, verificación al primer uso y copias aisladas para cada prueba.
  - `comprobar_infraestructura.py` comprueba la vigilancia, la huella y el rechazo de instantáneas alteradas o con rutas temporales.
  - Con esta regla, 61 de las 90 mutaciones del PR 5 conservan la clave y 29 la invalidan. Los eventos del almacén lo confirman: 53 mutantes leyeron solo aciertos, 21 no encontraron su clave y construyeron en local, y 12 no usan instantáneas.
- **P3.** Reutilización desactivada por defecto. Sin `BUFFALO_INSTANTANEAS`, las pruebas se comportan como antes; la batería integral en frío es la referencia.
- **P4.** Tres trabajadores, sin `pytest-xdist`. Las pasadas medidas se ejecutaron de una en una, sin otra batería en marcha.
- **P5. Medición** (`tests/medicion.py`, `tests/conftest.py`):
  - se activa con `BUFFALO_MEDICION`;
  - envuelve desde las pruebas PySD, validación, contratos, persistencia, apertura, adjudicación, copia y almacén;
  - mide tiempo exclusivo, sin contar nada dos veces.

## 3. Desglose (PR 5, segundos de proceso acumulados)

| Categoría | En frío | Con reutilización |
|---|---|---|
| Validación estructural (`registro.validar`) | 9 990 | 3 764 |
| PySD (`read_vensim` y `run`) | 474 | 183 |
| Copias | 59 | 46 |
| Apertura del registro | 30 | 14 |
| Adjudicación (sin su registro anidado) | 18 | 14 |
| Contratos de entrada | 7 | 3 |
| Persistencia | 5 | 2 |
| Almacén (consulta, verificación y publicación) | 0 | 28 |
| Pared de las pruebas | 11 209 | 4 295 |

**Hallazgo.** La validación estructural es el 89 % del tiempo de las pruebas y PySD solo el 4 %. El informe del PR 5 atribuía a las corridas unos 2,3 s cada una «con su registro». Ahora se ve que casi todo ese coste es la revalidación del expediente completo en cada propuesta, no la simulación.

La reutilización ahorra porque evita reconstruir instantáneas, y por tanto sus revalidaciones. El tiempo restante de los mutantes que reutilizan (mediana 11,6 s, frente a 131,2 s en frío) es sobre todo la validación de las adjudicaciones que hace cada prueba. La caché de validación estructural queda fuera de este PR; si el investigador la pide, se plantea como prueba de concepto aislada.

## 4. Hallazgos sobre los manifiestos históricos (sin adaptar)

- **No aplicables en el código definitivo:** 2 del PR 4.
  - «cobertura que oculta lo recibido fuera de alcance»: el texto ya no existe, porque el PR 5 reescribió `cobertura`.
  - «H3b indicadores estructurados de E4–E6»: el texto aparece 3 veces y la política es de ocurrencia única.

  Requieren una adaptación justificada que no se ha hecho.
- **Sin detección limpia**, que con la regla de P1 no cuentan como detectadas aunque los scripts originales sí las contaban:
  - PR 2, «valores_alcanzados sin exigir intervalo». `scripts/validate.py` termina con `KeyError: 'minimo'` en `validacion.contratos`, en vez de rechazar el ejemplo negativo con un diagnóstico.
  - PR 3, «recorrido sin control de ciclos (no termina)». Agota el límite de 30 min. El script original contaba como detectada una espera de más de 300 s.

  Las dos piden una decisión: aceptar la terminación anómala o la no terminación como detección, o adaptar la mutación o su control. Se clasifican igual en las dos modalidades.
- 62 de las 80 mutaciones del PR 2–4 están en archivos que han cambiado desde su commit de referencia. Aun así se aplican, salvo las dos anteriores, porque su texto original sigue presente.
