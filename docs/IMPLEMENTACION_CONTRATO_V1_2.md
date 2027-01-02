# Implementación del Contrato Matemático Buffalo v1.2 (Fases 0, 1 y 2+3)

**Rama:** `fix/contratacion-cierre-plazo-y-sin-modelo`  
**Documentos de referencia archivados en esta rama:**
- [`docs/contrato_v1_2/revision_tecnica_buffalo.md`](contrato_v1_2/revision_tecnica_buffalo.md)
- [`docs/contrato_v1_2/contrato_matematico_buffalo_1_2.md`](contrato_v1_2/contrato_matematico_buffalo_1_2.md)
- [`docs/contrato_v1_2/especificacion_implementacion_neon.md`](contrato_v1_2/especificacion_implementacion_neon.md)
- Contexto previo: [`docs/ESTADO_ACTUAL_BUFFALO_PARA_CARBON.md`](ESTADO_ACTUAL_BUFFALO_PARA_CARBON.md)

---

## 1. Resumen ejecutivo y reglas de frontera respetadas

Se implementó por completo el contrato matemático **v1.2** en **tres commits atómicos** (`be99e17`, `406bb76`, `b10d207`), manteniendo intactas las restricciones acordadas con Carbón y GPT:

- **Frontera de código estricta:** solo se modificaron archivos bajo `prototipos/contratacion/` y `tests/test_contratacion*.py`. No se tocaron `prototipos/contratacion/sdsc/banco.py`, el simulador `SDSC`, `buffalo_lab/`, `schema/`, `buffalo/` ni `prototipos/inferencia/`.
- **Invariantes físicos preservados:** `ritmo_nuevo <= 1.0` (Buffalo no asume personal nuevo más rápido que veteranos para imitar el artefacto `q["barra"]` vs `__extra__` del generador histórico) y `rangos["preparacion"] = (0.2, 12.0)`.
- **Validación limpia:** **101/101 pruebas en verde** (0 fallos, 0 errores), incluyendo las 9 pruebas de propiedades exigidas por la especificación.
- **Sin fuga de evaluación ciega:** no se ajustaron hiperparámetros sobre `1001–1079` y no se corrió ninguna semilla ciega (`5001+` ni `6001+`).

---

## 2. Detalle por commit atómico

### Fase 0 — `be99e17`
**Mensaje:** `feat(contratacion): Fase 0 - fisica de barra por articulo, rivalidad por alivio de espera y continuidad con arrastre`

**Archivos modificados:**
- `prototipos/contratacion/jornada.py`
- `prototipos/contratacion/modelos.py`
- `prototipos/contratacion/clientes.py`
- `prototipos/contratacion/sdsc/adaptador.py`
- `tests/test_contratacion.py`
- `tests/test_contratacion_sdsc.py`

**Cambios implementados:**
1. **Paralelismo por artículo en barra:** se reemplazó la aproximación anterior por el servicio por artículo dependiente del tamaño de pedido (`articulos_pedido`) y de la capacidad paralela en barra, propagado en `jornada.py`, `modelos.py` y `sdsc/adaptador.py`.
2. **Clasificación de rivales por alivio de espera:** umbral `BAJA_ESPERA_MINIMA = 0.25` min para distinguir rivales operativos que realmente alivian la espera en barra frente a `equipo`.
3. **Continuidad dinámica de estado con arrastre:** el módulo `clientes.py` soporta propagación de estado (`estado_inicial` y `dias_ya_trabajados`) entre etapas consecutivas, cumpliendo la propiedad de semigrupo (`28d == 12d + 16d` a precisión `1e-12`) y preservando el arrastre positivo al retirar una intervención temporal.
4. **Resolución de `test_lo_que_cae_al_comparar_ya_no_sigue_en_pie`:** sin aflojar el invariante, usando `NegocioSintetico(8)` (`equipo`, `_cabe="no sé"`) donde `['barra', 'equipo']` llegan vivos a `comparacion`, cae `{'barra'}` y se verifica explícitamente `caen` no vacío y `caen & set(x.en_pie()) == set()`.

