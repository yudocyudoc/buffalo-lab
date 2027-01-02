# Prueba de Concepto: Transferencia del Contrato Matemático v1.2 al Caso C-02 (Abasto en OpenModelica)

**Rama:** `poc/transferencia-contrato-abasto` (creada desde `fix/contratacion-cierre-plazo-y-sin-modelo`)  
**Snapshot congelado de C-02:** `yudocyudoc/buffalo-modelico`, rama `c-02-abasto`, commit `f0688de834cda60bcd73e7c5d581cd1e2561d27f` (`Corrida nativa de C-02 sobre 9d76327`), verificado con SHA-256 en [`prototipos/transferencia_abasto/datos_c02/origen.json`](../prototipos/transferencia_abasto/datos_c02/origen.json).  
**Código del experimento:** [`prototipos/transferencia_abasto/abasto_c02.py`](../prototipos/transferencia_abasto/abasto_c02.py), [`prototipos/transferencia_abasto/evaluar_c02.py`](../prototipos/transferencia_abasto/evaluar_c02.py)  
**Batería de pruebas:** [`tests/test_transferencia_abasto.py`](../tests/test_transferencia_abasto.py)

---

## 1. Reglas de disciplina científica cumplidas

1. **Intactos contrato v1.2 y contratación:** cero líneas modificadas en `prototipos/contratacion/`, `tests/test_contratacion.py`, `tests/test_contratacion_sdsc.py` ni `tests/test_buffalo_v0.py`. Las **101/101 pruebas existentes** siguen en verde.
2. **Importación directa sin generalización prematura:** se importan tal cual las primitivas matemáticas existentes de `prototipos.contratacion.decidir`; no se creó un nuevo decisor ni un núcleo matemático generalizado todavía.
3. **Cero reconstrucción de distribuciones desde `politicas.csv`:** los campos `venta_min`, `venta` y `venta_max` no se convierten en distribuciones probabilísticas artificiales.
4. **`prediccion_3.json` solo como descripción de experimento futuro:** jamás se usa como evidencia observada ni como contraste de enero 2025.
5. **Separación estricta:** Bloque A (evidencia real de SDSC/C-02, sin recomendación definitiva) está completamente aislado de Bloque B (pruebas matemáticas con valores explícitamente hipotéticos).
6. **Alcance del modelo de inventarios:** la caída de entradas de diciembre (`-22.2 %`) es exógena a `Abasto.mo` (`entorno.y[1]`) y **no** se utiliza como refutación del modelo de inventarios.
7. **Cero consumo de custodio y cero uso de semillas ciegas** (`5001+` / `6001+`).

---

## 2. Auditoría de reutilización vs. acoplamiento en `prototipos/contratacion/`

### Funciones importadas directamente sin cambios (`prototipos.contratacion.decidir`)
- `evalua_terminal(J, W, actual, costo_deshacer)` — ganancia esperada $G(a; W)$ y daño esperado de cola $D(a; W)$ sobre matrices arbitrarias `(K, A)`.
- `delta(J, W, permitidas, l_max, eps_cierre, actual, costo_deshacer)` — regla terminal única sujeta a $D(a; W) \le L_{\max}$ y admisibilidad operativa `permitidas`.
- `_delta_batch(...)` — evaluación vectorizada de `delta` sobre un lote de creencias posteriores.
- `log_verosimilitud_t(g_obs, mu, sigma, nu=10)` y `_log_t_batch(...)` — verosimilitud Student-$t_{10}$ sobre canales arbitrarios.
- `_normaliza_batch(lw_batch)` — normalización numéricamente estable de log-pesos.
- `_sortea_estados_crn(W_flat, S, rng)` — muestreo estratificado con números aleatorios comunes (CRN) para VOI.
- `umbral_sin_modelo(k_obs, nu, kappa)` — fórmula del umbral de discrepancia (pendiente de recalibración de dominio).

