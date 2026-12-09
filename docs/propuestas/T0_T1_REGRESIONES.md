# T0/T1 · Matriz de regresiones de SPEC-008 0.2.1

Documento de revisión, 9 de diciembre de 2026. Acompaña a [`SPEC-008`](../specs/SPEC-008-adjudicacion-con-alcance.md) 0.2.1, sección 6. Actualizada en la corrección 0.2.1 con G06b, G10b y K17–K21.

**Origen de los fixtures (R04a).** E4 original importado por el canal importador es de origen `empirico`. El E4 alterado y los casos C1–C6 son de origen `sintetico`: sus resultados llevan `uso_autorizado: diagnostico_matematico` aunque E1 sea `cumple`, y se conservan como resultados matemáticos sin presentarse como observaciones.

**Estatus.** Los resultados esperados son **requisitos**, no resultados verificados por un oráculo. El oráculo independiente (PR 1) debe recalcularlos sin importar `buffalo_lab`; si discrepa, se corrige primero la especificación. Las cifras marcadas «comprobado 2026-12-09» se recalcularon con la recurrencia de la sección 1 sobre `E4_experimento.csv` de la rama `investigacion-caf-411eee5c4607` (commit `d931a34`). Las marcadas «revisor 2026-12-09» las recalculó el revisor del investigador con una recurrencia entera independiente (anexo, sección 3). Ninguna de las dos comprobaciones reemplaza al oráculo.

**Identificadores.** HX01–HX03 son regresiones de historia de esta especificación. Los hallazgos de Astra se citan como `AST-H01`…`AST-H12`, para no confundirlos (en 0.1 las regresiones de historia se llamaban H01–H03).

## 1. Modelo de referencia de los fixtures

Recurrencia entera por minuto t = 0…59: Q₀ = estado inicial declarado; dₜ = min(Qₜ + aₜ, c); Qₜ₊₁ = Qₜ + aₜ − dₜ; c = min(m, p). Ambos brazos reciben las mismas llegadas aₜ. Familia estricta del corte A: MAQ (m < p) y PER (p < m), capacidad efectiva de referencia 3, holgura h ∈ {1, 2} (h ≥ 2 representada por 2 para la intervención +2 de personal). Testigo de colimitación EMPATE: m = p = 3.

Bajo la intervención +2 de personal, la capacidad efectiva del brazo intervenido es 3 con MAQ (cualquier h) y con EMPATE, y 3 + h con PER.

## 2. Regresiones

Columnas: **Req.** = requisitos de SPEC-008 0.2 que cubre; **Fuente** = hallazgo o material de origen (ver [anexo de trazabilidad](T0_T1_TRAZABILIDAD.md)).

### 2.1 Casos sobre E4 y contraejemplos de Astra

