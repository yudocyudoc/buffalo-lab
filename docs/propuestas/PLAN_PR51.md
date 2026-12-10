# Plan del PR 5.1 de T0/T1 · infraestructura experimental de pruebas

Documento de plan, 10 de diciembre de 2026. Lo pide el dictamen de GPT sobre el PR 5 (`e4ac29a`) antes del PR 6. **Versión 2:** incorpora las decisiones P1–P5 del dictamen diferencial (sección 4) y su procedimiento de verificación (sección 5). **Solo plan:** se implementará en un PR separado tras cerrar y fusionar el PR 5, previa autorización expresa del investigador.

Base de medición: [`rendimiento/RENDIMIENTO_PR5.md`](rendimiento/RENDIMIENTO_PR5.md) (PR #18).

## 1. Alcance

**Entra (solo infraestructura de pruebas):**

1. Versionar el script de mutaciones y su selección de pruebas.
2. Reutilizar entre procesos las instantáneas verificadas, cuando las dependencias mutadas lo permitan.
3. Invalidar la reutilización cuando la mutación afecte al componente que produjo la instantánea.
4. Comparar la detección de mutaciones con y sin reutilización.
5. Medir por separado la copia, PySD, la validación y la adjudicación.

**No entra:**

- Cambios en `buffalo_lab/` (producto): ni en el registro, ni en la validación de producción, ni en la adjudicación.
- La caché de validación estructural. Su prueba de concepto aislada se plantea aparte, si el investigador la pide, y nunca dentro del registro de producción.
- Cambios en expectativas normativas, en el oráculo r3, en el expediente histórico o en `main`.
- El PR 6.

## 2. Situación de partida (medida en el PR 5)

- **Coste de las mutaciones.** Cada mutación es un proceso pytest sobre una copia nueva del repositorio y reconstruye desde cero las instantáneas de sus clases, con todas sus corridas PySD. Unos 2,3 s por corrida con su registro.
- **Pasada final del PR 5:** 66 mutaciones, 39 min de reloj con 3 trabajadores más 10 min de línea base. La suma de tiempos individuales es de 1 h 52 min; la mediana, 99 s.
- **Batería completa:** 24 min. Las clases de `test_diagnostico.py` suman unos 10 min medidos.
- **Partes del tiempo sin desglosar:** la copia de instantáneas, y PySD frente al registro dentro de cada corrida.

## 3. Diseño

### 3.1 Script versionado

- **Ubicación.** `tests/mutaciones/` (o `scripts/mutaciones/`), con:
  - un manifiesto declarativo por PR (`pr4.json`, `pr5.json`): nombre, archivo, texto original, sustitución, pruebas dirigidas, equivalentes con su motivo;
  - un ejecutor común.
- **Contenido.** Las mutaciones de los PR 2–5 que hoy viven en `/mnt/project-files/t0-t1/` pasan al repositorio sin cambiar su contenido.
- **Reglas del ejecutor:**
  - copia con `.git`, porque las regresiones HX necesitan `0ae4aa6`;
  - línea base obligatoria;
  - solo cuenta como detectada una mutación con pruebas fallidas, nunca con error de entorno;
  - registro de tiempos por mutación en JSON.
- **Selección.** La selección de pruebas por mutación queda en el manifiesto. Una opción `--completa` ejecuta todas las pruebas del archivo de la mutación, para auditar la selección.

### 3.2 Reutilización de instantáneas entre procesos

- **Qué es una instantánea.** Un directorio de registro con su compromiso, sus planes y sus corridas, que hoy construye `BaseDiag.instantanea`.
- **Clave de la instantánea.** Hash de:
  - el código que la produce (los módulos del producto que intervienen en construirla);
  - el código de construcción de la prueba;
  - los fixtures y modelos;
  - la versión de PySD.
- **Almacén.** Fuera del repositorio (`/tmp/buffalo-instantaneas/<clave>`). Se escribe de forma atómica y se marca como verificada tras una construcción completa sin errores.
- **Uso en pruebas.** Activado por variable de entorno, desactivado por defecto: una instantánea verificada con la misma clave se copia en vez de reconstruirse. La batería normal (CI, revisión) sigue construyéndolo todo.

### 3.3 Invalidación

Una instantánea depende de los módulos que la producen:

- el registro y la validación;
- el ejecutor;
- los planes de `analisis` y `diagnostico.validar_plan_diagnostico`;
- la compuerta de modelos.

Toda mutación en un archivo o función de esa lista invalida la clave y obliga a reconstruir. Las mutaciones que solo afectan a la lectura (`diagnostico.evaluar_*`, `indicadores`, las invariantes del contrato al adjudicar) pueden reutilizarla.

- **Granularidad propuesta:** por archivo. Es conservadora y no exige analizar las dependencias del código.
- **Por función:** queda como opción, si la comparación de 3.4 lo justifica.

### 3.4 Comparación de detección

- **Pasadas.** El manifiesto completo se ejecuta dos veces, sin y con reutilización.
- **Criterio.** Mismo conjunto de detectadas y mismas pruebas que fallan por mutación. Cualquier diferencia invalida la reutilización para ese componente.
- **Informe.** Se publica la tabla de tiempos de ambas pasadas.

### 3.5 Medición desglosada

Temporizadores en los ayudantes de prueba, nunca en el producto:

- copia de la base y de las instantáneas;
- PySD (el `run` del modelo, medido con un envoltorio en la prueba);
- validación y persistencia del registro;
- adjudicación.

Se informan por clase y por mutación.

## 4. Decisiones (dictamen diferencial, 10 de diciembre de 2026)

Las secciones 3.1–3.5 quedan sujetas a estas decisiones; donde difieran, rigen estas.

- **P1. Script versionado.** Aprobado `tests/mutaciones/`, con manifiestos por PR y un ejecutor común. Cada mutación registra el SHA original del archivo, la selección de pruebas, la sustitución exacta y la clasificación del resultado. Clasificaciones: detectada, sobrevive, equivalente (con motivo), no aplicable o error de infraestructura. Ni los errores de infraestructura ni las mutaciones no aplicables cuentan como detectadas.
- **P2. Invalidación híbrida.**
  - Regla conservadora por archivo.
  - Una lista explícita de funciones de evaluación que pueden reutilizar instantáneas, tras comprobar a mano sus dependencias. `diagnostico.py` contiene productores (validación del plan) y consumidores (`evaluar_*`, `indicadores`, `resumen_realizaciones`).
  - Ante duda, se reconstruye. No se desarrolla un analizador automático de dependencias.
  - La clave vincula: SHA de referencia, familia experimental, entradas, código productor, esquemas, modelos, fixtures, expediente histórico (`0ae4aa6`) y entorno relevante (Python, PySD 3.15.0).
  - Las instantáneas son inmutables y verificadas por hash, se usan mediante copias aisladas y se publican de forma atómica.
- **P3.** Aprobado: reutilización desactivada por defecto. La batería integral en frío es la referencia.
- **P4.** Tres trabajadores al principio; todavía no se introduce `pytest-xdist`. Los tiempos se comparan sin otra batería concurrente y con el mismo número de trabajadores.
- **P5.** Aprobado: la medición va en los ayudantes de prueba, sin tocar el producto. Se separan PySD, validación, persistencia, copia y adjudicación, sin contar dos veces el mismo tiempo.

## 5. Verificación del PR 5.1

- **Consolidación.** La comparación en frío y con reutilización consolida todas las mutaciones aplicables del PR 5 sobre el código científico definitivo (tras la fusión del PR 5). No se repiten antes, por separado, las 62 mutaciones anteriores.
- **Manifiestos históricos.** Se conservan con sus SHA originales. Se distinguen las mutaciones que siguen siendo aplicables de las que requieren una adaptación justificada.
- **Líneas base.** Sin mutación, en ambas modalidades.
- **Comparación por mutante:** detección, identidad de las pruebas que fallan y motivo del fallo. Si se usa `-x`, el primer fallo observado no se presenta como el conjunto completo de fallos.
- **Objetivo deseable:** reducir un 50 % el tiempo de pared, incluida la preparación de las instantáneas. No es una estimación medida ni un umbral obligatorio. La equivalencia de detección sí es obligatoria.
- **Lo que queda intacto:** `buffalo_lab/` durante todo el PR 5.1, el oráculo, el expediente histórico y `main`.

## 6. Criterio de aceptación

- Ningún cambio en `buffalo_lab/`, en el oráculo, en el expediente histórico ni en `main`.
- Batería completa con PySD 3.15.0 sin cambios de resultado: mismas pruebas, sin skips.
- Detección equivalente con y sin reutilización en todos los manifiestos aplicables (mutante, pruebas que fallan, motivo).
- Informe con tiempos en frío y con reutilización, mismas condiciones, desglose por componente.
- PR en borrador contra `propuesta-t0-t1`, sin fusionar hasta la autorización expresa.
