# T0/T1 · Matriz de regresiones de SPEC-008 0.2.3

Documento de revisión, 9 de diciembre de 2026. Acompaña a [`SPEC-008`](../specs/SPEC-008-adjudicacion-con-alcance.md) 0.2.2, sección 6. Actualizada en la corrección 0.2.1 con G06b, G10b y K17–K21, en la 0.2.2 con las decisiones ratificadas sobre el oráculo (K06, K12_empirico, K15, controles A01–A23) y en la 0.2.3 con K22–K33 (auditoría AST-PR6, sección 2.7).

**Origen de los fixtures (R04a).** E4 original importado por el canal importador es de origen `empirico`. El E4 alterado y los casos C1–C6 son de origen `sintetico`: sus resultados llevan `uso_autorizado: diagnostico_matematico` aunque E1 sea `cumple`, y se conservan como resultados matemáticos sin presentarse como observaciones.

**Estatus (0.2.2).** Los resultados esperados de G01–G12, G04b, G06b, G10b y K01–K21 los ejecuta el oráculo independiente de [`oraculo/spec008_t0_t1/`](../../oraculo/spec008_t0_t1/) (revisión r3: 76 entradas, 56 pruebas, manifiesto SHA-256), sin importar `buffalo_lab`. Las cifras marcadas «comprobado 2026-12-09» y «revisor 2026-12-09» coinciden con el oráculo y con un recálculo independiente del revisor del oráculo (anexo, sección 8). Los resultados del oráculo son una referencia para comparar el código futuro, no una prueba de su conformidad. HX01–HX03 y las mutaciones del código de producción siguen pendientes.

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
| K03 | Observable comprometido que la fuente no trae | `adecuacion` | E4 `no_evaluado`, motivo «no recibido»; `sin_supervivientes_en_busqueda_incompleta: false` (0.2.2) | R04, R08, R13 |
| K04 | Filas fuera de la máscara presentes en la fuente | escalar | Aparecen como «recibidas fuera de alcance»; no cambian ningún estado | R13 |
| K05 | G02 con MAQ y PER intercambiados en todo el expediente | ídem | Resultados intercambiados; ningún otro cambio | R16 |
| K06 | G02 con los brazos en orden inverso en el CSV (reserialización: origen `sintetico`, sin huella externa) | ídem | E2–E5 idénticos en sus cálculos a G02; E1 y E6 según R04a (0.2.2: E1 `cumple` solo integridad interna, `uso_autorizado: diagnostico_matematico`, E6 `cumple` a favor de `hip-maq` con `preferencia_condicionada`). Variante con la huella del custodio: E1 `no_cumple`, E6 `abstencion`. Una permutación no es una certificación externa | R16, R04a |
| K07 | Compromiso y predicción registrados después de la fuente | escalar | E3 `momento_prediccion = retrospectivo`; la nota niega acierto prospectivo | R15a |
| K08 | G02 con una corrida del dominio ausente (por ejemplo, PER h = 2 sin corrida) y las demás incompatibles salvo MAQ | `atribucion` | PER `parcial` (realización pendiente), no `no_cumple`; E6 no puede dar `cumple` (queda `parcial`) | R04, R08 |
| K09 | G02 con presupuesto agotado tras ejecutar solo una parte del dominio | ídem | `SPEC008-OPERACION`; realizaciones restantes `pendientes`; ningún modelo `no_cumple` por esa causa; medición desglosada | R04, R19 |
| K10 | Dominio declarado `muestra`; todos los vectores explorados de una rival fallan | `adecuacion` | Rival `no_cumple` «en los puntos explorados»; `sin_supervivientes_en_busqueda_incompleta: true` si ninguna realización sobrevive; `dominio_compatible_vacio: false` | R08, R09, R14 |
| K11 | Predicción registrada antes de la fuente; compromiso y regla después | `atribucion` | E3 `momento_prediccion = prospectivo`; E6 `retrospectiva`; nota sobre el orden del registro | R15a |
| K12 | G02 sobre una copia del CSV con finales de línea CRLF (mismos valores, otros bytes): (a) fixture declarado, origen `sintetico`; (b) `K12_empirico`: los mismos bytes recibidos por el canal importador, origen `empirico` (fila 3 de la tabla de uso de R04a) | ídem | En ambas: E1 `no_cumple` frente a la huella; E2–E5 idénticos a G02; `uso_autorizado: diagnostico_matematico`; E6 `abstencion` «dato no autenticado». En (b) nunca `empirico_autenticado` | R04a, R05 |
| K13 | E4 original; máscara explícitamente parcial (brazo intervenido, minutos 0–29) | `adecuacion` | MAQ `cumple` con cobertura completa respecto de la máscara; minutos 30–59 «recibidos fuera de alcance»; la nota no extiende la conclusión a la fuente completa | R04, R13 |
| K14 | G02 con la condición vía E4 declarada sin justificación (predicado verdadero) | ídem | E6 `abstencion` «condición sin justificación» | R11, R11a |
| K15 | E4 alterado sin los minutos 30–59 del brazo intervenido | `atribucion` como G04 | Todas las realizaciones `no_cumple` con `cobertura_completa: false` (fallo demostrado en minutos 0 y 1 o anteriores al 30); certificados conservados; la nota no proclama cobertura completa. `dominio_compatible_vacio: true`; E3 `no_evaluado` (falta el total del brazo intervenido); E6 `no_cumple` «familia declarada sin realización compatible» (precedencia en E6, 0.2.2) | R04, R04a, R08, R09, R13 |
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

