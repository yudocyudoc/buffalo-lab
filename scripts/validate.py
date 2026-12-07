"""Valida los ejemplos contra el esquema y comprueba los contratos C1 a C3 y C12 a C15.

Uso: python scripts/validate.py
Requiere: jsonschema >= 4.18

Cada diagnóstico es (código, lugar, mensaje). Las pruebas negativas exigen exactamente
los diagnósticos previstos; las positivas exigen que no haya ninguno; las de robustez exigen
que una entrada mal formada produzca diagnósticos y no una excepción.
"""
import copy
import json
import sys
from collections import namedtuple
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

RAIZ = Path(__file__).resolve().parent.parent
ESQUEMA = json.loads((RAIZ / "schema" / "expediente.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(ESQUEMA)
VALIDADOR = Draft202012Validator(ESQUEMA, format_checker=FormatChecker())
DEFS = ESQUEMA["$defs"]
TIPOS = DEFS["elemento"]["properties"]["tipo"]["enum"]

Diagnostico = namedtuple("Diagnostico", "codigo lugar mensaje")

# --------------------------------------------------------------------------
# Campos de referencia
# --------------------------------------------------------------------------

CUALQUIERA = None
# Tipo de destino esperado de cada campo de referencia: (tipo del elemento o "*", ruta) -> tipos admitidos.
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


def rutas_de_referencia(nodo, ruta=""):
    """Rutas del esquema cuyo valor es una referencia id@version (definiciones ref o refs)."""
    if not isinstance(nodo, dict):
        return
    if "$ref" in nodo:
        nombre = nodo["$ref"].rsplit("/", 1)[-1]
        if nombre == "ref":
            yield ruta
        elif nombre == "refs":
            yield f"{ruta}/*"
        else:
            yield from rutas_de_referencia(DEFS[nombre], ruta)
    for clave in ("allOf", "anyOf", "oneOf"):
        for sub in nodo.get(clave, []):
            yield from rutas_de_referencia(sub, ruta)
    for clave in ("then", "else"):
        if clave in nodo:
            yield from rutas_de_referencia(nodo[clave], ruta)
    for nombre, sub in nodo.get("properties", {}).items():
        yield from rutas_de_referencia(sub, f"{ruta}/{nombre}")
    if isinstance(nodo.get("items"), dict):
        yield from rutas_de_referencia(nodo["items"], f"{ruta}/*")
    if isinstance(nodo.get("additionalProperties"), dict):
        yield from rutas_de_referencia(nodo["additionalProperties"], f"{ruta}/*")


def campos_declarados():
    declarados = {("*", r) for r in rutas_de_referencia(DEFS["atributos"], "/atributos")}
    declarados |= {("*", r) for r in rutas_de_referencia(DEFS["admision"], "/admision")}
    for tipo in TIPOS:
        declarados |= {(tipo, r) for r in rutas_de_referencia(DEFS[f"c_{tipo}"], "/contenido")}
    return declarados


def coherencia_destinos():
    """La tabla DESTINOS debe cubrir exactamente los campos de referencia del esquema."""
    declarados = campos_declarados()
    faltan = sorted(declarados - DESTINOS.keys())
    sobran = sorted(DESTINOS.keys() - declarados)
    return [f"sin tipo de destino: {t}{r}" for t, r in faltan] + [f"no existe en el esquema: {t}{r}" for t, r in sobran]


def valores_en(dato, segmentos, ruta=""):
    if not segmentos:
        yield ruta, dato
        return
    cabeza, resto = segmentos[0], segmentos[1:]
    if cabeza == "*":
        if isinstance(dato, list):
            for i, v in enumerate(dato):
                yield from valores_en(v, resto, f"{ruta}/{i}")
        elif isinstance(dato, dict):
            for k, v in dato.items():
                yield from valores_en(v, resto, f"{ruta}/{k}")
    elif isinstance(dato, dict) and cabeza in dato:
        yield from valores_en(dato[cabeza], resto, f"{ruta}/{cabeza}")


def referencias_declaradas(el):
    """Solo los campos declarados como referencia; el texto libre que parezca id@version no cuenta."""
    for (tipo, ruta), destinos in DESTINOS.items():
        if tipo in ("*", el["tipo"]):
            for concreta, valor in valores_en(el, ruta.strip("/").split("/")):
                yield concreta, valor, destinos


# --------------------------------------------------------------------------
# Diagnósticos
# --------------------------------------------------------------------------

def clave_de(el):
    return f"{el['id']}@{el['version']}"


def clave_segura(el, indice):
    """Clave id@version si el elemento la tiene bien formada; si no, su posición en la lista."""
    if isinstance(el, dict) and isinstance(el.get("id"), str) and type(el.get("version")) is int:
        return clave_de(el)
    return f"elementos/{indice}"


def diagnosticos_esquema(doc):
    elementos = doc.get("elementos") if isinstance(doc, dict) else None
    elementos = elementos if isinstance(elementos, list) else []
    salida = []
    for e in VALIDADOR.iter_errors(doc):
        ruta = list(e.absolute_path)
        if len(ruta) >= 2 and ruta[0] == "elementos" and isinstance(ruta[1], int) and ruta[1] < len(elementos):
            lugar = "/".join([clave_segura(elementos[ruta[1]], ruta[1])] + [str(p) for p in ruta[2:]])
        else:
            lugar = "/".join(map(str, ruta))
        salida.append(Diagnostico("ESQUEMA", lugar, f"[{e.validator}] {e.message}"))
    return salida


def variables_de(modelo):
    return {v["id"]: v for v in modelo["contenido"].get("variables", [])}


def observables_de(fuente):
    return {o["id"] for o in fuente["contenido"].get("observables", [])}


def contratos(doc):
    """Devuelve (errores, avisos) de los contratos C1 a C3 y C12 a C15.
    Precondición: el documento es válido contra el esquema (ver validar)."""
    errores, avisos = [], []
    claves = {}
    versiones = {}
    for el in doc.get("elementos", []):
        clave = clave_de(el)
        if clave in claves:
            errores.append(Diagnostico("C1", clave, "id y versión repetidos"))
        claves[clave] = el
        versiones.setdefault(el["id"], []).append(el["version"])

    cadenas = {}
    for eid, vs in versiones.items():
        if sorted(vs) != list(range(1, len(vs) + 1)):
            errores.append(Diagnostico("C2", eid, f"versiones con huecos: {sorted(vs)}"))
        cadena = [claves[f"{eid}@{v}"] for v in sorted(set(vs))]
        cadenas[eid] = cadena
        tipos = [el["tipo"] for el in cadena]
        if len(set(tipos)) > 1:
            errores.append(Diagnostico("C2", eid, f"el tipo cambia entre versiones: {' -> '.join(tipos)}"))

    # C3: cada campo de referencia resuelve y apunta al tipo esperado.
    for clave, el in claves.items():
        for ruta, ref, destinos in referencias_declaradas(el):
            lugar = f"{clave}{ruta}"
            if ref not in claves:
                errores.append(Diagnostico("C3", lugar, f"referencia sin resolver {ref}"))
            elif destinos is not None and claves[ref]["tipo"] not in destinos:
                errores.append(Diagnostico(
                    "C3", lugar, f"{ref} es {claves[ref]['tipo']}, se esperaba {' o '.join(sorted(destinos))}"))

    def del_tipo(ref, tipo):
        el = claves.get(ref)
        return el if el and el["tipo"] == tipo else None

    for clave, el in claves.items():
        c = el["contenido"]
        # C12: identidad local de variables y observables.
        if el["tipo"] == "modelo":
            ids = [v["id"] for v in c.get("variables", [])]
            for repetido in sorted({i for i in ids if ids.count(i) > 1}):
                errores.append(Diagnostico("C12", clave, f"variable {repetido} repetida en el manifiesto"))
            for mec in c.get("mecanismos_declarados", []):
                for rol, vid in mec["roles"].items():
                    if vid not in ids:
                        errores.append(Diagnostico("C12", clave, f"rol {rol} de {mec['mecanismo']} apunta a {vid}, ausente del manifiesto"))
        if el["tipo"] == "fuente":
            ids = [o["id"] for o in c.get("observables", [])]
            for repetido in sorted({i for i in ids if ids.count(i) > 1}):
                errores.append(Diagnostico("C12", clave, f"observable {repetido} repetido"))
        if el["tipo"] == "cifra" and "variable" in c:
            m = del_tipo(c["variable"]["modelo_ref"], "modelo")
            if m and c["variable"]["variable_id"] not in variables_de(m):
                errores.append(Diagnostico("C12", clave, f"variable {c['variable']['variable_id']} ausente de {c['variable']['modelo_ref']}"))
        if el["tipo"] in ("cifra", "sistema_observacion") and "observable" in c:
            f = del_tipo(c["observable"]["fuente_ref"], "fuente")
            if f and c["observable"]["observable_id"] not in observables_de(f):
                errores.append(Diagnostico("C12", clave, f"observable {c['observable']['observable_id']} no declarado en {c['observable']['fuente_ref']}"))

        # C13: una cifra simulada se refiere al modelo de su corrida.
        if el["tipo"] == "cifra" and el["atributos"]["procedencia"]["tipo"] == "simulado" and "variable" in c:
            corrida = del_tipo(el["atributos"]["procedencia"].get("corrida_ref", ""), "corrida")
            # Si la corrida no apunta a un modelo, C3 ya lo reporta; C13 no lo repite.
            if corrida and del_tipo(corrida["contenido"]["modelo_ref"], "modelo") \
                    and corrida["contenido"]["modelo_ref"] != c["variable"]["modelo_ref"]:
                errores.append(Diagnostico(
                    "C13", clave,
                    f"la variable es de {c['variable']['modelo_ref']}, la corrida usó {corrida['contenido']['modelo_ref']}"))

        # C15 (cada versión): lo que no propone una persona entra activo y sin admitir.
        if el["tipo"] == "hipotesis" and el["autor"]["clase"] != "persona":
            if c["disposicion"] != "activa":
                errores.append(Diagnostico("C15", clave, f"disposición {c['disposicion']} registrada por {el['autor']['clase']}"))
            if el["admision"]["estado"] == "admitido":
                errores.append(Diagnostico("C15", clave, f"hipótesis admitida en una versión registrada por {el['autor']['clase']}"))

    for eid, cadena in cadenas.items():
        for previo, actual in zip(cadena, cadena[1:]):
            lugar = clave_de(actual)
            if previo["tipo"] != actual["tipo"]:
                continue
            # C14: una variable conserva su tipo entre versiones del mismo modelo.
            if actual["tipo"] == "modelo":
                antes, ahora = variables_de(previo), variables_de(actual)
                for vid in sorted(antes.keys() & ahora.keys()):
                    if antes[vid]["tipo"] != ahora[vid]["tipo"]:
                        errores.append(Diagnostico("C14", lugar, f"{vid} cambió de {antes[vid]['tipo']} a {ahora[vid]['tipo']}; necesita un id nuevo"))
                    elif antes[vid].get("unidad") != ahora[vid].get("unidad"):
                        avisos.append(Diagnostico("C14", lugar, f"{vid} cambió de unidad; revisar si sigue siendo la misma variable"))
            # C15 (entre versiones): solo una persona cambia la disposición.
            if actual["tipo"] == "hipotesis":
                if actual["contenido"]["disposicion"] != previo["contenido"]["disposicion"] and actual["autor"]["clase"] != "persona":
                    errores.append(Diagnostico("C15", lugar, f"cambio de disposición registrado por {actual['autor']['clase']}"))
    return errores, avisos


def validar(doc):
    """Validación en dos fases. Los contratos suponen un documento válido contra el esquema,
    así que solo se evalúan si el esquema no dio errores. Una entrada mal formada produce
    diagnósticos ESQUEMA, nunca una excepción."""
    errores = diagnosticos_esquema(doc)
    if errores:
        return errores
    return contratos(doc)[0]


# --------------------------------------------------------------------------
# Pruebas
# --------------------------------------------------------------------------

def buscar(doc, clave):
    eid, v = clave.split("@")
    return next(e for e in doc["elementos"] if e["id"] == eid and e["version"] == int(v))


def nueva_version(doc, clave, autor=None, **contenido):
    el = copy.deepcopy(buscar(doc, clave))
    el["version"] += 1
    el["contenido"].update(contenido)
    if autor:
        el["autor"] = autor
    doc["elementos"].append(el)
    return el


PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "gemma-4-26b"}


def evaluacion(eid, hipotesis_ref, dimension, estado, autor, base=None):
    contenido = {"hipotesis_ref": hipotesis_ref, "dimension": dimension, "estado": estado}
    if base:
        contenido["base_refs"] = base
    return {
        "id": eid, "version": 1, "tipo": "evaluacion_hipotesis", "registrado_en": "2026-12-07T11:00:00Z",
        "autor": autor, "motivo": "Prueba",
        "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                      "soporte": {"estado": "NO_APLICA"}},
        "admision": {"estado": "solo_registro"}, "contenido": contenido,
    }


def hipotesis_llm(disposicion="activa", admision="pendiente"):
    return {
        "id": "hip-caja", "version": 1, "tipo": "hipotesis", "registrado_en": "2026-12-07T11:00:00Z",
        "autor": LLM, "motivo": "Hipótesis propuesta por la función proponente",
        "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                      "soporte": {"estado": "ASSUMED"}},
        "admision": {"estado": admision},
        "contenido": {"enunciado": "La caja limita el servicio en hora pico", "disposicion": disposicion},
    }


def m(fn):
    """Envuelve una mutación para aplicarla sobre una copia."""
    def aplicar(base):
        d = copy.deepcopy(base)
        fn(d)
        return d
    return aplicar


def _set(clave, ruta, valor):
    def fn(d):
        obj = buscar(d, clave)
        *camino, ultimo = ruta
        for p in camino:
            obj = obj[p]
        obj[ultimo] = valor
    return fn


def _del(clave, ruta):
    def fn(d):
        obj = buscar(d, clave)
        *camino, ultimo = ruta
        for p in camino:
            obj = obj[p]
        del obj[ultimo]
    return fn


def _todo(*fns):
    def fn(d):
        for f in fns:
            f(d)
    return fn


CIFRA = "cifra-cola-h1@1"

NEGATIVAS = [
    ("Valor ficticio marcado como EVIDENCED",
     _set("sup-llegadas@1", ["atributos", "soporte", "estado"], "EVIDENCED"),
     [("ESQUEMA", "sup-llegadas@1/atributos/soporte/estado", "[not]")]),
    ("Rechazo sin motivo",
     _del("mod-b1@1", ["admision", "motivo"]),
     [("ESQUEMA", "mod-b1@1/admision", "'motivo' is a required property")]),
    ("Cifra simulada sin corrida",
     _del(CIFRA, ["atributos", "procedencia", "corrida_ref"]),
     [("ESQUEMA", f"{CIFRA}/atributos/procedencia", "'corrida_ref' is a required property")]),
    ("Cifra simulada con soporte distinto de SIMULATED",
     _todo(_set(CIFRA, ["atributos", "incertidumbre"], {"forma": "puntual"}),
           _set(CIFRA, ["atributos", "soporte", "estado"], "EVIDENCED")),
     [("ESQUEMA", f"{CIFRA}/atributos/soporte/estado", "'SIMULATED' was expected")]),
    ("Cifra sin escenario",
     _del(CIFRA, ["contenido", "escenario"]),
     [("ESQUEMA", f"{CIFRA}/contenido", "'escenario' is a required property")]),
    ("Experimento de campo sin revisión ética declarada",
     _del("exp-redistribuir@1", ["contenido", "revision_etica"]),
     [("ESQUEMA", "exp-redistribuir@1/contenido", "'revision_etica' is a required property")]),
    ("Predicción sellada sin sello",
     _del("pred-h1@1", ["contenido", "sello_sha256"]),
     [("ESQUEMA", "pred-h1@1/contenido", "'sello_sha256' is a required property")]),
    ("Sistema de observación sin limitaciones",
     _set("obs-pos-demanda@1", ["contenido", "limitaciones"], []),
     [("ESQUEMA", "obs-pos-demanda@1/contenido/limitaciones", "[minItems]")]),
    ("Función LLM sin modelo identificado",
     _del("mod-b1@1", ["autor", "modelo_llm"]),
     [("ESQUEMA", "mod-b1@1/autor", "'modelo_llm' is a required property")]),
    ("Hueco en la cadena de versiones",
     _set("fp-colas@2", ["version"], 3),
     [("C2", "fp-colas", "versiones con huecos"),
      ("C3", "mod-b1@1/atributos/procedencia/derivado_de/1", "sin resolver fp-colas@2")]),
    ("Una identidad lógica cambia de tipo entre versiones",
     lambda d: d["elementos"].append(dict(copy.deepcopy(buscar(d, "fs-cafeteria@1")), id="fp-colas", version=3, tipo="ficha_sistema")),
     [("C2", "fp-colas", "el tipo cambia entre versiones: ficha_problema -> ficha_problema -> ficha_sistema")]),
    ("Referencia sin resolver",
     lambda d: buscar(d, "just-cifra-h1@1")["contenido"]["antecedentes"].append("no-existe@1"),
     [("C3", "just-cifra-h1@1/contenido/antecedentes/3", "sin resolver no-existe@1")]),
    ("Corrida cuyo modelo_ref apunta a una hipótesis",
     _set("corr-h1-base@1", ["contenido", "modelo_ref"], "hip-maquina@1"),
     [("C3", "corr-h1-base@1/contenido/modelo_ref", "es hipotesis, se esperaba modelo")]),
    ("Cifra sobre una variable que no está en el manifiesto",
     _set(CIFRA, ["contenido", "variable", "variable_id"], "var_inexistente"),
     [("C12", CIFRA, "variable var_inexistente ausente de mod-h1@1")]),
    ("Cifra simulada sobre un modelo distinto del de su corrida",
     _set(CIFRA, ["contenido", "variable"], {"modelo_ref": "mod-h2@1", "variable_id": "var_backlog"}),
     [("C13", CIFRA, "la variable es de mod-h2@1, la corrida usó mod-h1@1")]),
    ("Cifra simulada referida a un fenómeno y no a una variable",
     _todo(_del(CIFRA, ["contenido", "variable"]),
           _set(CIFRA, ["contenido", "fenomeno_ref"], "fen-pedidos-pendientes@1")),
     [("ESQUEMA", f"{CIFRA}/contenido", "'variable' is a required property")]),
    ("Cifra referida a la vez a una variable y a un fenómeno",
     _set(CIFRA, ["contenido", "fenomeno_ref"], "fen-pedidos-pendientes@1"),
     [("ESQUEMA", f"{CIFRA}/contenido", "[oneOf]")]),
    ("Sistema de observación con un observable no declarado en la fuente",
     _set("obs-pos-demanda@1", ["contenido", "observable", "observable_id"], "pedidos_sin_entregar"),
     [("C12", "obs-pos-demanda@1", "observable pedidos_sin_entregar no declarado en fuente-pos@1")]),
    ("Variable repetida en el manifiesto",
     lambda d: buscar(d, "mod-h1@1")["contenido"]["variables"].append(copy.deepcopy(buscar(d, "mod-h1@1")["contenido"]["variables"][0])),
     [("C12", "mod-h1@1", "variable var_cola repetida")]),
    ("Rol de mecanismo que apunta a una variable inexistente",
     lambda d: buscar(d, "mod-h1@1")["contenido"]["mecanismos_declarados"][0]["roles"].update(salida="var_inexistente"),
     [("C12", "mod-h1@1", "rol salida de bathtub apunta a var_inexistente")]),
    ("Variable que cambia de tipo entre versiones con el mismo id",
     lambda d: buscar(d, "mod-h1@2")["contenido"]["variables"][0].update(tipo="auxiliar"),
     [("C14", "mod-h1@2", "var_cola cambió de stock a auxiliar")]),
    ("Hipótesis con el atributo único estado_vida",
     _set("hip-maquina@1", ["contenido", "estado_vida"], "viva"),
     [("ESQUEMA", "hip-maquina@1/contenido", "'estado_vida' was unexpected")]),
    ("Soporte lógico declarado por una persona",
     lambda d: d["elementos"].append(evaluacion("eval-x", "hip-maquina@1", "logica", "no_evaluado", PERSONA)),
     [("ESQUEMA", "eval-x@1/autor/clase", "'motor' was expected")]),
    ("Soporte empírico declarado por una función LLM",
     _set("eval-h1-empirica@1", ["autor"], dict(LLM, id="critico", funcion="critico")),
     [("ESQUEMA", "eval-h1-empirica@1/autor/clase", "is not one of ['motor', 'persona']")]),
    ("Estado empírico en la dimensión lógica",
     lambda d: d["elementos"].append(evaluacion("eval-x", "hip-maquina@1", "logica", "contradicho",
                                                {"clase": "motor", "id": "atms"}, ["fuente-pos@1"])),
     [("ESQUEMA", "eval-x@1/contenido/estado", "is not one of ['con_soporte', 'sin_soporte', 'incompatible', 'no_evaluado']")]),
    ("Evaluación empírica sin la evidencia en que se basa",
     _todo(_set("eval-h1-empirica@1", ["contenido", "estado"], "contradicho"),
           _del("eval-h1-empirica@1", ["contenido", "base_refs"])),
     [("ESQUEMA", "eval-h1-empirica@1/contenido", "'base_refs' is a required property")]),
    ("Función LLM suspende una hipótesis en una versión nueva",
     lambda d: nueva_version(d, "hip-maquina@1", autor=LLM, disposicion="suspendida"),
     [("C15", "hip-maquina@2", "disposición suspendida registrada por funcion_llm"),
      ("C15", "hip-maquina@2", "cambio de disposición registrado por funcion_llm"),
      ("C15", "hip-maquina@2", "hipótesis admitida en una versión registrada por funcion_llm")]),
    ("Función LLM propone una hipótesis ya archivada",
     lambda d: d["elementos"].append(hipotesis_llm(disposicion="archivada")),
     [("C15", "hip-caja@1", "disposición archivada registrada por funcion_llm")]),
    ("Función LLM propone una hipótesis ya admitida",
     lambda d: d["elementos"].append(dict(hipotesis_llm(), admision={
         "estado": "admitido", "verificaciones": [{"garantia": "integridad", "verificador": "x", "resultado": "pasa"}]})),
     [("C15", "hip-caja@1", "hipótesis admitida en una versión registrada por funcion_llm")]),
    ("Función LLM reactiva una hipótesis suspendida por una persona",
     _todo(lambda d: nueva_version(d, "hip-maquina@1", autor=PERSONA, disposicion="suspendida"),
           lambda d: nueva_version(d, "hip-maquina@2", autor=LLM, disposicion="activa").update(admision={"estado": "pendiente"})),
     [("C15", "hip-maquina@3", "cambio de disposición registrado por funcion_llm")]),
]

POSITIVAS = [
    ("Renombrar una variable conservando su id",
     lambda d: nueva_version(d, "mod-h1@2", autor=None).__setitem__(
         "contenido", dict(buscar(d, "mod-h1@2")["contenido"],
                           variables=[dict(v, nombre="backlog_h1") if v["id"] == "var_cola" else v
                                      for v in buscar(d, "mod-h1@2")["contenido"]["variables"]])),
     []),
    ("Cambio de unidad de una variable: aviso, no error",
     lambda d: nueva_version(d, "mod-h1@2", autor=None).__setitem__(
         "contenido", dict(buscar(d, "mod-h1@2")["contenido"],
                           variables=[dict(v, unidad="min") if v["id"] == "var_tprep" else v
                                      for v in buscar(d, "mod-h1@2")["contenido"]["variables"]])),
     [("C14", "mod-h1@3", "var_tprep cambió de unidad")]),
    ("Una persona suspende una hipótesis y después la reactiva",
     _todo(lambda d: nueva_version(d, "hip-maquina@1", autor=PERSONA, disposicion="suspendida"),
           lambda d: nueva_version(d, "hip-maquina@2", autor=PERSONA, disposicion="activa")),
     []),
    ("Una función LLM propone una hipótesis activa pendiente de admisión",
     lambda d: d["elementos"].append(hipotesis_llm()),
     []),
    ("Evaluación empírica de una versión nueva de la hipótesis",
     _todo(lambda d: nueva_version(d, "hip-maquina@1", autor=PERSONA, enunciado="La lanza de vapor limita el servicio en hora pico"),
           lambda d: d["elementos"].append(evaluacion("eval-h1v2-empirica", "hip-maquina@2", "empirica", "insuficiente",
                                                      PERSONA, ["fuente-pos@1"]))),
     []),
    ("El ATMS registra una evaluación lógica no evaluada",
     lambda d: d["elementos"].append(evaluacion("eval-h1-logica", "hip-maquina@1", "logica", "no_evaluado",
                                                {"clase": "motor", "id": "atms"})),
     []),
    ("Texto libre con forma id@version no se trata como referencia",
     _todo(_set("dec-experimento@1", ["motivo"], "Ver la discusión con no-existe@9 y mod-h1@1"),
           _set("eval-h1-empirica@1", ["contenido", "nota"], "Comparar con hip-inexistente@4")),
     []),
    ("Cifra observada referida a un observable",
     lambda d: d["elementos"].append({
         "id": "cifra-pos-pico", "version": 1, "tipo": "cifra", "registrado_en": "2026-12-07T11:00:00Z",
         "autor": PERSONA, "motivo": "Lectura de la fuente",
         "atributos": {"procedencia": {"tipo": "extraido", "fuente_ref": "fuente-pos@1", "ubicacion": {"campo": "tickets_por_minuto"}},
                       "incertidumbre": {"forma": "puntual"}, "soporte": {"estado": "EVIDENCED"}},
         "admision": {"estado": "solo_registro"},
         "contenido": {"valor": 3, "unidad": "tickets/minuto", "observable": {"fuente_ref": "fuente-pos@1", "observable_id": "tickets_por_minuto"},
                       "escenario": "observado", "periodo": {"inicio": 15, "fin": 30, "unidad_tiempo": "minuto"},
                       "estadistico": "maximo"}}),
     []),
]


def _elementos_con(fn):
    def aplicar(base):
        d = copy.deepcopy(base)
        fn(d)
        return d
    return aplicar


# Entradas mal formadas: deben producir solo diagnósticos ESQUEMA, sin excepciones.
ROBUSTEZ = [
    ("Documento que no es un objeto", lambda base: []),
    ("Documento de texto", lambda base: "expediente"),
    ("Documento vacío", lambda base: {}),
    ("elementos no es una lista", _elementos_con(lambda d: d.__setitem__("elementos", "x"))),
    ("Elementos que no son objetos", _elementos_con(lambda d: d["elementos"].extend([1, None, "a@1"]))),
    ("Elemento sin id", _elementos_con(lambda d: d["elementos"][0].pop("id"))),
    ("Versión como texto", _elementos_con(lambda d: d["elementos"][0].__setitem__("version", "1"))),
    ("Tipo desconocido", _elementos_con(lambda d: d["elementos"][0].__setitem__("tipo", "otro"))),
    ("Contenido que no es un objeto", _elementos_con(lambda d: d["elementos"][0].__setitem__("contenido", []))),
    ("Elemento sin atributos ni admisión", _elementos_con(lambda d: [d["elementos"][0].pop(k) for k in ("atributos", "admision")])),
    ("Variable de cifra escrita como texto", _elementos_con(lambda d: buscar(d, CIFRA)["contenido"].__setitem__("variable", "mod-h1@1"))),
    ("Hipótesis sin disposición", _elementos_con(lambda d: buscar(d, "hip-maquina@1")["contenido"].pop("disposicion"))),
    ("Referencias numéricas en derivado_de", _elementos_con(lambda d: buscar(d, "mod-h1@1")["atributos"]["procedencia"].__setitem__("derivado_de", [1, 2]))),
    ("Manifiesto de variables con entradas que no son objetos", _elementos_con(lambda d: buscar(d, "mod-h1@1")["contenido"]["variables"].append("var_x"))),
    ("Id repetido y elemento mal formado a la vez", _elementos_con(lambda d: d["elementos"].extend([copy.deepcopy(d["elementos"][0]), {"id": "x"}]))),
]


def coincide(diag, esperado):
    codigo, lugar, mensaje = esperado
    return diag.codigo == codigo and diag.lugar == lugar and mensaje in diag.mensaje


def comparar(obtenidos, esperados):
    """Exige que cada diagnóstico obtenido corresponda a uno esperado y viceversa."""
    sobrantes = [d for d in obtenidos if not any(coincide(d, e) for e in esperados)]
    faltantes = [e for e in esperados if not any(coincide(d, e) for d in obtenidos)]
    return sobrantes, faltantes


def main():
    fallos = 0
    incoherencias = coherencia_destinos()
    if incoherencias:
        print("FALLA tabla de destinos frente al esquema")
        for i in incoherencias:
            print(f"  {i}")
        sys.exit(1)
    print(f"OK    tabla de destinos: {len(DESTINOS)} campos de referencia, coinciden con el esquema")

    for ruta in sorted((RAIZ / "examples").glob("*.json")):
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        errores = validar(doc)
        if errores:
            fallos += 1
            print(f"FALLA {ruta.name}")
            for e in errores:
                print(f"  {e.codigo} {e.lugar}: {e.mensaje}")
            continue
        print(f"OK    {ruta.name}: {len(doc['elementos'])} elementos")
        for aviso in contratos(doc)[1]:
            print(f"AVISO {aviso.codigo} {aviso.lugar}: {aviso.mensaje}")

        for nombre, mutacion, esperados in NEGATIVAS:
            sobrantes, faltantes = comparar(validar(m(mutacion)(doc)), esperados)
            if sobrantes or faltantes:
                fallos += 1
                print(f"FALLA negativa: {nombre}")
                for d in sobrantes:
                    print(f"  inesperado {d.codigo} {d.lugar}: {d.mensaje}")
                for e in faltantes:
                    print(f"  faltó {e}")
            else:
                print(f"OK    negativa: {nombre}")

        for nombre, construir in ROBUSTEZ:
            try:
                diagnosticos = validar(construir(doc))
            except Exception as exc:  # noqa: BLE001 - la prueba consiste en que no ocurra
                fallos += 1
                print(f"FALLA robustez: {nombre}: excepción {type(exc).__name__}: {exc}")
                continue
            if not diagnosticos or any(d.codigo != "ESQUEMA" for d in diagnosticos):
                fallos += 1
                print(f"FALLA robustez: {nombre}: se esperaban solo diagnósticos ESQUEMA, hubo {diagnosticos[:3]}")
            else:
                print(f"OK    robustez: {nombre}")

        for nombre, mutacion, avisos_esperados in POSITIVAS:
            mutado = m(mutacion)(doc)
            errores = validar(mutado)
            sobrantes, faltantes = comparar(contratos(mutado)[1], avisos_esperados)
            if errores or sobrantes or faltantes:
                fallos += 1
                print(f"FALLA positiva: {nombre}")
                for d in errores:
                    print(f"  error {d.codigo} {d.lugar}: {d.mensaje}")
                for d in sobrantes:
                    print(f"  aviso inesperado {d.codigo} {d.lugar}: {d.mensaje}")
                for e in faltantes:
                    print(f"  faltó el aviso {e}")
            else:
                print(f"OK    positiva: {nombre}")
    print(f"{'FALLAS: ' + str(fallos) if fallos else 'Todo correcto'}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