**Resultados de Compuerta 0 (aprobada antes de Fase 1):**
- Cobertura de caja: **12/13** casos dentro de banda.
- Cobertura de barra (bajo `cabe` conocido): **11/13** casos dentro de banda; mediana `|dW| = 0.330 min <= 0.35 min`.
- Continuidad y arrastre: **13/13** con arrastre positivo; semigrupo `28d == 12d + 16d` con discrepancia `< 1e-12`.
- Contraste con eventos discretos (`eventos.py`): desviación `+1.7 %`.
- Posterior de `preparacion` tras cronometraje: `0 %` de partículas por encima de `6.0` (manteniendo `(0.2, 12.0)`).

---

### Fase 1 — `406bb76`
**Mensaje:** `feat(contratacion): Fase 1 - cuadratura Q=9, verosimilitud unificada t10 sin doble conteo, SMC Balance Heuristic y sin_modelo calibrado`

**Archivos modificados:**
- `prototipos/contratacion/clientes.py`
- `prototipos/contratacion/modelos.py`
- `prototipos/contratacion/decidir.py`
- `prototipos/contratacion/investigar.py`
- `prototipos/contratacion/puerta.py`
- `prototipos/contratacion/revision.py`
- `tests/test_contratacion.py`

**Cambios implementados:**
1. **Cuadratura determinista estratificada `Q = 9`:** `cuadratura_retorno(Q=9)` en `clientes.py` + interpolación algebraica exacta en `_simula_cohorte` (verificada a `1e-12` contra `piezas.simular`), evitando la degeneración de partículas sobre el retorno de clientes.
2. **Representación conjunta `(M_op = 2048, Q = 9)` sin doble conteo:** `log_peso` único sobre la grilla operativa × cuadratura de retorno, con prior balanceado fijo en `t = 0` y verosimilitud Student-$t_{10}$ unificada por canal (eliminando el doble conteo de la línea base en actualizaciones secuenciales).
3. **Rejuvenecimiento SMC con Balance Heuristic:** re-muestreo y propuesta exacta ponderada por normalización de factibilidad `Z_j` y muestreo 100 % desde `p_0` para dimensiones no medidas (`miran`).
4. **Compuerta `sin_modelo` calibrada:** detección de desajuste estructural con guarda de refinamiento local de 32 partículas para evitar falsas alarmas por escasez de partículas.

---

### Fase 2+3 — `b10d207`
**Mensaje:** `feat(contratacion): Fase 2+3 - decisor unico delta (G, D<=L_max), etapas reversibles y VOI 2-pasos con contar_3 y bateria de pruebas`

**Archivos modificados:**
- `prototipos/contratacion/decidir.py`
- `prototipos/contratacion/investigar.py`
- `prototipos/contratacion/sdsc/adaptador.py`
- `prototipos/contratacion/puerta.py`
- `prototipos/contratacion/revision.py`
- `prototipos/contratacion/informe.py`
- `tests/test_contratacion.py`
- `tests/test_contratacion_sdsc.py`

**Cambios implementados:**
1. **Regla terminal única `delta`:**
   - `delta(J, W, permitidas, l_max, eps_cierre, actual, costo_deshacer)` en `decidir.py`.
   - Ganancia esperada `G(a; W)` sujeta al único límite de pérdida esperada de cola `D(a; W) <= L_max` (`BETA_RIESGO = 0.20`, `L_max = 0.20 * c_turno * H_0`, `eps_cierre = 1.5 * c_turno`).
   - **Corrección de trampa de etapas reversibles:** `Delta J` se ancla siempre al statu quo seguro `"nada"` (índice `0`), acreditando el ahorro de `C_des` al conservar `actual`. Con esto `D("nada") = 0` siempre es admisible y retirar una etapa provisional perdedora nunca queda bloqueado por `D > L_max`.
