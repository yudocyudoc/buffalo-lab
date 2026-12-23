"""¿Buffalo distingue un cambio de las rachas de cada negocio?

Uso: python -m prototipos.inferencia.medir_cambios motor 31000 8      (8 negocios con cambio y 8 sin él)
     python -m prototipos.inferencia.medir_cambios cuenta 32000 200    (200 y 200, solo con la cuenta rápida)

Parte de un negocio de `casos_diarios` donde no pasa nada, con sus semanas sueltas malas, y le pone una fluctuación
propia: unos casi no se mueven y otros van por rachas intensas y largas. A la mitad le añade además un cambio real,
corto o largo, de golpe o gradual, que termina o que sigue. El tamaño de las rachas es un supuesto: cuánto fluctúa un
negocio de verdad no se sabe.
"""
import json
import os
import sys
from collections import Counter
from functools import partial
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from . import casos_diarios as cd  # noqa: E402
from .cuenta import MINIMO, P_AZAR, cambio_de_comportamiento, cuenta_rapida  # noqa: E402
from .diario import dias_atipicos  # noqa: E402
from .fluctuacion import fluctuar  # noqa: E402

DIAS = 182
VERDAD = {"cambio": {"tipo": "obra", "familias": {"demanda"}, "incidente": None},
          "nada cambia": {"tipo": "nada", "familias": set(), "incidente": None}}


def negocio(clase, semilla):
    """Cuánto se mueve el negocio, cuánto se parece una semana a la anterior y, si lo hay, el cambio."""
    rng = np.random.default_rng([semilla, 23])
    q = {"se_mueve": round(float(rng.uniform(0.01, 0.15)), 3), "parecido": round(float(rng.uniform(0, 0.95)), 2)}
    if clase == "cambio":
        dura = int(rng.integers(10, 91))
        sigue = bool(rng.random() < 0.5)
        q.update(baja=round(float(rng.uniform(0.15, 0.4)), 2), dura=dura, sigue=sigue,
                 transicion=int(rng.choice([1, 28])) if sigue and dura >= 42 else 1,
                 desde=DIAS - dura if sigue else int(rng.integers(28, DIAS - 14 - dura)))
    return q


def factor(clase, semilla):
    q = negocio(clase, semilla)
    m = np.repeat(np.exp(q["se_mueve"] * fluctuar(np.random.default_rng([semilla, 29]), 1, DIAS // 7, q["parecido"])[0]), 7)
    if clase == "cambio":
        t = np.arange(DIAS) - q["desde"]
        m *= 1 - q["baja"] * np.where((t >= 0) & (t < q["dura"]), np.minimum((t + 1) / q["transicion"], 1), 0)
    return m


def alterar(clase, semilla, s):
    m = factor(clase, semilla)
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
    r = cd.probar(semilla, alterar=partial(alterar, clase), verdad=VERDAD[clase])
    return {**r, "clase": clase, "negocio": negocio(clase, semilla)}


def con_cuenta(tarea):
    clase, semilla = tarea
    ventas, fuentes, _, _ = cd.sortear(semilla, alterar=partial(alterar, clase))
    s = {"tickets": ventas["tickets"], **fuentes["comandas"], "entradas": fuentes["sensor_entrada"]["entradas"], **fuentes["contexto"]}
    fuera = dias_atipicos([s[k] for k in ("tickets", "comandas", "entradas")])
    q, n = cuenta_rapida(s, fuera)["entradas"], negocio(clase, semilla)
    if not q["hay"]:
        dice = "no ve nada"
    else:
        si, motivo, historia = cambio_de_comportamiento("entradas", q, True)
        dice = "cambio" if si else "falta historia" if historia else "fluctuación o semana suelta"
    # reconocerlo exige que baje y que las fechas se crucen con el cambio real
    toca = clase != "cambio" or (q["cambio"] < 0 and q["desde"] < n["desde"] + n["dura"] and (q["hasta"] is None or q["hasta"] >= n["desde"]))
    if dice == "cambio" and not toca:
        dice = "cambio, pero otro"
    # lo que habría dicho la regla que se sustituye: semanas barajadas y 28 días o más
    lo, hi = q["entre"]
    antes = q["azar"] <= P_AZAR and abs(q["cambio"]) >= MINIMO and lo * hi > 0 and q["dias"] >= 28 and \
        q["sin_su_peor_semana"] * np.sign(q["cambio"]) >= MINIMO
    return {"clase": clase, "semilla": semilla, "negocio": n, "dice": dice, "con_28_dias": bool(antes and toca), "variacion": q["cambio"], "desde": q["desde"], "hasta": q["hasta"],
            "fluctuacion": q.get("fluctuacion")}


def tablas(todos):
    def cuenta(filas):
        filas = list(filas)
        return {**dict(Counter(r["dice"] for r in filas).most_common()), "con la regla de 28 días era cambio": sum(r["con_28_dias"] for r in filas)}
    n = "negocio"
    real, nada = ([r for r in todos if r["clase"] == c] for c in VERDAD)
    calma = {"tranquilo (se mueve menos de 5 %)": lambda q: q["se_mueve"] < 0.05, "intermedio (5 a 10 %)": lambda q: 0.05 <= q["se_mueve"] < 0.1,
             "agitado (más de 10 %)": lambda q: q["se_mueve"] >= 0.1}
    racha = {"rachas cortas (parecido < 0.5)": lambda q: q["parecido"] < 0.5, "rachas largas": lambda q: q["parecido"] >= 0.5}
    dura = {"menos de 28 días": lambda q: q["dura"] < 28, "28 días o más, de golpe": lambda q: q["dura"] >= 28 and q["transicion"] == 1,
            "gradual": lambda q: q["transicion"] > 1}
    return {"nada cambia": {"todos": cuenta(nada), **{k: cuenta(r for r in nada if f(r[n])) for k, f in {**calma, **racha}.items()}},
            "cambio": {"todos": cuenta(real), **{k: cuenta(r for r in real if f(r[n])) for k, f in {**calma, **racha, **dura}.items()}}}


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
    print(json.dumps({c: cd.resumen([r for r in todos if r["clase"] == c]) for c in VERDAD} if modo == "motor" else tablas(todos),
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
