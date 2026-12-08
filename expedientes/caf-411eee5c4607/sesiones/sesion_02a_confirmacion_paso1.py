"""Sesión 2a · Confirmación del paso 1 por el investigador.

Autorización explícita del investigador (7 de diciembre de 2026, 21:51): "Autorizado confirmar como
investigador los 14 elementos propuestos en la revisión 2." Registra además, como decisión de la persona,
las tres decisiones de ese mensaje.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from sesion_01_paso1 import abrir  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

PERSONA = {"clase": "persona", "id": "investigador"}
IDS = ["fen-pedidos-aceptados", "fen-pedidos-entregados", "fen-pendientes-cierre", "fen-capacidad-maquina",
       "fen-capacidad-personal", "fen-cambio-capacidad-maquina", "fen-cambio-capacidad-personal",
       "fen-metrica-entregados-total", "fen-metrica-pendientes-final", "fen-metrica-pendientes-maximo",
       "fen-demanda-potencial", "ficha-problema", "hip-maq", "hip-per"]


def main():
    reg = abrir(bateria.ejecutar())
    confirmadas = {}
    for eid in IDS:
        actual = reg.historial(eid)[-1]
        if reg.admision(f"{eid}@{actual['version']}") == "admitido":
            confirmadas[eid] = f"{eid}@{actual['version']}"
            continue
        recibo = reg.reevaluar(PERSONA, reg.cabecera["id"], reg.revision, f"sesion-02a-{eid}", f"{eid}@{actual['version']}")
        e = recibo["elementos"][0]
        confirmadas[eid] = e["ref"]
        print(f"{eid}@{actual['version']} -> {e['ref']}: {e['admision']}")
    if not reg.historial("dec-paso1"):
        decision = {"id": "dec-paso1", "tipo": "decision", "motivo": "Decisiones del investigador sobre el paso 1",
                    "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": sorted(confirmadas.values())},
                                  "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                    "contenido": {"clase": "otra",
                                  "enunciado": ("1. Se mantienen las hipótesis MAQ y PER con desigualdades estrictas; la igualdad de "
                                                "capacidades es una posibilidad matemática fuera del espacio de hipótesis declarado "
                                                "para este corte y no se incorpora una tercera hipótesis. 2. Se conserva el fenómeno "
                                                "de demanda potencial como no observable y fuera del modelo matemático. 3. Se confirma "
                                                "la madurez propuesta: nivel actual 1, objetivo 4, sin afectación a personas."),
                                  "justificacion": ("Instrucción explícita del investigador del 7 de diciembre de 2026: «Autorizado "
                                                    "confirmar como investigador los 14 elementos propuestos en la revisión 2», con las "
                                                    "tres decisiones citadas."),
                                  "afecta_refs": [confirmadas["hip-maq"], confirmadas["hip-per"], confirmadas["fen-demanda-potencial"]]}}
        recibo = reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "sesion-02a-decision", [decision])
        print("Decisión:", recibo["resultado"], [e["ref"] for e in recibo["elementos"]], recibo["diagnosticos"])
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
