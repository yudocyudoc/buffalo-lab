"""Comprueba caja y barra por separado contra lo que ocurre después, en caso-01 y en cafeterías que nadie ha visto.

    python -m buffalo.comprobar.caja_y_barra RUTA_SDSC [CUANTAS_NUEVAS]

El criterio está en `buffalo/criterios/01_caja_y_barra.json`. La verdad solo se usa aquí; la pieza recibe cuatro tablas de registros.
"""
import copy
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from ..piezas import caja_y_barra as cb

CORTE, LIMITE = "2027-07-04", 5


CAMBIO = {"tipo": "plantilla", "desde": "2027-07-05", "quitar": ["E03"], "agregar": [{"persona": "E03", "puesto": "caja", "inicio": 7, "fin": 13}]}
POLITICAS = {"igual que hoy": [], "una persona de barra a caja": [CAMBIO]}


def mundo(ruta, k, primera=500, politica="igual que hoy"):
    """Registros hasta el corte y espera real de los 28 días siguientes. k=0 es caso-01; k>0, otra semilla y otros ritmos."""
    sys.path.insert(0, str(ruta))
    from sdsc.registros import generar
    c = json.loads((Path(ruta) / "casos/caso-01.json").read_text(encoding="utf-8"))
    c = copy.deepcopy(c)
    c["fin"] = "2027-08-01"
    if k:
        r = np.random.default_rng(primera + k)
        c["semilla"] += primera - 400 + k
        fc, fb = r.uniform(.8, 1.3), r.uniform(.85, 1.15)
        if primera >= 800 and k % 2 == 0:                    # la mitad con caja lenta y barra rápida: ahí mover a alguien sí puede convenir
            fc, fb = r.uniform(1.4, 1.9), r.uniform(.55, .75)
        gente = c["turnos"] + ([t for x in c["cambios"] for t in x.get("agregar", [])] if primera >= 900 else [])          # también quien entró después
        for t in gente:
            t["ritmo"] = t.get("ritmo", 1) * (fc if t["puesto"] == "caja" else fb)
    for x in POLITICAS[politica]:
        x = copy.deepcopy(x)
        x["agregar"][0]["ritmo"] = next(t.get("ritmo", 1) for t in c["turnos"] if t["persona"] == "E01")    # al ritmo de la caja de ese negocio
        c["cambios"].append(x)
    T, R = generar(c)
    T = {a: pd.DataFrame(T[a]) for a in ("comandas", "pos", "sensor", "turnos")}
    T = {a: b[b.fecha <= CORTE] for a, b in T.items()}
    T["comandas"] = T["comandas"].replace({"hora_cierre": {"": None}})
    v = pd.DataFrame(R["visitas"])
    f = pd.to_datetime(v.dia)
    v = v[(v.dia > CORTE) & (f.dt.dayofweek < 6) & (v.llega >= 7 * 3600) & (v.llega < 13 * 3600) & (v.resultado == "compro")]
    a, b = (v.paga - v.llega) / 60, (v.entrega - v.paga) / 60
    t = a + b
    return T, {"caja": a.mean(), "barra": b.mean(), "total": t.mean(), "caja_9_de_10": a.quantile(.9), "barra_9_de_10": b.quantile(.9),
               "total_9_de_10": t.quantile(.9), "sobre_el_limite": (t > LIMITE).mean()}


def una(args):
    ruta, k, primera = args
    T, campo = mundo(ruta, k, primera)
    out = {"caso": "caso-01" if not k else f"nueva-{primera + k}"}
    try:
        m = cb.Modelo(T, "2027-05-10", CORTE)
    except ValueError as e:
        return {**out, "no_pudo": str(e)}
    out.update(cobros_usados=len(m.cobro), cobro_medio_s=round(float(m.cobro.mean()), 1), demanda=[round(float(v), 3) for v in m.demanda], ritmo_barra={q: round(v, 2) for q, (v, _) in m.ritmo_barra.items()}, preparacion=[round(float(m.escala_prep), 3), round(m.error_prep, 3)])
    for p in POLITICAS:
        campo = campo if p == "igual que hoy" else mundo(ruta, k, primera, p)[1]
        q = m.corre(p, limite=LIMITE)
        out[p] = {a: {"modelo": q[a], "campo": round(float(campo[a]), 3), "dentro": bool(q[a][0] <= campo[a] <= q[a][2])} for a in q if a in campo}
        if p != "igual que hoy":
            out["diferencia"], out["dice"] = q["diferencia"], cb.veredicto(q)
            real = out[p]["total"]["campo"] - out["igual que hoy"]["total"]["campo"]
            out["paso"] = "empeora" if real > 0 else "mejora"
    return out


def main():
    ruta, n = Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 6
    primera = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    with ProcessPoolExecutor(2) as ex:
        r = list(ex.map(una, [(ruta, k, primera) for k in range(n + 1)]))
    hoy, cambio = POLITICAS
    dentro = lambda x, p, e: p in x and x[p][e]["dentro"]
    bien = {p: [dentro(x, p, "caja") and dentro(x, p, "barra") for x in r] for p in POLITICAS}
    total = [dentro(x, cambio, "total") for x in r]
    acierta = [x.get("dice") == x.get("paso") is not None for x in r]
    al_reves = [x["caso"] for x in r if {x.get("dice"), x.get("paso")} == {"empeora", "mejora"}]
    ancho = lambda x: (x["modelo"][2] - x["modelo"][0]) / 2 / x["modelo"][1]
    medio = {p: {a: round(float(np.median([ancho(x[p][a]) for x in r if p in x])), 3) for a in ("caja", "barra")} for p in POLITICAS}
    pasa = {"hoy": bool(bien[hoy][0] and sum(bien[hoy][1:]) >= 10 / 12 * n), "con_el_cambio": bool(not al_reves and acierta[0] and sum(acierta[1:]) >= 9 / 12 * n and total[0] and sum(total[1:]) >= 10 / 12 * n),
            "ancho": max(medio[hoy].values()) <= .20}
    print(json.dumps({"pasa": pasa, "veredicto_del_cambio": {"acierta": f"{sum(acierta[1:])} de {n}", "al_reves": al_reves, "paso_de_verdad": {q: sum(x.get("paso") == q for x in r[1:]) for q in ("empeora", "mejora")}}, "total_dentro_con_el_cambio": f"{sum(total[1:])} de {n}", "dentro_por_separado": {p: {"caso-01": bool(v[0]), "nuevas": f"{sum(v[1:])} de {n}"} for p, v in bien.items()},
                      "medio_ancho_relativo": medio,
                      "error_del_centro": {p: {a: round(float(np.median([x[p][a]["modelo"][1] / x[p][a]["campo"] - 1 for x in r if p in x])), 3) for a in ("caja", "barra")} for p in POLITICAS}, "casos": r}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
