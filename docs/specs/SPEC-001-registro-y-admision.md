# SPEC-001 · Registro y admisión del expediente

| Campo | Valor |
| --- | --- |
| Estado | Aprobada |
| Versión | 0.3.3 |
| Depende de | Esquema del expediente v0.4.0 (`schema/expediente.schema.json`); SPEC-008 0.2.4 (tipo `adjudicacion` y decisiones de clase `compromiso`); SPEC-009 0.1.1 (tipos de T2/D1) |
| Corte vertical A | Sostiene los siete pasos: todo lo que el corte registra entra por aquí (ver sección 9) |
| Principios de arquitectura | 1 (el expediente es el núcleo), 2 (el LLM propone, el software garantiza), 3 (compuertas de admisibilidad), 5 (abstenerse es válido), 8 (rigor proporcional) |

**Cambios respecto de 0.1:** se separa la comprobación de dependencias (necesaria) de la admisión (suficiente); se definen los usos permitidos de lo pendiente y de lo que es solo registro; se separan las revisiones de contenido de los dictámenes de admisión; la identidad del autor viene del contexto y no de la propuesta; se aclara la relación entre reloj, determinismo y cadena de hashes, con un contenedor de exportación aparte del expediente; se corrigen los criterios A01, A10, A13 y A16; se agrega una compuerta de confirmación por persona; la importación queda diferida.

**Cambio 0.3.1:** solo documental; la referencia a SPEC-004 pasa a SPEC-005, que absorbió su contenido.

**Cambios 0.3.2 (SPEC-008, PR 2 de T0/T1):** contratos C16 (canal de adjudicación), C17 (aditividad del lote) y C18 (compromiso con confirmación humana válida y vigente) en R08; la decisión de clase `compromiso` pasa a ser admisible por la compuerta de confirmación por persona (R09, R11) y cuenta como concluyente a efectos de `SPEC001-FUNDAMENTO` (R14); campos de dependencia de `adjudicacion` (6.2). Los expedientes nuevos se crean con `version_esquema` 0.3.0; abrir uno con cabecera 0.2.0 no lo migra ni reescribe. Un expediente sin compromisos ni adjudicaciones se comporta exactamente igual que en 0.3.1 (HX01–HX03).

**Cambios 0.3.3 (SPEC-009 T2/D1, PR T2-2; delta en `docs/propuestas/deltas/SPEC-001-0.3.3.md`):** contratos C20 a C24 en R08 para los tipos `contrato_proyeccion`, `solicitud_lectura`, `lectura` y `proyeccion` del esquema 0.4.0; el contrato de proyección es admisible por la compuerta de confirmación por persona (R09, R11) y los otros tres son solo registro; campos de dependencia de los cuatro tipos (6.2); criterios A40 a A47. Los expedientes nuevos se crean con `version_esquema` 0.4.0; abrir uno con cabecera 0.2.0, 0.3.0 o 0.3.1 no lo migra ni reescribe. Un expediente sin estos tipos se comporta exactamente igual que en 0.3.2.

**Cambios respecto de 0.2 (cierre de la revisión):** una confirmación humana vale para el contenido y una reevaluación sin persona no la revoca (R11); orden explícito de procesamiento, y las compuertas solo reciben propuestas estructuralmente válidas (R06); los concluyentes exigen fundamentos declarados y la falta de limitaciones formales deja de llamarse "firme" (R14); la admisión y las limitaciones se consultan también en una revisión histórica (R20); el contenido de un elemento ya no incluye `motivo`; operación `crear`.

## 1. Propósito

El registro es el único camino para que algo entre al expediente. Recibe propuestas de personas, funciones LLM, motores e importadores; comprueba que sean estructuralmente válidas; ejecuta las compuertas que correspondan; y agrega elementos sin modificar nunca lo registrado.

Existe para que ninguna regla de integridad dependa de que quien propone la respete: quien propone no se asigna versión, fecha, estado de admisión ni identidad.

## 2. Alcance

**Incluye:** recepción de propuestas, validación estructural, compuertas mínimas, asignación de versión, fecha y autor, registro inmutable, bitácora de entrada, dictámenes de admisión, usos permitidos y limitaciones heredadas, recibos, concurrencia, idempotencia, consultas, exportación, y los contratos C4, C6 (orden), C7, C8, C9, C10 y C11 del esquema, más C16, C17 y C18 (SPEC-008) y C20 a C24 (SPEC-009).

**No incluye:**

| Fuera de alcance | Dónde se tratará |
| --- | --- |
| Compuertas de dominio para modelos | SPEC-002 |
| Comprobar una cifra simulada contra su corrida (C5) | SPEC-003 |
| Sellado y custodia de predicciones | SPEC-005, que reutiliza el compromiso del custodio |
| Cálculo del ATMS y vigencia de evaluaciones | Especificación futura |
| Importación de un expediente exportado | Diferida hasta que una investigación necesite mover un expediente; el corte A no lo necesita |
| Autenticación de personas | Fuera de esta fase (R05 define el contexto que la recibirá) |

**Supuesto de implementación:** la primera implementación es un registro local y persistente, en un solo proceso, sin servicios desplegados ni usuarios múltiples. La tecnología concreta se decide después de aprobar esta especificación y no debe convertirse en un proyecto de infraestructura.

## 3. Definiciones

