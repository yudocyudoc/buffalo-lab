"""Sesión 17b · Análisis de E4 de solo lectura: criterios (a)–(e), comprobación complementaria y diagnóstico.

No registra nada en el expediente. Ejecuta con PySD los artefactos registrados de mod-maq@6 y mod-per@6 (los .mdl
cuyo hash coincide con el registro) sustituyendo la serie de Aceptados por la de E4. Parámetros: exactamente los de los
escenarios de predicción de plan-e2@1 (capacidad 3, holgura 1 y 2, incrementos del menú). Tolerancia 0, como en R04.
"""
import csv
import hashlib
import io
import json
import warnings
from pathlib import Path

import pandas as pd
import pysd

CASO = Path(__file__).resolve().parents[1]
EXP = CASO / "expediente"
PLAN = json.loads((EXP / "artefactos" / "34919a2f56b63cfb12feb944227c93adaea53a37b9ecf07d663bbd72bb5988b8").read_bytes())
MODELOS = {"mod-maq@6": "e22f54849c2b4fda63d0530a3933bced5edd677074634b5beb2c0b71c0a0b68b",
           "mod-per@6": "61d2647c39d58386b79c78386438b0c81ac7eb7c374b803aaa182ef76c9f9a8c"}


def leer_e4():
    filas = list(csv.DictReader(io.StringIO((CASO / "entregas" / "E4_experimento.csv").read_text("utf-8"))))
    s = {}
    for f in filas:
        d = s.setdefault(f["brazo"], {"aceptados": [], "entregados": [], "pendientes_fin": []})
        d["aceptados"].append(int(f["pedidos_aceptados"])); d["entregados"].append(int(f["entregados"]))
        d["pendientes_fin"].append(int(f["pendientes_fin"]))
    return s


def correr(modelo_py, parametros, aceptados):
    params = dict(parametros)
    params["Aceptados"] = pd.Series(aceptados + [0], index=range(61), dtype=float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        out = modelo_py.run(params=params, return_timestamps=list(range(61)))
    brazo = lambda b: {"entregados": [float(x) for x in out[f"Entregados {b}"].iloc[:60]],
                       "pendientes_fin": [float(x) for x in out[f"Pendientes {b}"].iloc[1:61]]}
    return brazo("ref"), brazo("int")


def desviacion(sim, obs):
    return max(max(abs(a - b) for a, b in zip(sim[k], obs[k])) for k in ("entregados", "pendientes_fin"))


def main():
    e4 = leer_e4()
    res = json.loads((CASO / "entregas" / "E4_resultado.json").read_bytes())
    salida = {"resultado_e4": res}

    # Criterios (a)–(e) de exp-01@3, aplicados literalmente.
    d, pf_ref = res["delta_observado"], res["referencia"]["pendientes_final"]
    if d == 0 and pf_ref == 0:
        criterio = "a"
    elif d == 0:
        criterio = "b"
    elif 50 <= d <= 51 or 76 <= d <= 89:
        criterio = "c"
    elif 52 <= d <= 75:
        criterio = "d"
    else:
        criterio = "e"
    salida["criterio"] = {"aplicable": criterio, "delta": d, "pendientes_final_ref": pf_ref}

    # Perfil de la jornada 6 frente a E1 (condición 2).
    e1 = {}
    for f in csv.DictReader(io.StringIO((CASO / "entregas" / "E1_pos.csv").read_text("utf-8"))):
        e1.setdefault(int(f["jornada"]), []).append(int(f["pedidos_aceptados"]))
    salida["perfiles"] = {"E1_totales": {j: sum(v) for j, v in sorted(e1.items())}, "E4_total": sum(e4["referencia"]["aceptados"]),
                          "E4_igual_a_alguna_jornada_E1": [j for j, v in e1.items() if v == e4["referencia"]["aceptados"]]}

    # Comprobación complementaria y diagnóstico con los modelos registrados.
    filas = []
    for ref, sha in MODELOS.items():
        mdl = CASO / "modelos" / ("maq.mdl" if "maq" in ref else "per.mdl")
        assert hashlib.sha256(mdl.read_bytes()).hexdigest() == sha
        modelo_py = pysd.read_vensim(str(mdl))
        vistos = set()
        for esc in PLAN["escenarios"]:
            if esc["modelo_ref"] != ref or esc["tipo"] != "prediccion" or esc["intervencion"] != "PER":
                continue
            clave = json.dumps(esc["parametros"], sort_keys=True)
            if clave in vistos:
                continue
            vistos.add(clave)
            sref, sint = correr(modelo_py, esc["parametros"], e4["referencia"]["aceptados"])
            filas.append({"modelo": ref, "hipotesis": esc["hipotesis_ref"], "parametros": esc["parametros"],
                          "desviacion_referencia": desviacion(sref, e4["referencia"]),
                          "desviacion_intervencion": desviacion(sint, e4["intervencion"]),
                          "delta_simulado_con_perfil_E4": sum(sint["entregados"]) - sum(sref["entregados"])})
    salida["simulaciones_perfil_E4"] = filas
    # Identificación de c con el brazo de referencia de E4 (fuera de la muestra): disponibles = pendientes previos + aceptados.
    disp = [p + a for p, a in zip([0] + e4["referencia"]["pendientes_fin"][:-1], e4["referencia"]["aceptados"])]
    salida["identificacion_c"] = {"entregados_unicos": sorted(set(e4["referencia"]["entregados"])),
                                  "minutos_con_disponibles_mayor_que_3": sum(1 for x in disp if x > 3),
                                  "minimo_disponible": min(disp)}
    (CASO / "sesiones" / "sesion_17b_resultado.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k != "resultado_e4"}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
