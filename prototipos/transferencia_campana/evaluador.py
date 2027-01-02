"""Evaluador P0 de incertidumbre profunda sobre tripletas (A0, A1, A1+pan) exportadas por OpenModelica.

Cumple estrictamente Buffalo_03 v0.3 §5.1 y §6:
  - Modo inicial sin W defendible: tabla por realización, diferencias A1 vs A0, A1+pan vs A0 y A1+pan vs A1,
    fronteras económicas condicionales, contraste frente a la referencia lineal, dominancia y rangos de diseño.
  - Nunca convierte frecuencias del ensemble EMA en probabilidades ni construye mapas del simplex en P0.
  - Cuando faltan costos económicos reales, bloquea el cálculo de J definitivo sin imputar ceros.
"""

from __future__ import annotations

from pathlib import Path

from buffalo.contrato.incertidumbre_profunda import evaluar_sin_W

from .economia import (
    calcular_J_flujos_fisicos,
    evaluar_tripleta_puntual_con_decidir,
    identidad_condicional_delta_J,
    verificar_bloqueo_economico,
)
from .esquema import (
    ACCIONES_TRIPLETA,
    INSUMOS,
    cargar_economia,
    cargar_escenarios,
    validar_y_resumir_trayectorias,
)

DATOS_HITO2_DIR = Path(__file__).resolve().parent / "datos_hito2"


def _punto_equilibrio_parcial_pan(identidad_a1pan_vs_a1: dict) -> dict:
    """Punto de equilibrio parcial c_pan* donde ΔJ(A1+pan - A1) = 0 si ΔB = ΔC_impl = ΔO = 0 y demás Δinsumos = 0."""
    dR = identidad_a1pan_vs_a1["delta_ingreso"]
    coef_pan = identidad_a1pan_vs_a1["coeficientes_costo_unitario"]["pan"]
    otros_activos = {
        ins: c
        for ins, c in identidad_a1pan_vs_a1["coeficientes_costo_unitario"].items()
        if ins != "pan" and abs(c) > 1e-6
    }
    if abs(coef_pan) <= 1e-9:
        return {
            "evaluable": False,
            "c_pan_equilibrio_mxn": None,
            "coef_pan_neto": float(coef_pan),
            "otros_insumos_cambian": otros_activos,
            "nota": "No hay diferencia neta de pan (compras - delta_stock) entre A1+pan y A1.",
        }
    return {
        "evaluable": True,
        "c_pan_equilibrio_mxn": float(dR / coef_pan),
        "coef_pan_neto": float(coef_pan),
        "otros_insumos_cambian": otros_activos,
        "condicion_exacta": (
            "Solo exacto si ΔB=ΔC_impl=ΔO=0"
            if not otros_activos
            else "Aproximación parcial: también cambian otros insumos entre A1+pan y A1 (ver otros_insumos_cambian)."
        ),
    }


def _resumen_operativo_diferencia(sT_base: dict[str, float], sT_act: dict[str, float]) -> dict:
    d_ent = float(sT_act.get("entradas", 0.0) - sT_base.get("entradas", 0.0))
    d_ing = float(sT_act.get("ingreso", 0.0) - sT_base.get("ingreso", 0.0))
    d_lin = float(sT_act.get("ingresoLineal", 0.0) - sT_base.get("ingresoLineal", 0.0))
    ratio_din_lin = None if abs(d_lin) < 1e-6 else float(d_ing / d_lin)

    d_falt_cafe = float(sT_act.get("bebidasPorFaltaCafe", 0.0) - sT_base.get("bebidasPorFaltaCafe", 0.0))
    d_falt_leche = float(sT_act.get("bebidasPorFaltaLeche", 0.0) - sT_base.get("bebidasPorFaltaLeche", 0.0))
    d_falt_avena = float(sT_act.get("bebidasPorFaltaAvena", 0.0) - sT_base.get("bebidasPorFaltaAvena", 0.0))
    d_beb_no_at = d_falt_cafe + d_falt_leche + d_falt_avena

    return {
        "delta_entradas": d_ent,
        "delta_ingreso": d_ing,
        "delta_ingreso_lineal": d_lin,
        "ratio_dinamico_sobre_lineal": ratio_din_lin,
        "delta_venta_pan": float(sT_act.get("ventaPan", 0.0) - sT_base.get("ventaPan", 0.0)),
        "paquetes": float(sT_act.get("paquetes", 0.0)),
        "pan_no_atendido": float(sT_act.get("panNoAtendido", 0.0)),
        "delta_pan_no_atendido": float(sT_act.get("panNoAtendido", 0.0) - sT_base.get("panNoAtendido", 0.0)),
        "paquetes_rechazados_pan": float(sT_act.get("paquetesRechazadosPan", 0.0)),
        "delta_bebidas_no_atendidas": d_beb_no_at,
        "delta_faltantes_bebidas": {
            "cafe": d_falt_cafe,
            "leche": d_falt_leche,
            "avena": d_falt_avena,
        },
        "fraccion_faltante_bebidas_por_cafe": (
            None if abs(d_beb_no_at) < 1e-9 else float(d_falt_cafe / d_beb_no_at)
        ),
    }