- **Propuesta:** uno o más elementos que un actor pide agregar. Con varios elementos es un **lote**.
- **Elemento propuesto:** un elemento sin los campos que asigna el registro: `version`, `registrado_en`, `autor` y `admision`.
- **Actor:** quién propone, con la forma del campo `autor` del esquema. Lo entrega el contexto de ejecución (R05).
- **Revisión del expediente:** entero que aumenta en uno con cada lote registrado; 0 es el expediente vacío.
- **Compuerta:** procedimiento que recibe un elemento y el expediente y devuelve verificaciones. Declara a qué tipos se aplica, qué garantía evalúa y si es obligatoria.
- **Validación estructural:** el esquema v0.1.0 y los contratos C1 a C3 y C12 a C15, evaluados en dos fases sobre el expediente con el lote agregado: primero el esquema; los contratos solo si el esquema no dio errores.
- **Bitácora de entrada:** registro, separado de los elementos, de las propuestas rechazadas antes de convertirse en elementos.
- **Contenido de un elemento:** sus campos `tipo`, `atributos` y `contenido`. El `motivo` no forma parte del contenido: un dictamen lleva su propio motivo.
- **Dictamen:** versión de un elemento con el mismo contenido que la anterior, producida solo por la operación `reevaluar`, que cambia su admisión.
- **Cierre de dependencias:** los elementos alcanzables siguiendo los campos de dependencia de la sección 6.2.
- **Elemento concluyente:** una `evaluacion_hipotesis` empírica con estado `compatible` o `contradicho`, o una `decision` de clase `intervencion` o `descarte`.

## 4. Operaciones

### 4.0 `crear`

Entrada: `expediente_id`, `titulo`, `madurez` y, opcionalmente, `descripcion`. Crea el expediente vacío en la revisión 0 con los campos de cabecera del esquema. No tiene más efectos.

### 4.1 `proponer`

| Entrada | Origen | Descripción |
| --- | --- | --- |
| `actor` | Contexto de ejecución | Identidad de quien propone (R05) |
| `expediente_id` | Propuesta | Expediente destino |
| `revision_base` | Propuesta | Revisión que tenía a la vista quien propone |
| `clave_idempotencia` | Propuesta | Cadena única elegida por quien propone |
| `elementos` | Propuesta | Lista de elementos propuestos |

**Recibo:**

| Campo | Descripción |
| --- | --- |
| `resultado` | `registrado`, `rechazado_en_entrada`, `conflicto` o, solo en `reevaluar`, `sin_cambio` |
| `revision` | Revisión resultante, o la actual si no se registró |
| `elementos` | Para cada elemento registrado: `id@version`, estado de admisión, limitaciones heredadas (6.3) y, si es concluyente, su condición |
| `diagnosticos` | Errores y avisos (código, lugar, mensaje) |
| `hash_estado` | Hash de la cadena tras la operación (R16) |

### 4.2 `reevaluar`

Entrada: `actor` (del contexto), `expediente_id`, `revision_base`, `clave_idempotencia` y una referencia `id@version`. Vuelve a ejecutar las compuertas sobre ese contenido, que debe ser el vigente de su id. Si el estado de admisión cambia, registra un dictamen (R12); si no cambia, no registra nada y el recibo devuelve `sin_cambio`.

### 4.3 Consultas

- `elemento(id@version)`, `historial(id)`, `bitacora(desde, hasta)`.
- `vigentes(filtro)`: última versión de cada id. Vista derivada.
- `admision(id@version, revision)`: estado de admisión de ese contenido en la revisión indicada; por omisión, la actual (R12, R20).
- `limitaciones(id@version, revision)`: limitaciones heredadas y condición en la revisión indicada; por omisión, la actual (6.3, R20).

### 4.4 `exportar`

Produce un **contenedor de exportación**, distinto del expediente:

| Campo | Contenido |
| --- | --- |
| `formato` | `buffalo-lab/exportacion` |
| `version_formato` | `0.1` |
| `expediente` | Documento válido contra el esquema v0.1.0, sin campos agregados |
| `lotes` | Por cada revisión, en orden: `revision`, `actor`, `clave_idempotencia`, `elementos` (lista `id@version` en el orden del lote), `hash_estado` |

El expediente no se modifica para servir de formato de transporte; los límites de lotes, revisiones y hashes viven solo en el contenedor.

## 5. Requisitos

### Registro inmutable

**R01. Solo agregar.** No debe existir operación que modifique o elimine un elemento registrado. Todo cambio es una versión nueva. *(C4; principio 1)*

**R02. Campos asignados.** El registro asigna `version` (la siguiente del id, o 1), `registrado_en` (su reloj, no decreciente en el orden de registro) y `autor` (el actor, R05). Si un elemento propuesto trae `version`, `registrado_en`, `autor` o `admision`, la propuesta se rechaza en la entrada con `SPEC001-CAMPO-RESERVADO`. *(Principio 2)*

**R03. Atomicidad del lote.** Un lote se registra completo o no se registra. Sus elementos pueden referirse entre sí con la versión que el registro les asignará, y todas sus referencias deben resolver dentro del expediente más el lote. *(Necesario para hipótesis y modelos que se refieren mutuamente)*

**R04. Sin cambios vacíos.** Proponer una versión con el mismo contenido que la vigente se rechaza en la entrada con `SPEC001-SIN-CAMBIO`. Para cambiar solo la admisión existe `reevaluar`. *(Lección de sd-ai: una edición que no cambia nada no debe confirmarse como si hubiera hecho algo)*

### Identidad

**R05. Actor desde el contexto.** El actor llega por el contexto de ejecución del registro, no por el contenido de la propuesta. Cada canal de entrada tiene su actor fijo: el canal que usa una función LLM entrega siempre `clase: funcion_llm` con su función y su modelo, y el LLM no puede elegirlo; el de un motor, `clase: motor`; el de la persona, `clase: persona`. Las protecciones que reservan decisiones a personas (C8, C15, R10) dependen de esta separación. *(Principio 2)*

