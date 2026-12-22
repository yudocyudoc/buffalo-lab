"""Uso: python -m prototipos.inferencia datos.json [--salida resultado.json] [--max-piezas 3] [--semilla 0]"""
import argparse
import json

from .inferencia import inferir


def main():
    a = argparse.ArgumentParser(prog="prototipos.inferencia", description="Qué combinaciones de piezas pueden producir unos datos.")
    a.add_argument("datos")
    a.add_argument("--salida")
    a.add_argument("--max-piezas", type=int, default=3)
    a.add_argument("--semilla", type=int, default=0)
    o = a.parse_args()
    with open(o.datos, encoding="utf-8") as f:
        r = inferir(json.load(f), max_piezas=o.max_piezas, semilla=o.semilla)
    if o.salida:
        with open(o.salida, "w", encoding="utf-8") as f:
            json.dump(r, f, ensure_ascii=False, indent=1)
    print(r["veredicto"].upper(), "·", r["significado"])
    for m in r["minimas"]:
        print("  -", " + ".join(m["piezas"]) or "solo núcleo", "|", "; ".join(m["avisos"]) or "sin avisos")
    if r["sospecha"]:
        print("AVISO:", r["sospecha"])
    print("Piezas:")
    for p, v in r["procedencia"].items():
        print(f"  {p}: {v['estado']}" + (f" ({v['motivo']})" if "motivo" in v else ""))
    if r["que_los_distingue"]:
        print("Qué los separaría:")
        for q in r["que_los_distingue"][:3]:
            print(f"  {q['accion']}, mirando {q['observable']}: {q['pares_que_separa']} de {q['pares']} pares")
    if r["si_no_alcanza"]:
        print("Antes de ampliar la biblioteca, revisar:", "; ".join(r["si_no_alcanza"]["revisar_antes"]))
    print(f"{r['ronda']['estructuras_probadas']} estructuras, {r['ronda']['segundos']} s, "
          f"huella {r['ronda']['huella_biblioteca'][:12]}")


if __name__ == "__main__":
    main()
