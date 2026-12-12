# Esquema del expediente, versión 0.3.0

**Cambios 0.3.0 (aditivos, SPEC-008 0.2.2; delta `docs/propuestas/deltas/ESQUEMA-0.3.0.md`):** `version_esquema` admite `0.2.0` y `0.3.0` (los expedientes nuevos se crean con 0.3.0; abrir uno con cabecera 0.2.0 no lo migra ni la reescribe); `decision` admite la clase `compromiso`, que exige `artefacto`; tipo nuevo `adjudicacion`; `incertidumbre.valores_alcanzados`, solo con `forma = intervalo`. Todo documento válido en 0.2.0 sigue siéndolo en 0.3.0, sin cambiar su cabecera. El esquema solo da forma a la adjudicación: no calcula E1–E7.

**Cambios 0.2.0 (aditivos, aprobados en SPEC-005 y SPEC-006):** una `cifra` puede omitir `valor` cuando `atributos.incertidumbre.forma = intervalo`, para no inventar un valor central en envolventes y predicciones de intervalo; una `decision` puede llevar un `artefacto` opcional, con la definición común de artefacto, para que el plan de exploración de SPEC-006 se identifique por un campo estructurado y no por el texto. Todo documento válido en 0.1.0 lo es en 0.2.0 salvo por el valor de `version_esquema`.

Borrador para revisión. Implementa las decisiones del documento *Buffalo-MX — Arquitectura de investigación* que afectan a la estructura del expediente. No define almacenamiento, runtime ni cálculo del ATMS.

## Decisiones de diseño

**1. El expediente es un registro de elementos inmutables.** Cada elemento tiene un `id` lógico y un número de `version`. Un cambio no sobrescribe: crea la versión siguiente con su autor y su motivo. Las versiones anteriores siguen en el expediente.

**2. Las referencias apuntan a una versión concreta**, con la forma `id@version` (por ejemplo `sup-tprep@1`). Así una cifra, una justificación o una predicción dicen exactamente de qué versión dependen, y una revisión posterior no cambia en silencio lo que significaban.

**3. Cada elemento lleva tres atributos que no se mezclan:**

| Atributo | Pregunta | Valores |
| --- | --- | --- |
| `procedencia` | ¿De dónde viene? | declarado, extraído (exige fuente y ubicación), simulado (exige corrida), importado (exige fuente), derivado (exige de qué elementos) |
| `incertidumbre` | ¿Cuánto se sabe de su valor? | puntual, intervalo, distribución, ficticio, cualitativa, no aplica |
| `soporte` | ¿Qué estado tiene su nodo en el ATMS? | ASSUMED, BOUNDED, SIMULATED, EVIDENCED, NO_APLICA, más la marca de retractado |

BOUNDED significa acotado por cotas, sin valor confirmado; no significa ficticio. El esquema rechaza un valor ficticio marcado como EVIDENCED y una cifra simulada cuyo soporte no sea SIMULATED.

**4. Registro histórico y admisibilidad son campos distintos.** `admision.estado` puede ser admitido, rechazado, pendiente o solo registro. Un elemento rechazado permanece en el expediente con su motivo y con al menos una verificación que explique el rechazo. La admisión decide el uso, no la existencia.

**5. Las tres garantías se registran por separado.** Cada verificación declara si es de integridad computacional, de compatibilidad con la especificación o de validez empírica, quién la hizo y su resultado (pasa, falla, indeterminado, no evaluado). Una verificación de un nivel no cuenta como otra.

**6. El autor siempre es explícito.** Persona, función LLM, motor o importador. Una función LLM debe declarar cuál de las cuatro funciones cumple (interlocutor, proponente, extractor, crítico) y qué modelo la ejecutó.

**7. Fenómeno, variable y observable tienen identidades distintas.**

