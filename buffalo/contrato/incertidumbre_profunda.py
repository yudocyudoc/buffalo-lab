"""Modo formal de incertidumbre profunda ("sin W defendible") del contrato Buffalo.

Resuelve el hueco demostrado en el experimento de campaña comercial con dueño sintético:
  - Sin una distribución `W` empíricamente defendible, asignar `W = 1/N` sobre un ensemble
    EMA es científicamente inválido, pero evaluar cada realización por separado con `W = [1.0]`
    vuelve matemáticamente inactivo el límite de daño esperado `D <= L_max`.

Este módulo formaliza qué entrega el contrato cuando `W` no existe (`es_probabilidad = False`):
  1. Tabla exacta por realización (`J`, `ΔJ`, `argmax J`, `delta` puntual con `eps_cierre` y `permitidas`).
  2. Dominancia estricta y débil sobre el conjunto de realizaciones.
  3. Criterios clásicos libres de probabilidad: Wald (maximin) y Savage (minimax arrepentimiento).
  4. Fronteras analíticas de cambio de decisión en mezclas binarias `(s_adverso, s_favorable)`:
     calcula los umbrales exactos `p*_ganancia(eps)` y `p*_riesgo(L_max)` sin inventar `W`,
     identificando explícitamente la región `[p*_ganancia, p*_riesgo)` donde el límite
     `D <= L_max` veta una acción que tendría ganancia esperada positiva `G >= eps`.
"""

from __future__ import annotations

import numpy as np

from .primitivas import delta


def frontera_binaria_contrato(
    dj_adverso: float,
    dj_favorable: float,
    *,
    l_max: float,
    eps_cierre: float = 0.0,
) -> dict:
    """Umbrales críticos exactos de peso `p` sobre el estado favorable en una mezcla binaria `(1-p, p)`.

    Para una acción `a` con `ΔJ_adverso < 0` y `ΔJ_favorable > 0`:
      - Condición de ganancia material `G(a; p) = p*ΔJ_+ + (1-p)*ΔJ_- >= eps`:
            p >= p*_ganancia = (eps - ΔJ_-) / (ΔJ_+ - ΔJ_-)
      - Condición de riesgo tolerable `D(a; p) = (1-p)*(-ΔJ_-) <= L_max`:
            p >= p*_riesgo = max(0, 1 - L_max / (-ΔJ_-))
      - Umbral combinado del contrato:
            p*_contrato = max(p*_ganancia, p*_riesgo)

    Si `p*_riesgo > p*_ganancia`, en el intervalo `[p*_ganancia, p*_riesgo)` la acción tiene
    ganancia esperada material (`G >= eps`), pero `delta` la veta por exceder `L_max`.
    """
    d_neg = float(dj_adverso)
    d_pos = float(dj_favorable)
    if d_neg >= 0.0 or d_pos <= 0.0:
        raise ValueError("La frontera binaria requiere dj_adverso < 0 y dj_favorable > 0.")
    if l_max < 0.0 or eps_cierre < 0.0:
        raise ValueError("l_max y eps_cierre deben ser no negativos.")

    p_gan = (float(eps_cierre) - d_neg) / (d_pos - d_neg)
    p_riesgo = max(0.0, 1.0 - float(l_max) / (-d_neg))
    p_contrato = max(p_gan, p_riesgo)
    factible = bool(p_contrato <= 1.0)
    riesgo_domina = bool(p_riesgo > p_gan and p_gan <= 1.0)

    return {
        "es_probabilidad_asignada": False,
        "dj_adverso": d_neg,
        "dj_favorable": d_pos,
        "l_max": float(l_max),
        "eps_cierre": float(eps_cierre),
        "p_critico_ganancia": float(p_gan),
        "p_critico_riesgo": float(p_riesgo),
        "p_critico_contrato": float(p_contrato),
        "factible_en_simplex": factible,
        "riesgo_veta_ganancia_positiva": riesgo_domina,
        "intervalo_veto_por_riesgo": (
            [float(p_gan), float(min(1.0, p_riesgo))] if riesgo_domina else None
        ),
    }