2. **Etapas reversibles continuas y VOI de 2 pasos:**
   - Valoración vectorizada con números aleatorios comunes (CRN) de etapas continuas (`S_ext = 64`), tope duro de desembolso por etapa `L_peor_etapa <= 16 * c_turno`, y arrastre exacto mediante `estado_actual` y `clientes.acumulado`.
   - VOI de 2 pasos para observación con triaje (`S_ext = 48`, `S_int = 16`, restringido al soporte operativo activo `w_op > 1e-6`), exclusión mutua de paquetes base (`BASES_EXCLUYENTES = {"contar_3", "medir_3", "medir_6"}`), y exposición de `contar_3` en `sdsc/adaptador.py`.
3. **Integración en el ciclo de investigación:**
   - `investigar.py` mantiene `tolera = limite_perdida` constante, rastrea `estado_actual` (reproduciéndolo tras rejuvenecimiento SMC), ejecuta etapas reversibles (`etapa_pendiente`), respeta el contrato de salida de §2.3 (`podria_perder`, cierre §3.3 cuando `a* == "nada"`) y elimina la degradación artificial de `cambiar` por `depende_clientes`.
   - Actualizaciones de contrato en `puerta.py`, `revision.py` (tupla `(idx, D, G)` compatible con mocks de 2 elementos) e `informe.py` (formato de `contar_*` y `etapa:*`).

---

## 3. Batería de pruebas verificada (101/101 en verde)

| Suite | Resultado | Cobertura relevante |
|---|---:|---|
| `tests.test_contratacion` | **59/59 OK** | `Jornada`, `Decidir`, `ElBucleEntraEnLaDecision` (50) + `Ciclo` (9) |
| `tests.test_contratacion_sdsc` | **30/30 OK** | Integración con SDSC, topes de observación (`contar_3`), sesiones y adaptador |
| `tests.test_buffalo_v0` | **12/12 OK** | Programa integrado extremo a extremo |
| **Total** | **101/101 OK** | **0 fallos, 0 errores** |

### Las 9 pruebas de propiedades exigidas por la especificación (`tests/test_contratacion.py`)
1. `test_barra_paralela_reduce_espera_en_tickets_multibebida`
2. `test_continuidad_semigrupo_28d_igual_12d_mas_16d`
3. `test_arrastre_positivo_al_retirar_tras_etapa_continua`
4. `test_verosimilitud_secuencial_no_cuenta_doble_linea_base`
5. `test_smc_balance_heuristic_imparcial_con_asignacion_desigual`
6. `test_calibracion_tasa_falso_sin_modelo_y_guarda_particulas`
7. `test_etapa_reversible_supera_compromiso_irrevocable_bajo_duda_equipo`
8. `test_voi_dos_etapas_captura_triaje_de_contar_3`
9. `test_voi_bruto_no_negativo_empirico`

### Reemplazos documentados de pruebas heredadas (§3.2)
- `test_regla_delta_rechaza_mezcla_50_50_y_acepta_barra_95_con_perdida_en_q0`
- `test_recomienda_cambiar_con_etapas_y_alcanza_falso_si_depende_de_espera_aleja`

---

## 4. Diagnóstico de solo lectura al cierre de Fase 2 (Punto 5)

**Protocolo:** solo lectura, sin modificar hiperparámetros ni código, sobre dos pares contrastantes de `1001–1079` (`1017` y `1045` con `factor = 1.0` frente a `1005` y `1031` con `factor = 0.0`). Para cada semilla se midió el estado tras `medir_3` (`H = 75d`) y tras `medir_3` + una etapa continua de 12 días (`contar = 6`, `H = 63d`) con `a = contratar_barra_08-12`.