| Identidad | Qué es | Dónde vive | Ejemplo |
| --- | --- | --- | --- |
| Fenómeno | Lo que se intenta representar del sistema real | Elemento `fenomeno` | `fen-pedidos-pendientes@1` |
| Variable | Cómo lo representa un modelo concreto | Manifiesto `variables` de cada versión de un `modelo` | `var_cola` en `mod-h1`, `var_backlog` en `mod-h2` |
| Observable | Lo que registra un sistema de observación | Lista `observables` de una `fuente` | `tickets_por_minuto` en `fuente-pos@1` |

Las variables y los observables no son elementos completos del expediente, para no multiplicar historial, procedencia y soporte por cada variable. Tienen un id local estable: cambiar el nombre de una variable entre versiones de un modelo no cambia su id; si pasa a representar otra cosa, necesita un id nuevo. Las correspondencias entre variables y fenómenos se declaran en el manifiesto (`representa`, `aproxima`, `agrega`, `relacionada`) y no son equivalencias automáticas ni necesariamente uno a uno. Dos variables con el mismo nombre en modelos distintos no son la misma por eso, y dos con nombres distintos pueden corresponder al mismo fenómeno. Un supuesto se refiere a un fenómeno, de modo que un mismo supuesto puede valer para varios modelos rivales.

**8. El sistema de observación es un elemento propio.** Relaciona un fenómeno con un observable. Su operador puede ser formal (`y_t = H(x_t) + e_t`, con la expresión escrita) o cualitativo (con su descripción), y siempre lista al menos una limitación.

**9. Las cifras son trazables.** Toda cifra declara unidad, escenario y periodo, y un valor salvo cuando su incertidumbre es un intervalo (0.2.0), y se refiere a exactamente una de tres cosas: una variable de un modelo, un observable de una fuente o un fenómeno. Si es simulada, se refiere a una variable y su procedencia nombra la corrida, que debe haber usado ese mismo modelo.

**10. El estado de una hipótesis tiene tres dimensiones con responsables distintos.**

| Dimensión | Responsable | Estados | Dónde se registra |
| --- | --- | --- | --- |
| Soporte lógico | ATMS (autor de clase motor) | con soporte, sin soporte, incompatible, no evaluado | Elemento `evaluacion_hipotesis` con `dimension: logica` |
| Soporte empírico | Procedimiento de contraste o revisión de una persona | compatible, contradicho, insuficiente, no evaluado; con marca de si discrimina entre rivales | Elemento `evaluacion_hipotesis` con `dimension: empirica` |
| Disposición investigativa | Investigador | activa, suspendida, archivada | Campo `disposicion` de cada versión de la `hipotesis` |

Separarlas en elementos distintos hace que la responsabilidad quede en la autoría:

- El ATMS no decide abandonar una hipótesis, porque solo escribe evaluaciones lógicas.
- Una persona no puede declarar soporte lógico. Puede registrar soporte empírico solo como revisión de un contraste, y una función LLM no puede registrarlo.
- Solo una persona suspende, archiva o reactiva una hipótesis. Una hipótesis propuesta por una función LLM o por un motor entra activa y sin admitir (pendiente, o rechazada por una compuerta); cualquier cambio posterior de disposición lo hace una persona.
- El investigador puede seguir investigando una hipótesis sin soporte, pero la evaluación que lo dice queda visible.

**Una evaluación corresponde a una versión concreta de una hipótesis.** `hipotesis_ref` apunta a `id@version`, y la evaluación no se transfiere automáticamente a versiones posteriores: si el enunciado cambia, lo evaluado ya no es lo mismo. Decidir qué evaluación está vigente para cada versión, y cuándo una hipótesis queda pendiente de revisión, requiere reglas que v0.1.0 no implementa. Toda evaluación distinta de `no_evaluado` nombra la evidencia o la justificación en que se basa.

El soporte lógico de una hipótesis no es lo mismo que `atributos.soporte`: este último es el estado del nodo en el ATMS (ASSUMED, BOUNDED, SIMULATED, EVIDENCED); el soporte lógico dice si la hipótesis se sostiene en algún entorno consistente.

