"""Identidad contable P0 en flujos físicos, bloqueo económico y puente directo a `buffalo.contrato`.

Importa directamente `evalua_terminal` y `delta` desde `buffalo.contrato.primitivas`
(misma identidad de objeto `is` que re-exporta `prototipos.contratacion.decidir`)
sin duplicar su lógica.
"""

from __future__ import annotations

import numpy as np

from buffalo.contrato.primitivas import delta, evalua_terminal

from .esquema import ACCIONES_TRIPLETA, INSUMOS, ErrorValidacionP0

FUNCIONES_REUTILIZADAS_V1_2 = (
    "evalua_terminal",
    "delta",
)


def _valor_y_estatus(entrada: dict | float | int | None) -> tuple[float | None, str]:
    if entrada is None:
        return None, "faltante"
    if isinstance(entrada, (int, float)):
        return float(entrada), "observado"
    val = entrada.get("valor")
    est = str(entrada.get("estatus", "faltante" if val is None else "observado"))
    return (None if val is None else float(val)), est


def _es_faltante(val: float | None, estatus: str) -> bool:
    return val is None or estatus.lower() == "faltante"


def _es_hipotetico(estatus: str) -> bool:
    return "hipotetic" in estatus.lower()


def verificar_bloqueo_economico(
    economia: dict,
    *,
    insumos: tuple[str, ...] = INSUMOS,
    acciones: tuple[str, ...] = ACCIONES_TRIPLETA,
) -> dict:
    """Verifica si existen datos económicos completos para calcular un beneficio neto definitivo `J`.

    Nunca imputa ceros implícitos para costos faltantes y rechaza el uso de `costo_turno`.
    """
    if "costo_turno" in economia:
        raise ErrorValidacionP0("No se permite `costo_turno` en el contrato económico de campaña.")

    faltantes: list[str] = []
    hipoteticos: list[str] = []

    for ins in insumos:
        val, est = _valor_y_estatus(economia.get("costo_unitario", {}).get(ins))
        if _es_faltante(val, est):
            faltantes.append(f"costo_unitario.{ins}")
        elif _es_hipotetico(est):
            hipoteticos.append(f"costo_unitario.{ins}")

    for act in acciones:
        val_b, est_b = _valor_y_estatus(economia.get("B", {}).get(act))
        if _es_faltante(val_b, est_b):
            faltantes.append(f"B.{act}")
        elif _es_hipotetico(est_b):
            hipoteticos.append(f"B.{act}")

    for campo in ("costos_variables_otros", "costo_implementacion", "costo_reversion"):
        entrada = economia.get(campo)
        if isinstance(entrada, dict) and any(a in entrada for a in acciones):
            for act in acciones:
                val, est = _valor_y_estatus(entrada.get(act))
                if _es_faltante(val, est):
                    faltantes.append(f"{campo}.{act}")
                elif _es_hipotetico(est):
                    hipoteticos.append(f"{campo}.{act}")
        else:
            val, est = _valor_y_estatus(entrada)
            if _es_faltante(val, est):
                faltantes.append(campo)
            elif _es_hipotetico(est):
                hipoteticos.append(campo)

    umbrales_faltantes = []
    for u in ("L_max", "epsilon"):
        val, est = _valor_y_estatus(economia.get(u))
        if _es_faltante(val, est):
            umbrales_faltantes.append(u)

    bloqueado = len(faltantes) > 0
    if bloqueado:
        estatus_global = "BLOQUEADO_FALTAN_DATOS"
    elif hipoteticos:
        estatus_global = "HIPOTETICO_NO_RECOMENDACION"
    else:
        estatus_global = "OBSERVADO"

    return {
        "bloqueado": bloqueado,
        "estatus_global": estatus_global,
        "es_recomendacion_real": False if (bloqueado or hipoteticos) else True,
        "faltantes_criticos": faltantes,
        "umbrales_decision_faltantes": umbrales_faltantes,
        "campos_hipoteticos": hipoteticos,
        "convencion_devengo": economia["convencion_devengo"],
        "usa_costo_turno": False,
    }


def _costo_por_accion(entrada: dict | float | int | None, action_id: str) -> float:
    if isinstance(entrada, dict) and action_id in entrada:
        val, est = _valor_y_estatus(entrada[action_id])
    else:
        val, est = _valor_y_estatus(entrada)
    if _es_faltante(val, est):
        raise ErrorValidacionP0(f"Falta parámetro económico para acción '{action_id}'.")
    return float(val)


