# SPEC-001 · Registro y admisión del expediente

| Campo | Valor |
| --- | --- |
| Estado | Borrador |
| Versión | 0.1 |
| Depende de | Esquema del expediente v0.1.0 (`schema/expediente.schema.json`) |
| Principios de arquitectura | 1 (el expediente es el núcleo), 2 (el LLM propone, el software garantiza), 3 (compuertas de admisibilidad), 5 (abstenerse es válido), 8 (rigor proporcional) |

## 1. Propósito

El registro es el único camino para que algo entre al expediente. Recibe propuestas de personas, funciones LLM, motores e importadores; comprueba que sean estructuralmente válidas; ejecuta las compuertas de admisión que correspondan; y agrega los elementos sin modificar nunca lo ya registrado.

Esta especificación existe para que ninguna regla de integridad dependa de que quien propone la respete. En particular, quien propone no puede asignarse una versión, una fecha de registro ni un estado de admisión.

## 2. Alcance

**Incluye:** recepción de propuestas, validación estructural, ejecución de compuertas registradas, asignación de versión y fecha, registro inmutable, bitácora de propuestas rechazadas en la entrada, recibos, control de concurrencia, consultas básicas, exportación e importación, y los contratos C4, C6 (solo orden), C7, C8, C9, C10 y C11 del esquema.

**No incluye:**

| Fuera de alcance | Dónde se tratará |
| --- | --- |
| Compuertas de dominio para modelos (integridad computacional, compatibilidad con la especificación) | SPEC-002 |
| Comprobar una cifra simulada contra los resultados de su corrida (C5) | SPEC-003 |
| Sellado y custodia de predicciones; comprobación del sello (parte de C6) | SPEC-004 |
| Cálculo del ATMS y de la vigencia de evaluaciones | Especificación futura |
| Tecnología de almacenamiento, lenguaje y lugar de ejecución | Decisión de implementación posterior a la aprobación |
| Autenticación e identidad de las personas | Pregunta abierta 3 |

## 3. Definiciones

- **Propuesta:** uno o más elementos que alguien pide agregar al expediente. Una propuesta con varios elementos es un **lote**.
- **Elemento propuesto:** un elemento del esquema sin los campos que asigna el registro (`version`, `registrado_en`, `admision`).
- **Revisión del expediente:** número entero que aumenta en uno con cada lote registrado. La revisión 0 es el expediente vacío.
- **Compuerta:** procedimiento que recibe un elemento propuesto y el expediente, y devuelve una o más verificaciones (`garantia`, `verificador`, `resultado`, `detalle`). Cada compuerta declara a qué tipos de elemento se aplica, qué garantía evalúa y si es **obligatoria**.
- **Validación estructural:** el esquema v0.1.0 más los contratos C1, C2, C3 y C12 a C15, evaluados sobre el expediente con la propuesta agregada.
- **Bitácora de entrada:** registro, separado de los elementos, de las propuestas que no pasaron la validación estructural.

## 4. Operaciones

Descritas en términos de entradas y salidas, sin fijar protocolo.

### 4.1 `proponer`

**Entrada:**

| Campo | Obligatorio | Descripción |
| --- | --- | --- |
| `expediente_id` | Sí | Expediente destino |
| `revision_base` | Sí | Revisión del expediente que tenía a la vista quien propone |
| `clave_idempotencia` | Sí | Cadena única elegida por quien propone |
| `elementos` | Sí | Lista de elementos propuestos (uno o más) |

**Salida:** un **recibo** con:

| Campo | Descripción |
| --- | --- |
| `resultado` | `registrado`, `rechazado_en_entrada` o `conflicto` |
| `revision` | Revisión resultante (si se registró) o revisión actual (si no) |
| `elementos` | Para cada elemento registrado: `id@version` y estado de admisión asignado |
| `diagnosticos` | Lista de diagnósticos (código, lugar, mensaje), vacía si no hay |
| `hash_estado` | Hash encadenado del expediente tras la operación (ver R13) |

### 4.2 Consultas

- `elemento(id@version)`: devuelve esa versión exacta.
- `vigentes(filtro)`: devuelve la última versión de cada id, filtrable por tipo y por estado de admisión. Es una vista derivada; no reemplaza al registro.
- `historial(id)`: todas las versiones de un id, en orden.
- `bitacora(desde, hasta)`: entradas de la bitácora de entrada.

### 4.3 `exportar` e `importar`

- `exportar` produce un documento válido contra el esquema v0.1.0 con todos los elementos y la cadena de hashes.
- `importar` reconstruye un expediente a partir de un documento exportado (ver R16).