**11. Los experimentos registran su valor de información.** Capacidad discriminante, costo, riesgo para las personas, reversibilidad, tiempo y consecuencias de un error, cada uno con un nivel (alto, medio, bajo, desconocido). Un experimento de campo debe declarar su revisión ética, que puede ser `no_requerida`, `ligera` o `completa` según el riesgo.

**12. Las predicciones son elementos que se registran antes del resultado.** Si están selladas, llevan el hash del sello.

**13. El expediente declara su madurez:** nivel actual, nivel objetivo, si afecta a personas y el riesgo.

## Tipos de elemento

| Tipo | Contenido mínimo |
| --- | --- |
| `fenomeno` | Nombre y descripción; opcionalmente unidad |
| `ficha_sistema` | Actores, recursos, frontera temporal; opcionalmente instituciones, reglas, relaciones, restricciones físicas, frontera geográfica y lo excluido |
| `ficha_problema` | Fenómeno, resultado que se quiere modificar, preguntas; opcionalmente modo de referencia |
| `fuente` | Clase (documento, dataset, serie, testimonio, registro, modelo publicado, artículo) y título; artefacto con hash, cobertura, periodo, granularidad, sistemas de observación, observables declarados con id local |
| `afirmacion` | Texto y estado de respaldo; si el respaldo fue revisado, quién lo revisó. La fuente y la ubicación van en la procedencia |
| `sistema_observacion` | Fenómeno, observable (fuente e id del observable), operador, limitaciones |
| `supuesto` | Enunciado; opcionalmente fenómeno, valor y unidad |
| `justificacion` | Antecedentes y consecuente del ATMS |
| `nogood` | Conjunto incompatible con la evidencia y motivo |
| `modelo` | Rama, vía de origen (D, M, B, importación, edición), artefacto con hash, manifiesto de variables (id, nombre, tipo, unidad, correspondencias con fenómenos); hipótesis, supuestos y mecanismos declarados con roles que apuntan a variables del manifiesto |
| `hipotesis` | Enunciado y disposición (activa, suspendida, archivada); rivales y modelos |
| `evaluacion_hipotesis` | Hipótesis, dimensión (lógica o empírica), estado y evidencia en que se basa |
| `corrida` | Modelo, motor y versión, escenario, configuración temporal, resultados con hash |
| `cifra` | Valor, unidad, escenario, periodo y una sola referencia: variable de un modelo, observable o fenómeno; estadístico |
| `experimento` | Ámbito, intervención, hipótesis que pretende separar, criterios de valor de información; revisión ética si es de campo |
| `prediccion` | Experimento, hipótesis, enunciado, si está sellada |
| `resultado` | Experimento y descripción; cifras, fuentes, si fue inesperado |
| `decision` | Clase (avance, regreso, abstención, intervención, cambio de motor, descarte, compromiso), enunciado y justificación; un regreso declara de qué nivel a qué nivel y qué afecta; opcionalmente, un artefacto estructurado (0.2.0); un compromiso exige su artefacto (0.3.0) |
| `adjudicacion` | (0.3.0) Compromiso citado, id de la afirmación, las siete evaluaciones `E1`…`E7` (cada una con estado y uso autorizado; `no_evaluado` exige nota; campos estructurados opcionales de cobertura, momentos, alcance, testigos, envolvente y condición), el origen de cada fuente (empírico, simulado, sintético) y las marcas de dominio compatible vacío, búsqueda incompleta sin supervivientes, rival compatible y realización compatible. Un dominio vacío no admite realización ni rival compatibles ni la marca de búsqueda incompleta; un rival compatible implica una realización compatible |
| `contrato_proyeccion` | (0.4.0, SPEC-009) Pregunta (niveles, s_q, régimen, unidad), familia declarada (id, plantilla, f por nivel, procedencia), física y premisas físicas, operador, menú (u, s_m, costo, disponibilidad, premisas) y presupuesto. Cada premisa separa la declaración (`asumida`, `a_verificar`) del estado (`verificada`, `refutada`, `desconocida`) |
| `solicitud_lectura` | (0.4.0) Contrato y proyección citados, acción y ensayo exacto (u, s_m), costo, operador, momento, unidad, régimen, premisas, región previa con su digest, predicciones por celda y regla de contraste |
| `lectura` | (0.4.0) Contrato, solicitud citada si la hay y el cuerpo entregado con su sello; `z` nulo es dato ausente |
| `proyeccion` | (0.4.0) Contrato, solicitudes y lecturas citadas, presupuesto restante, resultado (F, E, S, testigos, exclusiones, diagnósticos por capa, cobertura y, aparte, el alcance que autoriza o no la conclusión) y diseño de la adquisición (acciones, particiones, W, selección) |

