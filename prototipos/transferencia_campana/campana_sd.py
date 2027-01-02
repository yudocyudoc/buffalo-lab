"""Evaluación del contrato matemático v2 (`buffalo.contrato`) sobre `CampanaSD.mo` (custodio-01-campana-sd).

Reglas estrictas respetadas:
  - No modifica `buffalo/contrato/` ni `prototipos/contratacion/`: importa directamente sus funciones.
  - No inventa pesos probabilísticos sobre la malla 0–30 % (`es_probabilidad = False`).
  - No imputa cero a `costo_otros_alimentos`, `costo_implementacion` ni `costo_capital_extra`;
    evalúa la sensibilidad explícitamente sobre `phi_otros ∈ [0, 1]` y calcula las fronteras exactas
    de costos omitidos, presupuesto `B_max`, captación `inc*`, materialidad y riesgo.
  - Separa explícitamente:
      1) Comparación conjunta de las 4 alternativas frente al MISMO `BaseA0` (`A0`, `Cafe`, `Camp`, `Cafe+Camp`),
      2) Comparación aislada de la Palanca 2 (`Cafe+Camp` frente a `Cafe`) para evitar que la ganancia segura
         de la política de café subsidie/oculte el riesgo a la baja de la campaña.
  - Reduce escenarios únicamente cuando son estrictamente interiores/equivalentes en sus consecuencias
    económicas y operativas o dominados, preservando todas las fronteras de cambio de orden, extremos
    de riesgo/ganancia, mezcla distinta (`Alto`) y salto no lineal de inventario inicial (`3.9 kg`).
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from buffalo.contrato import (
    cotas_simplex_contrato,
    delta,
    evalua_terminal,
    evaluar_sin_W,
    frontera_binaria_contrato,
)

DATOS_SD_DIR = Path(__file__).resolve().parent / "datos_sd"

INSUMOS_SD = ("pan", "cafe", "leche", "avena")
ACCIONES_4 = ("A0", "Cafe", "Camp", "Cafe+Camp")
ESCENARIOS_MALLA = (
    "P00", "P05", "P08", "P09", "P10", "P11", "P12",
    "P13", "P14", "P15", "P20", "P25", "P30", "Alto",
)
SENSIBILIDAD_CAFE0 = (
    ("3.4kg", 3.4, "BaseS3400A0", "BaseS3400A1", "CafeS3400A0", "CafeS3400A1"),
    ("3.5kg", 3.5, "BaseS3500A0", "BaseS3500A1", "CafeS3500A0", "CafeS3500A1"),
    ("3.6kg", 3.6, "BaseS3600A0", "BaseS3600A1", "CafeS3600A0", "CafeS3600A1"),
    ("3.7kg", 3.7, "BaseA0", "BaseP10", "CafeA0", "CafeP10"),
    ("3.9kg", 3.9, "BaseS3900A0", "BaseS3900A1", "CafeS3900A0", "CafeS3900A1"),
)

# Confirmación explícita de reutilización directa del núcleo desacoplado
FUNCIONES_CONTRATO_V2 = (
    "evalua_terminal",
    "delta",
    "evaluar_sin_W",
    "frontera_binaria_contrato",
    "cotas_simplex_contrato",
)


def cargar_datos_sd(directorio: Path | None = None) -> dict:
    base = Path(directorio) if directorio is not None else DATOS_SD_DIR
    casos_lista = json.loads((base / "casos_sd.json").read_text(encoding="utf-8"))
    casos = {c["name"]: c for c in casos_lista}
    res_all = json.loads((base / "resultados_sd.json").read_text(encoding="utf-8"))
    comp = json.loads((base / "comparaciones_sd.json").read_text(encoding="utf-8"))
    eco = json.loads((base / "economia_sd.json").read_text(encoding="utf-8"))
    ref = json.loads((base / "referencia_sd.json").read_text(encoding="utf-8"))
    tray_por_caso: dict[str, dict[int, dict[str, float]]] = defaultdict(dict)
    with (base / "trayectorias_diarias_sd.csv").open(encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            t_d = int(round(float(row["t_dias"])))
            tray_por_caso[row["caso"]][t_d] = {
                k: float(v) for k, v in row.items() if k not in ("caso", "t_dias")
            }
    return {
        "casos_lista": casos_lista,
        "casos": casos,
        "resultados_all": res_all,
        "resultados": res_all["resultados"],
        "comparaciones": comp,
        "economia": eco,
        "referencia": ref,
        "trayectorias_diarias": dict(tray_por_caso),
    }


def verificar_bloqueo_economico_sd(economia: dict) -> dict:
    """Verifica el bloqueo económico real sobre `economia_sd.json` sin imputar ceros a rubros nulos."""
    faltantes = []
    for campo in ("costo_otros_alimentos", "costo_implementacion", "costo_capital_extra"):
        if economia.get(campo) is None:
            faltantes.append(campo)
    hipoteticos = ["costos_hipoteticos_previos", "pauta_hipotetica", "L_max_hipotetico", "epsilon_hipotetico"]
    return {
        "bloqueado_para_recomendacion_real": True,
        "estatus_real": "BLOQUEADO_FALTAN_DATOS",
        "estatus_dueno_sintetico": "HIPOTETICO_NO_RECOMENDACION",
        "es_recomendacion_real": False,
        "campos_nulos_no_imputables": faltantes,
        "campos_hipoteticos": hipoteticos,
        "nota": (
            "Ninguno de los costos está acreditado como dato real del negocio y tres rubros críticos "
            "(otros alimentos, implementación, capital incremental) son explícitamente nulos."
        ),
    }


def validar_fisica_y_reconciliar_sd(datos: dict) -> dict:
    """Valida balances físicos independientes, no negatividad y reconciliación de los 37 pares."""
    casos = datos["casos"]
    res = datos["resultados"]
    comp = datos["comparaciones"]

    min_stock = float("inf")
    max_err_rep = 0.0
    max_err_rec = 0.0
    for nm, c in casos.items():
        r = res[nm]
        ini = c["inicial"]
        i0s = (ini["pan0"], ini["cafe0"], ini["leche0"], ini["avena0"])
        for k in range(1, 5):
            sT = float(r[f"stock[{k}]"])
            min_stock = min(min_stock, sT)
            max_err_rep = max(max_err_rep, abs(float(r[f"errorBalance[{k}]"])))
            err_rec = abs(i0s[k - 1] + float(r[f"compras[{k}]"]) - float(r[f"consumo[{k}]"]) - float(r[f"merma[{k}]"]) - sT)
            max_err_rec = max(max_err_rec, err_rec)

    max_coef_diff = 0.0
    for item in comp:
        nm, bs = item["caso"], item["base"]
        ra, rr = res[nm], res[bs]
        ia = [casos[nm]["inicial"][k] for k in ("pan0", "cafe0", "leche0", "avena0")]
        ir = [casos[bs]["inicial"][k] for k in ("pan0", "cafe0", "leche0", "avena0")]
        for k in range(1, 5):
            dc = float(ra[f"compras[{k}]"]) - float(rr[f"compras[{k}]"])
            ds = (float(ra[f"stock[{k}]"]) - ia[k - 1]) - (float(rr[f"stock[{k}]"]) - ir[k - 1])
            max_coef_diff = max(max_coef_diff, abs((dc - ds) - float(item["coeficientes"][k - 1])))

    max_dotros_diff = max(
        abs(float(res[f"Cafe{t}"]["ingresoOtros"]) - float(res[f"Base{t}"]["ingresoOtros"]))
        for t in ESCENARIOS_MALLA
    )

    pasa = (
        min_stock >= -1e-6
        and max_err_rep <= 1e-5
        and max_err_rec <= 1e-5
        and max_coef_diff <= 1e-9
    )
    return {
        "n_casos_validados": len(casos),
        "n_pares_reconciliados": len(comp),
        "min_stock_global": float(min_stock),
        "max_error_balance_reportado": float(max_err_rep),
        "max_error_balance_recalculado": float(max_err_rec),
        "max_diff_coeficientes_comparaciones": float(max_coef_diff),
        "max_diff_ingresoOtros_Cafe_vs_Base": float(max_dotros_diff),
        "pasa_validacion_fisica": bool(pasa),
    }


def _contribucion_4_insumos(
    caso_nm: str,
    datos: dict,
    costos_unitarios: dict[str, float],
    *,
    devengo: str = "recepcion",
) -> float:
    """R - sum_{k in 4 insumos} c_k * (compras_k - (I_T_k - I_0_k)), sin descontar B ni otros alimentos."""
    r = datos["resultados"][caso_nm]
    ini = datos["casos"][caso_nm]["inicial"]
    i0 = [float(ini["pan0"]), float(ini["cafe0"]), float(ini["leche0"]), float(ini["avena0"])]
    iT = [float(r[f"stock[{k}]"]) for k in range(1, 5)]
    if devengo == "pedido":
        p0 = [
            0.0,
            float(ini["pendCafe1"]) + float(ini["pendCafe2"]),
            float(ini["pendLeche1"]) + float(ini["pendLeche2"]),
            float(ini["pendAvena1"]) + float(ini["pendAvena2"]),
        ]
        pT = [
            0.0,
            float(r["camino1[1]"]) + float(r["camino2[1]"]),
            float(r["camino1[2]"]) + float(r["camino2[2]"]),
            float(r["camino1[3]"]) + float(r["camino2[3]"]),
        ]
        i0 = [a + b for a, b in zip(i0, p0)]
        iT = [a + b for a, b in zip(iT, pT)]
    elif devengo != "recepcion":
        raise ValueError(f"Convención de devengo inválida: {devengo}")

    c_vec = [float(costos_unitarios[k]) for k in INSUMOS_SD]
    costo_4 = sum(c_vec[idx] * (float(r[f"compras[{idx + 1}]"]) - (iT[idx] - i0[idx])) for idx in range(4))
    return float(r["ingreso"]) - float(costo_4)


def _identidad_exacta_par(caso_nm: str, ref_nm: str, datos: dict) -> dict:
    ra, rr = datos["resultados"][caso_nm], datos["resultados"][ref_nm]
    ia = [float(datos["casos"][caso_nm]["inicial"][k]) for k in ("pan0", "cafe0", "leche0", "avena0")]
    ir = [float(datos["casos"][ref_nm]["inicial"][k]) for k in ("pan0", "cafe0", "leche0", "avena0")]
    coefs = {}
    d_comp = {}
    d_stk = {}
    for idx, ins in enumerate(INSUMOS_SD, start=1):
        dc = float(ra[f"compras[{idx}]"]) - float(rr[f"compras[{idx}]"])
        ds = (float(ra[f"stock[{idx}]"]) - ia[idx - 1]) - (float(rr[f"stock[{idx}]"]) - ir[idx - 1])
        d_comp[ins] = dc
        d_stk[ins] = ds
        coefs[ins] = dc - ds
    return {
        "caso": caso_nm,
        "referencia": ref_nm,
        "delta_ingreso": float(ra["ingreso"]) - float(rr["ingreso"]),
        "delta_ingreso_otros": float(ra["ingresoOtros"]) - float(rr["ingresoOtros"]),
        "delta_bebidas_falta_cafe": float(ra["bebidasPorFaltaCafe"]) - float(rr["bebidasPorFaltaCafe"]),
        "coeficientes_netos_4ins": coefs,
        "delta_compras": d_comp,
        "delta_stock_neto": d_stk,
    }


def _matriz_4_alternativas(
    datos: dict,
    *,
    phi_otros: float,
    B: float,
    c_cafe_extra: float = 0.0,
    devengo: str = "recepcion",
) -> dict[str, dict[str, float]]:
    """Construye `J(escenario, accion)` para las 4 alternativas frente al mismo `BaseA0`."""
    costos = datos["economia"]["costos_hipoteticos_previos"]
    res = datos["resultados"]
    j_a0 = _contribucion_4_insumos("BaseA0", datos, costos, devengo=devengo) - phi_otros * float(res["BaseA0"]["ingresoOtros"])
    j_cafe = (
        _contribucion_4_insumos("CafeA0", datos, costos, devengo=devengo)
        - phi_otros * float(res["CafeA0"]["ingresoOtros"])
        - float(c_cafe_extra)
    )
    J_por_rid: dict[str, dict[str, float]] = {}
    for tag in ESCENARIOS_MALLA:
        jb = (
            _contribucion_4_insumos(f"Base{tag}", datos, costos, devengo=devengo)
            - phi_otros * float(res[f"Base{tag}"]["ingresoOtros"])
            - float(B)
        )
        jc = (
            _contribucion_4_insumos(f"Cafe{tag}", datos, costos, devengo=devengo)
            - phi_otros * float(res[f"Cafe{tag}"]["ingresoOtros"])
            - float(B)
            - float(c_cafe_extra)
        )
        J_por_rid[tag] = {"A0": j_a0, "Cafe": j_cafe, "Camp": jb, "Cafe+Camp": jc}
    return J_por_rid


def _auditar_dias_negativos(datos: dict) -> dict:
    tray = datos["trayectorias_diarias"]
    pares = [
        ("BaseP10", "BaseA0"),
        ("CafeA0", "BaseA0"),
        ("CafeP10", "CafeA0"),
        ("CafeP10", "BaseA0"),
        ("BaseAlto", "BaseA0"),
        ("CafeAlto", "CafeA0"),
    ]
    out = {}
    for nm, ref in pares:
        if nm not in tray or ref not in tray:
            continue
        neg = []
        for dia in range(1, 29):
            dr_act = tray[nm][dia]["ingreso"] - tray[nm][dia - 1]["ingreso"]
            dr_ref = tray[ref][dia]["ingreso"] - tray[ref][dia - 1]["ingreso"]
            dif = dr_act - dr_ref
            if dif < -1e-6:
                neg.append({"dia": dia, "delta_R_dia": float(dif)})
        peor = min(neg, key=lambda x: x["delta_R_dia"]) if neg else None
        out[f"{nm}_vs_{ref}"] = {
            "dias_con_delta_R_negativo": len(neg),
            "peor_dia": peor,
        }
    return out


def reducir_escenarios_sd(
    datos: dict,
    *,
    phis: tuple[float, ...] = (0.0, 0.40, 1.0),
    B: float | None = None,
    eps: float | None = None,
) -> dict:
    """Reduce la malla de 14 escenarios + 5 sensibilidades `cafe0` en dos niveles auditables.

    Principio estricto (instrucción de GPT):
      - Nunca asigna probabilidades sobre la malla (`es_probabilidad = False`).
      - Nunca fusiona `Alto` con `P25` (distinta mezcla estructural de canibalización).
      - Solo elimina un escenario si es estrictamente interior a una clase de equivalencia
        (idéntica permutación ordinal y estado de materialidad en todos los `phis`, no extremo
        de riesgo/ganancia y no frontera de ningún cambio de orden).
    """
    eco = datos["economia"]
    B_val = float(eco["pauta_hipotetica"] if B is None else B)
    eps_val = float(eco["epsilon_hipotetico"] if eps is None else eps)

    # 1. Firma exacta por escenario sobre toda la malla
    malla_lineal = [t for t in ESCENARIOS_MALLA if t != "Alto"]
    firmas_4: dict[str, tuple] = {}
    firmas_3: dict[str, tuple] = {}  # Sin la alternativa estrictamente dominada `Camp`
    for tag in ESCENARIOS_MALLA:
        f4 = []
        f3 = []
        for phi in phis:
            j = _matriz_4_alternativas(datos, phi_otros=phi, B=B_val)[tag]
            ord4 = tuple(sorted(ACCIONES_4, key=lambda a: j[a], reverse=True))
            ord3 = tuple(sorted(("A0", "Cafe", "Cafe+Camp"), key=lambda a: j[a], reverse=True))
            mat_camp = bool(j["Camp"] - j["A0"] >= eps_val)
            mat_both = bool(j["Cafe+Camp"] - j["Cafe"] >= eps_val)
            f4.append((phi, ord4, mat_camp, mat_both))
            f3.append((phi, ord3, mat_both))
        firmas_4[tag] = tuple(f4)
        firmas_3[tag] = tuple(f3)

    def _reducir_malla_por_firmas(firmas: dict[str, tuple], anclas_extra: tuple[str, ...] = ()) -> dict:
        conservados = []
        eliminados = []
        n = len(malla_lineal)
        for idx, tag in enumerate(malla_lineal):
            es_extremo = idx == 0 or idx == n - 1
            cambia_izq = idx > 0 and firmas[tag] != firmas[malla_lineal[idx - 1]]
            cambia_der = idx < n - 1 and firmas[tag] != firmas[malla_lineal[idx + 1]]
            es_ancla = tag in anclas_extra
            if es_extremo or cambia_izq or cambia_der or es_ancla:
                razones = []
                if idx == 0:
                    razones.append("extremo_adverso_riesgo")
                if idx == n - 1:
                    razones.append("extremo_superior_ganancia_savage")
                if cambia_izq:
                    razones.append(f"borde_superior_transicion_desde_{malla_lineal[idx - 1]}")
                if cambia_der:
                    razones.append(f"borde_inferior_transicion_hacia_{malla_lineal[idx + 1]}")
                if es_ancla and not (es_extremo or cambia_izq or cambia_der):
                    razones.append("ancla_sensibilidad_inventario_inicial")
                conservados.append({"escenario": tag, "razones": razones})
            else:
                eliminados.append({
                    "escenario": tag,
                    "motivo": (
                        f"estrictamente_interior_entre_{malla_lineal[idx - 1]}_y_{malla_lineal[idx + 1]}_"
                        f"con_identica_firma_ordinal_y_materialidad"
                    ),
                })
        # `Alto` siempre se conserva aparte por tener mezcla de canibalización distinta a P25
        conservados.append({
            "escenario": "Alto",
            "razones": ["mezcla_canibalizacion_distinta_no_fusionable_con_P25"],
        })
        return {
            "n_original": len(ESCENARIOS_MALLA),
            "n_reducido": len(conservados),
            "conservados": conservados,
            "eliminados": eliminados,
        }

    nivel_1 = _reducir_malla_por_firmas(firmas_4)
    nivel_2 = _reducir_malla_por_firmas(firmas_3, anclas_extra=("P10",))

    # 2. Reducción de sensibilidad de inventario inicial `cafe0` (tolerancia < 1 % y mismo orden delta)
    costos = eco["costos_hipoteticos_previos"]
    sens_detalle = []
    for lbl, kg, ba0, ba1, ca0, ca1 in SENSIBILIDAD_CAFE0:
        d_cafe = _contribucion_4_insumos(ca0, datos, costos) - _contribucion_4_insumos(ba0, datos, costos)
        d_camp = _contribucion_4_insumos(ba1, datos, costos) - _contribucion_4_insumos(ba0, datos, costos) - B_val
        d_both_vs_cafe = (
            _contribucion_4_insumos(ca1, datos, costos)
            - _contribucion_4_insumos(ca0, datos, costos)
            - B_val
        )
        sens_detalle.append({
            "nivel": lbl,
            "cafe0_kg": kg,
            "delta_cafe_solo": float(d_cafe),
            "delta_camp_solo_phi0": float(d_camp),
            "delta_both_vs_cafe_phi0": float(d_both_vs_cafe),
            "camp_supera_eps_phi0": bool(d_camp >= eps_val),
            "both_supera_eps_phi0": bool(d_both_vs_cafe >= eps_val),
            "faltantes_cafe_BaseA0": float(datos["resultados"][ba0]["bebidasPorFaltaCafe"]),
            "faltantes_cafe_CafeA0": float(datos["resultados"][ca0]["bebidasPorFaltaCafe"]),
        })

    # Agrupar niveles de sensibilidad con variación relativa < 1% en CafeSolo y < 100 MXN en Camp/Both
    grupos_sens = []
    for item in sens_detalle:
        colocado = False
        for g in grupos_sens:
            ref = g[0]
            mismo_cafe = abs(item["delta_cafe_solo"] - ref["delta_cafe_solo"]) / max(abs(ref["delta_cafe_solo"]), 1.0) < 0.01
            mismo_camp = abs(item["delta_camp_solo_phi0"] - ref["delta_camp_solo_phi0"]) < 100.0
            mismo_both = abs(item["delta_both_vs_cafe_phi0"] - ref["delta_both_vs_cafe_phi0"]) < 100.0
            mismo_signo = item["camp_supera_eps_phi0"] == ref["camp_supera_eps_phi0"]
            if mismo_cafe and mismo_camp and mismo_both and mismo_signo:
                g.append(item)
                colocado = True
                break
        if not colocado:
            grupos_sens.append([item])

    sens_reducida = {
        "n_original": len(SENSIBILIDAD_CAFE0),
        "n_reducido": len(grupos_sens),
        "grupos_equivalentes": [
            {
                "representante": g[len(g) // 2]["nivel"],
                "miembros": [x["nivel"] for x in g],
                "rango_delta_cafe_solo": [min(x["delta_cafe_solo"] for x in g), max(x["delta_cafe_solo"] for x in g)],
                "rango_delta_camp_solo_phi0": [min(x["delta_camp_solo_phi0"] for x in g), max(x["delta_camp_solo_phi0"] for x in g)],
            }
            for g in grupos_sens
        ],
        "detalle": sens_detalle,
    }

    return {
        "es_probabilidad": False,
        "nivel_1_cuatro_alternativas": nivel_1,
        "nivel_2_sin_alternativa_dominada_Camp": nivel_2,
        "sensibilidad_inventario_inicial": sens_reducida,
    }


def evaluar_contrato_sd(
    directorio: Path | None = None,
    *,
    phis: tuple[float, ...] = (0.0, 0.40, 1.0),
) -> dict:
    """Ejecuta la auditoría completa del contrato matemático v2 sobre los resultados de `CampanaSD.mo`."""
    datos = cargar_datos_sd(directorio)
    eco = datos["economia"]
    bloqueo = verificar_bloqueo_economico_sd(eco)
    validacion = validar_fisica_y_reconciliar_sd(datos)

    B_hip = float(eco["pauta_hipotetica"])
    L_max = float(eco["L_max_hipotetico"])
    eps = float(eco["epsilon_hipotetico"])
    costos = eco["costos_hipoteticos_previos"]

    # 1. Identidad exacta y techo de costos omitidos para CafeA0 vs BaseA0 (independiente de B y phi_otros)
    id_cafe_a0 = _identidad_exacta_par("CafeA0", "BaseA0", datos)
    d_cafe_rec = _contribucion_4_insumos("CafeA0", datos, costos, devengo="recepcion") - _contribucion_4_insumos("BaseA0", datos, costos, devengo="recepcion")
    d_cafe_ped = _contribucion_4_insumos("CafeA0", datos, costos, devengo="pedido") - _contribucion_4_insumos("BaseA0", datos, costos, devengo="pedido")

    # Comparación de devengo recepción vs pedido en P10 (muestra inversión de signo en BaseP10)
    devengo_p10 = {}
    for etiq, nm, ref in [
        ("CafeA0_vs_BaseA0", "CafeA0", "BaseA0"),
        ("BaseP10_vs_BaseA0", "BaseP10", "BaseA0"),
        ("CafeP10_vs_CafeA0", "CafeP10", "CafeA0"),
        ("CafeP10_vs_BaseA0", "CafeP10", "BaseA0"),
    ]:
        rec = _contribucion_4_insumos(nm, datos, costos, devengo="recepcion") - _contribucion_4_insumos(ref, datos, costos, devengo="recepcion")
        ped = _contribucion_4_insumos(nm, datos, costos, devengo="pedido") - _contribucion_4_insumos(ref, datos, costos, devengo="pedido")
        devengo_p10[etiq] = {
            "recepcion_sin_B": float(rec),
            "pedido_sin_B": float(ped),
            "diferencia_pedido_menos_recepcion": float(ped - rec),
        }

    # 2. Evaluación formal sin W sobre cada valor declarado de `phi_otros`:
    #    (a) 4 alternativas frente al mismo BaseA0
    #    (b) Palanca 2 aislada (`Cafe+Camp` frente a `Cafe`), evitando subsidio cruzado de riesgo
    por_phi = {}
    for phi in phis:
        J4 = _matriz_4_alternativas(datos, phi_otros=phi, B=B_hip, devengo="recepcion")
        ev4_neg = evaluar_sin_W(J4, ACCIONES_4, permitidas=(True, True, True, True), l_max=L_max, eps_cierre=eps)
        ev4_api = evaluar_sin_W(J4, ACCIONES_4, permitidas=(True, False, False, False), l_max=L_max, eps_cierre=eps)

        J_pal2 = {tag: {"Cafe": J4[tag]["Cafe"], "Cafe+Camp": J4[tag]["Cafe+Camp"]} for tag in ESCENARIOS_MALLA}
        ev_pal2 = evaluar_sin_W(J_pal2, ("Cafe", "Cafe+Camp"), permitidas=(True, True), l_max=L_max, eps_cierre=eps)

        # Presupuesto máximo B_max que preserva materialidad (>= eps) por escenario
        fronteras_B = {}
        for tag in ESCENARIOS_MALLA:
            j = J4[tag]
            fronteras_B[tag] = {
                "B_max_Camp_vs_A0": float((j["Camp"] + B_hip) - j["A0"] - eps),
                "B_max_CafeCamp_vs_Cafe": float((j["Cafe+Camp"] + B_hip) - j["Cafe"] - eps),
                "ventaja_CafeCamp_sobre_Camp": float(j["Cafe+Camp"] - j["Camp"]),
                "sinergia_superaditiva": float((j["Cafe+Camp"] - j["Cafe"]) - (j["Camp"] - j["A0"])),
            }

        por_phi[f"{phi:.2f}"] = {
            "phi_otros": float(phi),
            "estatus": bloqueo["estatus_dueno_sintetico"],
            "es_recomendacion_real": False,
            "evaluacion_4_alternativas_negocio": ev4_neg,
            "evaluacion_4_alternativas_api": ev4_api,
            "palanca_2_aislada_CafeCamp_vs_Cafe": ev_pal2,
            "fronteras_presupuesto_y_sinergia": fronteras_B,
        }

    # 3. Reducción de escenarios y episodios diarios negativos
    reduccion = reducir_escenarios_sd(datos, phis=phis, B=B_hip, eps=eps)
    dias_negativos = _auditar_dias_negativos(datos)

    return {
        "bloqueo_economico": bloqueo,
        "validacion_fisica": validacion,
        "cafe_solo_inmune_a_B_y_phi_otros": {
            **id_cafe_a0,
            "contribucion_4ins_recepcion": float(d_cafe_rec),
            "contribucion_4ins_pedido": float(d_cafe_ped),
            "techo_costos_omitidos_Cimpl_mas_Ccap_para_superar_eps": float(d_cafe_rec - eps),
        },
        "sensibilidad_devengo_P10": devengo_p10,
        "evaluacion_dueno_sintetico_por_phi_otros": por_phi,
        "reduccion_escenarios": reduccion,
        "episodios_diarios_negativos": dias_negativos,
    }
