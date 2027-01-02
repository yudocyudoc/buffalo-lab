# Revisión Técnica Crítica del Sistema Buffalo

**Alcance auditado:** código fuente completo de `yudocyudoc/buffalo-lab` en la rama `fix/contratacion-cierre-plazo-y-sin-modelo` (`16,282` líneas de Python + `2,245` líneas de JSON Schema), contrastado contra el reporte de estado actual (`b13e35b`) y el documento de diseño *Buffalo: sistema de investigación permanente*.

> [!IMPORTANT]
> **Tesis central de esta revisión:** Buffalo no está perdiendo contra [`regla.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/regla.py) (`-$848.8` vs `+$144.0` por negocio en `4001–4039`; `-$814.9` vs `+$1,371.2` en `2001–2039`) porque le falte el parche #9 ni porque le falten el orquestador permanente, ATMS o el compositor de moléculas. Está perdiendo porque **formuló un problema de control operacional secuencial (opciones reales reversibles) como si fuera un juicio de demostración causal irrevocable**, y porque **apiló cinco mecanismos de incertidumbre incompatibles** que hacen matemáticamente casi imposible autorizar la misma clase de decisiones para la que el modelo dinámico fue construido.

---

## 1. La formulación del problema: ¿estamos intentando resolver lo que realmente necesitamos resolver?

### 1.1 El error de categoría: demostración epistemológica ex ante vs. opción real reversible
Un dueño de cafetería con evidencia incompleta y presupuesto limitado **no necesita demostrar un teorema causal antes de actuar**. Contratar o reforzar un turno de 4 horas no es construir una planta nuclear a 78 días sin marcha atrás: es una **intervención secuencial, parcialmente reversible y generadora de flujo y señal**.

Compárese el problema que resuelve [`regla.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/regla.py) (76 líneas, cero simulación) con el problema que hoy intenta resolver [`investigar.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py):

| Dimensión | Qué resuelve [`regla.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/regla.py#L37-L75) | Qué exige hoy [`investigar.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L249-L300) |
|---|---|---|
| **Pregunta operativa** | «¿Hay cola visible ($\ge 0.5$)? Si sí, pruebo el refuerzo más barato 12 días continuos; si se paga solo y no empeora espera, se queda; si no, lo retiro.» | «¿Puedo demostrar antes del cierre que una acción supera el peor arrepentimiento oracular bajo previos adversarios ($K=3$) **y** bajo todos los mecanismos latentes no identificados?» |
| **Naturaleza del compromiso** | Reversible a los 12 días; el costo máximo de equivocarse está acotado a 2 semanas de nómina neta. | [`vale()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L90-L92) evalúa [`total()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L44-L54) como si la decisión quedara **congelada e irrevocable los 78 días completos**, inflando artificialmente el costo de equivocarse. |
| **Relación con la dinámica lenta (retorno de clientes)** | Sus 12 días continuos reducen la espera de forma sostenida y generan `+$9,026` de arrastre en días 29–91 (`4001–4039`), incluso cuando decide retirar el turno. | Alterna `6+6` días (diluyendo a la mitad la reducción media de espera) o no prueba (`iv = 2/20`), perdiendo el arrastre. |
| **Estado por defecto ante incertidumbre** | Si tras 12 días la espera bajó pero los tickets aún no pagan el turno, retira sin cerrar la hipótesis (`falta_evidencia`), habiendo pagado un experimento informativo y acotado. | Parálisis previa: como anticipa que no cruzará la barra de sentencia definitiva, asigna VOI negativo y ni siquiera ejecuta la prueba. |

### 1.2 La paradoja autodestructiva de `espera_aleja`
El propio documento aspiracional justifica usar Dinámica de Sistemas con un argumento empírico contundente: *mirar solo la ganancia inmediata engaña, porque el grueso del valor económico de reducir la espera proviene de evitar la fuga lenta de clientes activos y recuperar su retorno semanas después* (p. ej., una contratación pasa de `-711 MXN` a 28 días a `+30,029 MXN` a 91 días). Por eso construyeron [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py) con dos cohortes (`pico` y `resto`), `espera_aleja` y `recomendacion`.

Sin embargo, observen lo que hace [`cierra()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L285-L291) al llamar a [`revision.piezas()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/revision.py#L49-L105):

1. En un horizonte experimental corto (3 a 12 días), la elasticidad de retorno de largo plazo (`esp_sensibilidad`, con `esp_retardo` de 2 a 45 días y `permanencia` de 40 a 400 días en [`piezas.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/inferencia/piezas.py#L43-L72)) es **estructuralmente no identificable**. Ninguna medición de fila ni ninguna prueba alternada de `6+6` días puede identificarla.
2. En [`revision.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/revision.py#L52-L60), `_prueba` evalúa el punto `parte = 0.0`, forzando `esp_sensibilidad = 0` y `rec_tasa = 0` en el **100 % de los candidatos**.
3. Si con retorno de clientes exactamente nulo la contratación deja de convenir frente a `"nada"` por más de `tolera` (bajo $K=3$), [`revision.piezas()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/revision.py#L86-L87) marca `resultado = CAMBIA, convendria = "nada"`.
4. Acto seguido, [`cierra()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L286-L291) dispara `depende_clientes = True`, degrada `cambiar` a `falta_evidencia`, y [`proyectar()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L418-L423) deja `self.plan = None` (no hacer nada hasta el día 91).

> [!WARNING]
> **Consecuencia lógica directa:** Buffalo construyó un motor de Dinámica de Sistemas para capturar el valor del retorno lento de clientes, pero su regla de cierre **prohíbe recomendar cualquier contratación cuya rentabilidad dependa del retorno lento de clientes**. Hoy Buffalo solo puede aprobar en firme negocios donde la recuperación inmediata de abandonos en el mismo día ya pague casi todo el salario de 78 días. Para ese subconjunto trivial no hacía falta Dinámica de Sistemas.

### 1.3 La brecha entre el documento aspiracional y el problema real
El documento aspiracional (*Buffalo: sistema de investigación permanente*) acierta en sus **Seis Reglas** operativas (especialmente la Regla 3: *actuar por pasos y con límites de daño*, y la Regla 6: *manda la regla sencilla mientras Buffalo no demuestre ventaja*), pero **formula una meta arquitectónica prematura**:
- Propone construir continuidad permanente (52+ semanas, vencimientos, reapertura, memoria bitemporal, ATMS y síntesis de mecanismos faltantes con moléculas + LLM) **antes** de que el motor de decisión de una sola pregunta supere a un `if/else` de 76 líneas en 12 semanas.
- Si un investigador toma decisiones subóptimas o paralizantes en el ciclo 1, mantenerlo encendido 52 semanas con memoria bitemporal no corrige su regla de decisión: solo **acumula costos de observación y falsas alarmas** (como ya advirtió su propio experimento de 600 negocios citado en el documento aspiracional: *investigar 38 avisos falsos costó 101,400 MXN*).

---

## 2. El método científico y matemático: ¿es adecuado para decidir con evidencia incompleta y recursos limitados?

**Veredicto directo: No en su estado actual.** El código actual no aplica un método estadístico coherente, sino **cinco cálculos epistémicos distintos e incompatibles** superpuestos a lo largo de sucesivas correcciones de bugs. Esa colisión —y no solo el tamaño muestral de `6+6` días— explica matemáticamente **todas** las anomalías abiertas del reporte (`4005`, `4009`, `2001`, `3037`, el sobregasto en `medir_6` y el colapso `iv = 2/20`).

```mermaid
flowchart TD
    A["1. Muestreo y filtrado por caja dura (Z = 2.5)"] -->|"aprende() y buscar(centro)"| B["Deriva de parámetros libres + reseteo log_peso = None"]
    B -->|"usar(medir_3 / medir_6)"| C["2. Re-uniformización de rivales vivos (pi = 0.25 c/u)"]
    C -->|"riesgo_posterior(K = 3)"| D["3. Conjunto credal K=3 sobre arrepentimiento oracular"]
    D -->|"cierra(): firme <= tolera"| E["4. Confusión entre arrepentimiento oracular y pérdida real"]
    E -->|"revision.piezas() + puerta.py"| F["5. Veto determinista espera_aleja=0 + minimax K=inf en puerta"]
    F --> G["Parálisis estructural (iv = 2/20, 0 contrataciones)"]
```

### 2.1 Cinco defectos matemáticos de fondo (más allá de `DIAS_PRUEBA = 6`)

#### A. Confusión matemática entre «pérdida frente al statu quo» y «arrepentimiento frente a un oráculo multi-acción»
En [`riesgo_posterior()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L220), el vector que luego [`recomienda()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L246) bautiza como `podria_perder` se calcula así:
$$\text{falta}_{i, a} = \max_{a' \in \mathcal{A}_{\text{perm}}} J_{i, a'} - J_{i, a}$$
Y tanto [`elige_firme()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L305-L310) como [`cierra()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L285-L291) exigen $\text{peor}_K(a) \le \text{tolera}$; si no se cumple, **revierten a `actual = "nada"`** aunque $\text{peor}_K(\text{"nada"}) \gg \text{peor}_K(a)$.

Esto tiene dos fallas graves en teoría de la decisión:
1. **No mide pérdida financiera, mide costo de oportunidad contra un oráculo omnisciente sobre todo el menú.** Si el menú incluye `nada` (`0 MXN`), `contratar_barra_4h` y `contratar_barra_8h`, entonces en los candidatos con alto retorno donde `8h` gana `+40,000 MXN` y `4h` gana `+22,000 MXN`, elegir `4h` registra **`18,000 MXN` de «podría perder» (`falta`) aunque gane dinero en el 100 % de los escenarios y no pierda un solo peso**. Si `4h` y `8h` superan `tolera` por incertidumbre sobre el tamaño óptimo del turno, `elige_firme` bloquea ambas y **elige `"nada"`, que tiene el peor arrepentimiento de todos**.
2. **Existe un piso irreductible de arrepentimiento que ningún experimento corto puede bajar.** En [`modelos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py#L153) y [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py#L34-L40), cada candidato recibe al azar `de_que_tipo` $\in \{0, 1, 2\}$ (`1/3` sin retorno, `1/3` con `espera_aleja`, `1/3` con `espera_aleja + recomendacion`). Como [`diferencia()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L124-L141) con `registros=False` no depende de `c.reaccion`, **la verosimilitud de cualquier prueba alternada es idéntica para los tres tipos de reacción**. Aunque una prueba alternada durara `600+600` días y llevara $\pi(\text{barra}) \to 1$, la mezcla interna `1/3 - 1/3 - 1/3` permanece intacta, dejando un piso positivo de arrepentimiento oracular dentro del mismo rival verdadero que frecuentemente rebasa `tolera`.

#### B. Violación de coherencia planificador–ejecutor en observaciones (`medir_3` / `medir_6`)
El reporte asume que tras los commits `2601a3f` y `9f80b18` el planificador y el ejecutor quedaron alineados. **No es así para las observaciones** (que representan `-$15,300` de los `-$16,976` perdidos en `4001–4039`):
- En [`valor_de_investigar()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L395-L397), el planificador simula que `medir_3` y `medir_6` actualizarán `log_w` mediante **verosimilitud gaussiana continua** ([`_log_verosimilitud()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L184-L190)) y que además no existen los vetos de [`revision.piezas()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/revision.py#L63-L105) ni de [`puerta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/puerta.py#L33-L69). Por eso predice falsamente que pagar `medir_6` (`900 MXN`) empujará a `sin_perdida` cerca de cero y desbloqueará contrataciones en firme.
- Pero cuando el ejecutor corre [`usar()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L359-L374) $\to$ [`_incorpora()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L375-L405) $\to$ [`aprende()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L119-L133), **jamás actualiza `self.c.log_peso`** (`log_peso` solo se escribe en la línea 567 de [`investigar.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L567), después de una intervención). `_incorpora()` solo aplica una caja dura de rechazo $Z = 2.5$ (`distancia <= 1`).
- En el turno siguiente, [`log_peso_actual()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L177-L181) ve `c.log_peso is None` y llama a [`_log_prior()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L169-L174), **devolviendo exactamente peso `0.25` a todo rival que haya conservado apenas el 1 % de candidatos vivos** (`MINIMO_POR_RIVAL = 0.01`).
- **Esto explica de inmediato `4005` y `4009` sin correr una sola línea adicional:**
  - En **`4005`**, Buffalo compró `medir_6` (`-900 MXN`) creyendo que actualizaría `log_w`; al ejecutarlo tiró la verosimilitud continua a la basura, re-uniformizó los 4 rivales a `0.25` cada uno, y en el siguiente paso `probar` dio VOI `< 0`.
  - En **`4009`** ($f = 0$, sin cola real), con $Z = 2.5$ y `ERROR_MODELO = 0.25` en escala $\log(x + 0.5)$, observar una fila media de `0.2–0.3` deja vivos candidatos de borde con `formados` $\approx 1.1$, `paciencia` $\approx 3\text{ min}$ y `miran` $\approx 0.95$ (desistimiento oculto en puerta > 3 %). Un filtro bayesiano les habría asignado verosimilitud marginal ($\sim e^{-2.4^2/2} \approx 0.05$); en cambio, `_incorpora()` + [`buscar()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L106-L117) remuestrea alrededor del `top-40` de cada rival, les restituye peso previo `1:1` frente a `sin_perdida`, y luego $K=3$ los multiplica `3:1` **por encima** de `sin_perdida`, fabricando un falso arrepentimiento que dispara una prueba inútil de `-6,069 MXN`. Además, como `usadas` guarda `"medir_6"` pero no bloquea `"medir_3"` en [`adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py#L116), las fuentes quedan mal acopladas.

#### C. Remuestreo adaptativo sin corrección de importancia (`buscar(c.centro())`)
En [`modelos.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py#L75-L97), cuando quedan menos de `150` candidatos vivos, [`sortear()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py#L93-L95) genera partículas gaussianas con ancho `0.6 * std` alrededor de los 40 candidatos de menor distancia máxima de cada rival ([`centro()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/modelos.py#L216-L220)), y después [`_log_prior()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L169-L174) les asigna peso uniforme `1 / (len(g) * m.sum())`.
En Monte Carlo secuencial, **remuestrear hacia una propuesta concentrada $q(\theta)$ sin dividir los pesos por la razón $p(\theta)/q(\theta)$ destruye la medida previa**: colapsa parámetros no identificados (exactamente la deriva de `miran` hacia `0.19` que vieron en `3037`) y convierte cualquier integral posterior de VOI o riesgo en un artefacto numérico del algoritmo de búsqueda.

#### D. Ineficiencia estadística e incentivos cruzados del diseño experimental `6+6`
Comparemos la varianza de `tickets_pico` en [`diferencia()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L134-L135) para una cafetería típica ($x \approx 80$ tickets en pico, $\sigma = 1.25$):
- **Prueba alternada `6+6` de Buffalo** ($n_{\text{con}} = 6, n_{\text{sin}} = 6$, tamaño muestral efectivo $n_{\text{eff}} = (1/6 + 1/6)^{-1} = 3.0$):
  $$s_{\text{alt}} \approx 1.25 \sqrt{\frac{80}{6} + \frac{80}{6}} = 6.45 \text{ tickets/día}$$
- **Prueba continua de 12 días contra 48 días históricos ajustados por demanda fuera de pico** ($n_{\text{con}} = 12, n_{\text{sin}} = 48$, $n_{\text{eff}} = (1/12 + 1/48)^{-1} = 9.6$, deriva residual $0.02 x$):
  $$s_{\text{cont}} \approx \sqrt{1.25^2 \left(\frac{80}{48} + \frac{80}{12}\right) + (0.02 \times 80)^2} = 3.95 \text{ tickets/día}$$

Un turno de 4 horas que necesita recuperar ~8 tickets/día para pagarse representa apenas **$1.24\,\sigma$** en la prueba `6+6` (indistinguible del ruido), frente a **$>2.1\,\sigma$** en 12 días continuos. Peor aún: al haber pagado antes `medir_3` o `medir_6`, Buffalo **ya tenía medidos días base sin cambio**, pero en `6+6` vuelve a pagar 6 días adicionales de observador sin cambio y sacrifica la mitad del impulso sobre la memoria de espera de los clientes (`we`).

#### E. Apilamiento multiplicativo de conservadurismos no calibrados
Hoy una acción debe atravesar **cuatro filtros pesimistas encadenados**:
1. Inercia explícita a favor de `"nada"` (`tolera = 0.25 * costo_turno * H`, ~`6,000–9,750 MXN`).
2. Conjunto credal $K = 3$ sobre rivales (que en 40 casos auditados aportó `0/40` frenos útiles en cierre, pero sí deprime el VOI en planificación).
3. Veto de sensibilidad al extremo `espera_aleja = 0` evaluado **encima** de $K = 3$.
4. Sensibilidad de puerta en [`puerta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/puerta.py#L28-L38), que ni siquiera usa `riesgo_posterior(K=3)` sino [`decidir.mejor()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L106-L115) (**minimax puro, $K = \infty$**).

Apilar cotas de peor caso sobre cada dimensión independiente produce la **falacia del peor rincón conjunto**: un sistema que nunca comete errores de Tipo I porque jamás actúa (`0` contrataciones, `-$15,300` gastados solo en mirar).

---

### 2.2 Respuesta directa a las 5 preguntas de la Sección 8 del reporte de estado

1. **¿Potencia (`6+6` vs `12 d`) o revisar `K = 3` / `ALCANZA = 0.25`?**
   **Ninguna de las dos por separado basta, porque el bloqueo viene de la función de pérdida.** Antes de ampliar diseños experimentales, hay que corregir qué significa «firmeza»: separar **riesgo de pérdida real frente a `"nada"` en una etapa reversible** ($\mathbb{E}[\max(0, -J_{\text{etapa}}(a))]$) del **arrepentimiento oracular entre tamaños de turno** ($\max_{a'} J(a') - J(a)$), y eliminar la mezcla de caja dura + `log_peso = None` en observaciones. Hecho eso, $K = 1$ (previo uniforme sobre parámetros físicos con importancia exacta, sin remuestreo sesgado) más una restricción explícita de pérdida máxima esperada / cuantil de cola (CVaR o límite de daño del dueño) es más transparente, calibrable y dinámicamente consistente que $K = 3$. Y sí: la prueba continua de `12 d` con control fuera de pico debe sustituir o dominar a `6+6` salvo cuando `cambio_de_demanda` histórico sea alto.
2. **¿Planificador miope (1 paso) vs. secuencial con etapa provisional?**
   **No construyan un árbol POMDP multi-etapa general**, pero **sí deben evaluar la acción como opción con revisión (`por_etapas`) tanto en el ejecutor como en el planificador**. Curiosamente, [`por_etapas()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L68-L88) ya está escrita en `decidir.py`, y [`_Camino.pesos()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/decidir.py#L326-L339) ya simula una revisión a los 24 días (`DIAS_SEGUIMIENTO`), mientras que `cierra()` evalúa `vale() = total()` a 78 días sin revisión. Si la acción permitida en la realidad es **«desplegar 12–24 días con regla explícita de retiro si la espera no baja o la pérdida supera el tope»**, entonces actuar *es* la etapa 1 y la revisión *es* la etapa 2. Eso resuelve la miopía sin programación dinámica pesada.
3. **Caso `4009` (`-$6,069` sin cola real): ¿guarda operativa o defecto de calibración?**
   Es **ambas cosas**, y tienen relación directa: (a) el defecto raíz es que `_incorpora()` descarta la verosimilitud gaussiana tras observar `formados < 0.5` y `se_van = 0`, permitiendo que candidatos a $2.4\,\sigma$ pesen igual (y $3\times$ con $K=3$) que `sin_perdida`; (b) aun con verosimilitud exacta, [`cuenta_rapida()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/cuenta.py#L17-L53) y el primer conteo de 3 días existen precisamente como **triaje barato**. Si en 3 días de conteo la espera observada por Ley de Little está muy por debajo de la paciencia mínima plausible y `se_van == 0`, la actualización por verosimilitud colapsará automáticamente el peso de `caja`/`barra` sin necesidad de un `if` arbitrario.
4. **Doble compuerta `espera_aleja = 0` $\times$ `K = 3`:**
   Es **incoherente en teoría de decisión**. Si `esp_sensibilidad` es un parámetro latente no identificable a corto plazo, existen solo dos tratamientos coherentes: o (a) integrarlo bajo una distribución previa explícita aceptando que se decide por valor esperado sujeto a un **tope de daño durante el periodo de prueba/etapa** (gestión adaptativa), o (b) tratar `espera_aleja = 0` como condición para elegir entre **despliegue definitivo** vs. **despliegue provisional por etapas con corte al día $R$**, jamás como veto que fuerza `"nada"` cuando todos los modelos coinciden en que la espera bajará.
5. **¿Orden entre Fase B (cerrar contratación) y Fase E (transferencia a otra intervención)?**
   **Primero simplificar y cerrar contratación en un lote ciego limpio, luego transferir.** Transferir hoy el motor de `contratacion` a precios o inventario solo exportaría la colisión entre caja dura, remuestreo sesgado, $K=3$ y arrepentimiento oracular a un segundo dominio. Pero la simplificación de contratación debe hacerse **eliminando ad-hocismos de dominio**, no añadiendo más.

---

## 3. La arquitectura: ¿qué debemos conservar, simplificar, sustituir o eliminar?

Al inspeccionar el repositorio completo aparece un síntoma arquitectónico claro: **`buffalo-lab` contiene hoy cuatro sistemas paralelos a medio conectar**, además de un quinto sistema proyectado en el documento aspiracional:

1. **`buffalo_lab/` + `schema/expediente.schema.json` (~5,800 líneas):** registro criptográfico SPEC-001..007, validador de contratos, compuerta PySD y custodio de mundos. **Cero archivos** de `buffalo/` o `prototipos/` lo importan.
2. **`prototipos/inferencia/` (~3,590 líneas):** motor inverso diario con 9 piezas + 3 comodines, su propia `cuenta.py` y su propio orquestador `investigar.py` (identifica la causa en 9/24 casos sintéticos y 0/1 reales; no lee turnos ni tabla de precios).
3. **`prototipos/contratacion/` (~3,950 líneas):** modelo fluido intradía (`jornada.py`), retorno en 2 cohortes (`clientes.py`), su propia `cuenta.py`, su propio bucle `investigar.py` y adaptador SDSC.
4. **`buffalo/` (`buffalo-v0`, ~1,570 líneas):** un cuarto orquestador lineal (`registros` $\to$ `explicar` $\to$ `caja_y_barra` $\to$ `contratar`) con una memoria JSONL minimalista de **45 líneas** ([`memoria.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/memoria.py)), un **tercer** modelo de colas por eventos discretos ([`caja_y_barra.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/piezas/caja_y_barra.py), cuyo cálculo de cambio de puesto falló su propio examen y no modela abandonos ni retorno), y una compuerta adicional ([`compuerta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/compuerta.py)) que bloquea toda acción con datos críticos pendientes (y no ejecuta pruebas).

```mermaid
flowchart LR
    subgraph Hoy["Estado actual en buffalo-lab (4 estratos + aspiracional)"]
        S1["buffalo_lab/ + JSON Schema (5,800 LOC sin importadores)"]
        S2["prototipos/inferencia/ (3,590 LOC, 9 piezas, 9/24 causas)"]
        S3["prototipos/contratacion/ (3,950 LOC, 5 cálculos epistémicos)"]
        S4["buffalo/ v0 (1,570 LOC, 3er modelo colas, sin pruebas)"]
        S5["Aspiracional: ATMS + Moléculas + LLM + Bitemporal 52 sem"]
    end

    subgraph Propuesta["Núcleo mínimo justificado"]
        N1["Memoria append-only + pre-registro SHA-256 (buffalo/memoria.py)"]
        N2["Higiene de datos y cuenta rápida (registros.py + cuenta.py)"]
        N3["Física operativa validada (jornada.py + ODE retorno 2 cohortes)"]
        N4["Un solo motor SMC/Bayes + Decisión por etapas con tope de daño"]
        N5["Banco ciego SDSC + línea base regla.py"]
    end

    Hoy -->|"Poda radical"| Propuesta
```

### 3.1 Matriz de decisiones arquitectónicas

| Acción | Componentes concretos | Justificación técnica y empírica |
|---|---|---|
| **CONSERVAR** *(lo que sí demostró valor diferencial)* | 1. **Disciplina de evaluación:** lotes ciegos de un solo uso contra [`regla.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/regla.py), contabilidad completa a 91 días y huella SHA-256 previa a observar ([`huella()`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/investigar.py#L54-L55)).<br>2. **Física intradía y acoplamiento lento:** [`jornada.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/jornada.py) (aprox. fluida Sakasegawa validada contra eventos y OpenModelica a `< 0.1 %`) + retorno en 2 cohortes (`pico`/`resto`) de [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py).<br>3. **Higiene y triaje antes de simular:** cruce POS/comandas ([`registros.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/piezas/registros.py)), descuento fuera de pico y calendario/inasistencias ([`adaptador.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/adaptador.py)), y techo económico rápido ([`cuenta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/cuenta.py)).<br>4. **Memoria simple y contrato de respuesta:** [`buffalo/memoria.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/memoria.py) (45 LOC) y [`buffalo/respuesta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/respuesta.py) (84 LOC). | Son las únicas piezas con respaldo empírico claro en sus propios experimentos (`40/48` en cuenta rápida, `257` folios recuperados en M2, `+14 %` a `+21 %` en ablación de 2 cohortes, `0` trampas post-hoc gracias a la huella previa). |
| **SIMPLIFICAR** *(reducir grados de libertad y duplicación)* | 1. **Unificar a una sola representación de incertidumbre:** un banco fijo (Cuasi-Monte Carlo / Sobol o Latin Hypercube estratificado por rival, $N \approx 2,000–4,000$) con **pesos de log-verosimilitud acumulados desde la primera observación hasta la última prueba**, sin cajas duras `Z = 2.5` para filtrar ni remuestreo sin pesos.<br>2. **Extraer las 40 líneas de ODE de retorno/fatiga** usadas por [`clientes.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/clientes.py) para no acoplar la decisión operativa a las 3,590 líneas de `prototipos/inferencia`.<br>3. **Reducir [`revision.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/revision.py) y [`puerta.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/puerta.py):** que informen qué variable latente separa la decisión a largo plazo y fijen el **umbral de parada de la etapa provisional**, en lugar de actuar como vetos binarios sobre $K=3$. | Elimina de raíz las anomalías de `4005` (`log_peso = None`), `4009` (candidatos de esquina inflados por $K=3$) y `3037` (deriva de `miran` al remuestrear top-40), reduciendo código y tiempo de cómputo. |
| **SUSTITUIR** *(cambiar el núcleo matemático de decisión)* | 1. **Sustituir `cierre en firme irrevocable` por `decisión secuencial con pérdida acotada`:** tres salidas operativas reales: `mantener`, `probar / desplegar etapa reversible (12–24 d con regla de corte explícita)` y `confirmar tras etapa`.<br>2. **Sustituir `podria_perder = arrepentimiento oracular bajo K=3`** por **valor esperado neto $\mathbb{E}[J(a)]$ sujeto a un límite explícito de pérdida en la etapa inicial** ($\mathbb{P}(\text{pérdida}_{\text{etapa}} > L_{\max}) \le \alpha$ o $\text{CVaR}_\alpha$) y ventaja positiva frente al statu quo.<br>3. **Sustituir el experimento único `6+6` alternado** por comparación en VOI entre: (i) conteo corto de triaje (`3 d`), y (ii) **despliegue experimental continuo (`12 d`) usando la línea base histórica + control fuera de pico** (reservando alternancia solo cuando haya deriva fuerte no controlable). | Alinea las matemáticas con la Gestión Adaptativa Activa que proclama el diseño: una prueba continua de 12 días tiene $>3\times$ más información sobre tickets que `6+6`, cuesta menos en observación repetida y activa el arrastre real de retorno de clientes. |
| **ELIMINAR / CONGELAR** *(deuda especulativa sin justificación actual)* | 1. **Archivar `buffalo_lab/` + `schema/expediente.schema.json` (~5,800 LOC):** protocolo pesado que ninguna pieza productiva usa y cuyo costo burocrático ustedes mismos documentaron (*878 revisiones para dos hipótesis*). [`buffalo/memoria.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/memoria.py) hace el 90 % del trabajo útil en 45 líneas.<br>2. **Retirar el modelo de colas duplicado en [`buffalo/piezas/caja_y_barra.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/buffalo/piezas/caja_y_barra.py):** conservar solo sus extractores empíricos de tiempos (`cobros_sin_ocio`, `preparaciones`) como insumos de medición para `jornada.py`, eliminando mantener dos simuladores de colas contradictorios.<br>3. **Congelar por completo la integración de ATMS, compositor de Moléculas de Hines, propuesta de mecanismos por LLM y los 4 mecanismos de continuidad permanente a 52 semanas.** | En sus propios experimentos: ATMS tardó 75 min vs 2 min para dar lo mismo; Moléculas no soporta aún lazos de realimentación y cambió `0` decisiones en `THREE_ARMS_V2`; LLM como crítico mejoró `0` decisiones (`X1-b`). Integrarlos ahora violaría la Regla 8 de [`docs/specs/README.md`](file:///home/antigravity/yudocyudoc/buffalo-lab/docs/specs/README.md#L14). |

---

## 4. Criterio de disciplina para salir del ciclo «bugs $\leftrightarrow$ frameworks»

> [!CAUTION]
> **Regla de compuerta para el equipo:** Ningún marco nuevo (orquestador multitema permanente, memoria bitemporal, ATMS, moléculas, LLM) entra al repositorio activo mientras el motor de decisión de una sola intervención no supere o empate con menor riesgo de cola a [`regla.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/regla.py) en un lote ciego intacto (`n >= 40` para tener potencia estadística real, dado $\text{DE} \approx 9,000\text{ MXN}$ documentada en el diseño).

La ruta mínima que sí ataca la raíz —en tres movimientos estructurales, no en parches incrementales— es:

1. **Unificar la inferencia (`1` solo cálculo bayesiano sobre partículas fijas/estratificadas):** que toda observación (`cronometrar`, `contar_fila`, `contar_salidas`, `probar`) actualice exactamente el mismo vector `log_peso` por verosimilitud (con sobredispersión / colas pesadas $t$-Student para tolerar error de modelo sin cajas duras `Z = 2.5` ni remuestreo sesgado `buscar(centro)`).
2. **Reformular la regla de acción como opción por etapas con límite de daño:** medir el riesgo como **pérdida frente a `"nada"` hasta la fecha de revisión $R$** (no arrepentimiento contra un oráculo a 78 días que conoce `reaccion` y el turno exacto), convirtiendo `espera_aleja` de un veto paralizante en la razón exacta para exigir revisión en el día $R$.
3. **Dar al VOI el brazo continuo de 12 días con línea base histórica + control fuera de pico** (y triaje previo de 3 días, no `medir_6` + `6+6`), validando el sistema resultante en un lote ciego nuevo contra [`regla.py`](file:///home/antigravity/yudocyudoc/buffalo-lab/prototipos/contratacion/sdsc/regla.py) y contra una ablación sin VOI (orden fijo).
