"""Corre las doce investigaciones (cuatro mundos por tres propósitos) y las compara con lo esperado.

    python -m prototipos.nivel0.doce prototipos/nivel0/resultados/doce/otra-corrida

Escribe .json (completo) y .md (para leer). Si el .json ya existe no se vuelve a correr: solo se escribe el .md a partir de él. A quien dirige solo se le entrega el encargo.
"""
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import subprocess
import sys

from ..correr import legible
from ..dirigir import dirigir
from .calificar import calificar, gasto
from .simulador import MUNDOS, Simulador

AQUI = Path(__file__).parent
LEER = lambda nombre: json.loads((AQUI / nombre).read_text(encoding="utf-8"))


def investigar(mundo, proposito):
    encargo = LEER("encargo.json")
    simulador = Simulador(mundo, encargo)
    recibe = {k: v for k, v in encargo.items() if not k.startswith("_") and k != "propositos"} | encargo["propositos"][proposito]
    try:
        acta = dirigir(recibe, simulador.pedir)
        notas = {n: {"pasa": bool(p), "obtuvo": v} for n, (p, v) in calificar(acta, simulador.pedidas, simulador.verdad(), LEER("esperado.json")[mundo][proposito], encargo).items()}
    except Exception as error:                          # que se rompa también es un resultado
        acta, notas = None, {"termina": {"pasa": False, "obtuvo": f"{type(error).__name__}: {error}"}}
    return {"mundo": mundo, "proposito": proposito, "gasto": legible(gasto(simulador.pedidas, encargo)), "pedidas": simulador.pedidas,
            "verdad": legible(simulador.verdad()), "notas": legible(notas), "acta": acta}


def _celda(x):
    return str(x).replace("|", "/").replace("\n", " ")


def _orden(orden):
    (que, cual), = orden.items()
    return "**cerrar**" if que == "cerrar" else f"{que} {cual} min" if que == "esperar" else f"**{que}** «{cual}»"


def _efectos(c):
    if isinstance(c, str):
        return c
    r = lambda v: str(v[0]) if v[0] == v[1] else f"{'?' if v[0] is None else v[0]} a {'?' if v[1] is None else v[1]}"
    partes = [f"nivel {r(c['nivel'])}"]
    if "balance" in c:
        partes.append(f"balance {r(c['balance'])} por minuto")
    if "solucion_despues" in c:
        partes.append("después: " + "; ".join(f"si {d['si']}, {d['solucion']}" for d in c["solucion_despues"]))
    elif "solucion_hoy" in c:
        partes.append(f"para lograr el objetivo, {c['solucion_hoy']}")
    return ". ".join(partes)


def escribir(corridas, version, titulo="Doce investigaciones: cuatro mundos por tres propósitos", nota="«Pasa» compara con `esperado.json`, escrito antes que quien dirige."):
    lineas = [f"# {titulo}", "", f"Versión: {version}. Buffalo recibe solo el encargo y lo que pide. {nota}", "",
              "| Mundo | Propósito | Midió | Aplicó | Gastó | Cerró por | Pasa |", "|---|---|---|---|---|---|---|"]
    for c in corridas:
        hizo = lambda que: ", ".join(o[que] for o in c["pedidas"] if que in o) or "nada"
        cierre = "; ".join(f"{p}: {', '.join(x['razones'])}" for p, x in c["acta"]["cierre"].items() if x) if c["acta"] else "no terminó"
        lineas.append(f"| {c['mundo']} | {c['proposito']} | {hizo('medir')} | {hizo('aplicar')} | ${c['gasto']} | {cierre} | {sum(n['pasa'] for n in c['notas'].values())} de {len(c['notas'])} |")
    for c in corridas:
        lineas += ["", f"## {c['mundo'].capitalize()}, {c['proposito']}", ""]
        if malas := {n: x["obtuvo"] for n, x in c["notas"].items() if not x["pasa"]}:
            lineas += ["No coincide con lo esperado:", ""] + [f"- {n}: {json.dumps(v, ensure_ascii=False)}" for n, v in malas.items()] + [""]
        if not c["acta"]:
            continue
        lineas += ["| Min | Orden | Qué pregunta | Qué cambiaría la conclusión | Costo | Consecuencias | Respuesta |", "|---|---|---|---|---|---|---|"]
        for t in c["acta"]["turnos"]:
            cambia = "<br>".join(f"Si {x['si']}: {x['entonces']}" for x in t["cambiaria"])
            aviso = f"**ADVIERTE.** {t['advertencia']}. " if t["advertencia"] else ""
            respuesta = "" if t["respuesta"] is None else f"marca {t['respuesta'][1]}" if isinstance(t["respuesta"], list) else t["respuesta"]
            lineas.append("| " + " | ".join(map(_celda, (t["minuto"], _orden(t["orden"]), t["pregunta"], cambia, f"${t['costo']['dinero']}, {t['costo']['minutos']} min", aviso + _efectos(t["consecuencias"]), respuesta))) + " |")
        lineas += ["", "Qué queda en pie: " + "; o bien, ".join(c["acta"]["en_palabras"]) + ".", ""]
        for p, x in c["acta"]["cierre"].items():
            if x:
                sin = "".join(f" Sin hacer: {_orden(s['orden'])} (${s['costo']['dinero']}), porque {s['por']}." for s in x["sin_hacer"])
                lineas.append(f"- {p.capitalize()}: {', '.join(x['razones'])}.{sin}")
        lineas.append(f"- Al cerrar, de verdad: {', '.join(f'{q} {v}' for q, v in c['verdad'].items())}.")
    return "\n".join(lineas) + "\n"


def correr_todas():
    git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True, cwd=AQUI).stdout.strip()
    version = git("rev-parse", "--short", "HEAD") + (" con cambios sin guardar" if git("status", "--porcelain", "--", str(AQUI.parent)) else "")
    with ProcessPoolExecutor() as varios:
        return {"version": version, "corridas": list(varios.map(investigar, *zip(*((m, p) for m in MUNDOS for p in LEER("encargo.json")["propositos"]))))}


def principal(destino):
    destino = Path(destino)
    completo = destino.with_suffix(".json")
    if not completo.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        completo.write_text(json.dumps(correr_todas(), ensure_ascii=False, indent=1), encoding="utf-8")
    texto = escribir(**json.loads(completo.read_text(encoding="utf-8")))
    destino.with_suffix(".md").write_text(texto, encoding="utf-8")
    print(texto[:texto.index("\n## ")])


if __name__ == "__main__":
    principal(*sys.argv[1:2])
