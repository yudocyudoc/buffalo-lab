"""¿Las señales que Buffalo recomienda investigar valen lo que cuestan?

Uso: python -m prototipos.inferencia.medir_senales 50000 300    (300 negocios con un cambio y 300 sin él)

Usa los negocios de `medir_cambios` y les pone dinero: precio, margen y lo que cuesta averiguar. Cada estrategia decide
si investigar al final de las 26 semanas, sin saber la verdad:
- buffalo: afirma un cambio que sigue, o ve una señal cuya pérdida posible supera lo que cuesta averiguarla
- solo si lo afirma: investiga nada más cuando el detector dice que hubo un cambio y sigue
- regla sencilla: las últimas 4 semanas vendieron al menos 10 % menos que las anteriores
- siempre
Se gana la parte evitable de lo que la baja real costaría durante la espera, y se paga cada investigación. Una baja que
ya terminó no deja nada que ganar.
"""
import json
import os
import sys
from functools import partial
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from . import casos_diarios as cd, investigar as inv, medir_cambios as mc, senal as sn  # noqa: E402

ESTRATEGIAS = ("buffalo", "solo si lo afirma", "regla sencilla", "siempre")


def dinero(semilla):
    rng = np.random.default_rng([semilla, 31])
    return {"margen": round(float(rng.uniform(0.5, 0.75)), 2), "costo": int(round(np.exp(rng.uniform(np.log(500), np.log(20000))), -2))}


def caso(tarea):
    clase, semilla = tarea
    ventas, fuentes, _, _ = cd.sortear(semilla, alterar=partial(mc.alterar, clase))
    n, d = mc.negocio(clase, semilla), dinero(semilla)
    c = inv.Caso(str(semilla), cd.INICIO, ventas)
    for f in ("comandas", "sensor_entrada", "contexto"):
        c.series.update(fuentes[f])
    c.dinero = d
    cambios = c._cambios(c.cuenta())
    afirma = any(q["serie"] in ("tickets", "comandas", "entradas") and q["certeza"] == "firme" and q["cambio"] < 0 and q["hasta"] is None
                 for q in cambios)
    s = c.senal(cambios)
    t, i = np.array(ventas["tickets"]), np.array(ventas["importe"])
    regla = t[-28:].mean() / t[:-28].mean() - 1 <= -0.1
    en_curso = clase == "cambio" and n["sigue"]
    pierde = 0.0
    if en_curso:  # lo que de verdad se deja de ganar mientras se espera
        antes = i[:n["desde"]].sum() / n["desde"] * 7
        pierde = n["baja"] * antes * d["margen"] * sn.ESPERA
    dice = {"buffalo": bool(afirma or (s and s["conviene"])), "solo si lo afirma": afirma, "regla sencilla": bool(regla), "siempre": True}
    return {"clase": "baja en curso" if en_curso else "baja que ya terminó" if clase == "cambio" else "nada cambia", "semilla": semilla, "negocio": n,
            "dinero": d, "en_juego": round(pierde), "afirma": afirma, "senal": s and {k: s[k] for k in ("probabilidad", "baja", "semanas_bajando", "conviene")},
            "hay_senal": s is not None, "investiga": dice,
            "neto": {k: round(sn.EVITABLE * pierde - d["costo"]) if v else 0 for k, v in dice.items()}}


def resumen(todos):
    out = {}
    for g in ("nada cambia", "baja que ya terminó", "baja en curso"):
        q = [r for r in todos if r["clase"] == g]
        out[g] = {"negocios": len(q), "el detector afirma un cambio que sigue": sum(r["afirma"] for r in q),
                  "además, señal": sum(r["hay_senal"] for r in q),
                  "de esas, conviene investigar": sum(bool(r["senal"] and r["senal"]["conviene"]) for r in q),
                  "investiga": {k: sum(r["investiga"][k] for r in q) for k in ESTRATEGIAS},
                  "costo de investigar": {k: sum(r["dinero"]["costo"] for r in q if r["investiga"][k]) for k in ESTRATEGIAS}}
        if g == "baja en curso":
            out[g]["en juego y sin investigar"] = {k: sum(r["en_juego"] for r in q if not r["investiga"][k]) for k in ESTRATEGIAS}
    out["pesos netos por negocio"] = {k: round(np.mean([r["neto"][k] for r in todos])) for k in ESTRATEGIAS}
    # la mitad de estos negocios tiene un cambio; en la calle serán menos, y entonces las falsas pesan más
    peso = [0.9 / sum(r["clase"] == "nada cambia" for r in todos) if r["clase"] == "nada cambia" else
            0.1 / sum(r["clase"] != "nada cambia" for r in todos) for r in todos]
    out["pesos netos por negocio si solo 1 de cada 10 tuviera un cambio"] = {k: round(float(np.average([r["neto"][k] for r in todos], weights=peso)))
                                                                             for k in ESTRATEGIAS}
    return out


def main():
    a, n = int(sys.argv[1]), int(sys.argv[2])
    if a % 8:
        raise SystemExit("la primera semilla debe ser múltiplo de 8: son los negocios donde no pasa nada")
    tareas = [(c, a + 8 * (i + n * j)) for i in range(n) for j, c in enumerate(mc.VERDAD)]
    todos = []
    with Pool(int(os.environ.get("PROCESOS", os.cpu_count()))) as p:
        for r in p.imap_unordered(caso, tareas):
            todos.append(r)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    print(json.dumps(resumen(todos), ensure_ascii=False))


if __name__ == "__main__":
    main()
