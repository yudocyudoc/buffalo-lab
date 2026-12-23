"""¿Qué dice y qué no dice contar la fila? Negocios al azar, con distinta afluencia, ritmo, paciencia y error al contar.

    python -m prototipos.contratacion.fila salida.json

Solo usa el negocio por eventos discretos; no toca el modelo ni la investigación.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from . import casos
from . import eventos as ev


def uno(semilla):
    _, v = casos.sortear_mundo(semilla)
    rng = np.random.default_rng([41, semilla])
    u = rng.uniform
    pico = np.array(v["pico"])
    llegan = np.array(v["llegan"]) * u(0.6, 1.6)
    alto, media = llegan.max(), float(np.dot(v["pedidos"], [1, 2, 3]))
    caja, barra = int(rng.integers(1, 3)), int(rng.integers(1, 4))
    uso_c, uso_b = u(0.45, 1.4), u(0.45, 1.4)
    v.update(cobro=uso_c * caja / alto, preparacion=uso_b * barra / (alto * media), puestos_barra=4,
             paciencia=float(np.exp(u(np.log(5), np.log(50)))))
    per = {"caja": np.full(casos.B, caja), "barra": np.full(casos.B, barra)}
    f, q, van, llegaron = [], [], 0, 0
    for d in range(40):
        factor = np.exp(rng.normal(0, v["dia_a_dia"]))
        g, m = ev.dia(v, llegan * factor, per, rng)
        if d < 3:
            x = np.array([(a, b) for t, a, b in m if pico[int(t // 15)]], float)
            # quien cuenta se equivoca cada vez y además tiene un sesgo propio
            sesgo = np.exp(rng.normal(0, 0.15))
            x = np.maximum(np.round(x * sesgo * np.exp(rng.normal(0, 0.25, x.shape))), 0)
            f.append(x[:, 0].mean())
            q.append(x[:, 1].mean())
        e = [a for a in g if pico[min(int(a["t"] // 15), casos.B - 1)]]
        llegaron += len(e)
        van += sum(a["estado"] in ("no_entra", "abandona") for a in e)
    return {"formados": float(np.mean(f)), "pendientes": float(np.mean(q)), "pierde": van / llegaron, "uso_caja": uso_c, "uso_barra": uso_b,
            "manos_barra": barra, "afluencia": float(alto), "paciencia": v["paciencia"]}


def orden(x, y):
    """Probabilidad de que un caso con y verdadero tenga x mayor que uno con y falso (0.5 es no saber nada)."""
    a, b = np.array(x)[y], np.array(x)[~y]
    return round(float(np.mean((a[:, None] > b[None]) + 0.5 * (a[:, None] == b[None]))), 2)


if __name__ == "__main__":
    with Pool(4) as pool:
        R = pool.map(uno, range(3000, 3400), chunksize=10)
    c = {k: np.array([r[k] for r in R]) for k in R[0]}
    pierde = c["pierde"] >= 0.03
    # dónde frena: de los que pierden, ¿hay más formados que pendientes por persona en barra?
    dice_caja = c["formados"] > c["pendientes"] / c["manos_barra"] - 1
    es_caja = c["uso_caja"] > c["uso_barra"]
    claro = np.abs(c["uso_caja"] - c["uso_barra"]) > 0.15
    total = c["formados"] + c["pendientes"]
    out = {"negocios": len(R), "pierden_3_por_ciento_o_mas": int(pierde.sum()),
           "donde_frena": {"acierta": round(float((dice_caja == es_caja)[pierde].mean()), 2),
                           "acierta_si_la_diferencia_es_clara": round(float((dice_caja == es_caja)[pierde & claro].mean()), 2)},
           "si_se_pierde_gente": {"orden_general": orden(total, pierde)}}
    corte = np.median(c["afluencia"])
    for nombre, m in (("poca_afluencia", c["afluencia"] < corte), ("mucha_afluencia", c["afluencia"] >= corte),
                      ("gente_impaciente", c["paciencia"] < 15), ("gente_paciente", c["paciencia"] >= 15)):
        out["donde_frena"][nombre] = round(float((dice_caja == es_caja)[pierde & m].mean()), 2)
        out["si_se_pierde_gente"][nombre] = orden(total[m], pierde[m])
    # con la misma fila, cuánto puede cambiar la pérdida
    out["con_la_misma_fila"] = {f"{a} a {b} esperando": {"negocios": int(((total >= a) & (total < b)).sum()),
                                                         "se_pierde_entre": [round(float(q), 3) for q in np.percentile(c["pierde"][(total >= a) & (total < b)], [10, 90])]}
                                for a, b in ((0, 2), (2, 4), (4, 8), (8, 16))}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if len(sys.argv) > 1:
        with open(sys.argv[1], "w", encoding="utf-8") as fh:
            json.dump(out, fh, ensure_ascii=False, indent=1)
