# Contrato Matemático Mínimo de Buffalo (`v1.2` — con Compuerta Previa de Calibración Física)

> [!WARNING]
> **Compuerta 0 (bloqueante antes de implementar el decisor):** la auditoría empírica de Claude sobre los 40 negocios publicados en [`medicion_1001_1079.jsonl`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/resultados/medicion_1001_1079.jsonl) demostró que **el cuello principal hoy no es solo el decisor, sino un sesgo físico severo del modelo hacia adelante en `barra`** (en los 13 casos con SDSC exacto `f = 1.0`, la verdad media de contratar 4 h en barra es `+2,714 MXN`, Buffalo predice `-14,434 MXN` y con verosimilitud continua `-17,993 MXN`; solo `4/13` caen en el intervalo del 90 %).
>
> Al cruzar las columnas de [`medicion_1001_1079.jsonl`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/resultados/medicion_1001_1079.jsonl) queda confirmada la causa física: **en `34 de 40` negocios (`85 %`, incluido `1001` sin pedidos por app), la espera real con `+1` barista (`e1`) es estrictamente menor que `cobro + preparacion_por_ticket` hasta por `1.29 min`**. Como [`adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py#L321) multiplica el tiempo por artículo por `por_ticket` y [`jornada.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/jornada.py#L113) modela el ticket entero como una tarea indivisible en un solo servidor (`minutos >= cobro + preparacion` por construcción), el modelo es físicamente incapaz de ver que dos baristas preparan en paralelo artículos del mismo ticket, bajando la espera `~0.9–1.6 min` incluso con `pendientes < 0.5`. Ningún decisor racional recomendará contratar en barra mientras el modelo físico prediga `-18,000 MXN`.

---

## Fase 0 obligatoria (antes del contrato de decisión): calibración física del modelo

Antes de tocar [`decidir.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py) o correr lotes ciegos nuevos, el modelo generativo (`jornada.py` + `adaptador.py` + `clientes.py`) debe superar una **compuerta de calibración predictiva** sobre bancos ya abiertos (`1001–1079`):

1. **Unidad física en barra = artículo (bebida), no ticket indivisible:** en [`jornada.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/jornada.py), la barra opera siempre en **artículos individuales** con tiempo por artículo $\tau_{\text{art}}$ (sin multiplicar `preparacion` por `por_ticket` en [`adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py#L321); si el conteo externo de `pendientes` viene en tickets sin empezar, solo se escala el observable `pendientes_a_la_vista = en_cola / escala_pendientes`). Para un ticket presencial con media $k = \text{pedidos\_grupo} \ge 1$ artículos atendido por $b_{\text{ef}}(t) = \min(\text{barra}(t) + \rho_{\text{nov}}\,\text{barra\_nuevo}(t),\, \kappa_{\text{barra}})$ manos efectivas, el tiempo medio de entrega del ticket completo en barra es:
   $$W_{\text{ticket, barra}} = W_{q,\text{art}} + \tau_{\text{art}}\!\left(1 + \frac{\max(k - 1,\, 0)}{b_{\text{ef}}}\right), \qquad W_{q,\text{art}} = \frac{\text{en\_cola} \cdot \text{BLOQUE}}{\max(\text{entregan},\, 10^{-6})}$$
   *(Para $k=1$ vale $W_{q,\text{art}} + \tau_{\text{art}}$; para $b_{\text{ef}}=1$ vale $W_{q,\text{art}} + k\,\tau_{\text{art}}$ en serie; para $b_{\text{ef}} \ge 2$ y $k > 1$ captura la reducción de espera por preparación paralela del mismo ticket incluso con $W_{q,\text{art}} \approx 0$).*
2. **Separar clasificación de cuello de botella de abandono inmediato:** [`modelos.py:rival()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py#L203-L210) hoy etiqueta como `"sin_perdida"` todo candidato con `< 3 %` de abandono/desistimiento el mismo día (`PERDIDA_MINIMA = 0.03`), aunque tenga `4–6 min` de espera reducible y pérdida futura por `espera_aleja`. Un candidato solo es `"sin_perdida"` si **tanto** la pérdida inmediata es `< 0.03` **como** la máxima reducción física de espera en pico con `+1` mano es `< 0.25 min`.
3. **Continuidad de estado al retirar una intervención (`arrastre != 0`):** en [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py), cambiar de la acción $a$ (tras $R$ días) de vuelta a `"nada"` no puede reiniciar instantáneamente $(C, w_e) \to (1, 0)$ (lo que hoy valúa en `0 MXN` el arrastre post-prueba en [`decidir.total()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L44-L54)). La trayectoria de los días $R+1 \dots H$ bajo `"nada"` debe integrarse desde el estado final $(C(R), w_e(R))$ alcanzado al terminar la etapa $R$.
4. **Criterio de aprobación de la Compuerta 0:** tras observar 3 días en los casos `f = 1.0` de `1001–1079`, los intervalos predictivos posteriores del 90 % para $\Delta W(a)$ y $J_{91}(a)$ cubren la verdad tanto en `caja` como en `barra` (cobertura empírica $\in [75\%, 95\%]$, sin sesgo de signo sistemático).

---

## Correcciones incorporadas en `v1.2` al Contrato Matemático (tras auditoría de Claude)

Se corrigen los **5 defectos bloqueantes** y los **5 excesos de complejidad** detectados sobre `v1.1`, reduciendo el decisor a su núcleo mínimo:

1. **Se elimina la utilidad exponencial $\text{CE}_\gamma$ y el apilamiento de 4 frenos:** Claude demostró que con $\omega_0 = 1/3$ en «sin retorno» y $R_{\text{tol}} = 23.4\,c_{\text{turno}}$, $\text{CE}_\gamma$ reintroduce un veto asintótico siempre que en «sin retorno» se pierdan $> 0.40$ turnos/día (lo que bloquea 9 de los 13 negocios rentables del banco, que pierden dinero en los primeros 28 días antes del retorno). En `v1.2` se usa **Valor Esperado Neto $\mathbb{E}_{W_t}[\Delta J]$ sujeto a un único límite explícito de pérdida esperada/cola**, sin apilar fricción + CARA + tope auto-excluyente.
2. **Sin doble conteo de línea base (§2.1):** una vez que una observación base ($\bar{q}_0$ de fila/salidas o $\bar{y}_0$ de POS histórico) ya actualizó `log_peso`, una etapa continua posterior **no** vuelve a condicionar sobre la resta ruidosa $\bar{q}_1 - \bar{q}_0$ como si fuera independiente de $\bar{q}_0$: condiciona directamente sobre el estadístico nuevo observado durante la etapa ($\bar{q}_1 \mid \theta$, y para tickets continuos incluye la covarianza común de referencia o deriva fuera de pico). Solo los ensayos alternados con días control *nuevos* usan la diferencia concurrente $\bar{y}_{\text{con}} - \bar{y}_{\text{sin}}$.
3. **Ecuación de etapa acoplada en el mismo $\theta$ y con arrastre post-retiro (§3.2):** el flujo de la etapa 1 y el flujo de continuación desde el día $R$ (incluido el arrastre si $a^*(W_{t+R}) = \text{"nada"}$) se evalúan sobre el **mismo** estado verdadero $\theta$ antes de integrar.
4. **Resolución de partículas adecuada ($M_{\text{op}} = 2,048$) y muestreo condicionado a tiempos cuando existen:** evita que `medir_3` deje `< 10` partículas efectivas antes de rejuvenecer.
5. **Restricción dura de espera del dueño (`espera_extra_aceptable`) y umbral alcanzable de cierre (`conviene_mantener` / `nada_compensa`):** se respeta el contrato público de [`CONTRATO.md`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/CONTRATO.md#L21) descartando opciones que violen el límite de espera del dueño, y el cierre de `"nada"` usa un umbral económico positivo $\epsilon_{\text{cierre}}$ en lugar del imposible $\mathbb{E}[\max(0, \cdot)] \le 0$.

---

## 1. Estado de creencia único y actualización sin doble conteo

### 1.1 Factorización y medida previa fija en $t = 0$
- $M_{\text{op}} = 2,048$ partículas operativas $\theta_m^{\text{op}} \in \Theta^{\text{op}}$ cruzadas con $Q = 9$ nodos estratificados de retorno $\Phi^{\text{ret}} = \{(\phi_q^{\text{ret}}, \omega_q)\}_{q=0}^{8}$ ($\omega_0 = 1/3$ sin retorno, $4$ nodos Sobol con `espera_aleja` de peso $1/12$, $4$ nodos Sobol con `espera_aleja + recomendacion` de peso $1/12$).
- Densidad previa balanceada en $t = 0$ sobre las regiones estructurales factibles $\mathcal{R}_0$:
  $$p_{\text{bal}}(\theta^{\text{op}}) = \frac{p_0(\theta^{\text{op}})}{|\mathcal{R}_0|\,\hat{P}_0\big(r(\theta^{\text{op}})\big)}\,\mathbb{I}\big[r(\theta^{\text{op}}) \in \mathcal{R}_0\big]$$
  fijada una sola vez en $t = 0$ (nunca re-uniformizada en $t > 0$).

### 1.2 Verosimilitud sobre datos nuevos independientes
Cada bloque de datos nuevos $\mathcal{D}_t$ aporta log-verosimilitud únicamente sobre **variables aleatorias aún no condicionadas**:

- **Observaciones en operación base ($t_{\text{base}}$):** `cronometrar` ($\ln \bar{t}_k$), `contar_fila` ($\ln(\bar{q}_{k,0} + 0.5)$), `contar_salidas` ($\sqrt{V_{k,0} + 3/8}$ con visibilidad $\gamma \sim \mathcal{U}(0.5, 1.0)$) y entrevista suave al dueño ($\epsilon_{\text{dueño}} = 0.10$).
- **Etapa continua ($R$ días con acción $a$, sin alternar):**
  - *Cola y salidas ($n_c$ días nuevos contados):* como $\bar{q}_{k,0}$ ya entró en `log_peso`, el canal nuevo es el **nivel bajo tratamiento** $\ln(\bar{q}_{k,1} + 0.5)$ frente a $\ln(q_k(\theta^{\text{op}}, a) + 0.5)$ con varianza $\sigma_{\text{día},k}^2 / n_c + \sigma_{\text{modelo}}^2$ (sin restar $\bar{q}_{k,0}$ ni sumar $\sigma_0^2/n_0$).
  - *Tickets en pico ($R$ días nuevos ajustados por demanda fuera de pico):* como $\lambda_m$ ya quedó anclado a la media histórica $\bar{y}_{\text{POS},0}$ de $N_{\text{hist}}$ días, la variación muestral de la media histórica respecto a la tasa latente real aporta $\sigma_{\text{tk}}^2 y_0 / N_{\text{hist}}$ una sola vez en el cambio observado $\Delta \bar{y}_{\text{pico}} = \bar{y}_{1,\text{adj}} - \bar{y}_{\text{POS},0}$, con media $\Delta y_{\text{pico}}(\theta^{\text{op}}, \phi^{\text{ret}}, R)$ y varianza $\sigma_{\text{tk}}^2 (y_1 / R + y_0 / N_{\text{hist}}) + (\sigma_{\text{deriva}} y_0)^2$ (donde $\bar{y}_{\text{POS},0}$ no tiene otro canal escalar duplicado de nivel en $\ell_t$).
- **Prueba alternada (`6+6` días nuevos concurrentes):** ninguno de los 12 días estaba en `log_peso`; entran las diferencias concurrentes $\bar{y}_{\text{con}} - \bar{y}_{\text{sin}}$ y $\bar{q}_{\text{con}} - \bar{q}_{\text{sin}}$ sobre esos 12 días nuevos.

*(Núcleo gaussiano con varianza de modelo explícita; si se usa $t_\nu$ para robustez, $\nu \ge 10$ para no inflar artificialmente los cuantiles extremos).*

### 1.3 Rejuvenecimiento SMC (*Balance Heuristic*) y compuerta `sin_modelo`
- Si $\text{ESS}_{\text{op}} < M_{\text{op}} / 4$ ($512$), se proponen $\{M_j\}$ partículas desde componentes defensivos $q_j(\theta^{\text{op}})$ (muestreando `miran` desde $p_0$ cuando no se mide puerta) y se pondera con la mezcla completa:
  $$\log \tilde{w}_{m,q}^{(t)} = \ln p_{\text{bal}}(\tilde{\theta}_m^{\text{op}}) - \ln \!\left(\sum_{j \in \mathcal{J}} \frac{M_j}{M_{\text{op}}}\,q_j(\tilde{\theta}_m^{\text{op}})\right) + \ln \omega_q + \sum_{s=0}^t \ell_s(\mathcal{D}_s \mid \tilde{\theta}_m^{\text{op}}, \phi_q^{\text{ret}})$$
- **Compuerta `sin_modelo`:** ante $D_{\min}(W_t) > Z_{\text{adm}}(K_{\text{obs}})$ (con $Z_{\text{adm}}(K_{\text{obs}})$ calibrado empíricamente al percentil $99\%$ de trayectorias simuladas desde el propio modelo con $M_{\text{op}} = 2,048$), primero se ejecuta un refinamiento local para descartar escasez de partículas; solo si persiste $D_{\min}^* > Z_{\text{adm}}(K_{\text{obs}})$ se declara `sin_modelo`.

---

## 2. Continuidad dinámica con arrastre y un solo criterio de decisión

### 2.1 Flujo acumulado de dos tramos con arrastre exacto al retirar
Sea $\mathbf{x}_0 = (C_0, w_{e,0})$ el estado inicial de clientes activos y memoria de espera en equilibrio. Para cualquier acción $a_1$ aplicada durante $R$ días seguida de una acción $a_2 \in \mathcal{A}$ (incluida $a_2 = \text{"nada"}$) durante los restantes $H_t - R$ días:
1. El tramo 1 integra [`clientes.trayectoria()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py#L80-L106) durante $R$ días desde $\mathbf{x}_0$ bajo $a_1$, produciendo el flujo neto $\Delta J_R(\theta, a_1 \mid \mathbf{x}_0)$ **y el estado final de clientes y memoria $\mathbf{x}_R(\theta, a_1) = \big(C_p(R), C_r(R), w_{e,p}(R), w_{e,r}(R)\big)$**.
2. El tramo 2 integra `clientes.trayectoria()` durante $H_t - R$ días **partiendo de $\mathbf{x}_R(\theta, a_1)$** bajo $a_2$, produciendo $\Delta J_{H_t - R}\big(\theta, a_2 \mid \mathbf{x}_R(\theta, a_1)\big) - \mathbb{I}[a_2 \neq a_1]\,C_{\text{des}}(a_1)$.
   - En particular, si $a_2 = \text{"nada"}$ (retirada tras una etapa de 12 días), $\Delta J_{H_t - R}\big(\theta, \text{"nada"} \mid \mathbf{x}_R(\theta, a_1)\big) \neq 0$: **captura exactamente el arrastre positivo (o negativo) de los clientes ganados durante los $R$ días mientras $(C, w_e)$ relaja gradualmente hacia el equilibrio**.

### 2.2 Regla de decisión simple: Valor Esperado + un único límite de riesgo
Manteniendo intacta la restricción dura del contrato externo sobre espera ([`decidir.vetadas()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L100-L104): opciones que violan `espera_extra_aceptable` quedan fuera de $\mathcal{A}_{\text{perm}}$):

Para evaluar un compromiso terminal $a \in \mathcal{A}_{\text{perm}}$ sobre $H$ días desde el estado actual $\mathbf{x}_t$ y configuración $a_{\text{act}}$, sea $\Delta J_H(\theta, a) = J_H(\theta, a \mid \mathbf{x}_t) - J_H(\theta, a_{\text{act}} \mid \mathbf{x}_t) - \mathbb{I}[a \neq a_{\text{act}}]\,C_{\text{des}}(a_{\text{act}})$. Definimos solo dos magnitudes en pesos:

1. **Ganancia neta esperada:** $G(a; W) = \mathbb{E}_{\theta \sim W}\big[\Delta J_H(\theta, a)\big]$.
2. **Pérdida esperada frente al statu quo:** $D(a; W) = \mathbb{E}_{\theta \sim W}\big[\max\big(0,\; -\Delta J_H(\theta, a)\big)\big]$.

**Única regla de admisibilidad terminal $\delta(W, H, \mathbf{x}_t, a_{\text{act}})$:**
$$\mathcal{A}_{\text{ok}}(W, H) = \Big\{a \in \mathcal{A}_{\text{perm}} \;:\; D(a; W) \le L_{\max} \Big\}, \qquad \delta(W, H, \mathbf{x}_t, a_{\text{act}}) = \arg\max_{a \in \mathcal{A}_{\text{ok}}(W, H)} G(a; W)$$
donde $a_{\text{act}} \in \mathcal{A}_{\text{ok}}$ siempre ($G(a_{\text{act}}) = 0,\; D(a_{\text{act}}) = 0$), y $L_{\max}$ es el **único parámetro de riesgo del sistema** (el presupuesto de pérdida esperada aceptable frente a no actuar, por defecto $L_{\max} = \beta_{\text{riesgo}} \cdot c_{\text{turno}} \cdot H_0$ con $\beta_{\text{riesgo}} = 0.20$, o el límite declarado por el dueño).
- Si `barra` está confirmada y en el tercio sin retorno ($q=0$) la pérdida neta residual es moderada (p. ej. $0.45$ turnos/día $\Rightarrow$ contribución a $D$ de $\frac{1}{3} \times 0.45 \times 63 / 78 \approx 0.12\,c_{\text{turno}} H_0 \le 0.20\,c_{\text{turno}} H_0$), **$D(a; W) \le L_{\max}$ NO bloquea la contratación**, permitiendo que la ganancia esperada $G(a; W) > 0$ decida.
- Si `sin_perdida` o `equipo` sigue pesando $50\%$ (`2039`), $D(a; W) \approx 0.50 + \frac{1}{6}(0.45) \approx 0.58\,c_{\text{turno}} H_0 \gg 0.20\,c_{\text{turno}} H_0$, bloqueando la contratación sin tocar `espera_aleja`.

---

## 3. Valoración acoplada por etapas y VOI

### 3.1 Ecuación acoplada de una etapa reversible $e = (a_1, R, \text{modo}, n_c) \in \mathcal{E}(B_t)$
Para toda etapa admisible en el presupuesto supervisado $B_t$ (con tope de desembolso de etapa calibrado para no auto-excluir `12 d + conteo`: $L_{\text{peor\_etapa}}(e) \le L_{\max,\text{etapa}} = 16\,c_{\text{turno}}$, que admite `12 d` de `4h` + observación y frena etapas largas de `8h` sin respaldo):

En cada estado verdadero $\theta$, la etapa genera $Y_e \sim p(\cdot \mid \theta, e)$, actualiza $W_t \mapsto W_{t+R}(Y_e)$, elige el recurso $a_2^*(Y_e) = \delta\big(W_{t+R}(Y_e), H_t - R, \mathbf{x}_R, a_{\text{puesto}}(e)\big)$ y obtiene el flujo total de campaña **evaluado sobre el mismo $\theta$**:
$$\Pi_{\text{camp}}(\theta, Y_e; e) = \Delta J_R(\theta, e \mid \mathbf{x}_t) - c_{\text{obs}}(n_c) + \Delta J_{H_t - R}\Big(\theta, a_2^*(Y_e) \;\Big|\; \mathbf{x}_R(\theta, e)\Big) - \mathbb{I}\big[a_2^*(Y_e) \neq a_{\text{puesto}}(e)\big] C_{\text{des}}(a_1)$$

El valor esperado neto de lanzar la etapa $e$ es simplemente:
$$V_{\text{etapa}}(e; W_t) = \mathbb{E}_{(\theta, Y_e) \sim W_t}\big[\Pi_{\text{camp}}(\theta, Y_e; e)\big] \qquad \big(\text{sujeto a } \mathbb{E}[\max(0, -\Pi_{\text{camp}})] \le L_{\max}\big)$$
frente al valor de cerrar hoy $V_{\text{cerrar}}(W_t) = G\big(\delta(W_t, H_t, \mathbf{x}_t, a_{\text{act}}); W_t\big)$.

### 3.2 Valor de una observación $o \in \mathcal{O}(B_t)$ con triaje a 2 pasos
$$V_{\text{obs}}(o; W_t) = -c_{\text{obs}}(o) + \mathbb{E}_{(\theta, Y_o) \sim W_t}\!\Big[ \Pi_{\text{mejor}}\big(\theta;\; W_{t+d_o}(Y_o), H_t - d_o, B_t - b_o\big) \Big]$$
donde en cada realización $Y_o$, la política en $t + d_o$ elige la opción (cerrar con $\delta$ o lanzar la mejor etapa $e^* \in \mathcal{E}(B_t - b_o)$) de mayor valor esperado admisible, y $\Pi_{\text{mejor}}(\theta; \dots)$ evalúa el flujo resultante **en el verdadero $\theta$** del escenario externo.

*(Nota sobre Blackwell: como la regla $\delta$ incluye la restricción de riesgo $D(a; W) \le L_{\max}$ y el filtro duro `vetadas`, la no-negatividad del VOI bruto **no se asume por teorema**; se verifica y monitorea empíricamente en la suite de pruebas).*

### 3.3 Cierre alcanzable de las 5 conclusiones
Al parar con $a^* = \delta(W_t, H_t, \mathbf{x}_t, a_{\text{act}})$:
1. **`sin_modelo`:** si falla la compuerta calibrada §1.3 tras refinamiento local.
2. **`cambiar` ($a^* \neq \text{"nada"}$):** informa `depende_de`, `alcanza_para_decidir` y el punto de vigilancia `etapas = (R, u)`.
3. **Cuando $a^* = \text{"nada"}$**, sea $G_{\max}^+ = \max_{a \in \mathcal{A}_{\text{perm}} \setminus \{\text{"nada"}\}} \max_{r \in \mathcal{R}_{\text{vivos}}} \mathbb{E}_{W_t}[\Delta J_{H_t}(\theta, a) \mid r]$ la mayor ganancia media condicionada a algún rival aún vivo (con $\pi_t(r) \ge 0.05$) y sea $\epsilon_{\text{cierre}} = 1.5\,c_{\text{turno}}$:
   - **`conviene_mantener`:** si $G_{\max}^+ \le \epsilon_{\text{cierre}}$ y $\pi_t(\text{sin\_perdida}) \ge 0.85$.
   - **`nada_compensa`:** si $G_{\max}^+ \le \epsilon_{\text{cierre}}$ (o cerró `cuenta_rapida`) y $\pi_t(\text{sin\_perdida}) < 0.85$.
   - **`falta_evidencia`:** si algún rival con $\pi_t(r) \ge 0.05$ aún tendría $G(a \mid r) > \epsilon_{\text{cierre}}$, pero $D(a; W_t) > L_{\max}$ impidió actuar y no queda presupuesto rentable para separarlo.

---

## 4. Orden corregido de ejecución (Ruta de Ingeniería)

1. **Compuerta 0 — Física de barra y arrastre en `jornada.py` / `adaptador.py` / `clientes.py`:**
   - Corregir el paralelismo por artículo en barra (eliminando la ceguera `minutos >= cobro + preparacion_por_ticket` que hoy viola `34/40` negocios de `1001–1079`), desacoplar `rival()` del umbral `3 %` de abandono inmediato, e implementar la continuación desde $\mathbf{x}_R = (C(R), w_e(R))$ al retirar a `"nada"`.
   - **No avanzar al paso 2** hasta que los intervalos del $90\%$ tras `medir_3` cubran la verdad a 91 días tanto en `caja` como en `barra` sobre los 13 casos `f = 1.0` de `1001–1079`.
2. **Núcleo de inferencia `v1.2` (`modelos.py` + `decidir.py` + `investigar.py`):**
   - Un solo `log_peso` `(2048, 9)` sin doble conteo de línea base, rejuvenecimiento *Balance Heuristic*, y compuerta `sin_modelo` calibrada empíricamente con refinamiento local previo.
3. **Decisor simple y VOI con etapas (`decidir.py`):**
   - Valor esperado neto con arrastre + un solo límite $D(a; W) \le L_{\max}$, verificando las pruebas matemáticas (incluida una nueva prueba explícita de **no doble conteo de línea base** comparando verosimilitud secuencial contra verosimilitud conjunta analítica $p(Y_0, Y_1 \mid \theta)$, y **arrastre positivo tras retiro**).
4. **Validación ciega intacta (`5001+`):**
   - Solo después de pasar la Compuerta 0 y las pruebas de propiedades, correr un lote ciego nuevo con potencia adecuada.
