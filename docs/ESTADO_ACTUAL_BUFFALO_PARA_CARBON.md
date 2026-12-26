# Estado actual de Buffalo (`prototipos/contratacion`) — Documento técnico para revisión de Carbon

- **Fecha:** 2026-12-26
- **Repositorio:** `yudocyudoc/buffalo-lab`
- **Rama activa:** `fix/contratacion-cierre-plazo-y-sin-modelo` (sobre `buffalo-v0`)
- **Último commit de código verificado:** `b13e35b`
- **Simulador de evaluación (externo / caja negra):** `yudocyudoc/SDSC` (rama `feat/evaluador-contratacion`)
- **Estado de pruebas automatizadas:** **91/91 en verde** (`tests.test_contratacion`, `tests.test_contratacion_sdsc`, `tests.test_buffalo_v0`)

---

## 1. Resumen ejecutivo

En la iteración reciente sobre `buffalo-v0` se corrigieron **8 defectos concretos** —primero de implementación y contrato entre componentes, después de coherencia estadística entre planificador y ejecutor, y finalmente de modelación dinámica— validando cada cambio con pruebas unitarias y lotes ciegos independientes contra SDSC bajo contabilidad económica completa a 91 días.

**Veredicto honesto del estado actual:**
1. **Seguridad e integridad restauradas:** Buffalo eliminó las contrataciones perjudiciales y los despliegues no autorizados. En los últimos **60 negocios fuera del banco inicial** (`2001–2039`, `3001–3039`, `4001–4039`), Buffalo registró **0 contrataciones malas** (`1G / 0P` en total) y `0` ejecuciones sin autorización explícita desde `9f80b18`.
2. **Brecha económica aún abierta frente a la regla sencilla:** Buffalo todavía **pierde en neto** (`−$815` a `−$849` por negocio) frente a la regla sencilla (`+$1,371`, `−$142` y `+$144` por negocio en los tres lotes de 20).
3. **Causa raíz recién expuesta con claridad matemática:** al alinear honestamente el planificador (`valor_de_investigar`) con la regla de firmeza del ejecutor (`proyectar` + riesgo credal `K = 3`), el propio planificador descubre que **una sola prueba alternada de 6+6 días (`DIAS_PRUEBA = 6`) casi nunca alcanza potencia estadística suficiente para cruzar la barra `peor_K3 <= tolera`**. Como predice que después de gastar `$3,500–$4,500` igual terminará en `falta_evidencia`, asigna valor de información negativo y deja de explorar (`iv` cayó de `6/20` a `2/20` en `4001–4039`, con `0` contrataciones).

---

## 2. Objetivo general del sistema (Buffalo-MX)

Buffalo-MX no pretende ser una heurística específica para cafeterías ni un optimizador caja negra sobre un simulador conocido. Su objetivo general es construir un **investigador científico-operacional reproducible** capaz de:

1. **Partir de registros operativos imperfectos** (POS, sensores, cronómetros, conteos) sin asumir acceso a las variables latentes del mundo real.
2. **Mantener explícitamente explicaciones estructurales rivales** (en el corte vertical de contratación: `caja`, `barra`, `equipo`, `sin_perdida`), descartando o ponderando cada rival únicamente con evidencia trazable.
3. **Decidir qué medir y cuándo experimentar mediante Valor de la Información (VOI)**, contabilizando costos directos de observación, salarios de prueba, demora temporal y riesgo económico de equivocarse.
4. **Hacer explícito lo no identificado:** evaluar de forma obligatoria si mecanismos no observados o no identificables a corto plazo (`espera_aleja`, `recomendacion`, `quienes_miran`, `fatiga`, `encargado_ajusta`, `cambio_entorno`) podrían invertir la decisión o romper su firmeza.
5. **Emitir conclusiones honestas y auditables:** distinguir claramente entre `cambiar` (en firme), `conviene_mantener`, `nada_compensa`, `falta_evidencia` y `sin_modelo`, dejando huella criptográfica de cada proyección antes de observar el resultado.

