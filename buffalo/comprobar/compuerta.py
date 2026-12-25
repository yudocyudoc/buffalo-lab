"""Pasa por la compuerta lo que la pieza de contratación ya había decidido en 40 negocios de SDSC.

    python -m buffalo.comprobar.compuerta RESULTADOS.jsonl

No vuelve a correr nada: solo cuenta qué habría dejado pasar y cuánto dinero cambia. Son casos ya conocidos; no es un examen.
"""
import json
import sys

import numpy as np

from .. import compuerta
from ..contexto import pregunta
from ..respuesta import Respuesta


def main():
    filas = [json.loads(x) for x in open(sys.argv[1], encoding="utf-8")]
    antes, despues, regla, paso, falto = [], [], [], [], 0
    for f in filas:
        b, v = f["buffalo"], {int(k): q["pesos"] for k, q in f["verdad"].items()}
        nombre = lambda i: json.dumps(f["opciones"][i], ensure_ascii=False)
        i = b["opcion"] or 0
        evaluo = {nombre(k): {} for k in range(1, len(f["opciones"]))}
        r = Respuesta("contratar", True, b["conclusion"], [], {}, evaluo=evaluo, propone=[nombre(i)] if i else [],
                      falta=[pregunta(q["de"], q["por_que"], True, list(evaluo), "medir") for q in b["depende_de"]])
        pasa = bool(i) and compuerta.dictamen(nombre(i), [r])["se_ejecuta"]
        falto += pasa and bool(b["depende_de"])
        antes.append(v.get(i, np.nan))
        despues.append(v.get(i, np.nan) if pasa else 0.0)
        j = f["regla"]["opcion"] or 0
        regla.append(v.get(j, np.nan))
        if i:
            paso.append((f["semilla"], bool(pasa), round(v.get(i, np.nan))))
    print(json.dumps({"negocios": len(filas), "proponia_cambiar": len(paso), "deja_pasar": sum(p for _, p, _ in paso), "ejecutadas_con_dato_critico_faltante": int(falto),
                      "pesos_por_negocio": {"sin_compuerta": round(float(np.nanmean(antes))), "con_compuerta": round(float(np.nanmean(despues))), "regla_sencilla": round(float(np.nanmean(regla)))},
                      "sin_verdad": int(np.isnan(antes).sum()), "detalle": paso}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
