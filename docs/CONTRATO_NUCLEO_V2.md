# Núcleo Matemático Desacoplado del Contrato Buffalo (`buffalo/contrato/`) — Rama `feat/contrato-nucleo-v2`

**Rama:** `feat/contrato-nucleo-v2` (derivada de `poc/transferencia-contrato-campana@f8afcb6`)  
**Estado:** Convergencia completada en el orden aprobado por Carbón (**Paso 1 → Paso 1.5 → Paso 3 → Paso 2**):
1. **Paso 1 (`9b1a889`):** extracción pura de [`buffalo/contrato/`](../buffalo/contrato/) sin acoplamiento a contratación y con las 4 correcciones empíricas de C-02 y campaña.
2. **Paso 1.5 (`0030e32`):** correcciones estadísticas y quirúrgicas de la auditoría de Carbón (Boole en `sin_modelo`, coherencia bayesiana estricta en `eig`, todos los padres en `derivado_de`, `costo_deshacer` en Savage/`argmax` y dos cotas cerradas exactas sobre todo el $N$-símplex $\Delta^{N-1}$).
3. **Paso 3 (`8e4f020`):** [`prototipos/contratacion/decidir.py`](../prototipos/contratacion/decidir.py) elimina sus 7 definiciones duplicadas y re-exporta directamente desde [`buffalo/contrato/primitivas.py`](../buffalo/contrato/primitivas.py) (con `umbral_sin_modelo` delegando a [`umbral_sin_modelo_dominio`](../buffalo/contrato/sin_modelo.py)), verificando **101/101 pruebas de contratación en verde**.
4. **Paso 2 (commit actual):** [`prototipos/transferencia_abasto/abasto_c02.py`](../prototipos/transferencia_abasto/abasto_c02.py) y [`prototipos/transferencia_campana/`](../prototipos/transferencia_campana/) importan directamente de `buffalo.contrato` preservando identidad de objeto (`is`) con `decidir.py` y exponiendo [`evaluar_sin_W`](../buffalo/contrato/incertidumbre_profunda.py) en [`evaluador.py`](../prototipos/transferencia_campana/evaluador.py).

---

## 1. Mapa de módulos del núcleo (`buffalo/contrato/`)

| Punto resuelto | Módulo | Capacidad e invariantes verificados |
|---|---|---|
| **Punto 5:** fuente única de verdad | [`buffalo/contrato/primitivas.py`](../buffalo/contrato/primitivas.py) | `log_verosimilitud_t`, `log_t_batch`, `normaliza_batch`, `sortea_estados_crn`, `evalua_terminal`, `delta`, `delta_batch`, `entropia_bits`. **0 imports** de `prototipos/`; misma identidad de objeto (`is`) compartida entre contratación, abasto y campaña. |
| **Punto 1:** EIG epistémico coherente | [`buffalo/contrato/eig.py`](../buffalo/contrato/eig.py) | `eig_experimento` y `comparar_disenos_eig`: $I(M; Y \mid d)$ en bits vía CRN + Student-$t$, **sin costos** (`es_valor_economico = False`), marginalización de nuisance (`grupos_mecanismo`), **exige estrictamente** `modo_fuente_compartida="bloquear"`, `permitir_derivados=False` y `es_probabilidad=True` (bloquea `W = 1/N` por la puerta trasera). |
| **Punto 2:** regla contra doble conteo | [`buffalo/contrato/canales.py`](../buffalo/contrato/canales.py) | `CanalObservacion`, `auditar_canales`, `actualizar_pesos_canales`, `verificar_identificabilidad_empirica`: redundancia algebraica en `derivado_de` exige **todos los padres presentes** (solapamiento parcial se reporta sin descartar señal nueva), bloquea fuentes compartidas por defecto o pondera por bloque `1 / n_f` (`ponderar_bloque`), excluye `exogeno` y detecta pares indistinguibles (`48L` vs `52L`). |
| **Punto 3:** incertidumbre profunda sin `W` | [`buffalo/contrato/incertidumbre_profunda.py`](../buffalo/contrato/incertidumbre_profunda.py) | `evaluar_sin_W`, `frontera_binaria_contrato` y `cotas_simplex_contrato`: tabla puntual con `J_neto` (descontando `costo_deshacer` en `argmax` y Savage cuando `actual != 0`), dominancia, Wald, Savage, fronteras binarias y **dos cotas cerradas exactas sobre todo $\Delta^{N-1}$** (necesaria y suficiente robusta, sin solver externo). |
| **Punto 4:** `sin_modelo` por alcance y dominio | [`buffalo/contrato/sin_modelo.py`](../buffalo/contrato/sin_modelo.py) | `umbral_sin_modelo_dominio`, `calibrar_factor_sin_modelo`, `evaluar_sin_modelo`: Bonferroni sobre `k_bonferroni = len(activos)` (desigualdad de Boole válida bajo cualquier correlación), hook opcional `refinar_hipotesis_fn` para mallas discretas, separación estricta `interno`/`exogeno` y calibración declarada por dominio. |