### Funciones acopladas a contratación (no reutilizables sin extraer adaptadores)
- `decidir.limite_perdida`, `decidir.epsilon_cierre`, `decidir.deshacer`: dependen de `negocio["costo_turno"]` y del prefijo `"contratar"`.
- `decidir.evaluar_canal`, `decidir.vale`, `decidir.valor_de_investigar`: asumen grilla `(M_op, Q)` y canales específicos de caja/barra (`tickets_pico`, `se_van`, `formados`, `pendientes`, `crono`).
- `modelos.*` y `clientes.*`: espacio paramétrico de baristas/caja y dinámica fija en clientes activos y espera recordada.
- `investigar.Investigacion`: orquestador acoplado al contrato `Negocio` de contratación.

---

## 3. Bloque A — Resultados con evidencia real de SDSC / C-02 (sin valores inventados)

### 3.1. Bloqueo por datos económicos faltantes
Al inspeccionar `modelo_politicas.csv` y `modelo_resultados.json`, `verificar_contrato_economico` confirma que C-02 exporta venta bruta y litros comprados/perdidos de leche, pero carece de `costo_leche_mxn_L`, `costo_avena_mxn_L`, `costo_cafe_mxn_kg`, `costo_vaso_mxn`, `margen_variable_sin_insumos_trazados` y `valoracion_inventario_remanente`.

- **Resultado:** `bloqueado = True`, `motivo = "faltan_costos_economicos"`, `recomendacion_definitiva = None`. El contrato rehúsa optimizar sobre venta bruta como si fuera ganancia neta.

### 3.2. Admisibilidad operativa de la API (`estado_final.json` + `modelo_politicas.csv`)
De las **390 políticas** exportadas en `modelo_politicas.csv` frente a `politicas_abasto = ["punto_factor", "meta_factor", "pan_factor"]` y la regla `tope >= punto`:

| Familia en `politicas.csv` | Total | Permitidas en API | No permitidas en API |
|---|---:|---:|---:|
| `todo junto` | 190 | **190** | 0 |
| `solo leche y avena` | 190 | **0** | 190 |
| `cada noche, solo lo que servirá` | 10 | **0** | 10 |
| **Total** | **390** | **190** | **200** |

Además, se verifica el rechazo explícito de planes `todo junto` con `tope < punto` (consistente con las 20 solicitudes rechazadas en `solicitudes.json`).

### 3.3. Inferencia bayesiana sobre los 4 rivales estructurales reales de 2024 (`rivales_historia`)
Evaluando con `decidir.log_verosimilitud_t` y `decidir._normaliza_batch` los 6 canales internos de inventario (`Días sin leche, %`, `Leche comprada`, `Leche perdida`, `Leche al cerrar`, `Días sin avena, %`, `Venta por día`, esta última con la dispersión relativa empírica de `venta_registros_entre_modelo` = `1.94 %`):

| Rival estructural (OpenModelica 2024) | Peso posterior | `z_max` |
|---|---:|---:|
| `Por edad, pide al cerrar` | **0.3333** | 1.25 |
| `Por edad, pide al abrir` | **0.3333** | 1.25 |
| `Por edad, pide cada 3 días` | **0.3333** | 1.25 |
| `Merma proporcional, pide al cerrar` | **8.09 × 10⁻³³** | 13.46 |

**Hallazgo real de identificabilidad:** la actualización bayesiana descarta decisivamente la estructura rival `Merma proporcional`, pero mantiene un empate exacto `1/3 - 1/3 - 1/3` entre las tres reglas por edad porque los registros observacionales de 2024 no las discriminan.

### 3.4. Contraste real de enero 2025 (`contraste`, sin usar `prediccion_3.json`)
Evaluando con `decidir.log_verosimilitud_t` los 3 modelos reales simulados para el cambio al `30 %` frente a los registros observados de enero 2025 (7 canales internos):

| Modelo real simulado (enero 2025 al 30 %) | Peso posterior | `z_max` |
|---|---:|---:|
| `Leche 48 L, avena 8.4 L` | 0.1913 | 1.28 |
| `Leche 52 L, avena 9.2 L` | 0.1913 | 1.28 |
| `Leche 55 L, avena 10.0 L` | **0.6173** | 0.96 |

El modelo con punto de reorden en `55 L / 10.0 L` concentra `61.7 %` del peso posterior porque predice `0.0 %` días sin leche y `15.79 L/d` comprados (frente a `0.0 %` y `16.03 L/d` observados), mientras `48 L` y `52 L` predijeron `3.85 %` días sin leche.