### 2.4 Controles adversariales del oráculo (0.2.2)

Entradas adicionales del oráculo que fijan las precedencias ratificadas en 0.2.2 y reglas que las regresiones G/K no ejercitan. Todas son sintéticas o metadatos de prueba; ninguna es una observación histórica. Detalle y aserciones en [`oraculo/spec008_t0_t1/`](../../oraculo/spec008_t0_t1/) (`pruebas.py`).

| Entrada | Qué fija | Resultado esperado | Req. |
| --- | --- | --- | --- |
| A01, A13_indeterminado, A23 | Filas insuficientes o vectores sin certificado no son exclusión | E4 `parcial`; ni dominio vacío ni `sin_supervivientes_en_busqueda_incompleta` | R08, R09 |
| A13_pendiente | Búsqueda incompleta con todo lo ejecutado certificado | `sin_supervivientes_en_busqueda_incompleta: true`; dominio no vacío | R09 |
| A22 | Todas las realizaciones pendientes | Sin dominio vacío ni indicador de búsqueda sin supervivientes; E6 `parcial` | R04, R09 |
| A02 | Corrida fallida de una rival | Rival `parcial`; E6 `parcial` con `relativa_a_puntos_explorados`; `SPEC008-OPERACION` | R04, R11 |
| A03, A04 | E2 `no_cumple` (y huella fallida en A04) con dominio vacío | E6 `abstencion`; vacío conservado como diagnóstico | R04a, R09 |
| A12_ausente, A12_falsa | Dominio vacío con condición ausente o incumplida | E6 `no_cumple` «familia declarada sin realización compatible» | R04a, R09, R11 |
| A06, A19 | Testigo fallido o pendiente; en A19 otro testigo compatible | A06: E5 `parcial`; A19: E5 `no_cumple`. E6 `preferencia_condicionada`, nunca identificación | R10, R11 |
| A07 | Un observable ausente; otro excluye una rival | La rival certificada `no_cumple`; las demás `no_evaluado` («no recibido»); dominio no vacío | R04, R08 |
| A08, A08_contexto_libre, A08_perfil_incorrecto | Entradas distintas entre brazos; perfil declarado distinto del recibido | E2 `no_cumple` y E6 `abstencion` cuando el contexto declara igualdad o el perfil no coincide; E2 `cumple` sin esa declaración | R06 |
| A15_recibo, A16_negatividad | Recibo discrepante; entrega negativa con balance conservado | E2 `no_cumple` por esa regla; E6 `abstencion` | R06, R04a |
| A09 (5 variantes) | Origen: canal, soporte, `ficticio` directo o heredado, simulación heredada | Origen `sintetico` (o `simulado`); `uso_autorizado: diagnostico_matematico` | R04a |
| A10_E3, A10_E4 | Predicción, compromiso y regla anteriores a la fuente | E6 `prospectiva` por la vía E3; `retrospectiva` si usa E4 | R15a |
| A11 | Premisa declarada refutada (inyectada) | E6 `abstencion`. Prueba la propagación de R11.4, no la derivación de la refutación desde E2 o E7 | R11 |
| A05, A20 | Ambas predicciones en su envolvente; una sola predicción | E6 `abstencion` (sin separación predictiva) | R11 |
| A17_dos_rivales | Dos rivales compatibles | E6 `abstencion`; ninguna favorecida | R11 |
| A18_conflicto_vias | E3 favorece una rival y E4 otra | E6 `abstencion` | R11 |
| A21_tolerancia | Tolerancia 1 declarada | MAQ compatible en C1 (frente a `no_cumple` con tolerancia 0 en G06) | R01, R08 |

