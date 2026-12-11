"""Adjudicación con alcance (SPEC-008 0.2.3), PR 4–6 de T0/T1.

Cubre el compromiso estructurado (R01, R01a, R03), el vocabulario y su precedencia (R04), el origen y el
uso autorizado (R04a), E1 (R05), E2 (R06), E3 (R07, R14), la cobertura de filas (R13) y los momentos
(R15a). E4 y el componente E5 (R08–R10) los calcula `diagnostico` (PR 5). El PR 6 registra E5 (Q1),
adjudica las afirmaciones de atribución con E6 (R11, R11a) y E7 (R12) y añade la fila Δ a E4 (Q2).
La corrección 0.2.3 (auditoría AST-PR6) añade la restricción de representación de R01b, la designación de
R11b, los prerrequisitos por agregado y las lecturas auxiliares (R06a, R13), las premisas declaradas y
contrastadas, la justificación en tres niveles (R11a), los tres modos de la Δ para un testigo (R01a, R08),
el conflicto entre vías antes que el parcial y la preferencia solo predictiva con parámetros libres (R11).

El módulo no importa `mundo` ni el oráculo, y ninguna regla lee nombres de mecanismos, identificadores
ni constantes del caso: los roles de brazo, las columnas y las entradas los declara el compromiso
(R03, R16).
"""
from __future__ import annotations

import copy
import csv
import hashlib
import io
import json
import re
from pathlib import Path

from jsonschema import Draft202012Validator

from . import diagnostico
from .ejecutor import Almacen, manifiesto, variables_delta
from .registro import MOTOR_ADJUDICACION, diag, es_compromiso
from .validacion import clave_de

RAIZ = Path(__file__).resolve().parent.parent
ESQUEMA_COMPROMISO = json.loads((RAIZ / "schema" / "compromiso-0.2.schema.json").read_text(encoding="utf-8"))
Draft202012Validator.check_schema(ESQUEMA_COMPROMISO)
VALIDADOR_COMPROMISO = Draft202012Validator(ESQUEMA_COMPROMISO)

# Versión del código que ejecuta la regla. No es la regla de aceptación (la fija el compromiso) y no se
# le atribuye antigüedad: la nota la registra, pero momento_regla se calcula del compromiso (Q4).
VERSION_CODIGO = "buffalo_lab.adjudicacion 0.5 (SPEC-008 0.2.4, PR 6 de T0/T1)"
FORMATO_DETALLE = "buffalo-lab/adjudicacion-detalle"

CUMPLE, NO_CUMPLE, PARCIAL, ABSTENCION, NO_EVALUADO, FUERA_DE_ALCANCE, FUERA_DE_CAPACIDAD = (
    "cumple", "no_cumple", "parcial", "abstencion", "no_evaluado", "fuera_de_alcance", "fuera_de_capacidad")
EVALUACIONES = ("E1", "E2", "E3", "E4", "E5", "E6", "E7")
EXIGIDAS = {"prediccion_escalar": ("E1", "E2", "E3"), "adecuacion": ("E1", "E2", "E4"), "atribucion": ("E1", "E2", "E6")}
IMPLEMENTADAS = ("prediccion_escalar", "adecuacion", "atribucion")
# [R02] Evaluaciones opcionales: E5 donde hay vía E4 (adecuación y atribución, Q1 del PR 6) y E7 en la atribución.
OPERADORES = {">": lambda a, b: a > b, ">=": lambda a, b: a >= b, "=": lambda a, b: a == b, "!=": lambda a, b: a != b}
# [R12, R11a] Vocabulario cerrado de comprobaciones sobre los datos de T1 (aplicabilidad y premisas
# contrastables); cualquier otra queda «desconocido» en E7 y solo puede ser una premisa asumida.
COMPROBACION_ENTRADAS = "contexto_comun.entradas_identicas_entre_brazos"
COMPROBACION_ESTADO_INICIAL = "contexto_comun.estado_inicial_declarado"
# [S4, 0.2.4 D2] Igualdad del estado inicial entre brazos (P1 de los lemas de G05/G06), distinta de la coherencia
# observacional de cada estado inicial declarado (COMPROBACION_ESTADO_INICIAL) y de la igualdad de entradas.
COMPROBACION_INICIAL_IGUAL = "contexto_comun.estado_inicial_igual_entre_brazos"
PREFIJO_PERFILES_PLAN = "perfiles_del_plan:"
CLASE_JUSTIFICACION = "justificacion_matematica"
MOTIVO_R01B = ("restricción de representación de T1: la vía E4 asocia cada modelo a una sola hipótesis (R01b); no es "
               "un juicio sobre la familia ni evidencia contra ninguna hipótesis")
MOTIVO_LIBRES_E4 = "la vía E4 con parámetros libres por jornada no certifica la constancia"
INDICADORES = ("dominio_compatible_vacio", "sin_supervivientes_en_busqueda_incompleta", "rival_compatible",
               "realizacion_compatible")
ROLES = ("referencia", "intervencion")
AGREGADOS = ("entregados_total", "pendientes_final", "pendientes_maximo")
FISICOS = ("entradas", "entregados", "pendientes")
# [R06a] Observable físico que necesita cada agregado para calcularse (y, con MINUTOS_AGREGADO, sus celdas).
NECESITA = {"entregados_total": ("entregados",), "pendientes_final": ("pendientes",), "pendientes_maximo": ("pendientes",)}
ORDEN_USO = ("ninguno", "diagnostico_matematico", "empirico_sin_huella_externa", "empirico_autenticado")

NOTA_PROSPECTIVA = ("El orden de revisiones del registro no acredita desconocimiento previo de los datos ni una "
                    "fecha externa (R15a).")
NOTA_E3 = ("E3 informa preferencia predictiva entre las predicciones citadas: no afirma que exista una realización "
           "compatible en el contexto observado (E4) ni identifica un mecanismo, y la pertenencia al intervalo no "
           "es adecuación estructural (R07, R14).")
NOTA_E1 = ("La huella acredita identidad de bytes respecto de una referencia confiada; no acredita que el mundo "
           "generó esos datos ni el origen de la fuente (R05, R04a).")
ENTERO = re.compile(r"^-?[0-9]+$")


def minutos_agregado(agregado: str, horizonte: int) -> list:
    """[R06a] Minutos cuyas celdas necesita un agregado: todos para el total y el máximo; h−1 para el final."""
    return [horizonte - 1] if agregado == "pendientes_final" else list(range(horizonte))


def en_vocabulario(premisa: str) -> bool:
    """[R11a] Vocabulario cerrado de premisas contrastables de T1."""
    return premisa in (COMPROBACION_ENTRADAS, COMPROBACION_ESTADO_INICIAL, COMPROBACION_INICIAL_IGUAL) or (
        premisa.startswith(PREFIJO_PERFILES_PLAN) and len(premisa) > len(PREFIJO_PERFILES_PLAN))


def canon_ambito(ambito) -> str:
    """Forma canónica del ámbito de una premisa: «familia» o «hipotesis:<refs ordenadas>»."""
    if ambito == "familia":
        return "familia"
    return "hipotesis:" + ",".join(sorted((ambito or {}).get("hipotesis", [])))


class ErrorDeAdjudicacion(Exception):
    def __init__(self, diagnosticos):
        super().__init__("; ".join(f"{d['codigo']}: {d['mensaje']}" for d in diagnosticos))
        self.diagnosticos = diagnosticos