def cotas_simplex_contrato(
    delta_J_neto,
    *,
    l_max: float,
    eps_cierre: float = 0.0,
) -> dict:
    """Dos cotas cerradas exactas sobre todo el N-símplex `Δ^{N-1}` (sin solver externo).

    Sea `d_i = ΔJ_neto(s_i, a)` para `i = 1..N`, particionado en:
      - `S_+ = {i : d_i > 0}` (favorables), `S_0 = {i : d_i == 0}` (neutros), `S_- = {i : d_i < 0}` (adversos).
      - `p_+ = sum_{i in S_+} w_i`, `p_- = sum_{i in S_-} w_i` para cualquier creencia `w in Δ^{N-1}`.

    1. **Cota necesaria (exacta como óptimo LP sobre `Δ^{N-1}`):**
       Ninguna creencia `w in Δ^{N-1}` con `p_+ < p_favorable_necesaria_min` (ni con
       `p_- > p_adversa_max_necesaria`) puede satisfacer simultáneamente `G(a; w) >= eps` y `D(a; w) <= l_max`.
       Se alcanza exactamente concentrando masa en `(argmax_{S_+} d_i, argmax_{S_0 U S_-} d_i)`.

    2. **Cota suficiente robusta (exacta sobre `Δ^{N-1}`):**
       Toda creencia `w in Δ^{N-1}` con `p_+ >= p_favorable_suficiente_min` satisface simultáneamente
       `G(a; w) >= eps` y `D(a; w) <= l_max` independientemente de cómo se reparta la masa dentro de
       `S_+` y `S_- U S_0`. (Si existe algún favorable con `0 < d_i < eps`, ninguna `p_+ <= 1` es
       suficiente sin restringirse al subconjunto favorable material `d_i >= eps`.)
    """
    d = np.asarray(delta_J_neto, dtype=float).reshape(-1)
    if d.size == 0:
        raise ValueError("delta_J_neto no puede estar vacío.")
    if l_max < 0.0 or eps_cierre < 0.0:
        raise ValueError("l_max y eps_cierre deben ser no negativos.")

    eps = float(eps_cierre)
    lm = float(l_max)
    fav = d[d > 1e-12]
    neu = d[np.abs(d) <= 1e-12]
    adv = d[d < -1e-12]

    if fav.size == 0 or float(np.max(fav)) < eps - 1e-12:
        return {
            "es_probabilidad_asignada": False,
            "factible_en_simplex": False,
            "p_favorable_necesaria_min": None,
            "p_favorable_necesaria_ganancia": None,
            "p_favorable_necesaria_riesgo": None,
            "p_adversa_max_necesaria": (None if adv.size == 0 else float(min(1.0, lm / float(np.min(-adv))))),
            "p_favorable_suficiente_min": None,
            "suficiente_en_simplex": False,
            "p_adversa_max_suficiente": (1.0 if adv.size == 0 else float(min(1.0, lm / float(np.max(-adv))))),
            "p_material_suficiente_min": None,
        }

    M_pos = float(np.max(fav))
    m_pos = float(np.min(fav))
    hay_neutro = neu.size > 0
    hay_adverso = adv.size > 0

    if not hay_adverso and not hay_neutro:
        # Todos los estados son estrictamente favorables (d_i > 0)
        return {
            "es_probabilidad_asignada": False,
            "factible_en_simplex": True,
            "p_favorable_necesaria_min": 1.0 if eps > 0 else 0.0,
            "p_favorable_necesaria_ganancia": 1.0 if eps > 0 else 0.0,
            "p_favorable_necesaria_riesgo": 0.0,
            "p_adversa_max_necesaria": 1.0,
            "p_favorable_suficiente_min": 1.0 if m_pos >= eps else None,
            "suficiente_en_simplex": bool(m_pos >= eps),
            "p_adversa_max_suficiente": 1.0,
            "p_material_suficiente_min": 1.0,
        }

    # --- Cota 1: Necesaria exacta sobre todo Δ^{N-1} ---
    d_mejor_no_pos = 0.0 if hay_neutro else float(np.max(adv))  # <= 0
    p_nec_gan = (eps - d_mejor_no_pos) / (M_pos - d_mejor_no_pos)
    if hay_adverso:
        L_menor = float(np.min(-adv))
        p_adv_max_nec = float(min(1.0, lm / L_menor))
        p_nec_riesgo = 0.0 if hay_neutro else float(max(0.0, 1.0 - lm / L_menor))
    else:
        p_adv_max_nec = 1.0
        p_nec_riesgo = 0.0
    p_nec = float(max(p_nec_gan, p_nec_riesgo))

    # --- Cota 2: Suficiente robusta exacta sobre todo Δ^{N-1} ---
    L_peor = float(np.max(-adv)) if hay_adverso else 0.0
    p_adv_max_suf = float(min(1.0, lm / L_peor)) if L_peor > 0.0 else 1.0
    p_suf_riesgo = float(max(0.0, 1.0 - lm / L_peor)) if L_peor > 0.0 else 0.0

    if m_pos >= eps:
        p_suf_gan = (eps + L_peor) / (m_pos + L_peor) if (m_pos + L_peor) > 0.0 else 0.0
        p_suf = float(max(p_suf_gan, p_suf_riesgo))
        suf_factible = bool(p_suf <= 1.0 + 1e-12)
    else:
        p_suf = None
        suf_factible = False

    # Cota suficiente sobre el subconjunto favorable material (d_i >= eps)
    fav_mat = d[d >= max(eps, 1e-12)]
    if fav_mat.size > 0:
        m_mat = float(np.min(fav_mat))
        p_mat_gan = (eps + L_peor) / (m_mat + L_peor) if (m_mat + L_peor) > 0.0 else 0.0
        p_mat_suf = float(max(p_mat_gan, p_suf_riesgo))
    else:
        p_mat_suf = None

    return {
        "es_probabilidad_asignada": False,
        "factible_en_simplex": bool(p_nec <= 1.0 + 1e-12),
        "p_favorable_necesaria_min": p_nec,
        "p_favorable_necesaria_ganancia": float(p_nec_gan),
        "p_favorable_necesaria_riesgo": float(p_nec_riesgo),
        "p_adversa_max_necesaria": p_adv_max_nec,
        "p_favorable_suficiente_min": p_suf,
        "suficiente_en_simplex": suf_factible,
        "p_adversa_max_suficiente": p_adv_max_suf,
        "p_material_suficiente_min": p_mat_suf,
    }


