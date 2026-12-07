"""Valida los ejemplos contra el esquema y comprueba los contratos C1 a C3 y C12 a C15.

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


CUALQUIERA = None
# Tipo de destino esperado de cada campo de referencia: (tipo del elemento o "*", ruta) -> tipos admitidos.
# Un campo de referencia que no figure aquí es un error de la especificación (C3).
DESTINOS = {
    ("*", "/atributos/procedencia/fuente_ref"): {"fuente"},
    ("*", "/atributos/procedencia/corrida_ref"): {"corrida"},
    ("*", "/atributos/procedencia/derivado_de/*"): CUALQUIERA,
    ("*", "/atributos/soporte/retractado_por"): CUALQUIERA,
    ("*", "/admision/verificaciones/*/evidencia_ref"): CUALQUIERA,
    ("ficha_problema", "/contenido/modo_referencia/fuente_ref"): {"fuente"},
    ("fuente", "/contenido/sistema_observacion_refs/*"): {"sistema_observacion"},
    ("sistema_observacion", "/contenido/fenomeno_ref"): {"fenomeno"},
    ("sistema_observacion", "/contenido/observable/fuente_ref"): {"fuente"},
    ("supuesto", "/contenido/fenomeno_ref"): {"fenomeno"},
    ("justificacion", "/contenido/antecedentes/*"): CUALQUIERA,
    ("justificacion", "/contenido/consecuente"): CUALQUIERA,
    ("nogood", "/contenido/conjunto/*"): CUALQUIERA,
    ("nogood", "/contenido/evidencia_refs/*"): {"resultado", "afirmacion", "cifra", "fuente"},
    ("modelo", "/contenido/hipotesis_refs/*"): {"hipotesis"},
    ("modelo", "/contenido/supuesto_refs/*"): {"supuesto"},
    ("modelo", "/contenido/variables/*/correspondencias/*/fenomeno_ref"): {"fenomeno"},
    ("hipotesis", "/contenido/rivales_refs/*"): {"hipotesis"},
    ("hipotesis", "/contenido/modelo_refs/*"): {"modelo"},
    ("evaluacion_hipotesis", "/contenido/hipotesis_ref"): {"hipotesis"},
    ("evaluacion_hipotesis", "/contenido/base_refs/*"): CUALQUIERA,
    ("corrida", "/contenido/modelo_ref"): {"modelo"},
    ("cifra", "/contenido/variable/modelo_ref"): {"modelo"},
    ("cifra", "/contenido/observable/fuente_ref"): {"fuente"},
    ("cifra", "/contenido/fenomeno_ref"): {"fenomeno"},
    ("experimento", "/contenido/hipotesis_refs/*"): {"hipotesis"},
    ("prediccion", "/contenido/experimento_ref"): {"experimento"},
    ("prediccion", "/contenido/hipotesis_ref"): {"hipotesis"},
    ("prediccion", "/contenido/cifra_ref"): {"cifra"},
    ("resultado", "/contenido/experimento_ref"): {"experimento"},
    ("resultado", "/contenido/cifra_refs/*"): {"cifra"},
    ("resultado", "/contenido/fuente_refs/*"): {"fuente"},
    ("decision", "/contenido/afecta_refs/*"): CUALQUIERA,
}


def destino_esperado(tipo, ruta):
    normal = re.sub(r"/\d+(?=/|$)", "/*", ruta)
    for clave in ((tipo, normal), ("*", normal)):
        if clave in DESTINOS:
            return True, DESTINOS[clave]
    return False, None


def variables_de(modelo):
    return {v["id"]: v for v in modelo["contenido"].get("variables", [])}


def observables_de(fuente):
    return {o["id"] for o in fuente["contenido"].get("observables", [])}


def contratos(doc):
    """Devuelve (errores, avisos)."""
    errores, avisos = [], []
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

    # C3: la referencia resuelve y apunta al tipo de elemento esperado.
    for clave, el in claves.items():
        campos = {"atributos": el["atributos"], "admision": el["admision"], "contenido": el["contenido"]}
        for ruta, ref in referencias(campos):
            conocido, tipos = destino_esperado(el["tipo"], ruta)
            if not conocido:
                errores.append(f"C3 {clave}{ruta}: campo de referencia sin tipo de destino declarado")
            elif ref not in claves:
                errores.append(f"C3 {clave}{ruta}: referencia sin resolver {ref}")
            elif tipos is not None and claves[ref]["tipo"] not in tipos:
                errores.append(f"C3 {clave}{ruta}: {ref} es {claves[ref]['tipo']}, se esperaba {' o '.join(sorted(tipos))}")

    def modelo_de(ref):
        el = claves.get(ref)
        return el if el and el["tipo"] == "modelo" else None

    def fuente_de(ref):
        el = claves.get(ref)
        return el if el and el["tipo"] == "fuente" else None

    for clave, el in claves.items():
        c = el["contenido"]
        # C12: identidad local de variables y observables.
        if el["tipo"] == "modelo":
            ids = [v["id"] for v in c.get("variables", [])]
            for repetido in sorted({i for i in ids if ids.count(i) > 1}):
                errores.append(f"C12 {clave}: variable {repetido} repetida en el manifiesto")
            for mec in c.get("mecanismos_declarados", []):
                for rol, vid in mec["roles"].items():
                    if vid not in ids:
                        errores.append(f"C12 {clave}: el rol {rol} de {mec['mecanismo']} apunta a {vid}, que no está en el manifiesto")
        if el["tipo"] == "fuente":
            ids = [o["id"] for o in c.get("observables", [])]
            for repetido in sorted({i for i in ids if ids.count(i) > 1}):
                errores.append(f"C12 {clave}: observable {repetido} repetido")
        for nombre in ("variable",):
            vref = c.get(nombre) if el["tipo"] == "cifra" else None
            if vref:
                m = modelo_de(vref["modelo_ref"])
                if m and vref["variable_id"] not in variables_de(m):
                    errores.append(f"C12 {clave}: la variable {vref['variable_id']} no existe en {vref['modelo_ref']}")
        oref = c.get("observable") if el["tipo"] in ("cifra", "sistema_observacion") else None
        if oref:
            f = fuente_de(oref["fuente_ref"])
            if f and oref["observable_id"] not in observables_de(f):
                errores.append(f"C12 {clave}: el observable {oref['observable_id']} no está declarado en {oref['fuente_ref']}")

        # C13: una cifra simulada se refiere al modelo de su corrida.
        if el["tipo"] == "cifra" and el["atributos"]["procedencia"]["tipo"] == "simulado" and "variable" in c:
            corrida = claves.get(el["atributos"]["procedencia"].get("corrida_ref", ""))
            if corrida and corrida["tipo"] == "corrida" and corrida["contenido"]["modelo_ref"] != c["variable"]["modelo_ref"]:
                errores.append(
                    f"C13 {clave}: la variable es de {c['variable']['modelo_ref']}, "
                    f"pero la corrida usó {corrida['contenido']['modelo_ref']}"
                )

    for eid, vs in versiones.items():
        cadena = [claves[f"{eid}@{v}"] for v in sorted(vs) if f"{eid}@{v}" in claves]
        for previo, actual in zip(cadena, cadena[1:]):
            # C14: una variable conserva su tipo entre versiones del mismo modelo.
            if actual["tipo"] == "modelo" and previo["tipo"] == "modelo":
                antes, ahora = variables_de(previo), variables_de(actual)
                for vid in sorted(antes.keys() & ahora.keys()):
                    if antes[vid]["tipo"] != ahora[vid]["tipo"]:
                        errores.append(
                            f"C14 {eid}@{actual['version']}: {vid} cambió de {antes[vid]['tipo']} a {ahora[vid]['tipo']}; "
                            "si representa otra cosa necesita un id nuevo"
                        )
                    elif antes[vid].get("unidad") != ahora[vid].get("unidad"):
                        avisos.append(f"C14 {eid}@{actual['version']}: {vid} cambió de unidad; revisar si sigue siendo la misma variable")
            # C15: solo una persona cambia la disposición de una hipótesis.
            if actual["tipo"] == "hipotesis" and previo["tipo"] == "hipotesis":
                if actual["contenido"]["disposicion"] != previo["contenido"]["disposicion"] and actual["autor"]["clase"] != "persona":
                    errores.append(f"C15 {eid}@{actual['version']}: la disposición la cambió {actual['autor']['clase']}, no una persona")
    return errores, avisos


def errores_contratos(doc):
    return contratos(doc)[0]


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

    d = copy.deepcopy(base)
    buscar(d, "corr-h1-base@1")["contenido"]["modelo_ref"] = "hip-maquina@1"
    casos.append(("Corrida cuyo modelo_ref apunta a una hipótesis", d))

    d = copy.deepcopy(base)
    buscar(d, "cifra-cola-h1@1")["contenido"]["variable"]["variable_id"] = "var_inexistente"
    casos.append(("Cifra sobre una variable que no está en el manifiesto", d))

    d = copy.deepcopy(base)
    buscar(d, "cifra-cola-h1@1")["contenido"]["variable"] = {"modelo_ref": "mod-h2@1", "variable_id": "var_backlog"}
    casos.append(("Cifra simulada sobre un modelo distinto del de su corrida", d))

    d = copy.deepcopy(base)
    del buscar(d, "cifra-cola-h1@1")["contenido"]["variable"]
    buscar(d, "cifra-cola-h1@1")["contenido"]["fenomeno_ref"] = "fen-pedidos-pendientes@1"
    casos.append(("Cifra simulada referida a un fenómeno y no a una variable", d))

    d = copy.deepcopy(base)
    buscar(d, "cifra-cola-h1@1")["contenido"]["fenomeno_ref"] = "fen-pedidos-pendientes@1"
    casos.append(("Cifra referida a la vez a una variable y a un fenómeno", d))

    d = copy.deepcopy(base)
    buscar(d, "obs-pos-demanda@1")["contenido"]["observable"]["observable_id"] = "pedidos_sin_entregar"
    casos.append(("Sistema de observación con un observable no declarado en la fuente", d))

    d = copy.deepcopy(base)
    variables = buscar(d, "mod-h1@1")["contenido"]["variables"]
    variables.append(copy.deepcopy(variables[0]))
    casos.append(("Variable repetida en el manifiesto", d))

    d = copy.deepcopy(base)
    buscar(d, "mod-h1@1")["contenido"]["mecanismos_declarados"][0]["roles"]["salida"] = "var_inexistente"
    casos.append(("Rol de mecanismo que apunta a una variable inexistente", d))

    d = copy.deepcopy(base)
    buscar(d, "mod-h1@2")["contenido"]["variables"][0]["tipo"] = "auxiliar"
    casos.append(("Variable que cambia de tipo entre versiones con el mismo id", d))

    d = copy.deepcopy(base)
    buscar(d, "hip-maquina@1")["contenido"]["estado_vida"] = "viva"
    casos.append(("Hipótesis con el atributo único estado_vida", d))

    d = copy.deepcopy(base)
    buscar(d, "eval-h1-logica@1")["autor"] = {"clase": "persona", "id": "investigador"}
    casos.append(("Soporte lógico declarado por una persona", d))

    d = copy.deepcopy(base)
    buscar(d, "eval-h1-empirica@1")["autor"] = {
        "clase": "funcion_llm", "id": "critico", "funcion": "critico", "modelo_llm": "gemma-4-26b"}
    casos.append(("Soporte empírico declarado por una función LLM", d))

    d = copy.deepcopy(base)
    buscar(d, "eval-h1-logica@1")["contenido"]["estado"] = "contradicho"
    casos.append(("Estado empírico en la dimensión lógica", d))

    d = copy.deepcopy(base)
    emp = buscar(d, "eval-h1-empirica@1")["contenido"]
    emp["estado"] = "contradicho"
    del emp["base_refs"]
    casos.append(("Evaluación empírica sin la evidencia en que se basa", d))

    d = copy.deepcopy(base)
    h2 = copy.deepcopy(buscar(d, "hip-maquina@1"))
    h2["version"] = 2
    h2["contenido"]["disposicion"] = "suspendida"
    h2["autor"] = {"clase": "funcion_llm", "id": "critico", "funcion": "critico", "modelo_llm": "gemma-4-26b"}
    d["elementos"].append(h2)
    casos.append(("Disposición de una hipótesis cambiada por una función LLM", d))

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
        for aviso in contratos(doc)[1]:
            print(f"AVISO {aviso}")
        for nombre, mutado in casos_invalidos(doc):
            if validar(mutado):
                print(f"OK    rechaza: {nombre}")
            else:
                fallos += 1
                print(f"FALLA acepta: {nombre}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
