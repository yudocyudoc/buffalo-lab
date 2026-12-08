"""Sesión 7 · Versión nueva de la necesidad de información y confirmación del investigador.

Autorización explícita del investigador (7 de diciembre de 2026, 22:48): «Autorizado confirmar la necesidad de
información y solicitar E2. Antes de la confirmación, registrar una nueva versión de la necesidad que incorpore
explícitamente el resultado estructural observado […] Conservar la posibilidad de que ninguna de las hipótesis
reproduzca las observaciones. Autorizado registrar mi decisión como investigador confirmando esa necesidad y
comprobar nuevamente la precondición de E2.»
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import LLM, PUBLICO, abrir  # noqa: E402
from buffalo_lab import mundo  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

PERSONA = {"clase": "persona", "id": "investigador"}
JUSTIFICACION = (
    "Las evaluaciones de E1 por SPEC-006 R03 son «insuficiente» para MAQ y para PER: su único observable de conteo, "
    "pedidos_aceptados, corresponde a la entrada que reciben por igual ambos modelos, de modo que ningún escenario del plan "
    "plan-e1@1 puede contrastarse con E1. Las observaciones del servicio y de la cola (entregados y pendientes_fin, que el "
    "contrato ofrece en E2) responden a la capacidad limitante y pueden reducir la incertidumbre sobre ella; sin acotarla, "
    "siguen admitidas capacidades de 6 o más con las que ninguna intervención del menú cambia el servicio en los perfiles "
    "observados. Resultado estructural de las corridas de plan-e1@1: en el brazo de referencia, MAQ y PER producen "
    "trayectorias idénticas en 70 de 70 pares con la misma capacidad limitante, holgura y jornada, porque sin intervención "
    "ambos modelos sirven al ritmo de su capacidad limitante. Por tanto, bajo la formulación actual y sin intervención, E2 "
    "puede acotar la capacidad limitante pero no distinguir MAQ de PER; la discriminación depende del experimento. También es "
    "posible que ninguna de las hipótesis, con los escenarios explorados, reproduzca las observaciones de E2; ese resultado "
    "se registraría como tal y obligaría a revisar supuestos o modelos.")


def main():
    reg = abrir(bateria.ejecutar())
    actual = reg.historial("dec-necesidad-e2")[-1]
    if actual["version"] == 1:
        nueva = copy.deepcopy({k: actual[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")})
        nueva["motivo"] = "Incorpora el resultado estructural de plan-e1@1, a pedido del investigador"
        nueva["contenido"]["justificacion"] = JUSTIFICACION
        nueva["atributos"]["procedencia"]["derivado_de"] = sorted(set(nueva["atributos"]["procedencia"]["derivado_de"]) | {"plan-e1@1"})
        recibo = reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-07-necesidad-v2", [nueva])
        print("Necesidad v2:", recibo["resultado"], [e["ref"] for e in recibo["elementos"]], recibo["diagnosticos"])
    necesidad = f"dec-necesidad-e2@{reg.historial('dec-necesidad-e2')[-1]['version']}"
    if not reg.historial("dec-confirma-e2"):
        decision = {"id": "dec-confirma-e2", "tipo": "decision", "motivo": "Confirmación de la necesidad de información por el investigador",
                    "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [necesidad]},
                                  "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                    "contenido": {"clase": "avance", "enunciado": f"Se confirma la necesidad de información {necesidad} y se solicita E2 al custodio.",
                                  "justificacion": ("Instrucción explícita del investigador del 7 de diciembre de 2026 (22:48): «Autorizado "
                                                    "confirmar la necesidad de información y solicitar E2» y «Autorizado registrar mi decisión "
                                                    "como investigador confirmando esa necesidad»."),
                                  "afecta_refs": [necesidad]}}
        recibo = reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "sesion-07-confirma", [decision])
        print("Confirmación:", recibo["resultado"], [e["ref"] for e in recibo["elementos"]], recibo["diagnosticos"])
    imp = mundo.Importador(reg, json.loads((PUBLICO / "E0_compromiso.json").read_bytes()))
    try:
        imp._orden_e2()
        print("Precondición de E2 (SPEC-005 R05): cumplida")
    except mundo.ErrorDeEntrega as exc:
        print("Precondición de E2:", exc.diagnosticos)
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