def evaluar_sin_W(
    J_por_realizacion: dict[str, dict[str, float]],
    acciones: list[str] | tuple[str, ...],
    *,
    permitidas: tuple[bool, ...] | list[bool] | None = None,
    l_max: float = 0.0,
    eps_cierre: float = 0.0,
    actual: int = 0,
    costo_deshacer: float = 0.0,
) -> dict:
    """Evalúa un conjunto de realizaciones bajo incertidumbre profunda (`W = None`, sin probabilidades)."""
    if not J_por_realizacion:
        raise ValueError("J_por_realizacion no puede estar vacío.")
    acciones_t = tuple(acciones)
    if len(acciones_t) < 2:
        raise ValueError("Se requieren al menos 2 acciones (índice 0 = statu quo).")

    perm = tuple(bool(x) for x in (permitidas if permitidas is not None else [True] * len(acciones_t)))
    if len(perm) != len(acciones_t):
        raise ValueError("`permitidas` debe tener la misma longitud que `acciones`.")
    if not perm[0]:
        raise ValueError("El statu quo (índice 0) debe estar siempre permitido.")

    rids = list(J_por_realizacion.keys())
    acciones_permitidas = [a for a, p in zip(acciones_t, perm) if p]
    idx_perm = [j for j, p in enumerate(perm) if p]

    # 1. Tabla por realización (W = [1.0] puntual) con J_net consistente con costo_deshacer
    por_realizacion: dict[str, dict] = {}
    matriz_J = np.zeros((len(rids), len(acciones_t)), dtype=float)
    for i, rid in enumerate(rids):
        matriz_J[i, :] = np.array([float(J_por_realizacion[rid][a]) for a in acciones_t], dtype=float)

    if costo_deshacer and actual != 0:
        cambia = np.arange(len(acciones_t)) != int(actual)
        matriz_J_net = matriz_J - np.where(cambia, float(costo_deshacer), 0.0)[None, :]
    else:
        matriz_J_net = matriz_J.copy()

    matriz_dJ = np.zeros((len(rids), len(acciones_t)), dtype=float)
    for i, rid in enumerate(rids):
        a_star, G, D = delta(
            matriz_J[i : i + 1, :],
            np.array([1.0]),
            np.array(perm, dtype=bool),
            l_max=float(l_max),
            eps_cierre=float(eps_cierre),
            actual=int(actual),
            costo_deshacer=float(costo_deshacer),
        )
        matriz_dJ[i, :] = G  # Bajo W=[1.0], G coincide exactamente con ΔJ_neto frente al statu quo
        j_net_row = matriz_J_net[i, :]
        argmax_idx = max(idx_perm, key=lambda j: float(j_net_row[j]))
        por_realizacion[rid] = {
            "J": {a: float(matriz_J[i, j]) for j, a in enumerate(acciones_t)},
            "J_neto": {a: float(j_net_row[j]) for j, a in enumerate(acciones_t)},
            "delta_J_neto": {a: float(G[j]) for j, a in enumerate(acciones_t)},
            "D_puntual": {a: float(D[j]) for j, a in enumerate(acciones_t)},
            "argmax_J_permitida": acciones_t[argmax_idx],
            "delta_puntual": acciones_t[a_star],
        }

    # 2. Dominancia entre acciones permitidas sobre el conjunto de realizaciones (usando J_neto / ΔJ_neto)
    dominancia_estricta: list[dict] = []
    dominancia_debil: list[dict] = []
    for j1 in idx_perm:
        for j2 in idx_perm:
            if j1 == j2:
                continue
            dif = matriz_dJ[:, j1] - matriz_dJ[:, j2]
            if bool(np.all(dif > 1e-12)):
                dominancia_estricta.append({"dominante": acciones_t[j1], "dominada": acciones_t[j2]})
            elif bool(np.all(dif >= -1e-12) and np.any(dif > 1e-12)):
                dominancia_debil.append({"dominante": acciones_t[j1], "dominada": acciones_t[j2]})

    # 3. Criterios clásicos sin probabilidad: Wald (maximin ΔJ_neto) y Savage (minimax regret sobre J_neto)
    peor_dJ = {}
    peor_rid_wald = {}
    for j in idx_perm:
        a = acciones_t[j]
        i_min = int(np.argmin(matriz_dJ[:, j]))
        peor_dJ[a] = float(matriz_dJ[i_min, j])
        peor_rid_wald[a] = rids[i_min]
    accion_wald = max(acciones_permitidas, key=lambda a: peor_dJ[a])

    # Arrepentimiento de Savage frente a la mejor acción permitida en J_neto (descontando costo_deshacer)
    mejor_J_net_por_rid = np.max(matriz_J_net[:, idx_perm], axis=1, keepdims=True)
    regret = mejor_J_net_por_rid - matriz_J_net
    max_regret = {}
    peor_rid_savage = {}
    for j in idx_perm:
        a = acciones_t[j]
        i_max = int(np.argmax(regret[:, j]))
        max_regret[a] = float(regret[i_max, j])
        peor_rid_savage[a] = rids[i_max]
    accion_savage = min(acciones_permitidas, key=lambda a: max_regret[a])

    # 4. Fronteras binarias analíticas + cotas cerradas exactas sobre todo el N-símplex Δ^{N-1}
    fronteras_binarias: dict[str, list[dict]] = {}
    cotas_simplex: dict[str, dict] = {}
    for j in idx_perm:
        if j == 0:
            continue
        a = acciones_t[j]
        adversas = [i for i in range(len(rids)) if matriz_dJ[i, j] < -1e-12]
        favorables = [i for i in range(len(rids)) if matriz_dJ[i, j] > 1e-12]
        pares = []
        for i_adv in adversas:
            for i_fav in favorables:
                fb = frontera_binaria_contrato(
                    matriz_dJ[i_adv, j],
                    matriz_dJ[i_fav, j],
                    l_max=float(l_max),
                    eps_cierre=float(eps_cierre),
                )
                pares.append({
                    "realizacion_adversa": rids[i_adv],
                    "realizacion_favorable": rids[i_fav],
                    **fb,
                })
        fronteras_binarias[a] = pares
        eps_accion = 0.0 if (actual != 0 and j == int(actual)) else float(eps_cierre)
        cotas_simplex[a] = cotas_simplex_contrato(
            matriz_dJ[:, j],
            l_max=float(l_max),
            eps_cierre=eps_accion,
        )

    return {
        "modo": "INCERTIDUMBRE_PROFUNDA_SIN_W",
        "es_probabilidad": False,
        "riesgo_D_activo_puntualmente": False,
        "nota_metodologica": (
            "Sin distribución multiestado W defendible, D <= L_max es inactivo en evaluación puntual "
            "(W = [1.0]). Las fronteras binarias y las cotas cerradas sobre todo el N-símplex Δ^{N-1} "
            "muestran exactamente qué masa crítica exigiría el contrato sin inventar probabilidades."
        ),
        "acciones": list(acciones_t),
        "permitidas": list(perm),
        "actual": int(actual),
        "costo_deshacer": float(costo_deshacer),
        "n_realizaciones": len(rids),
        "por_realizacion": por_realizacion,
        "dominancia": {
            "estricta": dominancia_estricta,
            "debil": dominancia_debil,
        },
        "wald_maximin": {
            "accion": accion_wald,
            "peor_delta_J_por_accion": peor_dJ,
            "realizacion_peor_por_accion": peor_rid_wald,
        },
        "savage_minimax_regret": {
            "accion": accion_savage,
            "arrepentimiento_max_por_accion": max_regret,
            "realizacion_peor_por_accion": peor_rid_savage,
        },
        "fronteras_binarias": fronteras_binarias,
        "cotas_simplex": cotas_simplex,
    }