### Entrada

**R06. Orden de procesamiento.** `proponer` sigue estas etapas, en este orden:

1. Idempotencia (R18).
2. Concurrencia (R17).
3. Forma de la propuesta: campos reservados (R02) y cambios vacíos (R04).
4. Asignación de `version`, `registrado_en` y `autor`, y de una admisión provisional (`pendiente` para los tipos admisibles, `solo_registro` para los demás).
5. **Validación previa:** validación estructural sobre el expediente con el lote agregado, que incluye la resolución y el tipo de las referencias (C3), y los contratos de entrada de R08 que no dependen de la admisión.
6. Orden del lote según sus campos de dependencia (6.2); un ciclo dentro del lote se rechaza con `SPEC001-CICLO`.
7. Para cada elemento admisible, en ese orden: verificación de dependencias (R10) y, solo si pasa, compuertas de admisión (R11). Las compuertas nunca reciben un elemento que no haya superado la etapa 5.
8. Contratos que dependen de la admisión: C7 en justificaciones (R08) y uso de los concluyentes (R14).
9. **Validación final:** validación estructural con las admisiones definitivas.
10. Registro atómico del lote y de su hash (R03, R16).

Un error en las etapas 3, 5, 6, 8 o 9 rechaza el lote en la entrada: el expediente no cambia, la propuesta y sus diagnósticos van a la bitácora, y el recibo devuelve todos los diagnósticos. Una entrada mal formada de cualquier manera (que no sea un objeto, que le falten campos, que tenga tipos equivocados) debe producir diagnósticos, nunca una excepción. *(C1 a C3, C12 a C15)*

**R07. Dos clases de rechazo.** Una propuesta que no pasa la validación estructural no puede ser un elemento y va a la bitácora. Una propuesta bien formada que no supera una compuerta obligatoria se registra como elemento `rechazado`. *(Decisión 4 del esquema)*

**R08. Contratos adicionales en la entrada:**

- **C6 (orden):** una predicción no se registra si existe un resultado de cualquier versión del mismo experimento, ya registrado o en el mismo lote. Diagnóstico `C6`.
- **C7 (justificaciones):** una justificación no puede tener entre sus antecedentes un elemento rechazado. Diagnóstico `C7`.
- **C8:** un `respaldo` con estado distinto de `no_revisado` y una `revision_etica` aprobada solo los registra una persona. Diagnóstico `C8`.
- **C9:** `retractado_por` apunta a un elemento registrado después del retractado. Diagnóstico `C9`.
- **C10:** si `madurez.afecta_personas` es verdadero, un experimento de campo no puede declarar revisión ética `no_requerida`. Diagnóstico `C10`.
- **C11:** una referencia a una versión que tiene una sucesora de contenido distinto produce un aviso, no un error. No hay aviso si la sucesora es un dictamen.
- **C16 (canal de adjudicación):** un elemento `adjudicacion` solo lo registra el actor `motor/adjudicacion`. Diagnóstico `SPEC008-CANAL`.
- **C17 (aditividad):** un lote que contiene una `adjudicacion` no puede contener versiones nuevas (versión mayor que 1) de elementos existentes de otros tipos. Sí puede contener elementos nuevos. Diagnóstico `SPEC008-HISTORIA`.
- **C18 (compromiso confirmado):** una `adjudicacion` solo puede citar en `compromiso_ref` una decisión de clase `compromiso` que, en la revisión en que se registra la adjudicación, cumpla las tres condiciones: (a) es **vigente**: la serie citada es la última de su id, sin una versión posterior de contenido distinto; (b) su admisión vigente es `admitido`; (c) una persona confirmó ese contenido (la compuerta de confirmación por persona devolvió `pasa` en algún dictamen de la serie). No basta con que la admisión no sea `pendiente`: un compromiso `rechazado` también cumpliría esa condición. Es un contrato de la etapa 8 de R06, porque depende de la admisión. Diagnóstico `C18`. Que `compromiso_ref` apunte a una decisión de otra clase lo detecta el validador con `SPEC008-COMPROMISO`.

Contratos de T2/D1 (0.3.3). El cálculo que exigen es el de SPEC-009 §5 y §6; el registro lo repite sobre los elementos citados y no confía en el que trae la propuesta.

