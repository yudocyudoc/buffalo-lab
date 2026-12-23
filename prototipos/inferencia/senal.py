"""¿Conviene investigar ya, aunque todavía no se pueda decir que hubo un cambio?

Afirmar y averiguar no piden la misma evidencia. Para afirmar que el negocio cambió hay que descartar sus rachas
(`fluctuacion.py`). Para averiguar basta con que lo que puede perderse mientras se espera valga más que lo que cuesta
averiguarlo. Aquí se calcula lo segundo, y nunca se redacta como un cambio.

La cuenta es: probabilidad de que haya una baja en curso × lo que se perdería mientras se espera × la parte que
averiguar a tiempo puede evitar, contra lo que cuesta averiguar. Lo que ya terminó no pierde nada por esperar.
"""
from functools import lru_cache

import numpy as np
from scipy.special import log_ndtr

from .fluctuacion import PHI, _sin_memoria, _sin_semanas_sueltas

# Juicios de partida, sin datos de un negocio real. Van en el informe, y quien lo lea puede cambiarlos.
ANTES_DE_MIRAR = 0.1      # de cada 10 negocios, en cuántos hay una baja en curso antes de ver sus datos
BAJA_TIPICA = 0.25        # tamaño de una baja: las hay menores y mayores
EVITABLE = 0.5            # parte de la pérdida que se evita si se averigua a tiempo
ESPERA = 13               # semanas que se dejarían pasar juntando evidencia
RECIENTE = (2, 13)        # semanas que puede llevar la baja
DISPERSION = np.geomspace(0.005, 0.4, 40)


@lru_cache(None)
def _tramos(n):
    """Bajas que siguen: las que empezaron hace 2, 3... 13 semanas, dejando al menos 8 de antes."""
    k = np.arange(RECIENTE[0], min(RECIENTE[1], n - 8) + 1)
    return k, (np.arange(n)[None] >= n - k[:, None]).astype(float)


def baja_en_curso(z):
    """Probabilidad de que las últimas semanas estén por debajo de lo suyo, y cuánto. Promedia sobre lo que no se sabe:
    cuánto se mueve el negocio, cuánto duran sus rachas, desde cuándo baja y qué tanto."""
    z = _sin_semanas_sueltas(np.asarray(z, float)[None])[0]
    n = len(z)
    if n < 10:
        return None
    k, X = _tramos(n)
    s2 = DISPERSION ** 2
    nada, baja, media = [], [], []
    for f in PHI:
        u = _sin_memoria(np.ones(n), f)
        largo = np.sqrt(u @ u)
        u /= largo
        e = _sin_memoria(z, f)
        e -= (e @ u) * u
        d = _sin_memoria(X, f)
        d -= (d @ u)[:, None] * u
        L = np.sqrt((d * d).sum(1))
        g = d @ e / L
        base = .5 * np.log(1 - f * f) - np.log(largo) - (n - 1) / 2 * np.log(s2) - e @ e / 2 / s2
        # el tamaño de la baja se reparte como media campana, solo hacia abajo
        v = 1 / (L[:, None] ** 2 / s2 + 1 / BAJA_TIPICA ** 2)
        m = v * (g * L)[:, None] / s2
        r = -m / np.sqrt(v)
        cola = np.exp(log_ndtr(r))
        nada.append(base)
        baja.append(base + np.log(2) + .5 * np.log(v / BAJA_TIPICA ** 2) + m * m / 2 / v + log_ndtr(r))
        media.append(m - np.sqrt(v / 2 / np.pi) * np.exp(-r * r / 2) / np.maximum(cola, 1e-300))
    nada, baja, media = np.array(nada), np.array(baja), np.array(media)
    tope = max(nada.max(), baja.max())
    w = np.exp(baja - tope)
    a, b = np.exp(nada - tope).sum(), w.mean(1).sum()
    p = ANTES_DE_MIRAR * b / (ANTES_DE_MIRAR * b + (1 - ANTES_DE_MIRAR) * a)
    por_k = w.sum((0, 2)) / w.sum()
    return {"probabilidad": round(float(p), 3), "baja": round(float(max((w * media).sum() / w.sum(), -1)), 3),
            "semanas_bajando": int(k[por_k.argmax()])}


def conviene(b, venta_semanal, margen=None, costo=None):
    """`venta_semanal`: pesos por semana antes de la baja. `margen`: lo que queda de cada peso vendido tras los insumos.
    `costo`: lo que cuesta averiguarlo. Sin alguno de ellos responde hasta dónde puede y dice cuál falta."""
    falta = [k for k, q in (("ventas en pesos", venta_semanal), ("lo que le queda de cada peso vendido", margen), ("costo de averiguarlo", costo)) if q is None]
    out = {**b, "semanas_de_espera": ESPERA, "falta": falta,
           "supuestos": {"negocios con una baja en curso antes de mirar": ANTES_DE_MIRAR, "parte evitable de la pérdida": EVITABLE}}
    if venta_semanal is None or margen is None:
        return {**out, "conviene": None}
    pierde = -b["baja"] * venta_semanal * margen * ESPERA
    hasta = b["probabilidad"] * pierde * EVITABLE
    out.update(podria_perderse=round(pierde), conviene_si_cuesta_menos_de=round(hasta))
    return {**out, "conviene": None if costo is None else bool(hasta > costo)}
