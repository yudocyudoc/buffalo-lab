"""Responde una carpeta de casos, uno por archivo JSON, con el mismo motor y sin ajustes entre casos.

Uso: python -m prototipos.inferencia.responder carpeta_de_casos --salida respuestas.json
"""
import argparse
import hashlib
import json
import os
from multiprocessing import Pool
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


def preparar(datos):
    """Quita los observables que el motor no conoce y dice cuáles eran."""
    from .piezas import OBSERVABLES
    obs = datos.get("observables", {})
    return ({**datos, "observables": {k: v for k, v in obs.items() if k in OBSERVABLES}},
            sorted(k for k in obs if k not in OBSERVABLES))


def resumir(caso, r, ignorados=()):
    def estado(q):
        if q["estado"] == "inferida":
            return "afirmada" if q["resiste_mecanismo_ausente"] and not r["sospecha"] else "condicionada"
        return {"abierta": "posible", "no exigida": "no_exigida", "no evaluable": "no_evaluable",
                "sin conclusión": "sin_conclusion"}[q["estado"]]
    d = r["que_los_distingue"]
    return {"caso": caso, "huella_biblioteca": r["ronda"]["huella_biblioteca"], "veredicto": r["veredicto"], "preguntas_antes_de_concluir": [q["pregunta"] for q in r["preguntas"]],
            "supuestos_que_no_cambian_nada": r["supuestos_sin_efecto"],
            "el_problema_esta_en": None if r["compatibles"] else
            "un mecanismo ausente" if r["pista"] and r["pista"]["basta_un_solo_tramo"] else
            "un mecanismo ausente o los supuestos de base",
            "minimas": [m["piezas"] for m in r["minimas"]], "compatibles": r["compatibles"],
            "piezas": {p: estado(q) for p, q in r["procedencia"].items()},
            "falta_mecanismo": "si" if r["veredicto"] == "biblioteca_insuficiente" else
            "sospecha" if r["sospecha"] else "no_detectado",
            "alternativas_con_causa_desconocida": [
                {"piezas": q["consecuencia"], "algo_cambio_en": q["causa_desconocida"]["actua_sobre"],
                 "multiplicador": q["causa_desconocida"]["multiplicador"], "dias": q["causa_desconocida"]["dias"]}
                for q in r["alternativas_con_causa_desconocida"]],
            "pista": r["pista"], "dato_siguiente": f"{d[0]['accion']}: {d[0]['observable']}" if d else None,
            "fuente_recomendada": r["fuente_recomendada"], "propuesta_nueva": None, "observables_no_usados": list(ignorados)}


def _uno(ruta):
    from .inferencia import inferir
    caso = Path(ruta).stem
    try:
        datos = json.loads(Path(ruta).read_text(encoding="utf-8"))
        caso = datos.get("caso", caso)
        datos, ignorados = preparar(datos)
        r = inferir(datos)
        return resumir(caso, r, ignorados), r
    except (ValueError, KeyError, TypeError) as e:
        return {"caso": caso, "error": str(e)}, None


def main():
    a = argparse.ArgumentParser(prog="prototipos.inferencia.responder")
    a.add_argument("carpeta")
    a.add_argument("--salida", default="respuestas.json")
    a.add_argument("--procesos", type=int, default=4)
    o = a.parse_args()
    rutas = sorted(str(p) for p in Path(o.carpeta).glob("*.json"))
    with Pool(o.procesos) as p:
        pares = p.map(_uno, rutas, chunksize=1)
    salida = Path(o.salida)
    salida.write_text(json.dumps([x for x, _ in pares], ensure_ascii=False, indent=1), encoding="utf-8")
    detalle = salida.with_name(salida.stem + "-detalle.json")
    detalle.write_text(json.dumps({x["caso"]: r for x, r in pares}, ensure_ascii=False, indent=1), encoding="utf-8")
    for x, _ in pares:
        print(x["caso"], "ERROR " + x["error"] if "error" in x else
              f"{x['veredicto']} | falta: {x['falta_mecanismo']} | {x['minimas'][:4]}")
    print("sha256", hashlib.sha256(salida.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
