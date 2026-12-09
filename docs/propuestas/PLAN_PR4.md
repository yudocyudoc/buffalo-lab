# Plan del PR 4 de T0/T1 · compromiso estructurado, E1–E3, cobertura, momentos y vocabulario

9 de diciembre de 2026. **Versión 2:** decisiones Q1–Q7 resueltas (sección 3). Partida: `propuesta-t0-t1` con el PR 3 (#13) fusionado. **Es solo un plan:** no se implementa hasta que el investigador lo autorice, y no se anticipan E4–E7. Referencias: SPEC-008 0.2.2 (R01–R07, R13, R14, R15a, R16), la secuencia de la propuesta (§6) y la matriz `docs/propuestas/T0_T1_REGRESIONES.md`.

## 1. Alcance

| Bloque | Requisitos | Contenido |
| --- | --- | --- |
| Compromiso (T0) | R01, R01a, R02, R03 | Validación estructural y referencial del artefacto JSON del compromiso. `SPEC008-COMPROMISO` se emite en el registro |
| Vocabulario | R04 | Los siete estados, su precedencia general y los fallos operativos (`SPEC008-OPERACION`) |
| Origen y uso | R04a | Origen derivado (`empirico`, `simulado`, `sintetico`) y `uso_autorizado` a partir del origen y de E1. Dependencia por integridad interna fallida |
| E1 | R05 | Integridad interna (`artefacto.sha256`) y huella externa declarada en el compromiso |
| E2 | R06 | Coherencia física por fuente y brazo, con certificados |
| E3 | R07, R14 | `en_envolvente` (intervalo cerrado) y `en_valores_alcanzados`, por predicción citada |
| Cobertura de filas | R13 | Filas esperadas, recibidas, evaluadas y recibidas fuera de alcance, en rangos compactos por brazo y jornada |
| Momentos | R15a | `momento_prediccion`, `momento_compromiso`, `momento_regla` y `diagnostico`, calculados del orden de revisiones |
| Registro | R03, C16–C18 | `adjudicar()` registra un elemento `adjudicacion` por el canal `motor/adjudicacion` (esquema 0.3.0 tal como está) |

**Fuera del PR 4:**
- E4, E5, E6 y E7 y sus campos estructurados (`dominio_compatible_vacio`, testigos indistinguibles, `condicionada_a`, predicados de aplicabilidad): PR 5 y PR 6.
- Los planes de diagnóstico (SPEC-006 0.4 d y e), la evaluación de testigos y la de condiciones informativas. El PR 4 solo valida su **estructura** dentro del compromiso.
- SPEC-005, SPEC-007, informes y O1 (G02).
- Cambios del esquema del expediente, de `registro.py`, `validacion.py`, `analisis.py`, `mundo.py` o `informe.py`.
- El expediente histórico y el oráculo.

## 2. Diseño

Un módulo nuevo, `buffalo_lab/adjudicacion.py`, sin nombres de mecanismos ni constantes del caso (R03, R16). Importa solo `registro`, `ejecutor.Almacen` y funciones puras ya existentes. No importa `mundo` (contiene código del caso) ni el oráculo.

**2.1 Compromiso (T0).**
- `validar_compromiso(vista, almacen, decision)` lee `contenido.artefacto` del almacén.
- Comprueba los ocho campos obligatorios de R01, que son menos que el umbral de 12. Por afirmación: `id` único, `tipo`, `observables` con máscara, `parametros`, `dominio` con alcance, `prediccion_refs` si es escalar y `condiciones_informativas` si es de atribución. Este PR solo comprueba su forma.
- Comprueba también testigos según R01a (forma, y que no sean modelos de rivales), `roles_datos` por fuente y `aplicabilidad`.
- Comprueba las referencias: que existan y sean del tipo esperado (hipótesis, modelos, fuentes, predicciones, ficha de problema), y que los observables existan en su fuente.
- Se instala como `contratos_extra` en el registro, igual que `contrato_spec006`. Un artefacto ilegible o ausente da `SPEC008-COMPROMISO`.

**2.2 Vocabulario y precedencia.**
- `resolver_estado(...)` aplica las filas (1) a (6) de R04: `fuera_de_capacidad`, `no_evaluado`, `abstencion`, `no_cumple`, `parcial`, `cumple`.
- Distingue propiedades existenciales de universales, y la excepción «no recibido» de R08. Esa excepción se deja preparada para E4, pero el PR 4 no la usa en ninguna evaluación.
- Los fallos operativos nunca producen `no_cumple`.

**2.3 E1, origen y uso.**
- E1 compara el SHA-256 de los bytes con `artefacto.sha256` y, si el compromiso declara una huella de terceros, también con ella.
- El origen se deriva de canal, procedencia, soporte y limitación `ficticio`, como en R04a.
- La tabla de `uso_autorizado` se aplica literalmente.
- Si falla la integridad interna: E1 `no_cumple`, E2–E7 `no_evaluado` con ese motivo, `SPEC008-OPERACION`, y no se conserva ningún resultado (K20).

**2.4 E2.**
- Una función pura nueva devuelve certificados del tipo (regla, brazo, jornada, minuto) en vez de lanzar excepciones.
- Reglas: conservación, no negatividad, entregas no mayores que lo disponible, estado inicial declarado en `contexto_comun`, agregados del recibo iguales a los del CSV (si hay recibo) y entradas idénticas entre brazos (si el contexto lo declara).
- No comprueba capacidad ni ninguna ley de modelo.
- Hay una prueba de equivalencia con `mundo.comprobar_coherencia` sobre E4 original: ambas lo declaran coherente. `mundo` no se modifica.

**2.5 E3.**
- El valor observado es el delta entre brazos (intervención menos referencia) de un agregado del vocabulario mínimo: `entregados_total`, `pendientes_final` o `pendientes_maximo`. Se calcula sobre las filas de la máscara.
- Por predicción citada se registran `en_envolvente` (intervalo cerrado) y `en_valores_alcanzados`.
- El estado es `cumple` si el valor está en la envolvente y `no_cumple` si no; la exclusión vale solo dentro del dominio del plan.
- La nota distingue «coincidencia con la envolvente sin valor alcanzado» (G10) y prohíbe leer la pertenencia al intervalo como adecuación estructural.
- Si faltan filas de la máscara, el estado es `parcial` o `no_evaluado`, según la cobertura.

**2.6 Cobertura de filas (R13).**
- Cuatro listas por afirmación y observable, en rangos compactos `{brazo, jornada, minutos: [[a, b], …]}`: esperadas (la máscara), recibidas, evaluadas y recibidas fuera de alcance.
- Una jornada o fila recibida y no evaluada aparece explícitamente.
- Se guardan en `cobertura_filas`, que el esquema 0.3.0 deja como objeto libre; no hace falta cambiar el esquema.

**2.7 Momentos (R15a).**
- `prospectivo` si el elemento se registró en una revisión anterior a la del registro de la fuente contrastada; `retrospectivo` en otro caso.
- La nota de toda evaluación prospectiva dice que el orden del registro no acredita desconocimiento previo ni una fecha externa.

**2.8 Registro.**
- `adjudicar(registro, compromiso_ref, afirmacion_id)` calcula y registra un elemento `adjudicacion` con el actor `motor/adjudicacion`.
- C16–C18 del PR 2 siguen garantizando el canal, la aditividad y que el compromiso esté confirmado.
- El esquema exige E1–E7: las no exigidas por la afirmación se registran como `fuera_de_alcance` (R02).

## 3. Decisiones (resueltas el 9 de diciembre de 2026)

Dictamen de GPT sobre el HEAD `0d9f0fd` de este documento, adjuntado por el investigador: la dirección queda aprobada con las decisiones y precisiones siguientes. La implementación sigue sujeta a autorización expresa del investigador. Se hará sobre `propuesta-t0-t1`, con el PR 3 ya fusionado, y en un PR separado de este documental.

| # | Decisión | Precisión que se incorpora |
| --- | --- | --- |
| Q1 | **Aprobada:** JSON Schema versionado (`schema/compromiso-0.1.schema.json`) más validación referencial. Siguen los ocho campos obligatorios | La validación debe ejercerse en el recorrido efectivo de registro y de adjudicación. Las pruebas usan el registro con los contratos instalados de la misma forma que el producto, no solo pruebas que instalan el contrato a mano. `adjudicar()` vuelve a validar el compromiso que cita |
| Q2 | **Aprobada:** columnas `jornada`, `minuto` y `brazo`, nombres de brazo y significado físico declarados en `contexto_comun`, y máscara explícita | Se distinguen las filas **usadas para calcular agregados** (E3) de las filas **evaluadas como adecuación de trayectorias** (E4, PR 5). La cobertura registra las dos categorías por separado. Las filas fuera del alcance de una afirmación no alteran su contraste |
| Q3 | **Aprobada:** con una envolvente histórica sin valores alcanzados, E3 se decide por la envolvente, se omite `en_valores_alcanzados` y la nota declara el desconocimiento | La ausencia nunca se convierte en `false`. Nada histórico se modifica ni se recalcula |
| Q4 | **Aprobada con precisión:** el momento del compromiso sirve como `momento_regla` cuando el compromiso fija efectivamente la regla de aceptación (`regla_aceptacion`) | Se distingue esa regla de la versión del código que la ejecuta, y la nota registra la versión del código. No se atribuye antigüedad retrospectiva al software. Se conserva K11 |
| Q5 | **Aprobada:** solo se registran adjudicaciones de `prediccion_escalar`. Las de adecuación y atribución se rechazan con `SPEC008-OPERACION` hasta implementar las evaluaciones exigidas | K03, K11 y K13 prueban componentes aislados. K20 conserva la precedencia de la integridad interna: E2–E7 `no_evaluado` y ningún resultado matemático conservado |
| Q6 | **Aprobada con corrección de procedencia** | Ver 3.1 |
| Q7 | **Aprobada:** E2 como función pura independiente de `mundo`. Se acepta la duplicación matemática mínima | La equivalencia con `mundo.comprobar_coherencia` sobre E4 original es un control, no una demostración general |

### 3.1 Procedencia de G01 (corrección de Q6)

En `0ae4aa6` y en la base vigente, `mundo._fuente()` registra las fuentes del importador con `procedencia.tipo = declarado`, mientras que R04a exige `importado` para clasificarlas como `empirico`. Las cifras importadas no resuelven esta discrepancia. Se separan dos pruebas:

- **G01 normativo.** Los bytes históricos exactos de E4, extraídos de `0ae4aa6`, se registran en un expediente de prueba nuevo con procedencia conforme a R04a: canal importador, `procedencia.tipo = importado`, soporte EVIDENCED y referencias válidas. Esperado: `empirico_autenticado`. No se presenta como reproducción íntegra de los metadatos históricos.
- **Control de procedencia histórica.** Las fuentes con sus metadatos originales de `0ae4aa6` se clasifican literalmente según el contrato, sin modificarlas y sin excepciones por identificador. Con `procedencia.tipo = declarado` el resultado es `sintetico` y, por tanto, `diagnostico_matematico`. La prueba documenta esa diferencia con G01 normativo.
- **Huella externa.** Viene de una referencia del custodio fijada con independencia del fixture: una constante de las pruebas que transcribe la huella declarada por el custodio en el material histórico, con su procedencia. Nunca se calcula a partir de los mismos bytes examinados para después atribuirla a un tercero. Comprobado: la huella existe en `0ae4aa6`, en `expedientes/caf-411eee5c4607/sesiones/sesion_17_e4.py`, líneas 4–6 («SHA-256 declarados por el custodio»): `E4_experimento.csv 0db418ae9ca036bd739256103c1c2846ba9974ba2cd69712d14b4f38aa8e85d4` y `E4_resultado.json 42614c7c…73bc14`. La constante de las pruebas cita ese archivo y esa revisión; antes de usarla, la prueba la contrasta con el texto extraído de `0ae4aa6`, no con los bytes de E4. Si una huella exigida no estuviera en el material histórico, se informaría como bloqueo en lugar de sustituirla.
- Se conservan las variantes de origen empírico y sintético de K12 y K19.
- El oráculo no se importa y sus archivos no se modifican.

### 3.2 Precisiones adicionales

1. **E3 por predicción.** Los resultados individuales de cada predicción citada van en el artefacto de detalle de la adjudicación (`artefacto` con hash): referencia, estado, intervalo, valores alcanzados si existen y momentos. Los campos de resumen de la evaluación (`en_envolvente`, `en_valores_alcanzados`, `momentos`) se mantienen como resumen auxiliar, conforme al oráculo. No se introducen campos incompatibles con el esquema 0.3.0.
2. **Controles de A08 y A09.** Se incorporan los controles ya existentes que correspondan a E1–E3 y a la derivación del origen: contexto común, estados iniciales, perfil declarado (entradas idénticas entre brazos), origen transitivo por el cierre de dependencias y limitación `ficticio` heredada.
3. **Tres clases de falta.** Se distinguen la ausencia de datos (filas o fuentes no recibidas, que dan `no_evaluado` o `parcial`), los datos mal formados (que dan `SPEC008-OPERACION`) y las violaciones físicas demostradas (que dan `no_cumple` con certificado). Un fallo operativo nunca es evidencia científica negativa.

**Límites:** no se amplía T1, no se anticipan E4–E7, no se modifica el expediente histórico, no se regenera el oráculo y no se introducen motores nuevos.

## 4. Pruebas

Las pruebas son del nivel E1–E3. Las partes de E4–E7 de estos casos quedan para los PR 5 y 6.

| Prueba | Esperado en el PR 4 | Pendiente para después |
| --- | --- | --- |
| G01 normativo (3.1) | E1 `cumple` con la huella del custodio; E2 `cumple`; E3 MAQ `cumple` (Δ = 0) y PER `no_cumple`; `momento_prediccion = prospectivo`; E4–E6 `fuera_de_alcance`; `empirico_autenticado`; 120 filas «recibidas fuera de alcance» | E7 (PR 6) |
| G01 procedencia histórica (3.1) | Metadatos originales: origen `sintetico` por `procedencia.tipo = declarado`; `diagnostico_matematico`; la diferencia con G01 normativo queda documentada | — |
| G03 | E1 `no_cumple` frente a la huella; E2 `cumple` (180, 83, 84); E3 como G01; origen `sintetico`; `diagnostico_matematico` | — |
| G10 | E3 `en_envolvente: true`, `en_valores_alcanzados: false`, con la nota; E4 `fuera_de_alcance`; `diagnostico_matematico` | E7 «perfil fuera del plan» (PR 6) |
| K03-cob | Observable no recibido: la cobertura da «no recibido», sin filas evaluadas | E4 `no_evaluado` (PR 5) |
| K04 | Filas fuera de la máscara aparecen como «recibidas fuera de alcance» y no cambian ningún estado | — |
| K07 | E3 `momento_prediccion = retrospectivo`; la nota niega un acierto prospectivo | — |
| K11-mom | E3 `prospectivo`; `momento_compromiso` y `momento_regla` `retrospectivo` | E6 `retrospectiva` (PR 6) |
| K12 (a, b) | E1 `no_cumple` frente a la huella (CRLF); E2–E3 iguales a las de los bytes originales; `diagnostico_matematico`; nunca `empirico_autenticado` | E6 `abstencion` (PR 6) |
| K13-cob | Máscara parcial (brazo intervenido, minutos 0–29): cobertura completa respecto de la máscara; minutos 30–59 «recibidos fuera de alcance» | E4 `cumple` (PR 5) |
| K19 (a, b) | E1 `cumple`, solo integridad interna; (a) `empirico_sin_huella_externa`, (b) `diagnostico_matematico`; mismos E2–E3 | — |
| K20 | E1 `no_cumple` (interna); E2–E7 `no_evaluado`; `SPEC008-OPERACION`; ningún resultado conservado | — |
| T0 | Compromiso con un campo obligatorio ausente, una referencia inexistente, un testigo que es modelo de una rival, o una afirmación escalar sin `prediccion_refs` | `SPEC008-COMPROMISO` en todos |
| R16 | Intercambiar etiquetas de hipótesis, orden de brazos y orden de modelos en el compromiso | E1–E3 intercambiados de forma correspondiente |
| R03 | El módulo no contiene nombres de mecanismos ni ids del caso (prueba estática) | — |
| A08/A09 | Contexto común, estados iniciales, perfil declarado, origen transitivo y `ficticio` heredado (3.2) | — |
| Faltas | Ausencia de datos frente a datos mal formados frente a violación física, cada una con su salida (3.2) | — |
| Q3 | Envolvente histórica sin valores alcanzados: `en_valores_alcanzados` omitido, nunca `false` | — |

**Mutaciones previstas:**
- E1 sin huella externa;
- origen derivado sin la limitación `ficticio`;
- `empirico_autenticado` sin huella;
- E3 con intervalo abierto;
- E3 que trata la pertenencia al intervalo como valor alcanzado;
- cobertura que oculta lo recibido fuera de alcance;
- momento calculado con `<=` en lugar de `<`;
- `momento_regla` tomado de la versión del código;
- ausencia de valores alcanzados tratada como `false`;
- huella externa calculada con los bytes examinados;
- dato mal formado tratado como violación física;
- validación del compromiso solo con el contrato instalado a mano;
- precedencia con `parcial` antes de `no_cumple`;
- falta de integridad interna que conserva resultados;
- compromiso sin comprobación referencial.

**Condiciones de aceptación:**
- La batería completa con PySD 3.15.0 en verde.
- HX01–HX03 pasan.
- El validador sigue en 73 OK.
- El oráculo r3 se reproduce byte a byte.
- El producto no importa el oráculo.
- El diff no toca nada de lo declarado fuera de alcance.
- Ninguna evaluación de E4–E7 se calcula.

## 5. Documentación

- SPEC-008 no cambia, salvo que Q1–Q7 lo exijan. En ese caso, la nota irá como 0.2.3 documental, solo con lo decidido.
- Trazabilidad: nota del PR 4.
- Matriz de regresiones: columna «PR 4 cubre» con las partes E1–E3.