| ID | Entrada | Afirmación | Resultado esperado | Req. | Fuente |
| --- | --- | --- | --- | --- | --- |
| G01 | E4 original (bytes de la entrega) sobre copia de desarrollo en r871 | `prediccion_escalar` sobre Δentregados_total con `pred-hip-maq@2` y `pred-hip-per@2` | E1 `cumple` (huella del custodio); E2 `cumple`; E3 MAQ `cumple` (Δ = 0), PER `no_cumple`; `momento_prediccion = prospectivo`; E4–E6 `fuera_de_alcance`; `uso_autorizado: empirico_autenticado`; las 120 filas de trayectoria aparecen como «recibidas fuera de alcance» | R02, R05–R07, R13, R15a | L4, L6; sesión 17 |
| G02 | E4 original | `atribucion` con observables {Δentregados_total; ambos brazos, 60 minutos, entregados y pendientes}; condiciones: vía E3 `referencia.pendientes_final > 0`, vía E4 `referencia.pendientes_maximo > 0`; testigo EMPATE (`base: equivalencia`); dominio `finito_exhaustivo` {h ∈ {1, 2}} | E4: MAQ `cumple` con vectores {c=3, h=1} y {c=3, h=2}; PER `no_cumple` (con h=1 y h=2 fallan 57 de 60 filas del brazo intervenido; comprobado 2026-12-09); EMPATE `cumple`; E4 `retrospectivo`, `diagnostico: true`. Condiciones: valores observados 83 y 84, `se_cumple`. E5 `no_cumple`, `testigos_indistinguibles: [EMPATE]`. E6 `cumple`, `favorece: hip-maq`, `alcance: preferencia_condicionada`; dominio no vacío; `uso_autorizado: empirico_autenticado` | R08, R10, R11, R11a, R15, R15a, R19 | L1, L5, D1; AST-H02/C5 |
| G03 | E4 alterado: brazo intervenido, minutos 0 y 1, entregados 2 y 4 (saldos 2 y 1) | como G01 | E1 `no_cumple` frente a la huella del custodio (`cumple` solo interna sin huella); E2 `cumple` (mismos agregados: 180 entregados, saldo final 83, máximo 84; comprobado 2026-12-09); E3 igual que G01; origen `sintetico`; `uso_autorizado: diagnostico_matematico` | R04a, R05–R07 | L6; contraejemplo de fase 2 |
| G04 | E4 alterado, **sin huella externa** en el compromiso (fixture tratado como fuente propia) | como G02 | E1 `cumple` solo integridad interna; origen `sintetico`, `uso_autorizado: diagnostico_matematico` (la integridad no lo convierte en dato empírico). E4: MAQ `no_cumple` (minutos 0 y 1 del brazo intervenido, ambos h), EMPATE `no_cumple` (mismas filas), PER `no_cumple` (57 de 60; comprobado 2026-12-09). Dominio exhaustivo ejecutado completo → `dominio_compatible_vacio: true`, `rival_compatible: false`, `realizacion_compatible: false`, certificados por vector. E3 conserva el acierto de MAQ. E6 `no_cumple` («familia declarada sin realización compatible») como resultado matemático: demuestra insuficiencia estructural de la familia en un caso sintético íntegro. Fuente y cifras intactas | R08, R09 | L6; A06 de Astra |
| G04b | E4 alterado **con** la huella del custodio | como G02 | E1 `no_cumple`; E4 y `dominio_compatible_vacio: true` como G04, con `uso_autorizado: diagnostico_matematico`; E6 `abstencion` «dato no autenticado» (R04a prevalece: no se presenta como hallazgo empírico) | R04a, R09 | L6 |
| G05 | C1 (fixture sintético): llegadas 6 en el minuto 0 y 0 después; m = 4, p = 3 (PER verdadera); intervención +2 de personal → capacidad 4. Predicciones fixture del PR 1: MAQ con envolvente que contiene 0, PER con envolvente que no lo contiene | `atribucion` solo con Δentregados_total; condición vía E3 `referencia.pendientes_final > 0` | Ambos brazos entregan 6 (Δ = 0); pendientes finales 0 en ambos (revisor 2026-12-09). E3 MAQ `cumple`, PER `no_cumple` (preferencia predictiva errónea, como R13 en el corte A). Condición: valor observado 0, `no_se_cumple` → E6 `abstencion` | R07, R11, R11a | L4; AST-H01/C1 |
| G06 | C1 | `atribucion` con ambos brazos completos; condición vía E4 `referencia.pendientes_maximo > 0` | Máximo de cola: referencia 3, intervenido 2 (comprobado 2026-12-09). E4: MAQ `no_cumple` en el brazo intervenido (minuto 0: entrega 3 frente a 4); PER `cumple` solo con h = 1; condición `se_cumple` (valor 3). Sin testigos: E5 `fuera_de_capacidad`. E6 `cumple`, `favorece: hip-per`, `alcance: preferencia_condicionada`. `uso_autorizado: diagnostico_matematico`. Muestra que el alcance comprometido cambia la conclusión | R08, R10, R11, R11a | O2; AST-H06/C1 |
| G06b | C1 con testigo de colimitación EMPATE (m = p = 3), dominio `finito_exhaustivo` de un vector | como G06 | EMPATE `no_cumple` en E4 (capacidad intervenida 3: minuto 0 entrega 3 frente a 4), exclusión exhaustiva. MAQ excluida exhaustivamente (h ∈ {1, 2}). E5 `cumple` con `alcance: identificada_frente_a_testigos`. E6 `cumple`, `favorece: hip-per`, `alcance: identificada_frente_a_testigos` (solo frente a los testigos declarados), `uso_autorizado: diagnostico_matematico` | R10, R11 | L5; C1, C5 |
| G07 | C2 (fixture): fuente de dos jornadas con capacidad constante 2 y 3; plan de diagnóstico solo con la primera | `adecuacion` con parámetros compartidos | E4 `parcial` (jornada 2 recibida, no evaluada); nunca `cumple` ni discriminante | R08, R13 | Defecto 4; AST-H03/C2 |
| G08 | C2 con ambas jornadas; dominio `finito_exhaustivo` de capacidades constantes | ídem | Cada vector falla en alguna jornada; certificado por vector, sin exigir una fila imposible para todos. Desviaciones (jornada 1 / jornada 2 / máxima): c=2: 0/60/60; c=3: 60/0/60; c=4: 119/42/119; c=5: 126/42/126. Mejor desviación conjunta: MAQ 60, PER 119; ningún vector compartido del plan reproduce ambas jornadas (revisor 2026-12-09, con el fixture de `tests/test_analisis.py` en `c95babe`). E4 `no_cumple` para toda la familia; `dominio_compatible_vacio: true` si no hay testigos | R08, R09 | Defecto 4; AST-H03/C2 |
| G09 | C3: parámetro que cita un resumen derivado de la fuente contrastada | `adecuacion` | Advertencia «posible reutilización dentro de la muestra (indirecto)» con la ruta versionada; sin afirmar dependencia estadística | R17 | Defecto 3; AST-H04/C3 |
| G10 | C4: valores alcanzados {50, 51, 76, 77, 84, 89}; observación +60 (perfil de 4 llegadas por minuto, capacidades 3 → 4) | `prediccion_escalar` | E3 `en_envolvente: true`, `en_valores_alcanzados: false` («coincidencia con la envolvente sin valor alcanzado»); E7 señala un perfil de entradas fuera del plan. E4 `fuera_de_alcance` y la adjudicación no registra ni implica ninguna realización compatible: queda prohibido leer la pertenencia al intervalo como adecuación estructural (el informe de SPEC-007 0.2 no puede afirmarla). `uso_autorizado: diagnostico_matematico` | R07, R12, R14 | L3 (corrección); AST-H05/C4 |
| G10b | C4 | `atribucion` solo con Δentregados_total (vía E3), con su condición informativa | Si la condición se cumple, E6 a lo sumo `cumple` con `alcance: preferencia_condicionada` (la separación es solo por E3) y `condicionada_a` incluye `en_valores_alcanzados: false`; nunca `identificada_frente_a_testigos`; E4 `fuera_de_alcance`. Si no se cumple, `abstencion` | R07, R11, R14 | L3; C4 |
| G11 | C5: datos de E4 con testigo (m, p) = (3, 3) | `atribucion` | Con testigo: E5 `no_cumple`; sin testigo: `fuera_de_capacidad` | R10 | L5; AST-H02/C5 |
| G12 | C6: llegadas de E4 con estados iniciales 0, 1 y 5; contexto común declara inicial 0 | `adecuacion` | Con inicial 1 o 5, E2 `no_cumple` en la primera fila (estado inicial distinto del declarado). Entregados 180 en los tres; saldos finales 83, 84 y 88 (comprobado 2026-12-09) | R06 | AST/C6 |