### 3.5. Descripción del experimento futuro congelado (`prediccion_3.json`)
Se lee únicamente como especificación de un experimento futuro **NO ejecutado** (`estado = "CONGELADA, SIN EJECUTAR"`, plan `0.40/0.40` del `2025-01-31` al `2025-02-27`). Sus rangos de venta por persona se solapan entre `0.40` (`[55.2, 65.7]`) y `0.30` (`[53.8, 64.4]`), pero **no se puede calcular su VOI real todavía** (`puede_calcular_voi_real_hoy = False`) sin trayectorias acopladas por mundo/política, costos unitarios y modelo de ruido calibrado.

### 3.6. Caracterización de `sin_modelo` en canales internos de inventarios (pendiente de recalibración)
Usando únicamente canales internos de `Abasto.mo` (excluyendo entradas exógenas) y el umbral heredado de contratación (`z_adm = 4.26` para $k=6$, `4.36` para $k=7$):

| Escala aplicada a `sigma` | Historia 2024: mejor `z_max` | Historia 2024: `Merma prop.` `z_max` | ¿Dispararía `sin_modelo` (2024)? | Enero 2025: mejor `z_max` | ¿Dispararía `sin_modelo` (ene 2025)? |
|---|---:|---:|---|---:|---|
| `sigma × 0.25` | 5.02 | 53.83 | **Sí** (falso rechazo) | 3.85 | No |
| `sigma × 0.50` | 2.51 | 26.92 | No | 1.92 | No |
| `sigma × 1.00` | 1.25 | 13.46 | No | 0.96 | No |
| `sigma × 2.00` | 0.63 | 6.73 | No | 0.48 | No |

**Conclusión:** el umbral heredado de contratación depende directamente de la escala `sigma` asumida por canal. Antes de utilizar `sin_modelo` como criterio formal de validez en inventarios, es indispensable caracterizar empíricamente el ruido observacional de cada canal de inventario y recalibrar $(\nu, \kappa)$.

### 3.7. Auditoría de independencia y múltiple conteo de registros (Punto 1 de revisión)
Al inspeccionar cómo se construyen los indicadores de `C-02` (`codigo/analizar.py` y `Abasto.mo`), los 6/7 canales usados en las verosimilitudes **no son independientes**:

| Indicador | Tablas SDSC de origen | ¿Derivado algebraico / acoplado? |
|---|---|---|
| `Días sin leche, %` | `pos` | Define disponibilidad de lácteos desde POS; acoplado a venta diaria y uso de leche. |
| `Leche comprada, L por día` | `inventario` | Compras registradas; acoplada por balance de masa a merma y conteo al cierre. |
| `Leche perdida, L por día` | `inventario` + `pos` | **Sí (doble conteo):** no existe medición independiente de leche tirada; se calcula como `compra - lacteos * LB`. |
| `Leche al cerrar cuando hay, L` | `inventario` | Comparte tabla `inventario` (`conteo`) y balance de masa con `Leche comprada`. |
| `Días sin avena, %` | `pos` | Insumo distinto desde `pos`; comparte demanda agregada con leche y venta. |
| `Días sin café, %` | `inventario` | Insumo distinto desde conteos de `inventario`; acoplado al factor conjunto de abasto. |
| `Venta por día, MXN` | `pos` | **Acoplado (doble conteo):** sale de la misma tabla `pos` y en `Abasto.mo` cae `~49 %` en días sin leche. |

**Efecto cuantitativo del doble conteo:**
- **Historia 2024:** el desacuerdo de `Merma proporcional` se cuenta 5 veces en los canales de leche/venta (`z` entre `6.18` y `13.46`), inflando su peso posterior de `8.04 × 10⁻¹⁷` (3 canales menos redundantes: `Días sin leche`, `Leche comprada`, `Días sin avena`) hasta `8.09 × 10⁻³³` (6 canales). El rechazo estructural no cambia, pero la concentración numérica con 6 canales está inflada.
- **Contraste enero 2025:** el incremento total `ΔLL(55 L − 48/52 L) = +1.172` con 7 canales proviene casi íntegro de la misma diferencia de ~1 día sin leche (`Días sin leche`: `+0.837`, repetido en `Venta`: `+0.330`, `Leche comprada`: `+0.229` y `Leche perdida`: `+0.108`, parcialmente compensado por `Días sin avena`: `-0.316`). Al retirar los 3 canales más redundantes (`Leche perdida`, `Leche al cerrar`, `Venta`), `ΔLL` baja a `+0.750` y `P(55 L)` cae de **`0.617` a `0.514`**. Además, `Leche 48 L, avena 8.4 L` y `Leche 52 L, avena 9.2 L` producen salidas **bit a bit idénticas** en `contraste`.

