"""Validación estructural del expediente: esquema v0.4.0 (acepta expedientes creados con 0.2.0, 0.3.0 y 0.3.1)
y contratos C1 a C3, C12 a C15, C19, la referencia de una adjudicación a un compromiso (SPEC-008) y el sello
e identidad de una lectura (SPEC-009, C23a).

Cada diagnóstico es (código, lugar, mensaje).
"""
import hashlib
import json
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


def canonico(obj) -> bytes:
    """Forma canónica de un JSON: claves ordenadas, sin espacios, UTF-8. Base de la cadena y de los sellos."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sello_valido(cuerpo: dict) -> bool:
    """SPEC-009: la huella de una lectura es el sha256 de su forma canónica sin el campo huella."""
    sin = {k: v for k, v in cuerpo.items() if k != "huella"}
    return cuerpo.get("huella") == hashlib.sha256(canonico(sin)).hexdigest()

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
    # Esquema 0.3.0 (SPEC-008).
    ("adjudicacion", "/contenido/compromiso_ref"): {"decision"},
    ("adjudicacion", "/contenido/origenes/*/fuente_ref"): {"fuente"},
    # Esquema 0.3.1 (SPEC-008 0.2.3): premisas de una hipótesis en la justificación matemática.
    ("decision", "/contenido/alcance/premisas_requeridas/*/ambito/hipotesis/*"): {"hipotesis"},
    # Esquema 0.4.0 (SPEC-009 T2/D1).
    ("solicitud_lectura", "/contenido/contrato_ref"): {"contrato_proyeccion"},
    ("solicitud_lectura", "/contenido/proyeccion_ref"): {"proyeccion"},
    ("lectura", "/contenido/contrato_ref"): {"contrato_proyeccion"},
    ("lectura", "/contenido/solicitud_ref"): {"solicitud_lectura"},
    ("proyeccion", "/contenido/contrato_ref"): {"contrato_proyeccion"},
    ("proyeccion", "/contenido/solicitud_refs/*"): {"solicitud_lectura"},
    ("proyeccion", "/contenido/lectura_refs/*"): {"lectura"},
}
for _e in ("E1", "E2", "E3", "E4", "E5", "E6", "E7"):
    DESTINOS[("adjudicacion", f"/contenido/evaluaciones/{_e}/base_refs/*")] = CUALQUIERA
    DESTINOS[("adjudicacion", f"/contenido/evaluaciones/{_e}/favorece")] = {"hipotesis"}
    DESTINOS[("adjudicacion", f"/contenido/evaluaciones/{_e}/testigos_indistinguibles/*")] = {"modelo"}
    DESTINOS[("adjudicacion", f"/contenido/evaluaciones/{_e}/testigos_no_excluidos/*")] = {"modelo"}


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
    """Devuelve (errores, avisos) de los contratos C1 a C3, C12 a C15, C19, SPEC008-COMPROMISO y C23a.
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

        # C19 (0.3.0): los valores alcanzados de un intervalo están dentro de sus cotas.
        inc = el["atributos"]["incertidumbre"]
        fuera = [v for v in inc.get("valores_alcanzados", []) if not inc["minimo"] <= v <= inc["maximo"]]
        if fuera:
            errores.append(Diagnostico("C19", clave, f"valores alcanzados fuera de [{inc['minimo']}, {inc['maximo']}]: {fuera}"))

        # SPEC-008: una adjudicación cita una decisión de clase compromiso.
        if el["tipo"] == "adjudicacion":
            dec = del_tipo(c["compromiso_ref"], "decision")
            if dec and dec["contenido"]["clase"] != "compromiso":
                errores.append(Diagnostico("SPEC008-COMPROMISO", clave,
                                           f"{c['compromiso_ref']} es una decisión de clase {dec['contenido']['clase']}, no un compromiso"))

        # C23a (SPEC-009, esquema 0.4.0): una lectura conserva su sello y su identidad es la del elemento.
        if el["tipo"] == "lectura":
            if c["cuerpo"]["id"] != el["id"]:
                errores.append(Diagnostico("SPEC009-IDENTIDAD", clave, f"el cuerpo se identifica como {c['cuerpo']['id']!r}"))
            if not sello_valido(c["cuerpo"]):
                errores.append(Diagnostico("SPEC009-SELLO", clave, "la huella no corresponde al cuerpo de la lectura"))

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