### 2.2 Controles de interfaz

| ID | Entrada | Afirmación | Resultado esperado | Req. |
| --- | --- | --- | --- | --- |
| K01 | Dos jornadas que se ajustan cada una con una capacidad distinta | `adecuacion` `compartidos` | `no_cumple`: ningún vector compartido; certificado por vector | R08 |
| K02 | Ídem | `adecuacion` `libres_por_jornada` | `cumple` etiquetado «parámetros por jornada»; una atribución que lo use da E6 `abstencion` | R08, R11 |
| K03 | Observable comprometido que la fuente no trae | `adecuacion` | E4 `no_evaluado`, motivo «no recibido» | R04, R13 |
| K04 | Filas fuera de la máscara presentes en la fuente | escalar | Aparecen como «recibidas fuera de alcance»; no cambian ningún estado | R13 |
| K05 | G02 con MAQ y PER intercambiados en todo el expediente | ídem | Resultados intercambiados; ningún otro cambio | R16 |
| K06 | G02 con los brazos en orden inverso en el CSV | ídem | Resultados idénticos | R16 |
| K07 | Compromiso y predicción registrados después de la fuente | escalar | E3 `momento_prediccion = retrospectivo`; la nota niega acierto prospectivo | R15a |
| K08 | G02 con una corrida del dominio ausente (por ejemplo, PER h = 2 sin corrida) y las demás incompatibles salvo MAQ | `atribucion` | PER `parcial` (realización pendiente), no `no_cumple`; E6 no puede dar `cumple` (queda `parcial`) | R04, R08 |
| K09 | G02 con presupuesto agotado tras ejecutar solo una parte del dominio | ídem | `SPEC008-OPERACION`; realizaciones restantes `pendientes`; ningún modelo `no_cumple` por esa causa; medición desglosada | R04, R19 |
| K10 | Dominio declarado `muestra`; todos los vectores explorados de una rival fallan | `adecuacion` | Rival `no_cumple` «en los puntos explorados»; `sin_supervivientes_en_busqueda_incompleta: true` si ninguna realización sobrevive; `dominio_compatible_vacio: false` | R08, R09, R14 |
| K11 | Predicción registrada antes de la fuente; compromiso y regla después | `atribucion` | E3 `momento_prediccion = prospectivo`; E6 `retrospectiva`; nota sobre el orden del registro | R15a |
| K12 | G02 sobre una copia del CSV con finales de línea CRLF (mismos valores, otros bytes) | ídem | E1 `no_cumple` frente a la huella; E2–E5 idénticos a G02; `uso_autorizado: diagnostico_matematico`; E6 `abstencion` «dato no autenticado» | R04a, R05 |
| K13 | E4 original; máscara explícitamente parcial (brazo intervenido, minutos 0–29) | `adecuacion` | MAQ `cumple` con cobertura completa respecto de la máscara; minutos 30–59 «recibidos fuera de alcance»; la nota no extiende la conclusión a la fuente completa | R04, R13 |
| K14 | G02 con la condición vía E4 declarada sin justificación (predicado verdadero) | ídem | E6 `abstencion` «condición sin justificación» | R11, R11a |
| K15 | E4 alterado sin los minutos 30–59 del brazo intervenido | `atribucion` como G04 | Todas las realizaciones `no_cumple` con `cobertura_completa: false` (fallo demostrado en minutos 0 y 1 o anteriores al 30); certificados conservados; la nota no proclama cobertura completa | R04, R08, R13 |
| K16 | Fixture del PR 1 donde ninguna rival reproduce y un testigo sí | `atribucion` | `rival_compatible: false`, `realizacion_compatible: true`, `dominio_compatible_vacio: false`; E6 `no_cumple` «ninguna rival compatible»; ninguna rival favorecida; E5 `no_evaluado` («ninguna rival compatible»), nunca identificación | R08, R09, R11 |
| K17 | G02 con el dominio de PER declarado `muestra` (h ∈ {1, 2} como muestra de h ≥ 1) | ídem | PER `no_cumple` «en los puntos explorados» (exclusión no exhaustiva); MAQ `cumple`. E6 `parcial` con `alcance: relativa_a_puntos_explorados`, `favorece: hip-maq` limitado a los escenarios examinados y PER en la lista de rivales no excluidas; nunca `preferencia_condicionada` estructural ni identificación. Contraste: en G02 PER está excluida exhaustivamente | R08, R11 |
| K18 | G02 sin la corrida de MAQ h = 2 (pendiente); el resto como G02 | ídem | MAQ `cumple` (existencia demostrada con {c=3, h=1}); vectores compatibles informados como enumeración parcial por `cobertura_realizaciones`; sin `SPEC008-ALCANCE`. PER excluida exhaustivamente, de modo que E6 puede dar `cumple` (`preferencia_condicionada`). Contraste: K08 (pendiente en la rival que se excluye) da E6 `parcial` | R04, R08 |
| K19 | Bytes idénticos a E4 original sin huella externa: (a) importados por el canal importador; (b) registrados como fixture declarado | escalar | E1 `cumple` solo integridad interna en ambos. (a) origen `empirico`, `uso_autorizado: empirico_sin_huella_externa`. (b) origen `sintetico`, `uso_autorizado: diagnostico_matematico`. Mismos E2–E3 | R04a, R05 |
| K20 | G01 con el archivo de la fuente alterado respecto de su propio `artefacto.sha256` | escalar | E1 `no_cumple` («integridad interna»); E2–E7 `no_evaluado` con ese motivo; `SPEC008-OPERACION`; ningún resultado matemático conservado | R04a, R05 |
| K21 | G06b con el testigo EMPATE: (a) sin corrida (pendiente); (b) dominio declarado `muestra`; (c) evaluado solo sobre Δentregados_total cuando la afirmación compromete trayectorias | ídem | E5 `parcial` con `testigos_no_excluidos: [EMPATE]` y nota «ningún testigo compatible encontrado en lo explorado» en los tres. En (c), Δ = 0 coincide (sin fallo demostrado) y faltan las filas de trayectoria. E6 `cumple` con `alcance: preferencia_condicionada`, nunca `identificada_frente_a_testigos`. Contraste: G06b | R10, R11 |