## Qué valida el esquema y qué no

JSON Schema valida la forma de cada elemento y las reglas que dependen de campos del mismo elemento. No puede comparar elementos entre sí ni versiones del expediente en el tiempo. Esas reglas son contratos.

### Contratos que ya comprueba `scripts/validate.py`

- **C1.** Cada par `id@version` es único.
- **C2.** Las versiones de cada `id` van de 1 a n sin huecos, y todas son del mismo tipo de elemento.
- **C3.** Cada campo declarado como referencia resuelve a un elemento del expediente, y ese elemento es del tipo que el campo espera (el `modelo_ref` de una corrida apunta a un modelo, el `hipotesis_ref` de una predicción a una hipótesis, etc.). Solo cuentan los campos que el esquema define como referencia: un texto libre que tenga la forma `id@version` no se trata como referencia. El validador deduce del esquema la lista de campos de referencia y comprueba que su tabla de tipos de destino coincide exactamente con ella.
- **C12. Identidad local.** Los ids de variables y observables no se repiten dentro de su modelo o fuente; los roles de un mecanismo, la variable de una cifra y el observable de una cifra o de un sistema de observación resuelven dentro de la versión concreta del modelo o de la fuente referidos.
- **C13. Cifra y corrida.** Una cifra simulada se refiere a una variable del mismo modelo que usó su corrida.
- **C14. Continuidad de variables.** Un id de variable conserva su tipo entre versiones del mismo modelo; si representa otra cosa necesita un id nuevo. Un cambio de unidad se reporta como aviso.
- **C15. Disposición.** Una versión de hipótesis registrada por una función LLM o por un motor tiene disposición activa y no está admitida. Solo una persona cambia la disposición entre versiones, incluida la reactivación.
- **C19. Valores alcanzados (0.3.0).** Cada número de `incertidumbre.valores_alcanzados` está dentro de `[minimo, maximo]` del mismo intervalo.
- **SPEC008-COMPROMISO (0.3.0).** El `compromiso_ref` de una adjudicación apunta a una decisión de clase `compromiso`; C3 ya garantiza que es una decisión.

Los contratos de canal, aditividad y confirmación del compromiso (C16–C18) dependen del registro y de la admisión; están en SPEC-001 0.3.2, R08.

**Artefacto del compromiso (formato 0.1, PR 4 de T0/T1).** El JSON que cita `contenido.artefacto` de un compromiso tiene su propio esquema, `schema/compromiso-0.1.schema.json`, con los ocho campos obligatorios de SPEC-008 R01 y sin campos adicionales. El esquema del expediente no cambia. Las referencias del compromiso (hipótesis, modelos, fuentes, observables, predicciones, ficha de problema) y las relaciones entre campos las comprueba `buffalo_lab.adjudicacion` al registrar el compromiso y de nuevo al adjudicarlo (`SPEC008-COMPROMISO`).

