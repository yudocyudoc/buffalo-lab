"""Valida los ejemplos contra el esquema y ejecuta las pruebas del validador.

Uso: python scripts/validate.py
Requiere: jsonschema >= 4.18

Las pruebas negativas exigen exactamente los diagnósticos previstos; las positivas exigen que
no haya ninguno; las de robustez exigen que una entrada mal formada produzca diagnósticos y no
una excepción.
"""
import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from buffalo_lab.validacion import (  # noqa: E402
    DESTINOS, RAIZ, coherencia_destinos, contratos, validar,
)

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
    ("Esquema 0.2.0: cifra puntual sin valor",
     _del(CIFRA, ["contenido", "valor"]),
     [("ESQUEMA", f"{CIFRA}/contenido", "'valor' is a required property")]),
    ("Esquema 0.2.0: artefacto de una decisión sin hash",
     _set("dec-experimento@1", ["contenido", "artefacto"], {"localizador": "artefactos/plan.json"}),
     [("ESQUEMA", "dec-experimento@1/contenido/artefacto", "'sha256' is a required property")]),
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


ENVOLVENTE = {
    "id": "cifra-envolvente-h1", "version": 1, "tipo": "cifra", "registrado_en": "2026-12-07T11:05:00Z",
    "autor": {"clase": "motor", "id": "analisis"}, "motivo": "Envolvente de un plan",
    "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": ["corr-h1-base@1"]},
                  "incertidumbre": {"forma": "intervalo", "minimo": 0, "maximo": 4,
                                    "descripcion": "Envolvente condicionada a los escenarios del plan; no es un intervalo de confianza."},
                  "soporte": {"estado": "SIMULATED"}},
    "admision": {"estado": "solo_registro"},
    "contenido": {"unidad": "pedidos", "variable": {"modelo_ref": "mod-h1@1", "variable_id": "var_cola"},
                  "escenario": "MAQ-menos-REF", "periodo": {"inicio": 0, "fin": 59, "unidad_tiempo": "minuto"},
                  "estadistico": "final"}}

POSITIVAS += [
    ("Esquema 0.2.0: cifra de intervalo sin valor central",
     lambda d: d["elementos"].append(copy.deepcopy(ENVOLVENTE)), []),
    ("Esquema 0.2.0: decisión con artefacto estructurado",
     _set("dec-experimento@1", ["contenido", "artefacto"],
          {"localizador": "artefactos/" + "a" * 64, "sha256": "a" * 64, "formato": "json"}), []),
]


# --------------------------------------------------------------------------
# Esquema 0.3.0 (SPEC-008): compromiso, adjudicación y valores alcanzados
# --------------------------------------------------------------------------

ADJUDICADOR = {"clase": "motor", "id": "adjudicacion"}
SIN_ATRIBUTOS = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                 "soporte": {"estado": "NO_APLICA"}}


def compromiso(eid="dec-compromiso", **contenido):
    c = {"clase": "compromiso", "enunciado": "Compromiso científico de prueba",
         "justificacion": "Declarar afirmaciones con alcance antes de adjudicar",
         "artefacto": {"localizador": "artefactos/" + "b" * 64, "sha256": "b" * 64, "formato": "json"}}
    c.update(contenido)
    return {"id": eid, "version": 1, "tipo": "decision", "registrado_en": "2026-12-07T11:10:00Z",
            "autor": PERSONA, "motivo": "Compromiso",
            "atributos": dict(SIN_ATRIBUTOS, procedencia={"tipo": "derivado",
                                                          "derivado_de": ["hip-maquina@1", "fuente-pos@1"]}),
            "admision": {"estado": "admitido", "verificaciones": [
                {"garantia": "especificacion", "verificador": "confirmacion_persona", "resultado": "pasa"}]},
            "contenido": c}


