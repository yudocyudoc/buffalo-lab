"""PR 6 de T0/T1 · une los resultados de los fragmentos de mutaciones de una ejecución de Actions.

Uso: python tests/mutaciones/agregar.py preparacion.json fragmento-*.json --salida mutaciones.json [--resumen resumen.md]

Comprueba que los fragmentos cubren cada mutación de los manifiestos exactamente una vez y termina con
código 1 si alguna no queda detectada o equivalente, salvo las limitaciones documentadas en su manifiesto.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from ejecutar import aceptable  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("entradas", nargs="+", type=Path)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--resumen", type=Path)
    args = ap.parse_args(argv)
    preparacion, fragmentos = None, []
    for ruta in args.entradas:
        d = json.loads(ruta.read_text(encoding="utf-8"))
        if d.get("formato") == "buffalo-lab/linea-base 1":
            preparacion = d
        else:
            fragmentos.append(d)
    nombres = sorted({n for f in fragmentos for n in f["manifiestos"]})
    manifiestos = [(n, json.loads((RAIZ / "tests" / "mutaciones" / n).read_text(encoding="utf-8"))) for n in nombres]
    esperadas = sorted((n, m["nombre"]) for n, man in manifiestos for m in man["mutaciones"])
    resultados = sorted((r for f in fragmentos for r in f["mutaciones"]), key=lambda r: (r["manifiesto"], r["nombre"]))
    obtenidas = [(r["manifiesto"], r["nombre"]) for r in resultados]
    problemas = []
    if obtenidas != esperadas:
        problemas.append(f"cobertura de fragmentos: faltan {sorted(set(esperadas) - set(obtenidas))}, "
                         f"repetidas {sorted({x for x in obtenidas if obtenidas.count(x) > 1})}")
    if preparacion is None:
        problemas.append("falta la línea base de la preparación")
    cuenta = {}
    for r in resultados:
        cuenta[r["clasificacion"]] = cuenta.get(r["clasificacion"], 0) + 1
    ok = not problemas and aceptable(resultados, manifiestos)
    salida = {"formato": "buffalo-lab/resultado-mutaciones-agregado 1", "manifiestos": nombres,
              "clasificaciones": cuenta, "aceptable": ok, "problemas": problemas,
              "pared_preparacion_s": preparacion and preparacion["pared_linea_base_s"],
              "pared_fragmentos_s": [f["pared_total_s"] for f in fragmentos],
              "suma_mutaciones_s": round(sum(r["segundos"] for r in resultados), 1),
              "lineas_base": preparacion and preparacion["lineas_base"], "mutaciones": resultados}
    args.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.resumen:
        lineas = [f"### Mutaciones ({', '.join(nombres)})", "", f"Clasificaciones: {cuenta}", "",
                  f"Preparación: {salida['pared_preparacion_s']} s; fragmentos: {salida['pared_fragmentos_s']} s", ""]
        lineas += [f"- **{p}**" for p in problemas]
        lineas += [f"- {r['clasificacion']}: {r['manifiesto']} · {r['nombre']} — {r.get('motivo', '')}"
                   for r in resultados if r["clasificacion"] not in ("detectada", "equivalente")]
        args.resumen.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"mutaciones: {cuenta}; aceptable: {ok}; problemas: {problemas}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