- **C20 (contrato de proyección):** un `contrato_proyeccion` debe ser evaluable por T2/D1 (familia, pregunta, operador con tolerancia 0, menú y presupuesto válidos; diagnóstico `SPEC009-CONTRATO`). Es admisible por la compuerta de confirmación por persona. Una solicitud o una proyección solo citan un contrato **vigente**, **admitido** y **confirmado por una persona**, con las tres condiciones de C18 (`SPEC009-CONTRATO`). Una proyección anterior no se reutiliza como vigente si su contrato dejó de cumplirlas, y la reconstrucción solo da por autorizada la conclusión vigente si se cumplen; conserva el cálculo y la autorización que cada proyección tuvo al registrarse (GPT-T2P-H2).
- **C21 (canal, inmutabilidad y lote):** una `solicitud_lectura` o una `proyeccion` solo la registra `motor/proyeccion`; una `lectura`, un importador o una persona (`SPEC009-CANAL`). Una solicitud o una proyección no se versionan: se registra otra (`SPEC009-INMUTABLE`). Una solicitud, una lectura o una proyección se registra sola en su lote (`SPEC009-LOTE`).
- **C22 (solicitud):** cita la proyección **vigente** de su contrato, la que cubre todas las solicitudes y lecturas registradas; así hay una adquisición por episodio (`SPEC009-VIGENTE`). Su acción es la que recomienda el diseño de esa proyección, y su ensayo, costo, premisas, región previa con su digest y predicciones por celda coinciden con los del diseño (`SPEC009-SOLICITUD`).
- **C23 (lectura):** (a) el cuerpo conserva su sello (huella = sha256 de su forma canónica sin el campo huella) y su identidad es la del elemento; lo comprueba el validador también sobre un documento exportado (`SPEC009-SELLO`, `SPEC009-IDENTIDAD`). (b) Si el cuerpo nombra una solicitud registrada, la lectura la cita en `solicitud_ref`, la solicitud está registrada antes que la lectura y es del mismo contrato (`SPEC009-LINAJE`). Una lectura que no nombra ninguna solicitud registrada se conserva: la proyección la diagnostica como no autorizada. Solo autoriza una lectura su `solicitud_ref`; una solicitud registrada después con el nombre que lleva el cuerpo no la autoriza, ni en el cálculo ni en la reapertura (GPT-T2P-H1). La misma identidad con el mismo cuerpo sellado conserva el linaje de su primera entrega: no se registra otra versión con otro envoltorio (`SPEC009-LINAJE`), y la reentrega devuelve el recibo original aunque entretanto se haya registrado la solicitud que nombra. La misma identidad con otro cuerpo se registra como versión nueva, sin sobrescribir la anterior; la proyección la trata como conflicto de identidad.
- **C24 (proyección):** cita todas las solicitudes y todas las versiones de lecturas registradas de su contrato, en orden de registro (`SPEC009-EVIDENCIA`). Su presupuesto restante, su resultado y su diseño son iguales a los que se recalculan desde esos elementos (`SPEC009-CALCULO`). El resultado separa el cálculo bajo la física declarada (F, E, S, estado) de su autorización científica (`alcance.conclusion_autorizada`).

### Admisión

**R09. Estado de admisión.**

| Tipos | Estado |
| --- | --- |
| `justificacion`, `nogood`, `corrida`, `cifra`, `evaluacion_hipotesis`, `prediccion`, `resultado`, `decision` salvo la de clase `compromiso`, `adjudicacion` | `solo_registro` |
| `decision` de clase `compromiso` | Admisible (desde 0.3.2, para que C18 pueda exigir una confirmación humana) |
| `contrato_proyeccion` | Admisible por la compuerta de confirmación por persona (desde 0.3.3, C20) |
| `solicitud_lectura`, `lectura`, `proyeccion` | `solo_registro` (desde 0.3.3) |
| Todos los demás | Según las compuertas, como sigue |

Para un tipo admisible:

1. **Condiciones necesarias.** La verificación de dependencias (R10) y cualquier otra condición de integridad deben pasar. Si una falla, el elemento queda `rechazado`. Que pasen no basta para admitir.
2. **Condición suficiente.** El elemento queda `admitido` solo si existe al menos una compuerta obligatoria **de admisión** para su tipo y todas devuelven `pasa`.
3. **En cualquier otro caso** queda `pendiente`: no hay compuerta de admisión para el tipo, alguna devolvió `indeterminado` o `no_evaluado`, o no pudo ejecutarse.

Si una compuerta obligatoria de admisión devuelve `falla`, el elemento queda `rechazado` y `admision.motivo` resume las fallas. *(Principios 2, 3 y 5)*

**R10. Verificación de dependencias.** Es una condición necesaria para todo tipo admisible: si algún elemento de `derivado_de` está rechazado, la verificación es `falla`. Nunca cuenta como compuerta de admisión. *(C7)*

**R11. Compuertas de admisión en v0.1.** Mientras no exista SPEC-002 hay dos:

| Compuerta | Tipos | Garantía | Pasa cuando |
| --- | --- | --- | --- |
| Confirmación por persona | `fenomeno`, `ficha_sistema`, `ficha_problema`, `fuente`, `sistema_observacion`, `supuesto`, `hipotesis`, `experimento`, `decision` de clase `compromiso` | especificación | El actor de la operación (proponer o reevaluar) es una persona, o una persona ya confirmó ese mismo contenido en una versión anterior de la serie. En otro caso devuelve `no_evaluado` |
| Respaldo revisado | `afirmacion` | especificación | `respaldo.estado` es distinto de `no_revisado` (C8 garantiza que lo registró una persona) |

La confirmación es una propiedad del contenido: una reevaluación hecha por un actor que no es persona no puede repetirla, pero tampoco la revoca. La confirmación acredita que el elemento representa lo que una persona declaró, no que sea correcto sobre el mundo. Los modelos no tienen compuerta de admisión hasta SPEC-002 y quedan `pendiente`. En consecuencia, una hipótesis propuesta por una función LLM queda `pendiente` hasta que una persona la reevalúe. *(C15; principio 5)*

### Dictámenes

**R12. Contenido frente a dictamen.** Una versión de contenido cambia lo que el elemento dice; un dictamen cambia solo su admisión. Reglas:

1. Solo `reevaluar` produce dictámenes, y solo si el estado de admisión cambia.
2. El autor del dictamen es el actor de `reevaluar` si es una persona; en otro caso, el motor `registro`.
3. La admisión vigente de un contenido es la del último dictamen de la serie de versiones contiguas con ese contenido.
4. Una referencia a cualquier versión de esa serie se refiere a ese contenido y usa su admisión vigente. Las referencias existentes no necesitan actualizarse cuando solo cambia la admisión.

