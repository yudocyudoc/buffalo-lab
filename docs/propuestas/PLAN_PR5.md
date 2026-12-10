# Plan del PR 5 de T0/T1 · planes de diagnóstico, E4, realizaciones compatibles, exclusiones y testigos

Documento de plan, 10 de diciembre de 2026. **Versión 2:** incorpora el dictamen de GPT que aprueba el plan (Q1–Q9 con precisiones, correcciones C1–C2 del diseño 2.4 y precisiones matemáticas, sección 3). La implementación espera la autorización expresa del investigador. Base: `propuesta-t0-t1` con el PR 4 fusionado (PR #15, integración `35c2452`). La implementación irá en un PR separado.

Referencias normativas: SPEC-008 0.2.2 (R01a, R02, R04, R04a, R08, R09, R10, R13, R14, R15, R15a, R16), SPEC-006 0.4 (d y e), SPEC-003 0.3 (R05, R12, R14), oráculo r3 (`oraculo/spec008_t0_t1/`, solo referencia; el producto nunca lo importa).

## 1. Alcance

**Entra:**

1. **Planes de diagnóstico** (SPEC-006 0.4 d/e; SPEC-008 R15): validación, ejecución con el ejecutor de SPEC-003 y lectura de sus corridas.
2. **E4 por modelo** (R08): vectores compatibles, certificado por vector (fila con residuo), cobertura de filas y de realizaciones, alcance del dominio, `libres_por_jornada`, «no recibido», K15.
3. **Realizaciones compatibles y exclusiones** (R08, R09, R14): `rival_compatible`, `realizacion_compatible`, exclusión de los puntos explorados (`muestra`) frente a exclusión exhaustiva (`finito_exhaustivo` con cobertura de realizaciones completa), `dominio_compatible_vacio` y `sin_supervivientes_en_busqueda_incompleta`.
4. **Testigos** (R01a, R10): E4 de los testigos como realizaciones y la función de E5 según el alcance acordado (Q1).
5. Adjudicación registrada de afirmaciones `adecuacion` (E1, E2, E4), con las invariantes del contrato ampliadas.

**No entra:**

- E6 y E7, condiciones informativas, `atribucion` registrada, Δ como fila de E4 y testigos solo sobre Δ: PR 6.
- Presupuesto real de O1 y K09 (presupuesto agotado): PR 7.
- Optimización de la validación o caché del registro: T3 (R19).
- Motores nuevos. Las trayectorias simuladas salen solo de corridas registradas por el ejecutor de SPEC-003 con PySD.
- Cambios en el oráculo r3, en el expediente histórico (`0ae4aa6`) o en `main`.

## 2. Diseño

### 2.1 Plan de diagnóstico (SPEC-006 0.4 d/e)

Es una `decision` de clase `avance` cuyo artefacto JSON declara `"clase": "diagnostico"`. Está vinculado a una afirmación de un compromiso mediante `compromiso_ref` y `afirmacion_ref`, que también figuran en su `derivado_de`; el compromiso se registra antes (Q2). `analisis.validar_plan` lo valida en una rama propia y los planes de predicción no cambian: un plan de predicción con un modelo sin `hipotesis_ref` sigue dando `SPEC006-PLAN`.

**Contenido** (además de `brazos` de SPEC-003 R14 y `tolerancia`):

- `modelos`: los de las rivales que declara el compromiso, más los de los testigos de esa afirmación. Ni uno más ni uno menos. Un modelo sin `hipotesis_ref` solo se admite si el compromiso lo declara testigo de esa afirmación.
- `dominio`: copia exacta del de la afirmación (y de cada testigo): vectores y `alcance` (`finito_exhaustivo` o `muestra`). Si difiere del compromiso, `SPEC006-PLAN`.
- `perfiles`: jornadas de la fuente adjudicada, con `brazo` (Q4). El plan puede omitir jornadas recibidas; entonces E4 queda `parcial` (G07).
- Vínculo (Q2): `compromiso_ref` es la referencia versionada del compromiso (`id@version`) y `afirmacion_ref` el identificador local de la afirmación dentro de él. `derivado_de` lleva solo referencias válidas a elementos (el compromiso, la fuente, los modelos y los supuestos), nunca el identificador local aislado. Un único plan vigente por afirmación; las versiones anteriores se conservan como historia.
- `intervencion`: un solo código del menú, el del experimento al que responde la fuente (Q3). Se comprueba la correspondencia entre el experimento, la intervención observada, la intervención del plan y los parámetros efectivos de cada corrida. No anticipa E7.
- `escenarios`: todos de `tipo: diagnostico`, y forman exactamente el producto modelo × vector del dominio × perfil. Ningún escenario se duplica ni se omite, y ninguno es ajeno al producto. El número declarado coincide con ese producto.

**Reglas:**

- No se exigen los extremos de los supuestos acotados.
- Los valores siguen pasando la comprobación de origen de SPEC-003 R05: el dominio no puede salirse de los supuestos.
- No produce envolventes ni predicciones, y `calcular_envolventes` y `contrastar` lo ignoran.
- Se corre con el `correr_plan` existente (contexto de plan de SPEC-003 R12; deltas con brazos declarados de R14).

### 2.2 E4 (R08)

`evaluar_e4` lee las corridas vigentes del plan y compara cada fila de la máscara con la variable que le corresponde:

- la fila es (brazo, jornada, minuto, observable);
- la variable se toma de `brazos[modelo][rol del brazo]`;
- el flujo en t se compara con `entregados[t]`; el estado en t+1, con `pendientes_fin[t]` (SPEC-003 sección 3, como `analisis._desviacion`);
- la tolerancia por observable sale de `regla_aceptacion`.

**Estado de cada vector:**

| Estado del vector | Cuándo |
| --- | --- |
| `incompatible` | Tiene alguna fila con residuo (es su certificado) |
| `compatible` | Cubre todas las filas esperadas de la máscara sin residuo |
| `indeterminado` | No hay residuo y la cobertura es incompleta |
| `pendiente` | El escenario no tiene corrida |
| `fallida` | El ejecutor rechazó el escenario (Q5) |

**Estado de cada modelo:**

- `cumple`: existe un vector compatible (existencial). Si quedan realizaciones pendientes o fallidas, o el dominio es una `muestra`, la lista de vectores compatibles se informa como enumeración parcial.
- `no_cumple`: todos los vectores tienen certificado. La nota dice si es exclusión exhaustiva o exclusión de los puntos explorados.
- `no_evaluado`: un observable comprometido no se recibió en absoluto y no hay certificado («no recibido», K03, A07), o ningún vector se pudo evaluar (A22).
- `parcial`: el resto de los casos.

Un fallo demostrado en cualquier fila evaluada excluye el vector aunque falten filas (K15). El estado lógico del vector (certificado, compatible, indeterminado) se separa de la cobertura operativa de sus realizaciones (corridas pendientes o fallidas, Q5): un certificado válido de una jornada se conserva aunque la corrida de otra jornada del mismo vector esté pendiente o haya fallado. R08 y R09 se aplican literalmente.

Se distinguen tres situaciones que nunca se confunden: **limitación del ejecutor** (el ejecutor pareado actual no puede representar la entrada, Q4: `fuera_de_capacidad` de E4 para esas realizaciones, nunca exclusión), **fallo operativo** (`fallida` o `pendiente`, `SPEC008-OPERACION`) e **incompatibilidad certificada** (fila con residuo).

**`libres_por_jornada` (K02):** las corridas son las mismas, porque cada escenario es una jornada. El modelo cumple si cada jornada tiene algún valor compatible. Se conservan los conjuntos compatibles por jornada y sus combinaciones, sin atribuirles constancia global, y la evaluación lleva la etiqueta «parámetros por jornada».

**Indicadores** (C2): los cuatro indicadores estructurados ya existentes van en el nivel superior del contenido de la adjudicación de una adecuación, sin duplicarlos dentro de E4 ni modificar el esquema general (H3b los prohíbe solo en la predicción escalar):

- `rival_compatible` y `realizacion_compatible`;
- `dominio_compatible_vacio`: solo si todas las realizaciones están en un dominio `finito_exhaustivo`, todas se ejecutaron y cada una tiene su certificado; nunca por verdad vacía (sin realizaciones o sin vectores, es falso);
- `sin_supervivientes_en_busqueda_incompleta` (R09): búsqueda incompleta, al menos un vector ejecutado y todos los ejecutados con certificado.

**Enumeración.** La lista de vectores compatibles es completa solo si el dominio es `finito_exhaustivo` y no quedan vectores pendientes, fallidos ni indeterminados; en otro caso se informa como enumeración parcial. Un dominio finito de valores enteros (por ejemplo, 2, 3, 4 y 5) no excluye el intervalo continuo del supuesto que los admite (Q7).

**Estado agregado de E4:** reproduce el del oráculo:

- `no_cumple` si el dominio está vacío;
- `cumple` si alguna realización es compatible;
- `no_evaluado` si todos los modelos son `no_evaluado`;
- `parcial` en otro caso.

E4 lleva además `estado_es_auxiliar`, el detalle por modelo, `diagnostico: true`, `momento_regla` (plan de diagnóstico) y momento `retrospectivo` (R15a).

**Dependencias (R04a):** se respetan las ya ratificadas.

- La falta de integridad interna da K20: E4 `no_evaluado` y `SPEC008-OPERACION`.
- E1 `no_cumple` frente a la huella o E2 `no_cumple` no bloquean E4. E2 `no_cumple` no cambia por sí solo el origen ni el uso autorizado, que derivan de R04a.

### 2.3 E5 y testigos (R01a, R10)

- **Validación.** La de R01a ya existe en `validar_compromiso` del PR 4. Se completa con: el testigo existe y pasó la compuerta de SPEC-002; sus observables son un subconjunto de los de la afirmación; un testigo con el modelo de una rival da `SPEC008-COMPROMISO`.
- **E4 de un testigo.** Se calcula solo sobre sus observables declarados. Si son un subconjunto estricto de los de la afirmación, no puede acreditar compatibilidad (`indeterminado`), aunque sus certificados sí lo excluyen (K21c).
- **`evaluar_e5`.** Aplica R10 en el orden de la especificación (las cinco reglas):
  1. sin testigos, `fuera_de_capacidad`;
  2. sin rival compatible, `no_evaluado`;
  3. un testigo compatible da `no_cumple` con `testigos_indistinguibles`;
  4. un testigo no excluido de forma comprobada da `parcial` con `testigos_no_excluidos`;
  5. todos excluidos exhaustivamente dan `cumple` con `alcance: identificada_frente_a_testigos`.
- **`conclusion_diferente`.** No se interpreta automáticamente (Q8): el compromiso confirmado declara que el testigo representa una conclusión alternativa, y E5 opera bajo esa premisa. La compatibilidad de un testigo no se presenta como refutación de ninguna rival.
- **Testigo con subconjunto estricto de observables** (Q6): puede quedar excluido por certificados suficientes en sus observables, pero no acreditar compatibilidad respecto de la afirmación completa.
- **Registro** (Q1): E5 se implementa y se prueba como componente; no se registra hasta el PR 6.

### 2.4 Adjudicación y contrato

- **Tipos admitidos.** `IMPLEMENTADAS` pasa a incluir `adecuacion`. La adjudicación escalar del PR 4 se conserva sin cambios. `atribucion` sigue dando `SPEC008-OPERACION`, sin registrar nada (Q5 del PR 4, ahora solo para atribución).
- **Afirmación de adecuación.** E1, E2 y E4 son exigidas; E3 y E6 quedan `fuera_de_alcance`; E5 queda `fuera_de_alcance` (Q1); E7, `fuera_de_alcance` hasta el PR 6.
- **Invariantes del contrato (extensión de H3/H3b, con propuestas directas):**
  - `origenes` contiene exclusivamente las fuentes adjudicadas (C1; el esquema 0.3.0 y el validador exigen referencias de tipo fuente). El plan de diagnóstico, los modelos y las corridas van en `base_refs`, en `derivado_de` y en el artefacto de detalle. La simulación no degrada por sí misma el origen empírico de la observación contrastada;
  - el plan citado en `base_refs` es el único vigente vinculado a esa afirmación;
  - los cuatro indicadores van en el nivel superior para la adecuación (C2) y siguen prohibidos en la predicción escalar (H3b);
  - la evidencia del artefacto de detalle sostiene los indicadores, sin recalcular toda la adjudicación en el contrato;
  - `dominio_compatible_vacio: true` exige alcance `finito_exhaustivo` en todas las realizaciones y ninguna pendiente ni fallida, según el artefacto de detalle;
  - `sin_supervivientes_…` y `dominio_compatible_vacio` no son ambos verdaderos;
  - un `no_cumple` de modelo sin certificados se rechaza;
  - no hay campos de resultado en E5–E7 `fuera_de_alcance`.
- **Artefacto de detalle.** Se amplía con los vectores, sus certificados (primera fila con residuo y número de filas con residuo), la cobertura de filas por modelo y la de realizaciones.

### 2.5 Documentación

- **SPEC-006:** 0.4 d/e pasan a implementadas, con el formato del plan de diagnóstico, el vínculo con el compromiso (Q2) y el perfil con brazo (Q4).
- **SPEC-003:** delta 0.3.1 aditivo (aprobado): un perfil de una fuente con columna `brazo` declara el brazo; se incorpora en R05 (origen de la serie) y en R12 (correspondencia con el escenario). Se documentan las restricciones vigentes del ejecutor pareado: una sola serie de entrada para ambos brazos, horizonte fijo de 60 minutos y estado inicial 0. El ejecutor no se extiende ahora (Q4).
- **SPEC-006:** se corrige «citado por un compromiso» por «vinculado a un compromiso» (Q2).
- **Compromiso:** esquema 0.1 → 0.1.1 aditivo. `experimento_ref` pasa a ser obligatorio en una adecuación sobre una fuente con dos brazos (Q3).
- **Matriz de regresiones:** sección 2.6, «Cobertura del PR 5».
- **Trazabilidad:** cierre del PR 4 con el SHA de integración y las decisiones de este plan.

## 3. Decisiones (aprobadas el 10 de diciembre de 2026)

Dictamen de GPT sobre `a8d47d1`: Q1–Q9 aprobadas con las precisiones que recoge el diseño (sección 2) y que se resumen tras la tabla. La tabla conserva la propuesta original.

| # | Decisión | Recomendación | Por qué |
| --- | --- | --- | --- |
| Q1 | Qué E5 se registra en el PR 5 | En la adecuación, E5 queda `fuera_de_alcance`, como da el oráculo r3. `evaluar_e5` se implementa y se prueba como componente contra el E5 del oráculo en G02/G11, G11_sin_testigo, G06b, K16, K21a–c, A06 y A19. Se registra con la atribución en el PR 6 | El oráculo ratificado solo calcula E5 para la atribución. Registrarlo en la adecuación exigiría una decisión de especificación nueva («posible» en R02 no dice cuándo) |
| Q2 | Vínculo entre el plan de diagnóstico y el compromiso | El plan cita `compromiso_ref` y `afirmacion_ref` (también en `derivado_de`) y el compromiso se registra antes. Debe haber un único plan vigente por afirmación; dos o más dan `SPEC008-OPERACION` sin registrar. Se corrige la redacción de SPEC-006 0.4, «citado por un compromiso», a «vinculado a» | Si el compromiso citara el plan habría circularidad: la admisión de modelos sin hipótesis en el plan depende de los testigos del compromiso |
| Q3 | Intervención de las corridas de diagnóstico | Un solo código, igual a la intervención del experimento de la fuente. `experimento_ref` es obligatorio en la adecuación con dos brazos, con las mismas comprobaciones de experimento que H1 | La trayectoria del brazo intervenido depende de la intervención; sin anclarla, un plan podría correr otra |
| Q4 | Perfil de entrada desde una fuente con dos brazos | El perfil declara `brazo` (delta 0.3.1 de SPEC-003, aditivo). El modelo pareado recibe la serie del brazo de referencia. Si el contexto no declara entradas idénticas, o E2 detecta entradas distintas, el plan se rechaza para modelos pareados (`SPEC006-PLAN`) | El ejecutor actual filtra la serie solo por jornada, y con dos brazos falla. El modelo pareado tiene una sola entrada (SPEC-003 R08). Consecuencia: A08 no se reproduce en E4 (el oráculo simula cada brazo con su entrada). Sus aserciones son de E2/E6 y E2 ya está cubierta |
| Q5 | Realizaciones fallidas | Siguen el patrón de `analisis.evaluar_reproduccion(fallos=…)`. `adjudicar` recibe los rechazos devueltos por `correr_plan`, los guarda en el artefacto con sus diagnósticos y emite `SPEC008-OPERACION`. Sin esa información, un escenario sin corrida cuenta como `pendiente`. K09 pasa al PR 7 | No añade tipos de elemento ni persistencia nueva. El presupuesto O1 es del PR 7 |
| Q6 | Observables de E4 en el PR 5 | Solo columnas de trayectoria (`entregados`, `pendientes`) por brazo y minuto. Δ como fila de E4 (`delta_en_E4`) y el testigo `solo_delta` van con la atribución en el PR 6. K21c se reproduce con un testigo que declara un subconjunto estricto de observables | Δ solo se compromete en las atribuciones del oráculo (G02, K…); adelantarlo anticiparía el PR 6 |
| Q7 | Datos de prueba | Las pruebas trabajan sobre copias del expediente cerrado. Sobre esas copias se registran tres cosas: (a) un modelo testigo EMPATE (m = p), con su `.mdl` en `tests/fixtures/modelos/` y pasando la compuerta de SPEC-002; (b) un segundo testigo para A19; (c) supuestos de diagnóstico de intervalo [2, 5] para C2/A23. Adaptaciones de los modelos abstractos del oráculo: K16 con PER como única rival y EMPATE como testigo; A01/A13/A23 con MAQ. G12 sin E4, porque los modelos históricos fijan Q₀ = 0; su E2 ya está en el PR 4 | Los modelos y supuestos del expediente no admiten el testigo ni las capacidades 2–5 de C2. Nada se añade al expediente histórico |
| Q8 | `conclusion_diferente` | Es declarativa. Cualquier testigo compatible cuenta como contradicción de la conclusión, sin interpretar el texto | R03/R16: ninguna regla lee texto ni nombres. Así lo hace el oráculo |
| Q9 | Coste de las pruebas | Unas 45 corridas PySD registradas en fixtures de clase compartidos, cada familia una vez: E4 original, E4 alterado, K06, K12, K15, K03, C1, C2 y A01. Estimación: entre 8 y 12 minutos más en la batería (por medir en el primer paso). No se optimiza la validación. Las mutaciones corren sobre una instantánea con las corridas ya registradas | Respeta la exclusión de la optimización. Medición desglosada (PySD, validación, persistencia) en el informe del PR |

### 3.1 Precisiones del dictamen

- **Q1.** E5 como componente probado, sin registrar hasta el PR 6. Se conserva la adjudicación escalar del PR 4.
- **Q2.** Compromiso versionado y afirmación local; `derivado_de` solo con referencias válidas; único plan vigente con historia conservada; corrección de SPEC-006.
- **Q3.** Correspondencia entre experimento, intervención observada, intervención del plan y parámetros efectivos de las corridas. Sin E7.
- **Q4.** Delta SPEC-003 0.3.1 en R05 y R12. A08 queda `fuera_de_capacidad` de E4 con el ejecutor pareado cuando los brazos requieren entradas independientes; esa limitación no se convierte en exclusión matemática. Se documentan horizonte y estado inicial. Sin extender el ejecutor.
- **Q5.** Fallida y pendiente son estados operativos. Los certificados válidos de otras jornadas del mismo vector se conservan. Los diagnósticos de fallos se vinculan al escenario exacto del plan (`escenario_id`).
- **Q6.** E4 de trayectoria; Δ en el PR 6. Testigo con subconjunto estricto: excluible, nunca compatible respecto de la afirmación completa.
- **Q7.** EMPATE y segundo testigo sobre copias con la compuerta real de SPEC-002. Supuestos [2, 5] autorizados; el dominio finito comprometido no excluye el intervalo. G12 (E4) y los componentes de A08 no soportados se documentan como **cobertura pendiente**, no como regresiones superadas. Las adaptaciones de fixtures no se presentan como reproducciones exactas de las entradas abstractas del oráculo.
- **Q8.** `conclusion_diferente` sin interpretación automática; premisa declarada por el compromiso confirmado.
- **Q9.** Corridas registradas reutilizadas sobre instantáneas inmutables, con cada prueba aislada en su copia. Medición separada de PySD, validación, persistencia y adjudicación. Sin optimizar el registro.
- **C1.** `origenes` solo con fuentes adjudicadas.
- **C2.** Los cuatro indicadores existentes en el nivel superior para la adecuación.

## 4. Pruebas

Son pruebas de producto sobre copias del expediente cerrado con los contratos instalados, como en el PR 4. Los casos de atribución del oráculo se prueban en su variante de adecuación, con los mismos datos, dominio y observables de trayectoria. Se comprueban el E4 por modelo, los indicadores y, como componente, el E5 frente a `salidas.json`; E6 y E7 quedan para el PR 6.

| Caso | Fuente | Qué se comprueba en el PR 5 | Pendiente |
| --- | --- | --- | --- |
| G02/G11 | E4 original (huella del custodio) | MAQ `cumple` {h1, h2}, con el conjunto completo; PER `no_cumple` exhaustiva, con certificado por vector; EMPATE `cumple`; `rival_compatible` y `realizacion_compatible`; E5 componente `no_cumple` [EMPATE]; `empirico_autenticado` | E6 (PR 6) |
| G11_sin_testigo | ídem | E5 componente `fuera_de_capacidad` | — |
| G04, G04b, K15 | E4 alterado; K15 sin minutos 30–59 | Todas `no_cumple`; `dominio_compatible_vacio: true`. K15 con `cobertura_completa: false` y certificados conservados. G04b con E1 `no_cumple` y `diagnostico_matematico` | E6 (PR 6) |
| G06, G06b, A21 | C1 (sintético) | MAQ `no_cumple` y PER `cumple` solo h1. G06b: EMPATE excluido exhaustivamente y E5 componente `cumple` (identificada frente a testigos). A21: con tolerancia 1, MAQ `cumple` | E6 (PR 6) |
| K21a/b/c, A06, A19 | C1, E4 original | E5 componente `parcial` con `testigos_no_excluidos`: testigo pendiente, en muestra, con subconjunto de observables o fallido. A19: `no_cumple` | E6 (PR 6) |
| G07, G08, K01, K02, K10, A13_pendiente | C2 (sintético; supuestos [2, 5] en la copia) | G07 `parcial`, porque el plan solo cubre la jornada 1. G08: certificado por vector, con las desviaciones 0/60/60, 60/0/60, 119/42/119 y 126/42/126. K01 `no_cumple`. K02 `cumple` «parámetros por jornada». K10 «en los puntos explorados» con `sin_supervivientes…: true`. A13 búsqueda incompleta | K02 atribución (PR 6) |
| K03, A07 | K03 (sin `pendientes`) | `no_evaluado` «no recibido». En A07, la rival certificada por el otro observable queda `no_cumple`. Sin dominio vacío | — |
| K05, K06, K12 | E4 original con etiquetas intercambiadas, reordenado y CRLF | E4 idéntico salvo el intercambio (R16). K06/K12 con su uso de R04a | E6 (PR 6) |
| K08, K18, A02, A22 | E4 original | PER `parcial` por pendiente; MAQ `cumple` con enumeración parcial; fallida con `SPEC008-OPERACION`; todo pendiente da `no_evaluado`, sin indicadores | E6 (PR 6) |
| K13 | E4 original, máscara parcial | MAQ `cumple` respecto de la máscara; minutos 30–59 fuera de alcance | — |
| K16 (adaptación, Q7) | E4 original | `rival_compatible: false`, `realizacion_compatible: true`, `dominio_compatible_vacio: false`; E5 componente `no_evaluado` | E6 (PR 6) |
| A01, A13_indeterminado, A23 (adaptaciones con MAQ) | A01 (filas incompletas) | `indeterminado` sin certificado no excluye; ni dominio vacío ni «sin supervivientes» | — |

| A08 | A08 (entradas distintas entre brazos) | E4 `fuera_de_capacidad` por limitación del ejecutor pareado, sin exclusión; E2 ya cubierta en el PR 4 | Cobertura pendiente |
| G12 | C6 | Sin E4 (estado inicial ≠ 0 no representable); E2 ya cubierta | Cobertura pendiente |

**Controles matemáticos añadidos:** dominio vacío por verdad vacía (sin vectores) da falso; enumeración marcada parcial con un vector indeterminado; certificado de una jornada conservado con otra jornada pendiente o fallida; E2 `no_cumple` no cambia el uso; `origenes` con una corrida rechazado por el contrato; indicador sin evidencia en el artefacto rechazado.

**Controles del plan de diagnóstico** (cada uno rechazado con su diagnóstico):

- dominio distinto del compromiso, vector omitido o duplicado, alcance distinto;
- modelo de la familia ausente o modelo ajeno a ella;
- modelo sin hipótesis no declarado testigo;
- plan de predicción con testigo, que sigue dando `SPEC006-PLAN`;
- perfil sin brazo en una fuente con dos brazos;
- intervención distinta de la del experimento;
- dos planes vigentes para una misma afirmación;
- valor fuera de su supuesto (`SPEC003-ORIGEN`).

**Contrato:** propuestas directas que violan cada invariante de 2.4, además de positivos.

**Regresiones acumuladas:** las 37 pruebas del PR 4, HX01–HX03, el validador (73), el oráculo byte a byte y la batería completa con PySD 3.15.0.

**Mutaciones:** unas 40 sobre el producto, entre ellas:

- existencial frente a universal;
- K15 (certificado con filas faltantes);
- «no recibido» frente a `parcial`;
- `muestra` tratada como exhaustiva;
- dominio vacío sin certificados o con pendientes;
- sin supervivientes por cobertura de filas;
- orden de R10;
- testigo con subconjunto de observables acreditado como compatible;
- `libres_por_jornada` tratado como compartido;
- flujo/estado desplazado un minuto;
- tolerancia ignorada;
- brazo intercambiado;
- plan de diagnóstico con extremos exigidos o con testigo admitido en predicción;
- invariantes del contrato.

## 5. Criterio de aceptación

- Todas las pruebas nuevas y acumuladas en verde, sin skips, con PySD 3.15.0.
- Las mutaciones, todas detectadas.
- El validador da 73 OK.
- El oráculo se reproduce byte a byte, sin cambios en `oraculo/`, en el expediente histórico ni en `main`.
- Coincidencia con `salidas.json` en los campos de E4 y E5 de los casos de la sección 4. Cualquier discrepancia material se informa antes de seguir.
- Medición desglosada (PySD, validación, persistencia, adjudicación) en el informe del PR.
- PR en borrador contra `propuesta-t0-t1`, sin fusionar hasta la autorización expresa del investigador. El PR 6 no comienza.