def adjudicacion(eid="adj-1", compromiso_ref="dec-compromiso@1", **contenido):
    evals = {f"E{i}": {"estado": "fuera_de_alcance", "uso_autorizado": "empirico_autenticado"} for i in range(1, 8)}
    evals["E1"] = {"estado": "cumple", "uso_autorizado": "empirico_autenticado", "base_refs": ["fuente-pos@1"],
                   "nota": "Huella del custodio"}
    c = {"compromiso_ref": compromiso_ref, "afirmacion_id": "af-1", "evaluaciones": evals,
         "origenes": [{"fuente_ref": "fuente-pos@1", "origen": "empirico"}]}
    c.update(contenido)
    return {"id": eid, "version": 1, "tipo": "adjudicacion", "registrado_en": "2026-12-07T11:20:00Z",
            "autor": ADJUDICADOR, "motivo": "Adjudicación de prueba", "atributos": copy.deepcopy(SIN_ATRIBUTOS),
            "admision": {"estado": "solo_registro"}, "contenido": c}


def _con_adjudicacion(adj=None, comp=None):
    def fn(d):
        d["elementos"].append(comp or compromiso())
        d["elementos"].append(adj or adjudicacion())
    return fn


def _evaluacion(adj, clave, **campos):
    adj["contenido"]["evaluaciones"][clave] = dict(campos)
    return adj


def _envolvente(**incertidumbre):
    def fn(d):
        el = copy.deepcopy(ENVOLVENTE)
        el["atributos"]["incertidumbre"].update(incertidumbre)
        d["elementos"].append(el)
    return fn


NEGATIVAS += [
    ("Esquema 0.3.0: versión de esquema desconocida",
     lambda d: d.__setitem__("version_esquema", "0.5.0"),
     [("ESQUEMA", "version_esquema", "is not one of ['0.2.0', '0.3.0', '0.3.1', '0.4.0']")]),
    ("Esquema 0.3.0: compromiso sin artefacto",
     lambda d: d["elementos"].append(dict(compromiso(), contenido={
         k: v for k, v in compromiso()["contenido"].items() if k != "artefacto"})),
     [("ESQUEMA", "dec-compromiso@1/contenido", "'artefacto' is a required property")]),
    ("Esquema 0.3.0: adjudicación con un estado fuera del vocabulario",
     _con_adjudicacion(_evaluacion(adjudicacion(), "E4", estado="discriminante", uso_autorizado="empirico_autenticado")),
     [("ESQUEMA", "adj-1@1/contenido/evaluaciones/E4/estado", "'discriminante' is not one of")]),
    ("Esquema 0.3.0: adjudicación sin una de las siete evaluaciones",
     _con_adjudicacion((lambda a: (a["contenido"]["evaluaciones"].pop("E7"), a)[1])(adjudicacion())),
     [("ESQUEMA", "adj-1@1/contenido/evaluaciones", "'E7' is a required property")]),
    ("Esquema 0.3.0: evaluación no_evaluado sin nota",
     _con_adjudicacion(_evaluacion(adjudicacion(), "E2", estado="no_evaluado", uso_autorizado="ninguno")),
     [("ESQUEMA", "adj-1@1/contenido/evaluaciones/E2", "'nota' is a required property")]),
    ("Esquema 0.3.0: dominio vacío con una realización compatible",
     _con_adjudicacion(adjudicacion(dominio_compatible_vacio=True, realizacion_compatible=True)),
     [("ESQUEMA", "adj-1@1/contenido/realizacion_compatible", "False was expected")]),
    ("Esquema 0.3.0: adjudicación que cita una decisión que no es un compromiso",
     _con_adjudicacion(adjudicacion(compromiso_ref="dec-experimento@1")),
     [("SPEC008-COMPROMISO", "adj-1@1", "dec-experimento@1 es una decisión de clase")]),
    ("Esquema 0.3.0: adjudicación que favorece un modelo en lugar de una hipótesis",
     _con_adjudicacion(_evaluacion(adjudicacion(), "E6", estado="cumple", uso_autorizado="empirico_autenticado",
                                   favorece="mod-h1@1", alcance="preferencia_condicionada")),
     [("C3", "adj-1@1/contenido/evaluaciones/E6/favorece", "es modelo, se esperaba hipotesis")]),
    ("Esquema 0.3.0: valores alcanzados con forma distinta de intervalo",
     lambda d: buscar(d, "sup-llegadas@1")["atributos"]["incertidumbre"].__setitem__("valores_alcanzados", [1, 2]),
     [("ESQUEMA", "sup-llegadas@1/atributos/incertidumbre/forma", "'intervalo' was expected")]),
    ("Esquema 0.3.0: valores alcanzados fuera del intervalo",
     _envolvente(valores_alcanzados=[0, 2, 5]),
     [("C19", "cifra-envolvente-h1@1", "valores alcanzados fuera de [0, 4]: [5]")]),
]