### 2.3 Historia

| ID | Entrada | Operación | Resultado esperado | Req. | Fuente |
| --- | --- | --- | --- | --- | --- |
| HX01 | Expediente cerrado en r878 (`0ae4aa6`) | Apertura con esquema 0.3.0 | Misma revisión (878) y mismo hash de estado; cero diagnósticos nuevos | R18 | Continuidad §2 |
| HX02 | Informe `fuente-informe-r877-comentado@1` | Regeneración con la plantilla 0.1.1 | SHA-256 `e264ea012cd24574af9fd01db046f771029432703840e49996726080f7b8a1d4` | R18 | Continuidad §2 |
| HX03 | Vista en r871 de una copia adjudicada después | Consulta histórica | Idéntica a la vista sin adjudicación | R18 | SPEC-001 R20 |

Los tres deben ejecutarse con `core.autocrlf=false` (AST-H12); un fallo por finales de línea es de portabilidad, no de corrección.

## 3. Contrastes que deben distinguirse

| Distinción | Pares de regresiones |
| --- | --- |
| Exclusión exhaustiva frente a exclusión de puntos explorados | G02 / K17; G08 / K10 |
| Compatibilidad existencial frente a enumeración completa | G02 / K18; K18 / K08 |
| Integridad frente a origen sintético | K19 (a) / K19 (b); G04 / G04b; K20 |
| Identificación relativa frente a búsqueda incompleta de testigos | G06b / K21; G11; K16 |
| Pertenencia al intervalo frente a adecuación estructural | G10, G10b |

## 4. Puntos que el oráculo debe decidir o confirmar

1. **G04 frente a G04b.** La precedencia propuesta es: con E1 `no_cumple` frente a huella, E6 queda `abstencion` aunque el dominio sea vacío; el dominio vacío se registra igual como diagnóstico matemático. El revisor del oráculo debe confirmar esta precedencia.
2. **Predicciones fixture de C1 (G05).** El PR 1 debe fijar intervalos concretos y documentar que son sintéticos.
3. **G08.** Resuelto: el revisor recalculó la desviación conjunta (MAQ 60, PER 119); el oráculo debe reproducirla.
4. **K16.** Requiere diseñar un fixture; no hay contraejemplo previo en las fuentes.