### 2.5 Cobertura del PR 4 (E1–E3)

El PR 4 implementa el compromiso estructurado, E1–E3, la cobertura de filas, los momentos y el vocabulario. Solo adjudica afirmaciones `prediccion_escalar` (Q5); las partes E4–E7 de cada caso quedan para los PR 5 y 6. Pruebas en `tests/test_adjudicacion.py`, sobre copias del expediente cerrado (`0ae4aa6`) con los contratos instalados como en el producto.

| ID | Prueba | PR 4 cubre | Pendiente |
| --- | --- | --- | --- |
| G01 normativo | `test_G01_normativo` | E1 `cumple` con la huella del custodio; E2 `cumple`; E3 `cumple` (MAQ dentro, PER fuera; Δ = 0); `en_valores_alcanzados` omitido (Q3); momentos (predicción prospectiva, compromiso y regla retrospectivos); E4–E7 `fuera_de_alcance`; `empirico_autenticado`; 120 filas recibidas fuera de alcance | E7 (PR 6) |
| G01 procedencia histórica | `test_G01_procedencia_historica` | Fuentes originales con procedencia `declarado`: origen `sintetico`, `diagnostico_matematico` | — |
| G03 | `test_G03_alterado` | Bytes iguales a los del fixture del oráculo (SHA-256 comprobado); E1 `no_cumple` frente a la huella; E2 `cumple`; E3 como G01; `sintetico`, `diagnostico_matematico` | — |
| G10 | `test_G10_envolvente_sin_valor_alcanzado` | Fixture C4 (SHA-256 del oráculo) con envolventes fabricadas: E3 `cumple`, `en_envolvente: true`, `en_valores_alcanzados: false`, nota de coincidencia sin valor alcanzado; E4 `fuera_de_alcance`; `diagnostico_matematico` | E7 «perfil fuera del plan» (PR 6) |
| K03 | `test_K03_cobertura_observable_no_recibido` | Componente de cobertura: observable no recibido, sin filas evaluadas | E4 `no_evaluado` (PR 5) |
| K04 | `test_K04_filas_fuera_de_la_mascara`, `test_K04_contexto_fijo` | Una jornada extra fuera de la máscara aparece en `recibidas_fuera_de_mascara` y E3 no cambia. E2 tiene el alcance de la fuente: con el contexto declarado no cambia; con contexto fijo examina la jornada sin contexto y queda `parcial` sin violación (D4) o `no_cumple` con un certificado | — |
| H1 | `test_H1_*`, `test_G01_normativo`, `test_G10_*`, `test_K07_retrospectivo` | Experimento, unidad y periodo de la cifra frente a la observación (control de 30 minutos con el mismo delta); sellado conforme a SPEC-005 R11, anterior sin sellado acreditado o comparación diagnóstica | — |
| H1b | `test_H1b_correspondencia_de_la_solicitud_y_del_acuse` | Solicitud que no deriva de las predicciones, solicitud con otra métrica, acuse que no llegó por el canal del custodio: anterior sin sellado acreditado, con la comparación conservada; control positivo | — |
| H2 | `test_H2_E2_por_prerrequisitos` | Fila parcial con pendientes negativos; grupo sin contexto con violación (`no_cumple`) y sin ella (`parcial`); minuto 0 sin estado inicial declarado; cobertura incompleta con certificado da `no_cumple` | — |
| H3 | `test_H3_invariantes_en_propuestas_directas` | Afirmación inexistente, tipo no soportado, E4 o E7 con resultado, E3 fuera de alcance, uso empírico con origen sintético, dos variantes de K20, origen distinto del derivado, fuente del recibo ausente o fuente no exigida, campos de resultado en E4 o E5 fuera de alcance, indicador estructurado de E4; dos controles positivos | — |
| K07 | `test_K07_retrospectivo`, `test_K07_misma_revision_es_retrospectivo` | Predicción posterior a la fuente, o en la misma revisión: `retrospectivo`, y la nota niega un acierto prospectivo | — |
| K11 | `test_G01_normativo` | Momentos mixtos: predicción prospectiva; compromiso y regla retrospectivos | E6 `retrospectiva` (PR 6) |
| K12 (a, b) | `test_K12_crlf` | CRLF (SHA-256 del oráculo), empírico y sintético: E1 `no_cumple`, `diagnostico_matematico`, nunca `empirico_autenticado`; E2–E3 iguales a G01 | E6 `abstencion` (PR 6) |
| K13 | `test_K13_cobertura_mascara_parcial` | Componente de cobertura: máscara parcial completa; minutos 30–59 y el otro brazo recibidos fuera de alcance | E4 `cumple` (PR 5) |
| K19 (a, b) | `test_K19_solo_integridad_interna` | Solo integridad interna: `empirico_sin_huella_externa` y `diagnostico_matematico`; mismos E2–E3 | — |
| K20 | `test_K20_integridad_interna` | E1 `no_cumple`; E2–E7 `no_evaluado`; `SPEC008-OPERACION`; `uso_autorizado: ninguno`; el artefacto de detalle no conserva E2, E3, cobertura ni momentos | — |
| T0 | `Compromiso.*` | `SPEC008-COMPROMISO` al registrar: campo ausente o sobrante, referencia inexistente o de otro tipo, escalar sin predicciones, observable que la fuente no declara, métrica distinta de la cifra, predicción de una hipótesis que no es rival, testigo que es modelo de una rival o amplía el alcance, máscara parcial en una escalar, perfiles distintos con entradas idénticas declaradas, rol de datos ausente, artefacto ausente o ilegible; `adjudicar()` revalida | — |
| Q5 | `test_Q5_atribucion_no_se_registra` (nombre desde el PR 5) | En el PR 4, adecuación y atribución: `SPEC008-OPERACION`, nada registrado; desde el PR 5 solo la atribución | PR 6 |
| R16 | `test_R16_*` | Orden de rivales y de predicciones; orden de brazos en la fuente; etiquetas de brazo intercambiadas en la fuente y en el contexto | E4–E6 (PR 5 y PR 6) |
| R03 | `test_R03_sin_nombres_del_caso` | El módulo no contiene nombres de mecanismos, identificadores ni columnas del caso, ni importa `mundo` | — |
| A08 | `test_A08_contexto_comun` | E2: entradas distintas entre brazos con y sin declaración, perfil declarado distinto, estado inicial declarado, grupo sin contexto, negatividad, entregas mayores que lo disponible, recibo distinto | E6 `abstencion` (PR 6) |
| A09 | `test_A09_origen` | Origen: canal, soporte, `ficticio` heredado, simulación heredada, procedencia histórica; tabla de uso autorizado | — |
| Faltas | `test_faltas_*`, `test_precedencia_no_cumple_antes_que_parcial` | Ausencia (`parcial` o `no_evaluado`), dato mal formado (`SPEC008-OPERACION`, nunca `no_cumple`), violación física (`no_cumple` con certificado); `no_cumple` precede a `parcial` | — |
| Q7 | `test_Q7_equivalencia_con_mundo_en_E4` | Control de equivalencia de E2 con `mundo.comprobar_coherencia` en E4 original y en una variante incoherente | — |

