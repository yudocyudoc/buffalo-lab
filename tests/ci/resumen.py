"""PR 6 de T0/T1 · resumen de una ejecución de Actions (batería repartida en trabajos).

Uso: python tests/ci/resumen.py <dir_artefactos> <sha> --salida resumen.json [--markdown resumen.md]

Falla si la unión de los casos ejecutados por los trabajos de la batería no es exactamente la lista de
identificadores recogida por el validador, si hay algún skip, fallo o error, o si falta algún trabajo.
"""
import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path


def id_de_coleccion(nodo: str) -> str:
    partes = nodo.split("::")
    return ".".join([partes[0][:-3].replace("/", "."), *partes[1:]])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("artefactos", type=Path)
    ap.add_argument("sha")
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--markdown", type=Path)
    a = ap.parse_args(argv)
    problemas = []
    ident = sorted(a.artefactos.glob(f"validador-{a.sha}/identificadores.txt"))
    if not ident:
        problemas.append("falta la lista de identificadores del validador")
        recogidos = set()
    else:
        recogidos = {id_de_coleccion(l.strip()) for l in ident[0].read_text(encoding="utf-8").splitlines() if "::" in l}
    trabajos, ejecutados = {}, set()
    for junit in sorted(a.artefactos.glob(f"bateria-*-{a.sha}/junit.xml")):
        nombre = junit.parent.name[len("bateria-"):-len(a.sha) - 1]
        raiz = ET.parse(junit).getroot()
        cuenta = {"casos": 0, "fallos": 0, "errores": 0, "skips": 0}
        segundos = 0.0
        for suite in raiz.iter("testsuite"):
            segundos += float(suite.get("time", 0))
        for caso in raiz.iter("testcase"):
            base = re.split(r"[ \[(]", caso.get("name"), maxsplit=1)[0]
            ejecutados.add(f"{caso.get('classname')}.{base}")
            cuenta["casos"] += 1
            cuenta["fallos"] += len(caso.findall("failure"))
            cuenta["errores"] += len(caso.findall("error"))
            cuenta["skips"] += len(caso.findall("skipped"))
        trabajos[nombre] = {**cuenta, "segundos_pytest": round(segundos, 1)}
        for k in ("fallos", "errores", "skips"):
            if cuenta[k]:
                problemas.append(f"{nombre}: {cuenta[k]} {k}")
    if recogidos and ejecutados != recogidos:
        problemas.append(f"unión de trabajos ≠ identificadores: faltan {sorted(recogidos - ejecutados)[:20]}, "
                         f"sobran {sorted(ejecutados - recogidos)[:20]}")
    resumen = {"formato": "buffalo-lab/resumen-ci 1", "sha": a.sha, "identificadores": len(recogidos),
               "ejecutados": len(ejecutados), "trabajos": trabajos, "problemas": problemas, "ok": not problemas}
    for p in sorted(a.artefactos.glob(f"*-{a.sha}/procedencia.json")):
        resumen.setdefault("procedencias", {})[p.parent.name] = json.loads(p.read_text(encoding="utf-8"))
    a.salida.write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.markdown:
        lineas = [f"## Batería en `{a.sha[:12]}`", "",
                  f"Identificadores recogidos: {len(recogidos)}; ejecutados: {len(ejecutados)}", "",
                  "| Trabajo | Casos | Fallos | Errores | Skips | Segundos |", "|---|---|---|---|---|---|"]
        lineas += [f"| {n} | {t['casos']} | {t['fallos']} | {t['errores']} | {t['skips']} | {t['segundos_pytest']} |"
                   for n, t in sorted(trabajos.items())]
        lineas += ["", "**Problemas:**" if problemas else "Sin problemas."] + [f"- {p}" for p in problemas]
        a.markdown.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(json.dumps({k: resumen[k] for k in ("identificadores", "ejecutados", "problemas", "ok")}, ensure_ascii=False))
    return 0 if not problemas else 1


if __name__ == "__main__":
    sys.exit(main())