### Principios científicos emergentes (transferibles entre dominios)
Durante el trabajo previo en el recipiente de agua y el actual en cafeterías han reaparecido principios comunes:
- **Separar registros de fenómenos:** el dato observado pasa por instrumentos con ruido, sesgo y cobertura parcial.
- **Separar explicaciones compatibles de demostradas:** que una hipótesis siga siendo compatible con los datos no autoriza actuar como si fuera cierta.
- **No confundir falta de explicación con ausencia de intervención útil** ni viceversa.
- **Coherencia estricta planificador–cierre–ejecutor:** ningún componente debe asumir una política de decisión o un método de actualización distintos a los que realmente ejecuta el resto del sistema.

### Criterio de cierre económico del corte vertical
Superar o empatar con menor costo y menor riesgo de cola a una regla operativa sencilla (`prototipos/contratacion/sdsc/regla.py`) en **lotes ciegos no usados para depurar**, contabilizando íntegramente a 91 días:
$$\text{Neto}_{91} = -\text{Obs} + \text{Prb}_{\text{inm (días 1–28)}} + \text{Arrastre}_{\text{prueba (días 29–91)}} + \text{Post}_{\text{decisión (hasta día 91)}}$$

---

## 3. Arquitectura actual del módulo `prototipos/contratacion/`

```mermaid
flowchart TD
    A["Registros históricos (POS + sensor)"] --> B["cuenta.py: cuenta rápida y techo económico"]
    B --> C["modelos.py + jornada.py: población de Candidatos por rival"]
    C --> D["investigar.py (_busca): bucle de evidencia"]
    D --> E["decidir.py: valor_de_investigar (VOI bayesiano + CRN + elige_firme)"]
    E -->|Observación con vale > 0| F["usar(): medir_3 / medir_6 / contar"]
    F --> C
    E -->|Prueba con vale > 0| G["self.prueba = acción autorizada"]
    E -->|Ninguna paga costo| H["cierra(): riesgo_posterior (K=3) + revision.piezas() + puerta.py"]
    G --> H
    H --> I["proyectar(): solo ejecuta si self.prueba o conclusion == 'cambiar'"]
    I -->|Plan activo| J["aplicar_y_revisar(): actualización log-verosimilitud acumulada"]
    J -->|Era prueba| D
    J -->|Era cambio en firme| K["Revisión final y entrega.json"]
    I -->|Sin plan| K
```

### Mapa de módulos y parámetros vigentes

| Módulo | Responsabilidad | Detalles / constantes clave |
|---|---|---|
| `jornada.py` | Modelo fluido de colas dentro del día (aprox. Sakasegawa / Wang–Tipper–Banerjee, `DT=0.5 min`, bloques de `15 min`) | `FORMA=2.0`; desistimiento en puerta (`no_entran`) y abandono en caja (`abandonan`) desacoplados con conservación exacta de grupos. |
| `modelos.py` | Generación de `Candidatos`, clasificación de rivales (`caja`, `barra`, `equipo`, `sin_perdida`), métricas resumen y acumulador `log_peso` | `PERDIDA_MINIMA=0.03`; expone `minutos`, `minutos_pico`, `minutos_resto` y `tickets_resto`. |
| `clientes.py` | Dinámica de retorno de clientes y boca a boca (`inferencia/piezas.py`: `espera_aleja`, `recomendacion`) | **Dos cohortes horarias (`pico` y `resto`)**; `APRENDIZAJE=18 d`; `NIVELES=[0.75, 1.0, 1.25, 1.6]`. |
| `decidir.py` | Evaluación a horizonte completo (`vale`), verosimilitud gaussiana exacta, riesgo posterior credal (`riesgo_posterior`) y VOI (`valor_de_investigar`, `valor_de_contar`) | `DIAS_EN_JUEGO=78`, `ALCANZA=0.25`, `RAZON_PREVIA=3.0` (`K=3`), `PESO_MINIMO_RIVAL=0.01`, `DIAS_PRUEBA=6`, `DIAS_SEGUIMIENTO=24`, `Z=2.5`. |
| `revision.py` | Revisión obligatoria antes de cerrar: barre cada pieza de la biblioteca (`espera_aleja`, `recomendacion`, `encargado_ajusta`, `fatiga`, etc.) | Distingue `NO_CAMBIA`, `CAMBIA`, `IMPIDE_CERRAR` y `NO_SE_PUDO`. |
| `investigar.py` | Orquestador de la sesión (`empezar`, `buscar_evidencia`, `recomienda`, `cierra`, `proyectar`, `aplicar_y_revisar`, `avanzar`) | `DIAS_COMPROBAR=3`, `DIAS_CONTAR=6`; `proyectar()` exige `self.prueba` o `conclusion == "cambiar"`. |
| `puerta.py` | Análisis de sensibilidad a `no_entran` cuando no hay medición de puerta | Calcula umbrales y valor de contar en puerta. |
| `sdsc/adaptador.py` y `correr.py` | Adaptador HTTP a SDSC, calendario, inasistencias, pedidos por app, descuento fuera de pico, huellas y `entrega.json` | Registra todas las proyecciones y presupuesto consumido (`puntos`, `dias_naturales`, `avances`). |
| `sdsc/regla.py` | Línea base de comparación (regla sencilla) | 3 d conteo; si `max(formados, pendientes) >= 0.5`, refuerza estación mayor con turno más barato (`4 h`) durante **12 días continuos** contando fila; contrata si `margen*tickets - costo > 0` y espera no empeora. |

