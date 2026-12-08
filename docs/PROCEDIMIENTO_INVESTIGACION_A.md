# Procedimiento operativo · Primera investigación del corte A

Cómo llevar la investigación sobre el mundo `caf-411eee5c4607` usando **solo** las capacidades implementadas en Buffalo-Lab (SPEC-001 a SPEC-003 y SPEC-005 a SPEC-007, esquema 0.2.0). No agrega capacidades: cada paso nombra la función existente que lo ejecuta.

**Estado:** preparado, no iniciado. No se ha pedido E1 ni E2, ni se ha accedido al mundo reservado.

## 1. Reglas que no se negocian

1. **Nada de los fixtures de desarrollo se reutiliza.** Las pruebas (`tests/`) usan mundos inventados, capacidades fijadas en el código de prueba, planes, intervenciones elegidas y predicciones que solo sirven para probar el software. En la investigación, cada supuesto, intervalo, valor de plan, elección de experimento y predicción se formula de nuevo a partir del contrato público (E0) y de lo que digan las entregas y los análisis. Si una cifra coincide con un fixture, es porque el análisis la produjo, nunca porque se copió.
2. **Un solo experimento.** La aprobación de la solicitud no se puede deshacer (SPEC-005 R10): el presupuesto se fija por el historial de aprobaciones.
3. **El software decide qué es evidencia.** Claude propone; los motores ejecutan los contratos; el investigador confirma y decide. Ningún diagnóstico se esquiva con otra vía.
4. **Las entregas no se corrigen.** Una entrega rechazada se informa al investigador para que la consulte con el custodio.
5. **No se presenta identificación** en el sentido del evaluador privado (SPEC-005 R14; SPEC-007 R06).

## 2. Actores y canales

| Quién | Canal en el registro | Qué hace | Funciones |
| --- | --- | --- | --- |
| Claude (función LLM) | `{"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}` | Formula fenómenos, ficha, hipótesis, supuestos, modelos, plan, necesidad de información, experimento, predicciones y comentario | `Registro.proponer` |
| Investigador | `{"clase": "persona", "id": "investigador"}` | Confirma, decide, pide entregas al custodio, aprueba la solicitud | `Registro.reevaluar`, `Registro.proponer` |
| Importador | `mundo.IMPORTADOR` | Verifica e incorpora E0, E1, E2, E4 y respuestas "no disponible" | `mundo.Importador` |
| Motor PySD | `motor/pysd` | Corridas con contexto de plan | `analisis.correr_plan` (usa `Ejecutor`) |
| Motor de análisis | `motor/analisis` | Aporte, contraste, envolventes, tabla | `analisis.aporte`, `contrastar`, `envolventes`, `tabla` |
| Motores de solicitud y contraste | `motor/solicitud`, `motor/contraste` | `solicitud.json` y contraste de E4 | `mundo.generar_solicitud`, `mundo.contrastar_e4` |
| Motor de informe | `motor/informe` | Informe de lo aprendido | `informe.registrar` |

**Limitación de custodia:** el registro toma el actor del contexto de ejecución y no autentica a la persona (custodia local de un solo operador, SPEC-005 sección 3). Por eso Claude **solo** ejecuta una acción con el canal `persona` cuando el investigador la ha pedido de forma explícita en la conversación, y copia su instrucción en la `justificacion` de la decisión o en el motivo del elemento.

## 3. Preparación (una vez)

1. Rama `investigacion-caf-411eee5c4607` desde `main`; el expediente vive en `expedientes/caf-411eee5c4607/` y se versiona en esa rama al cierre de cada sesión.
2. Crear y abrir siempre con la misma instalación:

```python
from pathlib import Path
from buffalo_lab.registro import COMPUERTAS_V01, Registro
from buffalo_lab.ejecutor import contrato_spec003
from buffalo_lab import analisis, compuerta_modelos, mundo, informe
from buffalo_lab.conformidad import bateria

certificado = bateria.ejecutar()            # si no es "pasa", no se corre nada (SPEC-003 R01)
KW = dict(compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003, analisis.contrato_spec006])

MADUREZ = {"nivel_actual": 1, "nivel_objetivo": 4, "afecta_personas": False}  # lo confirma el investigador

def abrir(directorio, crear=False):
    reg = (Registro.crear(directorio, "caf-411eee5c4607", "Investigación A", MADUREZ, **KW) if crear
           else Registro.abrir(directorio, **KW))          # verifica la cadena de hashes
    compuerta_modelos.instalar(reg, certificado)
    mundo.instalar(reg)
    informe.instalar(reg)
    return reg
```

3. Al iniciar cada sesión: ejecutar la batería y comprobar `certificado["resultado"] == "pasa"`; abrir el expediente (si `abrir` lanza `ErrorDeIntegridad`, parar e informar).

