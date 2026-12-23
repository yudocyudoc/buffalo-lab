"""Compara el modelo de stocks y flujos con eventos discretos, con los mismos parámetros.

    python -m prototipos.contratacion.comprobar salida.json
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from . import eventos as ev
from . import jornada as jo

B = 32
LLEGAN = np.full(B, 0.35)
LLEGAN[[3, 10]], LLEGAN[4:10], LLEGAN[24:28] = 0.7, 1.0, 0.6
PICO = slice(3, 12)
NORMAL = dict(cobro=0.7, preparacion=0.7, puestos_barra=3, paciencia=10.0, miran=0.5, personas_grupo=1.5, personas_pico=1.0,
              pedidos=[0.6, 0.3, 0.1])
SITUACIONES = {
    "holgado": ({}, 1, 2),
    "caja casi al límite": ({"cobro": 0.95}, 1, 2),
    "caja rebasada": ({"cobro": 1.3}, 1, 2),
    "caja rebasada, nadie mira antes": ({"cobro": 1.3, "miran": 0.0}, 1, 2),
    "caja rebasada, gente paciente": ({"cobro": 1.1, "paciencia": 40.0}, 1, 2),
    "dos cajas casi al límite": ({"cobro": 1.8}, 2, 2),
    "barra rebasada": ({"preparacion": 1.8}, 1, 2),
    "barra rebasada, gente impaciente": ({"preparacion": 1.8, "paciencia": 5.0}, 1, 2),
}


def una(args):
    nombre, dias = args
    cambia, caja, barra = SITUACIONES[nombre]
    m = {**NORMAL, **cambia}
    per = {"caja": np.full(B, caja), "barra": np.full(B, barra)}
    q, k = np.array(m["pedidos"]), np.arange(1, 4)
    media, lote = (q * k).sum(), (q * k * k).sum() / (q * k).sum()
    p = {a: np.array([v]) for a, v in m.items() if a != "pedidos"}
    p["pedidos_grupo"] = np.array([media])
    dias_ev = [ev.resumen(*ev.dia(m, LLEGAN, per, np.random.default_rng([7, s])), B) for s in range(dias)]

    def junta(f):
        return {"pagan": f["pagan"][PICO].sum(), "se_pierden": (f["no_entran"] + f["abandonan"])[PICO].sum(),
                "formados": f["formados"][PICO].mean(), "pendientes": f["pendientes"][PICO].mean()}
    out = {"eventos": junta({a: np.mean([d[a] for d in dias_ev], 0) for a in dias_ev[0]})}
    for modo, curva, azar in (("con_azar", "azar", 1.0), ("medio_azar", "azar", 0.5), ("sin_azar", "minimo", 1.0)):
        s = jo.simular({**p, "azar": np.array([azar])}, LLEGAN, per, lote, curva)
        out[modo] = junta({a: v[0] for a, v in s.items() if v.ndim == 2})
    return nombre, {a: {b: round(float(c), 2) for b, c in v.items()} for a, v in out.items()}


if __name__ == "__main__":
    with Pool(4) as pool:
        r = dict(pool.map(una, [(n, 400) for n in SITUACIONES], chunksize=1))
    for n, v in r.items():
        print(n)
        for modo, x in v.items():
            print(f"  {modo:11s}", x)
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