---

## 4. Qué se corrigió y cómo se corrigió (`buffalo-v0` → `b13e35b`)

Todas las correcciones se aplicaron una falla a la vez, con pruebas de regresión específicas por defecto:

| # | Commit | Defecto identificado | Corrección aplicada (archivos y mecanismo) | Pruebas añadidas / efecto |
|---|---|---|---|---|
| 1 | `92fef84` | `vale()` descontaba un corte futuro no validado (`por_etapas`) subestimando el riesgo real de contratar; `_espera_revision()` sostenía cambios malos sin días/avances o sin confirmación de caída en espera. | `decidir.py`: `vale()` y `_Camino._solo()` evalúan ahora `total()` a horizonte completo. `investigar.py`: `_espera_revision()` exige días/avances restantes, confirmación de mejora en espera y arrepentimiento por encima de tolerancia. | +2 pruebas en `test_contratacion.py`. |
| 2 | `1754b73` | `cierra()` solo exigía firmeza (`podria_perder <= tolera`) al cerrar `nada_compensa`, pero dejaba salir `cambiar` en firme aunque `podria_perder > tolera` (causa directa del caso `1005`). | `investigar.py` + `informe.py`: exigencia simétrica `firme = podria_perder <= tolera` al cerrar `cambiar`; si no es firme baja a `falta_evidencia` y solo marca `dejar_puesto` provisional si ya está aplicado y paga su costo diario. | +3 casos en `test_contratacion.py`. En el banco conocido de 40 casos eliminó las pérdidas de recomendaciones definitivas (`+$30,196`, `2G/0P`: `1067`, `1069`). |
| 3 | `2d5ce9c` | En casos como `2027`, al encender `espera_aleja` el arrepentimiento de `nada` saltaba de `$1,700` a `$23,700` (`> tolera`), pero como otra acción no ganaba por margen `> tolera`, `revision.py` devolvía `NO_CAMBIA` y Buffalo cerraba `nada_compensa` en firme tras 3 días. | `revision.py` + `informe.py`: se separaron las tres preguntas mediante el estado `IMPIDE_CERRAR` (rompe la firmeza de lo decidido aunque siga siendo la opción menos mala). Se verificó además que piezas `SE_ENCIENDE` que no aumentan un riesgo previo alto no se culpen espuriamente. | +2 pruebas en `test_contratacion.py`. `2027` dejó de cerrar `nada_compensa` en firme. |
| 4 | `7c373e9` | El VOI interno truncaba por caja dura (`z <= Z`) y decidía por minimax sin ponderar rivales, produciendo **valor bruto negativo de la información** (añadir medidas empeoraba la decisión simulada, p. ej. `2031` descartando `contar_al_seguir`). | `decidir.py`: actualización por verosimilitud gaussiana exacta (`_log_verosimilitud`) sobre previo igual por rival (`_log_prior`) y elección bayesiana (`_elige_bayes`). `investigar.py`: `_cuantos_contar()` compara ventana breve (`3 d`) y completa (`6 d`) eligiendo la de mayor valor neto positivo. | +3 pruebas (invarianza a ruido puro, VOI bruto no negativo, selección 3 d vs 6 d). |
| 5 | `2601a3f` | Planificador (`decidir.py`) y ejecutor (`aplicar_y_revisar` / `recomienda`) usaban reglas distintas: el ejecutor remuestreaba rivales refutados devolviéndoles peso `1.0` y tomaba minimax puro (`K = ∞`). | `modelos.py`: campo `Candidatos.log_peso`. `decidir.py`: funciones compartidas `log_peso_actual`, `pesos_rivales`, `riesgo_posterior(..., K=RAZON_PREVIA=3.0)` (conjunto credal con razón previa hasta `3×`). `investigar.py`: `aplicar_y_revisar()` acumula verosimilitud exacta sin remuestrear rivales refutados; `recomienda()` expone `sensibilidad_previos`. | +2 pruebas (sensibilidad `3:1` vs `100:1` bajo `K=3`). Suite 87/87 en verde. |
| 6 | `f5a91af` | En `cierra()`, `depende_clientes` bloqueaba `cambiar` incluso cuando apagar `espera_aleja` solo cambiaba entre dos contrataciones (p. ej. `1067`: `08-14` vs `08-12`) en vez de invertir hacia `nada`. | `investigar.py:286`: `depende_clientes` solo bloquea `cambiar` cuando `q.get("convendria") == "nada"`. | Conserva frenos en `1005`/`2039` y libera `1067`. |
| 7 | `9f80b18` | **Bug crítico de contrato en `proyectar()`** (expuesto en `3037` y `3009`): cuando `seguir_o_parar` devolvía `None` y `cierra()` declaraba `falta_evidencia`, `proyectar()` igual ejecutaba un despliegue continuo de hasta 24 días sin alternar ni contar fila (`3037: −$5,609`; `3009`: 9 d extra que destruyeron una posterior `barra = 0.719`). Además `valor_de_investigar` solo evaluaba el `argmax` de media `J` por rival (excluyendo `4 h` en `3009`) y su `_Camino` seguía asumiendo ese despliegue no autorizado. | `investigar.py`: `proyectar()` y `avanzar()` solo planifican cambio continuo si `conclusion == "cambiar"`; se aísla el RNG de `valor_de_investigar`. `decidir.py`: `_Camino.elige_firme()` alinea `valor_de_investigar` con el contrato firme del ejecutor; se evalúan **todas** las acciones permitidas del menú con números aleatorios comunes (**CRN**). | +2 pruebas (`test_proyectar_no_ejecuta_sin_decision_firme_ni_prueba_autorizada`, `test_valor_de_investigar_evalua_todas_las_acciones_permitidas`). `3009` pasó a probar `4 h` sin seguimiento destructivo; `3037` eliminó el despliegue ciego. |
| 8 | `b13e35b` | Dos sesgos dinámicos medidos contra datos reales: (a) exclusión artificial `(1 - miran)` en `abandonan` colapsaba `miran` cuando `se_van >= 1.3`, subestimando compras inmediatas en barra; (b) `minutos` promediado en 13 h diluía 3×–4× la caída de espera pico al alimentar `clientes.py`. | `jornada.py:121`: se elimina `(1 - p["miran"])` de `abandonan` preservando conservación exacta de grupos. `modelos.py` + `clientes.py`: tras ablación controlada (`1_dia` vs `2_pico_resto` vs `3_pico_hombro_valle`), se adopta `2_pico_resto` (`minutos_pico` y `minutos_resto`), capturando toda la mejora no lineal sin añadir el +50 % de cómputo de 3 cohortes (`< 1 %` de diferencia). | +2 pruebas (conservación + desacoplamiento con `miran=1.0`, y concentración del retorno en cohorte pico). **91/91 pruebas en verde.** |