def evaluar_p0(
    dir_contrato: Path | None = None,
    *,
    ruta_trayectorias: Path | None = None,
    economia_override: dict | None = None,
    exigir_serie_completa: bool = False,
    permitidas_api: tuple[bool, bool, bool] = (True, False, False),
    permitidas_negocio: tuple[bool, bool, bool] = (True, True, True),
) -> dict:
    """Ejecuta la evaluación completa P0 sobre `(escenarios.csv, trayectorias.csv, economia.json)`.

    No asigna pesos `W = 1/N` sobre el diseño EMA ni construye mapas de pesos en el simplex.
    """
    base = Path(dir_contrato) if dir_contrato is not None else DATOS_HITO2_DIR / "contrato_ci"
    escenarios = cargar_escenarios(base / "escenarios.csv")
    economia = economia_override if economia_override is not None else cargar_economia(base / "economia.json")

    if ruta_trayectorias is None:
        cand_full = base / "trayectorias.csv"
        cand_bordes = base / "trayectorias_bordes.csv"
        ruta_trayectorias = cand_full if cand_full.exists() else cand_bordes

    validacion = validar_y_resumir_trayectorias(
        ruta_trayectorias,
        escenarios,
        exigir_serie_completa=exigir_serie_completa,
    )
    chequeo_eco = verificar_bloqueo_economico(economia, insumos=INSUMOS, acciones=ACCIONES_TRIPLETA)
    devengo = economia["convencion_devengo"]
    estado_t0 = validacion["estado_t0"]
    estado_tT = validacion["estado_tT"]

    # Evaluar cada realización por separado (sin promediar entre realizaciones EMA)
    tripletas = []
    for rid in escenarios["realizaciones"]:
        meta_a0 = escenarios["por_realizacion"][rid]["A0"]
        es_nulo = meta_a0["diseno"].strip() == "control_nulo"

        s0_a0, sT_a0 = estado_t0[(rid, "A0")], estado_tT[(rid, "A0")]
        s0_a1, sT_a1 = estado_t0[(rid, "A1")], estado_tT[(rid, "A1")]
        s0_ap, sT_ap = estado_t0[(rid, "A1+pan")], estado_tT[(rid, "A1+pan")]

        op_a1 = _resumen_operativo_diferencia(sT_a0, sT_a1)
        op_ap = _resumen_operativo_diferencia(sT_a0, sT_ap)
        id_a1_a0 = identidad_condicional_delta_J(s0_a0, sT_a0, s0_a1, sT_a1, devengo=devengo)
        id_ap_a0 = identidad_condicional_delta_J(s0_a0, sT_a0, s0_ap, sT_ap, devengo=devengo)
        id_ap_a1 = identidad_condicional_delta_J(s0_a1, sT_a1, s0_ap, sT_ap, devengo=devengo)
        eq_pan = _punto_equilibrio_parcial_pan(id_ap_a1)

        bloque_economico = None
        if not chequeo_eco["bloqueado"]:
            j_a0 = calcular_J_flujos_fisicos(s0_a0, sT_a0, economia, "A0")
            j_a1 = calcular_J_flujos_fisicos(s0_a1, sT_a1, economia, "A1")
            j_ap = calcular_J_flujos_fisicos(s0_ap, sT_ap, economia, "A1+pan")
            j_map = {"A0": j_a0["J"], "A1": j_a1["J"], "A1+pan": j_ap["J"]}
            dj_map = {a: j_map[a] - j_map["A0"] for a in ACCIONES_TRIPLETA}

            l_max_val = economia["L_max"]["valor"] if isinstance(economia["L_max"], dict) else economia["L_max"]
            eps_val = economia["epsilon"]["valor"] if isinstance(economia["epsilon"], dict) else economia["epsilon"]
            l_max = 0.0 if l_max_val is None else float(l_max_val)
            eps = 0.0 if eps_val is None else float(eps_val)

            dec_negocio = evaluar_tripleta_puntual_con_decidir(
                j_map, ACCIONES_TRIPLETA, permitidas=permitidas_negocio, l_max=l_max, eps_cierre=eps, actual=0
            )
            dec_api = evaluar_tripleta_puntual_con_decidir(
                j_map, ACCIONES_TRIPLETA, permitidas=permitidas_api, l_max=l_max, eps_cierre=eps, actual=0
            )
            bloque_economico = {
                "estatus": chequeo_eco["estatus_global"],
                "es_recomendacion_real": chequeo_eco["es_recomendacion_real"],
                "J": j_map,
                "delta_J_vs_A0": dj_map,
                "delta_J_A1pan_vs_A1": float(j_map["A1+pan"] - j_map["A1"]),
                "evaluacion_decidir_negocio": dec_negocio,
                "evaluacion_decidir_api": dec_api,
            }

        tripletas.append({
            "realization_id": rid,
            "diseno": meta_a0["diseno"],
            "es_control_nulo": es_nulo,
            "parametros_A1": escenarios["por_realizacion"][rid]["A1"]["parametros_dict"],
            "parametros_A1_pan": escenarios["por_realizacion"][rid]["A1+pan"]["parametros_dict"],
            "operativo_A1_vs_A0": op_a1,
            "operativo_A1pan_vs_A0": op_ap,
            "identidad_condicional_A1_vs_A0": id_a1_a0,
            "identidad_condicional_A1pan_vs_A0": id_ap_a0,
            "identidad_condicional_A1pan_vs_A1": id_ap_a1,
            "equilibrio_parcial_palanca_pan": eq_pan,
            "evaluacion_economica_puntual": bloque_economico,
        })

    # Rangos descriptivos sobre realizaciones no nulas (NUNCA probabilidades ni promedio ponderado)
    no_nulas = [t for t in tripletas if not t["es_control_nulo"]]
    rangos_diseno = {
        "tipo_resumen": "RANGO_DISENO_SIN_PROBABILIDADES",
        "es_probabilidad": False,
        "n_realizaciones_no_nulas": len(no_nulas),
        "delta_ingreso_A1_vs_A0_min_max": [
            min(t["operativo_A1_vs_A0"]["delta_ingreso"] for t in no_nulas),
            max(t["operativo_A1_vs_A0"]["delta_ingreso"] for t in no_nulas),
        ],
        "delta_ingreso_A1pan_vs_A0_min_max": [
            min(t["operativo_A1pan_vs_A0"]["delta_ingreso"] for t in no_nulas),
            max(t["operativo_A1pan_vs_A0"]["delta_ingreso"] for t in no_nulas),
        ],
        "delta_ingreso_A1pan_vs_A1_min_max": [
            min(t["identidad_condicional_A1pan_vs_A1"]["delta_ingreso"] for t in no_nulas),
            max(t["identidad_condicional_A1pan_vs_A1"]["delta_ingreso"] for t in no_nulas),
        ],
        "c_pan_equilibrio_parcial_min_max": [
            min(
                t["equilibrio_parcial_palanca_pan"]["c_pan_equilibrio_mxn"]
                for t in no_nulas
                if t["equilibrio_parcial_palanca_pan"]["evaluable"]
            ),
            max(
                t["equilibrio_parcial_palanca_pan"]["c_pan_equilibrio_mxn"]
                for t in no_nulas
                if t["equilibrio_parcial_palanca_pan"]["evaluable"]
            ),
        ],
    }

    dominancia = None
    incertidumbre_profunda = None
    if not chequeo_eco["bloqueado"]:
        a1_supera_a0_en_todas = all(
            t["evaluacion_economica_puntual"]["delta_J_vs_A0"]["A1"] > 0 for t in no_nulas
        )
        ap_supera_a1_en_todas = all(
            t["evaluacion_economica_puntual"]["delta_J_A1pan_vs_A1"] > 0 for t in no_nulas
        )
        ninguna_supera_a0_en_negocio = [
            t["realization_id"]
            for t in no_nulas
            if t["evaluacion_economica_puntual"]["evaluacion_decidir_negocio"]["sin_alternativa_admisible_que_supere_base"]
        ]
        dominancia = {
            "estatus": chequeo_eco["estatus_global"],
            "es_recomendacion_real": chequeo_eco["es_recomendacion_real"],
            "A1_domina_estrictamente_A0_en_diseno": a1_supera_a0_en_todas,
            "A1pan_domina_estrictamente_A1_en_diseno": ap_supera_a1_en_todas,
            "realizaciones_sin_alternativa_admisible_mejor_que_A0_negocio": ninguna_supera_a0_en_negocio,
            "nota": "Dominancia condicionada a las realizaciones del diseño; no implica probabilidad.",
        }
        l_max_val = economia["L_max"]["valor"] if isinstance(economia["L_max"], dict) else economia["L_max"]
        eps_val = economia["epsilon"]["valor"] if isinstance(economia["epsilon"], dict) else economia["epsilon"]
        incertidumbre_profunda = {
            "estatus": chequeo_eco["estatus_global"],
            "es_recomendacion_real": chequeo_eco["es_recomendacion_real"],
            **evaluar_sin_W(
                {t["realization_id"]: t["evaluacion_economica_puntual"]["J"] for t in no_nulas},
                ACCIONES_TRIPLETA,
                permitidas=permitidas_negocio,
                l_max=0.0 if l_max_val is None else float(l_max_val),
                eps_cierre=0.0 if eps_val is None else float(eps_val),
                actual=0,
            ),
        }

    return {
        "validacion_fisica_y_esquema": {
            k: v for k, v in validacion.items() if k not in ("estado_t0", "estado_tT")
        },
        "bloqueo_economico": chequeo_eco,
        "rangos_diseno_ema": rangos_diseno,
        "dominancia_condicional": dominancia,
        "incertidumbre_profunda_sin_W": incertidumbre_profunda,
        "tripletas": tripletas,
    }
