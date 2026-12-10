# Informe de rendimiento de las pruebas del PR 5 (10 de diciembre de 2026)

Documento de medición del [PR #17](https://github.com/yudocyudoc/buffalo-lab/pull/17) (HEAD `e4ac29a`). Solo documento: no cambia código ni pruebas.

Datos medidos en el contenedor (4 núcleos). No se cambió la infraestructura de pruebas ni la validación.

## Mutaciones (pasada final)
- **66 mutaciones** ejecutadas y detectadas; 3 equivalentes documentadas, que no se ejecutan.
- **Tiempo de pared: 38 min 42 s** con 3 trabajadores en paralelo, más una línea base de 10 min 16 s (las pruebas seleccionadas, sin mutar). Total: unos 49 min.
- **Suma de los tiempos individuales: 1 h 52 min.** Mínimo 3 s, mediana 99 s, percentil 90 190 s, máximo 306 s.
- **Distribución:** 15 tardaron menos de 60 s, 37 entre 60 y 120 s, 11 entre 120 y 240 s y 3 más de 240 s. Las más caras ejecutan varias pruebas de las clases C2 o E4Original.
- **Contención:** la batería completa corría a la vez en el cuarto núcleo, así que los tiempos están algo inflados.
- **Pasadas anteriores en este PR:**
  - Una primera pasada no fue válida: la copia excluía `.git`, así que las regresiones de historia fallaban por entorno y todo contaba como «detectado». Se corrigió el script, que ahora exige un fallo de prueba y ejecuta una línea base.
  - Una segunda pasada repitió las 28 supervivientes.
- Detalle por mutación: [`mutaciones_pr5_tiempos.json`](mutaciones_pr5_tiempos.json). Script de mutaciones: `/mnt/project-files/t0-t1/mutaciones_pr5.py` (fuera del repositorio).

## Qué ejecuta cada mutación
- Solo **pruebas dirigidas**: entre 1 y 4 pruebas de `tests/test_diagnostico.py`, elegidas con `-k`, con `-x`. Nunca la batería completa.
- Cada mutación es un proceso pytest propio, sobre una copia nueva del repositorio (31 MB, incluido `.git`).

## Corridas PySD e instantáneas
- **Dentro de un proceso pytest**, las instantáneas se reutilizan: cada familia (fuente, compromiso, planes y corridas) se construye una vez por clase y cada prueba trabaja sobre una copia.
- **Entre mutaciones no se reutilizan.** Cada mutación reconstruye desde cero las instantáneas de las clases que selecciona, con todas sus corridas PySD. En la pasada final eso son **66 reconstrucciones**, de unas 15 a 60 corridas cada una según la clase, a unos 2,3 s por corrida con su registro. Tampoco se comparten entre la batería y las mutaciones.
- La batería de conformidad PySD (`bateria.ejecutar`) se repite al inicio de cada clase: 0,3–0,4 s.

## Atribución del tiempo (batería completa, clases de `test_diagnostico.py`)
| Concepto | Total | Por clase |
| --- | --- | --- |
| Corridas PySD y su registro (sin separar) | 382 s | 37–142 s |
| Validación y persistencia de compromisos y planes | 101 s | 5–22 s |
| Adjudicación | 84 s | 11–24 s |
| Registro de testigos (compuerta SPEC-002) | 23 s | 4–5 s |
| Batería de conformidad PySD | 2 s | 0,3–0,4 s |

- **Batería completa:** 1451 s, frente a los 608 s del PR 4. De los 843 s añadidos, 592 s están medidos arriba.
- **Lo que no se midió por separado (unos 250 s):**
  - el copiado del expediente y de las instantáneas para cada prueba, que es la «extracción de fixtures»;
  - las pruebas de control que registran sus propios compromisos y planes.
- Dentro de «corridas PySD y su registro», la parte de PySD y la de validación del registro no están separadas. Según el PR 4, la revalidación del expediente, unos 3,4 s por validación, domina los registros.

## ¿Siguen siendo secuenciales?
No del todo:
- Las mutaciones del PR 5 corren con 3 trabajadores en paralelo. En el PR 4 corrían en serie.
- Dentro de cada mutación, las pruebas son secuenciales.
- La batería completa es secuencial.