**Revisión aditiva 0.1.1 (PR 5 de T0/T1).** El dominio de una afirmación o de un testigo admite `alcance_por_modelo` (mapa de referencia de modelo a `finito_exhaustivo` o `muestra`) para un modelo cuyo alcance difiere del general. Ningún artefacto 0.1 deja de ser válido. En una adecuación o atribución, cada modelo de la familia necesita al menos un vector, los vectores son de modelos de las rivales y no se repiten, y la afirmación compromete observables de una sola fuente; si la máscara incluye el brazo intervenido, `experimento_ref` es obligatorio (Q3). Lo comprueba `buffalo_lab.adjudicacion` con `SPEC008-COMPROMISO`; el esquema del expediente no cambia.

El esquema, por su parte, exige que el soporte lógico lo escriba un motor y que el soporte empírico no lo escriba una función LLM.

La validación tiene dos fases: los contratos solo se evalúan si el esquema no dio errores, de modo que una entrada mal formada produce diagnósticos y no una excepción. El script aplica 42 pruebas negativas, 14 positivas y 15 de robustez con entradas mal formadas. Cada negativa declara los diagnósticos exactos que espera (código, lugar y mensaje) y falla si aparece uno distinto o falta uno. Cada positiva representa una operación legítima (renombrar una variable, suspender y reactivar una hipótesis por una persona, proponer una hipótesis desde una función LLM, evaluar una versión nueva de una hipótesis, registrar una cifra observada, entre otras) y falla si produce algún error o un aviso no previsto.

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

`examples/cafeteria-a-minimo.json` tiene 24 elementos del caso A de la cafetería sintética:

- Tres fenómenos: pedidos pendientes, llegada de pedidos y tiempo de preparación.
- Fichas del sistema y del problema; la del problema tiene dos versiones.
- Una fuente de ventas POS con su observable y un sistema de observación que distingue ventas de demanda.
- Un supuesto BOUNDED y otro ficticio, ambos referidos a fenómenos.
- Dos hipótesis rivales con sus modelos de la vía M. Los modelos nombran distinto sus variables (`pedidos_en_cola` frente a `backlog`), pero ambas corresponden al mismo fenómeno. El modelo de H1 tiene una segunda versión que renombra la variable sin cambiar su id.
- Un modelo de la vía B rechazado que sigue registrado.
- Una corrida, una cifra simulada referida a `var_cola` y una justificación que declara de qué supuestos y de qué hipótesis depende la cifra. Esa dependencia no dice si H1 tiene un entorno consistente.
- Una evaluación empírica de H1, ilustrativa: el juicio de revisión de una persona de que las ventas POS son compatibles con H1 pero no la separan de H2. No hay evaluación lógica, porque el ATMS no está implementado.
- Un experimento elegido por su valor de información, dos predicciones selladas y la decisión que eligió el experimento.

Todos los valores, hashes y artefactos son ficticios. Ninguna evaluación del ejemplo corresponde a un contraste ejecutado ni a un cálculo del ATMS.

## Preguntas abiertas

1. **Revisión de correspondencias.** Las correspondencias entre variables y fenómenos se declaran en el manifiesto, pero el esquema no registra quién las revisó ni cuándo. Bastará con la autoría de la versión del modelo mientras no haya modelos importados en cantidad; con la biblioteca empírica probablemente hará falta una revisión explícita.
2. **Incertidumbre de valores simulados.** Una cifra calculada con supuestos ficticios se marca como ficticia a mano. Falta una regla de propagación.
3. **Almacenamiento.** El ejemplo es un único archivo JSON. Un runtime probablemente guardará un registro de eventos y reconstruirá el estado; el esquema de cada elemento no cambiaría.
4. **Mecanismo de sellado.** El esquema exige un hash, pero no define quién custodia el contenido sellado ni cuándo se abre. IGC tiene una implementación de custodia que podría adaptarse.
5. **Referencias a la biblioteca.** Un elemento podría referirse a un mecanismo del catálogo o a un caso de la biblioteca empírica. Hoy lo hace solo por nombre (`mecanismo`).
6. **Identidad de las personas.** `autor.id` es texto libre. Falta decidir cómo se identifica a una persona sin guardar datos personales innecesarios.

Las dos preguntas de la primera revisión quedaron resueltas en las decisiones 7 y 10.