## 5. Requisitos

### Registro inmutable

**R01. Solo agregar.** El registro no debe modificar ni eliminar un elemento registrado. Todo cambio se registra como una versión nueva del mismo id. *(Contrato C4; principio 1)*

**R02. Campos asignados por el registro.** El registro debe asignar `version` (la siguiente del id, o 1 si es nuevo) y `registrado_en` (su propio reloj, no decreciente en el orden de registro). Si un elemento propuesto trae `version`, `registrado_en` o `admision`, la propuesta debe rechazarse en la entrada con el diagnóstico `SPEC001-CAMPO-RESERVADO`. *(Principio 2)*

**R03. Atomicidad del lote.** Un lote se registra completo o no se registra. Las referencias de un elemento del lote pueden apuntar a otros elementos del mismo lote, con la versión que el registro les asignará. *(Necesario para hipótesis y modelos que se refieren mutuamente, como en el ejemplo de la cafetería)*

### Entrada

**R04. Validación estructural.** Antes de registrar, el registro debe asignar los campos de R02 y R09 y ejecutar la validación estructural sobre el expediente con el lote agregado. Si hay al menos un error, el lote debe rechazarse en la entrada: el expediente no cambia, la propuesta y sus diagnósticos se guardan en la bitácora de entrada, y el recibo devuelve `rechazado_en_entrada` con todos los diagnósticos. *(Contratos C1 a C3, C12 a C15)*

**R05. Rechazo en la entrada frente a rechazo en la admisión.** Una propuesta mal formada no puede ser un elemento, porque violaría el esquema; por eso va a la bitácora. Una propuesta bien formada que no supera una compuerta sí se registra como elemento, con `admision.estado = rechazado`. El registro no debe confundir ambos casos. *(Decisión 4 del esquema: registro histórico separado de la admisibilidad)*

**R06. Contratos de uso.** La validación estructural debe incluir además:

- **C7 (justificaciones):** ninguna justificación puede tener entre sus antecedentes un elemento rechazado. Diagnóstico `C7`. La otra mitad de C7 se aplica en la admisión (R09).
- **C8:** `contenido.respaldo` con estado distinto de `no_revisado` y `revision_etica.estado = aprobada` solo pueden registrarse en elementos cuyo autor sea una persona. Diagnóstico `C8`.
- **C9:** `retractado_por` debe apuntar a un elemento registrado después del elemento retractado. Diagnóstico `C9`.
- **C10:** si `madurez.afecta_personas` es verdadero, ningún experimento de campo puede declarar `revision_etica.nivel = no_requerida`. Diagnóstico `C10`.
- **C6 (orden):** una predicción no puede registrarse si ya existe un resultado del mismo experimento. Diagnóstico `C6`.

**R07. Versiones superadas.** Una referencia a una versión que ya tiene sucesora no debe impedir el registro, pero el recibo debe incluir un aviso `C11`. *(Contrato C11)*

### Admisión

**R08. Política por tipo.** El registro debe aplicar esta política:

| Tipos | Estado inicial de admisión |
| --- | --- |
| `fenomeno`, `ficha_sistema`, `ficha_problema`, `fuente`, `afirmacion`, `sistema_observacion`, `supuesto`, `modelo`, `hipotesis`, `experimento` | Según las compuertas (R09) |
| `justificacion`, `nogood`, `corrida`, `cifra`, `evaluacion_hipotesis`, `prediccion`, `resultado`, `decision` | `solo_registro` |

Los tipos de `solo_registro` registran hechos del proceso; sus reglas son estructurales y no hay nada que admitir. *(Principio 3)*

**R09. Resultado de las compuertas.** Para cada elemento de un tipo admisible, el registro debe ejecutar todas las compuertas registradas para ese tipo y guardar sus verificaciones en `admision.verificaciones`. El estado debe ser:

- `rechazado` si alguna compuerta obligatoria devuelve `falla`; `admision.motivo` resume las fallas.
- `admitido` si todas las compuertas obligatorias devuelven `pasa`.
- `pendiente` en cualquier otro caso: no hay compuertas obligatorias para el tipo, alguna devolvió `indeterminado` o `no_evaluado`, o una compuerta no pudo ejecutarse.

Nunca debe asignarse `admitido` sin al menos una compuerta obligatoria que haya devuelto `pasa`.

Además, el registro debe aplicar a todo tipo admisible una verificación implícita y obligatoria de dependencias (C7): si algún elemento de `derivado_de` está rechazado, la verificación es `falla` y el elemento queda `rechazado`. El elemento se registra igual, para que conste qué se intentó. *(Principios 2, 3 y 5; contrato C7)*

