"""Cuánta historia necesita un negocio para distinguir un cambio de sus propias rachas.

Uso: python -m prototipos.inferencia.medir_fluctuacion [negocios por celda]
Los tamaños van en veces lo que el negocio se mueve de una semana cualquiera a su promedio, porque la prueba no
depende de otra cosa: caer 20 % es enorme en un negocio que se mueve 3 % y rutina en uno que se mueve 15 %.
"""
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from . import fluctuacion as fl  # noqa: E402

SEMANAS = (13, 17, 26, 39, 52, 78, 104)
PARECIDOS = (0, .5, .8, .95)
CAMBIOS = {"de golpe y sigue": (13, None, 0), "gradual en 8 semanas y sigue": (13, None, 8), "dura 8 semanas": (10, 8, 0),
           "dura 5 semanas": (8, 5, 0), "dura 3 semanas": (6, 3, 0)}
TAMANOS = (3, 5, 8)


def _malas(rng, Z):
    """Una o dos semanas sueltas muy malas en cada negocio, de 4 a 8 veces lo que se mueve."""
    for z in Z:
        z[rng.choice(len(z), rng.integers(1, 3), replace=False)] -= rng.uniform(4, 8)
    return Z


def fila(t):
    n, phi, series = t
    rng = np.random.default_rng([n, int(phi * 100), 3])

    def dice(Z):
        return round(float((fl.azar(Z)[0] <= fl.P_AZAR).mean()), 3)
    out = {"sin cambio": dice(fl.fluctuar(rng, series, n, phi)),
           "sin cambio, con semanas malas": dice(_malas(rng, fl.fluctuar(rng, series, n, phi)))}
    for nombre, (final, dura, r) in CAMBIOS.items():
        a = n - min(final, n // 2)
        forma = (a, n if dura is None else min(a + dura, n), r)
        for c in TAMANOS:
            out[f"{nombre}, x{c}"] = dice(fl.fluctuar(rng, series, n, phi) - c * fl._perfil(forma, n))
    return n, phi, out


if __name__ == "__main__":
    series = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    tareas = [(n, p, series) for p in PARECIDOS for n in SEMANAS[::-1]]
    with Pool(int(os.environ.get("PROCESOS", 4))) as pool:
        R = {(n, p): o for n, p, o in pool.imap_unordered(fila, tareas, chunksize=1)}
    for p in PARECIDOS:
        print(f"\nparecido de una semana a la siguiente: {p}\n" + " " * 38 + "".join(f"{n:>7}" for n in SEMANAS) + "  semanas")
        for k in R[SEMANAS[0], p]:
            print(f"{k:38}" + "".join(f"{R[n, p][k]:>7.1%}" if k.startswith("sin") else f"{R[n, p][k]:>7.0%}" for n in SEMANAS))