*(Evita que confirmar una hipótesis deje a los modelos que la citan apuntando a una versión "vieja" que dice lo mismo)*

### Uso de lo pendiente

**R13. Explorar no es concluir.** Un elemento pendiente o de solo registro puede usarse para explorar: construir modelos, ejecutar corridas, diseñar experimentos. El registro no lo impide, pero transmite sus limitaciones (6.3) a todo lo que dependa de él.

**R14. Condición de los concluyentes.** Un elemento concluyente:

- debe declarar sus fundamentos: una evaluación empírica, en `base_refs` (el esquema ya lo exige); una decisión de intervención o descarte, con `procedencia.tipo = derivado` y al menos un elemento en `derivado_de`. Sin fundamentos declarados se rechaza en la entrada con `SPEC001-FUNDAMENTO`;
- se rechaza en la entrada con `SPEC001-USO` si su cierre de dependencias contiene un elemento rechazado;
- en otro caso se registra con una de dos condiciones: **provisional**, si su cierre tiene alguna limitación de 6.3, o **sin limitaciones formales**, si no tiene ninguna;
- cualquier presentación de un concluyente debe mostrar su condición y, si es provisional, sus limitaciones. El registro las entrega en el recibo y en `limitaciones()`.

"Sin limitaciones formales" significa solo que el registro no encontró ninguna de las limitaciones de 6.3; no equivale a validez empírica. Por eso, un concluyente cuyo cierre no contiene ningún elemento con soporte EVIDENCED recibe la limitación `sin_evidencia` y queda provisional.

Una decisión de clase `compromiso` no es concluyente, pero desde 0.3.2 también debe declarar sus fundamentos (`procedencia.tipo = derivado` y `derivado_de` no vacío); sin ellos se rechaza con `SPEC001-FUNDAMENTO`. `SPEC001-USO` y `sin_evidencia` no se le aplican.

*(Permite trabajar con supuestos y datos ficticios sin presentar como conclusión lo que depende de ellos)*

### Integridad del registro

**R15. Orden de comprobaciones.** Para cada operación: primero idempotencia (R18), después concurrencia (R17), después validación (R06). Así, repetir una operación ya registrada devuelve su recibo y no un conflicto.

**R16. Cadena de hashes.** Cada lote produce `hash_estado = sha256(hash_anterior || forma_canónica({revision, actor, elementos}))`, con los elementos tal como quedaron registrados (incluida `registrado_en`) y en el orden del lote. El hash de la revisión 0 es el sha256 de la cadena vacía. Forma canónica: JSON con claves ordenadas, sin espacios, UTF-8. *(C4; detecta alteraciones de lo registrado)*

**R17. Concurrencia.** Si `revision_base` difiere de la revisión actual, el registro responde `conflicto` sin registrar nada. Quien propone vuelve a leer y reconstruye; el registro no reintenta por su cuenta.

**R18. Idempotencia.** Una operación con una `clave_idempotencia` ya usada y el mismo contenido devuelve el recibo original. Con otro contenido se rechaza en la entrada con `SPEC001-IDEMPOTENCIA`.

**R19. Dos clases de reproducibilidad.**

- **Ejecución nueva:** las mismas operaciones en el mismo orden, sobre un expediente vacío y con las mismas compuertas, producen las mismas versiones, estados de admisión, limitaciones y diagnósticos. Los hashes pueden diferir, porque cambian las fechas.
- **Reconstrucción histórica:** recalcular la cadena a partir de un contenedor de exportación, con sus lotes y fechas originales, produce exactamente los mismos hashes.

**R20. Conocimiento en una revisión histórica.** La admisión y las limitaciones de un elemento se pueden consultar en cualquier revisión pasada, y en esa revisión solo cuentan los dictámenes y versiones registrados hasta ella. Un dictamen posterior no cambia lo que se sabía antes: las limitaciones que el recibo de un elemento informó al registrarlo siguen siendo las de esa revisión, aunque después se confirme algo de lo que dependía. *(Permite juzgar una decisión con el conocimiento disponible cuando se tomó)*

## 6. Diagnósticos, dependencias y limitaciones

### 6.1 Códigos

| Código | Significado |
| --- | --- |
| `SPEC001-CAMPO-RESERVADO` | El elemento propuesto trae un campo que asigna el registro |
| `SPEC001-SIN-CAMBIO` | Versión idéntica a la vigente |
| `SPEC001-IDEMPOTENCIA` | Clave de idempotencia reutilizada con otro contenido |
| `SPEC001-USO` | Concluyente que depende de un elemento rechazado |
| `SPEC001-FUNDAMENTO` | Concluyente sin fundamentos declarados |
| `SPEC001-CICLO` | Ciclo de dependencias dentro de un lote |
| `SPEC001-REEVALUACION` | `reevaluar` sobre un contenido superado o de un tipo sin admisión |
| `C6` a `C10` | Contratos incorporados en R08 |
| `SPEC008-CANAL` | Adjudicación registrada por un actor distinto de `motor/adjudicacion` (C16) |
| `SPEC008-HISTORIA` | Lote con una adjudicación que versiona elementos existentes de otros tipos (C17) |
| `C18` | Adjudicación que cita un compromiso no vigente, no admitido o sin confirmación de una persona |
| `SPEC009-CONTRATO` | Contrato de proyección no evaluable, o citado sin estar vigente, admitido y confirmado por una persona (C20) |
| `SPEC009-CANAL`, `SPEC009-INMUTABLE`, `SPEC009-LOTE` | Canal, versión nueva o lote mixto de una solicitud, lectura o proyección (C21) |
| `SPEC009-VIGENTE`, `SPEC009-SOLICITUD` | Solicitud desde una proyección no vigente o distinta del diseño registrado (C22) |
| `SPEC009-SELLO`, `SPEC009-IDENTIDAD`, `SPEC009-LINAJE` | Lectura con sello alterado, otra identidad en el cuerpo o linaje con su solicitud roto (C23) |
| `SPEC009-EVIDENCIA`, `SPEC009-CALCULO` | Proyección que omite evidencia del contrato o no coincide con el recálculo (C24) |
| `C11` | Aviso de referencia a una versión con contenido superado |