**R10. Hipótesis de autores no humanos.** Una hipótesis cuyo autor no sea una persona no debe quedar `admitida`, aunque sus compuertas pasen: queda `pendiente`, o `rechazado` si una compuerta obligatoria falla. *(Contrato C15)*

**R11. Cambio de admisión.** Un elemento `pendiente` solo cambia de estado mediante una versión nueva cuyo `contenido` y `atributos` sean idénticos a los de la versión anterior, cuyo autor sea una compuerta (clase `motor`) o una persona, y cuyo estado resulte de ejecutar de nuevo las compuertas según R09. Quien propone no aporta verificaciones: las produce el registro. Si el contenido difiere, es una versión ordinaria y vuelve a pasar por R09. Ninguna versión puede pasar a `admitido` un elemento con una verificación obligatoria vigente en `falla`. Diagnóstico `SPEC001-ADMISION`.

**R12. Compuerta mínima en v0.1.** Mientras no exista SPEC-002, la única compuerta registrada es la estructural, que no es obligatoria para ningún tipo. En consecuencia, todo elemento de tipo admisible queda `pendiente`. Esto es deliberado: el registro no debe admitir nada que no haya evaluado una compuerta de dominio. *(Principio 5)*

### Integridad del registro

**R13. Cadena de hashes.** Cada lote registrado debe producir `hash_estado = sha256(hash_estado_anterior || forma_canónica(lote registrado))`, con `hash_estado` de la revisión 0 igual al sha256 de la cadena vacía. La forma canónica es JSON con claves ordenadas, sin espacios y en UTF-8. *(Hace detectable cualquier modificación posterior; contrato C4)*

**R14. Concurrencia.** Si `revision_base` es distinta de la revisión actual, el registro debe responder `conflicto` sin registrar nada, con la revisión actual en el recibo. Quien propone debe volver a leer y reconstruir la propuesta; el registro no reintenta por su cuenta. *(Mismo patrón que los recibos sin reintentos ciegos de Buffalo)*

**R15. Idempotencia.** Una segunda propuesta con la misma `clave_idempotencia` y el mismo contenido debe devolver el recibo original sin registrar nada nuevo. Con la misma clave y distinto contenido debe rechazarse en la entrada con `SPEC001-IDEMPOTENCIA`.

**R16. Importación verificada.** `importar` debe volver a registrar los elementos en su orden original, verificar la cadena de hashes y ejecutar la validación estructural. Si la cadena no coincide o la validación falla, no debe crearse el expediente. *(Portabilidad, sección Expediente del documento de arquitectura)*

**R17. Determinismo.** Con el mismo expediente, la misma propuesta y las mismas compuertas, el registro debe producir el mismo recibo, salvo `registrado_en`.

## 6. Diagnósticos

Los diagnósticos usan la forma `(código, lugar, mensaje)` de `scripts/validate.py`. Códigos que agrega esta especificación:

| Código | Significado |
| --- | --- |
| `SPEC001-CAMPO-RESERVADO` | El elemento propuesto trae un campo que asigna el registro |
| `SPEC001-IDEMPOTENCIA` | Clave de idempotencia reutilizada con otro contenido |
| `SPEC001-ADMISION` | Cambio de admisión que no cumple R11 |
| `C6`, `C7`, `C8`, `C9`, `C10` | Contratos del esquema incorporados en R06 (C7 también en R09) |
| `C11` | Aviso de referencia a una versión superada |

## 7. Criterios de aceptación

Se verificarán con un conjunto de pruebas que parta del expediente de ejemplo `examples/cafeteria-a-minimo.json`, registrado lote a lote. Cada prueba indica qué requisito verifica.

