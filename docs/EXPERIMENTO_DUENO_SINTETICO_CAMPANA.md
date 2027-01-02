# Experimento con Dueño Sintético — Evaluación Explícita de `evalua_terminal` y `delta` (Campaña Comercial)

> [!WARNING]
> **EJERCICIO SINTÉTICO / HIPOTÉTICO (`estatus_global = "HIPOTETICO_NO_RECOMENDACION"`, `es_recomendacion_real = False`).**  
> Todos los costos unitarios, presupuesto de campaña `B`, pérdida tolerable `L_max` y umbral de materialidad `epsilon` son valores hipotéticos declarados explícitamente para someter a prueba la regla terminal del contrato v1.2. **No constituyen una recomendación real para el negocio ni implican probabilidades sobre el conjunto de realizaciones EMA.**

**Rama:** `poc/transferencia-contrato-campana`  
**Documento predecesor (adaptador P0 y auditoría sin costos):** [`docs/ADAPTADOR_P0_CAMPANA.md`](ADAPTADOR_P0_CAMPANA.md)  
**Núcleo matemático reutilizado sin modificaciones:** [`prototipos/contratacion/decidir.py`](../prototipos/contratacion/decidir.py) (`evalua_terminal` y `delta`, importados directamente por identidad de objeto `is`)  
**Insumo físico congelado:** `yudocyudoc/buffalo-modelico`, rama `custodio-01-campana`, commit `5208001088b9b121998ed1481c3485e156e8acc9`, CI run [`53289103243`](https://github.com/yudocyudoc/buffalo-modelico/actions/runs/53289103243) (artifact `18461763148`, snapshot en [`prototipos/transferencia_campana/datos_hito2/contrato_ci/`](../prototipos/transferencia_campana/datos_hito2/contrato_ci/)).  
**Verificación automatizada:** `test_experimento_dueno_sintetico_seis_realizaciones_y_contraste_argmax_J` en [`tests/test_transferencia_campana.py`](../tests/test_transferencia_campana.py).

---

## 1. Parámetros declarados del dueño sintético

Se emplean exactamente los costos hipotéticos ya presentes en `_economia_hipotetica_completa` de [`tests/test_transferencia_campana.py`](../tests/test_transferencia_campana.py), con convención de devengo por recepción (`convencion_devengo = "recepcion"`) y evaluación realización por realización (`K = 1`, `W = [1.0]`, **sin asignar probabilidades al conjunto**):

| Parámetro | Valor declarado | Unidad / Estatus |
|---|---:|---|
| `costo_unitario.pan` | `12.00` | MXN/pieza (hipotético) |
| `costo_unitario.cafe` | `200.00` | MXN/kg (hipotético) |
| `costo_unitario.leche` | `28.00` | MXN/L (hipotético) |
| `costo_unitario.avena` | `42.00` | MXN/L (hipotético) |
| Presupuesto de campaña `B(A0)` | `0.00` | MXN (sin campaña) |
| Presupuesto de campaña `B(A1)` y `B(A1+pan)` | `10,000.00` | MXN (hipotético) |
| `costos_variables_otros` (`O`) | `0.00` | MXN en las 3 acciones (hipotético) |
| `costo_implementacion` (`C_impl`) | `0.00` | MXN en las 3 acciones (hipotético) |
| Estado inicial `actual` | `0` (`A0`) | Sin intervención previa (`costo_reversion` no aplica en `t = 0`) |
| Pérdida esperada tolerable `L_max` | `2,000.00` | MXN (hipotético) |
| Umbral de materialidad `epsilon` | `250.00` | MXN (hipotético) |
| Pesos `W` | `[1.0]` por realización | Evaluación puntual sin probabilidad sobre el ensemble EMA |
| Máscaras de admisibilidad `permitidas` | Negocio `(True, True, True)` / API `(True, False, False)` | Separación entre decisión de negocio y ejecutabilidad real en API SDSC |

---

## 2. Cálculo de `J` para `A0`, `A1` y `A1+pan` en las 6 realizaciones no nulas (MXN, 28 días)

Calculado mediante [`calcular_J_flujos_fisicos`](../prototipos/transferencia_campana/economia.py) sobre flujos físicos (`J = R - Σ c_k · (compras_k - ΔI_k) - B - C_impl - O`, sin doble conteo de merma y con valoración de inventario remanente $V_{\text{rem}}(I_T)$):

| Realización | `J(A0)` | `J(A1)` | `J(A1+pan)` | `ΔJ(A1 − A0)` | `ΔJ(A1+pan − A0)` | `ΔJ(A1+pan − A1)` |
|---|---:|---:|---:|---:|---:|---:|
| `Bajo` (`0 %`) | `174,055.63` | `163,310.01` | `162,094.29` | `-10,745.62` | `-11,961.34` | `-1,215.72` |
| `Medio` (`+10 %`) | `174,055.63` | `173,608.26` | `173,606.60` | `-447.38` | `-449.04` | `-1.66` |
| `Alto` (`+25 %`) | `174,055.63` | `182,734.53` | `182,627.65` | `+8,678.90` | `+8,572.02` | `-106.88` |
| `MedioVida2` (`+10 %`, vida 2d) | `174,220.63` | `174,264.05` | `174,250.38` | `+43.42` | `+29.75` | `-13.67` |
| `MedioCarga` (`+10 %`, carga) | `174,055.63` | `172,899.17` | `172,887.23` | `-1,156.47` | `-1,168.40` | `-11.93` |
| `MedioSinRespaldo` (`+10 %`) | `174,055.63` | `173,364.68` | `173,546.13` | `-690.95` | `-509.51` | `+181.45` |

**Dominancia condicional sobre el diseño (sin probabilidades):**
- `A1` **no domina** a `A0` (`ΔJ < 0` en 4 de 6 realizaciones).
- `A1+pan` **no domina** a `A1` (`ΔJ(A1+pan − A1) > 0` únicamente en `MedioSinRespaldo`, donde `c_pan = 12.00 < c_pan* = 13.82 MXN/pza`, y aun ahí ambas siguen por debajo de `A0`).

---

## 3. Ejecución explícita de `evalua_terminal` y `delta` (contrato v1.2, `W = [1.0]`)

En cada realización se invocan directamente `decidir.evalua_terminal(J_mat, [1.0], actual=0, costo_deshacer=0.0)` y `decidir.delta(J_mat, [1.0], permitidas, l_max=2000.0, eps_cierre=250.0, actual=0, costo_deshacer=0.0)`:

| Realización | `G(A0, A1, A1+pan)` | `D(A0, A1, A1+pan)` | `D <= L_max` (`2,000`) | Cumple `D <= L_max` **y** `G >= 250` (negocio) | `delta` (negocio) | `delta` (API) |
|---|---|---|---|---|---|---|
| `Bajo` | `(0.00, -10,745.62, -11,961.34)` | `(0.00, 10,745.62, 11,961.34)` | Solo `A0` | Ninguna (`A0` base) | **`A0`** | **`A0`** |
| `Medio` | `(0.00, -447.38, -449.04)` | `(0.00, 447.38, 449.04)` | `A0, A1, A1+pan` | Ninguna (`A0` base) | **`A0`** | **`A0`** |
| `Alto` | `(0.00, +8,678.90, +8,572.02)` | `(0.00, 0.00, 0.00)` | `A0, A1, A1+pan` | `A1`, `A1+pan` | **`A1`** | **`A0`** |
| `MedioVida2` | `(0.00, +43.42, +29.75)` | `(0.00, 0.00, 0.00)` | `A0, A1, A1+pan` | Ninguna (`43.42 < 250`) | **`A0`** | **`A0`** |
| `MedioCarga` | `(0.00, -1,156.47, -1,168.40)` | `(0.00, 1,156.47, 1,168.40)` | `A0, A1, A1+pan` | Ninguna (`A0` base) | **`A0`** | **`A0`** |
| `MedioSinRespaldo` | `(0.00, -690.95, -509.51)` | `(0.00, 690.95, 509.51)` | `A0, A1, A1+pan` | Ninguna (`A0` base) | **`A0`** | **`A0`** |

*(Nota: en `Bajo`, `A1` y `A1+pan` violan además el tope de pérdida tolerable `D > 2,000`. En `Medio`, `MedioCarga` y `MedioSinRespaldo`, pasan `D <= 2,000` pero fallan `G >= 250` por tener `G < 0`.)*

---

## 4. Comparación contra maximización sencilla `argmax J`

| Realización | `argmax J` | `delta` (negocio) | `delta` (API) | ¿Difieren? | Causa exacta de la diferencia |
|---|---|---|---|---|---|
| `Bajo` | `A0` | `A0` | `A0` | No | Coinciden (`ΔJ < 0`) |
| `Medio` | `A0` | `A0` | `A0` | No | Coinciden (`ΔJ < 0`) |
| `Alto` | `A1` | `A1` | `A0` | Solo en API | Máscara `permitidas = (True, False, False)` bloquea acciones no ejecutables en SDSC |
| `MedioVida2` | `A1` | `A0` | `A0` | **Sí (negocio y API)** | Umbral de materialidad `epsilon = 250`: `G(A1) = +43.42 < 250` conserva `A0` |
| `MedioCarga` | `A0` | `A0` | `A0` | No | Coinciden (`ΔJ < 0`) |
| `MedioSinRespaldo` | `A0` | `A0` | `A0` | No | Coinciden (`ΔJ < 0`) |

---

## 5. Conclusión honesta: qué aporta y qué NO aporta el contrato bajo `W = [1.0]`

1. **El núcleo de riesgo del contrato (`D <= L_max`) es matemáticamente degenerado/inactivo en evaluación puntual (`W = [1.0]`):**  
   Con un solo estado (`K = 1`, `W = [1.0]`), `evalua_terminal` colapsa a:
   $$G(a) = \Delta J(a), \qquad D(a) = \max(0, -\Delta J(a)).$$
   - Si $\Delta J(a) > 0$, entonces necesariamente $D(a) = 0 \le L_{\max}$: la restricción de riesgo **nunca** puede vetar una acción rentable.
   - Si $\Delta J(a) \le 0$, `argmax J` **ya** descarta $a$ frente a `A0` sin necesidad de `L_max`.  
   En consecuencia, bajo `W = [1.0]` el límite `D <= L_max` **no puede producir ni una sola discrepancia** respecto a `argmax J`. El verdadero trabajo del contrato v1.2 —equilibrar simultáneamente ganancia esperada $G(a; W) \ge \varepsilon$ y riesgo a la baja $D(a; W) \le L_{\max}$— **solo se activa con una creencia multiestado `W`** que combine realizaciones favorables (p. ej. `Alto`) con realizaciones adversas (p. ej. `Bajo` o `Medio`).

2. **Qué distinciones concretas SÍ aporta `delta` incluso con `W = [1.0]`:**
   - **Banda muerta de materialidad (`epsilon`):** en `MedioVida2`, evita ejecutar una campaña de \$10,000 MXN para capturar una ganancia marginal de +\$43.42 MXN (0.43 % sobre la pauta), reteniendo `A0`.
   - **Separación formal negocio vs. ejecutabilidad (`permitidas`):** en `Alto`, separa la acción óptimamente rentable en negocio (`A1`, +\$8,678.90 MXN) de la acción realmente ejecutable en la API (`A0`), evitando recomendaciones imposibles de ejecutar.
   - **Trazabilidad y etiquetado anti-engaño:** mantiene explícito `HIPOTETICO_NO_RECOMENDACION` (`es_recomendacion_real = False`) y preserva la prohibición de convertir frecuencias del diseño EMA en probabilidades.

3. **Dónde estuvo realmente el valor añadido del ejercicio completo:**  
   En P0 sin distribución `W` defendible, la contribución sustantiva vino del **adaptador contable sobre flujos físicos** (eliminar doble conteo de merma/descuento, incorporar $V_{\text{rem}}(I_T)$ revelando inversiones de signo en leche y pan, exigir bloqueo económico cuando faltan insumos reales y exponer fronteras condicionales exactas), **no** de la capa probabilística de `delta`, que permanece en espera de evidencia que sustente un `W` multiestado.

---

## 6. Reproducción exacta

```bash
python -m unittest -v tests.test_transferencia_campana
```

En particular, `TestIntegracionCIRealCampana.test_experimento_dueno_sintetico_seis_realizaciones_y_contraste_argmax_J` verifica automáticamente todas las cifras de `J`, `G`, `D`, admisibilidad, `argmax J`, `delta` negocio y `delta` API reportadas en este documento.
