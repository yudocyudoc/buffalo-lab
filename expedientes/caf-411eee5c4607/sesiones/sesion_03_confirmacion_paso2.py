"""Sesión 3 · Confirmación del paso 2 en orden de dependencias: fenómeno, supuestos y modelos.

Autorización explícita del investigador (7 de diciembre de 2026, 22:02): «Autorizado confirmar los elementos
del paso 2 siguiendo el orden de sus dependencias: fenómeno, supuestos y modelos. Actualizar todas las
referencias pertinentes a las versiones confirmadas, incluidas las correspondencias con el fenómeno de holgura.»
Las precisiones 2 a 5 de ese mensaje se incorporan a los supuestos con versiones nuevas que propone la función
LLM y confirma la persona; así se conserva la autoría de cada formulación.
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import LLM, abrir  # noqa: E402
from sesion_02b_paso2 import informar  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

PERSONA = {"clase": "persona", "id": "investigador"}
CAMPOS = ("id", "tipo", "motivo", "atributos", "contenido")

DECISION_MODELADO = ("La positividad, la integralidad y la cota superior de 20 son decisiones de modelado aceptadas "
                     "provisionalmente por el investigador, no hechos establecidos por E0.")
CAP = ("Intervalo de exploración [1, 20], entero. " + DECISION_MODELADO + " La cota se revisará después de recibir E1, "
       "con una versión nueva confirmada por el investigador; el máximo de llegadas observadas no es la capacidad real "
       "y no debe confundirse con ella.")
HOL = ("Representantes 1 y 2. Justificación algebraica: al aumentar en 2 la capacidad limitante c, la capacidad efectiva "
       "pasa a min(c + 2, c + h) = c + min(2, h), es decir, el incremento efectivo es min(2, h); las intervenciones REF, del "
       "otro recurso y AMB no dependen de h. Con capacidades enteras y h ≥ 1, toda h ≥ 2 es equivalente a h = 2 bajo el menú "
       "de E0. Esta reducción es una equivalencia de comportamiento bajo el menú de intervenciones y el supuesto de "
       "capacidades enteras; no es una estimación ni una cota física de la holgura real. " + DECISION_MODELADO +
       " Una corrida local no registrada se usó solo como comprobación exploratoria; no es evidencia del expediente.")


def vigente(reg, eid):
    vs = reg.historial(eid)
    return vs[-1], f"{eid}@{vs[-1]['version']}"


def confirmar(reg, eid):
    el, ref = vigente(reg, eid)
    if reg.admision(ref) == "admitido":
        return ref
    recibo = reg.reevaluar(PERSONA, reg.cabecera["id"], reg.revision, f"sesion-03-confirma-{ref}", ref)
    e = recibo["elementos"][0]
    print(f"Confirmación {ref} -> {e['ref']}: {e['admision']}", [l["limitacion"] for l in e.get("limitaciones", [])])
    return e["ref"]


def nueva_version(reg, eid, cambiar, clave):
    el, ref = vigente(reg, eid)
    nuevo = copy.deepcopy({k: el[k] for k in CAMPOS})
    cambiar(nuevo)
    recibo = reg.proponer(LLM, reg.cabecera["id"], reg.revision, clave, [nuevo])
    informar(reg, recibo, f"Versión nueva de {eid}")
    if recibo["resultado"] != "registrado":
        sys.exit(f"Rechazo al versionar {eid}; se detiene la sesión")
    return recibo["elementos"][0]["ref"]


def main():
    certificado = bateria.ejecutar()
    print("Batería:", certificado["resultado"])
    reg = abrir(certificado)

    # 1. Fenómeno de holgura.
    fen = confirmar(reg, "fen-holgura-capacidad")

    # 2. Supuestos: los cuatro de capacidad y holgura se versionan con las precisiones; los dos de cambio se confirman tal cual.
    def con(desc, fen_ref=None):
        def cambiar(el):
            el["atributos"]["incertidumbre"]["descripcion"] = desc
            el["motivo"] = "Precisiones del investigador del 7 de diciembre de 2026 (22:02)"
            if fen_ref:
                el["contenido"]["fenomeno_ref"] = fen_ref
                el["atributos"]["procedencia"]["derivado_de"] = ["fuente-e0-contrato@1", fen_ref]
        return cambiar
    sup = {}
    for eid, desc, fen_ref in (("sup-maq-capacidad-maquina", CAP, None), ("sup-per-capacidad-personal", CAP, None),
                               ("sup-maq-holgura-personal", HOL, fen), ("sup-per-holgura-maquina", HOL, fen)):
        if reg.historial(eid)[-1]["version"] == 1:
            nueva_version(reg, eid, con(desc, fen_ref), f"sesion-03-version-{eid}")
        sup[eid] = confirmar(reg, eid)
    for eid in ("sup-cambio-maquina", "sup-cambio-personal"):
        sup[eid] = confirmar(reg, eid)

    # 3. Modelos: versión nueva con referencias confirmadas, compuerta de nuevo y confirmación.
    for eid, propios in (("mod-maq", ["sup-maq-capacidad-maquina", "sup-maq-holgura-personal"]),
                         ("mod-per", ["sup-per-capacidad-personal", "sup-per-holgura-maquina"])):
        def cambiar(el, propios=propios):
            el["motivo"] = "Referencias a los supuestos y al fenómeno de holgura confirmados"
            el["contenido"]["supuesto_refs"] = [sup[s] for s in propios] + [sup["sup-cambio-maquina"], sup["sup-cambio-personal"]]
            for v in el["contenido"]["variables"]:
                for c in v.get("correspondencias", []):
                    if c["fenomeno_ref"].startswith("fen-holgura-capacidad@"):
                        c["fenomeno_ref"] = fen
        if reg.historial(eid)[-1]["version"] == 1:
            nueva_version(reg, eid, cambiar, f"sesion-03-version-{eid}")
        confirmar(reg, eid)

    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
