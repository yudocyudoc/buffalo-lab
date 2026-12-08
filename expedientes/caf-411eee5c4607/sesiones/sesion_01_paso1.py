"""Sesión 1 · Paso 1 del corte A (PROCEDIMIENTO_INVESTIGACION_A.md).

Crea el expediente, importa E0 (archivos públicos) y propone, por el canal de la función LLM, los
elementos de propuestas/paso1.json. No realiza ninguna acción del investigador.
Uso, desde la raíz del repositorio: python expedientes/caf-411eee5c4607/sesiones/sesion_01_paso1.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(RAIZ))

from buffalo_lab import analisis, compuerta_modelos, informe, mundo  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import contrato_spec003  # noqa: E402
from buffalo_lab.registro import COMPUERTAS_V01, Registro  # noqa: E402

CASO = RAIZ / "expedientes" / "caf-411eee5c4607"
DIRECTORIO = CASO / "expediente"
PUBLICO = RAIZ / "mundos" / "caf-411eee5c4607" / "publico"
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}
MADUREZ = {"nivel_actual": 1, "nivel_objetivo": 4, "afecta_personas": False}  # propuesta; la confirma el investigador
KW = dict(compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003, analisis.contrato_spec006])
NA = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}


def abrir(certificado, crear=False):
    reg = (Registro.crear(DIRECTORIO, "caf-411eee5c4607", "Investigación A: cafetería sintética", MADUREZ, **KW) if crear
           else Registro.abrir(DIRECTORIO, **KW))
    compuerta_modelos.instalar(reg, certificado)
    mundo.instalar(reg)
    informe.instalar(reg)
    return reg


def main():
    certificado = bateria.ejecutar()
    print("Batería de conformidad:", certificado["resultado"], "| PySD", certificado.get("pysd_version"))
    if certificado["resultado"] != "pasa":
        sys.exit("SPEC003-MOTOR: no se continúa")
    crear = not (DIRECTORIO / "cabecera.json").exists()
    reg = abrir(certificado, crear=crear)
    if not reg.historial("fuente-e0-contrato"):
        compromiso = (PUBLICO / "E0_compromiso.json").read_bytes()
        recibo = mundo.Importador(reg, json.loads(compromiso)).importar_e0((PUBLICO / "SPEC-005-CONTRATO-PUBLICO.md").read_bytes(), compromiso)
        print("E0:", recibo["resultado"], [(e["ref"], e["admision"]) for e in recibo["elementos"]])
    propuesta = json.loads((CASO / "propuestas" / "paso1.json").read_text(encoding="utf-8"))
    lote = []
    for e in propuesta["elementos"]:
        el = dict(e)
        el["atributos"] = {"procedencia": {"tipo": "derivado", "derivado_de": ["fuente-e0-contrato@1"]},
                           "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}
        lote.append(el)
    if reg.historial("hip-maq"):
        print("El paso 1 ya fue propuesto; no se repite.")
    else:
        recibo = reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-01-paso1", lote)
        print("Propuesta:", recibo["resultado"])
        for d in recibo["diagnosticos"]:
            print("  diagnóstico:", d)
        for e in recibo["elementos"]:
            print(f"  {e['ref']}: {e['admision']}", e.get("limitaciones") or "")
    print("Revisión del expediente:", reg.revision)


if __name__ == "__main__":
    main()