def _sha(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


# --------------------------------------------------------------------------
# Vocabulario y precedencia [R04]
# --------------------------------------------------------------------------

def vias(afirmacion: dict) -> list:
    """[R11.5] Vías de separación de una atribución según lo comprometido: E3 si cita predicciones, E4 si su
    dominio tiene vectores. En las demás afirmaciones, la vía de su evaluación exigida."""
    if afirmacion["tipo"] == "prediccion_escalar":
        return ["E3"]
    if afirmacion["tipo"] == "adecuacion":
        return ["E4"]
    return (["E3"] if afirmacion.get("prediccion_refs") else []) + (["E4"] if afirmacion["dominio"]["vectores"] else [])


def exigidas(afirmacion: dict) -> tuple:
    """[R02] Evaluaciones exigidas: las de su tipo y, en la atribución, también las de sus vías."""
    if afirmacion["tipo"] != "atribucion":
        return EXIGIDAS[afirmacion["tipo"]]
    return tuple(e for e in EVALUACIONES if e in ("E1", "E2", "E6") or e in vias(afirmacion))


def opcionales(afirmacion: dict) -> tuple:
    """[R02] Evaluaciones opcionales que T1 calcula: E5 con vía E4; E7 en la atribución."""
    salida = []
    if "E4" in vias(afirmacion) and afirmacion["tipo"] != "prediccion_escalar":
        salida.append("E5")
    if afirmacion["tipo"] == "atribucion":
        salida.append("E7")
    return tuple(salida)


def resolver_estado(*, evaluado: bool, fallo: bool, completa: bool, capacidad: bool = True,
                    abstencion: bool = False) -> str:
    """Primera fila de la precedencia de R04 que corresponde a una evaluación exigida:
    (1) fuera_de_capacidad, (2) no_evaluado, (3) abstencion, (4) no_cumple, (5) parcial, (6) cumple.
    Un fallo operativo nunca llega aquí como `fallo`: deja la evaluación sin base (no_evaluado)."""
    if not capacidad:
        return FUERA_DE_CAPACIDAD
    if not evaluado:
        return NO_EVALUADO
    if abstencion:
        return ABSTENCION
    if fallo:
        return NO_CUMPLE
    if not completa:
        return PARCIAL
    return CUMPLE


def rangos(claves) -> list:
    """Filas (rol, jornada, minuto) en rangos compactos por brazo y jornada [R13]."""
    por_grupo = {}
    for rol, jornada, minuto in claves:
        por_grupo.setdefault((rol, jornada), []).append(minuto)
    salida = []
    for (rol, jornada), minutos in sorted(por_grupo.items()):
        tramos = []
        for m in sorted(set(minutos)):
            if tramos and m == tramos[-1][1] + 1:
                tramos[-1][1] = m
            else:
                tramos.append([m, m])
        salida.append({"brazo": rol, "jornada": jornada, "minutos": tramos})
    return salida


# --------------------------------------------------------------------------
# Compromiso [R01, R01a, R03; Q1]
# --------------------------------------------------------------------------

def leer_compromiso(almacen: Almacen, decision: dict):
    """Devuelve (datos, errores). El artefacto debe estar en el almacén, coincidir con su hash y ser JSON."""
    clave = clave_de(decision)
    art = decision.get("contenido", {}).get("artefacto")
    if not art:
        return None, [diag("SPEC008-COMPROMISO", clave, "el compromiso no tiene artefacto")]
    try:
        datos = json.loads(almacen.leer(art["sha256"]).decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - ilegible, ausente o alterado: el compromiso no se puede leer
        return None, [diag("SPEC008-COMPROMISO", clave, f"artefacto del compromiso ilegible o ausente: {exc}")]
    return datos, []


def _perfiles(ctx: dict) -> dict:
    return {(p["brazo"], p["jornada"]): p["valores"] for p in ctx["entradas"]["perfiles"]}


def _iniciales(ctx: dict) -> dict:
    base = ctx["estado_inicial"]["pendientes"]
    salida = {g: base for g in _perfiles(ctx)}
    for p in ctx["estado_inicial"].get("por_grupo", []):
        salida[(p["brazo"], p["jornada"])] = p["pendientes"]
    return salida


def _claves_mascara(mascara: list) -> set:
    return {(m["brazo"], m["jornada"], t) for m in mascara for t in range(m["desde"], m["hasta"] + 1)}


def validar_compromiso(vista, almacen: Almacen, decision: dict) -> list:
    """Diagnósticos SPEC008-COMPROMISO: forma (esquema 0.1) y referencias. Lista vacía si es válido."""
    clave = clave_de(decision)
    datos, errores = leer_compromiso(almacen, decision)
    if errores:
        return errores

    def mal(lugar, mensaje):
        errores.append(diag("SPEC008-COMPROMISO", f"{clave}:{lugar}", mensaje))

    for e in sorted(VALIDADOR_COMPROMISO.iter_errors(datos), key=lambda e: list(e.absolute_path)):
        mal("/" + "/".join(str(p) for p in e.absolute_path), f"forma: {e.message}")
    if errores:
        return errores

    def elemento(ref, tipo, lugar):
        el = vista.por_clave.get(ref)
        if el is None:
            mal(lugar, f"referencia inexistente: {ref}")
            return None
        if el["tipo"] != tipo:
            mal(lugar, f"{ref} es un elemento de tipo {el['tipo']}, no {tipo}")
            return None
        return el

    elemento(datos["pregunta"]["ficha_problema_ref"], "ficha_problema", "pregunta/ficha_problema_ref")

    # Familia: rivales y testigos [R01, R01a, R01b].
    rivales = {}
    modelos_rivales = set()
    con_via_e4 = any("E4" in vias(a) for a in datos["afirmaciones"] if a["tipo"] != "prediccion_escalar")
    for i, r in enumerate(datos["familia"]["rivales"]):
        lugar = f"familia/rivales/{i}"
        if r["hipotesis_ref"] in rivales:
            mal(lugar, f"hipótesis rival repetida: {r['hipotesis_ref']}")
        rivales[r["hipotesis_ref"]] = set(r["modelo_refs"])
        elemento(r["hipotesis_ref"], "hipotesis", f"{lugar}/hipotesis_ref")
        for j, m in enumerate(r["modelo_refs"]):
            mod = elemento(m, "modelo", f"{lugar}/modelo_refs/{j}")
            if con_via_e4 and m.rsplit("@", 1)[0] in modelos_rivales:
                # [R01b] Restricción de representación de T1, independiente del orden de las rivales (R16).
                mal(f"{lugar}/modelo_refs/{j}", f"{m} figura en más de una rival: {MOTIVO_R01B}")
            modelos_rivales.add(m.rsplit("@", 1)[0])
            if mod is not None and r["hipotesis_ref"] not in mod["contenido"].get("hipotesis_refs", []):
                mal(f"{lugar}/modelo_refs/{j}", f"{m} no declara la hipótesis {r['hipotesis_ref']}")

    ctx = datos["contexto_comun"]
    horizonte = ctx["reloj"]["horizonte"]
    if ctx["brazos"]["referencia"] == ctx["brazos"]["intervencion"]:
        mal("contexto_comun/brazos", "los dos roles de brazo tienen el mismo valor de columna")
    columnas = list(ctx["columnas"].values())
    if len(set(columnas)) != len(columnas):
        mal("contexto_comun/columnas", "dos significados físicos comparten columna")
    perfiles = {}
    for i, p in enumerate(ctx["entradas"]["perfiles"]):
        g = (p["brazo"], p["jornada"])
        if g in perfiles:
            mal(f"contexto_comun/entradas/perfiles/{i}", f"perfil repetido para {g[0]}, jornada {g[1]}")
        perfiles[g] = p["valores"]
        if len(p["valores"]) != horizonte:
            mal(f"contexto_comun/entradas/perfiles/{i}", f"el perfil tiene {len(p['valores'])} pasos y el horizonte es {horizonte}")
    if ctx["entradas_identicas_entre_brazos"]:
        for (rol, jornada), valores in perfiles.items():
            otro = perfiles.get(("intervencion" if rol == "referencia" else "referencia", jornada))
            if otro is not None and otro != valores:
                mal("contexto_comun/entradas", f"se declaran entradas idénticas entre brazos y los perfiles de la jornada {jornada} difieren")
    for i, p in enumerate(ctx["estado_inicial"].get("por_grupo", [])):
        if (p["brazo"], p["jornada"]) not in perfiles:
            mal(f"contexto_comun/estado_inicial/por_grupo/{i}", "estado inicial de un grupo sin perfil de entradas")

    # Fuentes, recibos y roles.
    fuentes = {}
    for i, f in enumerate(datos["fuentes"]):
        lugar = f"fuentes/{i}"
        if f["fuente_ref"] in fuentes:
            mal(lugar, f"fuente repetida: {f['fuente_ref']}")
        fuentes[f["fuente_ref"]] = f
        el = elemento(f["fuente_ref"], "fuente", f"{lugar}/fuente_ref")
        if el is not None and "artefacto" not in el["contenido"]:
            mal(f"{lugar}/fuente_ref", f"{f['fuente_ref']} no tiene artefacto")
    for i, f in enumerate(datos["fuentes"]):
        if "recibo" in f:
            if f["recibo"]["fuente_ref"] not in fuentes:
                mal(f"fuentes/{i}/recibo/fuente_ref", f"el recibo {f['recibo']['fuente_ref']} no está entre las fuentes del compromiso")
            if (("referencia", f["recibo"]["jornada"]) not in perfiles
                    or ("intervencion", f["recibo"]["jornada"]) not in perfiles):
                mal(f"fuentes/{i}/recibo/jornada", "el recibo cita una jornada sin perfiles de entradas en ambos brazos")
    roles = {}
    for i, r in enumerate(datos["roles_datos"]):
        if r["fuente_ref"] not in fuentes:
            mal(f"roles_datos/{i}", f"{r['fuente_ref']} no está entre las fuentes del compromiso")
        if r["fuente_ref"] in roles:
            mal(f"roles_datos/{i}", f"roles repetidos para {r['fuente_ref']}")
        roles[r["fuente_ref"]] = set(r["roles"])
    for ref in fuentes:
        if ref not in roles:
            mal("roles_datos", f"falta el rol de datos de {ref}")

    # Afirmaciones [R01, R02].
    afirmaciones = {}
    for i, a in enumerate(datos["afirmaciones"]):
        lugar = f"afirmaciones/{i}"
        if a["id"] in afirmaciones:
            mal(lugar, f"afirmación repetida: {a['id']}")
        afirmaciones[a["id"]] = a
        for j, o in enumerate(a["observables"]):
            lo = f"{lugar}/observables/{j}"
            if o["fuente_ref"] not in fuentes:
                mal(lo, f"{o['fuente_ref']} no está entre las fuentes del compromiso")
            fuente = vista.por_clave.get(o["fuente_ref"])
            if fuente is not None and fuente["tipo"] == "fuente":
                ids = {x["id"] for x in fuente["contenido"].get("observables", [])}
                if o["observable_id"] not in ids:
                    mal(lo, f"{o['fuente_ref']} no declara el observable {o['observable_id']}")
            if o["observable_id"] not in (ctx["columnas"]["entregados"], ctx["columnas"]["pendientes"]):
                mal(lo, f"{o['observable_id']} no es la columna de entregados ni la de pendientes del contexto común")
            for k, m in enumerate(o["mascara"]):
                if m["desde"] > m["hasta"] or m["hasta"] >= horizonte:
                    mal(f"{lo}/mascara/{k}", f"minutos [{m['desde']}, {m['hasta']}] fuera de 0..{horizonte - 1}")
                if (m["brazo"], m["jornada"]) not in perfiles:
                    mal(f"{lo}/mascara/{k}", f"{m['brazo']}, jornada {m['jornada']}: sin perfil de entradas en el contexto común")
        for v, vec in enumerate(a["dominio"]["vectores"]):
            elemento(vec["modelo_ref"], "modelo", f"{lugar}/dominio/vectores/{v}/modelo_ref")
        for j, c in enumerate(a.get("condiciones_informativas", [])):
            vista.por_clave.get(c["justificacion"]["ref"]) or mal(
                f"{lugar}/condiciones_informativas/{j}/justificacion/ref", f"referencia inexistente: {c['justificacion']['ref']}")
        if a["tipo"] == "prediccion_escalar":
            errores += _validar_escalar(vista, clave, lugar, a, rivales, ctx, roles, fuentes)
        elif a["tipo"] == "adecuacion":
            errores += _validar_trayectoria(vista, clave, lugar, a, datos, roles)
        else:
            errores += _validar_atribucion(vista, clave, lugar, a, datos, rivales, ctx, roles, fuentes, perfiles)

    for i, t in enumerate(datos["familia"].get("testigos", [])):
        lugar = f"familia/testigos/{i}"
        elemento(t["modelo_ref"], "modelo", f"{lugar}/modelo_ref")
        if t["modelo_ref"].rsplit("@", 1)[0] in modelos_rivales:
            mal(f"{lugar}/modelo_ref", f"{t['modelo_ref']} es el modelo de una rival: un testigo no es una rival (R01a)")
        afirmacion = afirmaciones.get(t["afirmacion_ref"])
        if afirmacion is None:
            mal(f"{lugar}/afirmacion_ref", f"afirmación inexistente: {t['afirmacion_ref']}")
        else:
            comprometidos = {(o["fuente_ref"], o["observable_id"]) for o in afirmacion["observables"]}
            if afirmacion.get("metrica") and "E4" in vias(afirmacion):
                # [R01a, R08] Δ directa: en una afirmación con métrica, el testigo puede declarar delta_<metrica>.
                comprometidos.add((afirmacion["observables"][0]["fuente_ref"], f"delta_{afirmacion['metrica']}"))
            for j, o in enumerate(t["observables"]):
                if (o["fuente_ref"], o["observable_id"]) in comprometidos:
                    continue
                if o["observable_id"].startswith("delta_"):
                    mal(f"{lugar}/observables/{j}", f"{o['observable_id']}: Δ directa de un testigo sin la métrica "
                                                    "correspondiente en una afirmación con vía E4; la Δ excedería lo "
                                                    "comprometido (R01a, R08)")
                else:
                    mal(f"{lugar}/observables/{j}", "el testigo amplía el alcance: el observable no está comprometido en la afirmación")
        vista.por_clave.get(t["base"]["ref"]) or mal(f"{lugar}/base/ref", f"referencia inexistente: {t['base']['ref']}")
    return errores


def _validar_trayectoria(vista, clave, lugar, a, datos, roles) -> list:
    """[R01, R08; Q3] Afirmación de adecuación o atribución: dominio de cada modelo de la familia, una sola
    fuente contrastada y, si la máscara compromete el brazo intervenido, el experimento que fija la
    intervención."""
    errores = []

    def mal(sub, mensaje):
        errores.append(diag("SPEC008-COMPROMISO", f"{clave}:{lugar}{sub}", mensaje))

    diagnostico.validar_familia_trayectoria(datos, a, mal)
    for ref in {o["fuente_ref"] for o in a["observables"]}:
        if "contrastar" not in roles.get(ref, set()):
            mal("/observables", f"{ref} debe tener el rol de datos «contrastar»")
    if "intervencion" in diagnostico.roles_en_mascara(a):
        exp = vista.por_clave.get(a.get("experimento_ref", ""))
        if "experimento_ref" not in a:
            mal("/experimento_ref", "la máscara compromete el brazo intervenido: la afirmación cita el experimento (Q3)")
        elif exp is None or exp["tipo"] != "experimento":
            mal("/experimento_ref", f"referencia inexistente o no es un experimento: {a['experimento_ref']}")
    return errores


def _validar_atribucion(vista, clave, lugar, a, datos, rivales, ctx, roles, fuentes, perfiles) -> list:
    """[R02, R11, R11a; PR 6] Una atribución separa por E3 (cita predicciones de las rivales, con métrica y
    experimento, como una predicción escalar), por E4 (vectores de dominio, como una adecuación) o por ambas.
    Cada condición informativa es de una vía que la afirmación usa y su predicado cita un grupo con perfil
    de entradas. Que falte la condición de una vía no invalida el compromiso: E6 se abstiene (R11.1)."""
    errores = []

    def mal(sub, mensaje):
        errores.append(diag("SPEC008-COMPROMISO", f"{clave}:{lugar}{sub}", mensaje))

    vs = vias(a)
    if not vs:
        mal("", "una atribución necesita al menos una vía de separación: predicciones citadas (E3) o vectores de "
                "dominio (E4)")
    if "E3" in vs:
        faltan = [k for k in ("metrica", "experimento_ref") if k not in a]
        if faltan:
            mal("", f"la vía E3 de una atribución exige {' y '.join(faltan)}")
        else:
            errores += _validar_escalar(vista, clave, lugar, a, rivales, ctx, roles, fuentes)
        # [R11b] El compromiso designa exactamente una predicción por rival; las copias del expediente no alteran
        # la designación. Sin esto la comparación quedaría sin una rival o dependería del número de documentos.
        por_rival = {h: [] for h in rivales}
        for ref in a.get("prediccion_refs", []):
            pred = vista.por_clave.get(ref)
            if pred is not None and pred["tipo"] == "prediccion" and pred["contenido"].get("hipotesis_ref") in por_rival:
                por_rival[pred["contenido"]["hipotesis_ref"]].append(ref)
        for h, refs in sorted(por_rival.items()):
            if len(refs) != 1:
                mal("/prediccion_refs", f"R11b: la rival {h} tiene {len(refs)} predicciones designadas en la vía E3 de la "
                                        "atribución; se exige exactamente una por rival (rival silenciosa o comparación "
                                        "que dependería del número de documentos)")
    elif "metrica" in a and "E4" not in vs:
        mal("/metrica", "métrica sin vía que la use")
    if "E4" in vs:
        errores += _validar_trayectoria(vista, clave, lugar, a, datos, roles)
        if a.get("metrica"):
            # [R08] La fila Δ no puede exceder lo comprometido: la máscara cubre en ambos brazos de cada jornada las
            # celdas mínimas del agregado (R06a).
            horizonte = ctx["reloj"]["horizonte"]
            columna = ctx["columnas"][NECESITA[a["metrica"]][0]]
            celdas = set()
            for o in a["observables"]:
                if o["observable_id"] == columna:
                    celdas |= _claves_mascara(o["mascara"])
            for jd in sorted({m["jornada"] for o in a["observables"] for m in o["mascara"]}):
                exigidas_j = {(rol, jd, t) for rol in ROLES for t in minutos_agregado(a["metrica"], horizonte)}
                if not exigidas_j <= celdas:
                    mal("/observables", f"la métrica {a['metrica']} exige {columna} en ambos brazos de la jornada {jd} "
                                        f"(minutos {minutos_agregado(a['metrica'], horizonte)[0]}–{horizonte - 1}): la fila Δ "
                                        "excedería lo comprometido (R08)")
    elif any(t["afirmacion_ref"] == a["id"] for t in datos["familia"].get("testigos", [])):
        mal("", "testigos declarados para una atribución sin vía E4: T1 solo los evalúa en E4 (R10)")
    fuente = vista.por_clave.get(a["observables"][0]["fuente_ref"])
    unidades = {x["id"]: x.get("unidad") for x in (fuente or {}).get("contenido", {}).get("observables", [])}
    for j, c in enumerate(a["condiciones_informativas"]):
        lc = f"/condiciones_informativas/{j}"
        if c["via"] not in vs:
            mal(f"{lc}/via", f"condición de la vía {c['via']}, que la afirmación no usa: una condición de una vía no "
                             "sirve para otra (R11a)")
        p = c["predicado"]
        if (p["brazo"], p["jornada"]) not in perfiles:
            mal(f"{lc}/predicado", f"{p['brazo']}, jornada {p['jornada']}: sin perfil de entradas en el contexto común")
        # [R11a; AST-PR6 H3a] La unidad del predicado es la de los observables con que se calcula el agregado: T1 no
        # convierte unidades.
        columna = ctx["columnas"][NECESITA[p["agregado"]][0]]
        if fuente is not None and unidades.get(columna) != p["unidad"]:
            mal(f"{lc}/predicado/unidad", f"unidad {p['unidad']!r} y el agregado {p['agregado']} se calcula con {columna} "
                                          f"en {unidades.get(columna)!r}: T1 no convierte unidades (R11a)")
        for k, pr in enumerate(c["justificacion"]["premisas"]):
            lp = f"{lc}/justificacion/premisas/{k}"
            if pr["declaracion"] == "a_verificar" and not en_vocabulario(pr["premisa"]):
                mal(lp, f"«{pr['premisa']}» está fuera del vocabulario contrastable de T1: solo puede declararse "
                        "asumida (R11a)")
            ajenas = sorted(set((pr["ambito"] if pr["ambito"] != "familia" else {}).get("hipotesis", [])) - set(rivales))
            if ajenas:
                mal(lp, f"ámbito con hipótesis que no son rivales del compromiso: {', '.join(ajenas)}")
    return errores


def _validar_escalar(vista, clave, lugar, a, rivales, ctx, roles, fuentes) -> list:
    errores = []

    def mal(sub, mensaje):
        errores.append(diag("SPEC008-COMPROMISO", f"{clave}:{lugar}{sub}", mensaje))

    horizonte = ctx["reloj"]["horizonte"]
    fuentes_obs = {o["fuente_ref"] for o in a["observables"]}
    if len(fuentes_obs) != 1:
        mal("/observables", "una predicción escalar compromete observables de una sola fuente")
    for ref in fuentes_obs:
        if "contrastar" not in roles.get(ref, set()):
            mal("/observables", f"{ref} debe tener el rol de datos «contrastar»")
    jornadas = {m["jornada"] for o in a["observables"] for m in o["mascara"]}
    for j, o in enumerate(a["observables"]):
        claves = _claves_mascara(o["mascara"])
        completa = {(rol, jd, t) for rol in ROLES for jd in jornadas for t in range(horizonte)}
        if len(jornadas) != 1 or claves != completa:
            mal(f"/observables/{j}/mascara", "la máscara de cada observable de una predicción escalar cubre la misma "
                                             "jornada completa en ambos brazos (el delta es un agregado de la jornada)")
    experimento = vista.por_clave.get(a["experimento_ref"])
    if experimento is None or experimento["tipo"] != "experimento":
        mal("/experimento_ref", f"referencia inexistente o no es un experimento: {a['experimento_ref']}")
    paso = ctx["reloj"]["paso"]
    desdes = {m["desde"] for o in a["observables"] for m in o["mascara"]}
    hastas = {m["hasta"] for o in a["observables"] for m in o["mascara"]}
    periodo_obs = (min(desdes) * paso["valor"], max(hastas) * paso["valor"])
    unidades = set()
    for j, o in enumerate(a["observables"]):
        fuente = vista.por_clave.get(o["fuente_ref"])
        decl = {x["id"]: x for x in (fuente or {}).get("contenido", {}).get("observables", [])}
        unidad = decl.get(o["observable_id"], {}).get("unidad")
        if fuente is not None and o["observable_id"] in decl and not unidad:
            mal(f"/observables/{j}", f"{o['fuente_ref']} no declara la unidad de {o['observable_id']}: "
                                     "no se puede comprobar que la predicción mide lo mismo")
        if unidad:
            unidades.add(unidad)
    if len(unidades) > 1:
        mal("/observables", f"los observables comprometidos tienen unidades distintas: {', '.join(sorted(unidades))}")
    if "sellado" in a:
        sol = vista.por_clave.get(a["sellado"]["solicitud_ref"])
        if sol is None or sol["tipo"] != "fuente" or "artefacto" not in sol["contenido"]:
            mal("/sellado/solicitud_ref", f"no es una fuente con artefacto: {a['sellado']['solicitud_ref']}")
        if a["sellado"]["acuse_ref"] not in fuentes:
            mal("/sellado/acuse_ref", f"el acuse {a['sellado']['acuse_ref']} no está entre las fuentes del compromiso")
    presentes = {o["observable_id"] for o in a["observables"]}
    for fisico in NECESITA[a["metrica"]]:
        if ctx["columnas"][fisico] not in presentes:
            mal("/observables", f"el agregado {a['metrica']} necesita el observable {ctx['columnas'][fisico]}")
    for j, ref in enumerate(a["prediccion_refs"]):
        lp = f"/prediccion_refs/{j}"
        pred = vista.por_clave.get(ref)
        if pred is None or pred["tipo"] != "prediccion":
            mal(lp, f"referencia inexistente o no es una predicción: {ref}")
            continue
        if pred["contenido"]["experimento_ref"] != a["experimento_ref"]:
            mal(lp, f"{ref} es del experimento {pred['contenido']['experimento_ref']}, no de {a['experimento_ref']}")
        hip = pred["contenido"]["hipotesis_ref"]
        if hip not in rivales:
            mal(lp, f"{ref} es de {hip}, que no es una rival del compromiso")
            continue
        cifra = vista.por_clave.get(pred["contenido"].get("cifra_ref", ""))
        if cifra is None or cifra["tipo"] != "cifra" or "variable" not in cifra["contenido"]:
            mal(lp, f"{ref} no cita una cifra de una variable de modelo")
            continue
        inc = cifra["atributos"]["incertidumbre"]
        if inc.get("forma") != "intervalo":
            mal(lp, f"{clave_de(cifra)} no es una envolvente (incertidumbre de intervalo)")
        # [H1] La cifra predicha y el agregado observado deben referirse a la misma magnitud: misma unidad
        # que los observables comprometidos y mismo periodo que la máscara en la escala del reloj.
        if unidades and cifra["contenido"]["unidad"] not in unidades:
            mal(lp, f"{clave_de(cifra)} está en {cifra['contenido']['unidad']!r} y los observables comprometidos en "
                    f"{', '.join(sorted(unidades))}")
        periodo = cifra["contenido"]["periodo"]
        esperado = {"inicio": periodo_obs[0], "fin": periodo_obs[1], "unidad_tiempo": paso["unidad"]}
        if {k: periodo.get(k) for k in esperado} != esperado:
            mal(lp, f"{clave_de(cifra)} cubre el periodo {periodo.get('inicio')}–{periodo.get('fin')} "
                    f"{periodo.get('unidad_tiempo')} y la observación {periodo_obs[0]}–{periodo_obs[1]} {paso['unidad']}: "
                    "no son la misma magnitud")
        mod_ref = cifra["contenido"]["variable"]["modelo_ref"]
        if mod_ref not in rivales[hip]:
            mal(lp, f"{clave_de(cifra)} es de {mod_ref}, que no es un modelo de la rival {hip}")
            continue
        modelo = vista.por_clave.get(mod_ref)
        if modelo is None:
            continue
        nombre = manifiesto(modelo).get(cifra["contenido"]["variable"]["variable_id"], {}).get("nombre")
        metricas = [m for m, n in variables_delta(modelo, vista).items() if n == nombre]
        if metricas != [a["metrica"]]:
            mal(lp, f"{clave_de(cifra)} no es el delta de {a['metrica']} en {mod_ref}")
    return errores


def contrato_spec008(registro, lote: list, actor: dict) -> list:
    """Se instala en `Registro.contratos_extra`. Valida cada compromiso que entra y, en cada adjudicación,
    vuelve a validar el compromiso que cita (Q1: el recorrido efectivo de registro y de adjudicación)."""
    errores = []
    vista = registro.vista(extra=lote)
    almacen = Almacen(registro.directorio)
    for el in lote:
        if es_compromiso(el):
            errores += validar_compromiso(vista, almacen, el)
        elif el["tipo"] == "adjudicacion":
            dec = vista.por_clave.get(el["contenido"]["compromiso_ref"])
            if dec is not None and es_compromiso(dec):
                problemas = validar_compromiso(vista, almacen, dec)
                errores += problemas or invariantes_adjudicacion(vista, almacen, el, dec)
    return errores


# Lo único que conserva el artefacto de detalle tras un fallo de integridad interna (K20): identificación,
# E1 y las operaciones fallidas.
CLAVES_DETALLE_K20 = {"formato", "version", "codigo", "compromiso_ref", "afirmacion_id", "tipo", "E1", "operaciones"}


def invariantes_adjudicacion(vista, almacen: Almacen, el: dict, dec: dict) -> list:
    """[H3] Invariantes estructurales y de alcance de una adjudicación propuesta al registro, sin recalcularla:
    la afirmación existe y es de un tipo que T1 adjudica; las evaluaciones exigidas no quedan fuera de alcance;
    E4–E7 no llevan resultados (solo `fuera_de_alcance`, o `no_evaluado` tras un fallo de integridad interna);
    el uso autorizado es único y no es empírico con fuentes no empíricas; y un fallo de integridad interna
    (uso `ninguno`) no conserva ningún resultado (K20)."""
    clave, c = clave_de(el), el["contenido"]
    datos, _ = leer_compromiso(almacen, dec)

    def mal(codigo, mensaje):
        return diag(codigo, clave, mensaje)

    afirmacion = next((a for a in datos["afirmaciones"] if a["id"] == c["afirmacion_id"]), None)
    if afirmacion is None:
        return [mal("SPEC008-COMPROMISO", f"la afirmación {c['afirmacion_id']} no está en {c['compromiso_ref']}")]
    if afirmacion["tipo"] not in IMPLEMENTADAS:
        return [mal("SPEC008-OPERACION", f"T1 no adjudica afirmaciones de {afirmacion['tipo']}")]
    errores = []
    evals = c["evaluaciones"]
    usos = {e["uso_autorizado"] for e in evals.values()}
    if len(usos) != 1:
        errores.append(mal("SPEC008-ALCANCE", f"uso autorizado distinto entre evaluaciones: {', '.join(sorted(usos))}"))
    # [H3b] Las fuentes adjudicadas son exactamente la que exige la afirmación y su recibo, y su origen es el
    # que deriva origen_de (no un valor declarado).
    declaraciones = {f["fuente_ref"]: f for f in datos["fuentes"]}
    fuente_ref = afirmacion["observables"][0]["fuente_ref"]
    recibo = declaraciones.get(fuente_ref, {}).get("recibo")
    fuentes_exigidas = {fuente_ref} | ({recibo["fuente_ref"]} if recibo else set())
    registradas = [o["fuente_ref"] for o in c["origenes"]]
    if sorted(registradas) != sorted(fuentes_exigidas):
        errores.append(mal("SPEC008-ALCANCE", f"fuentes adjudicadas {', '.join(sorted(registradas))}; la afirmación "
                                              f"exige {', '.join(sorted(fuentes_exigidas))}"))
    for o in c["origenes"]:
        fuente = vista.por_clave.get(o["fuente_ref"])
        if fuente is not None and fuente["tipo"] == "fuente" and origen_de(vista, fuente) != o["origen"]:
            errores.append(mal("SPEC008-ALCANCE", f"origen de {o['fuente_ref']} registrado como {o['origen']}; "
                                                  f"el derivado es {origen_de(vista, fuente)} (R04a)"))
    for o in c["origenes"]:
        fuente = vista.por_clave.get(o["fuente_ref"])
        if fuente is None or fuente["tipo"] != "fuente":
            errores.append(mal("SPEC008-ALCANCE", f"{o['fuente_ref']} en `origenes` no es una fuente: el plan, los "
                                                  "modelos y las corridas van en base_refs y derivado_de (C1)"))
    indicadores = sorted(set(c) & set(INDICADORES))
    if "E4" not in vias(afirmacion):
        if indicadores:
            errores.append(mal("SPEC008-ALCANCE", f"indicadores de E4–E6 sin vía E4 ({afirmacion['tipo']}): {', '.join(indicadores)}"))
    elif "ninguno" in usos:
        if indicadores:  # [H3] tras un fallo de integridad interna no se conserva ningún indicador de E4 (K20)
            errores.append(mal("SPEC008-ALCANCE", "tras un fallo de integridad interna no se conserva ningún indicador "
                                                  f"de E4 (K20): {', '.join(indicadores)}"))
    else:
        errores += _invariantes_e4(vista, almacen, el, c, indicadores, mal, datos, afirmacion)
    if usos & {"empirico_autenticado", "empirico_sin_huella_externa"} and any(o["origen"] != "empirico" for o in c["origenes"]):
        errores.append(mal("SPEC008-ALCANCE", "uso empírico con una fuente de origen no empírico (R04a)"))
    if "ninguno" in usos:
        sobrantes = []
        if "artefacto" in c:  # el artefacto de detalle es opcional en el esquema; si se declara, se comprueba
            try:
                detalle = json.loads(almacen.leer(c["artefacto"]["sha256"]).decode("utf-8"))
            except Exception:  # noqa: BLE001
                detalle = None
            sobrantes = sorted(set(detalle) - CLAVES_DETALLE_K20) if isinstance(detalle, dict) else ["(ilegible)"]
        if sobrantes:  # [H3] el artefacto de detalle tampoco conserva resultados matemáticos (K20)
            errores.append(mal("SPEC008-ALCANCE", "tras un fallo de integridad interna el artefacto de detalle conserva "
                                                  f"resultados (K20): {', '.join(sobrantes)}"))
        if evals["E1"]["estado"] not in (NO_CUMPLE, NO_EVALUADO):
            errores.append(mal("SPEC008-ALCANCE", "uso «ninguno» exige E1 no_cumple o no_evaluado"))
        for e in EVALUACIONES[1:]:
            if evals[e]["estado"] != NO_EVALUADO or set(evals[e]) - {"estado", "uso_autorizado", "nota", "base_refs"}:
                errores.append(mal("SPEC008-ALCANCE", f"{e}: tras un fallo de integridad interna no se conserva ningún "
                                                      "resultado (K20)"))
        return errores
    for e in exigidas(afirmacion):
        if evals[e]["estado"] == FUERA_DE_ALCANCE:
            errores.append(mal("SPEC008-ALCANCE", f"{e} es exigida por una {afirmacion['tipo']} y no puede quedar fuera de alcance"))
    for e in EVALUACIONES:
        if e not in exigidas(afirmacion) and e not in opcionales(afirmacion):
            if evals[e]["estado"] != FUERA_DE_ALCANCE:
                errores.append(mal("SPEC008-ALCANCE", f"{e} tiene estado {evals[e]['estado']} sin afirmación que la exija en T1 (R02)"))
            sobrantes = sorted(set(evals[e]) - {"estado", "uso_autorizado", "nota"})
            if sobrantes:
                errores.append(mal("SPEC008-ALCANCE", f"{e} fuera de alcance no lleva campos de resultado: {', '.join(sobrantes)}"))
    errores += _invariantes_e5_e7(almacen, c, datos, afirmacion, mal)
    return errores


CAMPOS_E5 = ("alcance", "testigos_indistinguibles", "testigos_no_excluidos")


def _invariantes_e5_e7(almacen: Almacen, c: dict, datos: dict, afirmacion: dict, mal) -> list:
    """[PR 6] Invariantes de E5–E7 sin recalcular corridas ni datos: E5 es el que se deriva del detalle por
    modelo de E4 (R10); E6 respeta la precedencia de R04a y R11 frente a E1, E2, E4 y E5, `favorece` es una
    rival de la familia, la identificación exige E5 `cumple` y vía E4, las condiciones citadas son las del
    compromiso y los momentos son los de sus vías (R15a); E7 solo en la atribución y con sus predicados."""
    errores = []
    evals = c["evaluaciones"]
    vs = vias(afirmacion)
    try:
        detalle = json.loads(almacen.leer(c["artefacto"]["sha256"]).decode("utf-8")) if "artefacto" in c else None
    except Exception:  # noqa: BLE001
        detalle = None
    e4 = (detalle or {}).get("E4") if isinstance(detalle, dict) else None
    con_modelos = isinstance(e4, dict) and "modelos" in e4
    hay_testigos = any(t["afirmacion_ref"] == afirmacion["id"] for t in datos["familia"].get("testigos", []))
    # E5 [R10].
    if "E5" in opcionales(afirmacion):
        ev5 = evals["E5"]
        if con_modelos:
            esperado = diagnostico.evaluar_e5(e4["modelos"])
            if ev5["estado"] != esperado["estado"] or any(ev5.get(k) != esperado.get(k) for k in CAMPOS_E5):
                errores.append(mal("SPEC008-ALCANCE", f"E5 {ev5['estado']} no es el que deriva el detalle por modelo de E4 "
                                                      f"({esperado['estado']}, R10)"))
        else:
            permitido = {NO_EVALUADO, FUERA_DE_CAPACIDAD} if hay_testigos else {FUERA_DE_CAPACIDAD}
            if ev5["estado"] not in permitido or any(k in ev5 for k in CAMPOS_E5):
                errores.append(mal("SPEC008-ALCANCE", f"E5 {ev5['estado']} sin detalle por modelo de E4 que lo sostenga"))
        if not hay_testigos and ev5["estado"] != FUERA_DE_CAPACIDAD:
            errores.append(mal("SPEC008-ALCANCE", "sin testigos declarados E5 es fuera_de_capacidad (R10.1)"))
    if afirmacion["tipo"] != "atribucion":
        return errores
    # E6 [R04a, R11].
    ev6 = evals["E6"]
    estado6 = ev6["estado"]
    hipotesis = {r["hipotesis_ref"] for r in datos["familia"]["rivales"]}
    e1 = (detalle or {}).get("E1") if isinstance(detalle, dict) else None
    # Precedencia de R04a: la primera regla que corresponde fija el estado de E6.
    if isinstance(e1, list) and any(x.get("huella_externa") is False for x in e1):
        if estado6 != ABSTENCION:
            errores.append(mal("SPEC008-ALCANCE", f"E6 {estado6} con un dato no autenticado: la precedencia exige abstención (R04a)"))
    elif evals["E2"]["estado"] == NO_CUMPLE:
        if estado6 != ABSTENCION:
            errores.append(mal("SPEC008-ALCANCE", f"E6 {estado6} con E2 no_cumple: la precedencia exige abstención (R04a)"))
    elif c.get("dominio_compatible_vacio") and estado6 != NO_CUMPLE:
        errores.append(mal("SPEC008-ALCANCE", f"E6 {estado6} con dominio compatible vacío: la precedencia exige no_cumple (R09)"))
    if "favorece" in ev6 and ev6["favorece"] not in hipotesis:
        errores.append(mal("SPEC008-ALCANCE", f"E6 favorece {ev6['favorece']}, que no es una rival de la familia"))
    if estado6 == CUMPLE and ev6.get("alcance") not in ("preferencia_condicionada", "identificada_frente_a_testigos"):
        errores.append(mal("SPEC008-ALCANCE", "E6 cumple exige alcance preferencia_condicionada o identificada_frente_a_testigos"))
    if estado6 == PARCIAL and "favorece" in ev6 and ev6.get("alcance") != "relativa_a_puntos_explorados":
        errores.append(mal("SPEC008-ALCANCE", "E6 parcial con favorecida exige alcance relativa_a_puntos_explorados (R11.5)"))
    if estado6 in (CUMPLE, PARCIAL) and ("favorece" in ev6) != ("condicionada_a" in ev6):
        errores.append(mal("SPEC008-ALCANCE", "E6 con favorecida exige condicionada_a, y al revés"))
    if estado6 not in (CUMPLE, PARCIAL) and any(k in ev6 for k in ("favorece", "alcance", "condicionada_a")):
        errores.append(mal("SPEC008-ALCANCE", f"E6 {estado6} no favorece a ninguna rival ni lleva alcance"))
    if ev6.get("alcance") == "identificada_frente_a_testigos" and not (
            "E4" in vs and evals["E5"]["estado"] == CUMPLE and estado6 == CUMPLE):
        errores.append(mal("SPEC008-ALCANCE", "identificada_frente_a_testigos exige E6 cumple, vía E4 y E5 cumple (R11)"))
    if estado6 == CUMPLE and "E4" in vs and con_modelos:
        compatibles = {m.get("hipotesis_ref") for m in e4["modelos"] if m.get("rol") == "rival" and m.get("estado") == CUMPLE}
        excluidas = all(m.get("exclusion_exhaustiva") for m in e4["modelos"]
                        if m.get("rol") == "rival" and m.get("hipotesis_ref") != ev6.get("favorece"))
        if compatibles != {ev6.get("favorece")} or not excluidas:
            errores.append(mal("SPEC008-ALCANCE", "E6 cumple por la vía E4 exige una sola rival compatible, la favorecida, y "
                                                  "exclusión exhaustiva de las demás (R11.5)"))
    if "condicionada_a" in ev6:
        ca = ev6["condicionada_a"]
        declaradas = [(x["via"], x["predicado"]) for x in afirmacion["condiciones_informativas"]]
        citadas = [(x.get("via"), x.get("predicado")) for x in ca.get("condiciones", [])]
        if citadas != declaradas or ca.get("vias") != vs or sorted(ca.get("familia", [])) != sorted(hipotesis):
            errores.append(mal("SPEC008-ALCANCE", "condicionada_a no cita exactamente las vías, la familia y las condiciones "
                                                  "informativas del compromiso (R11)"))
        elif estado6 == CUMPLE and any(x.get("comprobacion") != "se_cumple" for x in ca["condiciones"]
                                       if x["via"] in vs):
            errores.append(mal("SPEC008-ALCANCE", "E6 cumple con una condición informativa que no se cumple (R11.3)"))
        if any(x.get("justificacion", {}).get("comprobacion_matematica") != "no_realizada" for x in ca.get("condiciones", [])):
            errores.append(mal("SPEC008-ALCANCE", "T1 no realiza la comprobación matemática de una justificación (R11, S5)"))
        premisas = ca.get("premisas_verificadas", []) + ca.get("premisas_asumidas", []) + \
            [p for xs in ca.get("premisas_por_hipotesis", {}).values() for p in xs]
        if any(p.get("resultado") == "refutada" or (p.get("declaracion") == "a_verificar" and p.get("resultado") == "desconocida")
               for p in premisas):
            errores.append(mal("SPEC008-ALCANCE", "E6 favorece una rival con una premisa refutada o a verificar sin "
                                                  "contrastar: la precedencia exige abstención (R11a)"))
    m6 = ev6.get("momentos", {})
    if m6 and m6.get("diagnostico") != ("E4" in vs):
        errores.append(mal("SPEC008-ALCANCE", "los momentos de E6 no corresponden a sus vías (R15a)"))
    # E7 [R12].
    if not datos.get("aplicabilidad") and evals["E7"]["estado"] != FUERA_DE_ALCANCE:
        errores.append(mal("SPEC008-ALCANCE", "E7 evaluada sin predicados de aplicabilidad declarados"))
    if datos.get("aplicabilidad") and evals["E7"]["estado"] == FUERA_DE_ALCANCE:
        errores.append(mal("SPEC008-ALCANCE", "E7 fuera de alcance con predicados de aplicabilidad declarados (R12)"))
    return errores


def _corridas_del_plan_en_vista(vista, almacen: Almacen, plan_ref: str) -> dict:
    """{escenario_id: referencia de la corrida vigente} registradas con contexto de este plan (como
    analisis.corridas_del_plan, sobre la vista del contrato)."""
    salida = {}
    for versiones in vista.versiones.values():
        corrida = versiones[-1]
        if corrida["tipo"] != "corrida" or plan_ref not in corrida["atributos"]["procedencia"].get("derivado_de", []):
            continue
        try:
            plan = json.loads(almacen.leer(corrida["contenido"]["resultados"]["sha256"])).get("plan") or {}
        except Exception:  # noqa: BLE001
            continue
        if plan.get("ref") == plan_ref:
            salida[plan["escenario_id"]] = clave_de(corrida)
    return salida


def _correspondencia_e4(vista, almacen: Almacen, c: dict, e4: dict, datos: dict, afirmacion: dict, mal) -> list:
    """[H3] El detalle corresponde a lo comprometido: exactamente los modelos de la familia de la afirmación,
    con su rol, hipótesis, alcance, parámetros y vectores en el orden del compromiso; los escenarios de cada
    vector son los del plan; cada corrida citada es la corrida vigente del plan para ese escenario, y las
    ejecutadas, pendientes y fallidas lo son según las corridas registradas; las filas esperadas son las de la
    máscara. Comprobaciones estructurales: no se recalcula ninguna corrida."""
    errores = []
    fam = diagnostico.familia(datos, afirmacion)
    modelos = e4["modelos"]
    refs = [m.get("modelo_ref") for m in modelos]
    if refs != sorted(fam):
        faltan, sobran = sorted(set(fam) - set(refs)), sorted(set(refs) - set(fam))
        errores.append(mal("SPEC008-ALCANCE", "los modelos del detalle no son la familia comprometida"
                           + (f"; faltan {', '.join(faltan)}" if faltan else "")
                           + (f"; ajenos {', '.join(sobran)}" if sobran else "")
                           + ("; orden distinto" if not faltan and not sobran else "")))
        return errores
    plan = dict(diagnostico.planes_vinculados(vista, almacen, c["compromiso_ref"], c["afirmacion_id"])).get(e4.get("plan_ref"))
    corridas = _corridas_del_plan_en_vista(vista, almacen, e4["plan_ref"]) if plan else {}
    if plan is not None and sorted(e4.get("corridas", [])) != sorted(corridas.values()):
        errores.append(mal("SPEC008-ALCANCE", "las corridas del detalle no son las corridas vigentes del plan"))
    if not set(e4.get("corridas", [])) <= set(c["evaluaciones"]["E4"].get("base_refs", [])):
        errores.append(mal("SPEC008-ALCANCE", "E4 no cita en base_refs todas las corridas de su detalle"))
    ctx = datos["contexto_comun"]
    for m in modelos:
        ref, f = m["modelo_ref"], fam[m["modelo_ref"]]
        if (m.get("rol"), m.get("alcance_dominio"), m.get("hipotesis_ref"), m.get("parametros")) != \
                (f["rol"], f["alcance"], f.get("hipotesis_ref"), afirmacion["parametros"]):
            errores.append(mal("SPEC008-ALCANCE", f"{ref}: rol, hipótesis, alcance o parámetros distintos de los comprometidos"))
        vectores = m.get("vectores", [])
        if [v.get("valores") for v in vectores] != f["vectores"] or [v.get("vector") for v in vectores] != list(range(len(f["vectores"]))):
            errores.append(mal("SPEC008-ALCANCE", f"{ref}: los vectores del detalle no son los del dominio comprometido "
                                                  "(vector omitido, añadido, alterado o en otro orden)"))
            continue
        esperadas = diagnostico._filas_esperadas(afirmacion, ctx, f.get("observables") if f["rol"] == "testigo" else None)
        cob = m.get("cobertura_filas", {})
        if cob.get("esperadas") != len(esperadas) or not 0 <= cob.get("evaluadas", -1) <= len(esperadas):
            errores.append(mal("SPEC008-ALCANCE", f"{ref}: la cobertura de filas no corresponde a la máscara comprometida"))
        if m.get("realizaciones") != diagnostico.resumen_realizaciones(m):
            errores.append(mal("SPEC008-ALCANCE", f"{ref}: el resumen de realizaciones no corresponde a sus vectores (H1)"))
        if plan is None:
            continue
        # [H3] Máscara efectiva de este modelo o testigo: sus jornadas; los escenarios del plan en otras
        # jornadas se listan aparte (fuera de la máscara) y no se evalúan.
        jornadas = [str(j) for j in diagnostico.jornadas_efectivas(afirmacion, ctx, f)]
        entrada = plan["modelos"][ref]["entrada"]
        for v in vectores:
            del_plan = {str(e["series"][entrada]["jornada"]): e["id"] for e in plan["escenarios"]
                        if e["modelo_ref"] == ref and e["vector"] == v["vector"]}
            dentro = sorted(i for j, i in del_plan.items() if j in jornadas)
            fuera = sorted(i for j, i in del_plan.items() if j not in jornadas)
            if sorted(v.get("escenarios", {})) != dentro or sorted(v.get("escenarios_fuera_de_mascara", [])) != fuera:
                errores.append(mal("SPEC008-ALCANCE", f"{ref} vector {v['vector']}: escenarios distintos de los del plan "
                                                      "dentro y fuera de la máscara efectiva"))
                continue
            for e_id, estado in v["escenarios"].items():
                # Una fallida puede tener corrida si sus parámetros efectivos no son los del escenario (Q3),
                # siempre con su diagnóstico.
                if estado == "fallida" and e_id in corridas and v.get("diagnosticos", {}).get(e_id):
                    continue
                if (estado == "ejecutada") != (e_id in corridas):
                    errores.append(mal("SPEC008-ALCANCE", f"{ref} vector {v['vector']}: el escenario {e_id} figura como "
                                                          f"{estado} y {'sí' if e_id in corridas else 'no'} tiene corrida registrada"))
            if sorted(v.get("por_jornada", {})) != jornadas:
                errores.append(mal("SPEC008-ALCANCE", f"{ref} vector {v['vector']}: jornadas distintas de las de la máscara efectiva"))
            for j, pj in v.get("por_jornada", {}).items():
                # [P6, K33] Una jornada de la máscara sin escenario en el plan solo admite el estado sin_escenario.
                if j not in del_plan:
                    if pj != {"estado": "sin_escenario"}:
                        errores.append(mal("SPEC008-ALCANCE", f"{ref} vector {v['vector']}, jornada {j}: sin escenario en el "
                                                              "plan solo se admite sin_escenario (R08)"))
                    continue
                if pj.get("estado") == "sin_escenario":
                    errores.append(mal("SPEC008-ALCANCE", f"{ref} vector {v['vector']}, jornada {j}: figura sin_escenario "
                                                          "y el plan tiene su escenario"))
                    continue
                # Cada corrida citada es la corrida vigente del escenario exacto (modelo, vector, jornada).
                ejecutado = pj.get("estado") in diagnostico.EJECUTADOS
                if ("corrida_ref" in pj or ejecutado) and (corridas.get(del_plan.get(j)) != pj.get("corrida_ref") or not ejecutado):
                    errores.append(mal("SPEC008-ALCANCE", f"{ref} vector {v['vector']}, jornada {j}: la corrida citada no es "
                                                          "la corrida de su escenario"))
    return errores


def _invariantes_e4(vista, almacen: Almacen, el: dict, c: dict, indicadores: list, mal, datos: dict, afirmacion: dict) -> list:
    """[C2, precisiones] La evidencia del artefacto de detalle sostiene E4 y los cuatro indicadores, sin
    recalcular la adjudicación: resúmenes por modelo coherentes con sus vectores y certificados, indicadores
    y estado agregado derivados de esos resúmenes, y el plan citado es el único vigente vinculado."""
    errores = []
    try:
        detalle = json.loads(almacen.leer(c["artefacto"]["sha256"]).decode("utf-8"))
    except Exception:  # noqa: BLE001
        return [mal("SPEC008-ALCANCE", "el artefacto de detalle de la adjudicación no se puede leer")]
    e4 = detalle.get("E4") if isinstance(detalle, dict) else None
    estado = c["evaluaciones"]["E4"]["estado"]
    if not isinstance(e4, dict) or "modelos" not in e4:
        if indicadores:
            errores.append(mal("SPEC008-ALCANCE", "indicadores sin evaluación de E4 que los sostenga: "
                                                  + ", ".join(indicadores)))
        if estado not in (NO_EVALUADO, FUERA_DE_CAPACIDAD):
            errores.append(mal("SPEC008-ALCANCE", f"E4 {estado} sin detalle por modelo en el artefacto"))
        return errores
    if sorted(indicadores) != sorted(INDICADORES):
        errores.append(mal("SPEC008-ALCANCE", "una evaluación de E4 con detalle registra los cuatro indicadores (C2)"))
        return errores
    planes = diagnostico.planes_vinculados(vista, almacen, c["compromiso_ref"], c["afirmacion_id"])
    if [r for r, _ in planes] != [e4.get("plan_ref")]:
        errores.append(mal("SPEC008-ALCANCE", f"el plan del detalle ({e4.get('plan_ref')}) no es el único plan de "
                                              "diagnóstico vigente vinculado a la afirmación"))
    if e4.get("plan_ref") not in c["evaluaciones"]["E4"].get("base_refs", []):
        errores.append(mal("SPEC008-ALCANCE", "E4 no cita su plan de diagnóstico en base_refs"))
    correspondencia = _correspondencia_e4(vista, almacen, c, e4, datos, afirmacion, mal)
    errores += correspondencia
    if any("familia comprometida" in d["mensaje"] for d in correspondencia):
        return errores
    modelos = e4["modelos"]
    for m in modelos:
        vectores = m.get("vectores", [])
        if m["estado"] == NO_CUMPLE and not (vectores and all(
                v["estado"] == "incompatible" and v["certificados"] and v["ejecucion"] == "ejecutada" for v in vectores)):
            errores.append(mal("SPEC008-ALCANCE", f"{m['modelo_ref']}: no_cumple sin certificado por vector o con "
                                                  "realizaciones sin ejecutar (R08)"))
        if m["exclusion_exhaustiva"] and not (m["estado"] == NO_CUMPLE and m["alcance_dominio"] == "finito_exhaustivo"):
            errores.append(mal("SPEC008-ALCANCE", f"{m['modelo_ref']}: exclusión exhaustiva sin no_cumple sobre un "
                                                  "dominio finito exhaustivo (R08)"))
        if m["estado"] == CUMPLE and m.get("parametros") == "compartidos" and not any(
                v["estado"] == "compatible" and v["cobertura_completa"] for v in vectores):
            errores.append(mal("SPEC008-ALCANCE", f"{m['modelo_ref']}: cumple sin vector compatible con cobertura completa"))
        pend = [v["vector"] for v in vectores if v["ejecucion"] == "pendiente"]
        fall = [v["vector"] for v in vectores if v["ejecucion"] == "fallida"]
        if pend != m["pendientes"] or fall != m["fallidas"]:
            errores.append(mal("SPEC008-ALCANCE", f"{m['modelo_ref']}: realizaciones pendientes o fallidas no coinciden "
                                                  "con sus vectores"))
    esperado = diagnostico.indicadores(modelos)
    for k in INDICADORES:
        if c[k] != esperado[k]:
            errores.append(mal("SPEC008-ALCANCE", f"{k} = {c[k]} no lo sostiene el detalle por modelo (R08, R09)"))
    if c["dominio_compatible_vacio"] and c["sin_supervivientes_en_busqueda_incompleta"]:
        errores.append(mal("SPEC008-ALCANCE", "dominio vacío y búsqueda incompleta sin supervivientes son excluyentes (R09)"))
    if estado != diagnostico.estado_e4(modelos, esperado):
        errores.append(mal("SPEC008-ALCANCE", f"E4 {estado} no corresponde al detalle por modelo"))
    return errores


def instalar(registro) -> None:
    """Agrega el contrato de SPEC-008 al registro, como los demás módulos de especificación."""
    if contrato_spec008 not in registro.contratos_extra:
        registro.contratos_extra.append(contrato_spec008)


# --------------------------------------------------------------------------
# Origen y uso autorizado [R04a]
# --------------------------------------------------------------------------

def origen_de(vista, fuente: dict) -> str:
    """Origen derivado de campos existentes, sin que nadie lo declare: `simulado` si la fuente o su cierre
    de dependencias incluye corridas; `empirico` si la registró el canal importador con procedencia
    `importado`, soporte EVIDENCED y sin `ficticio` en ella ni en su cierre; `sintetico` en otro caso."""
    todos = [fuente] + vista.cierre(fuente)
    if any(e["tipo"] == "corrida" or e["atributos"]["procedencia"]["tipo"] == "simulado" for e in todos):
        return "simulado"
    ficticio = any(e["atributos"]["incertidumbre"]["forma"] == "ficticio" for e in todos)
    if (fuente["autor"].get("clase") == "importador" and fuente["atributos"]["procedencia"]["tipo"] == "importado"
            and fuente["atributos"]["soporte"]["estado"] == "EVIDENCED" and not ficticio):
        return "empirico"
    return "sintetico"


def uso_autorizado(origen: str, integridad_interna: bool, huella_externa) -> str:
    """Tabla de R04a. `huella_externa` es None si el compromiso no declara huella de terceros."""
    if not integridad_interna:
        return "ninguno"
    if huella_externa is False or origen != "empirico":
        return "diagnostico_matematico"
    return "empirico_autenticado" if huella_externa else "empirico_sin_huella_externa"


# --------------------------------------------------------------------------
# E1 [R05]
# --------------------------------------------------------------------------

def evaluar_e1(vista, directorio, fuente_ref: str, declaracion: dict) -> dict:
    """Integridad de una fuente. Lee los bytes del archivo tal como están, sin la verificación del almacén,
    porque E1 es precisamente esa verificación (K20). La huella externa se toma del compromiso: nunca se
    calcula sobre los bytes examinados."""
    fuente = vista.por_clave[fuente_ref]
    registrado = fuente["contenido"]["artefacto"]["sha256"]
    ruta = Path(directorio) / "artefactos" / registrado
    origen = origen_de(vista, fuente)
    if not ruta.exists():
        return {"fuente_ref": fuente_ref, "estado": NO_EVALUADO, "origen": origen, "uso_autorizado": "ninguno",
                "integridad_interna": None, "huella_externa": None, "bytes": None,
                "operacion": "artefacto ausente del almacén: no se sabe qué datos se evaluarían"}
    contenido = ruta.read_bytes()
    actual = _sha(contenido)
    interna = actual == registrado
    huella = declaracion.get("huella_externa")
    externa = None if huella is None else actual == huella["sha256"]
    salida = {"fuente_ref": fuente_ref, "sha256_registrado": registrado, "sha256_bytes": actual,
              "integridad_interna": interna, "huella_externa": externa, "origen": origen,
              "uso_autorizado": uso_autorizado(origen, interna, externa), "bytes": contenido,
              "estado": CUMPLE if interna and externa is not False else NO_CUMPLE}
    if huella is not None:
        salida["huella_declarada_por"] = huella["declarada_por"]
        salida["huella_referencia"] = huella["referencia"]
    return salida


def uso_global(usos) -> str:
    """El uso más restrictivo de las fuentes adjudicadas."""
    return min(usos, key=ORDEN_USO.index)


# --------------------------------------------------------------------------
# Lectura de filas: ausencia frente a dato mal formado (precisión 3.2)
# --------------------------------------------------------------------------

def leer_filas(contenido: bytes, ctx: dict):
    """Devuelve (filas, mal_formados). filas: {(rol, jornada, minuto): {entradas, entregados, pendientes}}
    con None donde el valor no se recibió (ausencia). Un valor no entero, un brazo desconocido, un minuto
    fuera del reloj o una fila repetida son datos mal formados (SPEC008-OPERACION), no violaciones físicas."""
    mal = []
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError as exc:
        return {}, [f"la fuente no es texto UTF-8: {exc}"]
    lector = csv.DictReader(io.StringIO(texto, newline=""))
    col = ctx["columnas"]
    cabecera = lector.fieldnames or []
    for clave in ("brazo", "jornada", "minuto"):
        if col[clave] not in cabecera:
            mal.append(f"falta la columna {col[clave]} ({clave})")
    if mal:
        return {}, mal
    rol_de = {v: k for k, v in ctx["brazos"].items()}
    horizonte = ctx["reloj"]["horizonte"]
    filas = {}
    for n, r in enumerate(lector, start=2):
        rol = rol_de.get(r.get(col["brazo"]))
        if rol is None:
            mal.append(f"línea {n}: brazo desconocido {r.get(col['brazo'])!r}")
            continue
        tiempo = []
        for clave in ("jornada", "minuto"):
            v = (r.get(col[clave]) or "").strip()
            if not ENTERO.match(v) or int(v) < 0:
                mal.append(f"línea {n}: {col[clave]} no es un entero no negativo ({v!r})")
                break
            tiempo.append(int(v))
        if len(tiempo) != 2:
            continue
        jornada, minuto = tiempo
        if minuto >= horizonte:
            mal.append(f"línea {n}: minuto {minuto} fuera del reloj 0..{horizonte - 1}")
            continue
        valores = {}
        for fisico in FISICOS:
            v = r.get(col[fisico])
            v = None if v is None else v.strip()
            if v in (None, ""):
                valores[fisico] = None
            elif ENTERO.match(v):
                valores[fisico] = int(v)
            else:
                mal.append(f"línea {n}: {col[fisico]} no es un entero ({v!r})")
                valores = None
                break
        if valores is None:
            continue
        clave = (rol, jornada, minuto)
        if clave in filas:
            mal.append(f"línea {n}: fila repetida ({rol}, jornada {jornada}, minuto {minuto})")
            continue
        filas[clave] = valores
    return filas, mal


def leer_recibo(contenido: bytes, recibo: dict):
    """Devuelve ({rol: {agregado: valor}}, mal_formados)."""
    try:
        datos = json.loads(contenido.decode("utf-8"))
    except Exception as exc:  # noqa: BLE001
        return None, [f"el recibo no es JSON: {exc}"]
    salida, mal = {}, []
    for rol in ROLES:
        bloque = datos.get(recibo["claves"][rol]) if isinstance(datos, dict) else None
        if not isinstance(bloque, dict):
            mal.append(f"el recibo no tiene el bloque {recibo['claves'][rol]!r}")
            continue
        salida[rol] = {}
        for ag in AGREGADOS:
            v = bloque.get(ag)
            if type(v) is not int:
                mal.append(f"{recibo['claves'][rol]}.{ag} no es un entero")
            else:
                salida[rol][ag] = v
    return salida, mal


# --------------------------------------------------------------------------
# Agregados y E2 [R06; Q7]
# --------------------------------------------------------------------------

def agregados(filas: dict, horizonte: int) -> dict:
    """[R06a; D2] Agregados del vocabulario mínimo por grupo (rol, jornada). Cada agregado se calcula en cuanto
    se dispone de lo que matemáticamente necesita: el total, de los entregados de todos los minutos; el final,
    de los pendientes al cierre de h−1; el máximo, de los pendientes de todos los cierres. Un agregado sin sus
    prerrequisitos no figura (no tiene valor) y no afecta a los demás del mismo grupo. Un grupo sin ningún
    agregado calculable no figura."""
    grupos = {(rol, j) for rol, j, _ in filas}
    salida = {}
    for g in sorted(grupos):
        rr = [filas.get((*g, t)) for t in range(horizonte)]
        entregados = [None if r is None else r["entregados"] for r in rr]
        pendientes = [None if r is None else r["pendientes"] for r in rr]
        ag = {}
        if all(x is not None for x in entregados):
            ag["entregados_total"] = sum(entregados)
        if pendientes[-1] is not None:
            ag["pendientes_final"] = pendientes[-1]
        if all(x is not None for x in pendientes):
            ag["pendientes_maximo"] = max(pendientes)
        if ag:
            salida[g] = ag
    return salida


def evaluar_e2(filas: dict, perfiles: dict, iniciales: dict, horizonte: int, entradas_identicas: bool,
               recibo: dict | None = None, jornada_recibo: int | None = None) -> dict:
    """Coherencia física de una fuente, función pura independiente de `mundo` (Q7). Devuelve certificados
    (regla, brazo, jornada, minuto) en vez de lanzar excepciones. No comprueba capacidad ni ninguna ley
    de un modelo (R06, L6).

    Cada regla se comprueba en cuanto se tienen sus prerrequisitos (H2): un valor negativo recibido es una
    violación aunque falten otros valores de la fila; el balance y la disponibilidad necesitan el estado
    anterior, que en el minuto 0 solo da el estado inicial declarado; la entrada declarada necesita el
    perfil del contexto. Un grupo (brazo, jornada) sin perfil declarado no tiene contexto: no se le exige
    nada que dependa de él, pero sí lo que no depende (negatividad, y balance y disponibilidad desde el
    segundo minuto con estado conocido). Con un certificado, `no_cumple`; sin él, la coherencia de la fuente
    no se puede declarar completa y E2 queda `parcial` (D4). K04 protege E3, que se mide sobre la máscara,
    no la coherencia física de toda la fuente."""
    certificados, examinadas = [], set()
    completa = True

    def cert(regla, rol, jornada, minuto=None, **extra):
        certificados.append(dict(regla=regla, brazo=rol, jornada=jornada, minuto=minuto, **extra))

    sin_contexto = sorted({(rol, j) for rol, j, _ in filas} - set(perfiles))
    if sin_contexto:
        completa = False  # [D4] E2 evalúa la fuente entera (R06): sin contexto no puede declararla completa
    for g in sorted(set(perfiles) | set(sin_contexto)):
        rol, jornada = g
        con_contexto = g in perfiles
        q = iniciales.get(g, 0) if con_contexto else None
        for t in range(horizonte):
            r = filas.get((rol, jornada, t))
            if r is None:
                completa = completa and not con_contexto
                q = None
                continue
            a, d, z = r["entradas"], r["entregados"], r["pendientes"]
            examinadas.add((rol, jornada, t))
            for fisico, v in (("entradas", a), ("entregados", d), ("pendientes", z)):
                if v is not None and v < 0:
                    cert("negatividad", rol, jornada, t, observable=fisico)
            if con_contexto and a is not None and a != perfiles[g][t]:
                cert("entrada_distinta_del_contexto", rol, jornada, t, recibido=a, declarado=perfiles[g][t])
            if q is not None and a is not None and d is not None and d > q + a:
                cert("entregas_mayores_que_lo_disponible", rol, jornada, t)
            if q is not None and None not in (a, d, z) and z != q + a - d:
                cert("estado_inicial" if t == 0 else "conservacion", rol, jornada, t)
            if None in (a, d, z) and con_contexto:
                completa = False
            q = z
    if entradas_identicas:
        for jornada in sorted({j for _, j, _ in filas}):
            for t in range(horizonte):
                ra, rb = filas.get(("referencia", jornada, t)), filas.get(("intervencion", jornada, t))
                if ra and rb and None not in (ra["entradas"], rb["entradas"]) and ra["entradas"] != rb["entradas"]:
                    cert("entradas_distintas_entre_brazos", None, jornada, t)
    ags = agregados(filas, horizonte)
    if recibo is not None:
        for rol in ROLES:
            obtenido = ags.get((rol, jornada_recibo)) or {}
            for ag in AGREGADOS:
                if ag not in obtenido:  # [R06a] sin sus prerrequisitos el agregado no se compara
                    completa = False
                    continue
                if ag in recibo.get(rol, {}) and recibo[rol][ag] != obtenido[ag]:
                    cert("recibo_distinto_del_csv", rol, jornada_recibo, None, agregado=ag,
                         recibo=recibo[rol][ag], csv=obtenido[ag])
    estado = resolver_estado(evaluado=bool(examinadas or certificados), fallo=bool(certificados), completa=completa)
    return {"estado": estado, "certificados": certificados, "cobertura_completa": completa,
            "filas_examinadas": len(examinadas), "grupos_sin_contexto": [list(g) for g in sin_contexto]}


# --------------------------------------------------------------------------
# Cobertura de filas [R13; Q2]
# --------------------------------------------------------------------------

def cobertura(filas: dict, observables: list, ctx: dict, uso: str, ags: dict | None = None,
              evaluadas_e4: set | None = None) -> dict:
    """Cuatro listas por observable comprometido, en rangos compactos. `uso` distingue las filas usadas
    para calcular agregados (E3) de las evaluadas como adecuación de trayectorias (E4, PR 5): con
    «agregados» ninguna fila se evalúa como trayectoria, de modo que todas las recibidas quedan
    «recibidas fuera de alcance» de esa evaluación (Q2). Las filas fuera de toda máscara se informan
    aparte y no alteran ningún estado (K04)."""
    inv = {v: k for k, v in ctx["columnas"].items()}
    ags = ags or {}
    recibidas_todas = {k for k, r in filas.items() if any(r[f] is not None for f in ("entregados", "pendientes"))}
    por_observable, trayectoria, mascaras = [], set(), set()
    for o in observables:
        fisico = inv[o["observable_id"]]
        esperadas = _claves_mascara(o["mascara"])
        mascaras |= esperadas
        recibidas = {k for k in esperadas if k in filas and filas[k][fisico] is not None}
        usadas = {k for k in recibidas if _usada_en_agregado(k, fisico, ags, ctx)} if uso == "agregados" else set()
        evaluadas = ({k for k in recibidas if (*k, fisico) in evaluadas_e4} if uso == "trayectoria" and evaluadas_e4 is not None
                     else recibidas if uso == "trayectoria" else set())
        trayectoria |= evaluadas
        por_observable.append({
            "fuente_ref": o["fuente_ref"], "observable_id": o["observable_id"],
            "esperadas": rangos(esperadas), "recibidas": rangos(recibidas),
            "usadas_para_agregados": rangos(usadas), "evaluadas_trayectoria": rangos(evaluadas),
            "no_recibido": not recibidas, "cobertura_completa": recibidas == esperadas,
            "recibidas_y_no_evaluadas": rangos(recibidas - evaluadas - usadas)})
    # En una adecuación, las filas de la máscara recibidas y no evaluadas se informan por observable
    # (`recibidas_y_no_evaluadas`); «fuera de alcance» son las que no están en ninguna máscara.
    fuera = recibidas_todas - (mascaras if uso == "trayectoria" else trayectoria)
    return {"uso": uso, "observables": por_observable, "recibidas_fuera_de_alcance": rangos(fuera),
            "filas_fuera_de_alcance": len(fuera), "recibidas_fuera_de_mascara": rangos(recibidas_todas - mascaras)}


def _usada_en_agregado(k, fisico, ags, ctx) -> bool:
    """[R06a] La celda (rol, jornada, minuto) de un observable entra en algún agregado calculado."""
    ag = ags.get((k[0], k[1]), {})
    if fisico == "entregados":
        return "entregados_total" in ag
    return "pendientes_maximo" in ag or (k[2] == ctx["reloj"]["horizonte"] - 1 and "pendientes_final" in ag)


# --------------------------------------------------------------------------
# E3 [R07, R14] y momentos [R15a]
# --------------------------------------------------------------------------

def momento(revision_elemento: int, revision_fuente: int) -> str:
    return "prospectivo" if revision_elemento < revision_fuente else "retrospectivo"


def comparar_prediccion(valor, intervalo, valores_alcanzados) -> dict:
    """Intervalo cerrado. Sin valores alcanzados registrados, `en_valores_alcanzados` se omite (Q3)."""
    if valor is None:
        return {"estado": NO_EVALUADO}
    dentro = intervalo[0] <= valor <= intervalo[1]
    salida = {"estado": CUMPLE if dentro else NO_CUMPLE, "en_envolvente": dentro, "valor": valor}
    if valores_alcanzados is not None:
        salida["en_valores_alcanzados"] = valor in valores_alcanzados
    return salida


SELLADA, SIN_SELLADO, DIAGNOSTICA = ("sellada_conforme_spec005_r11", "anterior_sin_sellado_acreditado",
                                    "comparacion_diagnostica")


def estado_sellado(vista, almacen, afirmacion: dict, pref: str, cifra: dict, revision_fuente: int):
    """[H1] Distingue la predicción sellada conforme a SPEC-005 R11 y R12 (predicción anterior a la solicitud,
    solicitud anterior a la fuente, acuse del custodio que devuelve el hash de la solicitud y la solicitud
    con el mismo intervalo), la anterior a la fuente sin sellado acreditado y la comparación diagnóstica
    (predicción posterior a la fuente). El booleano `sellada` del registro no basta por sí solo.
    Devuelve (clase, motivo)."""
    rev_pred = vista.revision_de[pref]
    if momento(rev_pred, revision_fuente) == "retrospectivo":
        return DIAGNOSTICA, "la predicción se registró después de la fuente"
    sel = afirmacion.get("sellado")
    if sel is None:
        return SIN_SELLADO, "el compromiso no declara la acreditación del sellado (SPEC-005 R11)"
    try:
        sol_el = vista.por_clave[sel["solicitud_ref"]]
        solicitud = almacen.leer(sol_el["contenido"]["artefacto"]["sha256"])
        acuse = json.loads(almacen.leer(vista.por_clave[sel["acuse_ref"]]["contenido"]["artefacto"]["sha256"]))
        datos = json.loads(solicitud)
    except Exception as exc:  # noqa: BLE001
        return SIN_SELLADO, f"solicitud o acuse ilegible: {exc}"
    rev_sol = vista.revision_de[sel["solicitud_ref"]]
    pred = vista.por_clave[pref]
    acuse_el = vista.por_clave[sel["acuse_ref"]]
    experimento = vista.por_clave.get(afirmacion["experimento_ref"])
    # [H1b] La solicitud debe derivar de esta predicción y de este experimento (referencias exactas), y declarar
    # el experimento, la intervención y la métrica pertinentes (campos de SPEC-005 R10/R12). El acuse debe haber
    # llegado por el canal del custodio (SPEC-005 R01) y referirse a lo mismo: un hash correcto no basta.
    derivado = set(sol_el["atributos"]["procedencia"].get("derivado_de", []))
    if pref not in derivado or afirmacion["experimento_ref"] not in derivado:
        return SIN_SELLADO, "la solicitud no deriva de esta predicción y de este experimento"
    if acuse_el["autor"].get("clase") != "importador":
        return SIN_SELLADO, "el acuse no llegó por el canal del custodio"
    pertinente = {"experiment_id": afirmacion["experimento_ref"].rsplit("@", 1)[0],
                  "intervencion": (experimento or {}).get("contenido", {}).get("intervencion"),
                  "metrica": afirmacion["metrica"]}
    for nombre, doc in (("solicitud", datos), ("acuse", acuse)):
        if not isinstance(doc, dict) or any(doc.get(k) != v for k, v in pertinente.items()):
            return SIN_SELLADO, f"la {nombre} no declara el mismo experimento, intervención y métrica"
    inc = cifra["atributos"]["incertidumbre"]
    if not rev_pred < rev_sol:
        return SIN_SELLADO, "la predicción no es anterior a la solicitud"
    if not rev_sol < revision_fuente:
        return SIN_SELLADO, "la solicitud no es anterior a la fuente contrastada"
    if not isinstance(acuse, dict) or acuse.get(sel["clave_hash"]) != _sha(solicitud):
        return SIN_SELLADO, "el acuse del custodio no devuelve el hash de la solicitud"
    listadas = datos.get("predicciones", []) if isinstance(datos, dict) else []
    if not any(isinstance(x, dict) and x.get("hipotesis_id") == pred["contenido"]["hipotesis_ref"]
               and x.get("min") == inc["minimo"] and x.get("max") == inc["maximo"] for x in listadas):
        return SIN_SELLADO, "la solicitud no contiene esta predicción con el mismo intervalo"
    return SELLADA, f"predicción anterior a la solicitud {sel['solicitud_ref']}, cuyo hash devuelve {sel['acuse_ref']}"


def jornada_e3(afirmacion: dict) -> int:
    """Jornada del Δ escalar que mide E3 (la de la máscara de la afirmación)."""
    return next(iter({m["jornada"] for o in afirmacion["observables"] for m in o["mascara"]}))


def jornadas_trayectorias(afirmacion: dict) -> list:
    """[R11a; 0.2.4, pertinencia entre instancias] Jornadas cuyas trayectorias compara E4 en la afirmación: las que
    tienen los dos brazos en la máscara de algún observable comprometido. Son las trayectorias cuya distinción
    puede justificar una condición de G06; no se impone una jornada única."""
    mascara = {(m["brazo"], m["jornada"]) for o in afirmacion["observables"] for m in o["mascara"]}
    return sorted(j for j in {j for _, j in mascara} if all((rol, j) in mascara for rol in ROLES))


def _proyeccion_trayectorias(afirmacion: dict, datos: dict, jornada: int) -> dict:
    """[0.2.4] Cómo compromete la afirmación las trayectorias de una jornada: si algún observable las cubre en
    ambos brazos y todo el horizonte, y sus tolerancias. Es información: el lema de G06 se enuncia para
    trayectorias completas y exactas y no se extiende a proyecciones parciales ni a tolerancias; la separación que
    se acredite la decide E4, no la condición."""
    horizonte = datos["contexto_comun"]["reloj"]["horizonte"]
    tol = {t["observable_id"]: t["valor"] for t in datos.get("regla_aceptacion", {}).get("tolerancias", [])}
    salida = {}
    for o in afirmacion["observables"]:
        celdas = _claves_mascara(o["mascara"])
        salida[o["observable_id"]] = {
            "completa": all((rol, jornada, t) in celdas for rol in ROLES for t in range(horizonte)),
            "tolerancia": tol.get(o["observable_id"], 0)}
    return salida


def evaluar_e3(vista, almacen, afirmacion: dict, ags: dict, revision_fuente: int) -> dict:
    jornada = jornada_e3(afirmacion)
    metrica = afirmacion["metrica"]
    ref, inter = (ags.get(("referencia", jornada)) or {}).get(metrica), (ags.get(("intervencion", jornada)) or {}).get(metrica)
    valor = None if ref is None or inter is None else inter - ref
    por_prediccion = []
    for pref in sorted(afirmacion["prediccion_refs"]):
        pred = vista.por_clave[pref]
        cifra = vista.por_clave[pred["contenido"]["cifra_ref"]]
        inc = cifra["atributos"]["incertidumbre"]
        alcanzados = inc.get("valores_alcanzados")
        fila = {"prediccion_ref": pref, "hipotesis_ref": pred["contenido"]["hipotesis_ref"],
                "cifra_ref": clave_de(cifra), "intervalo": [inc["minimo"], inc["maximo"]],
                "momento_prediccion": momento(vista.revision_de[pref], revision_fuente)}
        if alcanzados is not None:
            fila["valores_alcanzados"] = alcanzados
        fila["sellado"], fila["sellado_motivo"] = estado_sellado(vista, almacen, afirmacion, pref, cifra, revision_fuente)
        fila["sellada_en_registro"] = bool(pred["contenido"].get("sellada"))
        fila.update(comparar_prediccion(valor, fila["intervalo"], alcanzados))
        por_prediccion.append(fila)
    if valor is None:
        estado = resolver_estado(evaluado=False, fallo=False, completa=False)
    else:
        estado = CUMPLE if any(p["en_envolvente"] for p in por_prediccion) else NO_CUMPLE
    return {"estado": estado, "jornada": jornada, "metrica": metrica, "valor": valor,
            "agregados": {rol: ags.get((rol, jornada)) for rol in ROLES}, "por_prediccion": por_prediccion}


def _nota_e3(e3: dict) -> str:
    if e3["valor"] is None:
        return (f"Sin agregado: {e3['metrica']} no tiene sus prerrequisitos (R06a) en algún brazo de la jornada; "
                "no se compara ninguna predicción. " + NOTA_E3)
    partes = [f"Δ{e3['metrica']} observado (intervención menos referencia, jornada {e3['jornada']}) = {e3['valor']}."]
    for p in e3["por_prediccion"]:
        txt = f"{p['prediccion_ref']} ({p['hipotesis_ref']}): [{p['intervalo'][0]}, {p['intervalo'][1]}], "
        if p["en_envolvente"]:
            txt += "dentro de la envolvente"
            if "en_valores_alcanzados" not in p:
                txt += "; la envolvente no registra valores alcanzados, así que se desconoce si el valor está entre ellos"
            elif p["en_valores_alcanzados"]:
                txt += " y entre los valores alcanzados del plan"
            else:
                txt += "; coincidencia con la envolvente sin valor alcanzado (R14)"
        else:
            txt += "fuera de la envolvente: excluye solo dentro del dominio del plan que la produjo"
        txt += f"; momento {p['momento_prediccion']}; {p['sellado'].replace('_', ' ')} ({p['sellado_motivo']})."
        if p["momento_prediccion"] == "retrospectivo":
            txt += " No es un acierto prospectivo: la predicción se registró después de la fuente."
        partes.append(txt)
    return " ".join(partes) + " " + NOTA_E3


# --------------------------------------------------------------------------
# Cálculo y registro
# --------------------------------------------------------------------------

def _evaluacion(estado, uso, nota=None, **extra) -> dict:
    ev = {"estado": estado, "uso_autorizado": uso}
    if nota:
        ev["nota"] = nota
    ev.update({k: v for k, v in extra.items() if v is not None})
    return ev


def calcular(registro, compromiso_ref: str, afirmacion_id: str, fallos: dict | None = None) -> tuple[dict, dict]:
    """Calcula, sin registrar nada, el contenido de la adjudicación y su artefacto de detalle.
    Lanza ErrorDeAdjudicacion con SPEC008-COMPROMISO si el compromiso no es válido y con
    SPEC008-OPERACION si la afirmación es de un tipo que T1 no adjudica."""
    vista = registro.vista()
    almacen = Almacen(registro.directorio)
    dec = vista.por_clave.get(compromiso_ref)
    if dec is None or not es_compromiso(dec):
        raise ErrorDeAdjudicacion([diag("SPEC008-COMPROMISO", compromiso_ref, "no es un compromiso registrado")])
    errores = validar_compromiso(vista, almacen, dec)
    if errores:
        raise ErrorDeAdjudicacion(errores)
    datos, _ = leer_compromiso(almacen, dec)
    afirmacion = next((a for a in datos["afirmaciones"] if a["id"] == afirmacion_id), None)
    if afirmacion is None:
        raise ErrorDeAdjudicacion([diag("SPEC008-COMPROMISO", compromiso_ref, f"afirmación inexistente: {afirmacion_id}")])
    if afirmacion["tipo"] not in IMPLEMENTADAS:
        raise ErrorDeAdjudicacion([diag("SPEC008-OPERACION", f"{compromiso_ref}:{afirmacion_id}",
                                        f"las afirmaciones de {afirmacion['tipo']} exigen evaluaciones que T1 no "
                                        "implementa; no se registra ninguna adjudicación")])
    ctx = datos["contexto_comun"]
    declaraciones = {f["fuente_ref"]: f for f in datos["fuentes"]}
    fuente_ref = afirmacion["observables"][0]["fuente_ref"]
    recibo_decl = declaraciones[fuente_ref].get("recibo")
    adjudicadas = [fuente_ref] + ([recibo_decl["fuente_ref"]] if recibo_decl else [])
    revision_fuente = vista.revision_de[fuente_ref]
    rev_compromiso = vista.revision_de[compromiso_ref]
    m_compromiso = momento(rev_compromiso, revision_fuente)
    momentos_base = {"momento_compromiso": m_compromiso, "momento_regla": m_compromiso, "diagnostico": False}

    e1 = [evaluar_e1(vista, registro.directorio, ref, declaraciones[ref]) for ref in adjudicadas]
    uso = uso_global([x["uso_autorizado"] for x in e1])
    origenes = [{"fuente_ref": x["fuente_ref"], "origen": x["origen"]} for x in e1]
    operaciones = []
    detalle = {"formato": FORMATO_DETALLE, "version": "0.1", "codigo": VERSION_CODIGO,
               "compromiso_ref": compromiso_ref, "afirmacion_id": afirmacion_id, "tipo": afirmacion["tipo"],
               "E1": [{k: v for k, v in x.items() if k != "bytes"} for x in e1]}
    nota_regla = (f"momento_regla = momento del compromiso, que fija la regla de aceptación (Q4); el código que la "
                  f"ejecuta es {VERSION_CODIGO} y no se le atribuye antigüedad.")
    nota_mom = nota_regla + (" " + NOTA_PROSPECTIVA if m_compromiso == "prospectivo" else "")

    sin_bytes = [x for x in e1 if x["integridad_interna"] is None]
    internas = [x for x in e1 if x["integridad_interna"] is False]
    if internas or sin_bytes:
        # [R04a] Sin integridad interna no se sabe qué datos se evalúan: nada más se calcula ni se conserva.
        motivo = ("integridad interna: los bytes no coinciden con su artefacto.sha256" if internas
                  else "artefacto ausente: no se sabe qué datos se evaluarían")
        operaciones.append("SPEC008-OPERACION")
        evals = {"E1": _evaluacion(NO_CUMPLE if internas else NO_EVALUADO, "ninguno",
                                   f"{motivo} ({', '.join(x['fuente_ref'] for x in internas + sin_bytes)}). SPEC008-OPERACION.",
                                   base_refs=adjudicadas)}
        for e in EVALUACIONES[1:]:
            evals[e] = _evaluacion(NO_EVALUADO, "ninguno", f"No evaluado: {motivo}. Ningún resultado se conserva.")
        detalle["operaciones"] = operaciones
        return _contenido(compromiso_ref, afirmacion_id, evals, origenes), detalle

    # E1 [R05].
    e1_estado = NO_CUMPLE if any(x["estado"] == NO_CUMPLE for x in e1) else CUMPLE
    partes = []
    for x in e1:
        if x["huella_externa"] is None:
            partes.append(f"{x['fuente_ref']}: solo integridad interna (sin huella externa declarada); origen {x['origen']}.")
        elif x["huella_externa"]:
            partes.append(f"{x['fuente_ref']}: coincide con la huella declarada por {x['huella_declarada_por']} "
                          f"({x['huella_referencia']}); origen {x['origen']}.")
        else:
            partes.append(f"{x['fuente_ref']}: no coincide con la huella declarada por {x['huella_declarada_por']} "
                          f"({x['huella_referencia']}): dato no autenticado; origen {x['origen']}.")
    if uso == "diagnostico_matematico":
        partes.append("Uso: diagnóstico matemático; los resultados no se presentan como evidencia empírica (R04a).")
    evals = {"E1": _evaluacion(e1_estado, uso, " ".join(partes) + " " + NOTA_E1, base_refs=adjudicadas,
                               momentos=dict(momentos_base))}

    # Lectura: ausencia frente a dato mal formado.
    bytes_de = {x["fuente_ref"]: x["bytes"] for x in e1}
    filas, mal = leer_filas(bytes_de[fuente_ref], ctx)
    recibo = None
    if recibo_decl:
        recibo, mal_recibo = leer_recibo(bytes_de[recibo_decl["fuente_ref"]], recibo_decl)
        mal += [f"recibo: {m}" for m in mal_recibo]
    if mal:
        operaciones.append("SPEC008-OPERACION")
        detalle["operaciones"] = operaciones
        detalle["mal_formados"] = mal[:50]
        nota = (f"Dato mal formado en {fuente_ref} ({len(mal)}; primero: {mal[0]}). Es un fallo operativo "
                "(SPEC008-OPERACION), no evidencia científica negativa.")
        evals["E2"] = _evaluacion(NO_EVALUADO, uso, nota, base_refs=adjudicadas, momentos=dict(momentos_base))
        for e in EVALUACIONES[2:]:
            evals[e] = _evaluacion(FUERA_DE_ALCANCE, uso)
        for exigida in [e for e in exigidas(afirmacion) + opcionales(afirmacion) if e not in ("E1", "E2")]:
            base = sorted(afirmacion.get("prediccion_refs", [])) if exigida == "E3" else []
            evals[exigida] = _evaluacion(NO_EVALUADO, uso, nota, momentos=dict(momentos_base), base_refs=base or [fuente_ref])
        if "E5" in opcionales(afirmacion) and not any(t["afirmacion_ref"] == afirmacion_id for t in datos["familia"].get("testigos", [])):
            evals["E5"] = _evaluacion(FUERA_DE_CAPACIDAD, uso, "Sin testigos declarados: identificabilidad fuera de "
                                                              "capacidad (R10.1).")
        if "E7" in opcionales(afirmacion) and not datos.get("aplicabilidad"):
            evals["E7"] = _evaluacion(FUERA_DE_ALCANCE, uso)
        return _contenido(compromiso_ref, afirmacion_id, evals, origenes), detalle

    horizonte = ctx["reloj"]["horizonte"]
    ags = agregados(filas, horizonte)
    cob = cobertura(filas, afirmacion["observables"], ctx, "agregados", ags)
    # [R06a] Agregados calculables de la fuente, cada uno con sus prerrequisitos (los que faltan no figuran).
    detalle["agregados"] = {f"{rol}:{j}": dict(sorted(ag.items())) for (rol, j), ag in sorted(ags.items())}

    # E2 [R06].
    e2 = evaluar_e2(filas, _perfiles(ctx), _iniciales(ctx), horizonte, ctx["entradas_identicas_entre_brazos"],
                    recibo, recibo_decl["jornada"] if recibo_decl else None)
    if e2["certificados"]:
        primero = e2["certificados"][0]
        nota2 = (f"{len(e2['certificados'])} certificado(s) de incoherencia física; primero: {primero['regla']} "
                 f"({primero['brazo']}, jornada {primero['jornada']}, minuto {primero['minuto']}).")
        if not e2["cobertura_completa"]:
            nota2 += " Cobertura incompleta: no se afirma nada de las filas no evaluadas."
    elif e2["estado"] == CUMPLE:
        nota2 = ("Conservación, no negatividad, entregas no mayores que lo disponible, estado inicial declarado"
                 + (", recibo igual al CSV" if recibo else "")
                 + (", entradas idénticas entre brazos" if ctx["entradas_identicas_entre_brazos"] else "")
                 + " y entradas iguales al contexto común. E2 no comprueba capacidad ni ninguna ley de un modelo (R06, L6).")
    else:
        nota2 = ("Sin filas evaluables." if e2["estado"] == NO_EVALUADO
                 else "Cobertura incompleta sin fallo demostrado: faltan filas, valores o contexto declarado de algún grupo de la fuente.")
    nota2 += (" Alcance de E2: la fuente completa (R06, por fuente y brazo), no la máscara de la afirmación.")
    if e2["grupos_sin_contexto"]:
        nota2 += (" Grupos sin contexto declarado, examinados solo en las reglas que no dependen de él: "
                  + ", ".join(f"{b} jornada {j}" for b, j in e2["grupos_sin_contexto"]) + ".")
    evals["E2"] = _evaluacion(e2["estado"], uso, nota2, base_refs=adjudicadas, momentos=dict(momentos_base))
    detalle["E2"] = e2
    if afirmacion["tipo"] == "adecuacion":
        return _calcular_adecuacion(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas,
                                    evals, uso, origenes, detalle, operaciones, momentos_base, revision_fuente,
                                    rev_compromiso, fuente_ref, fallos)
    if afirmacion["tipo"] == "atribucion":
        return _calcular_atribucion(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas,
                                    evals, uso, origenes, detalle, operaciones, momentos_base, revision_fuente,
                                    rev_compromiso, fuente_ref, fallos, e1, e2, ags, cob, nota_mom)

    e3, m_pred = _registrar_e3(vista, almacen, afirmacion, ags, revision_fuente, uso, evals, detalle, momentos_base,
                               nota_mom, fuente_ref, cob)
    detalle["cobertura_filas"] = cob
    detalle["momentos"] = dict(momentos_base, momento_prediccion=m_pred, revision_fuente=revision_fuente,
                               revision_compromiso=rev_compromiso)
    for e in EVALUACIONES[3:]:
        evals[e] = _evaluacion(FUERA_DE_ALCANCE, uso, "Ninguna evaluación de este tipo la exige una predicción escalar (R02).")
    if operaciones:
        detalle["operaciones"] = operaciones
    return _contenido(compromiso_ref, afirmacion_id, evals, origenes), detalle


def _registrar_e3(vista, almacen, afirmacion, ags, revision_fuente, uso, evals, detalle, momentos_base, nota_mom,
                  fuente_ref, cob) -> tuple:
    """E3 [R07, R14, R15a] de una predicción escalar o de la vía E3 de una atribución."""
    e3 = evaluar_e3(vista, almacen, afirmacion, ags, revision_fuente)
    con_momento = [p["momento_prediccion"] for p in e3["por_prediccion"]]
    m_pred = "prospectivo" if all(m == "prospectivo" for m in con_momento) else "retrospectivo"
    resumen = {}
    if e3["valor"] is not None:
        resumen["en_envolvente"] = any(p["en_envolvente"] for p in e3["por_prediccion"])
        if any(p.get("en_valores_alcanzados") for p in e3["por_prediccion"]):
            resumen["en_valores_alcanzados"] = True
        elif all("en_valores_alcanzados" in p for p in e3["por_prediccion"]):
            resumen["en_valores_alcanzados"] = False
    nota3 = _nota_e3(e3)
    if e3["valor"] is not None:
        # [D2, D5] Naturaleza del resumen y del agregado.
        nota3 += (" El estado y los campos de resumen son auxiliares y existenciales: «cumple» y `en_envolvente` dicen "
                  "que alguna predicción citada contiene el valor; cada resultado individual está en el artefacto de "
                  "detalle. El agregado es el de la jornada completa, restricción de los agregados de jornada de T1 y "
                  "no de las predicciones escalares en general.")
    if m_pred == "prospectivo":
        nota3 += " " + NOTA_PROSPECTIVA
    nota3 += " " + nota_mom
    base3 = sorted(afirmacion["prediccion_refs"]) + [p["cifra_ref"] for p in e3["por_prediccion"]] + [fuente_ref]
    evals["E3"] = _evaluacion(e3["estado"], uso, nota3, base_refs=base3,
                              momentos=dict(momentos_base, momento_prediccion=m_pred), cobertura_filas=cob, **resumen)
    detalle["E3"] = e3
    return e3, m_pred


def _calcular_adecuacion(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas, evals, uso,
                         origenes, detalle, operaciones, momentos_base, revision_fuente, rev_compromiso, fuente_ref,
                         fallos) -> tuple[dict, dict]:
    """E4 de una afirmación de adecuación con su plan de diagnóstico (R08, R09, R13, R15, R15a) y E5 registrado
    (R10; Q1 del PR 6). E3, E6 y E7 quedan fuera de alcance."""
    fuera = "Ninguna afirmación de adecuación exige esta evaluación en T1 (R02)."
    for e in ("E3", "E6", "E7"):
        evals[e] = _evaluacion(FUERA_DE_ALCANCE, uso, fuera)
    detalle["momentos"] = dict(momentos_base, momento_regla="retrospectivo", diagnostico=True,
                               revision_fuente=revision_fuente, revision_compromiso=rev_compromiso)
    e4 = _bloque_e4(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas, evals, uso,
                    detalle, operaciones, momentos_base, fuente_ref, fallos)
    if operaciones:
        detalle["operaciones"] = operaciones
    contenido = _contenido(compromiso_ref, afirmacion_id, evals, origenes)
    if e4 is not None:
        contenido.update(e4["indicadores"])  # [C2] los cuatro indicadores en el nivel superior
    return contenido, detalle


def _bloque_e4(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas, evals, uso, detalle,
               operaciones, momentos_base, fuente_ref, fallos, delta=None):
    """E4 con su plan de diagnóstico y E5 registrado sobre el mismo detalle por modelo. Devuelve el detalle de
    E4 si hubo plan y realizaciones que examinar; None si E4 queda fuera de capacidad o sin plan."""
    ctx = datos["contexto_comun"]
    momentos4 = dict(momentos_base, momento_regla="retrospectivo", diagnostico=True)
    fam = diagnostico.familia(datos, afirmacion)
    testigos = sorted(m for m, f in fam.items() if f["rol"] == "testigo")
    motivos = diagnostico.limitaciones(ctx, afirmacion, filas)
    planes = diagnostico.planes_vinculados(vista, almacen, compromiso_ref, afirmacion_id)
    if motivos:
        # [Q4] Limitación del ejecutor pareado: ni exclusión ni fallo operativo.
        detalle["E4"] = {"estado": FUERA_DE_CAPACIDAD, "limitaciones": motivos}
        evals["E4"] = _evaluacion(FUERA_DE_CAPACIDAD, uso, diagnostico.NOTA_LIMITACION + "; ".join(motivos) + ".",
                                  base_refs=[fuente_ref], momentos=momentos4)
        detalle["E5"] = {"estado": FUERA_DE_CAPACIDAD}
        evals["E5"] = _evaluacion(FUERA_DE_CAPACIDAD, uso, (
            "Sin testigos declarados: identificabilidad fuera de capacidad (R10.1). " if not testigos else
            "E4 fuera de la capacidad del ejecutor: ningún testigo se puede examinar. ") +
            "No equivale a «sin contraejemplos».", momentos=momentos4)
        return None
    if len(planes) > 1:
        raise ErrorDeAdjudicacion([diag("SPEC008-OPERACION", f"{compromiso_ref}:{afirmacion_id}",
                                        f"más de un plan de diagnóstico vigente vinculado: {', '.join(r for r, _ in planes)}; "
                                        "no se registra ninguna adjudicación")])
    if not planes:
        detalle["E4"] = {"estado": NO_EVALUADO, "motivo": "sin plan de diagnóstico vinculado"}
        evals["E4"] = _evaluacion(NO_EVALUADO, uso, "No evaluado: no hay plan de diagnóstico vinculado a la afirmación, "
                                                    "luego ninguna realización ejecutada (R04, R15).",
                                  base_refs=[fuente_ref], momentos=momentos4)
        if testigos:
            detalle["E5"] = {"estado": NO_EVALUADO}
            evals["E5"] = _evaluacion(NO_EVALUADO, uso, "No evaluado: sin plan de diagnóstico, ningún testigo declarado "
                                                        "se ha ejecutado (R04, R10).", base_refs=[fuente_ref],
                                      momentos=momentos4)
        else:
            detalle["E5"] = {"estado": FUERA_DE_CAPACIDAD}
            evals["E5"] = _evaluacion(FUERA_DE_CAPACIDAD, uso, "Sin testigos declarados: identificabilidad fuera de "
                                                              "capacidad; no equivale a «sin contraejemplos» (R10.1).",
                                      momentos=momentos4)
        return None
    plan_ref, plan = planes[0]
    e4 = diagnostico.evaluar_e4(registro, vista, plan_ref, plan, datos, afirmacion, filas, fallos, delta)
    if any(m["fallidas"] for m in e4["modelos"]):
        operaciones.append("SPEC008-OPERACION")
    filas_esp = sum(m["cobertura_filas"]["esperadas"] for m in e4["modelos"] if m["rol"] == "rival")
    cob_r = {m["modelo_ref"]: m["cobertura_realizaciones"] for m in e4["modelos"]}
    cob_f = {m["modelo_ref"]: {k: m["cobertura_filas"][k] for k in ("esperadas", "recibidas", "evaluadas", "completa")}
             for m in e4["modelos"]}
    nota4 = diagnostico.nota_e4(e4)
    if delta:
        nota4 += (f" Fila Δ{delta['metrica']} (intervención menos referencia, jornadas "
                  f"{', '.join(str(j) for j in delta['jornadas'])}; tolerancia {delta['tolerancia']}): calculada con los "
                  "dos brazos de la misma corrida de cada realización; un residuo es un certificado y una fila Δ sin "
                  "evaluar impide la compatibilidad (Q2 del PR 6).")
    if any(m["fallidas"] for m in e4["modelos"]):
        nota4 += " Corridas fallidas: SPEC008-OPERACION; no son evidencia en contra."
    if filas_esp and uso == "diagnostico_matematico":
        nota4 += " Uso: diagnóstico matemático (R04a)."
    evals["E4"] = _evaluacion(e4["estado"], uso, nota4, base_refs=[plan_ref] + e4["corridas"] + [fuente_ref],
                              momentos=momentos4, cobertura_filas=cob_f, cobertura_realizaciones=cob_r)
    detalle["E4"] = e4
    detalle["cobertura_filas"] = cobertura(filas, afirmacion["observables"], ctx, "trayectoria",
                                           evaluadas_e4={tuple(k) for k in e4.pop("filas_evaluadas")})
    # [R10; Q1 del PR 6] E5 registrado sobre el mismo detalle por modelo.
    e5 = diagnostico.evaluar_e5(e4["modelos"])
    detalle["E5"] = e5
    evals["E5"] = _evaluacion(e5["estado"], uso, e5["nota"], base_refs=[plan_ref] + testigos if testigos else None,
                              momentos=momentos4, alcance=e5.get("alcance"),
                              testigos_indistinguibles=e5.get("testigos_indistinguibles"),
                              testigos_no_excluidos=e5.get("testigos_no_excluidos"))
    return e4


# --------------------------------------------------------------------------
# Atribución: E6 [R11, R11a, R04a] y E7 [R12] (PR 6)
# --------------------------------------------------------------------------

def _vigente(vista, ref: str) -> bool:
    versiones = vista.versiones.get(ref.rsplit("@", 1)[0])
    return bool(versiones) and clave_de(versiones[-1]) == ref


# [R12, S4; SPEC-008 0.2.4, D1 y D4] Comprobaciones del vocabulario contrastable. El universo de cada una lo fijan
# los grupos (brazo, jornada) declarados en el contexto antes del contraste (`contexto_comun.entradas.perfiles`), no
# los datos recibidos, la intersección de brazos presentes ni la máscara de E3/E4: una fuente parcial declara un
# universo menor en el contexto. Dentro del universo, un contraejemplo refuta aunque falten datos; sin él, cualquier
# obligación pendiente deja la comprobación no_evaluable; un universo vacío no tiene instancias y nunca es evidencia
# positiva; las observaciones fuera del universo no alteran el resultado. Cada comprobación devuelve su soporte
# (universo, operandos, recibidas, comprobadas, pendientes, contraejemplos y resultado), reconstruible sin inflar la
# cobertura de E4.
MAX_CONTRAEJEMPLOS_SOPORTE = 10


def _jornadas_declaradas(ctx: dict) -> list:
    return sorted({j for _, j in _perfiles(ctx)})


def _soporte(universo: dict, operandos: dict, recibidas: int, comprobadas: int, pendientes: list, contraejemplos: list,
             resultado: str, total_pendientes: int | None = None, **extra) -> dict:
    total = len(pendientes) if total_pendientes is None else total_pendientes
    return dict({"universo": universo, "operandos": operandos, "recibidas": recibidas, "comprobadas": comprobadas,
                 "pendientes": {"total": total, "detalle": pendientes},
                 "contraejemplos": {"total": len(contraejemplos), "primeros": contraejemplos[:MAX_CONTRAEJEMPLOS_SOPORTE]},
                 "resultado": resultado}, **extra)


def _resolver(contraejemplos: list, pendientes: list) -> str:
    return "no_cumple" if contraejemplos else "no_evaluable" if pendientes else "cumple"


def _sin_instancias(nombre: str, universo: dict, operandos: dict) -> dict:
    return {"resultado": "sin_instancias",
            "motivo": f"{nombre}: el contexto no declara ningún grupo; la comprobación carece de instancias y no aporta "
                      "evidencia positiva (D1)",
            "soporte": _soporte(universo, operandos, 0, 0, [], [], "sin_instancias")}


def _pendientes_por_jornada(claves) -> list:
    """Pares (jornada, minuto) pendientes en rangos compactos por jornada."""
    return [{"jornada": r["jornada"], "minutos": r["minutos"]} for r in rangos(("par", j, t) for j, t in claves)]


def _comprobar_entradas_identicas(filas: dict, ctx: dict) -> dict:
    """[R12, P4; AST-PR6 H3d; 0.2.4 D1] Universo de obligaciones: cada jornada con algún grupo declarado en el
    contexto, con el par (referencia, intervención) en cada minuto del horizonte. Observaciones autorizadas: solo las
    de los grupos declarados. Si un brazo de una jornada no está declarado, sus pares quedan pendientes y sus filas no
    se leen: no verifican ni refutan (exigir el par no autoriza leer un brazo no declarado). Un par autorizado,
    recibido y distinto es un contraejemplo (`no_cumple`) aunque falten datos en otro punto; un par incompleto,
    incluido un brazo declarado entero ausente, queda pendiente (`no_evaluable`). Las jornadas no declaradas no se
    leen."""
    horizonte = ctx["reloj"]["horizonte"]
    declarados = set(_perfiles(ctx))
    jornadas = _jornadas_declaradas(ctx)
    operandos = {"observable": ctx["columnas"]["entradas"], "brazos": list(ROLES), "minutos": [0, horizonte - 1]}
    universo = {"jornadas": jornadas, "pares": len(jornadas) * horizonte, "origen": "contexto_comun.entradas.perfiles"}
    autorizadas = {"grupos": [f"{b}:{j}" for b, j in sorted(declarados)], "origen": "contexto_comun.entradas.perfiles"}
    if not jornadas:
        return _sin_instancias("entradas idénticas entre brazos", universo, operandos)
    contraejemplos, faltantes, no_declarados, recibidas = [], [], [], 0
    for j in jornadas:
        sin_declarar = [rol for rol in ROLES if (rol, j) not in declarados]
        if sin_declarar:
            no_declarados.append({"jornada": j, "brazos": sin_declarar})
            faltantes += [(j, t) for t in range(horizonte)]
            continue
        for t in range(horizonte):
            a = (filas.get(("referencia", j, t)) or {}).get("entradas")
            b = (filas.get(("intervencion", j, t)) or {}).get("entradas")
            if a is None or b is None:
                faltantes.append((j, t))
                continue
            recibidas += 1
            if a != b:
                contraejemplos.append({"jornada": j, "minuto": t, "referencia": a, "intervencion": b})
    resultado = _resolver(contraejemplos, faltantes)
    soporte = _soporte(universo, operandos, recibidas, recibidas, _pendientes_por_jornada(faltantes), contraejemplos,
                       resultado, total_pendientes=len(faltantes), observaciones_autorizadas=autorizadas,
                       brazos_no_declarados=no_declarados)
    if contraejemplos:
        x = contraejemplos[0]
        motivo = (f"jornada {x['jornada']}, minuto {x['minuto']}: entradas {x['referencia']} (referencia) y "
                  f"{x['intervencion']} (intervención)" + (f"; {len(faltantes)} pares con alguna entrada no recibida"
                                                           if faltantes else ""))
    elif faltantes:
        j, t = faltantes[0]
        motivo = (f"sin contraejemplo; jornada {j}, minuto {t}: entradas no recibidas en algún brazo ({len(faltantes)} de "
                  f"{universo['pares']} pares del universo declarado pendientes)")
        if no_declarados:
            motivo = ("sin contraejemplo; par pendiente por brazo no declarado (sus filas no se leen) en " + ", ".join(
                f"jornada {x['jornada']} ({', '.join(x['brazos'])})" for x in no_declarados)
                + f" ({len(faltantes)} de {universo['pares']} pares del universo declarado pendientes)")
    else:
        motivo = f"entradas idénticas minuto a minuto en las jornadas declaradas {jornadas}"
    return {"resultado": resultado, "motivo": motivo, "soporte": soporte}


def _comprobar_estado_inicial(filas: dict, ctx: dict) -> dict:
    """[R11a; 0.2.4 D1, D2.3] Premisa `contexto_comun.estado_inicial_declarado`: coherencia observacional de cada
    estado inicial declarado. Universo: cada grupo declarado en el contexto. En cada uno, el cierre del minuto 0 es el
    estado inicial declarado más las entradas menos los entregados (la regla de estado inicial de E2). Un grupo
    declarado sin el minuto 0 completo queda pendiente; un contraejemplo refuta aunque falten datos en otro grupo. No
    compara brazos entre sí (eso es `contexto_comun.estado_inicial_igual_entre_brazos`)."""
    iniciales = _iniciales(ctx)
    grupos = sorted(iniciales)
    operandos = {"minuto": 0, "observables": [ctx["columnas"][f] for f in FISICOS],
                 "estado_inicial": "contexto_comun.estado_inicial"}
    universo = {"grupos": [f"{b}:{j}" for b, j in grupos], "origen": "contexto_comun.entradas.perfiles"}
    if not grupos:
        return _sin_instancias("estado inicial declarado", universo, operandos)
    contraejemplos, faltantes, recibidas = [], [], 0
    for g in grupos:
        r = filas.get((g[0], g[1], 0)) or {}
        a, d, z = r.get("entradas"), r.get("entregados"), r.get("pendientes")
        if None in (a, d, z):
            faltantes.append({"grupo": f"{g[0]}:{g[1]}", "minuto": 0})
            continue
        recibidas += 1
        if z != iniciales[g] + a - d or d > iniciales[g] + a:
            contraejemplos.append({"grupo": f"{g[0]}:{g[1]}", "declarado": iniciales[g], "entradas": a, "entregados": d,
                                   "pendientes": z})
    resultado = _resolver(contraejemplos, faltantes)
    soporte = _soporte(universo, operandos, recibidas, recibidas, faltantes, contraejemplos, resultado)
    if contraejemplos:
        motivo = "cierre del minuto 0 incompatible con el estado inicial declarado en " + ", ".join(
            x["grupo"].replace(":", " jornada ") for x in contraejemplos)
    elif faltantes:
        motivo = "sin contraejemplo; minuto 0 incompleto o ausente en " + ", ".join(
            x["grupo"].replace(":", " jornada ") for x in faltantes)
    else:
        motivo = f"estado inicial declarado coherente con el minuto 0 en los {len(grupos)} grupo(s) declarados"
    return {"resultado": resultado, "motivo": motivo, "soporte": soporte}


def _comprobar_estado_inicial_igual(filas: dict, ctx: dict) -> dict:
    """[S4; 0.2.4 D2] Premisa `contexto_comun.estado_inicial_igual_entre_brazos` (P1 de G05/G06: mismo estado inicial
    en ambos brazos). Universo: cada jornada con algún grupo declarado. Por jornada, dos fuentes de información con
    su procedencia: (1) la declaración del contexto (estado inicial de cada brazo); estados declarados distintos son
    un contraejemplo declarativo; (2) la observación: por conservación, el estado inicial que implica el minuto 0 de
    cada brazo es pendientes − entradas + entregados; dos estados implicados distintos son un contraejemplo
    observacional. La igualdad declarada no basta: solo hay verificación cuando ambos brazos de cada jornada tienen el
    minuto 0 completo y sus estados implicados coinciden. Un brazo no declarado queda pendiente y su minuto 0 no
    se lee (no verifica ni refuta); un minuto 0 incompleto también queda pendiente."""
    iniciales = _iniciales(ctx)
    jornadas = _jornadas_declaradas(ctx)
    operandos = {"minuto": 0, "observables": [ctx["columnas"][f] for f in FISICOS], "brazos": list(ROLES),
                 "estado_inicial": "contexto_comun.estado_inicial",
                 "estado_implicado": "pendientes − entradas + entregados del minuto 0 (conservación)"}
    universo = {"jornadas": jornadas, "origen": "contexto_comun.entradas.perfiles"}
    if not jornadas:
        return _sin_instancias("estado inicial igual entre brazos", universo, operandos)
    contraejemplos, faltantes, por_jornada, recibidas, comprobadas = [], [], [], 0, 0
    for j in jornadas:
        declarado = {rol: iniciales.get((rol, j)) for rol in ROLES}
        implicado = {}
        for rol in ROLES:
            if declarado[rol] is None:  # [0.2.4 D1] brazo no declarado: su minuto 0 no se lee
                continue
            r = filas.get((rol, j, 0)) or {}
            a, d, z = r.get("entradas"), r.get("entregados"), r.get("pendientes")
            if None not in (a, d, z):
                recibidas += 1
                implicado[rol] = z - a + d
        por_jornada.append({"jornada": j, "declarado": declarado, "implicado": {rol: implicado.get(rol) for rol in ROLES}})
        if None in declarado.values():
            faltantes.append({"jornada": j, "motivo": "estado inicial de algún brazo no declarado (brazo fuera del contexto)"})
        elif declarado["referencia"] != declarado["intervencion"]:
            contraejemplos.append({"jornada": j, "procedencia": "declaracion", "referencia": declarado["referencia"],
                                   "intervencion": declarado["intervencion"]})
            continue
        if len(implicado) == 2:
            comprobadas += 1
            if implicado["referencia"] != implicado["intervencion"]:
                contraejemplos.append({"jornada": j, "procedencia": "observacion", "referencia": implicado["referencia"],
                                       "intervencion": implicado["intervencion"]})
        elif None not in declarado.values():
            faltantes.append({"jornada": j, "motivo": "minuto 0 incompleto o ausente en algún brazo: la igualdad "
                                                      "declarada no está verificada observacionalmente"})
    resultado = _resolver(contraejemplos, faltantes)
    soporte = _soporte(universo, operandos, recibidas, comprobadas, faltantes, contraejemplos, resultado,
                       por_jornada=por_jornada, observaciones_autorizadas={
                           "grupos": [f"{b}:{j}" for b, j in sorted(iniciales)], "origen": "contexto_comun.entradas.perfiles"})
    if contraejemplos:
        x = contraejemplos[0]
        motivo = (f"jornada {x['jornada']}: estado inicial {'declarado' if x['procedencia'] == 'declaracion' else 'implicado por el minuto 0'} "
                  f"{x['referencia']} (referencia) y {x['intervencion']} (intervención)")
    elif faltantes:
        motivo = "sin contraejemplo; " + "; ".join(f"jornada {x['jornada']}: {x['motivo']}" for x in faltantes)
    else:
        motivo = f"estado inicial declarado e implicado por el minuto 0 iguales entre brazos en las jornadas {jornadas}"
    return {"resultado": resultado, "motivo": motivo, "soporte": soporte}


def _comprobar_perfiles_del_plan(vista, almacen, plan_ref: str, filas: dict, ctx: dict) -> dict:
    """[R12, C4, P4; 0.2.4 D1] Cada perfil de entradas observado en los grupos declarados está entre los perfiles del
    plan que produjo las predicciones (series leídas de las fuentes que el plan cita). Un grupo declarado completo
    fuera del plan es un contraejemplo aunque otro esté incompleto (AST-PR6 H3d); un grupo declarado incompleto o
    ausente queda pendiente. Un perfil declarado en el contexto que no está en el plan es una discordancia
    declarativa: se registra aparte y no sustituye a la observación."""
    from .analisis import datos_de_plan, serie_de_fuente
    horizonte = ctx["reloj"]["horizonte"]
    perfiles = _perfiles(ctx)
    grupos = sorted(perfiles)
    operandos = {"observable": ctx["columnas"]["entradas"], "plan": plan_ref, "minutos": [0, horizonte - 1]}
    universo = {"grupos": [f"{b}:{j}" for b, j in grupos], "origen": "contexto_comun.entradas.perfiles"}
    plan = datos_de_plan(vista, almacen, vista.por_clave.get(plan_ref))
    if plan is None:
        return {"resultado": "no_evaluable", "motivo": f"{plan_ref} no es un plan registrado",
                "soporte": _soporte(universo, operandos, 0, 0, [{"plan": plan_ref, "motivo": "plan no registrado"}], [],
                                    "no_evaluable")}
    series = set()
    for perfil in plan["perfiles"]:
        fuente = vista.por_clave.get(perfil.get("fuente_ref", ""))
        serie = serie_de_fuente(almacen, fuente, perfil["observable_id"], perfil["jornada"], perfil.get("brazo")) \
            if fuente else None
        if serie is None:
            motivo = f"{plan_ref}: perfil ilegible ({perfil.get('fuente_ref')}, jornada {perfil.get('jornada')})"
            return {"resultado": "no_evaluable", "motivo": motivo,
                    "soporte": _soporte(universo, operandos, 0, 0, [{"plan": plan_ref, "motivo": motivo}], [], "no_evaluable")}
        series.add(tuple(serie))
    if not grupos:
        return _sin_instancias("perfiles del plan", universo, operandos)
    fuera, incompletos, recibidas = [], [], 0
    for rol, j in grupos:
        observada = [(filas.get((rol, j, t)) or {}).get("entradas") for t in range(horizonte)]
        if any(x is None for x in observada):
            n = sum(1 for x in observada if x is None)
            incompletos.append({"grupo": f"{rol}:{j}", "minutos_pendientes": n})
            continue
        recibidas += 1
        if tuple(observada) not in series:
            fuera.append({"grupo": f"{rol}:{j}"})
    discordantes = [f"{rol}:{j}" for rol, j in grupos if tuple(perfiles[(rol, j)]) not in series]
    resultado = _resolver(fuera, incompletos)
    soporte = _soporte(universo, operandos, recibidas, recibidas, incompletos, fuera, resultado,
                       discordancias_declarativas=discordantes)
    g_fuera, g_inc = [x["grupo"] for x in fuera], [x["grupo"] for x in incompletos]
    if fuera:
        salida = {"resultado": "no_cumple", "perfil_fuera_del_plan": True, "grupos_fuera_del_plan": g_fuera,
                  "motivo": f"perfiles de entradas observados que no están entre los de {plan_ref}: {', '.join(g_fuera)}"
                            + (f"; grupos incompletos: {', '.join(g_inc)}" if g_inc else "")}
    elif incompletos:
        salida = {"resultado": "no_evaluable",
                  "motivo": f"sin contraejemplo; entradas incompletas o ausentes en los grupos declarados {', '.join(g_inc)}"}
    else:
        salida = {"resultado": "cumple", "perfil_fuera_del_plan": False,
                  "motivo": f"todos los perfiles observados de los grupos declarados están entre los de {plan_ref}"}
    if discordantes:
        salida["motivo"] += (f"; discordancia declarativa (perfil declarado fuera del plan, no es evidencia observacional): "
                             f"{', '.join(discordantes)}")
    salida["soporte"] = soporte
    return salida


def _comprobar(vista, almacen, ctx: dict, filas: dict, comprobacion: str):
    """Comprobación del vocabulario cerrado de T1, o None si está fuera de él."""
    if comprobacion == COMPROBACION_ENTRADAS:
        return _comprobar_entradas_identicas(filas, ctx)
    if comprobacion == COMPROBACION_ESTADO_INICIAL:
        return _comprobar_estado_inicial(filas, ctx)
    if comprobacion == COMPROBACION_INICIAL_IGUAL:
        return _comprobar_estado_inicial_igual(filas, ctx)
    if en_vocabulario(comprobacion):
        return _comprobar_perfiles_del_plan(vista, almacen, comprobacion[len(PREFIJO_PERFILES_PLAN):], filas, ctx)
    return None


def evaluar_e7(vista, almacen, datos: dict, filas: dict) -> dict:
    """[R12] Cada predicado de `aplicabilidad` con forma de comprobación sobre los datos y comprobación del
    vocabulario cerrado de T1 se evalúa; los demás quedan «desconocido» y la evaluación, `parcial`. El
    transporte a contextos no observados es fuera de capacidad en T1 y no se calcula."""
    predicados = []
    for it in datos.get("aplicabilidad", []):
        r = {"predicado": it["predicado"], "forma": it["forma"]}
        if it["forma"] != "comprobacion_sobre_datos":
            r.update(resultado="desconocido", motivo="forma «desconocido»: no hay comprobación sobre los datos")
        else:
            r["comprobacion"] = it["comprobacion"]
            res = _comprobar(vista, almacen, datos["contexto_comun"], filas, it["comprobacion"])
            r.update(res if res is not None else {"resultado": "desconocido", "motivo": "comprobación fuera del vocabulario de T1"})
        predicados.append(r)
    if not predicados:
        estado = FUERA_DE_ALCANCE
    elif any(r["resultado"] == "no_cumple" for r in predicados):
        estado = NO_CUMPLE
    elif any(r["resultado"] != "cumple" for r in predicados):
        estado = PARCIAL
    else:
        estado = CUMPLE
    return {"estado": estado, "predicados": predicados, "transporte": FUERA_DE_CAPACIDAD}


RESULTADO_PREMISA = {"cumple": "verificada", "no_cumple": "refutada"}


def contrastar_premisas(vista, almacen, datos: dict, filas: dict, afirmacion: dict) -> dict:
    """[R11a, S4] Resultado de cada premisa distinta del vocabulario contrastable que declaran las condiciones,
    con la evidencia autorizada disponible, cualquiera que sea su declaración y aunque no figure en
    `aplicabilidad`: `verificada`, `refutada` (existe un contraejemplo) o `desconocida` (incluida una comprobación
    sin instancias, que nunca es evidencia positiva). [0.2.4 D4] Con el soporte reconstruible de cada una: fuente,
    universo esperado, operandos, observaciones recibidas y comprobadas, pendientes y contraejemplos."""
    salida = {}
    fuente_ref = afirmacion["observables"][0]["fuente_ref"]
    for c in afirmacion.get("condiciones_informativas", []):
        for p in c["justificacion"]["premisas"]:
            if p["premisa"] in salida or not en_vocabulario(p["premisa"]):
                continue
            r = _comprobar(vista, almacen, datos["contexto_comun"], filas, p["premisa"])
            salida[p["premisa"]] = {"resultado": RESULTADO_PREMISA.get(r["resultado"], "desconocida"),
                                    "comprobacion": r["resultado"], "motivo": r["motivo"],
                                    "soporte": dict(r.get("soporte") or {}, fuente_ref=fuente_ref)}
    return salida


def evaluar_justificacion(vista, afirmacion: dict, c: dict, datos: dict | None = None) -> dict:
    """[R11a, S5; D1, A1] Tres niveles separados. Acreditación documental: la referencia existe, está vigente y es
    una decisión de clase justificacion_matematica (no vale otra clase, en particular la que registra un
    compromiso). Pertinencia (documental): el predicado de la condición es idéntico al que la justificación
    autoriza, las premisas declaradas incluyen todas las requeridas con su ámbito, y la conclusión coincide con
    la vía y la métrica (u «trayectorias») de la afirmación. [0.2.4, pertinencia entre instancias] Además, la
    instancia de la condición corresponde a la instancia de la conclusión: en la vía E3 (G05), la jornada del
    predicado es la jornada del Δ que mide E3; en la vía E4 (G06), la jornada del predicado es una de las jornadas
    cuyas trayectorias compara E4 (`jornadas_trayectorias`), y se registra cómo las compromete la afirmación
    (completa o parcial, tolerancias), sin extender el lema más allá de su enunciado: la separación la acredita E4.
    El lema sigue siendo
    reutilizable (una sola justificación registrada para cualquier jornada): lo que se comprueba es que se aplica
    con el mismo índice. Las celdas del predicado pueden quedar fuera de la máscara (lectura auxiliar, R11a).
    Comprobación matemática: siempre no_realizada."""
    ref = c["justificacion"]["ref"]
    el = vista.por_clave.get(ref)
    salida = {"ref": ref, "comprobacion_matematica": "no_realizada"}
    if el is None or el["tipo"] != "decision" or el["contenido"].get("clase") != CLASE_JUSTIFICACION:
        tipo = "inexistente" if el is None else (f"decisión de clase {el['contenido'].get('clase')}"
                                                if el["tipo"] == "decision" else f"elemento de tipo {el['tipo']}")
        return dict(salida, acreditacion_documental="invalida", pertinencia="no_evaluada",
                    motivo=f"{ref} no es una decisión de clase {CLASE_JUSTIFICACION} ({tipo})")
    if not _vigente(vista, ref):
        return dict(salida, acreditacion_documental="invalida", pertinencia="no_evaluada",
                    motivo=f"{ref} no es la versión vigente de la justificación")
    alcance = el["contenido"]["alcance"]
    salida.update(acreditacion_documental="valida", caracter=alcance["caracter"])
    motivos = []
    p = c["predicado"]
    autorizado = alcance["predicado"]
    if {k: p[k] for k in ("brazo", "agregado", "operador", "valor")} != autorizado:
        motivos.append(f"el predicado ({p['agregado']} de {p['brazo']} {p['operador']} {p['valor']}) no es el que autoriza "
                       f"la justificación ({autorizado['agregado']} de {autorizado['brazo']} {autorizado['operador']} "
                       f"{autorizado['valor']}); T1 no razona sobre umbrales equivalentes ni más fuertes")
    declaradas = {(x["premisa"], canon_ambito(x["ambito"])) for x in c["justificacion"]["premisas"]}
    faltan = [x["premisa"] + (f" ({canon_ambito(x['ambito'])})" if x["ambito"] != "familia" else "")
              for x in alcance["premisas_requeridas"] if (x["premisa"], canon_ambito(x["ambito"])) not in declaradas]
    if faltan:
        motivos.append(f"faltan premisas requeridas con su ámbito: {'; '.join(faltan)}")
    objeto = afirmacion.get("metrica") if c["via"] == "E3" else "trayectorias"
    if alcance["conclusion"] != {"via": c["via"], "objeto": objeto}:
        motivos.append(f"la conclusión autorizada ({alcance['conclusion']['via']}, {alcance['conclusion']['objeto']}) no es la "
                       f"de la condición y la afirmación ({c['via']}, {objeto})")
    if c["via"] == "E3":
        j = jornada_e3(afirmacion)
        salida["instancia"] = {"jornada_condicion": p["jornada"], "jornada_conclusion": j}
        if p["jornada"] != j:
            motivos.append(f"instancia: la condición se aplica a la jornada {p['jornada']} y el Δ{objeto} que mide E3 es el de la "
                           f"jornada {j}; el lema solo autoriza la condición sobre la misma jornada del Δ")
    else:
        js = jornadas_trayectorias(afirmacion)
        salida["instancia"] = {"jornada_condicion": p["jornada"], "jornadas_conclusion": js}
        if datos is not None and p["jornada"] in js:
            salida["instancia"]["proyeccion"] = _proyeccion_trayectorias(afirmacion, datos, p["jornada"])
        if p["jornada"] not in js:
            motivos.append(f"instancia: la condición se aplica a la jornada {p['jornada']}, cuyas trayectorias no compara E4 en "
                           f"esta afirmación (jornadas con ambos brazos en la máscara: {js or 'ninguna'}); el lema solo "
                           "justifica la distinción de las trayectorias de la misma jornada")
    salida["pertinencia"] = "incoherente" if motivos else "coherente"
    if motivos:
        salida["motivo"] = "; ".join(motivos)
    return salida


def _celdas_condicion(p: dict, ctx: dict) -> list:
    """[R11a] Celdas exactas que autoriza leer el predicado de una condición (las que su agregado necesita)."""
    horizonte = ctx["reloj"]["horizonte"]
    return [(p["brazo"], p["jornada"], t, NECESITA[p["agregado"]][0]) for t in minutos_agregado(p["agregado"], horizonte)]


def evaluar_condiciones(vista, almacen, datos: dict, afirmacion: dict, ags: dict, filas: dict) -> list:
    """[R11a] Por condición: comprobación del predicado sobre la fuente (valor observado y `se_cumple`,
    `no_se_cumple` o `no_evaluable`), con sus lecturas auxiliares; los tres niveles de la justificación; y cada
    premisa declarada con su declaración, su ámbito y su resultado (las del vocabulario se contrastan siempre;
    las demás son `no_contrastable` y solo pueden ser asumidas)."""
    ctx = datos["contexto_comun"]
    contrastes = contrastar_premisas(vista, almacen, datos, filas, afirmacion)
    fisico_col = {f: ctx["columnas"][f] for f in ("entregados", "pendientes")}
    mascara = set()
    for o in afirmacion["observables"]:
        f = next(k for k, v in fisico_col.items() if v == o["observable_id"])
        mascara |= {(*k, f) for k in _claves_mascara(o["mascara"])}
    salida = []
    for c in afirmacion.get("condiciones_informativas", []):
        p = c["predicado"]
        valor = (ags.get((p["brazo"], p["jornada"])) or {}).get(p["agregado"])
        resultado = "no_evaluable" if valor is None else \
            "se_cumple" if OPERADORES[p["operador"]](valor, p["valor"]) else "no_se_cumple"
        celdas = _celdas_condicion(p, ctx)
        recibidas = [k for k in celdas if (filas.get(k[:3]) or {}).get(k[3]) is not None]
        lecturas = {"brazo": p["brazo"], "jornada": p["jornada"], "observable": fisico_col[celdas[0][3]],
                    "minutos": [celdas[0][2], celdas[-1][2]], "celdas": len(celdas), "recibidas": len(recibidas),
                    "fuera_de_mascara": sum(1 for k in celdas if k not in mascara)}
        premisas = []
        for x in c["justificacion"]["premisas"]:
            r = contrastes.get(x["premisa"], {"resultado": "no_contrastable",
                                              "motivo": "fuera del vocabulario contrastable de T1: solo puede asumirse"})
            premisas.append({"premisa": x["premisa"], "declaracion": x["declaracion"], "ambito": copy.deepcopy(x["ambito"]),
                             "resultado": r["resultado"], "motivo": r["motivo"]})
            if "soporte" in r:  # [0.2.4 D4] la declaración y la evidencia que la contrasta, por separado
                premisas[-1]["soporte"] = copy.deepcopy(r["soporte"])
        salida.append({"via": c["via"], "predicado": copy.deepcopy(p), "valor_observado": valor, "comprobacion": resultado,
                       "lecturas_auxiliares": lecturas, "justificacion": evaluar_justificacion(vista, afirmacion, c, datos),
                       "premisas": premisas})
    return salida


def _txt_predicado(p: dict) -> str:
    return f"{p['agregado']} de {p['brazo']} (jornada {p['jornada']}) {p['operador']} {p['valor']} {p['unidad']}"


def _txt_premisa(p: dict) -> str:
    return p["premisa"] + ("" if p["ambito"] == "familia" else f" [{canon_ambito(p['ambito'])}]")


def _exclusion_e4(m: dict) -> str:
    """[R11.5, S3] Estado de exclusión de una rival en la vía E4."""
    if m["exclusion_exhaustiva"]:
        return "exhaustiva"
    return "puntos_explorados" if m["estado"] == NO_CUMPLE else "no_resuelta"


def evaluar_e6(afirmacion: dict, e1: list, e2: dict, e3: dict | None, e4: dict | None, e4_estado: str | None,
               e5: dict | None, condiciones: list) -> dict:
    """[R04a, R11] E6 en el orden de la precedencia: (2) dato no autenticado, (3) E2 no_cumple, (4) dominio
    compatible vacío, (5) R11.1–R11.4 por vía, parámetros libres por jornada, y separación por E3 y E4 con el
    conflicto entre vías antes del parcial (S3)."""
    vs = vias(afirmacion)

    def r(estado, motivo, **kw):
        return dict(estado=estado, motivo=motivo, **kw)

    no_aut = [x["fuente_ref"] for x in e1 if x["huella_externa"] is False]
    if no_aut:
        return r(ABSTENCION, f"dato no autenticado: {', '.join(no_aut)} no coincide con la huella externa que el "
                             "compromiso le atribuye (R04a)")
    if e2["estado"] == NO_CUMPLE:
        regla = e2["certificados"][0]["regla"] if e2.get("certificados") else "premisa del contexto"
        return r(ABSTENCION, f"E2 no_cumple ({regla}): la incoherencia física o la premisa violada no se borra con "
                             "ningún ajuste (R04a)")
    if e4 is not None and e4["indicadores"]["dominio_compatible_vacio"]:
        return r(NO_CUMPLE, "familia declarada sin realización compatible: todas las realizaciones del dominio "
                            "finito exhaustivo ejecutadas y certificadas como incompatibles; no se favorece a ninguna "
                            "rival por menor error (R09)")
    por_via = {v: [c for c in condiciones if c["via"] == v] for v in vs}
    pasos = (
        (1, lambda cs: [] if cs else ["sin condición"], "falta la condición informativa de la vía {v} (R11.1)"),
        (2, lambda cs: [c["justificacion"].get("motivo", "") for c in cs
                        if c["justificacion"]["acreditacion_documental"] != "valida"
                        or c["justificacion"]["pertinencia"] != "coherente"],
         "la justificación de la condición de la vía {v} no tiene acreditación documental válida o no es pertinente "
         "(R11.2); la comprobación matemática no la hace T1"),
        (3, lambda cs: [f"{_txt_predicado(c['predicado'])}: observado {c['valor_observado']}, {c['comprobacion']}"
                        for c in cs if c["comprobacion"] != "se_cumple"],
         "la condición informativa de la vía {v} no se cumple o no es evaluable sobre lo observado (R11.3)"),
        (4, lambda cs: [f"premisa refutada: {_txt_premisa(p)} ({p['motivo']})" for c in cs for p in c["premisas"]
                        if p["resultado"] == "refutada"],
         "una premisa de la condición de la vía {v} está refutada por los datos: queda impedida la inferencia que "
         "depende de ella (R11.4); una premisa de una hipótesis no excluye por sí sola esa hipótesis"),
        (4, lambda cs: [f"premisa a verificar sin resultado: {_txt_premisa(p)} ({p['motivo']})" for c in cs
                        for p in c["premisas"] if p["declaracion"] == "a_verificar" and p["resultado"] == "desconocida"],
         "premisa a verificar sin resultado en la condición de la vía {v} (R11.4): una premisa desconocida no se "
         "convierte en asumida"))
    for paso, fallos, texto in pasos:
        for v in vs:
            detalle = fallos(por_via[v])
            if detalle:
                return r(ABSTENCION, texto.format(v=v) + (f" [{'; '.join(d for d in detalle if d)}]" if paso > 1 else ""),
                         paso_r11=paso)
    ganador3 = ganador4 = None
    if "E3" in vs:
        preds = e3["por_prediccion"]
        if e3["valor"] is None:
            return r(NO_EVALUADO, "la vía E3 no tiene agregado observado: ninguna predicción comparada")
        if len(preds) < 2:
            return r(ABSTENCION, "sin separación: una sola predicción en la vía E3, no hay comparación (R11.5)")
        dentro = [p for p in preds if p["en_envolvente"]]
        if len(dentro) != 1:
            return r(ABSTENCION, f"sin separación predictiva: {len(dentro)} predicciones contienen el valor observado (R11.5)")
        ganador3 = dentro[0]["hipotesis_ref"]
    if afirmacion["parametros"] == "libres_por_jornada" and "E4" in vs:
        # [R11, S2; AST-PR6 H6] La vía E4 con parámetros por jornada no certifica la constancia. No se afirma que
        # no exista una realización compartida. Se conservan los ajustes de E4 y la preferencia de E3.
        rpv = {}
        if "E3" in vs:
            rpv["E3"] = {"favorece": ganador3}
        if e4 is not None:
            rpv["E4"] = {"ajustes": {m["hipotesis_ref"]: {"estado": m["estado"],
                                                          "vectores_compatibles": m["vectores_compatibles"]}
                                     for m in e4["modelos"] if m["rol"] == "rival"}}
        return r(ABSTENCION, MOTIVO_LIBRES_E4 + " (R11); no se afirma que no exista una realización compartida",
                 resultados_por_via=rpv)
    if "E4" in vs:
        if e4 is None:
            return r(FUERA_DE_CAPACIDAD if e4_estado == FUERA_DE_CAPACIDAD else NO_EVALUADO,
                     "la vía E4 no tiene detalle por modelo: " + ("fuera de la capacidad del ejecutor pareado"
                                                                  if e4_estado == FUERA_DE_CAPACIDAD else
                                                                  "sin plan de diagnóstico vinculado"))
        rivales = [m for m in e4["modelos"] if m["rol"] == "rival"]
        compatibles = sorted({m["hipotesis_ref"] for m in rivales if m["estado"] == CUMPLE})
        if len(compatibles) > 1:
            return r(ABSTENCION, f"sin separación: rivales compatibles múltiples en la vía E4 ({', '.join(compatibles)})")
        if not compatibles:
            if rivales and all(m["exclusion_exhaustiva"] for m in rivales):
                return r(NO_CUMPLE, "ninguna rival compatible: todas excluidas exhaustivamente en la vía E4; un testigo "
                                    "compatible no favorece a ninguna rival (R08)")
            if all(m["estado"] == NO_EVALUADO for m in rivales) and "E3" not in vs:
                return r(NO_EVALUADO, "ninguna rival evaluada en la vía E4 y ninguna otra vía: sin base (R04)")
            return r(PARCIAL, "rivales no resueltas en la vía E4: ninguna compatible y alguna sin exclusión exhaustiva")
        ganador4 = compatibles[0]
        exclusion = {m["hipotesis_ref"]: _exclusion_e4(m) for m in sorted(rivales, key=lambda m: m["hipotesis_ref"])
                     if m["hipotesis_ref"] != ganador4}
        if ganador3 and ganador3 != ganador4:
            # [R11.5, S3; D4] El conflicto entre vías se comprueba antes del parcial por exclusión incompleta y
            # conserva el resultado de cada vía.
            return r(ABSTENCION, f"sin separación: vías en conflicto (E3 favorece {ganador3}, E4 favorece {ganador4})",
                     resultados_por_via={"E3": {"favorece": ganador3},
                                         "E4": {"compatible": ganador4, "exclusion": exclusion}})
        no_excluidas = sorted(h for h, x in exclusion.items() if x != "exhaustiva")
        if no_excluidas:
            return r(PARCIAL, "exclusión de rivales incompleta: alguna otra rival solo está excluida en los puntos "
                              "explorados o queda sin resolver (R11.5)", alcance="relativa_a_puntos_explorados",
                     favorece=ganador4, rivales_no_excluidas=no_excluidas)
    favorece = ganador4 or ganador3
    identificada = ganador4 is not None and e5 is not None and e5["estado"] == CUMPLE
    salida = r(CUMPLE, "separación condicionada", favorece=favorece,
               alcance="identificada_frente_a_testigos" if identificada else "preferencia_condicionada",
               naturaleza="estructural_condicionada" if ganador4 else "solo_predictiva")
    if afirmacion["parametros"] == "libres_por_jornada":
        salida["nota_parametros"] = ("parámetros libres por jornada: la preferencia es solo predictiva y no afirma "
                                     "constancia paramétrica ni atribución estructural (R11)")
    if ganador3:
        p = next(p for p in e3["por_prediccion"] if p["hipotesis_ref"] == ganador3 and p["en_envolvente"])
        if "en_valores_alcanzados" in p:
            salida["en_valores_alcanzados"] = p["en_valores_alcanzados"]
    return salida


def _calcular_atribucion(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas, evals, uso,
                         origenes, detalle, operaciones, momentos_base, revision_fuente, rev_compromiso, fuente_ref,
                         fallos, e1, e2, ags, cob, nota_mom) -> tuple[dict, dict]:
    """[R02, R11, R12, R15a; PR 6] Atribución: E3 y/o E4 según sus vías (E4 con fila Δ si declara métrica), E5
    registrado con vía E4, E7 con el vocabulario cerrado y E6 con la precedencia de R04a."""
    ctx = datos["contexto_comun"]
    vs = vias(afirmacion)
    horizonte = ctx["reloj"]["horizonte"]
    e3 = m_pred = None
    if "E3" in vs:
        e3, m_pred = _registrar_e3(vista, almacen, afirmacion, ags, revision_fuente, uso, evals, detalle, momentos_base,
                                   nota_mom, fuente_ref, cob)
    else:
        evals["E3"] = _evaluacion(FUERA_DE_ALCANCE, uso, "La atribución no cita predicciones: sin vía E3 (R02).")
    e4 = None
    if "E4" in vs:
        delta = None
        if afirmacion.get("metrica"):
            m = afirmacion["metrica"]
            jornadas = diagnostico.jornadas_delta(afirmacion)
            tol = {t["observable_id"]: t["valor"] for t in datos["regla_aceptacion"]["tolerancias"]}
            observado = {}
            for j in jornadas:  # [R06a] sin los prerrequisitos del agregado en un brazo, el Δ observado no tiene valor
                a, b = ((ags.get((rol, j)) or {}).get(m) for rol in ("intervencion", "referencia"))
                observado[j] = None if a is None or b is None else a - b
            if jornadas:
                delta = {"metrica": m, "jornadas": jornadas, "observado": observado,
                         "tolerancia": tol.get(f"delta_{m}", 0), "horizonte": horizonte}
        e4 = _bloque_e4(registro, vista, almacen, compromiso_ref, afirmacion_id, datos, afirmacion, filas, evals, uso,
                        detalle, operaciones, momentos_base, fuente_ref, fallos, delta)
    else:
        if "cobertura_filas" not in detalle:
            detalle["cobertura_filas"] = cob
        for e in ("E4", "E5"):
            evals[e] = _evaluacion(FUERA_DE_ALCANCE, uso, "La atribución no tiene vectores de dominio: sin vía E4 (R02).")
    if "E3" in vs and "cobertura_filas" not in detalle:
        detalle["cobertura_filas"] = cob

    # E7 [R12].
    e7 = evaluar_e7(vista, almacen, datos, filas)
    detalle["E7"] = e7
    if e7["estado"] == FUERA_DE_ALCANCE:
        evals["E7"] = _evaluacion(FUERA_DE_ALCANCE, uso, "El compromiso no declara predicados de aplicabilidad (R02).")
    else:
        partes = [f"«{x['predicado']}»: {x['resultado']} ({x['motivo']})." for x in e7["predicados"]]
        planes_e7 = [x["comprobacion"][len(PREFIJO_PERFILES_PLAN):] for x in e7["predicados"]
                     if x.get("comprobacion", "").startswith(PREFIJO_PERFILES_PLAN)]
        evals["E7"] = _evaluacion(e7["estado"], uso, " ".join(partes) + " El transporte a contextos no observados queda "
                                  "fuera de capacidad en T1 (R12).", base_refs=[fuente_ref] + sorted(set(planes_e7)),
                                  momentos=dict(momentos_base))

    # E6 [R04a, R11, R11a].
    condiciones = evaluar_condiciones(vista, almacen, datos, afirmacion, ags, filas)
    detalle["lecturas_auxiliares"] = [dict(c["lecturas_auxiliares"], via=c["via"]) for c in condiciones
                                      if c["lecturas_auxiliares"]["fuera_de_mascara"]]
    # [0.2.4 D4] Lecturas de las premisas contrastadas: universo, operandos, recibidas, comprobadas, pendientes y
    # contraejemplos de cada comprobación. Son lecturas auxiliares de las premisas: no entran en la cobertura de E4.
    lecturas_premisas = {}
    for c in condiciones:
        for p in c["premisas"]:
            if "soporte" in p and p["premisa"] not in lecturas_premisas:
                lecturas_premisas[p["premisa"]] = dict(p["soporte"], premisa=p["premisa"], resultado_premisa=p["resultado"])
    if lecturas_premisas:
        detalle["lecturas_premisas"] = [lecturas_premisas[k] for k in sorted(lecturas_premisas)]
    e6 = evaluar_e6(afirmacion, e1, detalle["E2"], e3, e4, evals["E4"]["estado"] if "E4" in vs else None,
                    detalle.get("E5") if "E4" in vs else None, condiciones)
    diag6 = "E4" in vs
    momentos6 = dict(momentos_base, diagnostico=diag6)
    if diag6:
        momentos6["momento_regla"] = "retrospectivo"
    if m_pred:
        momentos6["momento_prediccion"] = m_pred
    prospectiva = not diag6 and all(momentos6.get(k) == "prospectivo"
                                    for k in ("momento_prediccion", "momento_compromiso", "momento_regla"))
    momento_atribucion = "prospectivo" if prospectiva else "retrospectivo"
    hipotesis = sorted(r["hipotesis_ref"] for r in datos["familia"]["rivales"])
    condicionada = None
    if e6["estado"] in (CUMPLE, PARCIAL) and "favorece" in e6:
        familia_p = {}
        por_hipotesis = {}
        for c in condiciones:
            for p in c["premisas"]:
                x = {"premisa": p["premisa"], "declaracion": p["declaracion"], "resultado": p["resultado"]}
                if p["ambito"] == "familia":
                    familia_p.setdefault(p["premisa"], x)
                else:  # [R11a] una premisa de una hipótesis se registra bajo ella y no se extiende a la familia
                    for h in p["ambito"]["hipotesis"]:
                        if x not in por_hipotesis.setdefault(h, []):
                            por_hipotesis[h].append(x)
        condicionada = {
            "familia": hipotesis, "vias": vs,
            "condiciones": [{"via": c["via"], "predicado": c["predicado"], "valor_observado": c["valor_observado"],
                             "comprobacion": c["comprobacion"], "justificacion_ref": c["justificacion"]["ref"],
                             "justificacion": {k: c["justificacion"][k] for k in
                                               ("acreditacion_documental", "pertinencia", "comprobacion_matematica", "caracter")}}
                            for c in condiciones],
            "premisas_verificadas": [x for _, x in sorted(familia_p.items()) if x["resultado"] == "verificada"],
            "premisas_asumidas": [x for _, x in sorted(familia_p.items()) if x["resultado"] != "verificada"],
            "premisas_por_hipotesis": {h: sorted(xs, key=lambda x: x["premisa"]) for h, xs in sorted(por_hipotesis.items())}}
        for k in ("naturaleza", "en_valores_alcanzados", "rivales_no_excluidas"):
            if k in e6:
                condicionada[k] = e6[k]
    nota6 = f"E6 {e6['estado']}: {e6['motivo']}."
    if e6["estado"] == CUMPLE:
        nota6 += (f" Favorece {e6['favorece']} dentro de la familia declarada ({', '.join(hipotesis)}), condicionada a "
                  f"las vías {', '.join(vs)} y a sus condiciones informativas; alcance {e6['alcance']}"
                  + (" (frente a los testigos declarados, nunca identificación general)"
                     if e6["alcance"] == "identificada_frente_a_testigos" else "")
                  + ". No cambia la disposición de ninguna hipótesis (SPEC-001 R11, C15).")
        if e6.get("en_valores_alcanzados") is False:
            nota6 += " El valor observado está en la envolvente de la favorecida sin ser un valor alcanzado del plan (R14)."
        if e6.get("nota_parametros"):
            nota6 += " La " + e6["nota_parametros"] + "."
        nota6 += (" Justificaciones: acreditación documental y pertinencia comprobadas; la comprobación matemática no "
                  "la realiza T1 (no_realizada).")
    if uso == "diagnostico_matematico":
        nota6 += " Uso: diagnóstico matemático; no se presenta como evidencia empírica (R04a)."
    nota6 += f" Atribución {momento_atribucion} (R15a)."
    if prospectiva:
        nota6 += " " + NOTA_PROSPECTIVA
    base6 = sorted({c["justificacion"]["ref"] for c in condiciones})
    if "E3" in vs:
        base6 += sorted(afirmacion["prediccion_refs"])
    if e4 is not None:
        base6.append(e4["plan_ref"])
    base6.append(fuente_ref)
    evals["E6"] = _evaluacion(e6["estado"], uso, nota6, base_refs=base6, momentos=momentos6,
                              favorece=e6.get("favorece"), alcance=e6.get("alcance"), condicionada_a=condicionada,
                              resultados_por_via=e6.get("resultados_por_via"))
    detalle["E6"] = dict(e6, condiciones=condiciones, momento_atribucion=momento_atribucion)
    detalle["momentos"] = dict(momentos6, atribucion=momento_atribucion, revision_fuente=revision_fuente,
                               revision_compromiso=rev_compromiso)
    if operaciones:
        detalle["operaciones"] = operaciones
    contenido = _contenido(compromiso_ref, afirmacion_id, evals, origenes)
    if e4 is not None:
        contenido.update(e4["indicadores"])  # [C2] como en la adecuación
    return contenido, detalle


def _contenido(compromiso_ref, afirmacion_id, evals, origenes) -> dict:
    return {"compromiso_ref": compromiso_ref, "afirmacion_id": afirmacion_id, "evaluaciones": evals,
            "origenes": sorted(origenes, key=lambda o: o["fuente_ref"])}


def _id_adjudicacion(compromiso_ref: str, afirmacion_id: str) -> str:
    base = f"adj-{compromiso_ref.replace('@', 'v')}-{afirmacion_id}"
    return base[:128]


def adjudicar(registro, compromiso_ref: str, afirmacion_id: str, fallos: dict | None = None) -> dict:
    """Calcula y registra la adjudicación con el actor motor/adjudicacion (C16), en un lote propio (C17),
    sobre un compromiso confirmado (C18). Devuelve el recibo del registro con las operaciones fallidas.
    `fallos`: {escenario_id: diagnósticos} que devolvió analisis.correr_plan para el plan de diagnóstico
    (Q5); sin esa información, un escenario sin corrida cuenta como pendiente."""
    contenido, detalle = calcular(registro, compromiso_ref, afirmacion_id, fallos)
    texto = json.dumps(detalle, sort_keys=True, ensure_ascii=False, indent=1).encode("utf-8")
    sha = Almacen(registro.directorio).guardar(texto)
    contenido["artefacto"] = {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}
    derivado = [compromiso_ref] + sorted({o["fuente_ref"] for o in contenido["origenes"]})
    if isinstance(detalle.get("E4"), dict) and "plan_ref" in detalle["E4"]:
        # [C1] El plan y las corridas van en derivado_de y base_refs, nunca en `origenes`.
        derivado += [detalle["E4"]["plan_ref"]] + detalle["E4"]["corridas"]
    el = {"id": _id_adjudicacion(compromiso_ref, afirmacion_id), "tipo": "adjudicacion",
          "motivo": f"Adjudicación de {afirmacion_id} del compromiso {compromiso_ref} (SPEC-008)",
          "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": derivado},
                        "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
          "contenido": contenido}
    recibo = registro.proponer(dict(MOTOR_ADJUDICACION), registro.cabecera["id"], registro.revision,
                               f"adjudicacion-{registro.revision}-{sha[:16]}", [el])
    recibo = copy.deepcopy(recibo)
    recibo["operaciones"] = detalle.get("operaciones", [])
    return recibo


__all__ = ["ESQUEMA_COMPROMISO", "ErrorDeAdjudicacion", "VERSION_CODIGO", "adjudicar", "agregados", "calcular",
           "cobertura", "comparar_prediccion", "contrato_spec008", "evaluar_condiciones", "evaluar_e1", "evaluar_e2",
           "evaluar_e3", "evaluar_e6", "evaluar_e7", "evaluar_justificacion", "contrastar_premisas", "exigidas", "opcionales", "vias",
           "estado_sellado", "instalar", "invariantes_adjudicacion", "leer_compromiso", "leer_filas", "momento", "origen_de", "rangos", "resolver_estado",
           "uso_autorizado", "uso_global", "validar_compromiso"]