## 4. Ciclo de interacción de Claude con el expediente

Cada contribución de Claude sigue el mismo ciclo:

1. **Redactar** el lote en JSON, sin los campos reservados (`version`, `registrado_en`, `autor`, `admision`).
2. **Proponer**: `reg.proponer(LLM, reg.cabecera["id"], reg.revision, clave, lote)`, con una clave de idempotencia nueva por propuesta distinta.
3. **Leer el recibo**:
   - `resultado`: `registrado` o `rechazado_en_entrada`;
   - `diagnosticos`: cada uno con `codigo`, `lugar`, `mensaje` y `nivel` (`error` o `aviso`);
   - por elemento, la referencia `id@version`, la admisión (`admitido`, `pendiente`, `rechazado`, `solo_registro`) y sus limitaciones heredadas.
4. **Responder al diagnóstico**: si hay rechazo, se corrige el contenido y se propone de nuevo; si un elemento queda `pendiente`, se pide la confirmación del investigador (sección 6). Los avisos se informan, no se ocultan.
5. **Usar la versión confirmada**: la confirmación (`reevaluar`) registra una versión nueva; desde ese momento se cita esa versión.

**Corridas.** Claude no corre modelos fuera de un plan para producir evidencia. Formula el plan (`analisis.construir_plan` ayuda a enumerar el producto cartesiano), lo registra como `decision` con `contenido.artefacto`, y pide las corridas con `analisis.correr_plan(reg, Ejecutor(reg, certificado), plan_ref)`. La función devuelve `{escenario_id: diagnósticos}` de los escenarios que el ejecutor rechazó; esos escenarios quedan **sin evaluar**, no cuentan como evidencia en contra, y aparecen en las notas de las evaluaciones.

**Diagnósticos de los motores.** Los procedimientos lanzan `ErrorDeEjecucion`, `ErrorDeAnalisis`, `ErrorDeEntrega` o `ErrorDeInforme`, con la lista `diagnosticos`. Claude los informa tal cual, con código y mensaje, y propone la corrección que corresponda; nunca reintenta por otra vía.

## 5. Recorrido

Las paradas marcadas **[INVESTIGADOR]** no se cruzan sin una instrucción explícita del investigador en la conversación.

| Paso | Qué hace Claude | Funciones | Parada |
| --- | --- | --- | --- |
| 1. Sistema | Importa E0 (archivos públicos). Formula fenómenos (uno por métrica, con `nombre` igual al código de la métrica; los de los observables; los de capacidades e incrementos), la ficha del problema y una hipótesis MAQ y una PER | `Importador.importar_e0`; `proponer(LLM, …)` | **[INVESTIGADOR]** confirma cada elemento (`reevaluar`) |
| 2. Modelos | Formula supuestos desde el texto de E0, acotados donde no hay información y con la razón de cada cota. Escribe un `.mdl` por hipótesis con la semántica del contrato (servicio `MIN(capacidad, pendientes/TIME STEP + aceptados)`), manifiesto completo, roles de cola, deltas con `representa`, `hipotesis_refs` y `supuesto_refs` | `proponer(LLM, …)`; la compuerta de SPEC-002 corre sola | **[INVESTIGADOR]** confirma supuestos y modelos; un modelo con integridad o conformidad en `falla` se corrige y se propone otra versión |
| 3. E1 | Comprueba la precondición (E0, ficha, hipótesis MAQ y PER) | — | **[INVESTIGADOR]** pide E1 al custodio y entrega el archivo |
| 3. E1 | Importa E1 con el mapa de observables a fenómenos | `Importador.importar_e1` | Si hay `SPEC005-ENTREGA` o `SPEC005-COHERENCIA`: se informa; el investigador consulta al custodio |
| 3. Plan | Formula el plan: todas las rivales, extremos de cada supuesto acotado, jornadas de E1 como perfiles, intervenciones del menú, tolerancia 0 salvo justificación; declara el número exacto de corridas | `construir_plan`; `proponer(LLM, …)`; `correr_plan` | **[INVESTIGADOR]** revisa el plan antes de correrlo (recomendado: fija qué se explora) |
| 4. E1 | Evalúa qué distingue E1 | `analisis.aporte` | — |
| 4. Necesidad | Si las evaluaciones lo justifican, formula la necesidad de información (deriva de las evaluaciones de E1 y nombra flujo o cola). Si el análisis mostrara que E1 basta, no se pide E2 | `proponer(LLM, …)` | **[INVESTIGADOR]** confirma con una decisión propia y pide E2 al custodio |
| 4. E2 | Importa E2 y contrasta la reproducción | `Importador.importar_e2`; `analisis.contrastar` | Se informa el estado de cada hipótesis con sus notas; compatible no es identificación |
| 5. Discriminabilidad | Calcula envolventes y la tabla; informa las combinaciones omitidas por plan incompleto | `analisis.envolventes`; `analisis.tabla` | — |
| 5. Experimento | Propone `exp-01` (intervención, seis criterios justificados, costo del menú, revisión ética "mundo sintético, sin personas") y dos predicciones que citan envolventes | `proponer(LLM, …)` | **[INVESTIGADOR]** confirma el experimento |
| 5. Solicitud | Genera la solicitud y muestra el archivo, su sha256 y si los intervalos están separados | `mundo.generar_solicitud` | **[INVESTIGADOR] — irreversible.** Aprueba en la conversación; luego se registra su `decision` de clase `intervencion` (si los intervalos se solapan, debe reconocer la "discriminación no prevista") y el investigador entrega el archivo al custodio |
| 6. E4 | Importa E4 y contrasta | `Importador.importar_e4`; `mundo.contrastar_e4` | **[INVESTIGADOR]** recibe E4 del custodio y entrega los archivos |
| 7. Revisión | Informa el contraste; puede proponer un comentario (`afirmacion` con citas) | `proponer(LLM, …)` | **[INVESTIGADOR]** decide disposiciones y versiones nuevas; confirma o no el comentario |
| 7. Informe | Registra el informe en la revisión final | `informe.registrar` | — |

