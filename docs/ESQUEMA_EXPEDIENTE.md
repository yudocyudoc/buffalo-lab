# Esquema del expediente, versión 0.1.0

Borrador para revisión. Implementa las decisiones del documento *Buffalo-MX — Arquitectura de investigación* que afectan a la estructura del expediente. No define almacenamiento, runtime ni cálculo del ATMS.

## Decisiones de diseño

**1. El expediente es un registro de elementos inmutables.** Cada elemento tiene un `id` lógico y un número de `version`. Un cambio no sobrescribe: crea la versión siguiente con su autor y su motivo. Las versiones anteriores siguen en el expediente.

**2. Las referencias apuntan a una versión concreta**, con la forma `id@version` (por ejemplo `sup-tprep@1`). Así una cifra, una justificación o una predicción dicen exactamente de qué versión dependen, y una revisión posterior no cambia en silencio lo que significaban.

**3. Cada elemento lleva tres atributos que no se mezclan:**

| Atributo | Pregunta | Valores |
| --- | --- | --- |
| `procedencia` | ¿De dónde viene? | declarado, extraído (exige fuente y ubicación), simulado (exige corrida), importado (exige fuente), derivado (exige de qué elementos) |
| `incertidumbre` | ¿Cuánto se sabe de su valor? | puntual, intervalo, distribución, ficticio, cualitativa, no aplica |
| `soporte` | ¿Qué estado lógico tiene en el ATMS? | ASSUMED, BOUNDED, SIMULATED, EVIDENCED, NO_APLICA, más la marca de retractado |

BOUNDED significa acotado por cotas, sin valor confirmado; no significa ficticio. El esquema rechaza un valor ficticio marcado como EVIDENCED y una cifra simulada cuyo soporte no sea SIMULATED.

**4. Registro histórico y admisibilidad son campos distintos.** `admision.estado` puede ser admitido, rechazado, pendiente o solo registro. Un elemento rechazado permanece en el expediente con su motivo y con al menos una verificación que explique el rechazo. La admisión decide el uso, no la existencia.

**5. Las tres garantías se registran por separado.** Cada verificación declara si es de integridad computacional, de compatibilidad con la especificación o de validez empírica, quién la hizo y su resultado (pasa, falla, indeterminado, no evaluado). Una verificación de un nivel no cuenta como otra.

**6. El autor siempre es explícito.** Persona, función LLM, motor o importador. Una función LLM debe declarar cuál de las cuatro funciones cumple (interlocutor, proponente, extractor, crítico) y qué modelo la ejecutó.

**7. El sistema de observación es un elemento propio.** Relaciona un fenómeno del sistema real con un campo de una fuente. Su operador puede ser formal (`y_t = H(x_t) + e_t`, con la expresión escrita) o cualitativo (con su descripción), y siempre lista al menos una limitación.

**8. Las cifras son trazables.** Toda cifra declara valor, unidad, variable, escenario y periodo. Si es simulada, su procedencia nombra la corrida.

**9. Los experimentos registran su valor de información.** Capacidad discriminante, costo, riesgo para las personas, reversibilidad, tiempo y consecuencias de un error, cada uno con un nivel (alto, medio, bajo, desconocido). Un experimento de campo debe declarar su revisión ética, que puede ser `no_requerida`, `ligera` o `completa` según el riesgo.

**10. Las predicciones son elementos que se registran antes del resultado.** Si están selladas, llevan el hash del sello.

**11. El expediente declara su madurez:** nivel actual, nivel objetivo, si afecta a personas y el riesgo.

## Tipos de elemento

| Tipo | Contenido mínimo |
| --- | --- |
| `ficha_sistema` | Actores, recursos, frontera temporal; opcionalmente instituciones, reglas, relaciones, restricciones físicas, frontera geográfica y lo excluido |
| `ficha_problema` | Fenómeno, resultado que se quiere modificar, preguntas; opcionalmente modo de referencia |
| `fuente` | Clase (documento, dataset, serie, testimonio, registro, modelo publicado, artículo) y título; artefacto con hash, cobertura, periodo, granularidad, sistemas de observación |
| `afirmacion` | Texto y estado de respaldo; si el respaldo fue revisado, quién lo revisó. La fuente y la ubicación van en la procedencia |
| `sistema_observacion` | Fenómeno, dato (fuente y campo), operador, limitaciones |
| `supuesto` | Enunciado; opcionalmente variable, valor y unidad |
| `justificacion` | Antecedentes y consecuente del ATMS |
| `nogood` | Conjunto incompatible con la evidencia y motivo |
| `modelo` | Rama, vía de origen (D, M, B, importación, edición), artefacto con hash; hipótesis, supuestos y mecanismos declarados con sus roles |
| `hipotesis` | Enunciado y estado de vida (viva, suspendida, descartada); rivales y modelos |
| `corrida` | Modelo, motor y versión, escenario, configuración temporal, resultados con hash |
| `cifra` | Valor, unidad, variable, escenario, periodo; estadístico |
| `experimento` | Ámbito, intervención, hipótesis que pretende separar, criterios de valor de información; revisión ética si es de campo |
| `prediccion` | Experimento, hipótesis, enunciado, si está sellada |
| `resultado` | Experimento y descripción; cifras, fuentes, si fue inesperado |
| `decision` | Clase (avance, regreso, abstención, intervención, cambio de motor, descarte), enunciado y justificación; un regreso declara de qué nivel a qué nivel y qué afecta |

