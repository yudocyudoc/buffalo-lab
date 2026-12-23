"""Un turno de investigación: con lo que hay, qué explicaciones caben, qué pedir y si se puede concluir.

Uso: python -m prototipos.inferencia.turno caso.json --salida turno.json
El caso puede traer solo series diarias: {"caso": "x", "diarias": {"tickets": [...], "importe": [...]}},
más los observables, entradas y supuestos confirmados que se hayan ido consiguiendo, y
"evidencia": {"presupuesto": 6, "pedidas": ["entrevista"]}.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from .inferencia import _nombre, inferir

CATALOGO = json.loads((Path(__file__).parent / "catalogo_ensayo_02.json").read_text(encoding="utf-8"))


def semanal(serie, bloque=7):
    y = np.array([np.nan if v is None else v for v in serie], float)
    y = y[: len(y) - len(y) % bloque].reshape(-1, bloque)
    vacios = np.isnan(y).sum(1) > bloque // 2
    out = np.full(len(y), np.nan)
    out[~vacios] = np.nanmean(y[~vacios], axis=1)
    return [None if np.isnan(v) else float(v) for v in out]


def ticket_medio(tickets, importe):
    """¿Cambió lo que se paga por ticket? Busca un solo escalón, que dejaría un cambio de precio."""
    t, i = (np.array([np.nan if v is None else v for v in semanal(s)], float) for s in (tickets, importe))
    m = i / t
    ok = np.isfinite(m)
    if ok.sum() < 8:
        return None
    x = np.log(m[ok])
    ruido = max(1.4826 * np.median(np.abs(np.diff(x) - np.median(np.diff(x)))) / np.sqrt(2), 1e-4)
    k, d = max(((k, x[k:].mean() - x[:k].mean()) for k in range(3, len(x) - 2)),
               key=lambda q: abs(q[1]) * np.sqrt(q[0] * (len(x) - q[0]) / len(x)))
    z = abs(d) / ruido * np.sqrt(k * (len(x) - k) / len(x))
    return {"cambio": round(float(np.exp(d) - 1), 4), "semana": int(np.flatnonzero(ok)[k]), "claro": bool(z > 4 and abs(d) > 0.015)}


def preparar_diarias(caso):
    d = {**caso, "bloque": 7, "observables": dict(caso.get("observables", {})), "entradas": dict(caso.get("entradas", {}))}
    diarias = caso.get("diarias", {})
    if "tickets" in diarias:
        d["dias"] = len(diarias["tickets"]) // 7 * 7
        d["observables"].setdefault("ventas_registradas", {"valores": semanal(diarias["tickets"]), "conteo": True,
                                                           "unidad": "tickets"})
    d["medio"] = ticket_medio(diarias["tickets"], diarias["importe"]) if {"tickets", "importe"} <= set(diarias) else None
    d.setdefault("fuentes", CATALOGO)
    return d


def faltan_entradas(d, r):
    """Lo que el dueño sabe y ningún dato dice. Solo si hay algo que explicar."""
    if r["veredicto"] == "nucleo_basta":
        return []
    sabidas, q = set(d["entradas"]) | set(d.get("supuestos_confirmados", ())), []
    medio = d["medio"]
    if "precio" not in sabidas and (medio is None or medio["claro"]):
        q.append("¿Cambiaste precios en este periodo? ¿Cuándo y cuánto?")
    if "personal_programado" not in sabidas:
        q.append("¿Cambió cuánta gente trabaja por turno? ¿Cuándo y por qué?")
    return q


def turno(caso, **k):
    d = preparar_diarias(caso)
    r = inferir(d, **k)
    ev = {"presupuesto": 6, "pedidas": [], **caso.get("evidencia", {})}
    preguntas = [q["pregunta"] for q in r["preguntas"]] + faltan_entradas(d, r)
    # sin nada que explicar no se gasta: solo se pregunta lo que es gratis
    posibles = [] if r["veredicto"] == "nucleo_basta" else [o for o in r["fuente_recomendada"]["orden"]
                if o["fuente"] not in ev["pedidas"] and 0 < o["costo"] <= ev["presupuesto"]]
    alt = [_nombre(tuple(a["consecuencia"])) + (" con " if a["consecuencia"] else "") for a in r["alternativas_con_causa_desconocida"]]
    explicaciones = [{"piezas": m["piezas"], "cuando": {n: [round(v["min"]), round(v["max"])] for n, v in m["parametros"].items()
                                                       if n in ("ent_fecha", "reg_inicio")},
                      "avisos": m["avisos"]} for m in r["minimas"]]
    if r["veredicto"] == "nucleo_basta":
        estado = "sin señal: estos datos no exigen ninguna explicación"
    elif r["veredicto"] == "una_combinacion" and not alt and not preguntas and not r["sospecha"]:
        estado = "puedo concluir, dentro de lo explorado"
    elif posibles or (preguntas and "entrevista" not in ev["pedidas"]):
        estado = "no puedo concluir todavía"
    else:
        estado = "no puedo concluir y ninguna fuente disponible lo resolvería: suspender"
    return {"caso": caso.get("caso"), "estado": estado, "veredicto": r["veredicto"], "falta_un_mecanismo":
            "si" if r["veredicto"] == "biblioteca_insuficiente" else "sospecha" if r["sospecha"] else "no_detectado",
            "explicaciones": explicaciones,
            "con_causa_desconocida": [{"consecuencia": a["consecuencia"], **{c: a["causa_desconocida"][c] for c in (
                "actua_sobre", "multiplicador", "dias")}} for a in r["alternativas_con_causa_desconocida"]],
            "ticket_medio": d["medio"], "primero": "preguntar al encargado, que es gratis"
            if preguntas and "entrevista" not in ev["pedidas"] else None, "preguntas_al_encargado": preguntas,
            "pedir": posibles[0] if posibles and not estado.startswith("puedo") else None, "otras_fuentes": posibles[1:4],
            "supuestos_sin_efecto": r["supuestos_sin_efecto"], "presupuesto": ev["presupuesto"],
            "huella_biblioteca": r["ronda"]["huella_biblioteca"]}, r


def main():
    a = argparse.ArgumentParser(prog="prototipos.inferencia.turno")
    a.add_argument("caso")
    a.add_argument("--salida")
    o = a.parse_args()
    t, r = turno(json.loads(Path(o.caso).read_text(encoding="utf-8")))
    texto = json.dumps(t, ensure_ascii=False, indent=1)
    if o.salida:
        Path(o.salida).write_text(texto, encoding="utf-8")
        Path(o.salida).with_suffix(".detalle.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