| Semilla | `factor` | Verdad barra 91d (MXN) | `dW` real (min) | `L_max` | Etapa | `pi(barra)` | `pi(equipo)` | `pi(caja)` | `pi(sin)` | `G(a; W)` | `D(a; W)` | `delta` |
|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| **1017** | 1.0 | +14,686 | -1.15 | 4,489 | Tras `medir_3` (`75d`) | 0.507 | 0.464 | 0.008 | 0.021 | -16,116 | 17,141 | `nada` |
| **1017** | 1.0 | +14,686 | -1.15 | 4,489 | Tras `12d+6c` (`63d`) | **0.792** | 0.190 | 0.015 | 0.004 | **-3,418** | **7,900** | `nada` |
| **1045** | 1.0 | +34,818 | -1.60 | 3,550 | Tras `medir_3` (`75d`) | 0.473 | 0.423 | 0.104 | 0.000 | -10,517 | 12,830 | `nada` |
| **1045** | 1.0 | +34,818 | -1.60 | 3,550 | Tras `12d+6c` (`63d`) | **0.395** | 0.491 | 0.113 | 0.000 | **-9,954** | **11,194** | `nada` |
| **1005** | 0.0 | -13,000 | -0.94 | 4,199 | Tras `medir_3` (`75d`) | 0.168 | 0.141 | 0.692 | 0.000 | -15,701 | 16,329 | `contratar_caja_08-12` |
| **1005** | 0.0 | -13,000 | -0.94 | 4,199 | Tras `12d+6c` (`63d`) | **0.184** | 0.025 | 0.790 | 0.000 | **-12,455** | **12,918** | `contratar_caja_08-12` |
| **1031** | 0.0 | -17,647 | -0.82 | 3,891 | Tras `medir_3` (`75d`) | 0.399 | 0.350 | 0.238 | 0.013 | -10,439 | 13,753 | `nada` |
| **1031** | 0.0 | -17,647 | -0.82 | 3,891 | Tras `12d+6c` (`63d`) | **0.502** | 0.305 | 0.185 | 0.008 | **-6,200** | **10,261** | `nada` |

### Observaciones recogidas durante la etapa de 12 días (`contar = 6`)
En las cuatro semillas se mantuvo `hay_modelo = True` (`sin_modelo = False`):
- **1017 (`f = 1.0`):** `tickets_pico = +4.533`, `se_van = +0.167`, `formados = +0.079`, `pendientes = -0.282`.
- **1045 (`f = 1.0`):** `tickets_pico = +0.444`, `se_van = +1.000`, `formados = +0.028`, `pendientes = +0.148`.
- **1005 (`f = 0.0`):** `tickets_pico = +3.335`, `se_van = -1.000`, `formados = -0.153`, `pendientes = -0.319`.
- **1031 (`f = 0.0`):** `tickets_pico = +8.663`, `se_van = -0.800`, `formados = +0.104`, `pendientes = -0.078`.

---

## 5. Conclusiones diagnósticas y reservas abiertas (Carbón y GPT)

1. **Observabilidad física `barra` vs `equipo` (Reserva 1 de GPT — adquisición de `cabe`):**
   - En `1017`, la etapa de 12 días sube `pi(barra)` de `0.507` a `0.792`, recorta `D` de `17,141` a `7,900` y mejora `G` en `+$12,698`, pero deja `19.0 %` de masa en `equipo` porque con poca cola en barra `pendientes` solo cae `-0.282`.
   - En `1045` (verdad `+$34,818`, `dW = -1.60 min`), la mejora proviene de paralelismo de preparación en barra y no de cola visible (`pendientes = +0.148`, `tickets_pico = +0.444` en día 12). Al no observarse espera de barra durante la etapa ni adquirirse `cabe` explícitamente, `pi(barra)` cede de `0.473` a `0.395` frente a `equipo` (`0.491`).
2. **Sesgo económico negativo residual en `barra` (Reserva 2 de GPT):**
   - Aun con `pi(barra) = 0.792` en `1017`, `G(contratar_barra_08-12)` queda en `-$3,418` (`D = 7,900 > L_max = 4,489`), reflejando la suma de la masa residual en `equipo` (`19 %`), el peso a priori `1/3` sobre `q = 0` (sin retorno, aún no descartado al día 12) y la brecha `ritmo_nuevo <= 1.0` frente al generador histórico.
   - En el lado negativo (`f = 0.0`), la compuerta evita falsos positivos en barra tanto en `1005` como en `1031` (incluso ante una racha positiva de ruido de `+8.66` tickets/pico en `1031`). En `1005` persiste `contratar_caja_08-12` debido al ruido de abandonos fantasma del instrumento de conteo (`se_van`), asunto independiente y ya documentado antes de v1.2.
