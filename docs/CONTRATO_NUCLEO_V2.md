# Núcleo Matemático Desacoplado del Contrato Buffalo (`buffalo/contrato/`) — Rama `feat/contrato-nucleo-v2`

**Rama:** `feat/contrato-nucleo-v2` (derivada de `poc/transferencia-contrato-campana@f8afcb6`)  
**Objetivo:** Corregir los 4 defectos detectados empíricamente en las pruebas de transferencia de abasto (C-02) y campaña comercial, e iniciar **incrementalmente (Paso 1)** la extracción del núcleo matemático puro fuera de `prototipos/contratacion/decidir.py`, con **cero regresiones** y **cero modificaciones** sobre `prototipos/` ni pruebas previas.

---

## 1. Mapa de módulos creados (`buffalo/contrato/`)

| Punto resuelto | Módulo | Capacidad principal |
|---|---|---|
| **Punto 5 (Paso 1):** desacoplar núcleo puro de contratación | [`buffalo/contrato/primitivas.py`](../buffalo/contrato/primitivas.py) | Primitivas puras (`log_verosimilitud_t`, `log_t_batch`, `normaliza_batch`, `sortea_estados_crn`, `evalua_terminal`, `delta`, `delta_batch`, `entropia_bits`) con paridad numérica `1e-13` frente a `decidir.py` y **cero imports** de `prototipos/`. |
| **Punto 1:** EIG epistémico separado de VOI económico | [`buffalo/contrato/eig.py`](../buffalo/contrato/eig.py) | `eig_experimento` y `comparar_disenos_eig`: estiman $I(M; Y \mid d)$ en bits mediante Monte Carlo CRN con ruido Student-$t$, **sin costos ni márgenes** (`es_valor_economico = False`), con agrupación de mecanismos rivales (`grupos_mecanismo`) para marginalizar parámetros de molestia y protección anti-doble-conteo. |
| **Punto 2:** regla contra doble conteo de evidencia | [`buffalo/contrato/canales.py`](../buffalo/contrato/canales.py) | `CanalObservacion`, `auditar_canales`, `actualizar_pesos_canales` y `verificar_identificabilidad_empirica`: bloquean canales algebraicamente derivados (`derivado_de`) y fuentes compartidas por defecto (`ErrorCanalesNoOrtogonales`), ofrecen verosimilitud compuesta por bloque (`1 / n_bloque` en `ponderar_bloque`), excluyen canales `exogeno` y detectan pares de hipótesis observacionalmente indistinguibles. |
| **Punto 3:** modo formal sin `W` defendible | [`buffalo/contrato/incertidumbre_profunda.py`](../buffalo/contrato/incertidumbre_profunda.py) | `evaluar_sin_W` y `frontera_binaria_contrato`: entregan tabla puntual, dominancia estricta/débil, Wald (maximin), Savage (minimax arrepentimiento) y umbrales analíticos exactos $(p^*_{\text{ganancia}}, p^*_{\text{riesgo}}, p^*_{\text{contrato}})$ sobre mezclas binarias **sin inventar `W = 1/N`**. |
| **Punto 4:** `sin_modelo` por alcance y dominio | [`buffalo/contrato/sin_modelo.py`](../buffalo/contrato/sin_modelo.py) | `umbral_sin_modelo_dominio`, `calibrar_factor_sin_modelo` y `evaluar_sin_modelo`: separan estrictamente canales `interno` (únicos capaces de activar `sin_modelo = True`) de `exogeno` (`alertas_exogenas` con `refuta_modelo_interno = False`), usan `k_efectivo` y exigen declarar explícitamente si el factor fue calibrado en el dominio (nunca heredan `KAPPA_CAL = 1.65` de contratación). |

---

## 2. Resultados verificados sobre evidencia real y casos analíticos

### A. Paridad con v1.2 y aislamiento (Punto 5, Paso 1)
- AST check en todos los archivos de `buffalo/contrato/`: **0 importaciones** desde `prototipos/`.
- Paridad exacta (`rtol = 1e-13`, `atol = 1e-13`) frente a `prototipos/contratacion/decidir.py` en `log_verosimilitud_t`, `log_t_batch`, `normaliza_batch`, `sortea_estados_crn`, `evalua_terminal`, `delta` (con `actual=0` y `actual=1` + `costo_deshacer`) y `delta_batch`.