POSITIVAS_030 = [
    ("Esquema 0.3.0: expediente con cabecera 0.3.0",
     lambda d: d.__setitem__("version_esquema", "0.3.0"), []),
    ("Esquema 0.3.0: compromiso y adjudicación mínima",
     _con_adjudicacion(), []),
    ("Esquema 0.3.0: adjudicación con dominio vacío y campos estructurados de E5 y E6",
     _con_adjudicacion(_evaluacion(_evaluacion(adjudicacion(dominio_compatible_vacio=True, rival_compatible=False,
                                                            realizacion_compatible=False,
                                                            sin_supervivientes_en_busqueda_incompleta=False),
                                               "E6", estado="no_cumple", uso_autorizado="diagnostico_matematico",
                                               nota="familia declarada sin realización compatible"),
                                   "E5", estado="parcial", uso_autorizado="diagnostico_matematico",
                                   testigos_no_excluidos=["mod-h2@1"])), []),
    ("Esquema 0.3.0: envolvente con sus valores alcanzados",
     _envolvente(valores_alcanzados=[0, 1, 4]), []),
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




# --------------------------------------------------------------------------
# Esquema 0.3.1 (SPEC-008 0.2.3): justificación matemática con alcance estructurado
# --------------------------------------------------------------------------

ALCANCE_G05 = {"predicado": {"brazo": "referencia", "agregado": "pendientes_final", "operador": ">", "valor": 0},
               "premisas_requeridas": [{"premisa": "contexto_comun.entradas_identicas_entre_brazos", "ambito": "familia"},
                                       {"premisa": "Aumento efectivo de capacidad", "ambito": {"hipotesis": ["hip-maquina@1"]}}],
               "caracter": "necesaria", "conclusion": {"via": "E3", "objeto": "entregados_total"}}


def justificacion_matematica(eid="dec-just", **cambios):
    c = {"clase": "justificacion_matematica", "enunciado": "Bajo sus premisas, Δentregados_total = q_ref − q_int",
         "justificacion": "Anexo de trazabilidad, sección 4", "alcance": copy.deepcopy(ALCANCE_G05)}
    c.update(cambios)
    return {"id": eid, "version": 1, "tipo": "decision", "registrado_en": "2026-12-07T11:05:00Z",
            "autor": PERSONA, "motivo": "Justificación matemática de una condición informativa",
            "atributos": copy.deepcopy(SIN_ATRIBUTOS), "admision": {"estado": "admitido", "verificaciones": [
                {"garantia": "especificacion", "verificador": "confirmacion_persona", "resultado": "pasa"}]},
            "contenido": c}


def _sin(d, *claves):
    for k in claves:
        d.pop(k)
    return d


NEGATIVAS += [
    ("Esquema 0.3.1: justificación matemática sin alcance",
     lambda d: d["elementos"].append(dict(justificacion_matematica(), contenido=_sin(justificacion_matematica()["contenido"], "alcance"))),
     [("ESQUEMA", "dec-just@1/contenido", "'alcance' is a required property")]),
    ("Esquema 0.3.1: alcance en una decisión de otra clase",
     lambda d: d["elementos"].append(justificacion_matematica(clase="otra")),
     [("ESQUEMA", "dec-just@1/contenido", "should not be valid")]),
    ("Esquema 0.3.1: justificación matemática con un carácter fuera del vocabulario",
     lambda d: d["elementos"].append(justificacion_matematica(alcance=dict(ALCANCE_G05, caracter="probable"))),
     [("ESQUEMA", "dec-just@1/contenido/alcance/caracter", "'probable' is not one of")]),
]

POSITIVAS_031 = [
    ("Esquema 0.3.1: expediente con cabecera 0.3.1",
     lambda d: d.__setitem__("version_esquema", "0.3.1"), []),
    ("Esquema 0.3.1: justificación matemática con alcance estructurado",
     lambda d: d["elementos"].append(justificacion_matematica()), []),
]

POSITIVAS += POSITIVAS_030 + POSITIVAS_031


# --------------------------------------------------------------------------
# Esquema 0.4.0 (SPEC-009 T2/D1, SPEC-001 0.3.3): contrato_proyeccion, solicitud_lectura, lectura y proyeccion
# --------------------------------------------------------------------------

_T2 = []


def elementos_t2():
    """Los elementos de un recorrido §7 registrado (contrato, dos proyecciones, solicitud y lectura)."""
    if not _T2:
        import tempfile
        from buffalo_lab.registro_proyeccion import recorrido
        from buffalo_lab.registro import Registro
        contrato = json.loads((RAIZ / "tests" / "t2" / "caso_banco_material.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            recorrido(Path(tmp) / "exp", contrato, "A1")
            _T2.extend(Registro.abrir(Path(tmp) / "exp").documento()["elementos"])
    return copy.deepcopy(_T2)


def con_t2(cambio=None):
    def fn(d):
        els = elementos_t2()
        if cambio:
            cambio({e["id"]: e for e in els})
        d["elementos"].extend(els)
    return fn


def _resellar(cuerpo, **cambios):
    from buffalo_lab.proyeccion import sellar
    cuerpo.update(cambios)
    cuerpo.update(sellar(cuerpo))


NEGATIVAS += [
    ("Esquema 0.4.0: lectura con el sello alterado",
     con_t2(lambda e: e["lec-u1-1"]["contenido"]["cuerpo"].__setitem__("z", 3)),
     [("SPEC009-SELLO", "lec-u1-1@1", "la huella no corresponde")]),
    ("Esquema 0.4.0: lectura cuyo cuerpo tiene otra identidad",
     con_t2(lambda e: _resellar(e["lec-u1-1"]["contenido"]["cuerpo"], id="otra")),
     [("SPEC009-IDENTIDAD", "lec-u1-1@1", "'otra'")]),
    ("Esquema 0.4.0: lectura que cita como solicitud un contrato",
     con_t2(lambda e: e["lec-u1-1"]["contenido"].__setitem__("solicitud_ref", "contrato-d1@1")),
     [("C3", "lec-u1-1@1/contenido/solicitud_ref", "contrato-d1@1 es contrato_proyeccion, se esperaba solicitud_lectura")]),
    ("Esquema 0.4.0: proyección sin separar el alcance del cálculo",
     con_t2(lambda e: e["contrato-d1.proy-2"]["contenido"]["resultado"].pop("alcance")),
     [("ESQUEMA", "contrato-d1.proy-2@1/contenido/resultado", "'alcance' is a required property")]),
    ("Esquema 0.4.0: acción del menú con costo desconocido imputado como texto",
     con_t2(lambda e: e["contrato-d1"]["contenido"]["menu"][0].__setitem__("costo", "desconocido")),
     [("ESQUEMA", "contrato-d1@1/contenido/menu/0/costo", "is not of type")]),
]

POSITIVAS += [
    ("Esquema 0.4.0: expediente con cabecera 0.4.0",
     lambda d: d.__setitem__("version_esquema", "0.4.0"), []),
    ("Esquema 0.4.0: recorrido T2/D1 registrado (cuatro tipos)", con_t2(), []),
    ("Esquema 0.4.0: lectura no autorizada, sin solicitud citada, y dato ausente",
     con_t2(lambda e: (e["lec-u1-1"]["contenido"].pop("solicitud_ref"),
                       _resellar(e["lec-u1-1"]["contenido"]["cuerpo"], z=None))), []),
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
