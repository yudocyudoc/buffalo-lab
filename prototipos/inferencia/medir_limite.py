"""Qué cuesta pedir 28 días para llamar cambio a una variación.

Uso: python -m prototipos.inferencia.medir_limite motor 17000 12      (12 cambios cortos y 12 negocios con rachas)
     python -m prototipos.inferencia.medir_limite cuenta 18000 200    (200 y 200, solo con la cuenta rápida)

Parte de un negocio de `casos_diarios` donde no pasa nada y le añade una de dos cosas:
- cambio: algo real reduce las entradas entre 15 y 40 % durante un tramo, y luego termina;
- rachas: nadie provoca nada, pero las semanas flojas y las buenas vienen juntas, como en un negocio con fluctuaciones
  habituales. Las rachas salen con la duración que salga.
Una racha aislada, igual de honda y de larga que un cambio corto, daría los mismos datos: ninguna regla sobre las entradas
puede separarlas, y por eso no se prueba aparte.
"""
import json
import os
import sys
from functools import partial
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from . import casos_diarios as cd  # noqa: E402
from .cuenta import cambio_de_comportamiento, cuenta_rapida  # noqa: E402
from .diario import dias_atipicos  # noqa: E402

DIAS = 182
VERDAD = {"cambio": {"tipo": "obra", "familias": {"demanda"}, "incidente": None},
          "rachas": {"tipo": "nada", "familias": set(), "incidente": None}}


def factor(clase, semilla, duracion):
    """Por cuánto se multiplica la afluencia cada día, y el tramo del cambio si lo hay."""
    rng = np.random.default_rng([semilla, 17])
    if clase == "cambio":
        n = int(rng.integers(duracion[0], duracion[1] + 1))
        a = int(rng.integers(28, DIAS - 28 - n))
        m = np.ones(DIAS)
        m[a:a + n] = 1 - rng.uniform(0.15, 0.4)
        return m, (a, a + n - 1)
    fi, sd = rng.uniform(0.5, 0.8), rng.uniform(0.05, 0.12)
    z = [rng.normal(0, sd)]
    for _ in range(DIAS // 7 - 1):
        z.append(fi * z[-1] + rng.normal(0, sd * np.sqrt(1 - fi ** 2)))
    return np.repeat(np.exp(z), 7), None


def alterar(clase, duracion, semilla, s):
    m, _ = factor(clase, semilla, duracion)
    rng, queda = np.random.default_rng([semilla, 19]), m / m.max()
    out = dict(s)
    vis, com = s["visitas"].astype(int), s["compras"].astype(int)
    # cada compra es de alguien que entró: se quitan primero las compras y después quienes entraron sin comprar
    out["compras"] = rng.binomial(com, queda).astype(float)
    out["visitas"] = (out["compras"] + rng.binomial(np.maximum(vis - com, 0), queda)).astype(float)
    out["ventas_registradas"] = out["compras"].copy()
    out["espera"] = s["espera"] * m ** 1.5  # con menos gente se espera menos
    return out


def con_motor(tarea):
    clase, semilla = tarea
    corto = (7, 27)
    r = cd.probar(semilla, alterar=partial(alterar, clase, corto), verdad=VERDAD[clase])
    return {**r, "clase": clase, "tramo": factor(clase, semilla, corto)[1]}


def con_cuenta(tarea):
    clase, semilla = tarea
    largo = (7, 48)
    ventas, fuentes, _, _ = cd.sortear(semilla, alterar=partial(alterar, clase, largo))
    s = {"tickets": ventas["tickets"], **fuentes["comandas"], "entradas": fuentes["sensor_entrada"]["entradas"], **fuentes["contexto"]}
    fuera = dias_atipicos([s[k] for k in ("tickets", "comandas", "entradas")])
    q, tramo = cuenta_rapida(s, fuera)["entradas"], factor(clase, semilla, largo)[1]
    toca = tramo is None or (q["cambio"] < 0 and q["desde"] <= tramo[1] and (q["hasta"] is None or q["hasta"] >= tramo[0]))
    visto = bool(q["hay"] and toca)
    return {"clase": clase, "semilla": semilla, "tramo": tramo, "se_describe": visto, "dias_vistos": q["dias"], "variacion": q["cambio"],
            "se_llama_cambio": bool(visto and cambio_de_comportamiento("entradas", q, True)[0])}


def main():
    modo, a, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    if a % 8:
        raise SystemExit("la primera semilla debe ser múltiplo de 8: son los negocios donde no pasa nada")
    # semillas distintas para cada clase
    tareas = [(c, a + 8 * (i + n * j)) for i in range(n) for j, c in enumerate(VERDAD)]
    todos = []
    with Pool(os.cpu_count()) as p:
        for r in p.imap_unordered(con_motor if modo == "motor" else con_cuenta, tareas):
            todos.append(r)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    if modo == "motor":
        print(json.dumps({c: cd.resumen([r for r in todos if r["clase"] == c]) for c in VERDAD}, ensure_ascii=False))
        return
    grupos = {f"cambio de {d} a {h} días": [r for r in todos if r["tramo"] and d <= r["tramo"][1] - r["tramo"][0] + 1 <= h]
              for d, h in ((7, 13), (14, 20), (21, 27), (28, 34), (35, 48))}
    grupos["rachas"] = [r for r in todos if r["clase"] == "rachas"]
    print(json.dumps({k: {"casos": len(v), **{q: sum(r[q] for r in v) for q in ("se_describe", "se_llama_cambio")}}
                      for k, v in grupos.items()}, ensure_ascii=False))


if __name__ == "__main__":
    main()
