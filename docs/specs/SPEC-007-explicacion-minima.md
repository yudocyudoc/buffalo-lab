# SPEC-007 · Explicación mínima de lo aprendido

| Campo | Valor |
| --- | --- |
| Estado | Aprobada |
| Versión | 0.1.1 |
| Depende de | SPEC-001 (registro, consultas por revisión, limitaciones), SPEC-005 (R06 y R14), SPEC-006 (evaluaciones y envolventes) |
| Corte vertical A | Paso 7 |
| Principios de arquitectura | 2 (el LLM propone; el software garantiza), 4 (garantías distintas), 5 (abstenerse es válido) |

**Precisiones de la aprobación (0.1.1):**

1. La lista de expresiones prohibidas (R06) es una protección complementaria, no una garantía semántica. Las afirmaciones verificadas proceden de plantillas deterministas aplicadas a campos del expediente (R03).
2. El comentario (R04) es un elemento `afirmacion` registrado y versionado antes del informe: conserva el autor de su primera versión, cita en `derivado_de` y en cada párrafo, y su confirmación es la revisión del respaldo por una persona (estado `respalda` o `respalda_parcialmente`, con revisor). El informe muestra quién lo propuso y quién lo confirmó. Una confirmación humana no equivale a una validación computacional, y el informe lo dice.
3. El informe es una `fuente` derivada (`procedencia.tipo = derivado`, soporte `NO_APLICA`, identificador `fuente-informe-…`, cobertura "informe derivado del expediente…; no es una entrega del custodio"), distinta de las entregas del custodio. SPEC-005 R01 identifica una entrega por su identificador, por el nombre de un archivo de entrega o por la marca de hash del importador; mencionar el caso no basta, de modo que un documento derivado puede nombrarlo.
4. Formato Markdown.

## 1. Propósito

Cerrar el recorrido con un informe que explique qué se aprendió y qué cambió, sin afirmar nada que el expediente no sostenga. El informe es una vista del expediente, no evidencia nueva: cada afirmación cita los elementos que la sostienen, en una versión concreta, y hereda sus limitaciones.

## 2. Alcance

**Incluye:** la generación del informe desde el expediente en una revisión dada; la comprobación de que cada afirmación cita elementos existentes; la declaración de limitaciones; las frases prohibidas por SPEC-005.

**No incluye:**

| Fuera de alcance | Dónde se trata |
| --- | --- |
| Cambiar la disposición de una hipótesis o revisar un modelo | El investigador, con SPEC-001 (versiones nuevas) |
| Redactar interpretación libre | La función LLM puede proponer texto, pero solo en el campo de comentario, marcado como propuesta (R04) |
| Publicar el informe fuera del expediente | Fuera del corte |

## 3. Requisitos

**R01. Informe desde una revisión.** Un motor (`motor/informe`) genera el informe a partir del expediente en una revisión *n* (SPEC-001 R20). Lo genera de forma determinista: la misma revisión produce el mismo informe, byte a byte. El informe se guarda como artefacto en `artefactos/<sha256>` y se registra como `fuente` de clase `documento`, con `derivado_de` hacia todos los elementos citados.

**R02. Contenido mínimo.** El informe tiene, en este orden, una sección por paso del corte A con lo que el expediente contiene para ese paso: sistema y pregunta (paso 1); modelos y supuestos (2); entregas importadas (3); evaluaciones de cada entrega y la necesidad de información, si la hay (4); tabla de discriminabilidad, experimento, predicciones y solicitud (5); resultado y contraste (6); y cambios de disposición y versiones nuevas posteriores al contraste (7). Una sección sin elementos dice "sin elementos en esta revisión"; no se omite.

**R03. Cada afirmación cita.** Cada afirmación del informe es una línea que termina con al menos una cita `id@version` de un elemento registrado en la revisión *n* o antes. Las afirmaciones las compone el motor con plantillas fijas a partir de los campos de los elementos citados; no hay texto del motor sin cita. Una cita a un elemento inexistente o posterior a *n* impide registrar el informe (`SPEC007-CITA`).

**R04. Comentario propuesto.** La función LLM puede proponer un comentario interpretativo. Se incluye en una sección final titulada "Comentario propuesto (no verificado por el software)", conserva su autor, y también debe citar `id@version` en cada párrafo. Sin confirmación de una persona (SPEC-001 R11), el informe que lo incluye queda pendiente.

**R05. Limitaciones visibles.** Cada afirmación muestra las limitaciones heredadas de sus citas (SPEC-001 6.2), como `pendiente`, `ficticio`, `supuesto`, `retractado`, `rechazado` o `sin_evidencia`. Una afirmación cuya cita tenga una limitación no puede aparecer sin ella.

**R06. Frases prohibidas.** El informe no puede contener: la expresión "identificación discriminante" ni otra que afirme haber identificado el mecanismo en el sentido del evaluador privado (SPEC-005 R14); ni ninguna que presente la evidencia como válida para cafeterías reales (SPEC-005 R06). La comprobación busca las expresiones de una lista fija versionada en esta especificación (sección 5); si encuentra una, `SPEC007-FRASE`. Toda sección que use evidencia del mundo incluye la cobertura de SPEC-005 R06.

**R07. Lo que cambió.** La sección del paso 7 lista, para cada hipótesis y cada modelo, las versiones vigentes antes y después del contraste de E4, con quién registró cada versión, de modo que las anteriores sigan citables.

## 4. Diagnósticos

| Código | Significado |
| --- | --- |
| `SPEC007-CITA` | Afirmación sin cita, o con una cita inexistente o posterior a la revisión del informe |
| `SPEC007-FRASE` | Expresión prohibida por R06 |
| `SPEC007-CANAL` | Informe registrado fuera del canal `motor/informe` |

## 5. Lista de expresiones prohibidas (v0.1)

"identificación discriminante", "mecanismo identificado", "se identificó el mecanismo", "queda demostrado", "válido para cafeterías reales", "aplicable a cafeterías reales".

## 6. Criterios de aceptación

Con un expediente fabricado para desarrollo; ningún dato del mundo.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| G01 | Un expediente completo del corte A con datos fabricados | Se genera el informe en la última revisión, y otra vez | Mismo sha256 las dos veces; siete secciones en orden | R01, R02 |
| G02 | El mismo expediente | Se genera el informe en una revisión anterior al contraste | Las secciones 6 y 7 dicen "sin elementos en esta revisión"; ninguna cita es posterior | R01, R03 |
| G03 | Un informe generado | Se altera una línea para quitar su cita, y otra para citar un elemento inexistente | `SPEC007-CITA` en ambos | R03 |
| G04 | Una evaluación con un supuesto ficticio en su cierre | Se genera el informe | La línea que la cita muestra la limitación `ficticio` | R05 |
| G05 | Un comentario propuesto por la función LLM | Se genera el informe | Aparece en la sección final rotulada; el informe queda pendiente hasta que lo confirme una persona | R04 |
| G06 | Un comentario propuesto con "identificación discriminante" o con "válido para cafeterías reales" | Se genera el informe | `SPEC007-FRASE` | R06 |
| G07 | Una hipótesis con una versión nueva después del contraste | Se genera el informe | La sección 7 lista la versión anterior y la nueva con sus autores | R07 |
| G08 | Un informe válido | La función LLM intenta registrarlo | `SPEC007-CANAL` | R01 |

## 7. Preguntas abiertas

1. **Formato del informe.** Resuelta: Markdown (precisión 4).