### 2.6 Cobertura del PR 5 (planes de diagnóstico, E4 y testigos)

El PR 5 implementa los planes de diagnóstico (SPEC-006 0.4 d/e), E4 por modelo, los cuatro indicadores y E5 como componente (Q1: no se registra hasta el PR 6). Registra adjudicaciones de `adecuacion`; la `atribucion` sigue dando `SPEC008-OPERACION`. Pruebas en `tests/test_diagnostico.py`, sobre copias del expediente cerrado con los contratos instalados y las corridas PySD registradas por el ejecutor de SPEC-003. Los casos de atribución del oráculo se prueban en su variante de adecuación (mismos datos, dominio y observables de trayectoria). Las filas marcadas como **adaptación** no reproducen exactamente la entrada abstracta del oráculo (Q7).

| ID | Prueba | PR 5 cubre | Pendiente |
| --- | --- | --- | --- |
| G02/G11 | `test_G02_G11_adecuacion` | MAQ `cumple` {h1, h2} con enumeración completa; PER `no_cumple` exhaustiva con certificado por vector; EMPATE `cumple`; `rival_compatible` y `realizacion_compatible`; E5 componente `no_cumple` [EMPATE]; sin testigos, `fuera_de_capacidad` (G11_sin_testigo); `empirico_autenticado`; plan y corridas en `base_refs` y `derivado_de`, nunca en `origenes` (C1) | E6 (PR 6) |
| K08, K18 | `test_K08_rival_pendiente`, `test_K18_existencia_con_pendiente` | Rival con un escenario pendiente: `parcial`, sin exclusión. MAQ `cumple` con enumeración parcial. Un certificado de una jornada se conserva con la otra jornada pendiente | E6 (PR 6) |
| A02, A22 | `test_A02_fallida`, `test_A22_todo_pendiente` | Fallida con su diagnóstico vinculado al escenario y `SPEC008-OPERACION`, sin evidencia en contra; todo pendiente da `no_evaluado` | — |
| K17 | `test_K17_muestra` | `muestra`: exclusión de los puntos explorados, nunca exhaustiva | — |
| K13 | `test_K13_mascara_parcial` | MAQ `cumple` respecto de la máscara 0–29; minutos 30–59 fuera de alcance | — |
| K16 (adaptación) | `test_K16_ninguna_rival_un_testigo` | Rivales MAQ (c = 2) y PER (c = 4) con los supuestos [2, 5]; EMPATE testigo compatible: `rival_compatible: false`, `realizacion_compatible: true`, sin dominio vacío; la nota niega que favorezca a una rival; E5 `no_evaluado` | E6 (PR 6) |
| A19 | `test_A19_testigos_mixtos` | EMPATE `cumple`, segundo testigo `no_evaluado`; E5 `no_cumple` [EMPATE] sin refutar ninguna rival | — |
| K05/R16 | `test_K05_R16_orden_de_familia` | Rivales y vectores en otro orden: mismos estados, índices por modelo en el orden declarado | — |
| Plan | `test_controles_del_plan`, `test_controles_unitarios_del_plan`, `test_intervencion_sin_brazo_intervenido`, `test_plan_de_prediccion_con_testigo_sigue_rechazado`, `test_plan_de_diagnostico_no_produce_contrastes` | Rechazos `SPEC006-PLAN`: dominio distinto, en otro orden, con otro alcance o con un vector omitido o duplicado; modelo ausente o ajeno; rol incorrecto; modelo no pareado (vista alterada en memoria); sin compromiso en `derivado_de`; perfil sin brazo, de otro brazo o con una jornada repetida; intervención distinta de la del experimento, o distinta de la referencia sin brazo intervenido en la máscara; valor fuera de su supuesto; producto o conteo inexactos; segundo plan vigente; cifra derivada de un plan de diagnóstico. El plan de predicción con testigo sigue rechazado; el de diagnóstico no produce contrastes ni envolventes. Series de una fuente con brazos: sin brazo, `serie_de_fuente` no devuelve nada y el ejecutor da `SPEC003-ORIGEN`. Parámetros efectivos distintos de los del escenario (Q3, corrida simulada): realización `fallida` | — |
| Q4 | `test_limitaciones_del_ejecutor` | Reloj distinto de 60 pasos de un minuto y estado inicial distinto de 0: limitaciones del ejecutor, no exclusiones | — |
| Contrato | `test_invariantes_del_contrato` | Propuestas directas, cada una con el mensaje de su invariante: indicador ausente o sin sostén en el detalle, plan ajeno o fuera de `base_refs`, `no_cumple` sin certificados, exclusión exhaustiva en muestra, `cumple` sin vector completo, pendientes que no coinciden, estado agregado distinto del detalle, E5 con resultado. La corrida en `origenes` (C1) la rechaza antes el validador (C3) y las combinaciones imposibles de indicadores, el esquema 0.3.0; control positivo | — |
| G04, G04b | `test_G04_dominio_vacio`, `test_G04b_con_huella` | Todas `no_cumple` exhaustivas: `dominio_compatible_vacio: true`, la nota remite a R09 y la fuente conserva su admisión; G04b con E1 `no_cumple` y `diagnostico_matematico` | E6 (PR 6) |
| K15 | `test_K15_fallo_con_filas_faltantes` | Fixture con el SHA-256 del oráculo: certificados conservados con `cobertura_completa: false` | — |
| K06, K12 | `test_K06_brazos_en_orden_inverso`, `test_K12_crlf_empirico` | E4 idéntico con brazos en orden inverso y con CRLF; uso de R04a | E6 (PR 6) |
| G06/G06b | `test_G06_G06b` | Fixture C1 (SHA-256 del oráculo): MAQ `no_cumple`, PER `cumple` solo h1; EMPATE excluido exhaustivamente y E5 `cumple` (identificada frente a testigos) | E6 (PR 6) |
| K21a/A06, K21b | `test_K21a_A06_testigo_pendiente_o_fallido`, `test_K21b_testigo_muestra` | E5 `parcial` con `testigos_no_excluidos` | — |
| K21c (adaptación), Q6 | `test_K21c_testigo_con_subconjunto`, `test_Q6_subconjunto_excluido_por_certificados` | Testigo con un subconjunto estricto de observables: `indeterminado`, nunca compatible; con certificados queda excluido | — |
| A21 | `test_A21_tolerancia` | Con tolerancia 1, MAQ `cumple` [0, 1] en C1 | — |
| G08/K01, G07, K02, K10, A13 | `C2.*` | Fixture C2 (SHA-256 del oráculo) con los supuestos [2, 5]: certificado por vector; G07 `parcial` con una jornada sin escenario, cuyas filas no cuentan como fuera de alcance; K02 `cumple` con conjuntos compatibles por jornada y sus combinaciones, y controles: sin compatible en una jornada no cumple, y una realización compatible por combinación impide «sin supervivientes»; K10 sin supervivientes en búsqueda incompleta; A13 pendiente | K02 atribución (PR 6) |
| H1 (dictamen) | `test_H1_libres_por_jornada_realizaciones` | Contraejemplo con dominio finito y en muestra (fuente C2 con observables vacíos en la jornada 2 desde el minuto 30; no son los bytes del oráculo): vectores compartidos certificados y una combinación libre indeterminada; sin enumeración completa ni «sin supervivientes» | — |
| H2 (dictamen) | `test_controles_del_plan`, `test_H2_recibo_experimento_e_intervencion` | Parámetros del dominio, de la intervención y de entrada disjuntos; linaje del supuesto de intervención; recibo con otra intervención o de otro experimento; control positivo con el recibo histórico | — |
| H3 (dictamen) | `test_invariantes_del_contrato`, `test_H3_escenarios_fuera_de_la_mascara` | Detalle que no corresponde al compromiso (familia recortada con dominio vacío coherente, vector omitido, alcance, jornadas, cobertura y resumen de realizaciones alterados), escenarios y corridas que no sostienen la cobertura (corridas intercambiadas entre escenarios del mismo plan; escenarios fuera de la máscara efectiva declarados dentro), K20 con indicadores y K20 con el detalle de E4 conservado | — |
| R08, Q5 | `test_R08_certificado_con_otra_jornada_sin_ejecutar`, `test_Q5_fallida_precede_a_pendiente` | Vector con certificado en una jornada y la otra pendiente o fallida: `incompatible` sin ejecutar, modelo `parcial`, sin dominio vacío; fallida precede a pendiente | — |
| K03/A07 | `test_K03_A07_no_recibido` | Observable no recibido: `no_evaluado`; la rival certificada por el otro observable queda `no_cumple`; sin dominio vacío | — |
| A01, A13_indeterminado, A23 (adaptación) | `test_A01_A13_A23_filas_insuficientes` | MAQ como modelo A; la fuente conserva las entradas y deja vacíos los observables de los minutos 20–59 (no son los bytes del oráculo): `indeterminado` no excluye; ni dominio vacío ni sin supervivientes | — |
| A08 | `test_A08_limitacion_del_ejecutor` | Fixture con el SHA-256 del oráculo: E4 `fuera_de_capacidad` por limitación del ejecutor pareado, sin indicadores ni exclusión | **Cobertura pendiente** (ejecutor con entradas por brazo) |
| G12 | — | Sin E4: el estado inicial distinto de 0 no es representable con el ejecutor pareado; E2 en el PR 4 | **Cobertura pendiente** |
| T0 | `Compromiso.*` | Adecuación: dominio sin vectores (sin verdad vacía), vector repetido o de un modelo que no es rival, observables de dos fuentes, experimento ausente con brazo intervenido; atribución sin registrar; sin plan, E4 `no_evaluado` | — |
| Q5 | `test_Q5_atribucion_no_se_registra` (`test_adjudicacion.py`) | La adecuación se registra; la atribución da `SPEC008-OPERACION` | PR 6 |