---

## 5. Evidencia empírica completa por versión y lote

> **Regla metodológica de integridad:** cada lote usado para diagnosticar deja de considerarse ciego. Por ello se han usado cuatro conjuntos disjuntos: `1001–1079` (banco conocido), `2001–2039` (ciego inicial → hoy diagnóstico), `3001–3039` (ciego tras Fix 5 → hoy diagnóstico) y `4001–4039` (último ciego intacto sobre `b13e35b`). En todos los lotes, los mundos con `factor = 1.0` son SDSC exactos y el resto (`0.0`, `0.25`, `1.5`) usan el adaptador reconstruido `reaccion.py`.

### 5.1 Evolución comparativa (pesos netos a 91 días, 12 réplicas pareadas por negocio)

| Lote (`n`) | Versión / Estrategia | Neto 91 d | Pesos / neg | `obs` | `prb` total (sin obs) | `inm_28d` | `arrastre_29_91` | `post_rec_91` | Pruebas (`iv`) | Contrataciones (`G/P`) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `1001–1079` (`40`) | Buffalo Fix 1+2 (`1754b73`) *(solo post/pesos ref.)* | `+$30,196` *(post)* | — | — | — | — | — | `+$30,196` | — | `2 (2G/0P)` (`1067`, `1069`) |
| `2001–2039` (`20`) | Buffalo anterior (`buffalo-v0`) | `−$9,154` | `−$457.7` | `−$16,650` | `+$4,535` | — | — | `+$2,961` | — | `6 (3G/3P)` |
| `2001–2039` (`20`) | Buffalo Fix 1+2 (`1754b73`) | `−$9,544` | `−$477.2` | `−$10,800` | `+$1,256` | — | — | `$0` | `4` | `0 (0G/0P)` |
| `2001–2039` (`20`) | Buffalo Fix 1–4 (`7c373e9`) | `−$19,450` | `−$972.5` | `−$20,250` | `+$800` | — | — | `$0` | `7` | `0 (0G/0P)` |
| `2001–2039` (`20`) | Buffalo Fix 5 (`2601a3f`) | `−$16,297` | `−$814.9` | `−$19,800` | `+$3,503` | — | — | `$0` | `6` | `0 (0G/0P)` |
| `2001–2039` (`20`) | **Regla sencilla** | `+$27,423` | `+$1,371.2` | `−$19,800` | `+$3,502` | — | — | `+$43,721` | `6` | `2 (2G/0P)` (`2001`, `2027`) |
| `3001–3039` (`20`) | Buffalo Fix 5 ref. (`f5a91af`) | `−$16,532` | `−$826.6` | `−$16,200` | `−$2,534` | — | — | `+$2,202` | `6` | `1 (1G/0P)` (`3029`) |
| `3001–3039` (`20`) | **Regla sencilla** | `−$2,846` | `−$142.3` | `−$25,200` | `+$12,402` | — | — | `+$9,952` | `9` | `4 (2G/2P)` (`+3003,+3009,−3021,−3037`) |
| **`4001–4039` (`20`)** | **Buffalo congelado (`b13e35b`)** | **`−$16,976`** | **`−$848.8`** | **`−$15,300`** | **`−$1,676`** | **`−$1,532`** | **`−$144`** | **`$0`** | **`2`** | **`0 (0G/0P)`** |
| **`4001–4039` (`20`)** | **Regla sencilla** | **`+$2,880`** | **`+$144.0`** | **`−$16,200`** | **`+$4,749`** | **`−$4,277`** | **`+$9,026`** | **`+$14,331`** | **`4`** | **`1 (1G/0P)` (`4005`)** |

