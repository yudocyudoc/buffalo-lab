"""PR 5.1 de T0/T1 · comparación de detección y tiempos entre dos pasadas de mutaciones (P3, sección 5).

Uso: python tests/mutaciones/comparar.py frio.json reutilizacion.json [--markdown informe.md]

Por mutante compara la clasificación, la identidad de las pruebas que fallan y su motivo normalizado.
Cualquier diferencia hace terminar con código 1: la reutilización no es equivalente para ese mutante.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def cargar(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8"))


def clave(r: dict) -> tuple:
    return r["manifiesto"], r["nombre"]


def comparar(a: dict, b: dict) -> tuple[list, list]:
    ma, mb = {clave(r): r for r in a["mutaciones"]}, {clave(r): r for r in b["mutaciones"]}
    diferencias, filas = [], []
    for k in sorted(set(ma) | set(mb)):
        ra, rb = ma.get(k), mb.get(k)
        if ra is None or rb is None:
            diferencias.append((k, "solo en una pasada"))
            continue
        motivos = []
        if ra["clasificacion"] != rb["clasificacion"]:
            motivos.append(f"clasificación {ra['clasificacion']} ≠ {rb['clasificacion']}")
        fa = {(f["prueba"], f["motivo"]) for f in ra["fallos"]}
        fb = {(f["prueba"], f["motivo"]) for f in rb["fallos"]}
        if {p for p, _ in fa} != {p for p, _ in fb}:
            motivos.append(f"pruebas que fallan distintas: {sorted({p for p, _ in fa} ^ {p for p, _ in fb})}")
        elif fa != fb:
            motivos.append(f"motivos distintos: {sorted(fa ^ fb)}")
        if motivos:
            diferencias.append((k, "; ".join(motivos)))
        filas.append((k, ra, rb))
    return diferencias, filas


def categorias(res: dict) -> dict:
    total = {}
    for fuente in [lb for lb in res["lineas_base"]] + res["mutaciones"]:
        med = fuente.get("medicion")
        if med:
            for c, v in med["categorias_s"].items():
                total[c] = total.get(c, 0.0) + v
            total["pruebas_pared"] = total.get("pruebas_pared", 0.0) + med["pared_s"]
    return {c: round(v, 1) for c, v in total.items()}


def markdown(a: dict, b: dict, diferencias: list, filas: list) -> str:
    def h(s):
        return f"{s / 60:.1f} min"
    lineas = [f"| | {a['modo']} | {b['modo']} |", "|---|---|---|"]
    for etiqueta, campo in (("Pared total (incluida línea base y preparación)", "pared_total_s"),
                            ("Línea base / preparación del almacén", "pared_linea_base_s"),
                            ("Mutaciones (pared)", "pared_mutaciones_s"),
                            ("Suma de tiempos individuales", "suma_mutaciones_s")):
        lineas.append(f"| {etiqueta} | {h(a[campo])} | {h(b[campo])} |")
    lineas.append(f"| Clasificaciones | {a['clasificaciones']} | {b['clasificaciones']} |")
    ca, cb = categorias(a), categorias(b)
    lineas += ["", "Desglose acumulado (segundos de proceso, tiempo exclusivo, línea base y mutaciones):", "",
               f"| Categoría | {a['modo']} | {b['modo']} |", "|---|---|---|"]
    for c in sorted(set(ca) | set(cb)):
        lineas.append(f"| {c} | {ca.get(c, 0)} | {cb.get(c, 0)} |")
    lineas += ["", f"| Mutación | {a['modo']} | {b['modo']} | Almacén ({b['modo']}) | Igual |", "|---|---|---|---|---|"]
    distintas = {k for k, _ in diferencias}
    for k, ra, rb in filas:
        ev = ", ".join(f"{e} {n}" for e, n in sorted(rb.get("eventos_almacen", {}).items())) or "—"
        lineas.append(f"| {k[0]} · {k[1]} | {ra['clasificacion']} {ra['segundos']} s | {rb['clasificacion']} "
                      f"{rb['segundos']} s | {ev} | {'NO' if k in distintas else 'sí'} |")
    return "\n".join(lineas) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--markdown", type=Path)
    args = ap.parse_args(argv)
    a, b = cargar(args.a), cargar(args.b)
    diferencias, filas = comparar(a, b)
    if args.markdown:
        args.markdown.write_text(markdown(a, b, diferencias, filas), encoding="utf-8")
    print(f"{a['modo']}: {a['clasificaciones']}, pared {a['pared_total_s']} s")
    print(f"{b['modo']}: {b['clasificaciones']}, pared {b['pared_total_s']} s")
    if a["pared_total_s"]:
        print(f"ahorro de pared (incluida la preparación): {100 * (1 - b['pared_total_s'] / a['pared_total_s']):.1f} %")
    for k, motivo in diferencias:
        print(f"DIFERENCIA {k[0]} · {k[1]}: {motivo}")
    print(f"mutantes comparados: {len(filas)}; diferencias: {len(diferencias)}")
    return 1 if diferencias else 0


if __name__ == "__main__":
    sys.exit(main())