### 2.7 Controles de la auditoría AST-PR6 (0.2.3)

Datos sintéticos (`uso_autorizado: diagnostico_matematico`), jornada 6, horizonte 60, estado inicial 0, servicio codicioso d = min(q + a, c) y entradas idénticas en ambos brazos salvo que se indique otra cosa. Se usan dos configuraciones.

- **Base Δ2.** Entradas 58×0 y luego (7, 0). Capacidad 2 en la referencia y 3 en la intervención. Referencia: entregados (2, 2) en t = 58, 59; pendientes (5, 3); total 4; final 3; máximo 5. Intervención: entregados (3, 3); pendientes (4, 1); total 6; final 1; máximo 4. Δentregados_total = 2. Predicciones: MAQ [0, 0], PER [2, 2]. Condición E3: `pendientes_final` de la referencia > 0.
- **Puerto 5.** Entradas 58×0 y luego (5, 0). Mismas capacidades. Referencia: entregados (2, 2), pendientes (3, 1). Intervención: entregados (3, 2), pendientes (2, 0). Δ = 1. En la vía E4, MAQ@6 queda excluida (residuo en la intervención, t = 58) y PER@6 es compatible.

Columna «Oráculo»: **r4** si la regla cambia respecto de r3 (matriz de cambios, sección 2); **producto** si es de admisión o del producto (sección 3).