### 5.2 Detalle del último lote ciego `4001–4039` (`b13e35b`)

Casos con intervención o contratación en alguna de las dos estrategias (`5` de `20`; los otros `15` terminaron con `iv = 0` en ambas):

| Semilla | `f` | Mundo | Buffalo (`b13e35b`) | Regla sencilla |
|---|---:|---|---|---|
| `4001` | `0.00` | Reconst. | `falta_evidencia`, `iv=0`, `net=−$450` (`obs=−450`) | `falta_evidencia`, `iv=1`, `net=−$4,255` (`obs=−2,250`, `inm28=−2,258`, `arr=+253`) |
| `4005` | `0.25` | Reconst. | `falta_evidencia`, `iv=0`, `net=−$900` (`obs=−900`, `pu/pr=6,394/9,700`, `pi=0.25` unif.) | **`cambiar` `o2`**, `iv=1`, **`net=+$15,688`** (`obs=−2,250`, `inm28=+35`, `arr=+3,572`, `post=+14,331`) |
| `4009` | `0.00` | Reconst. | `falta_evidencia`, `iv=1`, **`net=−$6,069`** (`obs=−2,700`, `inm28=−1,557`, `arr=−1,812`, `sin_perdida=0.693`) | `conviene_mantener`, `iv=0`, `net=−$450` |
| `4013` | `0.25` | Reconst. | `falta_evidencia`, `iv=0`, `net=−$450` (`obs=−450`) | `falta_evidencia`, `iv=1`, `net=−$3,179` (`obs=−2,250`, `inm28=−1,843`, `arr=+914`) |
| `4029` | `1.00` | SDSC exacto | `falta_evidencia`, `iv=1`, `net=−$107` (`obs=−1,800`, `inm28=+25`, `arr=+1,668`, `equipo=0.573`) | `falta_evidencia`, `iv=1`, `net=+$1,826` (`obs=−2,250`, `inm28=−211`, `arr=+4,287`) |