## Qué valida el esquema y qué no

JSON Schema valida la forma de cada elemento y las reglas que dependen de campos del mismo elemento. No puede comparar elementos entre sí ni versiones del expediente en el tiempo. Esas reglas son contratos.

### Contratos que ya comprueba `scripts/validate.py`

- **C1.** Cada par `id@version` es único.
- **C2.** Las versiones de cada `id` van de 1 a n sin huecos.
- **C3.** Toda referencia `id@version` resuelve a un elemento del expediente.

El script también aplica once mutaciones al ejemplo y comprueba que el esquema o los contratos rechazan cada una.

### Contratos pendientes

Se implementarán cuando exista el runtime que guarda el expediente; están escritos para que el diseño los tenga en cuenta desde ahora.

- **C4. Inmutabilidad.** Entre dos estados sucesivos del expediente ningún elemento registrado cambia ni desaparece; solo se agregan elementos o versiones.
- **C5. Cifra contra corrida.** El valor de una cifra simulada coincide con el que da su corrida para esa variable, escenario, periodo y estadístico. Es la defensa contra una cifra atribuida a una simulación que no la produjo.
- **C6. Orden de predicción y resultado.** Una predicción se registra antes que cualquier resultado de su experimento. Si está sellada, el sello coincide con su contenido.
- **C7. Uso de lo rechazado.** Un elemento rechazado no aparece como antecedente de una justificación ni en `derivado_de` de un elemento admitido.
- **C8. Juicios reservados a personas.** El respaldo de una afirmación y la aprobación ética los registra una persona, no una función LLM.
- **C9. Retracción.** `retractado_por` apunta a un elemento registrado después del supuesto retractado.
- **C10. Ética proporcional.** Si el expediente afecta a personas, un experimento de campo no puede declarar revisión ética `no_requerida`.
- **C11. Versiones superadas.** Una referencia a una versión que ya tiene sucesora se reporta como aviso, no como error, para que alguien decida si debe actualizarse.

## Ejemplo

`examples/cafeteria-a-minimo.json` tiene 19 elementos del caso A de la cafetería sintética: fichas, una fuente de ventas POS con su sistema de observación (ventas frente a demanda), un supuesto BOUNDED y otro ficticio, dos hipótesis rivales con sus modelos de la vía M, un modelo de la vía B rechazado que sigue registrado, una corrida, una cifra simulada con su justificación, un experimento elegido por su valor de información, dos predicciones selladas y la decisión que eligió el experimento. Todos los valores, hashes y artefactos son ficticios.

## Preguntas abiertas

1. **Granularidad de los modelos.** En v0.1 un modelo es un artefacto con hash; sus variables y ecuaciones no son elementos. El contraste con lo declarado y el operador de observación (`variable_modelo`) se refieren a variables por nombre. Falta decidir si las variables necesitan identidad propia.
2. **Estado de vida de las hipótesis.** Hoy se declara. Podría derivarse del ATMS (una hipótesis sin entorno consistente queda descartada), pero eso requiere decidir qué calcula el ATMS y qué registra una persona.
3. **Incertidumbre de valores simulados.** Una cifra calculada con supuestos ficticios se marca como ficticia a mano. Falta una regla de propagación.
4. **Almacenamiento.** El ejemplo es un único archivo JSON. Un runtime probablemente guardará un registro de eventos y reconstruirá el estado; el esquema de cada elemento no cambiaría.
5. **Mecanismo de sellado.** El esquema exige un hash, pero no define quién custodia el contenido sellado ni cuándo se abre. IGC tiene una implementación de custodia que podría adaptarse.
6. **Referencias a la biblioteca.** Un elemento podría referirse a un mecanismo del catálogo o a un caso de la biblioteca empírica. v0.1 lo hace solo por nombre (`mecanismo`).
7. **Identidad de las personas.** `autor.id` es texto libre. Falta decidir cómo se identifica a una persona sin guardar datos personales innecesarios.