| ID | Entrada | Esperado (0.2.3) | Oráculo | Requisitos |
| --- | --- | --- | --- | --- |
| K22a | Puerto 5, atribución E4. Las dos rivales citan el mismo modelo, en el orden MAQ, PER | `SPEC008-COMPROMISO`: «restricción de representación de T1» | producto | R01b |
| K22b | K22a con el orden PER, MAQ | El mismo rechazo. Propiedad R16: permutar las rivales de los compromisos existentes no cambia E4, E5 ni E6, salvo el orden de los listados | producto | R01b, R16 |
| K23a | Base Δ2, atribución E3 con PER [0, 0] y PER [2, 2], sin predicción de MAQ | `SPEC008-COMPROMISO` (rival sin predicción) | producto | R11b |
| K23b | Base Δ2 con MAQ [0, 0], PER [2, 2] y PER [2, 2] | `SPEC008-COMPROMISO` (rival con varias predicciones) | producto | R11b |
| K23c | Base Δ2 con MAQ [0, 0] y PER [2, 2] (control) | E3 `cumple`; E6 `cumple`, favorece PER, `solo_predictiva`, `preferencia_condicionada` | sin cambio | R11 |
| K24 | Base Δ2. Condición «`pendientes_final` de la referencia > 1» en «millares de pedidos», con observables en «pedidos» | `SPEC008-COMPROMISO` (unidad distinta, sin conversión en T1) | producto | R11a |
| K25a | Base Δ2. La justificación cita la decisión que registra otro compromiso | Acreditación documental inválida; E6 `abstencion` (R11.2) | r4 | R11a, R11 |
| K25b | Base Δ2. Se cita una decisión `justificacion_matematica` cuyo alcance propio es `via: E4`, `objeto: trayectorias` (la de G06) para la condición de la vía E3 | Pertinencia incoherente: el alcance propio no coincide con la condición ni con la afirmación; E6 `abstencion` (R11.2). Con la justificación de G05 (`via: E3`, `agregado_condicion: pendientes_final`, `objeto: entregados_total`), E6 `cumple` y `comprobacion_matematica: no_realizada` | r4 | R11a, R11 |
| K26a | Base Δ2. Premisa `a_verificar` «Sensor de demanda calibrado», cuya comprobación queda fuera del vocabulario de T1 | E7 `parcial` (desconocido); premisa `desconocida`; E6 `abstencion` («premisa a verificar sin resultado») | r4 | R11, R11a, R12 |
| K26b | K26a con la premisa declarada `asumida` | E6 `cumple`; la premisa figura en `premisas_asumidas` | r4 | R11a |
| K26c | Premisa `a_verificar` «entradas idénticas» con E7 `no_cumple` | E6 `abstencion` (refutada; sin cambio respecto de r3) | r4 | R11 |
| K26d | K26c con la premisa declarada `asumida`, sin exigir entradas idénticas en el contexto, y con el predicado de aplicabilidad que la comprueba con `no_cumple` | Premisa `refutada` (asumir no inmuniza); E6 `abstencion` | r4 | R11, R11a |
| K27a | Base Δ2 sin exigir entradas idénticas en el contexto. Falta la entrada de la intervención en t = 12, y en t = 59 las entradas son 0 (referencia) y 1 (intervención). Premisa `a_verificar` «entradas idénticas» | Comprobación `no_cumple` (t = 59), no `no_evaluable`; E6 `abstencion` (refutada) | producto | R12 |
| K27b | Perfiles del plan: un grupo incompleto y otro completo fuera del plan | `no_cumple` por el grupo completo | producto | R12 |
| K28a | Puerto 5, atribución E4 con `metrica: entregados_total` y la máscara de `entregados` solo en la referencia (el caso de AST-PR6) | `SPEC008-COMPROMISO`: la Δ excedería lo comprometido | producto | R08 |
| K28b | Puerto 5, tolerancia 0. Afirmación E4 con `metrica: entregados_total`, que compromete `entregados` de ambos brazos y `pendientes` solo de la referencia (supera la admisión de la Δ). Rivales MAQ@6 y PER@6. Testigo que declara solo `pendientes`, con capacidad 2 en ambos brazos (caso discriminante del revisor) | El testigo reproduce exactamente los pendientes comprometidos de la referencia (3, 1). Su Δ simulado es 0 frente a 1 observado, pero no se le aplica la Δ: sin certificados y con subconjunto, queda `indeterminado`. MAQ queda excluida por los entregados de la intervención (t = 58) y PER es compatible. E5 `parcial` con `testigos_no_excluidos` [testigo]; E6 `cumple`, favorece PER, `preferencia_condicionada`, nunca `identificada_frente_a_testigos` | r4 | R01a, R08, R10 |
| K29a | Base Δ2 sin el stock de la intervención en t = 12 | E2 `parcial`; total de la intervención 6, final 1, máximo sin valor; Δ = 2; E3 `cumple` (PER); E6 `cumple`, `solo_predictiva`, favorece PER | r4 | R06a |
| K29b | K29a con solo `entregados` comprometido | Se admite; el resultado es igual que en K29a | r4 (y admisión en el producto) | R06a |
| K29c | Base Δ2 sin el stock de la intervención en t = 59 | Total de la intervención 6 y Δ = 2 evaluables; `pendientes_final` de la intervención sin valor. Una condición sobre él es `no_evaluable` y E6 queda `abstencion` (R11.3); la condición sobre la referencia sigue valiendo | r4 | R06a, R11 |
| K30a | Base Δ2, atribución solo E3 con `libres_por_jornada` | E6 `cumple`, `solo_predictiva`, `preferencia_condicionada`, favorece PER; la nota dice que no afirma constancia paramétrica | r4 | R08, R11 |
| K30b | K30a con la vía E4 | E6 `abstencion` (sin cambio) | sin cambio | R11 |
| K31a | Puerto 5 con las vías E3 y E4. Predicciones MAQ [1, 1] y PER [0, 0] (E3 favorece MAQ). En E4, PER compatible y MAQ excluida solo en los puntos explorados (muestra) | E6 `abstencion` por conflicto, con `resultados_por_via`: E3 → MAQ; E4 → PER, rivales no excluidas [MAQ] | r4 | R11.5 |
| K31b | K31a con MAQ excluida exhaustivamente | E6 `abstencion` por conflicto (sin cambio), con `resultados_por_via` | r4 (salida) | R11.5 |
| K32 | Contexto sin exigir entradas idénticas, con las series observadas y los perfiles declarados iguales en ambos brazos | Sin el motivo «entradas independientes»; E4 evaluable | producto | R08 |
| K33 | Detalle de E4 con una jornada de la máscara sin escenario en el plan, declarada `compatible` y sin corrida (caso pendiente del PR 5) | `SPEC008-ALCANCE`; solo se admite `sin_escenario`. Con `sin_escenario`, sus filas cuentan como no evaluadas y ningún vector es compatible | producto | R08, R13 |