### 6.2 Campos de dependencia

Subconjunto de los campos de referencia que indican "esto se apoya en aquello". Los demás (rivales, hipótesis que un experimento pretende separar, lo que una decisión afecta, el objeto de una evaluación) no transmiten limitaciones.

| Tipo | Campos |
| --- | --- |
| Todos | `procedencia.fuente_ref`, `procedencia.corrida_ref`, `procedencia.derivado_de` |
| `justificacion` | `antecedentes` |
| `sistema_observacion` | `fenomeno_ref`, `observable.fuente_ref` |
| `modelo` | `supuesto_refs`, `hipotesis_refs` |
| `corrida` | `modelo_ref` |
| `cifra` | `variable.modelo_ref`, `observable.fuente_ref` |
| `evaluacion_hipotesis` | `base_refs` |
| `resultado` | `cifra_refs`, `fuente_refs` |
| `adjudicacion` | `compromiso_ref`, `evaluaciones.*.base_refs`, `origenes.*.fuente_ref` |
| `solicitud_lectura` | `contrato_ref`, `proyeccion_ref` |
| `lectura` | `contrato_ref`, `solicitud_ref` |
| `proyeccion` | `contrato_ref`, `solicitud_refs`, `lectura_refs` |

Una `decision` de clase `compromiso` declara en `procedencia.derivado_de` los elementos que cita su artefacto (rivales, testigos, fuentes, predicciones); así sus limitaciones llegan a la adjudicación por el cierre de dependencias.

### 6.3 Limitaciones heredadas

Para un elemento, son las de cada elemento de su cierre de dependencias:

| Limitación | Cuándo |
| --- | --- |
| `pendiente` | Elemento admisible cuya admisión vigente es pendiente |
| `ficticio` | `incertidumbre.forma = ficticio` |
| `supuesto` | `soporte.estado` es ASSUMED o BOUNDED |
| `retractado` | Alguna versión del mismo id, registrada hasta la revisión consultada, tiene `soporte.retractado` verdadero |
| `rechazado` | Admisión vigente rechazada (bloquea a los concluyentes, R14) |
| `sin_evidencia` | Solo para concluyentes: ningún elemento del cierre tiene soporte EVIDENCED |

Cada limitación se informa con el `id@version` que la origina (salvo `sin_evidencia`, que es del cierre completo).

## 7. Criterios de aceptación

