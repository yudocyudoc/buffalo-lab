"""Sesión 15 · Generación de solicitud.json con el procedimiento nativo (SPEC-005 R07–R09).

Autorización explícita del investigador (7 de diciembre de 2026, 23:54): «Autorizado generar solicitud.json mediante el
procedimiento nativo de Buffalo-Lab, conforme a SPEC-005 R07–R09. Utilizar exclusivamente exp-01@3, pred-hip-maq@2 y
pred-hip-per@2.» No se registra la decisión de intervención, no se entrega al custodio y no se solicita E4.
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


def main():
    reg = abrir(bateria.ejecutar())
    vista = reg.vista()
    exp = f"exp-01@{vista.versiones['exp-01'][-1]['version']}"
    preds = sorted(f"{v[-1]['id']}@{v[-1]['version']}" for v in vista.versiones.values()
                   if v[-1]["tipo"] == "prediccion" and v[-1]["contenido"]["experimento_ref"] == exp)
    print("Experimento vigente:", exp, "| predicciones que lo citan:", preds)
    if exp != "exp-01@3" or preds != ["pred-hip-maq@2", "pred-hip-per@2"]:
        sys.exit("Los elementos vigentes no son los autorizados; no se genera la solicitud")
    print("Presupuesto antes:", "intacto" if mundo.solicitud_entregada(reg) is None else "CONSUMIDO")
    sol = mundo.generar_solicitud(reg, json.loads((PUBLICO / "E0_compromiso.json").read_bytes()))
    destino = CASO / "solicitud" / "solicitud.json"
    destino.write_bytes(sol["archivo"])  # bytes producidos por el procedimiento, sin modificar
    print("Fuente registrada:", sol["fuente_ref"], "| intervalos separados:", sol["separados"])
    print("SHA-256 (procedimiento):", sol["sha256"])
    print("SHA-256 (archivo en disco):", hashlib.sha256(destino.read_bytes()).hexdigest())
    print("Presupuesto después:", "intacto" if mundo.solicitud_entregada(reg) is None else "CONSUMIDO")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