| # | Dado | Cuando | Entonces | Verifica |
| --- | --- | --- | --- | --- |
| A01 | Un expediente vacío | Se proponen en un lote las dos hipótesis y sus dos modelos, que se refieren entre sí | Se registran los cuatro con versión 1 y la revisión pasa a 1 | R02, R03 |
| A02 | El expediente de A01 | Se propone un elemento con `version: 7` | `rechazado_en_entrada`, `SPEC001-CAMPO-RESERVADO`; la revisión no cambia | R02, R04 |
| A03 | Cualquier expediente | Se propone un lote en el que un elemento referencia un id inexistente | `rechazado_en_entrada` con un diagnóstico `C3`; la propuesta queda en la bitácora; ningún elemento del lote se registra | R03, R04 |
| A04 | El modelo `mod-b1` y una compuerta obligatoria de prueba que devuelve `falla` | Se propone | Se registra con `admision.estado = rechazado`, el motivo y la verificación | R05, R09 |
| A05 | El expediente de A04 y una compuerta obligatoria de prueba que pasa | Se propone un supuesto con `derivado_de` que incluye `mod-b1@1` | Se registra `rechazado`, con la verificación de dependencias en `falla` | R09 |
| A05b | El expediente de A04 | Se propone una justificación con `mod-b1@1` entre sus antecedentes | `rechazado_en_entrada`, `C7` | R06 |
| A06 | Una hipótesis propuesta por una función LLM y compuertas obligatorias que pasan | Se propone | Queda `pendiente` | R10 |
| A07 | Un supuesto `pendiente` y, registrada después, una compuerta obligatoria de prueba que pasa | Una persona propone una versión nueva idéntica | El registro ejecuta la compuerta y la versión 2 queda `admitida` | R11 |
| A08 | Un supuesto `pendiente` | Una función LLM propone una versión nueva idéntica para que se reevalúe | `rechazado_en_entrada`, `SPEC001-ADMISION` | R11 |
| A09 | Sin compuertas de dominio registradas | Se propone cualquier modelo bien formado | Queda `pendiente` | R12 |
| A10 | Un experimento con un resultado registrado | Se propone una predicción para ese experimento | `rechazado_en_entrada`, `C6` | R06 |
| A11 | Un expediente con `afecta_personas: true` | Se propone un experimento de campo con revisión ética `no_requerida` | `rechazado_en_entrada`, `C10` | R06 |
| A12 | Un expediente en revisión 5 | Se propone con `revision_base: 4` | `conflicto`; nada se registra; el recibo informa la revisión 5 | R14 |
| A13 | Una propuesta ya registrada | Se repite con la misma clave y el mismo contenido | Se devuelve el recibo original; la revisión no cambia | R15 |
| A14 | Una propuesta ya registrada | Se repite con la misma clave y otro contenido | `rechazado_en_entrada`, `SPEC001-IDEMPOTENCIA` | R15 |
| A15 | Un expediente registrado y exportado | Se altera un elemento del documento exportado y se importa | La importación falla por la cadena de hashes | R13, R16 |
| A16 | El ejemplo completo registrado lote a lote | Se exporta | El documento valida con `scripts/validate.py`, los tipos de registro quedan `solo_registro`, los admisibles `pendiente`, y repetir el registro reproduce la misma cadena de hashes | R08, R12, R13, R16, R17 |
| A17 | Un elemento que referencia `fp-colas@1` cuando ya existe `fp-colas@2` | Se propone | Se registra; el recibo incluye el aviso `C11` | R07 |
| A18 | Cualquier expediente | Se intenta cualquier operación que modifique o borre un elemento registrado | No existe operación que lo permita; la cadena de hashes de una copia alterada no coincide | R01, R13 |
| A19 | La fuente `fuente-pos@1` registrada | Una función LLM propone una afirmación con `respaldo.estado = respalda` | `rechazado_en_entrada`, `C8` | R06 |
| A20 | El supuesto `sup-llegadas@1` registrado | Se propone una versión que lo marca retractado con `retractado_por` apuntando a un elemento registrado antes que él | `rechazado_en_entrada`, `C9` | R06 |

## 8. Preguntas abiertas

1. **Admisión dentro del elemento.** En el esquema v0.1.0 la admisión vive en el elemento, así que cada cambio de admisión crea una versión con el mismo contenido (R11). Si eso genera demasiadas versiones, el esquema v0.2 podría registrar los dictámenes de admisión como elementos propios, igual que las evaluaciones de hipótesis. No se propone cambiarlo ahora.
2. **Admisión de elementos declarados por una persona.** R12 deja `pendiente` incluso una ficha del sistema que el propio investigador declara. Hace falta decidir si existe una compuerta de "confirmación por la persona" para fichas y fenómenos, que solo acredita que representan lo declarado.
3. **Identidad.** El registro confía en el campo `autor` de la propuesta. Sin autenticación, una función LLM podría declararse persona. Esta especificación no lo resuelve; mientras no exista autenticación, el registro debe operar solo en un entorno donde el canal de cada autor esté separado.
4. **Lugar de ejecución.** Buffalo ya tiene revisiones inmutables en Durable Objects y recibos sin reintentos; IGC tiene custodia en Python. La implementación decidirá dónde vive el registro después de aprobar esta especificación.