### 3.8. Sensibilidad de los pesos posteriores a `sigma`, canales y priors (Punto 2 de revisión)

#### Historia 2024 (4 rivales estructurales)
| Configuración (`canales`, `sigma`, `prior`) | `al cerrar` | `al abrir` | `cada 3 días` | `Merma prop.` |
|---|---:|---:|---:|---:|
| 6 canales, `sigma × 1.0`, uniforme | 0.3333 | 0.3333 | 0.3333 | `8.09 × 10⁻³³` |
| 6 canales, `sigma × 4.0`, uniforme | 0.3333 | 0.3333 | 0.3333 | `1.53 × 10⁻⁷` |
| 3 menos redundantes, `sigma × 1.0`, uniforme | 0.3333 | 0.3333 | 0.3333 | `8.04 × 10⁻¹⁷` |
| 3 menos redundantes, `sigma × 4.0`, uniforme | 0.3332 | 0.3332 | 0.3332 | `3.16 × 10⁻⁴` |
| 1 solo canal (`Días sin leche`), `sigma × 4.0`, uniforme | 0.3285 | 0.3285 | 0.3285 | `1.45 × 10⁻²` |
| 3 menos redundantes, `sigma × 2.0`, prior `0.99` a `Merma prop.` | 0.3300 | 0.3300 | 0.3400 | `1.17 × 10⁻⁶` |
| 3 menos redundantes, `sigma × 1.0`, prior `[0.60, 0.20, 0.10, 0.10]` | **0.6667** | **0.2222** | **0.1111** | `2.68 × 10⁻¹⁷` |

#### Contraste enero 2025 (`48 L`, `52 L`, `55 L`)
| Configuración (`canales`, `sigma`, `prior`) | `48 L / 8.4 L` | `52 L / 9.2 L` | `55 L / 10.0 L` |
|---|---:|---:|---:|
| 7 canales, `sigma × 0.5`, uniforme | 0.0197 | 0.0197 | **0.9606** |
| 7 canales, `sigma × 1.0`, uniforme | 0.1913 | 0.1913 | **0.6173** |
| 7 canales, `sigma × 2.0`, uniforme | 0.2973 | 0.2973 | 0.4053 |
| 7 canales, `sigma × 4.0`, uniforme | 0.3245 | 0.3245 | 0.3510 |
| 4 menos redundantes, `sigma × 1.0`, uniforme | 0.2429 | 0.2429 | 0.5142 |
| 4 menos redundantes, `sigma × 2.0`, uniforme | 0.3105 | 0.3105 | 0.3789 |
| 3 sin `Días sin leche`, `sigma × 1.0`, uniforme | **0.3429** | **0.3429** | 0.3143 |
| 7 canales, `sigma × 1.0`, prior `[0.45, 0.45, 0.10]` | **0.3681** | **0.3681** | 0.2639 |
| 4 menos redundantes, `sigma × 1.0`, prior `[0.45, 0.45, 0.10]` | **0.4048** | **0.4048** | 0.1904 |
| 4 menos redundantes, `sigma × 1.0`, 2 regímenes `50/50` (`[0.25, 0.25, 0.50]`) | 0.1604 | 0.1604 | **0.6792** |

**Separación explícita de conclusiones:**
- **Conclusiones robustas (permanecen ante cambios de `sigma`, prior y eliminación de redundancia):**
  1. En 2024, el descarte de `Merma proporcional, pide al cerrar` es robusto incluso con 1 solo canal a `sigma × 4` o con prior `0.99` a su favor (`P <= 0.015`).
  2. En 2024, la no identificabilidad entre los 3 rivales por edad (`al cerrar`, `al abrir`, `cada 3 días`) es exacta e invariante: su posterior relativo siempre reproduce exactamente el prior normalizado dentro del subespacio por edad.