Parten del expediente `examples/cafeteria-a-minimo.json`, registrado lote a lote. Los actores se fijan por canal (R05).

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| A01 | Un expediente vacío | La persona propone un lote con los tres fenómenos, los dos supuestos, las dos hipótesis y sus dos modelos, que se refieren entre sí | Se registran los nueve con versión 1; fenómenos, supuestos e hipótesis quedan `admitido`; los modelos, `pendiente`; revisión 1 | R02, R03, R09, R11 |
| A02 | El expediente de A01 | Se propone un elemento con `version: 7` o con `autor` | `rechazado_en_entrada`, `SPEC001-CAMPO-RESERVADO` | R02, R06 |
| A03 | Cualquiera | Se propone un lote con una referencia a un id inexistente | `rechazado_en_entrada`, `C3`; la propuesta queda en la bitácora; nada del lote se registra | R03, R06 |
| A04 | Cualquiera | Se proponen entradas mal formadas (las de `ROBUSTEZ` en `scripts/validate.py`) | Cada una produce diagnósticos y ninguna excepción | R06 |
| A05 | El expediente de A01 | Se propone de nuevo `hip-maquina` con el mismo contenido | `rechazado_en_entrada`, `SPEC001-SIN-CAMBIO` | R04 |
| A06 | Una compuerta obligatoria de prueba para modelos que devuelve `falla` | La función LLM propone `mod-b1` | Se registra `rechazado` con su verificación | R07, R09 |
| A07 | El expediente de A06 | La persona propone un supuesto con `derivado_de` que incluye `mod-b1@1` | Se registra `rechazado` por la verificación de dependencias, aunque la confirmación por persona pase | R09, R10 |
| A08 | El expediente de A06 | Se propone una justificación con `mod-b1@1` como antecedente | `rechazado_en_entrada`, `C7` | R08 |
| A09 | Ninguna compuerta de admisión para un tipo | Se propone un elemento de ese tipo cuyas dependencias están bien | Queda `pendiente`, no `admitido` | R09 |
| A10 | La función LLM propone una hipótesis | La persona la reevalúa | Primero `pendiente`; tras `reevaluar`, un dictamen de autor persona deja el contenido `admitido`; el modelo que citaba la versión 1 ve la admisión nueva sin cambiar su referencia y sin aviso `C11` | R11, R12 |
| A11 | Una hipótesis ya admitida | La función LLM pide `reevaluar` | No hay cambio de estado; no se registra nada | R12 |
| A12 | Un supuesto ficticio propuesto por la función LLM (por tanto pendiente), usado por un modelo, una corrida y una cifra | Se registra una evaluación empírica `contradicho` basada en esa cifra | Se registra como concluyente provisional; el recibo lista `ficticio` y `pendiente` con sus orígenes | R13, R14 |
| A13 | El modelo rechazado de A06 y una corrida suya | Se registra una evaluación empírica `compatible` basada en esa corrida | `rechazado_en_entrada`, `SPEC001-USO` | R14 |
| A14 | Un experimento `exp@1` con un resultado registrado, y su revisión `exp@2` | Se propone una predicción para `exp@2` | `rechazado_en_entrada`, `C6` | R08 |
| A15 | Un experimento sin resultados | Se propone un lote con un resultado y una predicción del mismo experimento | `rechazado_en_entrada`, `C6` | R08 |
| A16 | Un expediente con `afecta_personas: true` | Se propone un experimento de campo con revisión ética `no_requerida` | `rechazado_en_entrada`, `C10` | R08 |
| A17 | La función LLM y una afirmación con `respaldo.estado = respalda` | La función LLM la propone | `rechazado_en_entrada`, `C8` | R05, R08 |
| A18 | `sup-llegadas@1` | Se propone una versión retractada con `retractado_por` hacia un elemento anterior | `rechazado_en_entrada`, `C9` | R08 |
| A19 | Una operación ya registrada | Se repite con la misma clave y el mismo contenido, aunque la revisión haya avanzado | Se devuelve el recibo original; ni conflicto ni registro nuevo | R15, R18 |
| A20 | Una operación ya registrada | Se repite con la misma clave y otro contenido | `rechazado_en_entrada`, `SPEC001-IDEMPOTENCIA` | R18 |
| A21 | Un expediente en revisión 5 | Se propone con `revision_base: 4` y una clave nueva | `conflicto`; nada se registra | R17 |
| A22 | El ejemplo completo registrado lote a lote | Se ejecutan de nuevo las mismas operaciones sobre un expediente vacío | Mismas versiones, admisiones, limitaciones y diagnósticos; los hashes pueden diferir | R19 |
| A23 | Un contenedor de exportación | Se recalcula la cadena con sus lotes y fechas | Mismos hashes; si se altera un elemento, el hash de su revisión y los siguientes no coinciden | R16, R19 |
| A24 | Un expediente exportado | Se valida el campo `expediente` del contenedor | Valida contra el esquema v0.1.0 sin errores | 4.4 |
| A25 | Cualquiera | Se busca una operación que modifique o borre un elemento | No existe | R01 |
| A26 | Una hipótesis propuesta por la función LLM y confirmada después por una persona (dictamen, `admitido`) | La función LLM pide `reevaluar` | `sin_cambio`: la confirmación anterior se conserva y no se registra ningún dictamen | R11, R12 |
| A27 | Una compuerta de prueba que cuenta sus invocaciones | Se propone un lote con un elemento que viola el esquema y otro válido | `rechazado_en_entrada`; la compuerta se invocó cero veces | R06 |
| A28 | Cualquiera | Se propone un lote con dos supuestos que se citan mutuamente en `derivado_de` | `rechazado_en_entrada`, `SPEC001-CICLO` | R06 |
| A29 | Cualquiera | Se propone una decisión de descarte sin `derivado_de` | `rechazado_en_entrada`, `SPEC001-FUNDAMENTO` | R14 |
| A30 | Una cifra simulada sin limitaciones salvo que nada en su cierre está evidenciado | Se registra una evaluación empírica `contradicho` basada solo en ella | Queda provisional con la limitación `sin_evidencia`, nunca "sin limitaciones formales" | R14 |
| A31 | Una decisión registrada en la revisión *r* que depende de un supuesto pendiente | En *r+1* una persona confirma el supuesto con `reevaluar` | `limitaciones(decisión, r)` sigue listando `pendiente`; `limitaciones(decisión)` en la revisión actual ya no; el recibo original no cambia | R20 |
| A32 | `crear` | Se crea un expediente nuevo | Cabecera `version_esquema` 0.3.0; un expediente con cabecera 0.2.0 se abre sin reescribirla (HX01) | 4.0 |
| A33 | Hipótesis y fuente admitidas | La persona propone un compromiso derivado de ellas; después `motor/adjudicacion` registra una adjudicación que lo cita | Compromiso `admitido` por confirmación de persona; adjudicación registrada como `solo_registro`; su cierre incluye el compromiso y lo que este cita | R09, R11, C18 |
| A34 | Un compromiso propuesto por la función LLM | Una persona lo reevalúa y después se registra la adjudicación | Primero `pendiente`; tras el dictamen, la adjudicación se registra | R11, R12, C18 |
| A35 | Un compromiso confirmado | Una persona, la función LLM, otro motor o `motor/registro` proponen una adjudicación | `rechazado_en_entrada`, `SPEC008-CANAL` | C16 |
| A36 | Un compromiso confirmado | `motor/adjudicacion` propone una adjudicación junto con una versión nueva de un elemento existente | `rechazado_en_entrada`, `SPEC008-HISTORIA`; si el elemento que acompaña es nuevo, el lote se registra | C17 |
| A37 | Un compromiso pendiente, uno rechazado (depende de un elemento rechazado), uno superado por una versión posterior distinta, o uno propuesto en el mismo lote | Se propone una adjudicación que lo cita | `rechazado_en_entrada`, `C18` en los cuatro casos (control negativo del compromiso rechazado) | C18 |
| A38 | Una decisión de clase distinta de `compromiso` | Se propone una adjudicación que la cita | `rechazado_en_entrada`, `SPEC008-COMPROMISO` | Esquema 0.3.0 |
| A39 | Una adjudicación registrada | Una persona pide `reevaluar` | `rechazado_en_entrada`, `SPEC001-REEVALUACION` | R09, R12 |
| A40 | Un contrato de proyección propuesto por la función LLM, o admitido por otra compuerta sin persona, o superado por otra versión | `motor/proyeccion` propone una proyección que lo cita | `rechazado_en_entrada`, `SPEC009-CONTRATO`; un contrato con tolerancia distinta de 0 o una acción fuera del dominio se rechaza al proponerlo | C20 |
| A41 | Un contrato confirmado | Una persona, la función LLM, otro motor o un importador proponen una proyección; un motor propone una lectura; se propone una versión nueva de una proyección o un lote con dos elementos | `SPEC009-CANAL`, `SPEC009-INMUTABLE`, `SPEC009-LOTE` | C21 |
| A42 | Una proyección con una solicitud ya emitida | Se propone otra solicitud desde ella, o una con predicciones, región previa, acción o costo distintos del diseño | `SPEC009-VIGENTE` o `SPEC009-SOLICITUD` | C22 |
| A43 | Una solicitud registrada | Se propone una lectura que la nombra sin citarla, que cita otra, que cita una solicitud aún no registrada o cuyo cuerpo tiene otra identidad | `SPEC009-LINAJE`, `C3` o `SPEC009-IDENTIDAD` | C23 |
| A44 | Una lectura entregada | Se altera su cierre sin rehacer el sello | `rechazado_en_entrada`, `SPEC009-SELLO`; el expediente no cambia | C23, T2-21 |
| A45 | Una lectura registrada | Se entrega otra vez con la misma identidad y el mismo cuerpo, o con otro cuerpo | Mismo recibo, sin lote ni costo nuevos; con otro cuerpo, versión nueva y conflicto de identidad en la proyección | C23, T2-21 |
| A46 | Evidencia registrada | `motor/proyeccion` propone una proyección con F, alcance, diseño o presupuesto alterados, o sin una lectura o solicitud | `SPEC009-CALCULO` o `SPEC009-EVIDENCIA` | C24 |
| A48 | Una lectura registrada antes que su solicitud, sin citarla, con el nombre que la solicitud tendrá | Se registra la solicitud y una proyección, y se reabre | La lectura sigue `no_autorizada`, F sin cambios y la solicitud pendiente; una lectura posterior con referencia filtra | C23, C24 |
| A49 | Un contrato pendiente, o superado por otra versión | Se pide la proyección vigente o se reconstruye | Sin proyección vigente (`SPEC009-CONTRATO`); la reconstrucción muestra el cálculo y la autorización física, pero no autoriza la conclusión ni la adquisición | C20 |
| A50 | Un recibo con la admisión, la condición o las limitaciones alteradas | `verificar_recibo` o la reconstrucción | `SPEC009-RECIBO`; el recibo original sigue verificando tras revisiones posteriores | T2-21 |
| A51 | Una lectura anticipada sin linaje y, después, su solicitud registrada | Se reentrega el mismo cuerpo, antes y después de reabrir, o se propone directamente una versión con `solicitud_ref` | Recibo original, sin evento nuevo y la lectura sigue `no_autorizada`; la propuesta directa da `SPEC009-LINAJE`; una lectura nueva con referencia sí filtra | C23, T2-21 |
| A47 | Un episodio registrado | Se reabre el expediente sin el archivo del contrato | Pregunta, familia, solicitud con su región previa, lectura, región y resultado se reconstruyen y coinciden con el evaluador de T2-1; un recibo alterado da `SPEC009-RECIBO` y una cadena alterada impide abrir | C24, T2-22 |