### B. Canales ortogonales y `sin_modelo` en estructura C-02 (Puntos 2 y 4)
- En la configuración de C-02 enero 2025 (`venta` y `dias_sin_leche` en fuente `pos`, `leche_perdida` derivada, `entradas_clientes` exógena, rivales `48L / 52L / 55L`):
  - El modo estricto (`bloquear`) lanza `ErrorCanalesNoOrtogonales` tanto por el canal derivado como por la fuente compartida.
  - `ponderar_bloque` descarta `leche_perdida`, pondera `pos` con `0.5 + 0.5 = 1.0` (`k_efectivo = 1.0`), reduce la sobreconfianza en `P(55L)` y detecta el par indistinguible `("48L", "52L")`.
  - Un choque extremo en `entradas_diciembre` (`alcance = "exogeno"`) dispara `anomalia_exogena_detectada = True` con `refuta_modelo_interno = False` y conserva `sin_modelo = False`.
  - `calibrar_factor_sin_modelo` calibra empíricamente el factor sobre muestras nulas del dominio controlando la tasa de falsa alarma objetivo (`<= 1.2 %` en prueba con colas $t_5$).

### C. EIG epistémico sin costos (Punto 1)
- Un sensor que identifica perfectamente un parámetro de molestia interno pero no separa mecanismos rivales (`grupos_mecanismo`) reporta `eig_bits < 0.02`, mientras que una política discriminante supera `0.90` bits (con `es_valor_economico = False` y sin ningún parámetro de costos).

### D. Modo formal sin `W` sobre las 6 realizaciones reales de CI de campaña (Punto 3)
Evaluado sobre el snapshot congelado de CI (`53289103243`) con los parámetros del dueño sintético (`B = 10,000`, `L_max = 2,000`, `epsilon = 250`, `es_probabilidad = False`):
- **Dominancia estricta:** ninguna acción domina a otra en las 6 realizaciones.
- **Wald (maximin `ΔJ`):** `A0` (`0.00` vs `-10,745.62` de `A1` y `-11,961.34` de `A1+pan` en `Bajo`).
- **Savage (minimax arrepentimiento):** `A0` (`8,678.90` en `Alto` vs `10,745.62` de `A1` en `Bajo`).
- **Fronteras binarias exactas para `A1` frente a `Alto` (`+8,678.90 MXN`):**

| Par `(adverso vs favorable)` | `p*_ganancia` (`G >= 250`) | `p*_riesgo` (`D <= 2,000`) | `p*_contrato` | ¿`D <= L_max` veta ganancia positiva? |
|---|---:|---:|---:|---|
| `Bajo` (`-10,745.62`) vs `Alto` | `56.61 %` | **`81.39 %`** | **`81.39 %`** | **Sí** en `[56.61 %, 81.39 %)` |
| `Medio` (`-447.38`) vs `Alto` | `7.64 %` | `0.00 %` | `7.64 %` | No (pérdida en `Medio` `< L_max`) |
| `MedioCarga` (`-1,156.47`) vs `Alto` | `14.30 %` | `0.00 %` | `14.30 %` | No |
| `MedioSinRespaldo` (`-690.95`) vs `Alto` | `10.04 %` | `0.00 %` | `10.04 %` | No |

Verificación directa con `delta` en `(Bajo, Alto)`: en `p(Alto) = 0.70`, `G(A1) > 250` pero `D(A1) > 2,000` y `delta` elige `A0`; en `p(Alto) = 0.85`, `delta` elige `A1`.

---

## 3. Batería de pruebas y cero regresiones

```bash
python -W default -m unittest -v tests.test_contrato_nucleo tests.test_transferencia_campana tests.test_transferencia_abasto tests.test_buffalo_v0
```

- `tests.test_contrato_nucleo`: **10/10 OK** (0 warnings)
- `tests.test_transferencia_campana`: **18/18 OK** (0 warnings)
- `tests.test_transferencia_abasto`: **14/14 OK**
- `tests.test_buffalo_v0`: **12/12 OK**
- `prototipos/` y `tests/test_contratacion*.py`: **0 líneas modificadas** respecto a `poc/transferencia-contrato-campana`.

---

## 4. Ruta incremental para continuar el Punto 5 ("poco a poco")

1. **Paso 1 (completado en esta rama):** `buffalo/contrato/` aislado, verificado en paridad exacta con v1.2 y con las 4 correcciones probadas.
2. **Paso 2 (siguiente paso pequeño):** conectar los adaptadores de transferencia (`prototipos/transferencia_abasto/` y `prototipos/transferencia_campana/`) para que importen de `buffalo.contrato` y expongan directamente auditoría de canales, `sin_modelo` por alcance, EIG y `evaluar_sin_W`, manteniendo 100 % de sus pruebas en verde.
3. **Paso 3 (solo tras validar el Paso 2):** sustituir en `prototipos/contratacion/decidir.py` las definiciones duplicadas de las 8 primitivas puras por imports desde `buffalo.contrato.primitivas`, validando las 101 pruebas de contratación sin cambiar un solo número.
