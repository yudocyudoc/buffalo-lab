# Evaluación del Contrato Matemático v2 sobre `CampanaSD.mo` y Reducción de Escenarios

> [!WARNING]
> **SIN RECOMENDACIÓN DEFINITIVA REAL (`estatus_real = "BLOQUEADO_FALTAN_DATOS"`, `es_recomendacion_real = False`, `es_probabilidad = False`).**  
> En `economia_sd.json` tres costos críticos son explícitamente `null` (`costo_otros_alimentos`, `costo_implementacion`, `costo_capital_extra`) y los costos unitarios, pauta `B = 10,000`, `L_max = 2,000` y `epsilon = 250` son valores hipotéticos previos. **No se imputa cero a ningún rubro faltante ni se trata la malla 0–30 % como una distribución de probabilidad.**

**Rama:** `poc/campana-sd-contrato` (derivada de `feat/contrato-nucleo-v2@38be08c`, sin tocar `buffalo/contrato/` ni `prototipos/contratacion/`)  
**Insumo congelado de OpenModelica:** `yudocyudoc/buffalo-modelico`, rama `custodio-01-campana-sd`, commit `1e24f0a79dab44dee8a4f3a0fee80e9edc639918`, CI run [`53303609827`](https://github.com/yudocyudoc/buffalo-modelico/actions/runs/53303609827) (artifact `campana-sd-neon` `18467618212`), SHA-256 en [`prototipos/transferencia_campana/datos_sd/origen.json`](../prototipos/transferencia_campana/datos_sd/origen.json).  
**Implementación y verificación:** [`prototipos/transferencia_campana/campana_sd.py`](../prototipos/transferencia_campana/campana_sd.py) + [`tests/test_campana_sd.py`](../tests/test_campana_sd.py) (reutilizando por identidad `is` las funciones de [`buffalo/contrato/`](../buffalo/contrato/)).

---

## 1. Validación física y reconciliación independiente (50/50 casos, 37/37 pares)

| Verificación independiente | Resultado | Estado |
|---|---:|---|
| Casos simulados validados (`casos_sd.json` vs `resultados_sd.json`) | `50 / 50` | Pasa |
| Stock físico mínimo global (`stock[1..4]`) | `-8.49 × 10⁻¹²` (tolerancia `-10⁻⁶`) | Pasa |
| Error máximo de balance reportado (`errorBalance[1..4]`) | `2.44 × 10⁻¹²` (tolerancia `10⁻⁵`) | Pasa |
| Error máximo de balance recalculado (`I_0 + compras - consumo - merma - I_T`) | `2.50 × 10⁻¹²` (tolerancia `10⁻⁵`) | Pasa |
| Reconciliación de los `37` pares de `comparaciones_sd.json` | `max_diff = 1.78 × 10⁻¹⁵` | Pasa |
| Igualdad `ingresoOtros(CafePxx) == ingresoOtros(BasePxx)` en los `14` escenarios | `max_diff = 6.69 × 10⁻¹⁰` | Pasa |
| Bloqueo económico real (`economia_sd.json`) | `BLOQUEADO_FALTAN_DATOS` (`3` campos `null`) | Pasa |

---

## 2. Comparación de las 4 alternativas frente al mismo `BaseA0` (sin inventar `W` ni imputar ceros)

Las 4 alternativas se comparan contra el **mismo statu quo `A0 = BaseA0`**:
- **`A0` (`BaseA0`):** política de café 30 %, sin campaña.
- **`Cafe` (`CafeA0`):** política de café de 2024 (`tope=26.025 / punto=11.25 kg`), **sin campaña (`B = 0`, `ΔingresoOtros = 0`)**.
- **`Camp` (`BasePxx`):** política de café 30 %, con campaña (`B`, `ΔingresoOtros > 0`).
- **`Cafe+Camp` (`CafePxx`):** política de café de 2024 + campaña (`B`, `ΔingresoOtros > 0`).

Como `costo_otros_alimentos` es `null`, se parametriza explícitamente mediante su fracción de costo variable `phi_otros ∈ [0, 1]` sobre `ingresoOtros` (sin imputar cero), evaluando en `{0.00, 0.40, 1.00}` con los costos hipotéticos previos (`B = 10,000`, `L_max = 2,000`, `epsilon = 250`, devengo `"recepcion"`):

### 2.1. Dominancia estricta y fronteras de costos omitidos
1. **`Cafe` domina estrictamente a `A0` en `14/14` escenarios** y es **completamente inmune** a `B`, a la captación `inc` y a `phi_otros` (`ΔingresoOtros = 0`):
   - Contribución neta de 4 insumos (`cafe0 = 3.7 kg`): **`+11,237.70 MXN`** (`+12,547.07` ingreso − `1,309.37` costo de café/leche/avena).
   - **Frontera exacta de costos omitidos:** `Cafe` supera a `A0` con materialidad (`>= 250 MXN`) siempre que `C_impl_cafe + C_cap_cafe < 10,987.70 MXN` (o `< 6,245.48 MXN` en el extremo de sensibilidad `cafe0 = 3.9 kg`).
2. **`Cafe+Camp` domina estrictamente a `Camp` sola en `14/14` escenarios** para **cualquier `B`** y **cualquier `phi_otros ∈ [0, 1]`** (porque `B` y `ΔingresoOtros` cancelan exactamente entre ambas):
   - Ventaja `J(Cafe+Camp) − J(Camp)`: desde **`+10,902.55 MXN`** (`P00`) hasta **`+34,789.39 MXN`** (`P30`), pasando por **`+19,105.73 MXN`** en `P10`.
   - Con `phi_otros = 1.00`, **`Cafe` sola domina estrictamente incluso a `Camp` sola en los `14/14` escenarios**.
3. **Sinergia superaditiva del café (`+7,868.03 MXN` en `P10`):**
   - `Camp` sola en `P10` **pierde** (`-733.14` en `phi=0`, `-1,840.13` en `phi=0.40`, `-3,500.61` en `phi=1.00`), mientras que añadir la campaña **sobre `Cafe` ya arreglada** gana **`+7,134.89`** (`phi=0`), **`+6,027.90`** (`phi=0.40`) y **`+4,367.42 MXN`** (`phi=1.00`).
4. **Fronteras de presupuesto `B_max` y captación `inc*` frente a `phi_otros`:**
   - **`Camp` sola vs `A0` (frágil a `phi_otros`):** el umbral de captación `inc*` salta de `10–11 %` (`phi=0`) a `12–13 %` (`phi=0.40`) y hasta `15–20 %` (`phi=1.00`). Sin conocer el margen real de otros alimentos, **ni siquiera el signo de `Camp` sola en `10–15 %` es identificable**.
   - **`Cafe+Camp` vs `Cafe` (robusta a `phi_otros`):** en **todo** `phi_otros ∈ [0, 1]`, el cambio de orden ocurre **siempre entre `P05` y `P08`** (`B_max` en `P05`: `6,480–7,863 MXN`; en `P08`: `10,288–12,502 MXN`).

| Escenario | `B_max` `Camp vs A0` (`phi=0 / 0.4 / 1.0`) | `B_max` `Cafe+Camp vs Cafe` (`phi=0 / 0.4 / 1.0`) | Orden 4 alternativas (`phi=0.40`, `B=10k`) |
|---|---:|---:|---|
| `P00` (`0 %`) | `-1,270 / -1,270 / -1,270` | `-1,605 / -1,605 / -1,605` | `Cafe > A0 > Cafe+Camp > Camp` |
| `P05` (`+5 %`) | `2,470 / 1,917 / 1,086` | `7,863 / 7,310 / 6,480` | `Cafe > Cafe+Camp > A0 > Camp` |
| `P08` (`+8 %`) | `7,330 / 6,445 / 5,116` | `12,502 / 11,616 / 10,288` | **`Cafe+Camp > Cafe > A0 > Camp`** |
| `P10` (`+10 %`) | `9,017 / 7,910 / 6,249` | `16,885 / 15,778 / 14,117` | `Cafe+Camp > Cafe > A0 > Camp` |
| `P12` (`+12 %`) | `11,015 / 9,687 / 7,694` | `20,211 / 18,882 / 16,890` | `Cafe+Camp > Cafe > A0 > Camp` |
| `P13` (`+13 %`) | `11,880 / 10,441 / 8,283` | `21,474 / 20,035 / 17,877` | `Cafe+Camp > Cafe > Camp > A0` |
| `P20` (`+20 %`) | `17,858 / 15,644 / 12,323` | `32,749 / 30,535 / 27,214` | `Cafe+Camp > Cafe > Camp > A0` |
| `P25` (`+25 %`) | `25,880 / 23,113 / 18,962` | `40,376 / 37,609 / 33,458` | `Cafe+Camp > Camp > Cafe > A0` |
| `P30` (`+30 %`) | `26,744 / 23,423 / 18,442` | `50,296 / 46,975 / 41,994` | `Cafe+Camp > Camp > Cafe > A0` |
| `Alto` (`+25 %`, mezcla dist.) | `21,929 / 19,650 / 16,231` | `38,508 / 36,229 / 32,810` | `Cafe+Camp > Camp > Cafe > A0` |

*(En admisibilidad API `permitidas = (True, False, False, False)`, `delta` fuerza `A0` en los `14/14` escenarios porque la API no autoriza ni campaña ni cambiar solo café.)*

---

## 3. Señales propias del contrato v2 que no aporta la simulación por sí sola

1. **Detección de subsidio cruzado de riesgo al aislar la Palanca 2 (`Cafe+Camp` vs `Cafe`):**  
   Si se evalúa `Cafe+Camp` directamente contra `BaseA0`, el colchón seguro de `+11,238 MXN` de la política de café **oculta** el riesgo de la campaña (`ΔJ = -117.46 MXN` en `P00`, aparentando `D = 117.46 << L_max = 2,000`).  
   Al aplicar `evaluar_sin_W` y `cotas_simplex_contrato` sobre la **Palanca 2 aislada (`Cafe+Camp` frente a `Cafe`)**, emerge el daño real a la baja de **`-11,355.16 MXN` en `P00`**:
   - **Wald (maximin):** `Cafe` (`0` vs `-11,355.16`). **Savage (minimax regret):** `Cafe+Camp` (`11,355.16` vs `32,243..40,546`).
   - **Cota cerrada exacta en todo $\Delta^{13}$:** `p_adversa_max_suficiente = 17.61 %` (`2,000 / 11,355.16`). En mezcla binaria `P00 vs P10`, **`D <= 2,000` veta `Cafe+Camp` con ganancia esperada positiva** en `[62.76 %, 82.39 %)` (`phi=0`), `[66.76 %, 82.39 %)` (`phi=0.40`) y `[73.81 %, 82.39 %)` (`phi=1.00`)!
2. **Inversión de signo por convención de devengo (`recepcion` vs `pedido`) en `BaseP10`:**  
   En `BaseP10 vs BaseA0`, la contribución de 4 insumos antes de `B` pasa de **`+9,266.86 MXN`** (`recepcion`, pierde `-733` con `B=10k`) a **`+10,508.77 MXN`** (`pedido`, gana `+509` con `B=10k`, diferencia de `+1,241.91 MXN` por stock en tránsito al día 28; en `CafeP10 vs CafeA0` la brecha llega a `+3,137.71 MXN`). Fijar contablemente la convención de devengo es indispensable.
3. **Estabilización por materialidad (`epsilon = 250`) y salto no lineal en `cafe0 = 3.9 kg`:**  
   En `cafe0 ∈ {3.4, 3.5, 3.6} kg`, `Camp` sola obtiene `+27.55` a `+108.48 MXN` (`phi=0`), cambiando de signo respecto a `3.7 kg` (`-733.14`), pero **todos quedan por debajo de `epsilon = 250`**, por lo que `delta` conserva `A0` en los 5 niveles. En `3.9 kg`, `BaseA0` cruza un umbral de reabasto (`faltantes café: 294.5 → 190.2`), reduciendo `Cafe` sola de `+11,238` a `+6,495 MXN` (sigue claramente dominante).
4. **Caída de días con `ΔR_dia < 0` en trayectorias diarias:**  
   `BaseP10 vs BaseA0` sufre **`7/28` días negativos** (peor día 22: **`-5,629.44 MXN`**), mientras que `CafeP10 vs CafeA0` los reduce a solo **`1/28` día** (día 2: `-645.58 MXN`).

---

## 4. Reducción formal de escenarios (sin probabilidades, preservando todas las fronteras)

Siguiendo estrictamente la regla de eliminar únicamente escenarios estrictamente interiores (idéntica firma ordinal y de materialidad en todo `phi_otros ∈ {0, 0.4, 1.0}`, no extremos y no fronteras de cambio de orden) y **nunca fusionar `Alto` con `P25`**:

| Nivel de reducción | Conjunto original | Conjunto reducido | Escenarios conservados | Escenarios eliminados (motivo exacto) |
|---|---:|---:|---|---|
| **Nivel 1 (4 alternativas completas)** | `14` (malla + `Alto`) | **`12`** | `P00, P05, P08, P10, P11, P12, P13, P15, P20, P25, P30, Alto` | **`P09`** (interior `P08–P10`), **`P14`** (interior `P13–P15`) |
| **Nivel 2 (eliminando `Camp` estrictamente dominada)** | `14` (malla + `Alto`) | **`6`** | **`P00`** (riesgo máx.), **`P05`** (borde inf. `Cafe↔Cafe+Camp`), **`P08`** (borde sup. `Cafe↔Cafe+Camp`), **`P10`** (ancla `cafe0`), **`P30`** (extremo Savage), **`Alto`** (mezcla distinta) | `P09, P11, P12, P13, P14, P15, P20, P25` (idéntico orden `Cafe+Camp > Cafe > A0` en todo `phi_otros ∈ [0, 1]`) |
| **Sensibilidad `cafe0` (`+10 %`)** | `5` (`3.4..3.9 kg`) | **`3`** | **`3.5 kg`** (representa `{3.4, 3.5, 3.6}`, variación `< 0.8 %` / `< 90 MXN`), **`3.7 kg`** (nominal), **`3.9 kg`** (salto no lineal) | `3.4 kg`, `3.6 kg` (equivalentes a `3.5 kg`) |

**Conclusión práctica de reducción:** si `C_impl_cafe + C_cap_cafe < 10,903 MXN` (condición bajo la cual `Camp` sola queda estrictamente dominada por `Cafe+Camp`), los **19 escenarios** (`14` malla + `5` sensibilidad) colapsan sin pérdida de información decisoria a **8 escenarios** (`P00, P05, P08, P10, P30, Alto` + `3.5 kg` y `3.9 kg`).

---

## 5. Reproducción

```bash
python -W default -m unittest -v tests.test_campana_sd tests.test_contrato_nucleo tests.test_transferencia_campana tests.test_transferencia_abasto tests.test_buffalo_v0
```