Casos adicionales relevantes en `4001–4039`:
- **`4021`** (`f=1.0`, `act1=contratar_caja_08-12`, `pu/pr=4,740/6,065`) y **`4023`** (`f=0.25`, `act1=contratar_caja_08-12`, `pu/pr=11,775/15,573`): el nuevo contrato de `proyectar()` evitó dos despliegues ciegos, pero Buffalo tampoco probó ninguno de los dos (`iv=0`).

### 5.3 Tres hallazgos estructurales confirmados por las auditorías

1. **El rendimiento de prueba de Regla no es inmediato, es arrastre de retorno:** en `4001–4039`, las pruebas de Regla perdieron **`−$4,277`** en los días 1–28 (`inm_28d`), pero sus 12 días continuos de menor espera generaron **`+$9,026`** de arrastre en días 29–91. En contraste, Buffalo perdió menos en días inmediatos (`−$1,532`), pero al alternar `6+6` o no probar genera mucho menos arrastre.
2. **En 40 casos auditados (`2001–2039` + `3001–3039`), `K = 3` nunca bloqueó una contratación por sí solo (`0/40`) en `cierra()`:** `28/40` nunca probaron (`iv = 0`), `8/12` preferían `nada` ya con `K = 1`, `1/12` (`3009`) fallaba ya con `K = 1`, `2/12` (`2001`, `2039`) pasaban `K = 1` y `K = 3` y fueron bloqueados solo por `espera_aleja = 0`, y `1/12` (`3029`) contrató.
3. **Ablación controlada de cohortes (`1_dia` vs `2_pico_resto` vs `3_pico_hombro_valle`):** en `clientes.py`, el promedio de 13 h diluye la caída de espera por `w_pico ≈ 1/3`, lo que a primer orden se cancela al aplicar la caída sin diluir solo a la fracción `w_pico` de tickets. La ganancia real viene de la **no linealidad** de `espera_aleja` y el aislamiento de congestión del pico (`+14 %` a `+21 %` en `2027/3005/3027`, y volteo de `−$415` a `+$1,249` en `3003`). Dividir `resto` en `hombro + valle` añadió `< 1 %` de cambio a costa de +50 % de cómputo.

---

## 6. Cuellos de botella abiertos (foco para revisión de Carbon)