## 3. Contrastes que deben distinguirse

| Distinción | Pares de regresiones |
| --- | --- |
| Exclusión exhaustiva frente a exclusión de puntos explorados | G02 / K17; G08 / K10 |
| Compatibilidad existencial frente a enumeración completa | G02 / K18; K18 / K08 |
| Integridad frente a origen sintético | K19 (a) / K19 (b); G04 / G04b; K12 / K12_empirico; K06; K20 |
| Identificación relativa frente a búsqueda incompleta de testigos | G06b / K21; G11; K16 |
| Pertenencia al intervalo frente a adecuación estructural | G10, G10b |

## 4. Puntos que el oráculo debía decidir o confirmar (resueltos en 0.2.2)

1. **G04 frente a G04b.** La precedencia propuesta es: con E1 `no_cumple` frente a huella, E6 queda `abstencion` aunque el dominio sea vacío; el dominio vacío se registra igual como diagnóstico matemático. El revisor del oráculo debe confirmar esta precedencia. *Confirmada* y ampliada a E2 `no_cumple` (SPEC-008 R04a, precedencia en E6).
2. **Predicciones fixture de C1 (G05).** El PR 1 debe fijar intervalos concretos y documentar que son sintéticos. *Resuelto:* MAQ [0, 0] y PER [1, 2], intervalos sintéticos que solo ejemplifican la separación numérica no informativa; no son predicciones de un plan sobre C1.
3. **G08.** Resuelto: el revisor recalculó la desviación conjunta (MAQ 60, PER 119); el oráculo debe reproducirla. *Reproducida* por el oráculo y por el recálculo independiente de su revisor.
4. **K16.** Requiere diseñar un fixture; no hay contraejemplo previo en las fuentes. *Resuelto:* dos rivales con capacidades efectivas constantes 2 y 4 y un testigo de capacidad 3, sobre las trayectorias de E4 declaradas como fixture sintético; ninguna rival sobrevive, el testigo sí.