def calcular_J_flujos_fisicos(
    estado_t0: dict[str, float],
    estado_tT: dict[str, float],
    economia: dict,
    action_id: str,
    *,
    ventas_desagregadas: dict[str, float] | None = None,
    insumos: tuple[str, ...] = INSUMOS,
    tol_ingreso: float = 1e-4,
) -> dict:
    """Calcula la identidad contable exacta de `Buffalo_03 v0.3 §5.1` en flujos físicos absolutos:

        J(s, a) = sum_i p_{i,a} * q_i(s, a)
                  - sum_k c_k * C_k(s, a)
                  + V_rem(I_T(s, a)) - V_rem(I_0(s, a))
                  - B_a - C_impl(a) - C_var_otros(s, a)

    Reglas garantizadas:
      - Nunca aplica un margen porcentual constante a ingresos descontados.
      - Nunca vuelve a restar `merma` (ya capturada en `compras - (I_T - I_0)` bajo balance físico).
      - Nunca resta `costo_reversion` dentro de `J` (se aplica una sola vez en `decidir.evalua_terminal`/`delta`).
      - Respeta `convencion_devengo` (`recepcion`: valora solo `stock_k`; `pedido`: valora `stock_k + camino1_k + camino2_k`).
    """
    chequeo = verificar_bloqueo_economico(economia, insumos=insumos, acciones=(action_id,))
    if chequeo["bloqueado"]:
        raise ErrorValidacionP0(
            f"No puede calcularse J definitivo para '{action_id}'; faltan datos: {chequeo['faltantes_criticos']}"
        )

    # 1. Ingresos netos cobrados (paquete contado una sola vez, nunca con descuento doble)
    if ventas_desagregadas is not None:
        ingresos = 0.0
        for sku, cant in ventas_desagregadas.items():
            if sku not in economia["precios"]:
                raise ErrorValidacionP0(f"SKU '{sku}' sin precio declarado en economia.json")
            p_val, p_est = _valor_y_estatus(economia["precios"][sku])
            if _es_faltante(p_val, p_est):
                raise ErrorValidacionP0(f"Precio faltante para SKU '{sku}'")
            ingresos += float(p_val) * float(cant)
        if "ingreso" in estado_tT and abs(estado_tT["ingreso"] - ingresos) > tol_ingreso:
            raise ErrorValidacionP0(
                f"Reconciliación de ingresos falló en '{action_id}': "
                f"OpenModelica={estado_tT['ingreso']} vs flujos={ingresos}"
            )
    else:
        if "ingreso" not in estado_tT:
            raise ErrorValidacionP0(f"Falta `ingreso` en estado_tT para '{action_id}'")
        ingresos = float(estado_tT["ingreso"])

    # 2. Compras físicas y ajuste de inventario útil remanente según convención de devengo
    devengo = economia["convencion_devengo"]
    costo_compras = 0.0
    v_rem_0 = 0.0
    v_rem_T = 0.0
    detalle_insumos = {}

    for ins in insumos:
        c_val, _ = _valor_y_estatus(economia["costo_unitario"][ins])
        c_k = float(c_val)
        compras_k = float(estado_tT.get(f"compras_{ins}", 0.0))
        i0_k = float(estado_t0.get(f"stock_{ins}", 0.0))
        iT_k = float(estado_tT.get(f"stock_{ins}", 0.0))

        if devengo == "pedido":
            i0_k += float(estado_t0.get(f"camino1_{ins}", 0.0)) + float(estado_t0.get(f"camino2_{ins}", 0.0))
            iT_k += float(estado_tT.get(f"camino1_{ins}", 0.0)) + float(estado_tT.get(f"camino2_{ins}", 0.0))

        costo_k_compras = c_k * compras_k
        ajuste_inv_k = c_k * (iT_k - i0_k)
        costo_neto_insumo = costo_k_compras - ajuste_inv_k  # = c_k * (compras - (I_T - I_0)) = c_k * (consumo + merma)

        costo_compras += costo_k_compras
        v_rem_0 += c_k * i0_k
        v_rem_T += c_k * iT_k
        detalle_insumos[ins] = {
            "costo_unitario": c_k,
            "compras": compras_k,
            "inventario_util_0": i0_k,
            "inventario_util_T": iT_k,
            "costo_neto_usado_y_merma": costo_neto_insumo,
        }

    # 3. Pauta, implementación y otros costos variables (reversión NO se resta aquí)
    b_a = _costo_por_accion(economia["B"], action_id)
    c_impl = 0.0 if action_id == "A0" and not isinstance(economia["costo_implementacion"], dict) else _costo_por_accion(economia["costo_implementacion"], action_id)
    c_otros = 0.0 if action_id == "A0" and not isinstance(economia["costos_variables_otros"], dict) else _costo_por_accion(economia["costos_variables_otros"], action_id)

    j_val = ingresos - costo_compras + (v_rem_T - v_rem_0) - b_a - c_impl - c_otros

    return {
        "action_id": action_id,
        "estatus_economico": chequeo["estatus_global"],
        "es_recomendacion_real": chequeo["es_recomendacion_real"],
        "convencion_devengo": devengo,
        "J": float(j_val),
        "ingresos": float(ingresos),
        "costo_compras": float(costo_compras),
        "v_rem_0": float(v_rem_0),
        "v_rem_T": float(v_rem_T),
        "ajuste_inventario": float(v_rem_T - v_rem_0),
        "B": float(b_a),
        "costo_implementacion": float(c_impl),
        "costos_variables_otros": float(c_otros),
        "detalle_insumos": detalle_insumos,
    }


