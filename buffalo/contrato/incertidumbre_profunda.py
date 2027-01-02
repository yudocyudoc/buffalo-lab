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

    # 1. Tabla por realización (W = [1.0] puntual)
    por_realizacion: dict[str, dict] = {}
    matriz_J = np.zeros((len(rids), len(acciones_t)), dtype=float)
    matriz_dJ = np.zeros((len(rids), len(acciones_t)), dtype=float)

    for i, rid in enumerate(rids):
        j_row = np.array([float(J_por_realizacion[rid][a]) for a in acciones_t], dtype=float)
        matriz_J[i, :] = j_row
        a_star, G, D = delta(
            j_row.reshape(1, -1),
            np.array([1.0]),
            np.array(perm, dtype=bool),
            l_max=float(l_max),
            eps_cierre=float(eps_cierre),
            actual=int(actual),
            costo_deshacer=float(costo_deshacer),
        )
        matriz_dJ[i, :] = G  # Bajo W=[1.0], G coincide exactamente con ΔJ neto frente al statu quo
        argmax_permitida = max(acciones_permitidas, key=lambda a: float(J_por_realizacion[rid][a]))
        por_realizacion[rid] = {
            "J": {a: float(j_row[j]) for j, a in enumerate(acciones_t)},
            "delta_J_neto": {a: float(G[j]) for j, a in enumerate(acciones_t)},
            "D_puntual": {a: float(D[j]) for j, a in enumerate(acciones_t)},
            "argmax_J_permitida": argmax_permitida,
            "delta_puntual": acciones_t[a_star],
        }

    # 2. Dominancia entre acciones permitidas sobre el conjunto de realizaciones
    dominancia_estricta: list[dict] = []
    dominancia_debil: list[dict] = []
    idx_perm = [j for j, p in enumerate(perm) if p]
    for j1 in idx_perm:
        for j2 in idx_perm:
            if j1 == j2:
                continue
            dif = matriz_dJ[:, j1] - matriz_dJ[:, j2]
            if bool(np.all(dif > 1e-12)):
                dominancia_estricta.append({"dominante": acciones_t[j1], "dominada": acciones_t[j2]})
            elif bool(np.all(dif >= -1e-12) and np.any(dif > 1e-12)):
                dominancia_debil.append({"dominante": acciones_t[j1], "dominada": acciones_t[j2]})

    # 3. Criterios clásicos sin probabilidad: Wald (maximin ΔJ) y Savage (minimax regret sobre permitidas)
    peor_dJ = {}
    peor_rid_wald = {}
    for j in idx_perm:
        a = acciones_t[j]
        i_min = int(np.argmin(matriz_dJ[:, j]))
        peor_dJ[a] = float(matriz_dJ[i_min, j])
        peor_rid_wald[a] = rids[i_min]
    accion_wald = max(acciones_permitidas, key=lambda a: peor_dJ[a])

    # Arrepentimiento de Savage frente a la mejor acción permitida en cada realización
    mejor_J_por_rid = np.max(matriz_J[:, idx_perm], axis=1, keepdims=True)
    regret = mejor_J_por_rid - matriz_J
    max_regret = {}
    peor_rid_savage = {}
    for j in idx_perm:
        a = acciones_t[j]
        i_max = int(np.argmax(regret[:, j]))
        max_regret[a] = float(regret[i_max, j])
        peor_rid_savage[a] = rids[i_max]
    accion_savage = min(acciones_permitidas, key=lambda a: max_regret[a])

    # 4. Fronteras binarias analíticas (adverso vs favorable) para cada acción no-base permitida
    fronteras_binarias: dict[str, list[dict]] = {}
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

    return {
        "modo": "INCERTIDUMBRE_PROFUNDA_SIN_W",
        "es_probabilidad": False,
        "riesgo_D_activo_puntualmente": False,
        "nota_metodologica": (
            "Sin distribución multiestado W defendible, D <= L_max es inactivo en evaluación puntual "
            "(W = [1.0]). Las fronteras binarias muestran exactamente qué masa crítica p* sobre un estado "
            "favorable exigiría el contrato (por ganancia y por riesgo) sin inventar probabilidades."
        ),
        "acciones": list(acciones_t),
        "permitidas": list(perm),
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
    }