---

## 2. Cotas cerradas sobre todo el $N$-símplex $\Delta^{5}$ (campaña CI, dueño sintético `A1`)

Sobre las 6 realizaciones no nulas de CI (`53289103243`, `B = 10,000`, `L_max = 2,000`, `epsilon = 250`, `es_probabilidad = False`):
- **Wald (maximin `ΔJ`):** `A0` (`0.00` vs `-10,745.62` en `Bajo`).
- **Savage (minimax arrepentimiento):** `A0` (`8,678.90` en `Alto` vs `10,745.62` de `A1` en `Bajo`).
- **Cota necesaria exacta sobre todo $\Delta^5$:** `p_favorable_necesaria_min = 7.64 %` (ninguna creencia en $\Delta^5$ con menos de `7.64 %` en favorables puede aprobar `A1`).
- **Cota suficiente robusta sobre todo $\Delta^5$:** `suficiente_en_simplex = False` porque `MedioVida2` (`+43.42 < 250`) es favorable no material; sobre el subconjunto favorable material (`Alto`), `p_material_suficiente_min = 81.39 %` (toda creencia con `>= 81.39 %` en `Alto` satisface simultáneamente `G >= 250` y `D <= 2,000`, verificado sobre 5,000 sorteos Dirichlet en $\Delta^5$).
- **Frontera binaria `Bajo` vs `Alto`:** `p*_ganancia = 56.61 %`, `p*_riesgo = 81.39 %` → intervalo de veto por riesgo `[56.61 %, 81.39 %)`.

---

## 3. Verificación completa de suites (147/147 pruebas en verde)

- **Núcleo desacoplado (`tests.test_contrato_nucleo`):** **14/14 OK** (0 warnings) — incluye identidad `is` entre `buffalo.contrato`, `decidir.py`, `transferencia_abasto` y `transferencia_campana`, AST cero-acoplamiento hacia `prototipos.contratacion` en `buffalo/contrato/` y `prototipos/transferencia_campana/`, verificación Monte Carlo de cotas $\Delta^{N-1}$, Boole `len(activos)`, hook `refinar_hipotesis_fn` y bloqueo `es_probabilidad=False` en EIG.
- **Campaña P0 (`tests.test_transferencia_campana`):** **18/18 OK** (0 warnings).
- **Abasto C-02 (`tests.test_transferencia_abasto`):** **14/14 OK** (0 warnings).
- **Contratación v1.2 + v0 (101/101 OK tras Paso 3):**
  - `tests.test_contratacion` (`Jornada`, `Decidir`, `ElBucleEntraEnLaDecision`): **50/50 OK**
  - `tests.test_contratacion.Ciclo`: **9/9 OK**
  - `tests.test_contratacion_sdsc`: **30/30 OK**
  - `tests.test_buffalo_v0`: **12/12 OK**