- **Conclusiones dependientes de supuestos (no deben tratarse como identificación firme):**
  1. En enero 2025, la ventaja de `Leche 55 L, avena 10.0 L` depende fuertemente de `sigma` (`0.961 → 0.351`), del doble conteo entre canales (`0.617 → 0.514`), de incluir `Días sin leche` (sin él se invierte a `0.314`) y del prior (cae a `0.190` con `[0.45, 0.45, 0.10]`).
  2. Al ser `48 L` y `52 L` idénticos en `contraste`, un prior uniforme sobre los 3 puntos otorga implícitamente peso previo 2:1 al régimen `48–52 L` frente a `55 L`. Enero 2025 **no identifica de manera robusta** el punto exacto de reorden entre `48–52 L` y `55 L`.

---

## 4. Bloque B — Pruebas matemáticas controladas con valores hipotéticos (`es_recomendacion_real = False`)

> **Aviso explícito:** todos los valores económicos y pesos de este bloque son **hipotéticos** y sirven exclusivamente para comprobar propiedades matemáticas de las funciones importadas de `decidir.py`. No constituyen ninguna recomendación real para C-02.

1. **Venta ≠ ganancia y respeto estricto de `permitidas` (`decidir.delta`, `K = 1` puntual, sin reconstruir distribuciones):**
   - Supuestos hipotéticos: `margen_sin_leche = 0.30`, `costo_leche = 32 MXN/L`, `costo_avena = 42 MXN/L`, `H = 90 d`, `actual = todo_40`, `L_max = 10,000`, `eps = 1,500`.
   - Si se optimizara **venta bruta** dentro de la API, ganaría `todo_45` (`+$11,914` en venta sobre `todo_40`) y `todo_50` también superaría a `todo_40` (`+$8,324`).
   - Al evaluar **beneficio neto $J$** (sin doble conteo de merma, descontando `costo_leche * comprada`), `todo_45` pierde `-$1,876` y `todo_50` pierde `-$7,805`, mientras `delta` elige `todo_35` (`+$1,868`, `D = 0`).
   - Aunque `solo_util_28_8` (`+$24,599`) y `solo_leche_avena_30` (`+$16,102`) dominan completamente, `delta` **nunca** las selecciona cuando `permitidas` refleja la API actual (brecha hipotética de API: `+$22,731`).

2. **Límite único de riesgo `D(a; W) <= L_max` (`decidir.delta`):**
   - Supuestos hipotéticos: dos regímenes de costo/margen (`[0.55, 0.45]`), comparando `todo_30` vs `todo_40` (`H = 90 d`, `L_max = 1,200`, `eps = 500`).
   - `todo_40` tiene ganancia esperada positiva `G = +$2,438 > eps` (sin límite de riesgo `delta` la elegiría), pero su daño esperado de cola es `D = $2,631 > L_max = $1,200`, por lo que `delta` la rechaza y conserva `todo_30`.

3. **Propiedades de VOI con primitivas CRN de `decidir.py`:**
   - Sobre el mismo par de regímenes hipotéticos (`S = 512`, `costo_investigacion = $200`):
     - **Señal discriminante del costo de leche** (`mu = [22, 38]`, `sigma = 1.0`): `VOI_bruto = +$5,058`, `VOI_neto = +$4,858`, cambia la decisión en `54.9 %` de los sorteos.
     - **Canal de ruido puro** (`mu = [0, 0]`, `sigma = 10.0`): `VOI_bruto = $0.00` (no negativo), `VOI_neto = -$200.00`, `0.0 %` cambios de decisión.

---

## 5. Clasificación formal de cierre

### 5.1. Separación explícita en tres niveles (Punto 3 de revisión)

1. **Reutilización matemática demostrada:**
   - Importación directa sin cambios de las 8 primitivas puras de `prototipos.contratacion.decidir`.
   - Aplicación de restricciones operativas (`permitidas`) sobre las 390 políticas reales de `C-02` y `estado_final.json`.
   - Bloqueo económico real al faltar costos unitarios y margen en `C-02`.
   - Preservación intacta de `prototipos/contratacion/` y de las 101 pruebas existentes.
