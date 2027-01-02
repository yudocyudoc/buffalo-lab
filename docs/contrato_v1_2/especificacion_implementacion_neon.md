# Especificación de Implementación para Neon — Buffalo `contratacion` (`v1.2`)

**Documento par:** leer y aplicar junto con [`contrato_matematico_buffalo.md`](file:///home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/707c5d70-3178-4837-8962-84b9d1869f1b/contrato_matematico_buffalo.md) (`v1.2`).
**Rama base:** `fix/contratacion-cierre-plazo-y-sin-modelo` en `yudocyudoc/buffalo-lab`.

---

## 0. Reglas de disciplina e integridad (obligatorias para Neon)

> [!CAUTION]
> **Frontera estricta de trabajo y reglas anti-sobreajuste:**
> 1. **Alcance de archivos:** modificar **únicamente** archivos bajo [`prototipos/contratacion/`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion) y [`tests/test_contratacion*.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/tests/test_contratacion.py). **No tocar** `buffalo_lab/`, `schema/`, `buffalo/` ni `prototipos/inferencia/`.
> 2. **Compuertas bloqueantes en orden (`Fase 0` $\to$ `Fase 1` $\to$ `Fase 2` $\to$ `Fase 3`):** está prohibido implementar el nuevo decisor (`Fase 2`) si el modelo físico no superó antes la **Compuerta 0** de calibración predictiva. Si una compuerta falla, **detenerse y entregar el diagnóstico numérico**, sin inventar parches compensatorios en etapas posteriores.
> 3. **Integridad científica:**
>    - Prohibido abrir o correr semillas ciegas futuras (`5001+`).
>    - Prohibido ajustar umbrales de decisión ($\beta_{\text{riesgo}}$, $\epsilon_{\text{cierre}}$, $L_{\max,\text{etapa}}$) para maximizar pesos ganados en `1001–1079`. El archivo [`medicion_1001_1079.jsonl`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/resultados/medicion_1001_1079.jsonl) se usa **solo** en Fase 0 para verificar que los intervalos predictivos del modelo físico cubran la espera y el flujo real de cada opción.
> 4. **Compatibilidad externa intacta:** no romper ninguna firma pública de [`CONTRATO.md`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/CONTRATO.md), [`sdsc/correr.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/correr.py) ni las claves del diccionario `decision` que consume [`informe.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/informe.py).

---

## Fase 0 — Corrección física de `barra` y arrastre post-retiro (Compuerta 0)

### 0.1 Unidades de artículo en [`sdsc/adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py) y [`modelos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py)

**Problema actual:** [`eventos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/eventos.py#L120) (`NegocioSintetico`) mete artículos individuales a la barra (`barra.extend([g] * g["pedidos"])`), pero [`adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py#L212) cambió la unidad a «tickets indivisibles» multiplicando `preparacion` por `self.por_ticket` (línea 321) y fijando `pedidos_grupo = presencial.mean() / self.por_ticket` (línea 212). Eso impide físicamente que $b \ge 2$ baristas preparen en paralelo bebidas de un mismo ticket y explica que en `34/40` casos de `1001–1079` la espera real con `+1` barista caiga por debajo de `cobro + preparacion_por_ticket`.

**Cambios exactos a realizar:**
1. En [`sdsc/adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py):
   - En `registros()` (líneas 208–220):
     - `self.negocio["pedidos_grupo"] = float(presencial.mean())` (artículos medios por ticket presencial).
     - `self.negocio["lote"] = float((presencial ** 2).mean() / presencial.mean())` (dispersión de artículos por ticket presencial, coherente con [`investigar.py:84`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L84)).
     - Si hay pedidos por app (`len(app) > 0`), `self.negocio["remotos"] = (remotos * float(app.mean())).tolist()` (artículos remotos por bloque de 15 min que entran directo a la barra).
   - En `_tiempos()` (líneas 318–322): entregar `preparacion` en **minutos por artículo** (sin multiplicar por `self.por_ticket`):
     ```python
     por_articulo = sum(m for m, _ in lotes) / sum(u for _, u in lotes)
     medio = np.mean([m / u for m, u in lotes])
     out["preparacion"] = [m / u * por_articulo / medio for m, u in lotes]
     ```
   - Añadir clave declarativa `self.negocio["escala_pendientes"] = self.por_ticket` cuando el servidor reporte `pendientes` en unidades de órdenes/tickets sin empezar (verificar en una lectura contra `simulado.py` y `banco.py`: en [`simulado.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/simulado.py) revisar si `pendientes` divide por `por_ticket` o cuenta artículos, manteniendo consistencia exacta entre `simulado.py` y `adaptador.py`; por defecto `negocio.get("escala_pendientes", 1.0)` es `1.0` para `NegocioSintetico`).
2. En [`modelos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py):
   - En `_resume()` (línea 119):
     ```python
     escala_pend = float(negocio.get("escala_pendientes", 1.0))
     base_pend = f["en_cola"] if negocio.get("pendientes_sin_empezar") else f["pendientes"]
     f["pendientes_a_la_vista"] = base_pend / escala_pend
     ```
   - En `_minutos()` y [`jornada.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/jornada.py):
     - En [`jornada.simular()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/jornada.py#L93-L132), guardar por bloque las manos efectivas de barra `manos_barra[:, j] = b` (donde `b = np.minimum(personal["barra"][j] + personal.get("barra_nuevo", nada)[j] * nuevo, p["puestos_barra"])`).
     - Para un ticket presencial con media $k = p[\text{"pedidos\_grupo"}]$ artículos, el tiempo medio en barra desde el cobro hasta que sale **el último artículo del ticket** en una máscara horaria $M$ es:
       $$W_{\text{barra}}(M) = \frac{\text{BLOQUE} \cdot \sum_{j \in M} \text{en\_cola}_j}{\max\!\big(\sum_{j \in M} \text{entregan}_j,\, 10^{-6}\big)} + \tau_{\text{prep}} \left(1 + \frac{\max(k - 1,\, 0)}{\bar{b}_{\text{ef}}(M)}\right)$$
       donde $\bar{b}_{\text{ef}}(M) = \frac{\sum_{j \in M} b_j \cdot \text{pagan}_j}{\max(\sum_{j \in M} \text{pagan}_j,\, 10^{-6})}$ es el número efectivo de baristas ponderado por flujo en la franja $M$.
     - Actualizar `_minutos(s, M, p)` y `f["espera_barra"]` con esta expresión para que tanto `minutos_pico` / `minutos_resto` (que alimentan [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py)) como `espera` reflejen el paralelismo entre baristas cuando $k > 1$ y $b_{\text{ef}} > 1$.
     - **Chequeo de no-regresión física:** correr `test_se_parece_a_eventos_discretos` y `test_con_dos_rutas_tambien_se_parece_a_eventos_discretos` en [`tests/test_contratacion.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/tests/test_contratacion.py#L59-L82), verificando además que el tiempo medio `entregado - t` de `eventos.dia()` coincida con `f["espera"]` dentro de $\pm 10\%$ para $b \in \{1, 2, 3\}$.

### 0.2 Clasificación estructural `Candidatos.rival()` en [`modelos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py#L203-L210)

**Problema actual:** `perdida < 0.03` etiqueta como `"sin_perdida"` cafeterías con `0.3` abandonos inmediatos pero `4.8–5.7 min` de espera y alta fuga gradual por `espera_aleja`.

**Cambio exacto:**
- Definir `BAJA_ESPERA_MINIMA = 0.25` (minutos en el pico).
- Calcular para cada candidato cuánto bajaría `minutos_pico` si hubiera `+1` mano en caja (`dW_caja`) o `+1` mano en barra suponiendo espacio libre `puestos_barra + 1` (`dW_barra_libre`), cacheado en `Candidatos` al inicializar:
  - Si `(perdida < PERDIDA_MINIMA) & (np.maximum(dW_caja, dW_barra_libre) < BAJA_ESPERA_MINIMA)` $\to$ `"sin_perdida"`.
  - En caso contrario, si `dW_caja > dW_barra_libre` (o `~en_barra` cuando hay pérdida inmediata dominante en caja) $\to$ `"caja"`.
  - En caso contrario (`barra` domina el cuello de botella): `"barra"` si `cabe` (`puestos_barra >= max(personal["barra"]) + 1`), `"equipo"` si `~cabe`.

### 0.3 Continuidad de estado $(C, w_e)$ al retirar o cambiar acción en [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py)

**Problema actual:** en [`piezas.simular()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/inferencia/piezas.py#L169-L173) los stocks siempre arrancan en `C = C0` y `we = 0`. Por ello, al evaluar una etapa de $R = 12$ días con $a_1$ seguida de retirar a $a_2 = \text{"nada"}$, [`decidir.total()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L44-L54) devuelve `0.0` para `"nada"`, ignorando el arrastre de los clientes ganados en la etapa.

**Cambio exacto (sin tocar `prototipos/inferencia/piezas.py`):**
- Implementar directamente en [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py) el integrador diario vectorizado de 2 stocks por cohorte (`C` y `we`, más stocks opcionales `aj`, `fa` cuando `encendidas` se usa en `revision.py`), reproduciendo al $10^{-12}$ las ecuaciones de `piezas.py` (líneas 223–242) cuando arranca en `(C=1.0, we=0.0)` (comprobado por `test_sin_cambio_el_negocio_sigue_como_en_los_registros` y un test de equivalencia exacta contra `piezas.simular`).
- Firma requerida en `clientes.py`:
  ```python
  def trayectoria(c, accion, dias, reaccion=None, encendidas=None, estado_inicial=None, dias_ya_trabajados=0):
      """Devuelve {"tickets_dia", "pagan", "clientes", "espera", "estado_final"}.
      `estado_inicial`: None (equilibrio C=1, we=0) o dict {"C_p", "we_p", "C_r", "we_r"} dejado por un tramo previo.
      `dias_ya_trabajados`: días acumulados en `accion` para la rampa de `APRENDIZAJE`.
      """
  ```
- Añadir función auxiliar `flujo_dos_tramos(c, a1, d1, a2, d2, costo1, costo2)` que encadene el tramo 1 (`d1` días bajo `a1`) con el tramo 2 (`d2` días bajo `a2` iniciando en `estado_final` del tramo 1; si `a2 == a1`, `dias_ya_trabajados = d1`), devolviendo `pesos_tramo1` `(M_op, Q)` y `pesos_tramo2` `(M_op, Q)`.

### 0.4 Criterio de aprobación de la Compuerta 0 (obligatorio antes de Fase 1)

Correr un script de verificación en memoria/scratch (no commitear archivos basura) sobre los **13 casos con `factor == 1.0`** de [`medicion_1001_1079.jsonl`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/resultados/medicion_1001_1079.jsonl), condicionando el modelo físico con los datos de 3 días observados (`contar_fila`, `contar_salidas`, `cronometrar`) y comparando contra `verdad["1"]` (`contratar_caja_08-12`) y `verdad["2"]` (`contratar_barra_08-12`):

- **C0-1 (Cobertura en barra y caja):** la verdad a 91 días (`verdad["1"]["pesos"]` y `verdad["2"]["pesos"]`) cae dentro del intervalo predictivo posterior `[5 %, 95 %]` en **al menos `9 de 13` casos en caja y `9 de 13` casos en barra**.
- **C0-2 (Sin sesgo físico en $\Delta W$ de barra):** la mediana de $|\widehat{\Delta W}_{\text{barra}} - \Delta W_{\text{verdad, barra}}|$ en esos 13 casos es **$\le 0.35\text{ min}$**.
- **C0-3 (Arrastre post-retiro positivo):** si `contratar_barra` reduce espera durante 12 días y se retira en el día 12 (`a2 = "nada"`), en los estratos con `esp_sensibilidad > 0` el flujo de los días `13..78` bajo `"nada"` es estrictamente `> 0`.

> [!WARNING]
> **Regla de paro:** si `C0-1` o `C0-2` fallan, **detener la implementación aquí** y reportar la tabla de los 13 casos (`verdad` vs `[p5, p50, p95]` de $\Delta W$ y pesos). No avanzar a Fase 1 con un modelo físico sesgado.

---

## Fase 1 — Inferencia unificada `(M_op, Q)` sin cajas duras ni doble conteo (Compuerta 1)

### 1.1 Cuadratura estratificada $Q = 9$ en [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py)
- Sustituir `clientes.sortear(N, rng)` 1-a-1 por `cuadratura_retorno(Q=9)` determinista (fijada por puntos cuasi-uniformes / estratificados reproducibles sin depender del azar de cada corrida):
  - Nodo `q = 0`, peso $\omega_0 = 1/3$: `esp_sensibilidad = 0.0`, `rec_tasa = 0.0`, resto en valor neutro.
  - Nodos `q = 1..4`, peso $\omega_q = 1/12$ cada uno (suma $1/3$): cuantiles estratificados `{0.125, 0.375, 0.625, 0.875}` permutados ortogonalmente (Latin Hypercube determinista fijo) en escala log sobre `(esp_sensibilidad, esp_retardo, permanencia, curva_espera)`, con `rec_tasa = 0.0`.
  - Nodos `q = 5..8`, peso $\omega_q = 1/12$ cada uno (suma $1/3$): igual añadiendo `(rec_tasa, rec_mercado)`.
- Todas las salidas económicas de `clientes.py` y `decidir.py` operan sobre tensores `(M_op, Q)` (o aplanados a `K = M_op * Q` con índice limpio), mientras [`jornada.simular()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/jornada.py#L73) solo se ejecuta sobre `M_op = 2048` partículas operativas.

### 1.2 Estado `log_peso` único y rejuvenecimiento *Balance Heuristic* en [`modelos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py)
1. **Constante de resolución:** `CANDIDATOS = 2048` (`M_op = 2048`, `Q = 9` $\Rightarrow 18,432$ estados conjuntos).
2. **Inicialización en $t = 0$:**
   - Sortear un lote inicial factible de `p_0`, calcular $\hat{P}_0(r)$ para cada rival con al menos `0.5 %` de soporte físico ($\mathcal{R}_0$), y fijar `self.log_prior_rival = {r: -np.log(len(R_0) * P0_r)}` **una sola vez para toda la sesión**.
   - Incorporar inmediatamente la log-verosimilitud histórica de `tickets` ($\sigma_{\text{ajuste}} = 0.04$) y `entradas` (si existe) en `self.log_peso` de forma `(M_op, Q)`:
     $$\log w_{m,q}^{(0)} = \ln p_{\text{bal}}(\theta_m^{\text{op}}) - \ln p_0(\theta_m^{\text{op}}) + \ln \omega_q + \ell_0(\text{POS}, \text{sensor} \mid \theta_m^{\text{op}})$$
   - `self.log_peso` **nunca vuelve a ser `None`** en ningún punto del ciclo.
3. **Historial de canales observados para SMC:**
   - Guardar en `Investigacion` la lista `self.canales_observados` de tuplas `(tipo_canal, argumentos_datos)` (sin duplicar líneas base: ver §1.3).
   - Si tras una actualización $\text{ESS}_{\text{op}} = 1 / \sum_m (W_m^{\text{op}})^2 < M_{\text{op}} / 4$ (`512`):
     - Asignar $M_r = \max(32, \text{round}(M_{\text{op}} \pi_t(r)))$ ajustado para sumar `M_op` entre rivales con $\pi_t(r) \ge 10^{-3}$.
     - Para cada rival $r$, construir la densidad componente $q_r(\theta^{\text{op}}) = 0.85\,\mathcal{N}_{\text{trunc}}(\mu_r, \Sigma_{\text{diag}, r}) + 0.15\,p_0(\theta^{\text{op}} \mid r)$ en el espacio transformado (log para parámetros `log=True`, lineal para el resto), **forzando que `miran` se muestree 100 % desde $p_0$ (`Uniform(0, 1)`) siempre que no exista observación de `miran`**.
     - Evaluar para **cada** nueva partícula $\tilde{\theta}_m^{\text{op}}$ la densidad mezcla completa:
       $$q_{\text{mix}}(\tilde{\theta}_m^{\text{op}}) = \sum_{r} \frac{M_r}{M_{\text{op}}}\,q_r(\tilde{\theta}_m^{\text{op}})$$
       y recalcular $\log \tilde{w}_{m,q}^{(t)} = \ln p_{\text{bal}}(\tilde{\theta}_m^{\text{op}}) - \ln q_{\text{mix}}(\tilde{\theta}_m^{\text{op}}) + \ln \omega_q + \sum_{c \in \text{canales}} \ell_c(\tilde{\theta}_m^{\text{op}}, \phi_q^{\text{ret}})$.

### 1.3 Canales unificados sin doble conteo de línea base en [`decidir.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py) e [`investigar.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py)
Crear un único constructor de canales que devuelva `(g_obs, mu_modelo, sigma_modelo)` tanto para actualizar datos reales como para simular sorteos en VOI:

1. **`cronometrar`:** $g(y) = \ln \bar{t}_k$, $\mu = \ln \tau_k(\theta^{\text{op}})$, $\sigma = \sqrt{\text{SE}_k^2 + e_{\text{inst},k}^2}$.
2. **`contar_fila` (operación base, $n_0$ días):** $g(y) = \ln(\bar{q}_{k,0} + 0.5)$, $\mu = \ln(q_{k,0}(\theta^{\text{op}}) + 0.5)$, $\sigma = \sqrt{\max(\hat{s}_{k,0}, 0.35)^2 / n_0 + 0.25^2}$.
3. **`contar_salidas` (operación base, $n_0$ días, $\gamma \sim \mathcal{U}(0.5, 1.0)$):** raíz de Anscombe $g(V) = \sqrt{V + 3/8}$, $\mu = \sqrt{0.75\,\Lambda_0(\theta^{\text{op}}) + 3/8}$, $\sigma = \frac{1}{2}\sqrt{1 + \Lambda_0(\theta^{\text{op}})\frac{0.5^2/12 + 0.25^2 \cdot 0.75^2}{0.75}}$.
4. **`preguntar("cabe_otra_en_barra")`:** si responde `"sí"` o `"no"`, canal discreto suave con $\epsilon_{\text{dueño}} = 0.10$ ($\ln 0.90$ si coincide con $\kappa_{\text{barra}} > \text{manos}$, $\ln 0.10$ si contradice; `0` si responde `"no sé"`).
5. **Etapa continua (`alternar=False`, $R$ días con acción $a$, $n_c$ días contados):**
   - *Tickets en pico:* $\Delta \bar{y}_{\text{pico}} = \bar{y}_{1,\text{adj}} - \bar{y}_{\text{POS},0}$ con $\mu(\theta^{\text{op}}, \phi^{\text{ret}}) = \text{de\_mas\_en\_pico}(a, R).\text{mean}()$ y $\sigma = \sqrt{\sigma_{\text{tk}}^2 (y_1 / R + y_0 / N_{\text{hist}}) + (\sigma_{\text{deriva}} y_0)^2}$ (esto usa $\bar{y}_{\text{POS},0}$ como nivel de referencia una sola vez).
   - *Cola y salidas durante la etapa ($n_c > 0$):*
     - **Si ya existe conteo base previo en `canales_observados`:** incorporar **únicamente el nivel tratado** $\ln(\bar{q}_{k,1} + 0.5)$ frente a $\ln(q_k(\theta^{\text{op}}, a) + 0.5)$ con $\sigma = \sqrt{\max(\hat{s}_{k,1}, 0.35)^2 / n_c + 0.25^2}$ (y análogamente $\sqrt{V_{k,1} + 3/8}$ para `se_van`). **Prohibido restar $\bar{q}_{k,0}$ cuando $\bar{q}_{k,0}$ ya está en `log_peso`.**
     - **Si no existía conteo base previo:** igual, el único dato medido es el nivel tratado $\bar{q}_{k,1}$.
6. **Prueba alternada (`alternar=True`, $n_{\text{con}}$ días con y $n_{\text{sin}}$ días sin, ambos nuevos):** incorporar diferencias concurrentes $\bar{y}_{\text{con}} - \bar{y}_{\text{sin}}$ y $\bar{q}_{\text{con}} - \bar{q}_{\text{sin}}$ con varianza suma sobre $(n_{\text{con}}, n_{\text{sin}})$.
7. **Núcleo de verosimilitud:** $t$-Student con $\nu = 10$ grados de libertad (colas moderadamente robustas sin distorsionar cuantiles extremos).
8. **Compuerta `sin_modelo` calibrada (§1.3 del contrato):**
   - Calcular $D_{\min}(W_t) = \min_{m,q} \max_{c \in \text{continuos}} |g_c - \mu_c(m,q)| / \sigma_c(m,q)$.
   - Comparar contra $Z_{\text{adm}}(K_{\text{obs}}) = F_{t_{10}}^{-1}\!\big(1 - \frac{0.01}{2 K_{\text{obs}}}\big) \cdot \kappa_{\text{cal}}$, donde $\kappa_{\text{cal}}$ se fija con el test de calibración para que en $200$ sesiones sintéticas propias la tasa de falso `sin_modelo` sea $\le 1.5\%$.
   - **Guarda anti-escasez obligatoria:** si $D_{\min}(W_t) > Z_{\text{adm}}(K_{\text{obs}})$, ejecutar primero `1` paso de rejuvenecimiento / búsqueda local alrededor de las 32 partículas de menor discrepancia. Solo si persiste $D_{\min}^* > Z_{\text{adm}}(K_{\text{obs}})$, marcar `sin_modelo` (identificando en `no_cuadra` los canales cuyo $z_c > Z_{\text{adm}}$ en la partícula más cercana).

---

## Fase 2 — Decisor simple, valoración por etapas y VOI en 2 pasos (Compuerta 2)

### 2.1 Regla terminal única $\delta(W, H, \mathbf{x}_t, a_{\text{act}})$ en [`decidir.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py)
1. **Filtro duro de servicio (`vetadas`):** conservar la semántica de [`CONTRATO.md`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/CONTRATO.md#L21): una opción $a \neq \text{"nada"}$ queda vetada si bajo la posterior operativa $\sum_m W_m^{\text{op}} \mathbb{I}[\Delta W_m(a) > \Delta W_{\max}] \ge 0.50$ (o en al menos la mitad de la masa de algún rival con $\pi_t(r) \ge 0.05$).
2. **Ganancia esperada y daño esperado frente a $a_{\text{act}}$:**
   Para cada $a \in \mathcal{A}_{\text{perm}}$, usando `clientes.trayectoria(..., estado_inicial=x_t)`:
   $$\Delta J_H(m, q, a) = J_H(m, q, a \mid \mathbf{x}_t) - J_H(m, q, a_{\text{act}} \mid \mathbf{x}_t) - \mathbb{I}[a \neq a_{\text{act}}]\,C_{\text{des}}(a_{\text{act}})$$
   $$G(a; W) = \sum_{m,q} W_{m,q}\,\Delta J_H(m, q, a), \qquad D(a; W) = \sum_{m,q} W_{m,q}\,\max\big(0,\; -\Delta J_H(m, q, a)\big)$$
3. **Único límite de pérdida y selección:**
   - $L_{\max} = \text{negocio.get("perdida\_maxima\_aceptable")}$ si existe; si no, $L_{\max} = \beta_{\text{riesgo}} \cdot c_{\text{turno}} \cdot H_0$ con $\beta_{\text{riesgo}} = 0.20$ y $H_0 = \text{plazo}(\text{negocio})$ constante en toda la sesión.
   - Umbral mínimo de materialidad para no cambiar por ruido numérico: $\epsilon_{\text{cierre}} = 1.5\,c_{\text{turno}}$.
   - $\mathcal{A}_{\text{ok}}(W, H) = \{a_{\text{act}}\} \cup \{a \in \mathcal{A}_{\text{perm}} \setminus \{a_{\text{act}}\} : D(a; W) \le L_{\max} \;\text{y}\; G(a; W) \ge \epsilon_{\text{cierre}}\}$.
   - $\delta(W, H, \mathbf{x}_t, a_{\text{act}}) = \arg\max_{a \in \mathcal{A}_{\text{ok}}(W, H)} G(a; W)$.

### 2.2 Valoración acoplada de etapas y VOI en 2 pasos
1. **Menú de observaciones $\mathcal{O}(B_t)$:**
   - En [`sdsc/adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py#L116), exponer:
     ```python
     "fuentes": {
         "contar_3": {"da": ["contar_fila", "contar_salidas"], "dias": 3, "observadores": 1, "puntos": PUNTOS_CONTAR},
         "medir_3":  {"da": ["contar_fila", "contar_salidas", "cronometrar"], "dias": 3, "observadores": 1, "puntos": PUNTOS_MEDIR},
         "medir_6":  {"da": ["contar_fila", "contar_salidas", "cronometrar"], "dias": 6, "observadores": 1, "puntos": PUNTOS_MEDIR},
     }
     ```
     ajustando `limites()` y `observar()` en `adaptador.py` para que `"contar_3"` solo requiera `puntos >= PUNTOS_CONTAR + PUNTOS_CONTAR` (o `>= PUNTOS_CONTAR` si no exige reservar conteo posterior) y no programe `"cronometro"` cuando `fuente.startswith("contar")`.
   - **Exclusión mutua de línea base:** al ejecutar cualquiera de `{"contar_3", "medir_3", "medir_6"}`, bloquear las demás observaciones repetidas sobre los mismos canales base (solo permitir `"cronometrar"` suelto si el negocio lo expone por separado).
2. **Menú de etapas reversibles / experimentos $\mathcal{E}(B_t)$:**
   Para cada $a \in \mathcal{A}_{\text{perm}} \setminus \{\text{"nada"}\}$, si `avances >= 1` y `dias_obs >= 12`:
   - `etapa_cont(a, R=12, n_c)` con $n_c \in \{0, 3, 6\}$ (filtrando $n_c > 0$ si no quedan puntos para `"contar"`).
   - `prueba_alt(a, R=12, n_c=12)` (`6+6` alternado, si quedan puntos para `"contar"`).
   - Filtrar por tope duro de desembolso de etapa independiente de $W_t$:
     $$L_{\text{peor\_etapa}}(e) = \max_{m,q} \big(-\Delta J_R(m, q, e) + c_{\text{obs}}(n_c) + C_{\text{des}}(a)\big) \le L_{\max,\text{etapa}} = 16\,c_{\text{turno}}$$
3. **Cálculo vectorizado con números aleatorios comunes (CRN):**
   - Sortear $S_{\text{ext}} = 64$ índices $(m_s, q_s) \sim W_t$.
   - **Para cada etapa $e \in \mathcal{E}(B_t)$:** simular $Y_e^{(s)}$ desde $(m_s, q_s)$, obtener $W_{t+R}^{(s)}$, calcular $a_2^{*(s)} = \delta(W_{t+R}^{(s)}, H_t - R, \mathbf{x}_R, a_{\text{puesto}}(e))$ y evaluar en el **mismo $(m_s, q_s)$** (usando `flujo_dos_tramos` con arrastre):
     $$\Pi_{\text{camp}}^{(s)}(e) = \Delta J_R(m_s, q_s, e) - c_{\text{obs}}(n_c) + \Delta J_{H_t - R}\big(m_s, q_s, a_2^{*(s)} \mid \mathbf{x}_R(m_s, q_s, e)\big) - \mathbb{I}\big[a_2^{*(s)} \neq a_{\text{puesto}}(e)\big] C_{\text{des}}(a)$$
     La etapa $e$ es admisible si $\frac{1}{S_{\text{ext}}}\sum_s \max(0, -\Pi_{\text{camp}}^{(s)}(e)) \le L_{\max}$, y su valor es $V_{\text{etapa}}(e) = \frac{1}{S_{\text{ext}}}\sum_s \Pi_{\text{camp}}^{(s)}(e)$.
   - **Para cada observación $o \in \mathcal{O}(B_t)$ (2 pasos con triaje):** con $S_{\text{ext}} = 48$ y $S_{\text{int}} = 16$ sorteos internos vectorizados, tras simular $Y_o^{(s)}$ y actualizar $W_{t+d_o}^{(s)}$, evaluar en $t + d_o$ el máximo entre cerrar con $\delta(W_{t+d_o}^{(s)})$ y lanzar la mejor etapa admisible $e \in \mathcal{E}(B_t - b_o)$, midiendo siempre el flujo realizado en el estado verdadero externo $(m_s, q_s)$ menos $c_{\text{obs}}(o)$.
   - **Regla de avance / parada:** sea $V_{\text{cerrar}} = G(\delta(W_t, H_t, \mathbf{x}_t, a_{\text{act}}); W_t)$. Elegir la opción $f^* \in \mathcal{O}(B_t) \cup \mathcal{E}(B_t)$ de mayor $V(f) - V_{\text{cerrar}} > 0$; si ninguna supera $V_{\text{cerrar}}$, parar y pasar a `cierra()`.

### 2.3 Contrato de salida en `recomienda()`, `cierra()`, [`revision.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/revision.py) y [`puerta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/puerta.py)
Para mantener compatibilidad 100 % con [`informe.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/informe.py) y [`sdsc/correr.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/correr.py):
- `podria_perder`: reportar `round(float(D(a^*; W_t)))` si $a^* \neq \text{"nada"}$, o `round(float(max_a G^+(a | r)))` cuando $a^* = \text{"nada"}$.
- En `cierra()`:
  - **Eliminar** la degradación `elif d["conclusion"] == "cambiar" and (not firme or depende_clientes): d["conclusion"] = "falta_evidencia"` de [`investigar.py:290`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L290) para `depende_clientes`: si $a^* = \delta(W_t, \dots) \neq \text{"nada"}$, la conclusión se mantiene en **`"cambiar"`**; si en el estrato `q = 0` (`espera_aleja = 0`), en `quienes_miran` o en piezas `SE_ENCIENDE` la decisión óptima cambiaría a `"nada"` o $D > L_{\max}$, se agrega la entrada correspondiente a `depende_de`, se marca `alcanza_para_decidir = False` y se calcula `etapas` mediante `por_etapas()`.
  - Cuando $a^* = \text{"nada"}$, usar la regla §3.3 del contrato (`conviene_mantener` si $G_{\max}^+ \le \epsilon_{\text{cierre}}$ y $\pi_t(\text{sin\_perdida}) \ge 0.85$; `nada_compensa` si $G_{\max}^+ \le \epsilon_{\text{cierre}}$ y $\pi_t(\text{sin\_perdida}) < 0.85$; `falta_evidencia` si algún rival vivo con $\pi_t(r) \ge 0.05$ aún tiene $G(a \mid r) > \epsilon_{\text{cierre}}$, o si una pieza `SE_ENCIENDE` / `quienes_miran` supera $\epsilon_{\text{cierre}}$).
- En [`puerta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/puerta.py): sustituir `decidir.mejor` (minimax) por la nueva regla $\delta$ restringida a los candidatos de cada tramo de `no_entran` con sus pesos `W_t`.

---

## Fase 3 — Batería de pruebas obligatorias (Compuerta 3)

### 3.1 Nueve pruebas nuevas de propiedades matemáticas en [`tests/test_contratacion.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/tests/test_contratacion.py)

1. **`test_barra_paralela_reduce_espera_en_tickets_multibebida`:** con `pedidos_grupo = 2.0`, `preparacion = 1.8 min/art` y demanda moderada (`en_cola < 0.4`), pasar de `1` a `2` baristas reduce `minutos_pico` en `>= 0.7 min` (bajando de `cobro + 2 * 1.8`) y coincide con `eventos.dia()` dentro de `10 %`.
2. **`test_arrastre_positivo_al_retirar_tras_etapa_continua`:** tras `12` días continuos de una acción que reduce `minutos_pico`, volver a `"nada"` en los días `13..78` produce flujo neto `> 0` en los nodos `q >= 1` (`esp_sensibilidad > 0`) y `== 0` en `q = 0`.
3. **`test_verosimilitud_secuencial_no_cuenta_doble_linea_base`:** en un modelo lineal-gaussiano analítico donde se observa $Y_0$ en operación base y luego $Y_1$ en etapa continua, la posterior producida por `_incorpora(Y_0)` seguido de `aplicar_y_revisar(Y_1)` coincide exactamente con la posterior conjunta exacta $p(\theta \mid Y_0, Y_1)$ (y **difiere** de la posterior sesgada que usaría $Y_0$ y $Y_1 - Y_0$ como independientes).
4. **`test_smc_balance_heuristic_imparcial_con_asignacion_desigual`:** al rejuvenecer con asignación `1800 / 124 / 124` partículas entre 3 rivales, las masas $\pi_t(r)$ y la marginal de `miran` (no medida) permanecen sin sesgo dentro del error Monte Carlo (`< 0.03`).
5. **`test_ausencia_de_paradoja_oracular`:** si `contratar_4h` es elegida por $\delta$ frente a `"nada"`, agregar al menú `contratar_8h` con alta varianza nunca hace que $\delta$ revierta a `"nada"`.
6. **`test_etapa_reversible_supera_compromiso_irrevocable_bajo_duda_equipo`:** con mezcla `55 % barra / 45 % equipo`, cerrar hoy elige `"nada"` ($D > L_{\max}$), mientras la etapa continua de `12` días con recurso en el día 12 es admisible y tiene $V_{\text{etapa}} > V_{\text{cerrar}} = 0$.
7. **`test_voi_dos_etapas_captura_triaje_de_contar_3`:** en mezcla `55 % sin_perdida / 25 % barra / 20 % equipo`, el VOI a 2 pasos de `contar_3` es `> 0` aunque en 1 paso sin prueba posterior `contar_3` nunca baste para contratar.
8. **`test_voi_bruto_no_negativo_empirico`:** con `costo_observar_dia = 0` y demora `0`, `V_obs(o) >= V_cerrar - tol_mc` en batería de casos (puntual vs difuso, cerca del límite de espera y cerca de $D \approx L_{\max}$).
9. **`test_calibracion_tasa_falso_sin_modelo_y_guarda_particulas`:** sobre `200` corridas sintéticas generadas por la propia familia física (`M_op = 2048`), `sin_modelo` ocurre en `<= 3` casos (`<= 1.5 %`), y ante un salto imposible (`+500` tickets o tiempos físicamente incompatibles con el flujo) declara `sin_modelo` tras ejecutar el refinamiento local.

### 3.2 Actualización explícita de pruebas legadas incompatibles con el nuevo contrato
Solo dos pruebas unitarias existentes codificaban explícitamente las reglas antiguas que se sustituyen y deben reemplazarse de forma documentada en el commit:
- `test_riesgo_posterior_mide_sensibilidad_a_pesos_previos_y_riesgo_economico` (`K = 3` credal sobre arrepentimiento oracular) $\to$ reemplazar por una prueba de $G(a; W)$ y $D(a; W) \le L_{\max}$ mostrando rechazo cuando `equipo/sin_perdida = 50 %` y aceptación cuando `barra = 95 %` aunque en `q = 0` pierda `0.45` turnos/día.
- `test_no_recomienda_cambiar_en_firme_si_depende_de_espera_aleja` $\to$ reemplazar por `test_recomienda_cambiar_con_etapas_y_alcanza_falso_si_depende_de_espera_aleja` (verifica `conclusion == "cambiar"`, `alcanza_para_decidir is False`, `"espera_aleja"` en `depende_de` y `etapas is not None`).

Todas las demás pruebas de `tests.test_contratacion`, `tests.test_contratacion_sdsc` y `tests.test_buffalo_v0` deben quedar **100 % en verde**.

---

## Entregable final esperado de Neon

1. Tabla numérica de la **Compuerta 0** sobre los 13 casos `f = 1.0` de `1001–1079` (cobertura antes vs después en `caja` y `barra`, y error mediano en $\Delta W$).
2. Commits atómicos separados por fase (`feat(contratacion): ...` para Fase 0, Fase 1 y Fase 2+3), de modo que el efecto de corregir el modelo físico pueda auditarse por separado del cambio en inferencia/decisión.
3. Salida completa en verde de:
   ```bash
   python3 -m unittest tests.test_contratacion tests.test_contratacion_sdsc tests.test_buffalo_v0 -v
   ```
   **Sin correr ningún lote ciego nuevo (`5001+`)** hasta revisión humana de los commits y de la Compuerta 0.