def identidad_condicional_delta_J(
    estado_t0_base: dict[str, float],
    estado_tT_base: dict[str, float],
    estado_t0_act: dict[str, float],
    estado_tT_act: dict[str, float],
    *,
    devengo: str = "recepcion",
    insumos: tuple[str, ...] = INSUMOS,
) -> dict:
    """Construye la frontera económica condicional exacta ΔJ sin inventar costos ni pesos.

        ΔJ = ΔR - sum_k coef_k * c_k - ΔB - ΔC_impl - ΔO
    donde `coef_k = Δcompras_k - (ΔI_T_k - ΔI_0_k)`.
    """
    delta_R = float(estado_tT_act["ingreso"] - estado_tT_base["ingreso"])
    coeficientes: dict[str, float] = {}
    detalle: dict[str, dict[str, float]] = {}

    for ins in insumos:
        d_comp = float(estado_tT_act.get(f"compras_{ins}", 0.0) - estado_tT_base.get(f"compras_{ins}", 0.0))
        i0_b = float(estado_t0_base.get(f"stock_{ins}", 0.0))
        i0_a = float(estado_t0_act.get(f"stock_{ins}", 0.0))
        iT_b = float(estado_tT_base.get(f"stock_{ins}", 0.0))
        iT_a = float(estado_tT_act.get(f"stock_{ins}", 0.0))
        if devengo == "pedido":
            i0_b += float(estado_t0_base.get(f"camino1_{ins}", 0.0)) + float(estado_t0_base.get(f"camino2_{ins}", 0.0))
            i0_a += float(estado_t0_act.get(f"camino1_{ins}", 0.0)) + float(estado_t0_act.get(f"camino2_{ins}", 0.0))
            iT_b += float(estado_tT_base.get(f"camino1_{ins}", 0.0)) + float(estado_tT_base.get(f"camino2_{ins}", 0.0))
            iT_a += float(estado_tT_act.get(f"camino1_{ins}", 0.0)) + float(estado_tT_act.get(f"camino2_{ins}", 0.0))
        d_i0 = i0_a - i0_b
        d_iT = iT_a - iT_b
        coef = d_comp - (d_iT - d_i0)
        coeficientes[ins] = float(coef)
        detalle[ins] = {
            "delta_compras": d_comp,
            "delta_stock_0": d_i0,
            "delta_stock_T": d_iT,
            "coef_costo_neto": float(coef),
        }

    # Fórmula legible para el dossier humano
    terminos = [f"{delta_R:+,.2f}"]
    for ins, coef in coeficientes.items():
        if abs(coef) > 1e-6:
            signo = "-" if coef > 0 else "+"
            terminos.append(f"{signo} {abs(coef):.5f}*c_{ins}")
    terminos.append("- ΔB - ΔC_impl - ΔO")

    return {
        "delta_ingreso": delta_R,
        "coeficientes_costo_unitario": coeficientes,
        "detalle_insumos": detalle,
        "formula_condicional": "ΔJ = " + " ".join(terminos),
    }


def evaluar_tripleta_puntual_con_decidir(
    J_por_accion: dict[str, float],
    acciones: tuple[str, ...] = ACCIONES_TRIPLETA,
    *,
    permitidas: tuple[bool, ...] = (True, True, True),
    l_max: float = 0.0,
    eps_cierre: float = 0.0,
    actual: int = 0,
    costo_reversion: float = 0.0,
) -> dict:
    """Evalúa una única realización (`K = 1`, `W = [1.0]`) reutilizando directamente `decidir.evalua_terminal` y `decidir.delta`.

    No aplica pesos `W = 1/N` sobre un ensemble EMA; se utiliza únicamente para comprobar
    admisibilidad (`permitidas`), materialidad (`eps_cierre`) y convención de reversión (`costo_deshacer`)
    en una realización puntual o bajo una creencia explícitamente suministrada.
    """
    J_mat = np.array([[float(J_por_accion[a]) for a in acciones]], dtype=float)
    W_puntual = np.array([1.0], dtype=float)
    perm = np.asarray(permitidas, dtype=bool)
    a_star, G, D = delta(
        J_mat,
        W_puntual,
        perm,
        l_max=float(l_max),
        eps_cierre=float(eps_cierre),
        actual=int(actual),
        costo_deshacer=float(costo_reversion),
    )
    G_chk, D_chk = evalua_terminal(J_mat, W_puntual, actual=int(actual), costo_deshacer=float(costo_reversion))
    assert np.allclose(G, G_chk) and np.allclose(D, D_chk)
    return {
        "acciones": list(acciones),
        "permitidas": [bool(x) for x in perm],
        "accion_elegida": acciones[a_star],
        "G": {acciones[i]: float(G[i]) for i in range(len(acciones))},
        "D": {acciones[i]: float(D[i]) for i in range(len(acciones))},
        "sin_alternativa_admisible_que_supere_base": bool(a_star == 0),
    }