## 8. Preguntas abiertas

1. **Dictámenes como elementos propios.** R12 resuelve el problema de referencias sin cambiar el esquema. Si la serie de dictámenes crece mucho, el esquema v0.2 podría registrarlos como elementos aparte. No se propone ahora.
2. **Concluyentes.** La lista de la sección 3 es mínima. Si el corte A necesita otros (por ejemplo, la explicación final de lo aprendido), se agregan aquí.
3. **Canales del contexto.** R05 exige canales con actor fijo. En el registro local, la persona controla la máquina y podría configurar mal un canal; la garantía es que el LLM no elige su canal, no que la persona no pueda equivocarse.

## 9. Qué pasos del corte vertical A sostiene

| Paso | Lo que necesita de SPEC-001 |
| --- | --- |
| 1. Caracterizar el sistema | Registrar fenómenos y fichas confirmados por la persona (R11) |
| 2. Construir un modelo ejecutable | Registrar hipótesis, supuestos y modelos en un lote con referencias mutuas (R03); los modelos quedan pendientes hasta SPEC-002 |
| 3. Incorporar información parcial | Registrar fuentes, observables y sistemas de observación (R06, R11) |
| 4. Identificar qué no podemos conocer | Limitaciones heredadas visibles, incluida la falta de evidencia (R13, R14, 6.3) |
| 5. Proponer y registrar un experimento | Experimento y predicciones antes del resultado (C6 en R08); cadena de hashes para mostrar el orden (R16) |
| 6. Incorporar nueva evidencia | Resultados y evaluaciones; concluyentes provisionales con sus limitaciones (R14) |
| 7. Revisar el modelo y explicar qué aprendimos | Versiones nuevas sin perder las anteriores (R01, R12); conocimiento disponible en cada revisión (R20); historial y exportación (4.3, 4.4) |

Cada requisito se justifica por al menos uno de estos pasos. La importación se difirió porque ninguno la necesita.
