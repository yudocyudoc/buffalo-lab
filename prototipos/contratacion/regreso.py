"""Mediano plazo: si la espera mejora, ¿cuántos clientes de más habría dentro de unos meses?

Dos stocks por semanas: clientes activos y espera percibida. Nada de esto se ha medido; se acota con dos extremos.

    espera de hoy --(retardo)--> espera percibida --> pérdida de clientes --> clientes activos --> llegadas --> espera de hoy

Es un bucle de balance: si vuelven más clientes, vuelve parte de la fila.
"""
import numpy as np

from . import jornada as jo

RETARDO, PERMANENCIA = (14, 60), (90, 300)          # días
SENSIBILIDAD = (0.0, 1.5)                            # por cada 10 minutos de espera percibida, en logaritmo de la pérdida
NIVELES = np.linspace(0.85, 1.5, 6)


def proyectar(c, personal, dias=156, cuantos=60, semilla=0):
    """Tickets de más por día al final, en el extremo bajo (nadie vuelve más, 5 % de los candidatos) y en el alto (95 %). Usa candidatos en pie."""
    rng = np.random.default_rng(semilla)
    i = rng.choice(np.flatnonzero(c.vivos), min(cuantos, int(c.vivos.sum())), replace=False)
    p = {k: v[i] for k, v in c.p.items()}
    p["ritmo_nuevo"] = np.ones(len(i))
    n, L = len(i), c.negocio["lote"]
    P = c.pico[None]

    def curva(per):
        T, W = [], []
        for a in NIVELES:
            s = jo.simular(p, c.llegadas[i] * a, per, L)
            T.append(s["pagan"].sum(1))
            W.append((s["formados"] * P).sum(1) * jo.BLOQUE / (s["pagan"] * P).sum(1)
                     + (s["pendientes"] * P).sum(1) * jo.BLOQUE / (s["entregan"] * P).sum(1))
        return np.array(T).T, np.array(W).T

    def lee(tabla, x):
        z = np.clip((x - NIVELES[0]) / (NIVELES[1] - NIVELES[0]), 0, len(NIVELES) - 1.001)
        k = z.astype(int)
        return tabla[np.arange(n), k] + (z - k) * (tabla[np.arange(n), k + 1] - tabla[np.arange(n), k])
    T0, W0 = curva(c.negocio["personal"])
    T1, W1 = curva(personal)
    hoy, antes = lee(T0, np.ones(n)), lee(W0, np.ones(n))
    out = {}
    for nombre, s, tau, perm, q in (("extremo_bajo", SENSIBILIDAD[0], RETARDO[1], PERMANENCIA[1], 5),
                                    ("extremo_alto", SENSIBILIDAD[1], RETARDO[0], PERMANENCIA[0], 95)):
        C, E, serie = np.ones(n), antes.copy(), []
        for _ in range(dias):
            W = lee(W1, C)
            serie.append(lee(T1, C) - hoy)
            C = C + (1 - C * np.exp(s * (E - antes) / 10)) / perm
            E = E + (W - E) / tau
        serie = np.array(serie)
        out[nombre] = {"tickets_de_mas_por_dia": {f"semana {w}": round(float(np.percentile(serie[w * 6 - 1], q)), 1) for w in (1, 4, 13, 26)},
                       "clientes_activos": round(float(np.percentile(C, q)), 3)}
    return out
