"""Evalúa la inferencia con casos propios (casos.py) y compara con la respuesta guardada.

Uso: python -m prototipos.inferencia.evaluar --desde 1000 --casos 48 --procesos 4 --salida evaluacion.json
Uno de cada tres casos lleva un mecanismo ajeno a la biblioteca.
"""
import argparse
import json
import os
from collections import Counter
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


def caso(args):
    from .casos import sortear
    from .inferencia import _nombre, huella_biblioteca, inferir
    i, semilla, intensa = args
    datos, verdad, completas = sortear(semilla, ajeno=i % 3 == 2)
    r = inferir(datos)
    v = set(verdad["piezas"])
    conjuntos = {tuple(sorted(c)) for c in r["compatibles"]}
    fila = {**{k: verdad[k] for k in ("semilla", "piezas", "ajeno")}, "observables": list(datos["observables"]),
            "veredicto": r["veredicto"], "sospecha": bool(r["sospecha"]), "minimas": [m["piezas"] for m in r["minimas"]],
            "compatibles": len(conjuntos), "probadas": r["ronda"]["estructuras_probadas"],
            "verdad_dentro": tuple(sorted(v)) in conjuntos,
            "inferidas_falsas": [p for p, q in r["procedencia"].items() if q["estado"] == "inferida" and p not in v],
            "inferidas": [p for p, q in r["procedencia"].items() if q["estado"] == "inferida"],
            "segundos": r["ronda"]["segundos"], "huella": huella_biblioteca()}
    medir = [q for q in r["que_los_distingue"] if q["accion"] == "medir el mismo periodo"]
    fila["hay_dato_que_separa"] = bool(r["que_los_distingue"])
    if medir and not verdad["ajeno"]:  # se consigue el dato recomendado y se vuelve a inferir
        import numpy as np
        k = medir[0]["observable"]
        y = completas[k]
        ruido = np.random.default_rng(semilla + 10 ** 6).standard_normal(len(y))
        datos["observables"][k] = {"valores": (y * (1 + 0.05 * ruido)).tolist(), "error_relativo": 0.05}
        r2 = inferir(datos, con_distinguir=False)
        siguen = {_nombre(c) for c in r2["compatibles"]}
        fila["ronda_2"] = {"dato": k, "minimas_antes": len(r["minimas"]), "minimas_despues": len(r2["minimas"]),
                           "compatibles_despues": len(r2["compatibles"]), "veredicto": r2["veredicto"],
                           "verdad_dentro": tuple(sorted(v)) in {tuple(sorted(c)) for c in r2["compatibles"]},
                           "pares_prometidos": len(medir[0]["separa"]),
                           "pares_separados": sum(not (a in siguen and b in siguen) for a, b in medir[0]["separa"])}
    if intensa and not verdad["ajeno"]:  # ¿cambia el conjunto con una búsqueda mucho mayor?
        g = inferir(datos if "ronda_2" not in fila else sortear(semilla)[0], gens=250, pob=72, semilla=99,
                    con_distinguir=False)
        c2 = {tuple(sorted(c)) for c in g["compatibles"]}
        fila["busqueda_intensa"] = {"solo_normal": len(conjuntos - c2), "solo_intensa": len(c2 - conjuntos),
                                    "ambas": len(c2 & conjuntos), "mismo_veredicto": g["veredicto"] == r["veredicto"]}
    return fila


def resumen(filas):
    dentro = [f for f in filas if not f["ajeno"]]
    fuera = [f for f in filas if f["ajeno"]]
    r2 = [f["ronda_2"] for f in filas if "ronda_2" in f]
    bi = [f["busqueda_intensa"] for f in filas if "busqueda_intensa" in f]
    return {
        "casos_con_piezas_de_la_biblioteca": len(dentro),
        "verdad_entre_las_compatibles": sum(f["verdad_dentro"] for f in dentro),
        "avisos_falsos_de_insuficiencia": sum(f["veredicto"] == "biblioteca_insuficiente" for f in dentro),
        "casos_con_alguna_pieza_inferida_que_no_estaba": sum(bool(f["inferidas_falsas"]) for f in dentro),
        "piezas_inferidas": sum(len(f["inferidas"]) for f in dentro),
        "piezas_inferidas_que_no_estaban": sum(len(f["inferidas_falsas"]) for f in dentro),
        "veredictos": dict(Counter(f["veredicto"] for f in dentro)),
        "casos_con_mecanismo_ajeno": len(fuera),
        "insuficiencia_detectada": sum(f["veredicto"] == "biblioteca_insuficiente" for f in fuera),
        "insuficiencia_o_sospecha": sum(f["veredicto"] == "biblioteca_insuficiente" or f["sospecha"] for f in fuera),
        "sospecha_con_biblioteca_suficiente": sum(f["sospecha"] for f in dentro),
        "ajenos_no_detectados": [[f["semilla"], f["ajeno"], f["veredicto"], f["observables"]] for f in fuera
                                 if f["veredicto"] != "biblioteca_insuficiente"],
        "ronda_2": {"casos": len(r2), "verdad_dentro": sum(x["verdad_dentro"] for x in r2),
                    "pares_prometidos": sum(x["pares_prometidos"] for x in r2),
                    "pares_separados": sum(x["pares_separados"] for x in r2),
                    "minimas_antes": sum(x["minimas_antes"] for x in r2),
                    "minimas_despues": sum(x["minimas_despues"] for x in r2)},
        "busqueda_intensa": {"casos": len(bi), "mismo_veredicto": sum(x["mismo_veredicto"] for x in bi),
                             **{k: sum(x[k] for x in bi) for k in ("ambas", "solo_normal", "solo_intensa")}},
        "segundos_por_inferencia": round(sum(f["segundos"] for f in filas) / len(filas), 1),
        "huella": filas[0]["huella"],
    }


def main():
    a = argparse.ArgumentParser(prog="prototipos.inferencia.evaluar")
    a.add_argument("--desde", type=int, default=1000)
    a.add_argument("--casos", type=int, default=48)
    a.add_argument("--procesos", type=int, default=4)
    a.add_argument("--intensas", type=int, default=0, help="cuántos casos repetir con una búsqueda mayor")
    a.add_argument("--salida")
    o = a.parse_args()
    dentro = [i for i in range(o.casos) if i % 3 != 2][: o.intensas]
    with Pool(o.procesos) as p:
        filas = []
        for f in p.imap_unordered(caso, [(i, o.desde + i, i in dentro) for i in range(o.casos)]):
            filas.append(f)
            print(json.dumps(f, ensure_ascii=False), flush=True)
    filas.sort(key=lambda f: f["semilla"])
    r = {"resumen": resumen(filas), "casos": filas}
    if o.salida:
        with open(o.salida, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    print(json.dumps(r["resumen"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
