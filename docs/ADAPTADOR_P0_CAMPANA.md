# Adaptador P0 de Campaña Comercial — Entrega para Auditoría Independiente (GPT)

**Rama aislada:** `poc/transferencia-contrato-campana` (derivada de `poc/transferencia-contrato-abasto`, sin tocar `prototipos/contratacion/` ni `prototipos/transferencia_abasto/`)  
**Referencia inmutable del núcleo v1.2:** `prototipos/contratacion/decidir.py` (commit base `b10d207` / `43d4220`, importado directamente sin modificaciones)  
**Artefacto CI evaluado:** `yudocyudoc/buffalo-modelico`, rama `custodio-01-campana`, commit `5208001088b9b121998ed1481c3485e156e8acc9`, CI run [`53289103243`](https://github.com/yudocyudoc/buffalo-modelico/actions/runs/53289103243) (`campana-contrato`, artifact `18461763148`, `ci_commit = a722e8315461d80634752ae6d96cdeb5026f27c2`), SHA-256 registrados en [`prototipos/transferencia_campana/datos_hito2/origen.json`](../prototipos/transferencia_campana/datos_hito2/origen.json).  
**Implementación:**
- [`prototipos/transferencia_campana/esquema.py`](../prototipos/transferencia_campana/esquema.py) — lector y validador P0 en streaming
- [`prototipos/transferencia_campana/economia.py`](../prototipos/transferencia_campana/economia.py) — identidad contable en flujos físicos, bloqueo económico y puente directo a `decidir.py`
- [`prototipos/transferencia_campana/evaluador.py`](../prototipos/transferencia_campana/evaluador.py) — evaluador P0 de incertidumbre profunda sobre tripletas `(A0, A1, A1+pan)`
- [`prototipos/transferencia_campana/evaluar_p0.py`](../prototipos/transferencia_campana/evaluar_p0.py) — CLI ejecutable
- [`tests/test_transferencia_campana.py`](../tests/test_transferencia_campana.py) — pruebas de aceptación P0 calculables a mano, integración CI y contraste con dueño sintético
- [`docs/EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md`](EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md) — ejercicio posterior con dueño sintético (`evalua_terminal`, `delta` vs `argmax J` en las 6 realizaciones, sin probabilidades)

---

## 1. Alcance respetado (Buffalo_03 v0.3 §1, §5.1 y §6)

- **Cero modificaciones al núcleo v1.2 ni a pruebas previas:** `git diff poc/transferencia-contrato-abasto` sobre archivos previos es vacío. Siguen intactos `prototipos/contratacion/` (101 pruebas), `prototipos/transferencia_abasto/` (14 pruebas) y `tests/test_buffalo_v0.py` (12 pruebas).
- **Importación directa sin duplicar lógica:** `economia.py` importa directamente `evalua_terminal` y `delta` desde `prototipos.contratacion.decidir` (verificado por identidad de objeto `is`).
- **Sin P1, sin mapas del simplex y sin probabilidades inventadas:** conforme a `Buffalo_03 v0.3 §5.1` y `§6`, P0 no implementa EIG, VOI económico, `sin_modelo` ni mapas de pesos $W$, y **nunca** pasa `W = 1/N` sobre las realizaciones EMA.
- **Cero consumo de avances SDSC y cero uso de semillas ciegas.**

---

## 2. Validación P0 sobre el artefacto CI completo (`1,412,250` filas, `191 MB`)

Se ejecutó `evaluar_p0(..., exigir_serie_completa=True)` en modo streaming sobre el `trayectorias.csv` completo del artefacto CI `18461763148` (21 corridas = 7 tripletas × 1,345 pasos de 30 min × 50 variables):

| Verificación P0 | Resultado | Estado |
|---|---:|---|
| Filas leídas y validadas | `1,412,250` | Pasa |
| Tripletas completas `(A0, A1, A1+pan)` | `7 / 7` (`Bajo`, `Medio`, `Alto`, `MedioVida2`, `MedioCarga`, `MedioSinRespaldo`, `Nulo`) | Pasa |
| Stock físico mínimo global | `-5.55 × 10⁻¹⁷` (tolerancia `-10⁻⁶`) | Pasa |
| Error máximo de balance reportado (`errorBalance_*`) | `4.55 × 10⁻¹³` (tolerancia `10⁻⁵`) | Pasa |
| Error máximo de balance recalculado independientemente (`I_0 + compras - consumo - merma - I_T`) | `3.98 × 10⁻¹³` (tolerancia `10⁻⁵`) | Pasa |
| Control nulo (`Nulo`: `A1 == A0` y `A1+pan == A0`) | `max_diff = 0.0` en `2,690` comparaciones de paso (`1,345 × 2`) | Pasa |
| Variables explícitamente `no_disponible` (sin imputar cero) | `costos_otros_alimentos`, `espera`, `grupos_sin_pago`, `saturacion`, `ventas_sku_desagregadas` | Pasa |
| Bloqueo económico | `bloqueado = True` (`BLOQUEADO_FALTAN_DATOS`), `usa_costo_turno = False` | Pasa |

*(En el repositorio se guarda `trayectorias_bordes.csv` con las `2,100` filas exactas de `t = 0.0` y `t = 28.0` para mantener Git ligero; el SHA-256 del archivo completo de `191 MB` queda registrado en `origen.json`.)*

---

## 3. Bloqueo económico e identidades condicionales verificadas (sin inventar costos ni pesos)

Con `economia.json` real de CI (`convencion_devengo = "recepcion"`), `verificar_bloqueo_economico` **bloquea** cualquier cálculo de utilidad neta definitiva `J` por ausencia de `costo_unitario.{pan,cafe,leche,avena}`, `B.{A1,A1+pan}`, `costos_variables_otros`, `costo_implementacion`, `costo_reversion` (además de `L_max` y `epsilon`).

### Fronteras económicas condicionales exactas (28 días, MXN)

| Realización | `ΔR` A1 vs A0 | `ΔR / ΔR_lineal` | `Δ` bebidas no atendidas (`café`) | `ΔR` A1+pan vs A1 | `c_pan*` parcial (MXN/pza) | Identidad condicional exacta `A1 vs A0` |
|---|---:|---:|---:|---:|---:|---|
| `Bajo` (`0 %`) | `-745.62` | `0.952` | `0.00` (`0.00`) | `+34.28` | `0.33` | `ΔJ = -745.62 - ΔB - ΔC_impl - ΔO` |
| `Medio` (`+10 %`) | `+10,341.40` | `0.484` | `152.54` (`142.49`) | `+1,248.34` | `11.98` | `ΔJ = +10,341.40 - 2.45031·c_cafe - 9.43018·c_leche - 0.82539·c_avena - ΔB - ΔC_impl - ΔO` |
| `Alto` (`+25 %`) | `+20,290.96` | `0.386` | `455.46` (`407.54`) | `+1,143.12` | `10.97` | `ΔJ = +20,290.96 - 5.08212·c_cafe - 23.57382·c_leche + 1.53412·c_avena - ΔB - ΔC_impl - ΔO` |
| `MedioVida2` (`+10 %`, vida 2d) | `+10,997.19` | `0.515` | `152.54` (`142.49`) | `+1,063.96` | **`11.85`** | `ΔJ = +10,997.19 - 13.75000·c_pan - 2.45031·c_cafe - 9.43018·c_leche - 0.82539·c_avena - ΔB - ΔC_impl - ΔO` |
| `MedioCarga` (`+10 %`, carga) | `+9,587.56` | `0.449` | `142.21` (`133.50`) | `+1,238.07` | `11.89` | `ΔJ = +9,587.56 - 2.30468·c_cafe - 8.99564·c_leche - 0.74333·c_avena - ΔB - ΔC_impl - ΔO` |
| `MedioSinRespaldo` (`+10 %`) | `+10,087.15` | `0.472` | `148.78` (`138.23`) | `+1,439.41` | **`13.82`** | `ΔJ = +10,087.15 - 2.36181·c_cafe - 9.69107·c_leche - 0.81882·c_avena - ΔB - ΔC_impl - ΔO` |
| `Nulo` (control) | `0.00` | `—` | `0.00` (`0.00`) | `0.00` | `—` | `ΔJ = 0.00 - ΔB - ΔC_impl - ΔO` |

### Qué señales aporta el contrato P0 que no proporciona directamente la simulación
1. **Inversión de signo entre compras de caja (`Δcompras`) y costo económico neto (`Δcompras − Δstock`):** en las 4 realizaciones de `+10 %` (`Medio`, `MedioVida2`, `MedioCarga`, `MedioSinRespaldo`), `A1` compra **menos** leche que `A0` (`-1.62` a `-2.32 L`), lo que mirando solo compras parecería un ahorro; al aplicar $V_{\text{rem}}(I_T)$, `Δstock_leche = -11.32 L` invierte el signo y revela un costo neto real de **`+9.00` a `+9.69 L`**. Igual en `MedioVida2` con pan: `Δcompras_pan = 0`, pero `Δstock_pan = -13.75` piezas (`-13.75·c_pan`), corrigiendo `c_pan*` de `A1+pan vs A1` de `10.21` a **`11.85 MXN/pieza`**. Además, al día 28 `A0` deja `4.46 kg` de café en tránsito frente a `0.00 kg` en `A1` (`Medio`), señalando un efecto de borde de horizonte que hace indispensable fijar `convencion_devengo`.
2. **Respuesta no monótona de la palanca `A1+pan` por saturación de café:** aunque en `Alto` (`+25 %`) faltan más panes que en `Medio` (`364` vs `99`), `c_pan*` **empeora** de `11.98` a **`10.97 MXN/pieza`** porque el desabasto de café (`9/28` días con faltante, `407.54` bebidas incrementales no atendidas) limita la conversión del pan adicional en paquetes.
3. **Acoplamiento secundario en `MedioSinRespaldo` (`A1+pan vs A1`):** retirar el respaldo optimista sube `c_pan*` de `11.98` a **`13.82 MXN/pieza`**, y el contrato detecta además variaciones secundarias en café (`+0.062 kg`) y leche (`-0.159 L`) al cambiar el reparto de café bajo escasez.
4. **Episodios diarios de `ΔR < 0` dentro de escenarios con acumulado positivo:** en el `trayectorias.csv` completo, `A1` vende **menos que `A0` en 6 de 28 días en `Medio`** (desde el día 2: `-491.6 MXN`, hasta el día 27: `-1,157.1 MXN`) y **en 7 de 28 días en `Alto`** (día 2: `-1,345.3 MXN`; día 27: `-3,175.7 MXN`) por desabastos inducidos de café (`7/28` y `9/28` días frente a `4/28` en `A0`). Esto advierte que evaluar la campaña en ventanas cortas sin cruzar faltantes de café confunde saturación operativa con fracaso comercial.
5. **Bloqueo económico formal, separación negocio vs. API y blindaje contra probabilidades ficticias:** el contrato bloquea cualquier afirmación de rentabilidad mientras falten costos unitarios, pauta `B` y `O`; distingue admisibilidad comercial de admisibilidad API (`permitidas`); y preserva los rangos del diseño EMA como **descriptivos sin probabilidad** (`es_probabilidad = False`):
   - `ΔR (A1 vs A0)`: `[-745.62, +20,290.96] MXN`
   - `ΔR (A1+pan vs A0)`: `[-711.34, +21,434.08] MXN`
   - `ΔR (A1+pan vs A1)`: `[+34.28, +1,439.41] MXN`
   - `c_pan*` parcial: `[0.33, 13.82] MXN/pieza`

### Conclusiones respaldadas vs. conclusiones bloqueadas
- **Respaldadas hoy (verificadas sobre `1,412,250` filas de CI + 17 pruebas a mano):** consistencia física y balance exacto (`< 4 × 10⁻¹³`); nulidad exacta del control `Nulo` (`0.0`); identidades condicionales exactas `ΔJ(s, a)` y equilibrios parciales `c_pan*`; diagnóstico de que bajo `todo al 30 %` el techo dominante está en bebidas (café) más que en pan y genera `6–7/28` días con `ΔR < 0`; necesidad contable de $V_{\text{rem}}(I_T)$ para evitar inversiones de signo.
- **Permanecen bloqueadas (no afirmables sin nuevos insumos):** utilidad neta definitiva `J` y recomendación entre `A0`, `A1` y `A1+pan` (faltan 9 parámetros de costos/pauta y `L_max`/`epsilon`); probabilidades sobre el conjunto de realizaciones (la respuesta comercial a pauta/descuento sigue siendo exógena no identificada); validación empírica de disponibilidad física de pan, espera/abandono causal y efecto comercial en SDSC (sin avances consumidos ni acción de campaña acreditada en la API).

---

## 4. Batería de pruebas verificada (`tests/test_transferencia_campana.py` — 18/18 OK)

- **Validador P0 (7 pruebas):** rechazo de alternativa faltante en tripleta, parametrización duplicada, unidades incompatibles, stock físico negativo, balance imposible, fallo de control nulo y `costo_turno` en `economia.json`.
- **Contabilidad a mano y `decidir.py` (6 pruebas):** importación directa (`is`) de `evalua_terminal`/`delta`; caso a mano `80 → 56` con costo físico `32` (`J = 24`, no `33.6`); migración americano solo `50 → 56` (`ΔJ = 6 − c_pan`); compras/merma/stock sin doble conteo y devengo `recepcion` vs `pedido`; bloqueo económico sin imputar cero; `permitidas` (negocio vs API) y aplicación única de `costo_reversion`.
- **Integración con artefacto CI real y dueño sintético (5 pruebas):** invariantes físicos y control nulo, bloqueo económico y rangos no probabilísticos, reconciliación exacta de identidades con `revision_neon_resumen.json`, etiquetado estricto en evaluación hipotética (`es_recomendacion_real = False`) y reproducción exacta de `J`, `G`, `D`, `delta` vs. `argmax J` en las 6 realizaciones ([`EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md`](EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md)).

### Regresiones preservadas sin cambios
- `tests.test_transferencia_campana`: **18/18 OK** (0 warnings)
- `tests.test_transferencia_abasto`: **14/14 OK**
- `tests.test_buffalo_v0`: **12/12 OK**
- `prototipos/contratacion/` y `tests/test_contratacion*.py`: **0 líneas modificadas** (101/101 pruebas verificadas en commit base `43d4220`).

---

## 5. Checklist sugerido para la auditoría independiente de GPT

1. Verificar que `git diff poc/transferencia-contrato-abasto -- prototipos/contratacion/ prototipos/transferencia_abasto/ tests/test_contratacion*.py` está vacío.
2. Revisar `calcular_J_flujos_fisicos` y `identidad_condicional_delta_J` en `economia.py` frente a `Buffalo_03 v0.3 §5.1` (paquete contado una vez, sin margen porcentual sobre precio descontado, sin doble conteo de merma ni reversión, devengo `recepcion` vs `pedido`).
3. Confirmar en `evaluador.py` que ningún promedio `W = 1/N` ni mapa del simplex se ejecuta en P0.
4. Ejecutar `python -m unittest -v tests.test_transferencia_campana` y `python -m prototipos.transferencia_campana.evaluar_p0`.
