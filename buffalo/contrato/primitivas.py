"""Primitivas matemáticas puras del contrato Buffalo (independientes de dominio).

Extraídas incrementalmente de `prototipos/contratacion/decidir.py` (v1.2) sin
arrastrar supuestos específicos de contratación (`costo_turno`, `dias_en_juego`,
`BETA_RIESGO`, ni modelos físicos de barra/caja).

Toda función aquí opera exclusivamente sobre arreglos numéricos (`numpy`) y
conserva paridad numérica exacta con v1.2.
"""

from __future__ import annotations

import numpy as np

NU_VEROSIM = 10.0


def log_verosimilitud_t(g_obs, mu, sigma, nu: float = NU_VEROSIM):
    """Log-verosimilitud Student-t vectorizada (por defecto `nu = 10`).

    Devuelve `(ll, z_abs)` con la misma forma que el broadcast de `(g_obs, mu, sigma)`.
    Omite únicamente la constante aditiva de normalización dependiente de `nu`,
    que cancela exactamente al normalizar pesos entre hipótesis bajo el mismo `nu`.
    """
    s = np.maximum(np.asarray(sigma, dtype=float), 1e-6)
    z = (np.asarray(g_obs, dtype=float) - np.asarray(mu, dtype=float)) / s
    ll = -0.5 * (nu + 1.0) * np.log1p((z * z) / nu) - np.log(s)
    return ll, np.abs(z)


def log_t_batch(y_obs, mu, sigma, nu: float = NU_VEROSIM):
    """Log-verosimilitud Student-t en lote: `y_obs` `(S, 1)`, `mu`/`sigma` `(1, K)` -> `(S, K)`."""
    s = np.maximum(np.asarray(sigma, dtype=float), 1e-6)
    z = (np.asarray(y_obs, dtype=float) - np.asarray(mu, dtype=float)) / s
    return -0.5 * (nu + 1.0) * np.log1p((z * z) / nu) - np.log(s)


def normaliza_batch(lw_batch):
    """Normaliza filas de log-pesos `(S, K)` a pesos `(S, K)` que suman 1 sin producir NaN."""
    lw = np.asarray(lw_batch, dtype=float)
    ok = np.isfinite(lw)
    mx = np.where(ok, lw, -np.inf).max(axis=1, keepdims=True)
    mx_safe = np.where(np.isfinite(mx), mx, 0.0)
    w = np.where(ok, np.exp(np.where(ok, lw - mx_safe, -np.inf)), 0.0)
    s = w.sum(axis=1, keepdims=True)
    return np.where(s > 0, w / np.where(s > 0, s, 1.0), 1.0 / max(lw.shape[1], 1))


def normaliza_pesos(log_w):
    """Normaliza un vector 1D de log-pesos `(K,)` a probabilidades que suman 1."""
    lw = np.asarray(log_w, dtype=float).reshape(1, -1)
    return normaliza_batch(lw)[0]


def sortea_estados_crn(W_flat, S: int, rng) -> np.ndarray:
    """Sortea `S` índices de estado con muestreo sistemático estratificado desde `W_flat`."""
    w = np.asarray(W_flat, dtype=float).reshape(-1)
    s = float(w.sum())
    if s <= 0:
        raise ValueError("W_flat debe tener masa positiva.")
    cdf = np.cumsum(w / s)
    cdf[-1] = 1.0
    u = (np.arange(int(S)) + rng.random()) / int(S)
    return np.minimum(np.searchsorted(cdf, u), len(w) - 1)


def entropia_bits(W) -> float | np.ndarray:
    """Entropía de Shannon en bits (base 2) para un vector `(K,)` o lote `(S, K)`."""
    w = np.asarray(W, dtype=float)
    if w.ndim == 1:
        s = float(w.sum())
        if s <= 0:
            return 0.0
        p = w / s
        pos = p > 0.0
        return float(-np.sum(p[pos] * np.log2(p[pos])))
    s = w.sum(axis=-1, keepdims=True)
    p = np.where(s > 0, w / np.where(s > 0, s, 1.0), 0.0)
    term = np.where(p > 0.0, p * np.log2(np.where(p > 0.0, p, 1.0)), 0.0)
    return -np.sum(term, axis=-1)


def evalua_terminal(J, W, actual: int = 0, costo_deshacer: float = 0.0):
    """Ganancia esperada `G(a; W)` y daño esperado `D(a; W)` frente al statu quo seguro (índice 0).

    Si `actual != 0`, retirarse a la acción 0 o cambiar de acción paga `costo_deshacer`,
    mientras conservar `actual` lo evita. Así el statu quo siempre tiene `D[0] = 0`.
    """
    J = np.asarray(J, dtype=float)
    W = np.asarray(W, dtype=float)
    if J.ndim == 3:
        M, Q, A = J.shape
        J2 = J.reshape(M * Q, A)
        W2 = W.reshape(M * Q) if W.ndim == 2 else np.repeat(W, Q)
    else:
        J2 = J
        W2 = W.sum(axis=1) if W.ndim == 2 else W
    sw = float(W2.sum())
    w = W2 / sw if sw > 0 else np.full(len(W2), 1.0 / max(len(W2), 1))
    if costo_deshacer and actual != 0:
        cambia = np.arange(J2.shape[1]) != actual
        J_net = J2 - np.where(cambia, float(costo_deshacer), 0.0)[None, :]
    else:
        J_net = J2
    dJ = J_net - J_net[:, 0:1]
    G = w @ dJ
    D = w @ np.maximum(0.0, -dJ)
    return G, D


def delta(
    J,
    W,
    permitidas,
    l_max: float,
    eps_cierre: float = 0.0,
    actual: int = 0,
    costo_deshacer: float = 0.0,
):
    """Regla terminal única: `argmax_{a in A_ok} G(a; W)` con `D(a; W) <= l_max` y `G(a; W) >= umbral`."""
    G, D = evalua_terminal(J, W, actual=actual, costo_deshacer=costo_deshacer)
    perm = np.asarray(permitidas, dtype=bool)
    umbral = np.full(len(G), float(eps_cierre))
    umbral[0] = 0.0
    if actual != 0:
        umbral[actual] = 0.0
    ok = perm & (D <= l_max) & (G >= umbral)
    ok[0] = True
    a_star = int(np.where(ok, G, -np.inf).argmax())
    return a_star, G, D


def delta_batch(
    dJ_flat,
    neg_dJ_flat,
    W_batch,
    permitidas,
    l_max: float,
    eps_cierre: float = 0.0,
    actual: int = 0,
):
    """Evaluación vectorizada de `delta` sobre un lote de `S` creencias `W_batch` `(S, K)`."""
    G = W_batch @ dJ_flat
    D = W_batch @ neg_dJ_flat
    perm = np.asarray(permitidas, dtype=bool)
    umbral = np.full(dJ_flat.shape[1], float(eps_cierre))
    umbral[0] = 0.0
    if actual != 0:
        umbral[actual] = 0.0
    ok = perm[None, :] & (D <= l_max) & (G >= umbral[None, :])
    ok[:, 0] = True
    a_star = np.where(ok, G, -np.inf).argmax(axis=1)
    return a_star, G, D