2. **Transferencia estadística pendiente:**
   - Manejo de dependencia y covarianza entre canales derivados de las mismas tablas (`pos`, `inventario`) para evitar doble conteo en la log-verosimilitud.
   - Caracterización empírica del ruido observacional por canal en inventarios y recalibración formal de `sin_modelo` (sin recalibración arbitraria).
   - Exportación desde OpenModelica de trayectorias acopladas por mundo/política (para VOI real en experimentos como `prediccion_3.json`) y encadenamiento de estado inicial/final para continuidad dinámica.
3. **Propiedades verificadas únicamente con valores hipotéticos:**
   - Distinción venta bruta vs. ganancia neta sin doble conteo de merma (`delta` con costos hipotéticos).
   - Bloqueo de acción con $G > 0$ cuando $D(a; W) > L_{\max}$ (`delta` en regímenes hipotéticos).
   - Comportamiento de VOI por CRN (positivo con señal discriminante, nulo con ruido puro).

### 5.2. Estado de los 8 criterios de `testing_01.md`

| # | Criterio (`testing_01.md`) | Estado | Justificación |
|---:|---|---|---|
| 1 | **Independencia del dominio** | **Demostrado** | 8 funciones matemáticas puras de `decidir.py` se importaron y ejecutaron sin cambios y sin referencias a baristas ni filas. |
| 2 | **Consistencia económica (venta ≠ ganancia)** | **Parcialmente demostrado** | Bloqueo real demostrado al faltar costos en C-02 y distinción venta vs. ganancia verificada solo con valores hipotéticos; faltan costos reales, compras totales de avena/café/vasos y valoración de inventario remanente. |
| 3 | **Incertidumbre (mundos y parámetros)** | **Parcialmente demostrado** | Inferencia bayesiana robusta en 2024 (descarte de `Merma proporcional` y no identificabilidad por edad), pero en enero 2025 sensible a `sigma`, doble conteo y prior; faltan trayectorias acopladas por escenario `(m, a)` y tratamiento de dependencia entre canales. |
| 4 | **Continuidad dinámica entre intervenciones** | **Pendiente por falta de información** | `politicas.csv` solo contiene promedios estacionarios; requiere simulaciones encadenadas de `Abasto.mo` con estado final exportado e inyectado como estado inicial de la etapa siguiente. |
| 5 | **Evidencia insuficiente (bloqueo y `sin_modelo`)** | **Parcialmente demostrado** | Bloqueo por datos económicos faltantes demostrado con evidencia real; `sin_modelo` caracterizado en canales internos de inventario, pero **pendiente de recalibración** de ruido observacional y $(\nu, \kappa)$. |
| 6 | **Valor de la información (VOI)** | **Parcialmente demostrado** | Propiedades y mecánica CRN verificadas solo en escenarios hipotéticos; pendiente de evaluar en el experimento real `prediccion_3.json` cuando existan trayectorias acopladas y costos reales. |
| 7 | **Restricciones operativas (`permitidas`)** | **Demostrado** | Regla exacta de la API verificada sobre las 390 políticas de `politicas.csv` y cumplimiento estricto de `permitidas` comprobado en `decidir.delta`. |
| 8 | **Verificación (preservación de contratación)** | **Demostrado** | 0 líneas modificadas en `prototipos/contratacion/`; 101/101 pruebas existentes + 14/14 pruebas nuevas de transferencia en verde. |

**Resumen:** **3 demostrados**, **4 parcialmente demostrados**, **1 pendiente por falta de información**.

---

## 6. Contrato de datos requerido desde OpenModelica / SDSC para cerrar los criterios pendientes

Para cerrar los 4 criterios parciales y el criterio pendiente **sin inventar parámetros ni reconstruir distribuciones**, OpenModelica y SDSC necesitarían entregar exactamente estos cuatro artefactos:

### 6.1. Trayectorias acopladas por escenario y política (`escenarios_abasto.parquet` / `.csv`)
En lugar de promedios agregados con `venta_min` / `venta_max`, una fila por `(mundo_id, politica_id, etapa_id)` (o diaria por `dia`) con números aleatorios/entradas comunes (CRN) entre políticas para el mismo `mundo_id`:
- Identificadores: `mundo_id`, `rival_estructural` (ej. `edad_cerrar`, `edad_abrir`, `edad_cada_3d`), `parametros_mundo` (`punto_leche`, `punto_avena`, `demora_*`, `factor_gente`), `politica_id`, `permitida_api`, `dias_etapa`.
- Flujos físicos acumulados del horizonte (para **todos** los insumos, sin omitir compras):
  - `venta_mxn` (o bebidas vendidas por categoría × precio),
  - `leche_comprada_L`, `leche_usada_L`, `leche_caducada_L`,
  - `avena_comprada_L`, `avena_usada_L`, `avena_caducada_L`,
  - `cafe_comprado_kg`, `cafe_usado_kg`,
  - `vasos_comprados_pza`, `vasos_usados_pza`,
  - `dias_sin_leche`, `dias_sin_avena`, `dias_sin_cafe`.
- Identidad de balance verificable por fila: `cuadre_max_abs <= 1e-6`.

### 6.2. Vector de estado dinámico para continuidad entre etapas (`estado_t.json`)
Para demostrar el criterio #4 (continuidad de inventarios y pedidos en tránsito entre una etapa de $R$ días y la etapa siguiente de $H - R$ días, propiedad de semigrupo `Abasto(H) == Abasto(R) + Abasto(H-R | estado_R)`):
- Por cada insumo $i \in \{\text{leche}, \text{avena}, \text{cafe}, \text{vasos}\}$:
  - `hoy_i` (inventario fresco al corte),
  - `ayer_i` (inventario de ayer al corte, si perecedero),
  - `en_transito_manana_i` (`manana` en `Abasto.mo`),
  - `en_transito_pasado_i` (`pasado` en `Abasto.mo`),
  - `dia_ciclo_i` (fase para políticas periódicas cada $k$ días).
- Mecanismo en `Abasto.mo` / script `.mos` para inicializar una corrida desde `estado_t.json` y exportar `estado_t_mas_R.json`.

### 6.3. Parámetros económicos y valoración de inventario remanente (`economia_abasto.json`)
Para levantar el bloqueo económico y calcular $J(a, \theta)$ real sin doble conteo de merma:
- Costos unitarios (o rangos/evidencia de facturas si son inciertos): `costo_leche_mxn_L`, `costo_avena_mxn_L`, `costo_cafe_mxn_kg`, `costo_vaso_mxn`.
- Costo variable del resto de insumos no modelados (o `margen_variable_sin_insumos_trazados` por categoría de bebida/comida).
- Costo operativo / administrativo de cambiar o revertir política (`costo_implementar`, `costo_deshacer`) y costos de disposición si existen.
- Regla de valoración del inventario remanente al final del horizonte $T$ (inventario útil `hoy_i` + pedidos ya pagados en tránsito `manana_i + pasado_i`, excluyendo lo que caduca la noche $T$).
- Escala de riesgo aceptable del negocio $L_{\max}$ y umbral de materialidad $\varepsilon_{\text{cierre}}$ expresados en MXN del problema de abasto (sin depender de `costo_turno`).

### 6.4. Canales de observación y caracterización del ruido (`observacion_abasto.json`)
Para calcular VOI real sobre experimentos futuros (como `prediccion_3.json`) y recalibrar `sin_modelo`:
- Mapeo explícito entre realidad física de `Abasto.mo` y registros administrativos/físicos disponibles en SDSC (`inventario`, `pedidos_insumos`, `pos`, `cortes`, `muestra_surtido`), separando inventario real vs. conteo registrado y merma real vs. merma registrada.
- Dispersión empírica por canal en ventanas de 7, 14 y 28 días (análoga a `venta_registros_entre_modelo` pero extendida a `leche_comprada`, `leche_perdida`, `dias_sin_leche`, `dias_sin_cafe`, `dias_sin_avena`) para calibrar $(\nu, \kappa)$ y medir la tasa empírica de falsos positivos de `sin_modelo` sobre corridas simuladas bajo el modelo correcto.
