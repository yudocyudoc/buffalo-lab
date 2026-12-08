"""Sesión 4 · Importación de E1 por el canal importador (SPEC-005).

Autorización explícita del investigador (7 de diciembre de 2026, 22:15): «Autorizada su importación mediante el
procedimiento establecido en SPEC-005.» SHA-256 declarado por el custodio:
4ebbea00cea124acddd82708f306ed90d6ffe8d5087835d3e5e574d00196bf43.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, PUBLICO, abrir  # noqa: E402
from buffalo_lab import mundo  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

DECLARADO = "4ebbea00cea124acddd82708f306ed90d6ffe8d5087835d3e5e574d00196bf43"


def main():
    contenido = (CASO / "entregas" / "E1_pos.csv").read_bytes()
    calculado = hashlib.sha256(contenido).hexdigest()
    print("SHA-256 calculado:", calculado, "| coincide con el declarado:", calculado == DECLARADO)
    if calculado != DECLARADO:
        sys.exit("El hash no coincide; no se importa")
    reg = abrir(bateria.ejecutar())
    if reg.historial("fuente-e1-pos"):
        print("E1 ya importado")
        return
    imp = mundo.Importador(reg, json.loads((PUBLICO / "E0_compromiso.json").read_bytes()))
    try:
        recibo = imp.importar_e1(contenido, {"pedidos_aceptados": "fen-pedidos-aceptados@2"})
    except mundo.ErrorDeEntrega as exc:
        print("Entrega rechazada:", exc.diagnosticos)
        raise
    print("Importación:", recibo["resultado"])
    for e in recibo["elementos"]:
        el = reg.elemento(e["ref"])
        print(f"  {e['ref']}: {e['admision']}", {v["verificador"]: v["resultado"] for v in el["admision"]["verificaciones"]})
    f = reg.elemento("fuente-e1-pos@1")
    print("  artefacto:", f["contenido"]["artefacto"]["sha256"], "| cobertura:", f["contenido"]["cobertura"])
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