## 6. Cuándo participa el investigador

1. Confirmar todo lo que Claude formula y queda `pendiente` (fenómenos, ficha, hipótesis, supuestos, modelos, experimento, comentario).
2. Pedir y entregar cada archivo del custodio (E1, E2, E4) y las respuestas "no disponible".
3. Confirmar la necesidad de información antes de E2.
4. Aprobar la solicitud: es la única decisión irreversible del recorrido.
5. Decidir disposiciones de hipótesis y versiones nuevas de modelos después del contraste. El motor no cambia disposiciones.
6. Ante cualquier diagnóstico que Claude no pueda resolver corrigiendo su propio contenido.

## 7. Diagnósticos y quién actúa

| Código | Significado | Quién actúa |
| --- | --- | --- |
| `ESQUEMA`, `C1`…`C15`, `SPEC001-*` | Lote mal formado o que viola un contrato del registro | Claude corrige y propone de nuevo |
| `SPEC002-NO-FINITO`, `SPEC002-CONTEO` (aviso) | Salida no finita; conteos no enteros | Claude revisa el modelo; el aviso se declara |
| `SPEC003-*` (`COLA`, `DELTA`, `PAREADO`, `PLAN`, `ORIGEN`, `MOTOR`…) | La corrida no se registra | El escenario queda sin evaluar; Claude corrige modelo o plan con versión nueva; `SPEC003-MOTOR` detiene todo |
| `SPEC006-PLAN`, `SPEC006-INCOMPLETO`, `SPEC006-ENVOLVENTE`, `SPEC006-CANAL` | Plan inválido, lote incompleto, envolvente no verificada, canal indebido | Claude corrige el plan (versión nueva con justificación) |
| `SPEC005-ENTREGA`, `SPEC005-COHERENCIA` | Entrega rechazada | El investigador consulta al custodio; nadie corrige datos |
| `SPEC005-ORDEN` | Falta una precondición | Completar lo que falta (puede requerir al investigador) |
| `SPEC005-SOLICITUD`, `SPEC005-APROBACION`, `SPEC005-PRESUPUESTO` | Solicitud fuera de contrato, aprobación indebida, segundo experimento | Claude corrige experimento o predicciones; el presupuesto no se recupera |
| `SPEC007-CITA`, `SPEC007-FRASE`, `SPEC007-CANAL` | Informe con citas inválidas o expresiones prohibidas | Claude corrige el comentario; las plantillas no se editan a mano |

## 8. Lo que Claude no hace

- Registrar acciones con el canal `persona` sin instrucción explícita del investigador.
- Editar artefactos del almacén, entregas o el archivo de solicitud.
- Correr escenarios fuera de un plan registrado, o cambiar el plan para acercar resultados a algo esperado.
- Pedir E1 o E2 antes de sus precondiciones, o el experimento antes de la aprobación.
- Cambiar intervalos después de generar la solicitud.
- Inspeccionar, ejecutar o reproducir el generador del custodio.

## 9. Cierre de cada sesión

Comprobar que el expediente abre (cadena íntegra), versionar `expedientes/caf-411eee5c4607/` en la rama de la investigación y dejar en el mensaje del commit la revisión alcanzada y la siguiente parada pendiente.