### 6.1 Cuello principal: desajuste entre potencia experimental (`6+6` días) y barra de firmeza (`K = 3`)
Este es el fenómeno central descubierto en `4001–4039`:
- En `9f80b18` hicimos algo metodológicamente correcto: alinear [`valor_de_investigar()`](prototipos/contratacion/decidir.py) con el ejecutor usando `_Camino.elige_firme(..., K=RAZON_PREVIA=3.0)`.
- La consecuencia matemática inmediata fue que `iv` cayó de `6/20` a **`2/20`** (`0` contrataciones).
- **Mecanismo:** el planificador solo evalúa **un paso miope** con un único diseño experimental fijo: prueba alternada de **6 días con / 6 días sin** (`DIAS_PRUEBA = 6`, costo `~$3,500–$4,500`). Con 6 días hábiles de tratamiento y ruido diario de tickets (`RUIDO = 1.25`), la posterior raramente empuja a `sin_perdida` lo bastante abajo como para que `peor_K3 <= tolera`. Como `_Camino.elige_firme` predice que casi todos los desenlaces de la prueba volverán a devolver `a = 0` (`nada`), el ahorro esperado de arrepentimiento es casi cero y el VOI sale negativo.
- **Implicación conceptual:** Buffalo hoy tiene **una barra de confirmación de alta exigencia (`K = 3` + veto `espera_aleja = 0`) acoplada a un instrumento experimental de baja potencia (`6+6` días, 1 sola etapa)** y a un planificador miope de 1 paso.

### 6.2 Anomalías concretas sin auditar todavía en `4001–4039`
- **`4005` (`f = 0.25`, Regla `+$15,688`, Buffalo `iv = 0`, `obs = −$900`):** Buffalo eligió `medir_6` (o dos observaciones) y aun así dejó `pu/pr = 6,394 / 9,700` con los 4 rivales intactos (`0.25` cada uno) sin autorizar prueba.
- **`4009` (`f = 0.0`, Buffalo `iv = 1`, `net = −$6,069` vs Regla `conviene_mantener`, `−$450`):** Buffalo gastó `$2,700` en observación y `−$3,369` en prueba en un negocio donde la regla ni siquiera detectó cola relevante (`max(formados, pendientes) < 0.5`).
- **Gasto basal de observación (`obs = −$15,300` en 20 negocios con solo `iv = 2`):** varios casos sin intervención (`4005`, `4015`, `4031`) están pagando `medir_6` (`$900`) en vez de `medir_3` (`$450`) cuando `valor_de_investigar` sobreestima el salto a firmeza de `medir_6`.

### 6.3 Doble compuerta `espera_aleja = 0` × `K = 3` en `revision.piezas()`
`revision.piezas()` evalúa `espera_aleja = 0` (100 % de candidatos con retorno nulo) llamando a `self._conviene`, que a su vez aplica `K = 3`. Esto exige sobrevivir simultáneamente al peor escenario estructural no identificado **y** al peor escenario de pesos previos. En el banco auditado salvó `2039` (`sin_perdida = 51.3 %`), pero bloqueó `2001` (`barra = 96.9 %`, `+$8,998` reales).

### 6.4 Sensibilidad del muestreo de `Candidatos` (`centro` top-40)
Durante el diagnóstico de `3037` observamos que ninguna de las 5 evidencias rechazaba `miran > 0.5` (`pass = 1.000`), pero el remuestreo iterativo de `buscar()` alrededor del top-40 por distancia derivó `miran` hacia `0.19`, reduciendo artificialmente la ganancia predicha de `barra`.

---

## 7. Ruta propuesta para los siguientes pasos

Manteniendo la disciplina de **un problema a la vez, sin aflojar criterios de seguridad a ciegas y validando siempre en lotes ciegos nuevos**:

### Fase A — Auditoría de solo lectura de `4005`, `4009`, `4021`, `4023`
1. Reconstruir paso a paso por qué `4005` eligió `medir_6` y obtuvo VOI `< 0` para probar barra, y por qué `4009` disparó una prueba de `−$6,069` sin cola real.
2. Cuantificar en `4005`, `4021` y `4023` qué fracción de los desenlaces simulados en `valor_de_investigar` cruzan firmeza tras `6+6` días frente a `12 d` continuos o `12+12` alternados (diagnóstico puro de potencia estadística).

### Fase B — Ampliar el espacio de diseño experimental (potencia real, no solo `6+6`)
En lugar de aflojar `K = 3`, darle al planificador **experimentos capaces de cruzar la barra**:
1. Permitir que `valor_de_investigar` compare diseños explícitos dentro del presupuesto de sesión:
   - Prueba alternada breve (`6+6` d): controla deriva semanal, menor costo si falla.
   - Prueba continua con conteo (`12` d continuos, descontando demanda fuera de pico): doble de días tratados, mayor potencia sobre tickets y captura de inicio de retorno (similar al brazo experimental que hace funcionar a la regla, pero juzgado por inferencia bayesiana/credal en vez de estimación puntual).
   - Opcionalmente, **despliegue provisional por etapas con criterio explícito de salida** cuando la evidencia experimental ya es favorable pero aún queda incertidumbre sobre retorno de largo plazo (distinguiendo «probar 2 semanas», «mantener provisionalmente hasta día `R`» y «contratación definitiva»).
