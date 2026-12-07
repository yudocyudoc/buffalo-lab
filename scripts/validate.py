"""Valida los ejemplos contra el esquema y comprueba los contratos estructurales C1 a C3.

Uso: python scripts/validate.py
Requiere: jsonschema >= 4.18
"""
import copy
import json
import re
import sys
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

RAIZ = Path(__file__).resolve().parent.parent
ESQUEMA = json.loads((RAIZ / "schema" / "expediente.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(ESQUEMA)
VALIDADOR = Draft202012Validator(ESQUEMA, format_checker=FormatChecker())
PATRON_REF = re.compile(r"^[a-z0-9][a-z0-9_.-]{0,127}@[1-9][0-9]*$")


def errores_esquema(doc):
    return [f"{'/'.join(map(str, e.absolute_path))}: {e.message}" for e in VALIDADOR.iter_errors(doc)]


def referencias(valor, ruta=""):
    if isinstance(valor, dict):
        for k, v in valor.items():
            yield from referencias(v, f"{ruta}/{k}")
    elif isinstance(valor, list):
        for i, v in enumerate(valor):
            yield from referencias(v, f"{ruta}/{i}")
    elif isinstance(valor, str) and PATRON_REF.match(valor):
        yield ruta, valor


def errores_contratos(doc):
    errores = []
    claves = {}
    versiones = {}
    for el in doc.get("elementos", []):
        clave = f"{el['id']}@{el['version']}"
        if clave in claves:
            errores.append(f"C1 {clave}: id y versión repetidos")
        claves[clave] = el
        versiones.setdefault(el["id"], []).append(el["version"])
    for eid, vs in versiones.items():
        if sorted(vs) != list(range(1, len(vs) + 1)):
            errores.append(f"C2 {eid}: las versiones deben ser 1..n sin huecos, hay {sorted(vs)}")
    for clave, el in claves.items():
        for ruta, ref in referencias({"atributos": el["atributos"], "contenido": el["contenido"]}):
            if ref not in claves:
                errores.append(f"C3 {clave}{ruta}: referencia sin resolver {ref}")
    return errores


def validar(doc):
    return errores_esquema(doc) + errores_contratos(doc)


def buscar(doc, clave):
    eid, v = clave.split("@")
    return next(e for e in doc["elementos"] if e["id"] == eid and e["version"] == int(v))


def casos_invalidos(base):
    """Mutaciones que el esquema o los contratos deben rechazar."""
    casos = []

    d = copy.deepcopy(base)
    buscar(d, "sup-llegadas@1")["atributos"]["soporte"]["estado"] = "EVIDENCED"
    casos.append(("Valor ficticio marcado como EVIDENCED", d))

    d = copy.deepcopy(base)
    del buscar(d, "mod-b1@1")["admision"]["motivo"]
    casos.append(("Rechazo sin motivo", d))

    d = copy.deepcopy(base)
    del buscar(d, "cifra-cola-h1@1")["atributos"]["procedencia"]["corrida_ref"]
    casos.append(("Cifra simulada sin corrida", d))

    d = copy.deepcopy(base)
    cifra = buscar(d, "cifra-cola-h1@1")["atributos"]
    cifra["incertidumbre"] = {"forma": "puntual"}
    cifra["soporte"]["estado"] = "EVIDENCED"
    casos.append(("Cifra simulada con soporte distinto de SIMULATED", d))

    d = copy.deepcopy(base)
    del buscar(d, "cifra-cola-h1@1")["contenido"]["escenario"]
    casos.append(("Cifra sin escenario", d))

    d = copy.deepcopy(base)
    del buscar(d, "exp-redistribuir@1")["contenido"]["revision_etica"]
    casos.append(("Experimento de campo sin revisión ética declarada", d))

    d = copy.deepcopy(base)
    buscar(d, "pred-h1@1")["contenido"].pop("sello_sha256")
    casos.append(("Predicción sellada sin sello", d))

    d = copy.deepcopy(base)
    buscar(d, "obs-pos-demanda@1")["contenido"]["limitaciones"] = []
    casos.append(("Sistema de observación sin limitaciones", d))

    d = copy.deepcopy(base)
    buscar(d, "mod-b1@1")["autor"].pop("modelo_llm")
    casos.append(("Función LLM sin modelo identificado", d))

    d = copy.deepcopy(base)
    buscar(d, "fp-colas@2")["version"] = 3
    casos.append(("Hueco en la cadena de versiones", d))

    d = copy.deepcopy(base)
    buscar(d, "just-cifra-h1@1")["contenido"]["antecedentes"].append("no-existe@1")
    casos.append(("Referencia sin resolver", d))

    return casos


def main():
    fallos = 0
    for ruta in sorted((RAIZ / "examples").glob("*.json")):
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        errores = validar(doc)
        if errores:
            fallos += 1
            print(f"FALLA {ruta.name}")
            for e in errores:
                print(f"  {e}")
            continue
        print(f"OK    {ruta.name}: {len(doc['elementos'])} elementos")
        for nombre, mutado in casos_invalidos(doc):
            if validar(mutado):
                print(f"OK    rechaza: {nombre}")
            else:
                fallos += 1
                print(f"FALLA acepta: {nombre}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
