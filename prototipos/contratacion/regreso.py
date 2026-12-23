"""Mediano plazo: si la espera mejora, ¿cuántos clientes de más habría dentro de unos meses?

Dos stocks por semanas: clientes activos y espera percibida. Nada de esto se ha medido; se acota con dos extremos.

    espera de hoy --(retardo)--> espera percibida --> pérdida de clientes --> clientes activos --> llegadas --> espera de hoy

Es un bucle de balance: si vuelven más clientes, vuelve parte de la fila.
"""
import numpy as np

from . import decidir
from . import jornada as jo
from .modelos import cuesta

# extremos (alto, bajo): el alto es el que más clientes devolvería. Son juicio
RETARDO, PERMANENCIA = (14, 60), (90, 300)          # días
SENSIBILIDAD = (0.0, 1.5)                            # por cada 10 minutos de espera percibida, en logaritmo de la pérdida
NIVELES = np.linspace(0.85, 1.5, 6)


def _curva(p, llegadas, personal, c):
    """Tickets del día y espera del pico según cuántas llegadas haya respecto de hoy."""
    P, T, W = c.pico[None], [], []
    for a in NIVELES:
        s = jo.simular(p, llegadas * a, personal, c.negocio["lote"], remotos=c.remotos)
        T.append(s["pagan"].sum(1))
        W.append((s["formados"] * P).sum(1) * jo.BLOQUE / (s["pagan"] * P).sum(1) + (s["pendientes"] * P).sum(1) * jo.BLOQUE / (s["entregan"] * P).sum(1))
    return np.array(T).T, np.array(W).T


def _lee(tabla, x):
    z = np.clip((x - NIVELES[0]) / (NIVELES[1] - NIVELES[0]), 0, len(NIVELES) - 1.001)
    k, i = z.astype(int), np.arange(len(x))
    return tabla[i, k] + (z - k) * (tabla[i, k + 1] - tabla[i, k])


def aparte(c, acciones, permitidas, dias=156, por_rival=30):
    """Lo que cambiaría, a seis meses, si los clientes reaccionaran a la espera. Nunca entra en la recomendación.

    Toma la misma regla de decisión y las mismas versiones de cada rival, una vez con los clientes de hoy y otra con los que
    habría en el extremo alto. En el extremo bajo nadie cambia sus visitas y vale lo inmediato.
    """
    rng, r = np.random.default_rng(0), c.rival()
    i = np.concatenate([rng.choice(np.flatnonzero(m), min(por_rival, m.sum()), replace=False) for m in decidir.grupos(r, c.vivos)])
    p = {**{k: v[i] for k, v in c.p.items()}, "ritmo_nuevo": np.ones(len(i))}
    T0, W0 = _curva(p, c.llegadas[i], c.negocio["personal"], c)
    uno, margen = np.ones(len(i)), c.margen[i]
    hoy, antes = _lee(T0, uno), _lee(W0, uno)
    ya, luego, activos = np.zeros((3, len(i), len(acciones)))
    for j, a in enumerate(acciones):
        if a == "nada" or not permitidas[j]:
            continue
        T1, W1 = _curva(p, c.llegadas[i], c.personal[a], c)
        C, E = uno.copy(), antes.copy()
        for _ in range(dias):
            se_pierden = np.minimum(np.exp(SENSIBILIDAD[1] * (E - antes) / 10) / PERMANENCIA[0], 1)      # nadie se va dos veces
            C = C + 1 / PERMANENCIA[0] - C * se_pierden
            E = E + (_lee(W1, C) - E) / RETARDO[0]
        ya[:, j] = (_lee(T1, uno) - hoy) * margen - cuesta(a, c.negocio)
        luego[:, j] = (_lee(T1, C) - hoy) * margen - cuesta(a, c.negocio)
        activos[:, j] = C
    g, tolera = decidir.grupos(r[i], np.ones(len(i), bool)), decidir.ALCANZA * c.negocio["costo_turno"]
    con_hoy, con_mas = (acciones[decidir.mejor(J, g, permitidas, tolera)[0]] for J in (ya, luego))
    entre = lambda x: [round(float(q), 2) for q in np.percentile(x, [5, 95])]
    return {"es": "hipótesis sin medir: si la espera aleja clientes, al bajar volverían más",
            "cae_si": "seis meses después del cambio los clientes activos no superan la línea base de hoy",
            "por_accion": {a: {"pesos_por_dia_hoy": entre(ya[:, j]), "pesos_por_dia_a_seis_meses_extremo_alto": entre(luego[:, j]),
                               "clientes_activos_extremo_alto": entre(activos[:, j])}
                           for j, a in enumerate(acciones) if a != "nada" and permitidas[j]},
            "cambiaria_la_decision": con_mas != con_hoy, "convendria": con_mas}