2. Revisar si la evaluación de `medir_3` vs `medir_6` en `valor_de_investigar` debe reflejar que tras observar aún existe la opción de probar (evitando sobregasto en `medir_6` en casos sin cola).

### Fase C — Revisar el muestreo de `Candidatos` y la interacción `espera_aleja` × `K = 3`
1. Verificar si el remuestreo en `buscar()` colapsa artificialmente parámetros no identificados (como `miran` en `3037`) y corregirlo preservando cobertura de dimensiones no constreñidas.
2. Evaluar con criterio científico (sin optimización sobre casos pasados) si `revision.piezas()` debe evaluar sensibilidad paramétrica bajo `K = 1` (separando incertidumbre de previos de incertidumbre estructural) o mantenerse acoplada a `K = 3`.

### Fase D — Validación ciega limpia (`5001–5039`) + ablación 2×2
1. Congelar commit con pruebas unitarias en verde.
2. Correr lote ciego nuevo intacto (`5001–5039`, 20 negocios) contra regla sencilla con descomposición completa (`obs`, `inm_28d`, `arrastre_29_91`, `post_rec_91`, `neto_91`, tasa de aciertos/errores).
3. Ejecutar la ablación 2×2 acordada al inicio del proyecto: `(orden fijo vs orquestador)` × `(piezas reales vs oráculo)`.

### Fase E — Transferencia a otra clase de intervención
Probar el mismo motor de investigación (sin cambios ad hoc de dominio) en otra clase de intervención (p. ej. reasignaciones/movimientos de turno sin contratación, ajustes de precios o gestión de inventario) para validar qué capacidades son verdaderamente generales.

---

## 8. Preguntas concretas para la revisión de Carbon

1. **Potencia vs exigencia (`6+6` vs `K = 3`):** ante el hallazgo de `4001–4039` (`iv = 2/20`, `0` contrataciones porque `6+6` casi nunca alcanza a cruzar `peor_K3 <= tolera`), ¿priorizarías **ampliar los diseños experimentales** (p. ej. incorporar prueba continua de `12 d` con control fuera de pico y/o decisión en dos etapas) antes de tocar `K = 3`, o ves necesario revisar también el umbral `ALCANZA = 0.25` / `RAZON_PREVIA = 3.0`?
2. **Planificador miope (1 paso) vs secuencial:** `valor_de_investigar` hoy asume que después de una prueba no habrá otra revisión ni etapa provisional, lo que subestima el valor de experimentos que reducen mucho la incertidumbre sin cerrar todavía en firme. ¿Conviene modelar explícitamente una continuación provisional (etapa 2) dentro del VOI o mantener 1 paso con experimentos de mayor potencia?
3. **Caso `4009` (`−$6,069` sin cola real):** ¿debe existir una guarda operativa mínima antes de autorizar una prueba costosa, o el error de `4009` señala más bien un defecto de calibración del modelo / VOI que debe diagnosticarse primero sin añadir reglas ad hoc?
4. **Doble compuerta `espera_aleja = 0` × `K = 3`:** desde el punto de vista de teoría de decisión robusta, ¿es coherente exigir simultáneamente el peor caso de previos (`K = 3`) sobre el peor caso de un parámetro no identificado (`esp_sensibilidad = 0`), o debería evaluarse `espera_aleja` con `K = 1` (o tratarse mediante un plan por etapas en vez de veto binario)?
5. **Orden entre Fase B y Fase E:** ¿conviene cerrar primero el desempeño económico en contratación (`Fase A–D`) o adelantar una prueba mínima de transferencia (`Fase E`) para evitar sobreajustar el diseño experimental a las particularidades de contratar turnos?
