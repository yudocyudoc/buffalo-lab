# Revisión Técnica para Carbón — Evolución del Contrato Matemático (v1.2 → Núcleo Desacoplado v2)

**Destinatario:** Carbón (autor del Contrato Matemático v1.2)  
**Repositorio y rama:** [`yudocyudoc/buffalo-lab`](https://github.com/yudocyudoc/buffalo-lab/tree/feat/contrato-nucleo-v2), rama `feat/contrato-nucleo-v2` (commit base `9b1a889`)  
**Estado de protección:** `prototipos/contratacion/` (101 pruebas v1.2), `prototipos/transferencia_abasto/` (14 pruebas), `prototipos/transferencia_campana/` (18 pruebas) y `tests/test_buffalo_v0.py` (12 pruebas) están **100 % intactos** (0 líneas modificadas).  
**Propósito de esta revisión:** Validar las **4 extensiones matemáticas** implementadas en el nuevo núcleo desacoplado [`buffalo/contrato/`](../buffalo/contrato/) **antes** de conectar los adaptadores de transferencia (Paso 2) y reemplazar las primitivas duplicadas en `prototipos/contratacion/decidir.py` (Paso 3).

---

## 1. Contexto empírico: qué pasó al sacar el contrato v1.2 fuera de contratación

Desde el cierre de v1.2 (`fix/contratacion-cierre-plazo-y-sin-modelo`, 101/101 pruebas en verde), el equipo probó transferir las primitivas puras de `decidir.py` a **dos dominios acoplados a OpenModelica** (`yudocyudoc/buffalo-modelico`), sin modificar v1.2 ni gastar avances de SDSC:

### Ejercicio A — Abasto de leche y avena (caso `C-02`, rama `poc/transferencia-contrato-abasto`)
- **Qué funcionó sin tocar una ecuación:** las 8 primitivas puras (`evalua_terminal`, `delta`, `_delta_batch`, `log_verosimilitud_t`, `_log_t_batch`, `_normaliza_batch`, `_sortea_estados_crn`, `umbral_sin_modelo`) corrieron directamente sobre las salidas de `Abasto.mo`.
- **Tres defectos/huecos detectados por auditoría empírica:**
  1. **Doble conteo en verosimilitudes:** al usar los 7 indicadores de C-02 como canales independientes, `Leche perdida` era algebraicamente derivada (`compra - lacteos * LB`) y `Venta` compartía tabla `pos` y causalidad con `Días sin leche`. En enero 2025, `ΔLL(55 L − 48/52 L)` caía de `+1.172` a `+0.750` y `P(55 L)` bajaba de **`0.617` a `0.514`** al quitar redundancia (además oscilaba `0.961 → 0.351` con `sigma × 0.5..4.0` y se invertía a `0.190` bajo prior `[0.45, 0.45, 0.10]`; y `48 L` vs `52 L` producían salidas **bit a bit idénticas**). En contraste, en 2024 el descarte de `Merma proporcional` (`P <= 0.015` incluso con 1 canal a `sigma × 4` o prior `0.99`) y el empate exacto `1/3` entre los 3 rivales por edad eran completamente robustos.
  2. **VOI bloqueado sin costos vs. necesidad de discriminar estructuras SD:** en C-02 faltan costos unitarios y márgenes, así que el VOI económico de v1.2 quedaba bloqueado; pero **antes** de tener costos sí era necesario responder qué variable o cambio de política (`0.30/0.30` vs `1.0/1.0`, marginalizando `leche.punto ∈ [0, 64] L`) discriminaba entre los 3 rivales estructurales (`al cerrar`, `al abrir`, `cada 3 días`).
  3. **`sin_modelo` heredado y alcance:** la constante `KAPPA_CAL = 1.65` de contratación no está calibrada para inventarios (con `sigma × 0.25` daba falso rechazo `z_max = 5.02 > 4.26`), y una caída exógena de entradas en diciembre (`-22.2 %`, variable externa a `Abasto.mo`) jamás debería disparar `sin_modelo = True` sobre el modelo de inventarios.

### Ejercicio B — Campaña comercial 28 días + dueño sintético (rama `poc/transferencia-contrato-campana`)
- **Validación física en streaming sobre CI real (`53289103243`, `1,412,250` filas, `191 MB`):** 7 tripletas `(A0, A1, A1+pan)`, `min_stock_global = -5.55 × 10⁻¹⁷`, `max_error_balance = 3.98 × 10⁻¹³`, control `Nulo` exacto (`0.0` en `2,690` comparaciones).
- **Qué aportó el adaptador contable P0 sobre flujos físicos ($J = R - \sum c_k (\text{compras}_k - \Delta I_k) - B - C_{\text{impl}} - O$):**
  - **Inversión de signo por $V_{\text{rem}}(I_T)$:** en las 4 realizaciones de `+10 %`, `A1` compra menos leche que `A0` (`-1.62` a `-2.32 L`), pero `Δstock_leche = -11.32 L` invierte el signo y revela un costo neto real de `+9.00` a `+9.69 L`. En `MedioVida2`, `Δcompras_pan = 0` pero `Δstock_pan = -13.75` corrige `c_pan*` de `10.21` a `11.85 MXN/pza`.
  - **Techo de café y días con `ΔR < 0`:** bajo `todo al 30 %`, la falta de café explica `142.49 / 152.54` bebidas incrementales no atendidas en `Medio` (`407.54 / 455.46` en `Alto`), provocando `6/28` días con `ΔR < 0` en `Medio` (peor día: `-1,157 MXN`) y `7/28` en `Alto` (`-3,176 MXN`), y haciendo que `c_pan*` empeore de `11.98` (`Medio`) a `10.97 MXN/pza` (`Alto`).
- **Hallazgo matemático clave del experimento con dueño sintético** (`c_pan=12, c_cafe=200, c_leche=28, c_avena=42, B=10,000, L_max=2,000, epsilon=250`, evaluando realización por realización con `W = [1.0]` sin inventar probabilidades sobre el ensemble EMA):

| Realización | `ΔJ(A1 − A0)` | `ΔJ(A1+pan − A0)` | `G(A1)` | `D(A1)` | `argmax J` | `delta` (negocio) | `delta` (API) |
|---|---:|---:|---:|---:|---|---|---|
| `Bajo` (`0 %`) | `-10,745.62` | `-11,961.34` | `-10,745.62` | `10,745.62` | `A0` | `A0` | `A0` |
| `Medio` (`+10 %`) | `-447.38` | `-449.04` | `-447.38` | `447.38` | `A0` | `A0` | `A0` |
| `Alto` (`+25 %`) | `+8,678.90` | `+8,572.02` | `+8,678.90` | `0.00` | `A1` | `A1` | `A0` |
| `MedioVida2` | `+43.42` | `+29.75` | `+43.42` | `0.00` | `A1` | **`A0`** (`< ε`) | `A0` |
| `MedioCarga` | `-1,156.47` | `-1,168.40` | `-1,156.47` | `1,156.47` | `A0` | `A0` | `A0` |
| `MedioSinRespaldo` | `-690.95` | `-509.51` | `-690.95` | `690.95` | `A0` | `A0` | `A0` |

  - **Defecto/vacío estructural descubierto (Punto 3):** bajo `W = [1.0]`, $G(a) = \Delta J(a)$ y $D(a) = \max(0, -\Delta J(a))$. Si $\Delta J > 0 \implies D = 0 \le L_{\max}$; si $\Delta J \le 0$, `argmax J` ya la descarta. **El límite de riesgo `D <= L_max` queda matemáticamente inactivo sin un `W` multiestado.** Al mismo tiempo, asignar `W = 1/N` sobre diseños EMA es inválido. Faltaba formalizar el modo **"sin `W` defendible"** del contrato.

---

## 2. Qué se implementó en `buffalo/contrato/` (ecuaciones exactas para auditar)

### 2.1. Extracción pura de primitivas v1.2 — [`buffalo/contrato/primitivas.py`](../buffalo/contrato/primitivas.py)
Se extrajeron sin dependencias a `prototipos/` (`0` imports verificado por AST) y con paridad `1e-13` frente a `decidir.py`:
- `log_verosimilitud_t`, `log_t_batch` ($\nu = 10$ por defecto, omitiendo solo la constante en $\nu$), `normaliza_batch`, `sortea_estados_crn`, `evalua_terminal`, `delta`, `delta_batch` y `entropia_bits`.

### 2.2. EIG epistémico separado de VOI económico — [`buffalo/contrato/eig.py`](../buffalo/contrato/eig.py)
Para un diseño candidato $d$ con canales predictivos $\{(\mu_{c,k}, \sigma_{c,k}, \nu_c, \omega_c)\}$ y una partición opcional de partículas $k \in \{1,\dots,K\}$ en mecanismos rivales $m(k) \in \{1,\dots,R\}$ (`grupos_mecanismo`):
1. Se sortean $S$ estados $k_s \sim W_{\text{prior}}$ vía CRN (`sortea_estados_crn`).
2. Se generan observaciones predictivas coherentes con la verosimilitud del contrato:
   $$y_c^{(s)} = \mu_{c, k_s} + \sigma_{c, k_s}\, t_{\nu_c}^{(s,c)}, \qquad t_{\nu_c}^{(s,c)} \sim t_{\nu_c}.$$
3. Se actualiza el log-peso ponderado por la auditoría de canales:
   $$\log w_k^{(s)} = \log W_{\text{prior}, k} + \sum_{c \in \mathcal{C}_{\text{act}}} \omega_c \log p_t(y_c^{(s)} \mid \mu_{c,k}, \sigma_{c,k}, \nu_c)$$
   y se normaliza a $W_{\text{post}}^{(s)}$.
4. Se marginalizan los parámetros de molestia sumando por mecanismo rival $\pi_{\text{post}}^{(s)}(r) = \sum_{k : m(k)=r} W_{\text{post},k}^{(s)}$ y se estima la información mutua en bits:
   $$\widehat{\mathrm{EIG}}(d) = H_2(\pi_{\text{prior}}) - \frac{1}{S}\sum_{s=1}^{S} H_2\!\left(\pi_{\text{post}}^{(s)}\right), \qquad \mathrm{SE}_{\text{MC}} = \frac{\mathrm{sd}\big(H_2(\pi_{\text{prior}}) - H_2(\pi_{\text{post}}^{(s)})\big)}{\sqrt{S}}.$$
- **Propiedad clave:** `es_valor_economico = False` (no usa $J$ ni costos), y un canal que identifica solo un parámetro de molestia sin separar $M$ produce $\mathrm{EIG} \approx 0$ bits.

### 2.3. Regla contra doble conteo de evidencia — [`buffalo/contrato/canales.py`](../buffalo/contrato/canales.py)
Cada canal declara `(nombre, g_obs, mu, sigma, fuente, alcance ∈ {"interno","exogeno"}, derivado_de, nu)`:
- Los canales `exogeno` nunca entran a la verosimilitud interna.
- Si un canal interno tiene `derivado_de` que solapa con otro canal interno activo:
  - en `modo_fuente_compartida = "bloquear"` (default estricto) lanza `ErrorCanalesNoOrtogonales`;
  - en `"ponderar_bloque"` se excluye automáticamente (`peso = 0`).
- Si $n_f > 1$ canales internos activos comparten la misma `fuente` $f$ (p. ej. `venta` y `dias_sin_leche` en `pos`):
  - `"bloquear"` lanza `ErrorCanalesNoOrtogonales`;
  - `"ponderar_bloque"` aplica verosimilitud compuesta con peso $\omega_c = 1 / n_f$, acotando a `1.0` el aporte total de la fuente $f$ y definiendo grados de libertad efectivos $k_{\text{ef}} = \sum_{c \in \mathcal{C}_{\text{act}}} \omega_c$.
- Incluye `verificar_identificabilidad_empirica`, que reporta pares de hipótesis $(i, j)$ con $\max_c |\mu_{c,i} - \mu_{c,j}| \le \text{tol}$ (detectando explícitamente `48L` vs `52L` en C-02).

### 2.4. Modo formal de incertidumbre profunda ("sin `W` defendible") — [`buffalo/contrato/incertidumbre_profunda.py`](../buffalo/contrato/incertidumbre_profunda.py)
Cuando no existe un `W` empíricamente sustentado (`es_probabilidad = False`, `riesgo_D_activo_puntualmente = False`), `evaluar_sin_W` entrega:
1. Tabla puntual por realización (`J`, `ΔJ`, `argmax J` y `delta` con `eps_cierre` y `permitidas`).
2. Dominancia estricta y débil entre acciones permitidas.
3. Criterios clásicos libres de probabilidad: **Wald (maximin `ΔJ`)** y **Savage (minimax arrepentimiento)**.
4. **Frontera binaria analítica** (`frontera_binaria_contrato`) para cada par `(adverso con ΔJ_- < 0, favorable con ΔJ_+ > 0)` bajo mezcla $(1-p, p)$:
   $$p^*_{\text{ganancia}} = \frac{\varepsilon - \Delta J_-}{\Delta J_+ - \Delta J_-}, \qquad p^*_{\text{riesgo}} = \max\!\left(0,\; 1 - \frac{L_{\max}}{-\Delta J_-}\right), \qquad p^*_{\text{contrato}} = \max(p^*_{\text{ganancia}},\, p^*_{\text{riesgo}}).$$
   - Si $p^*_{\text{riesgo}} > p^*_{\text{ganancia}}$, identifica explícitamente el intervalo $[p^*_{\text{ganancia}},\, p^*_{\text{riesgo}})$ donde una acción tiene ganancia esperada material ($G \ge \varepsilon$) pero `delta` la veta por exceder $L_{\max}$.
   - **Resultado concreto en el dueño sintético de campaña (`A1` en `Bajo` vs `Alto`, $L_{\max}=2{,}000$, $\varepsilon=250$):**
     - Wald = `A0`, Savage = `A0` (`max regret = 8,678.90` en `Alto` vs `10,745.62` de `A1` en `Bajo`).
     - $p^*_{\text{ganancia}} = 56.61\%$, $p^*_{\text{riesgo}} = 81.39\%$ → en $[56.61\%, 81.39\%)$ el riesgo veta `A1` pese a $G > \varepsilon$ (verificado directamente con `delta` en `p = 0.70` → `A0` y `p = 0.85` → `A1`).

### 2.5. `sin_modelo` por alcance y calibración de dominio — [`buffalo/contrato/sin_modelo.py`](../buffalo/contrato/sin_modelo.py)
- Umbral Bonferroni sobre canales internos efectivos:
  $$Z_{\text{adm}}(k_{\text{ef}}) = F_{t_\nu}^{-1}\!\left(1 - \frac{\alpha}{2 \cdot \max(k_{\text{ef}}, 1)}\right) \cdot \text{factor\_calibracion}.$$
- `factor_calibracion` arranca en `1.0` con `estatus_calibracion = "TEORICO_NO_CALIBRADO_EN_DOMINIO"` (nunca hereda `KAPPA_CAL = 1.65` de contratación).
- `calibrar_factor_sin_modelo(z_max_nulo, k_ef, ...)` calibra el factor a partir de simulaciones nulas del propio modelo de observación del dominio (`max(z_emp / z_teorico, 1.0)`).
- Los canales `alcance = "exogeno"` nunca activan `sin_modelo = True`; se reportan en `alertas_exogenas` con `refuta_modelo_interno = False`.

---

## 3. Verificación automatizada actual (`feat/contrato-nucleo-v2`)

- [`tests/test_contrato_nucleo.py`](../tests/test_contrato_nucleo.py): **10/10 OK** (0 warnings) — paridad `1e-13` con `decidir.py`, AST sin imports de `prototipos/`, doble conteo C-02, choque exógeno en `sin_modelo`, calibración empírica, EIG con nuisance, fronteras binarias sobre las 6 realizaciones reales de CI.
- Regresiones intactas: `test_transferencia_campana` (**18/18**), `test_transferencia_abasto` (**14/14**), `test_buffalo_v0` (**12/12**), y **0 líneas tocadas** en `prototipos/` ni `tests/test_contratacion*.py` (101/101).

---

## 4. Preguntas concretas para Carbón (decisiones antes de Paso 2 y Paso 3)

Solicitamos dictamen técnico puntual (aprobar, corregir fórmula o restringir invariante) sobre estos **5 puntos**:

1. **Verosimilitud compuesta por bloque (`canales.py`):**  
   Cuando dos canales internos comparten `fuente` (p. ej. `venta` y `dias_sin_leche` en `pos`), ¿apruebas el modo `"ponderar_bloque"` ($\omega_c = 1/n_f$) como cota conservadora alternativa al modo estricto `"bloquear"`, o prefieres que el contrato prohíba totalmente fuentes compartidas salvo que se declare una matriz de covarianza multivariada (Student-$t$ multivariada)?
2. **Consistencia estadística de `eig.py` bajo verosimilitud compuesta:**  
   En `eig.py`, si un diseño usa `ponderar_bloque` ($\omega_c < 1$), las muestras predictivas $y_c^{(s)}$ todavía se simulan independientes por canal mientras la actualización posterior usa pesos $\omega_c$. ¿Debería `eig.py` **prohibir siempre** fuentes compartidas (solo `modo_fuente_compartida = "bloquear"`) para garantizar que el generador predictivo coincida exactamente con la verosimilitud y preservar $\mathrm{EIG} \ge 0$ teóricamente exacto?
3. **Acoplamiento futuro entre EIG epistémico y VOI económico:**  
   En la arquitectura OpenModelica + Contrato, ¿qué criterio formal propones para decidir cuándo operar en modo **EIG** (identificar mecanismos rivales sin costos o con incertidumbre estructural alta) y cuándo pasar a **VOI económico + `delta`** (cuando los costos están declarados y $J$ es evaluable)?
4. **Cobertura del modo sin `W` (`incertidumbre_profunda.py`):**  
   ¿Son suficientes dominancia + Wald + Savage + fronteras binarias $(p^*_{\text{ganancia}}, p^*_{\text{riesgo}})$ como especificación formal cuando no existe `W` defendible, o conviene añadir un invariante sobre combinaciones convexas de $>2$ realizaciones (p. ej. mínima masa total sobre realizaciones favorables requerida en el simplex completo para satisfacer simultáneamente $G \ge \varepsilon$ y $D \le L_{\max}$)?
5. **Calibración de `sin_modelo` (`sin_modelo.py`) y migración Paso 2 → Paso 3:**  
   - ¿Apruebas usar $k_{\text{ef}}$ en el Bonferroni y la guarda de calibración explícita (`TEORICO_NO_CALIBRADO_EN_DOMINIO` vs `CALIBRADO_EN_DOMINIO`) con separación estricta `interno`/`exogeno`?
   - Nota crítica: en v1.2 (`decidir.py`), `sin_modelo` incluía además la **guarda de refinamiento local (32 partículas)** para evitar falsos rechazos por discretización de la malla de partículas. ¿Conviene portar esa guarda al núcleo genérico o dejarla como responsabilidad del adaptador de inferencia SMC/OpenModelica?
   - Con tu visto bueno (o ajustes), ¿autorizas avanzar a **Paso 2** (conectar `transferencia_abasto` y `transferencia_campana` a `buffalo.contrato`) y luego **Paso 3** (que `prototipos/contratacion/decidir.py` importe sus 8 primitivas puras desde `buffalo.contrato.primitivas` manteniendo intactas las 101 pruebas)?

---

## 5. Enlaces directos para auditoría en GitHub (`feat/contrato-nucleo-v2`)
- Núcleo v2: [`buffalo/contrato/`](https://github.com/yudocyudoc/buffalo-lab/tree/feat/contrato-nucleo-v2/buffalo/contrato)
- Pruebas del núcleo v2: [`tests/test_contrato_nucleo.py`](https://github.com/yudocyudoc/buffalo-lab/blob/feat/contrato-nucleo-v2/tests/test_contrato_nucleo.py)
- Resumen del núcleo v2: [`docs/CONTRATO_NUCLEO_V2.md`](https://github.com/yudocyudoc/buffalo-lab/blob/feat/contrato-nucleo-v2/docs/CONTRATO_NUCLEO_V2.md)
- Evidencia C-02 abasto: [`docs/POC_TRANSFERENCIA_CONTRATO_ABASTO.md`](https://github.com/yudocyudoc/buffalo-lab/blob/feat/contrato-nucleo-v2/docs/POC_TRANSFERENCIA_CONTRATO_ABASTO.md)
- Evidencia Campaña P0: [`docs/ADAPTADOR_P0_CAMPANA.md`](https://github.com/yudocyudoc/buffalo-lab/blob/feat/contrato-nucleo-v2/docs/ADAPTADOR_P0_CAMPANA.md)
- Experimento dueño sintético: [`docs/EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md`](https://github.com/yudocyudoc/buffalo-lab/blob/feat/contrato-nucleo-v2/docs/EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md)
