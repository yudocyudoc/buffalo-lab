"""Discriminabilidad, envolventes y contraste de reproducción (SPEC-006 v0.4, cambios a-c).

Procedimientos generales sobre un plan de exploración registrado: ninguna regla menciona un
mecanismo concreto, y todas son simétricas ante el intercambio de etiquetas de las hipótesis
[R10]. Cada requisito citado entre corchetes remite a docs/specs/SPEC-006-discriminabilidad.md.
"""
from __future__ import annotations

import csv
import io
import itertools
import json
import math
import re
from collections import Counter

from . import diagnostico
from .contrato import MECANISMOS, MENU, METRICAS, REFERENCIA
from .ejecutor import (PERIODO_JORNADA, Almacen, ErrorDeEjecucion, colas, manifiesto, resultados_de,
                       variables_delta)
from .registro import diag

ACTOR = {"clase": "motor", "id": "analisis"}
FRASE = ("si la jornada 6 presenta un perfil fuera de los explorados, el delta puede quedar fuera de la "
         "envolvente aun con el mecanismo correcto")
FRASE_ALCANZADOS = "un valor dentro del intervalo puede no estar entre los valores alcanzados por las corridas"
TOLERANCIA_NUMERICA = 1e-9


class ErrorDeAnalisis(Exception):
    def __init__(self, diagnosticos):
        super().__init__("; ".join(f"{d['codigo']}: {d['mensaje']}" for d in diagnosticos))
        self.diagnosticos = diagnosticos


def _error(codigo, lugar, mensaje):
    raise ErrorDeAnalisis([diag(codigo, lugar, mensaje)])


def _id_seguro(*partes) -> str:
    texto = "-".join(str(p) for p in partes).lower().replace("@", "v")
    texto = re.sub(r"[^a-z0-9_.-]+", "-", texto).strip("-._")
    return texto[:128]


def _sin_version(ref: str) -> str:
    return ref.rsplit("@", 1)[0]


# --------------------------------------------------------------------------
# Fuentes y artefactos
# --------------------------------------------------------------------------

def _filas_fuente(almacen: Almacen, fuente: dict) -> list:
    artefacto = fuente["contenido"].get("artefacto")
    if not artefacto:
        return []
    try:
        return list(csv.DictReader(io.StringIO(almacen.leer(artefacto["sha256"]).decode("utf-8"))))
    except (ErrorDeEjecucion, UnicodeDecodeError):
        return []


def serie_de_fuente(almacen: Almacen, fuente: dict, observable_id: str, jornada, brazo: str | None = None) -> list | None:
    """Serie de 60 minutos de un observable en una jornada (y en un brazo, si la fuente tiene columna brazo:
    SPEC-003 0.3.1), o None si la fuente no la tiene."""
    filas = _filas_fuente(almacen, fuente)
    con_brazos = bool(filas) and "brazo" in filas[0]
    if con_brazos != (brazo is not None):
        return None
    datos = sorted((int(f["minuto"]), float(f[observable_id])) for f in filas
                   if observable_id in f and f[observable_id] not in (None, "") and str(f.get("jornada")) == str(jornada)
                   and (brazo is None or f.get("brazo") == brazo))
    if [m for m, _ in datos] != list(range(60)):
        return None
    return [v for _, v in datos]


def _orden_jornada(j: str):
    return (0, int(j), "") if j.lstrip("-").isdigit() else (1, 0, j)


def cobertura_de_fuente(almacen: Almacen, fuente: dict, observables) -> dict:
    """[R04, 0.4a] Jornadas de la fuente contrastada: recibidas (alguna fila con valor de algún observable que
    distingue) y completas (serie de 60 minutos de cada uno). Una jornada parcial sigue siendo recibida."""
    observables = list(observables)
    recibidas = {str(f.get("jornada")) for f in _filas_fuente(almacen, fuente)
                 if any(f.get(o) not in (None, "") for o in observables)}
    completas = {j for j in recibidas if all(serie_de_fuente(almacen, fuente, o, j) is not None for o in observables)}
    return {"recibidas": sorted(recibidas, key=_orden_jornada), "completas": sorted(completas, key=_orden_jornada)}


# --------------------------------------------------------------------------
# Plan [R01]
# --------------------------------------------------------------------------

def datos_de_plan(vista, almacen: Almacen, decision: dict | None):
    """Devuelve el contenido del artefacto si la decisión es un plan (artefacto JSON con escenarios)."""
    if not decision or decision.get("tipo") != "decision":
        return None
    artefacto = decision.get("contenido", {}).get("artefacto")
    if not isinstance(artefacto, dict) or "sha256" not in artefacto:
        return None
    try:
        datos = json.loads(almacen.leer(artefacto["sha256"]))
    except (ErrorDeEjecucion, ValueError):
        return None
    return datos if isinstance(datos, dict) and "escenarios" in datos else None


def rivales(vista) -> dict:
    """Hipótesis cuyo mecanismo está declarado en E0, cualquiera que sea su disposición: {id: versión vigente}."""
    salida = {}
    for eid, versiones in vista.versiones.items():
        el = versiones[-1]
        if el["tipo"] == "hipotesis" and el["contenido"].get("mecanismo_propuesto") in MECANISMOS:
            salida[eid] = el
    return salida


def _clave_escenario(tipo, modelo_ref, hipotesis_ref, parametros, series, intervencion):
    return (tipo, modelo_ref, hipotesis_ref, json.dumps(parametros, sort_keys=True),
            json.dumps(series, sort_keys=True), intervencion)


def escenarios_esperados(datos: dict) -> Counter:
    """Producto cartesiano de valores por perfiles (reproducción) y por intervenciones (predicción)."""
    esperados = Counter()
    for modelo_ref, cfg in sorted(datos["modelos"].items()):
        nombres = sorted(cfg["parametros"])
        for combo in itertools.product(*[cfg["parametros"][n]["valores"] for n in nombres]):
            base = dict(zip(nombres, combo))
            for perfil in datos["perfiles"]:
                series = {cfg["entrada"]: perfil}
                for tipo, codigo in [("reproduccion", REFERENCIA)] + [("prediccion", c) for c in datos["intervenciones"]]:
                    params = dict(base, **cfg["intervencion"]["valores"][codigo])
                    esperados[_clave_escenario(tipo, modelo_ref, cfg["hipotesis_ref"], params, series, codigo)] += 1
    return esperados


def _valor_admitido(supuesto: dict, valor) -> bool:
    c, inc = supuesto["contenido"], supuesto["atributos"]["incertidumbre"]
    if "valor" in c:
        return valor == c["valor"]
    if inc.get("forma") == "intervalo":
        return inc["minimo"] <= valor <= inc["maximo"]
    return False


def validar_plan(vista, almacen: Almacen, decision: dict) -> list:
    """[R01] Diagnósticos SPEC006-PLAN de un plan; lista vacía si es válido."""
    clave = f"{decision['id']}@{decision['version']}" if "version" in decision else decision.get("id", "plan")
    errores = []

    def err(mensaje):
        errores.append(diag("SPEC006-PLAN", clave, mensaje))

    datos = datos_de_plan(vista, almacen, decision)
    if datos is None:
        err("la decision no identifica en contenido.artefacto un plan con escenarios")
        return errores
    if diagnostico.es_plan_diagnostico(datos):
        # [0.4 d/e] Plan de diagnóstico vinculado a un compromiso (SPEC-008 R15): reglas propias. Los planes
        # de predicción conservan todos los requisitos de abajo, sin debilitarlos.
        return diagnostico.validar_plan_diagnostico(vista, almacen, decision, datos)
    if decision["contenido"].get("clase") != "avance":
        err("el plan es una decision de clase avance")
    requeridos = {"modelos": dict, "perfiles": list, "intervenciones": list, "conteo": dict, "escenarios": list, "brazos": dict}
    for campo, tipo in requeridos.items():
        if not isinstance(datos.get(campo), tipo):
            err(f"el artefacto del plan necesita '{campo}'")
    tol = datos.get("tolerancia")
    if not isinstance(tol, (int, float)) or isinstance(tol, bool) or not math.isfinite(tol) or tol < 0:
        err("la tolerancia es un número finito no negativo")
    if errores:
        return errores
    derivado = set(decision["atributos"]["procedencia"].get("derivado_de", []))

    # Rivales: todas, cualquiera que sea su disposición.
    cubiertas = {_sin_version(cfg.get("hipotesis_ref", "")) for cfg in datos["modelos"].values() if isinstance(cfg, dict)}
    for hid in sorted(set(rivales(vista)) - cubiertas):
        err(f"el plan omite la hipótesis rival {hid}")

    # Intervenciones del menú.
    ajenas = [c for c in datos["intervenciones"] if c not in MENU]
    if ajenas:
        err(f"intervenciones fuera del menú del contrato: {', '.join(map(str, ajenas))}")
    if not datos["perfiles"]:
        err("el plan no tiene perfiles")

    # Perfiles: jornadas observadas de una fuente.
    for perfil in datos["perfiles"]:
        fuente = vista.por_clave.get(perfil.get("fuente_ref")) if isinstance(perfil, dict) else None
        if fuente is None or fuente["tipo"] != "fuente" or set(perfil) != {"fuente_ref", "observable_id", "jornada"}:
            err(f"el perfil {perfil} no es una jornada de una fuente del expediente")
            continue
        if serie_de_fuente(almacen, fuente, perfil["observable_id"], perfil["jornada"]) is None:
            err(f"el perfil {perfil} no es una jornada observada de su fuente")
        if perfil["fuente_ref"] not in derivado:
            err(f"el derivado_de del plan no incluye la fuente {perfil['fuente_ref']}")

    # Modelos, parámetros e intervenciones.
    for modelo_ref, cfg in datos["modelos"].items():
        modelo = vista.por_clave.get(modelo_ref)
        if modelo is None or modelo["tipo"] != "modelo" or not isinstance(cfg, dict):
            err(f"{modelo_ref} no es un modelo del expediente")
            continue
        if modelo_ref not in derivado:
            err(f"el derivado_de del plan no incluye el modelo {modelo_ref}")
        hip = vista.por_clave.get(cfg.get("hipotesis_ref"))
        if hip is None or hip["tipo"] != "hipotesis":
            err(f"{modelo_ref}: hipotesis_ref no es una hipótesis del expediente")
        if not isinstance(cfg.get("entrada"), str):
            err(f"{modelo_ref}: falta la constante de entrada")
        if modelo_ref not in datos["brazos"]:
            err(f"{modelo_ref}: el plan no declara sus brazos (SPEC-003 R14)")
        parametros = cfg.get("parametros")
        intervencion = cfg.get("intervencion")
        if not isinstance(parametros, dict) or not isinstance(intervencion, dict):
            err(f"{modelo_ref}: faltan parámetros o intervención")
            continue
        for nombre, p in parametros.items():
            sup = vista.por_clave.get(p.get("origen")) if isinstance(p, dict) else None
            valores = p.get("valores") if isinstance(p, dict) else None
            if sup is None or sup["tipo"] != "supuesto" or not isinstance(valores, list) or not valores:
                err(f"{modelo_ref}: el parámetro {nombre} necesita un supuesto de origen y valores")
                continue
            if p["origen"] not in derivado:
                err(f"el derivado_de del plan no incluye el supuesto {p['origen']}")
            if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and _valor_admitido(sup, v) for v in valores):
                err(f"{modelo_ref}: valores de {nombre} fuera de su supuesto")
            inc = sup["atributos"]["incertidumbre"]
            if "valor" not in sup["contenido"] and inc.get("forma") == "intervalo":
                if inc["minimo"] not in valores or inc["maximo"] not in valores:
                    err(f"{modelo_ref}: {nombre} debe explorar el mínimo y el máximo de su supuesto")
        origenes, por_codigo = intervencion.get("origenes"), intervencion.get("valores")
        if not isinstance(origenes, dict) or not isinstance(por_codigo, dict):
            err(f"{modelo_ref}: la intervención necesita origenes y valores")
            continue
        for codigo in [REFERENCIA] + list(datos["intervenciones"]):
            vals = por_codigo.get(codigo)
            if not isinstance(vals, dict) or set(vals) != set(origenes):
                err(f"{modelo_ref}: faltan los valores de la intervención {codigo}")
                continue
            for nombre, v in vals.items():
                sup = vista.por_clave.get(origenes[nombre])
                if sup is None or sup["tipo"] != "supuesto" or not _valor_admitido(sup, v):
                    err(f"{modelo_ref}: el valor {v} de {nombre} en {codigo} no corresponde a su supuesto")
    if errores:
        return errores

    # Conjunto exacto del producto cartesiano y número declarado de corridas.
    declarados = Counter()
    ids = Counter()
    for e in datos["escenarios"]:
        try:
            declarados[_clave_escenario(e["tipo"], e["modelo_ref"], e["hipotesis_ref"], e["parametros"],
                                        e["series"], e["intervencion"])] += 1
            ids[e["id"]] += 1
        except (KeyError, TypeError):
            err(f"escenario mal formado: {str(e)[:120]}")
            return errores
    repetidos = [i for i, n in ids.items() if n > 1]
    if repetidos:
        err(f"identificadores de escenario repetidos: {', '.join(repetidos[:5])}")
    esperados = escenarios_esperados(datos)
    if declarados != esperados:
        faltan = sum((esperados - declarados).values())
        sobran = sum((declarados - esperados).values())
        err(f"los escenarios no son exactamente el producto cartesiano: faltan {faltan}, sobran o se repiten {sobran}")
    conteo = Counter(e["tipo"] for e in datos["escenarios"])
    if datos["conteo"] != {"reproduccion": conteo["reproduccion"], "prediccion": conteo["prediccion"]}:
        err(f"el número declarado de corridas {datos['conteo']} no coincide con los escenarios "
            f"(reproducción {conteo['reproduccion']}, predicción {conteo['prediccion']})")
    return errores


def construir_plan(modelos: dict, perfiles: list, intervenciones: list, brazos: dict, tolerancia=0) -> dict:
    """Ayuda para formular un plan: enumera cada combinación del producto cartesiano como escenario.
    El plan sigue sujeto a validar_plan y a la confirmación que corresponda a su autor."""
    datos = {"modelos": modelos, "perfiles": perfiles, "intervenciones": intervenciones, "brazos": brazos,
             "tolerancia": tolerancia}
    escenarios = []
    for modelo_ref, cfg in sorted(modelos.items()):
        nombres = sorted(cfg["parametros"])
        for i, combo in enumerate(itertools.product(*[cfg["parametros"][n]["valores"] for n in nombres])):
            base = dict(zip(nombres, combo))
            for k, perfil in enumerate(perfiles):
                for tipo, codigo in [("reproduccion", REFERENCIA)] + [("prediccion", c) for c in intervenciones]:
                    escenarios.append({
                        "id": _id_seguro(tipo[:4], modelo_ref, f"c{i}", f"p{k}", codigo),
                        "tipo": tipo, "modelo_ref": modelo_ref, "hipotesis_ref": cfg["hipotesis_ref"],
                        "parametros": dict(base, **cfg["intervencion"]["valores"][codigo]),
                        "series": {cfg["entrada"]: perfil}, "intervencion": codigo})
    datos["escenarios"] = escenarios
    c = Counter(e["tipo"] for e in escenarios)
    datos["conteo"] = {"reproduccion": c["reproduccion"], "prediccion": c["prediccion"]}
    return datos


def _plan(registro, plan_ref: str, admite_diagnostico: bool = False):
    vista = registro.vista()
    almacen = Almacen(registro.directorio)
    decision = vista.por_clave.get(plan_ref) if isinstance(plan_ref, str) else None
    if decision is None:
        _error("SPEC006-PLAN", str(plan_ref), "no hay plan registrado: ningún procedimiento corre sin plan")
    errores = validar_plan(vista, almacen, decision)
    if errores:
        raise ErrorDeAnalisis(errores)
    datos = datos_de_plan(vista, almacen, decision)
    if diagnostico.es_plan_diagnostico(datos) and not admite_diagnostico:
        _error("SPEC006-PLAN", plan_ref, "un plan de diagnóstico no produce contrastes, envolventes ni predicciones (0.4 d)")
    return vista, almacen, datos


# --------------------------------------------------------------------------
# Corridas del plan [R02]
# --------------------------------------------------------------------------

def corridas_del_plan(registro, plan_ref: str) -> dict:
    """{escenario_id: corrida vigente} de las corridas registradas con contexto de este plan."""
    salida = {}
    for corrida in registro.vigentes("corrida"):
        if plan_ref not in corrida["atributos"]["procedencia"].get("derivado_de", []):
            continue
        try:
            plan = resultados_de(registro, corrida).get("plan") or {}
        except ErrorDeEjecucion:
            continue
        if plan.get("ref") == plan_ref:
            salida[plan["escenario_id"]] = corrida
    return salida


def correr_plan(registro, ejecutor, plan_ref: str, solo: set | None = None) -> dict:
    """Corre cada escenario sin corrida registrada (o solo los de `solo`). Devuelve {escenario_id:
    diagnósticos} de los que el ejecutor rechazó: quedan sin evaluar y no cuentan como evidencia en
    contra [R02, R04]."""
    vista, almacen, datos = _plan(registro, plan_ref, admite_diagnostico=True)
    hechas = corridas_del_plan(registro, plan_ref)
    fallos = {}
    plan_id = _sin_version(plan_ref)
    for e in datos["escenarios"]:
        if e["id"] in hechas or (solo is not None and e["id"] not in solo):
            continue
        cfg = datos["modelos"][e["modelo_ref"]]
        parametros = {}
        for nombre, valor in e["parametros"].items():
            origen = cfg["parametros"][nombre]["origen"] if nombre in cfg["parametros"] else cfg["intervencion"]["origenes"][nombre]
            parametros[nombre] = {"valor": valor, "origen": origen}
        for nombre, perfil in e["series"].items():
            fuente = vista.por_clave[perfil["fuente_ref"]]
            parametros[nombre] = {"serie": serie_de_fuente(almacen, fuente, perfil["observable_id"], perfil["jornada"],
                                                          perfil.get("brazo")),
                                  "origen": perfil["fuente_ref"], "observable_id": perfil["observable_id"],
                                  "jornada": perfil["jornada"]}
            if "brazo" in perfil:  # SPEC-003 0.3.1: planes de diagnóstico sobre fuentes con brazos
                parametros[nombre]["brazo"] = perfil["brazo"]
        if e["tipo"] == "reproduccion":
            etiqueta = f"reproduccion-jornada-{next(iter(e['series'].values()))['jornada']}"
        elif e["tipo"] == diagnostico.CLASE:
            etiqueta = f"diagnostico-{e['intervencion']}-jornada-{next(iter(e['series'].values()))['jornada']}"
        else:
            etiqueta = f"{e['intervencion']}-menos-{REFERENCIA}"
        try:
            recibo = ejecutor.correr(e["modelo_ref"], _id_seguro("corr", plan_id, e["id"]), etiqueta, parametros,
                                     neutros=cfg["intervencion"]["valores"][REFERENCIA],
                                     plan={"ref": plan_ref, "escenario_id": e["id"]})
            if recibo.get("resultado") != "registrado":
                fallos[e["id"]] = recibo.get("diagnosticos", [])
        except ErrorDeEjecucion as exc:
            fallos[e["id"]] = exc.diagnosticos
    return fallos


# --------------------------------------------------------------------------
# Qué distingue una entrega [R03]
# --------------------------------------------------------------------------

def _variable_para(vista, modelo: dict, fenomeno_ref: str, brazo_ref: dict | None):
    """Variable calculada (no constante) que representa el fenómeno; con dos candidatas, la del brazo de referencia."""
    candidatas = [v for v in modelo["contenido"]["variables"] if v["tipo"] != "constante"
                  and any(c["fenomeno_ref"] == fenomeno_ref and c["relacion"] == "representa"
                          for c in v.get("correspondencias", []))]
    if len(candidatas) > 1 and brazo_ref:
        candidatas = [v for v in candidatas if v["id"] in brazo_ref.values()]
    return candidatas[0] if len(candidatas) == 1 else None


def observables_que_distinguen(vista, datos: dict, fuente_ref: str) -> dict:
    """{observable_id: {modelo_ref: variable}} para los observables que todos los modelos del plan calculan."""
    fuente = vista.por_clave.get(fuente_ref)
    if fuente is None or fuente["tipo"] != "fuente":
        _error("SPEC006-PLAN", fuente_ref, "no es una fuente del expediente")
    sistemas = [el for vs in vista.versiones.values() for el in [vs[-1]]
                if el["tipo"] == "sistema_observacion" and el["contenido"]["observable"]["fuente_ref"] == fuente_ref]
    salida = {}
    for obs in fuente["contenido"].get("observables", []):
        fenomenos = [s["contenido"]["fenomeno_ref"] for s in sistemas if s["contenido"]["observable"]["observable_id"] == obs["id"]]
        por_modelo = {}
        for modelo_ref in datos["modelos"]:
            modelo = vista.por_clave[modelo_ref]
            for fen in fenomenos:
                v = _variable_para(vista, modelo, fen, datos["brazos"].get(modelo_ref, {}).get("referencia"))
                if v is not None:
                    por_modelo[modelo_ref] = v
                    break
        if fenomenos and set(por_modelo) == set(datos["modelos"]):
            salida[obs["id"]] = por_modelo
    return salida, sistemas


NOTA_R05 = ("Compatibilidad observacional: no identifica el mecanismo. Está condicionada a los escenarios del plan; "
            "un 'contradicho' puede deberse a escenarios insuficientes y no solo al modelo.")


def _hipotesis_del_plan(datos: dict) -> dict:
    """{hipotesis_ref: [modelo_ref, ...]} en orden estable."""
    salida = {}
    for modelo_ref, cfg in sorted(datos["modelos"].items()):
        salida.setdefault(cfg["hipotesis_ref"], []).append(modelo_ref)
    return salida


def aporte(registro, plan_ref: str, fuente_ref: str) -> dict:
    """[R03] Si la fuente no tiene observables que distingan, registra 'insuficiente' por cada hipótesis.
    Devuelve {"distinguen": [...], "recibo": recibo o None}."""
    vista, almacen, datos = _plan(registro, plan_ref)
    distinguen, sistemas = observables_que_distinguen(vista, datos, fuente_ref)
    if distinguen:
        return {"distinguen": sorted(distinguen), "recibo": None}
    modelos = sorted(datos["modelos"])
    elementos = []
    for hip_ref in _hipotesis_del_plan(datos):
        elementos.append({
            "id": _id_seguro("eval", _sin_version(plan_ref), _sin_version(fuente_ref), _sin_version(hip_ref)),
            "tipo": "evaluacion_hipotesis", "motivo": "Aporte informativo de una entrega (SPEC-006 R03)",
            "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [plan_ref, fuente_ref]},
                          "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"hipotesis_ref": hip_ref, "dimension": "empirica", "estado": "insuficiente", "discriminante": False,
                          "base_refs": [plan_ref, fuente_ref] + sorted(f"{s['id']}@{s['version']}" for s in sistemas) + modelos,
                          "nota": ("La fuente no tiene ningún observable que corresponda a una variable calculada por los "
                                   "modelos del plan: sus observables solo corresponden a entradas, que todos los modelos "
                                   "reciben iguales, o no tienen sistema de observación. No puede distinguir hipótesis.")},
        })
    recibo = registro.proponer(ACTOR, registro.cabecera["id"], registro.revision,
                               _id_seguro("r03", plan_ref, fuente_ref, registro.revision), elementos)
    return {"distinguen": [], "recibo": recibo}


# --------------------------------------------------------------------------
# Contraste de reproducción [R04, R05]
# --------------------------------------------------------------------------

def _desviacion(registro, almacen, vista, corrida: dict, variables: dict, contrastada: dict, jornada) -> float:
    """Máxima desviación entre la corrida y la entrega: flujo en t frente al minuto t; estado en t+1 frente al cierre t."""
    salidas = resultados_de(registro, corrida)["salidas"]
    peor = 0.0
    for obs_id, variable in variables.items():
        observada = serie_de_fuente(almacen, contrastada, obs_id, jornada)
        if observada is None:
            _error("SPEC006-PLAN", obs_id, f"la fuente contrastada no tiene la jornada {jornada}")
        serie = salidas[variable["nombre"]]
        modelo_t = serie[:60] if variable["tipo"] == "flujo" else serie[1:61]
        peor = max(peor, max(abs(a - b) for a, b in zip(modelo_t, observada)))
    return peor


def ruta_a_fuente(por_clave: dict, origen_ref: str, fuente_ref: str) -> list | None:
    """[R05, 0.4b] Ruta versionada más corta desde `origen_ref` hasta alguna versión de la fuente contrastada,
    recorriendo `procedencia.fuente_ref` y `procedencia.derivado_de` en anchura y sin repetir nodos (ciclos)."""
    objetivo = _sin_version(fuente_ref)
    pendientes, visitados = [[origen_ref]], {origen_ref}
    while pendientes:
        ruta = pendientes.pop(0)
        el = por_clave.get(ruta[-1])
        if el is None:
            continue
        if el.get("tipo") == "fuente" and el.get("id") == objetivo:
            return ruta
        proc = el.get("atributos", {}).get("procedencia", {})
        vecinos = ([proc["fuente_ref"]] if proc.get("fuente_ref") else []) + list(proc.get("derivado_de", []))
        for v in vecinos:
            if v not in visitados:
                visitados.add(v)
                pendientes.append(ruta + [v])
    return None


def linaje_de_muestra(vista, datos: dict, modelos: list, fuente_ref: str) -> list:
    """[R05, 0.4b] Orígenes de parámetros e intervención cuyo linaje alcanza la fuente contrastada."""
    origenes = set()
    for modelo_ref in modelos:
        cfg = datos["modelos"][modelo_ref]
        origenes |= {p["origen"] for p in cfg["parametros"].values()} | set(cfg["intervencion"]["origenes"].values())
    hallazgos = []
    for origen in sorted(origenes):
        ruta = ruta_a_fuente(vista.por_clave, origen, fuente_ref)
        if ruta is None:
            continue
        hallazgos.append({"origen": origen, "ruta": ruta, "alcanzada": ruta[-1], "contrastada": fuente_ref,
                          "alcance": "directo" if len(ruta) <= 2 else "indirecto",
                          "coincidencia": "exacta" if ruta[-1] == fuente_ref else "otra_version"})
    return hallazgos


def _nota_linaje(hallazgos: list) -> str:
    partes = []
    for h in hallazgos:
        version = ("coincidencia exacta de versión" if h["coincidencia"] == "exacta"
                   else "coincidencia de fuente entre versiones distintas")
        partes.append(f"Posible reutilización dentro de la muestra ({h['alcance']}; {version}): el origen {h['origen']} "
                      f"alcanza la fuente {h['alcanzada']}, y la fuente contrastada es {h['contrastada']}; ruta "
                      f"{' → '.join(h['ruta'])}.")
    partes.append("La advertencia es conservadora: no afirma dependencia estadística ni presume independencia.")
    return " ".join(partes)


def evaluar_reproduccion(registro, plan_ref: str, fuente_ref: str, fallos: dict | None = None) -> dict:
    """Calcula, sin registrar, el estado de cada hipótesis y la regla conjunta [R04]."""
    vista, almacen, datos = _plan(registro, plan_ref)
    distinguen, _ = observables_que_distinguen(vista, datos, fuente_ref)
    if not distinguen:
        _error("SPEC006-PLAN", fuente_ref, "la fuente no tiene observables que distingan: corresponde R03")
    contrastada = vista.por_clave[fuente_ref]
    cobertura = cobertura_de_fuente(almacen, contrastada, sorted(distinguen))
    recibidas, completas = set(cobertura["recibidas"]), set(cobertura["completas"])
    corridas = corridas_del_plan(registro, plan_ref)
    fallos = fallos or {}
    tol = datos["tolerancia"] + TOLERANCIA_NUMERICA
    estados = {}
    for hip_ref, modelos in _hipotesis_del_plan(datos).items():
        grupos = {}
        for e in datos["escenarios"]:
            if e["tipo"] == "reproduccion" and e["modelo_ref"] in modelos:
                cfg = datos["modelos"][e["modelo_ref"]]
                base = tuple(sorted((n, e["parametros"][n]) for n in cfg["parametros"]))
                grupos.setdefault((e["modelo_ref"], base), []).append(e)
        reproduce, sin_evaluar, mejor, usadas = False, [], None, []
        cobertura_incompleta, evaluadas_por_grupo, evaluadas_reproductor = False, [], None
        for (modelo_ref, base), escenarios in sorted(grupos.items(), key=lambda kv: json.dumps(kv[0])):
            faltan = [e for e in escenarios if e["id"] not in corridas]
            for e in faltan:
                motivo = "; ".join(f"{d['codigo']}: {d['mensaje']}" for d in fallos.get(e["id"], [])) or "sin corrida registrada"
                sin_evaluar.append(f"{e['id']} ({motivo})")
            hechas = [e for e in escenarios if e["id"] in corridas]
            usadas += [f"{corridas[e['id']]['id']}@{corridas[e['id']]['version']}" for e in hechas]
            if faltan:
                continue
            variables = {obs: por_modelo[modelo_ref] for obs, por_modelo in distinguen.items()}
            # [0.4a] Un mismo conjunto de parámetros debe reproducir todas las jornadas recibidas de la fuente.
            # Una jornada recibida pero incompleta no se puede evaluar; una ausente de la fuente es un error del plan.
            desviaciones, evaluadas = [], set()
            for e in escenarios:
                jornada = str(next(iter(e["series"].values()))["jornada"])
                if jornada in recibidas and jornada not in completas:
                    continue
                desviaciones.append(_desviacion(registro, almacen, vista, corridas[e["id"]], variables, contrastada,
                                                next(iter(e["series"].values()))["jornada"]))
                evaluadas.add(jornada)
            evaluadas_por_grupo.append(evaluadas)
            cubre = recibidas <= evaluadas
            cobertura_incompleta = cobertura_incompleta or not cubre
            if desviaciones:
                desv = max(desviaciones)
                mejor = desv if mejor is None else min(mejor, desv)
                if cubre and desv <= tol and not reproduce:
                    reproduce, evaluadas_reproductor = True, evaluadas
        if reproduce:
            estado = "compatible"  # existencial: basta un conjunto compartido que reproduzca todas las jornadas
        elif sin_evaluar or cobertura_incompleta:
            estado = "insuficiente"
        else:
            estado = "contradicho"
        if evaluadas_reproductor is not None:
            jornadas_evaluadas = evaluadas_reproductor
        elif evaluadas_por_grupo:
            jornadas_evaluadas = set.intersection(*evaluadas_por_grupo)
        else:
            jornadas_evaluadas = set()
        estados[hip_ref] = {"estado": estado, "sin_evaluar": sin_evaluar, "mejor_desviacion": mejor,
                            "corridas": sorted(usadas), "modelos": modelos,
                            "jornadas_recibidas": cobertura["recibidas"], "jornadas_completas": cobertura["completas"],
                            "jornadas_evaluadas": sorted(jornadas_evaluadas, key=_orden_jornada),
                            "jornadas_no_evaluadas": sorted(recibidas - jornadas_evaluadas, key=_orden_jornada)}
    compatibles = [h for h, s in estados.items() if s["estado"] == "compatible"]
    contradichas = [h for h, s in estados.items() if s["estado"] == "contradicho"]
    discriminante = len(compatibles) == 1 and len(contradichas) == len(estados) - 1
    return {"estados": estados, "discriminante": discriminante, "distinguen": sorted(distinguen), "datos": datos,
            "vista": vista}


def contrastar(registro, plan_ref: str, fuente_ref: str, fallos: dict | None = None) -> dict:
    """[R04, R05] Registra en un lote una evaluación por hipótesis rival."""
    calculo = evaluar_reproduccion(registro, plan_ref, fuente_ref, fallos)
    vista, datos = calculo["vista"], calculo["datos"]
    elementos = []
    for hip_ref, s in calculo["estados"].items():
        partes = [NOTA_R05]
        if s["mejor_desviacion"] is not None:
            partes.append(f"Máxima desviación del mejor conjunto de parámetros: {s['mejor_desviacion']:g} "
                          f"(tolerancia {datos['tolerancia']}). Observables comparados: {', '.join(calculo['distinguen'])}.")
        if s["sin_evaluar"]:
            partes.append("Una corrida fallida, inválida o pendiente no es evidencia en contra. Escenarios sin evaluar: "
                          + "; ".join(s["sin_evaluar"]) + ".")
        lista = lambda js: ", ".join(js) or "ninguna"  # noqa: E731
        partes.append(f"Jornadas de {fuente_ref}: recibidas {lista(s['jornadas_recibidas'])}; completas "
                      f"{lista(s['jornadas_completas'])}; evaluadas {lista(s['jornadas_evaluadas'])}.")
        if s["jornadas_no_evaluadas"]:
            detalle = [j if j in s["jornadas_completas"] else f"{j} (recibida incompleta)" for j in s["jornadas_no_evaluadas"]]
            partes.append("Jornadas recibidas y no evaluadas: " + ", ".join(detalle)
                          + "; impiden concluir 'compatible' con cobertura completa.")
        hallazgos = linaje_de_muestra(vista, datos, s["modelos"], fuente_ref)
        if hallazgos:
            partes.append(_nota_linaje(hallazgos))
        elementos.append({
            "id": _id_seguro("eval", _sin_version(plan_ref), _sin_version(fuente_ref), _sin_version(hip_ref)),
            "tipo": "evaluacion_hipotesis", "motivo": "Contraste de reproducción (SPEC-006 R04)",
            "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [plan_ref, fuente_ref] + s["corridas"]},
                          "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"hipotesis_ref": hip_ref, "dimension": "empirica", "estado": s["estado"],
                          "discriminante": calculo["discriminante"],
                          "base_refs": [plan_ref, fuente_ref] + s["corridas"], "nota": " ".join(partes)},
        })
    return registro.proponer(ACTOR, registro.cabecera["id"], registro.revision,
                             _id_seguro("r04", plan_ref, fuente_ref, registro.revision), elementos)


# --------------------------------------------------------------------------
# Envolventes y tabla [R06, R07, R08]
# --------------------------------------------------------------------------

def _delta_final(registro, corrida: dict, variable_nombre: str) -> float:
    return float(resultados_de(registro, corrida)["salidas"][variable_nombre][-1])


def _conteos_no_enteros(registro, vista, corridas: list) -> bool:
    for corrida in corridas:
        modelo = vista.por_clave[corrida["contenido"]["modelo_ref"]]
        man = manifiesto(modelo)
        salidas = resultados_de(registro, corrida)["salidas"]
        for r in colas(modelo):
            for rol in ("pendientes", "entregados"):
                nombre = man.get(r.get(rol), {}).get("nombre")
                if nombre in salidas and any(abs(x - round(x)) > TOLERANCIA_NUMERICA for x in salidas[nombre]):
                    return True
    return False


def _variable_metrica(vista, modelo_ref: str, metrica: str):
    modelo = vista.por_clave[modelo_ref]
    nombre = variables_delta(modelo, vista).get(metrica)
    return next((v for v in modelo["contenido"]["variables"] if v["nombre"] == nombre), None)


def calcular_envolventes(registro, plan_ref: str) -> tuple:
    """Devuelve (cifras a registrar, combinaciones omitidas por plan incompleto) [R06, R07]."""
    vista, almacen, datos = _plan(registro, plan_ref)
    corridas = corridas_del_plan(registro, plan_ref)
    cifras, omitidas = [], []
    for hip_ref, modelos in _hipotesis_del_plan(datos).items():
        for codigo in datos["intervenciones"]:
            escenarios = [e for e in datos["escenarios"]
                          if e["tipo"] == "prediccion" and e["hipotesis_ref"] == hip_ref and e["intervencion"] == codigo]
            faltan = [e["id"] for e in escenarios if e["id"] not in corridas]
            if faltan or not escenarios:
                omitidas.append({"hipotesis_ref": hip_ref, "intervencion": codigo, "sin_evaluar": faltan})
                continue
            usadas = [corridas[e["id"]] for e in escenarios]
            refs = sorted(f"{c['id']}@{c['version']}" for c in usadas)
            conteo = _conteos_no_enteros(registro, vista, usadas)
            jornadas = sorted({str(next(iter(e["series"].values()))["jornada"]) for e in escenarios})
            for metrica in METRICAS:
                valores = []
                for c in usadas:
                    v = _variable_metrica(vista, c["contenido"]["modelo_ref"], metrica)
                    valores.append(_delta_final(registro, c, v["nombre"]))
                variable = _variable_metrica(vista, modelos[0], metrica)
                descripcion = (f"Envolvente de {len(usadas)} corridas del plan {plan_ref} (perfiles: jornadas "
                               f"{', '.join(jornadas)}). Es una envolvente condicionada a esos escenarios, no un intervalo "
                               f"de confianza; {FRASE}. Los valores alcanzados son los deltas finales de esas corridas; "
                               f"{FRASE_ALCANZADOS}.")
                if conteo:
                    descripcion += " Aviso SPEC002-CONTEO: alguna corrida tiene conteos no enteros."
                cifras.append({
                    "id": _id_seguro("env", _sin_version(plan_ref), _sin_version(hip_ref), codigo, metrica),
                    "tipo": "cifra", "motivo": f"Envolvente de {metrica} para {codigo} (SPEC-006 R06)",
                    "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [plan_ref] + refs},
                                  "incertidumbre": {"forma": "intervalo", "minimo": min(valores), "maximo": max(valores),
                                                    "valores_alcanzados": sorted(set(valores)),
                                                    "descripcion": descripcion},
                                  "soporte": {"estado": "SIMULATED"}},
                    "contenido": {"unidad": "pedidos", "variable": {"modelo_ref": modelos[0], "variable_id": variable["id"]},
                                  "escenario": f"{codigo}-menos-{REFERENCIA}", "periodo": dict(PERIODO_JORNADA),
                                  "estadistico": "final"},
                })
    return cifras, omitidas


def envolventes(registro, plan_ref: str) -> dict:
    """[R06] Registra las envolventes de las combinaciones completas; las incompletas no se registran [R07]."""
    cifras, omitidas = calcular_envolventes(registro, plan_ref)
    recibo = None
    if cifras:
        recibo = registro.proponer(ACTOR, registro.cabecera["id"], registro.revision,
                                   _id_seguro("r06", plan_ref, registro.revision), cifras)
    return {"recibo": recibo, "omitidas": omitidas}


def tabla(registro, plan_ref: str) -> list:
    """[R08] Vista derivada de las envolventes registradas: una fila por intervención y métrica."""
    vista, almacen, datos = _plan(registro, plan_ref)
    filas = {}
    for cifra in registro.vigentes("cifra"):
        proc = cifra["atributos"]["procedencia"]
        inc = cifra["atributos"]["incertidumbre"]
        if proc.get("tipo") != "derivado" or plan_ref not in proc.get("derivado_de", []) or inc.get("forma") != "intervalo":
            continue
        modelo_ref = cifra["contenido"]["variable"]["modelo_ref"]
        hip_ref = datos["modelos"][modelo_ref]["hipotesis_ref"]
        nombre = manifiesto(vista.por_clave[modelo_ref])[cifra["contenido"]["variable"]["variable_id"]]["nombre"]
        metrica = next(m for m, n in variables_delta(vista.por_clave[modelo_ref], vista).items() if n == nombre)
        codigo = cifra["contenido"]["escenario"].split("-menos-")[0]
        fila = filas.setdefault((codigo, metrica), {"intervencion": codigo, "metrica": metrica, "costo": MENU[codigo],
                                                   "envolventes": {}})
        fila["envolventes"][hip_ref] = {"minimo": inc["minimo"], "maximo": inc["maximo"],
                                        "cifra_ref": f"{cifra['id']}@{cifra['version']}"}
    salida = []
    for (codigo, metrica), fila in sorted(filas.items(), key=lambda kv: (datos["intervenciones"].index(kv[0][0]), METRICAS.index(kv[0][1]))):
        envs = list(fila["envolventes"].values())
        fila["separadas"] = len(envs) > 1 and all(a["maximo"] < b["minimo"] or b["maximo"] < a["minimo"]
                                                  for a, b in itertools.combinations(envs, 2))
        salida.append(fila)
    return salida


# --------------------------------------------------------------------------
# Contrato dentro del registro [R01, R04, R07, R09]
# --------------------------------------------------------------------------

def contrato_spec006(registro, lote: list, actor: dict) -> list:
    """Se instala en `Registro.contratos_extra`."""
    errores = []
    vista = registro.vista(extra=lote)
    almacen = Almacen(registro.directorio)
    planes = {}

    def plan_de(ref):
        if ref not in planes:
            planes[ref] = datos_de_plan(vista, almacen, vista.por_clave.get(ref))
        return planes[ref]

    for el in lote:
        datos = datos_de_plan(vista, almacen, el) if el["tipo"] == "decision" else None
        if datos is not None:
            errores += validar_plan(vista, almacen, el)
            if diagnostico.es_plan_diagnostico(datos):
                # [Q2] Un único plan de diagnóstico vigente por afirmación; las versiones anteriores del mismo
                # plan se conservan como historia.
                otros = [ref for ref, _ in diagnostico.planes_vinculados(vista, almacen, datos.get("compromiso_ref"),
                                                                         datos.get("afirmacion_ref"))
                         if ref.rsplit("@", 1)[0] != el["id"]]
                if otros:
                    errores.append(diag("SPEC006-PLAN", f"{el['id']}@{el['version']}",
                                        f"ya hay un plan de diagnóstico vigente para esa afirmación: {', '.join(otros)}"))

    evaluaciones = {}
    for el in lote:
        clave = f"{el['id']}@{el['version']}"
        if el["tipo"] == "evaluacion_hipotesis":
            citados = [r for r in el["contenido"].get("base_refs", []) if plan_de(r) is not None]
        elif el["tipo"] == "cifra" and el["atributos"]["procedencia"].get("tipo") == "derivado":
            citados = [r for r in el["atributos"]["procedencia"].get("derivado_de", []) if plan_de(r) is not None]
        else:
            continue
        if not citados:
            continue
        if diagnostico.es_plan_diagnostico(plan_de(citados[0])):
            errores.append(diag("SPEC006-PLAN", clave, "un plan de diagnóstico no produce envolventes ni evaluaciones "
                                                       "de hipótesis (0.4 d)"))
            continue
        if actor != ACTOR:
            errores.append(diag("SPEC006-CANAL", clave, "solo el canal motor/analisis registra resultados de SPEC-006"))
            continue
        if el["tipo"] == "evaluacion_hipotesis":
            evaluaciones.setdefault(citados[0], []).append(el)
        else:
            problemas = verificar_envolvente(registro, vista, el, clave, citados[0], plan_de(citados[0]))
            if not problemas and "valores_alcanzados" not in el["atributos"]["incertidumbre"]:
                # [R06, 0.4c] Obligatorio al registrar una envolvente nueva, sea cual sea la cabecera del expediente.
                problemas = [diag("SPEC006-ENVOLVENTE", clave,
                                  "una envolvente nueva debe registrar sus valores alcanzados (SPEC-006 0.4, R06)")]
            if not problemas and FRASE_ALCANZADOS not in el["atributos"]["incertidumbre"].get("descripcion", ""):
                # [R06, 0.4c] La advertencia sobre intervalo frente a valores alcanzados también es obligatoria al registrar.
                problemas = [diag("SPEC006-ENVOLVENTE", clave,
                                  "la descripción de una envolvente nueva debe advertir que un valor dentro del intervalo "
                                  "puede no estar entre los valores alcanzados (SPEC-006 0.4, R06)")]
            errores += problemas

    for plan_ref, evals in evaluaciones.items():
        esperadas = {_sin_version(h) for h in _hipotesis_del_plan(plan_de(plan_ref))}
        presentes = [_sin_version(e["contenido"]["hipotesis_ref"]) for e in evals]
        if sorted(presentes) != sorted(esperadas):
            errores.append(diag("SPEC006-INCOMPLETO", plan_ref,
                                f"el lote debe traer una evaluación por hipótesis rival ({', '.join(sorted(esperadas))}); "
                                f"trae {', '.join(sorted(presentes)) or 'ninguna'}"))
    return errores


def verificar_envolvente(registro, vista, cifra, clave, plan_ref, datos) -> list:
    """[R07] Diagnósticos SPEC006-ENVOLVENTE; lista vacía si la cifra es una envolvente verificada del plan."""
    def mal(mensaje):
        return [diag("SPEC006-ENVOLVENTE", clave, mensaje)]

    inc = cifra["atributos"]["incertidumbre"]
    if inc.get("forma") != "intervalo" or "valor" in cifra["contenido"]:
        return mal("una envolvente es un intervalo sin valor central")
    citadas = [r for r in cifra["atributos"]["procedencia"]["derivado_de"] if r != plan_ref]
    por_ref, escenario_de = {}, {}
    for ref in citadas:
        corrida = vista.por_clave.get(ref)
        if corrida is None or corrida["tipo"] != "corrida":
            return mal(f"{ref} no es una corrida")
        try:
            plan = resultados_de(registro, corrida).get("plan") or {}
        except ErrorDeEjecucion:
            return mal(f"resultados ilegibles de {ref}")
        if plan.get("ref") != plan_ref:
            return mal(f"la corrida {ref} no es de este plan")
        por_ref[ref] = corrida
        escenario_de[ref] = next((e for e in datos["escenarios"] if e["id"] == plan["escenario_id"]), None)
    combinaciones = {(e["hipotesis_ref"], e["intervencion"], e["tipo"]) for e in escenario_de.values() if e}
    if len(combinaciones) != 1 or None in escenario_de.values():
        return mal("mezcla corridas de distintas hipótesis, intervenciones o tipos, o de fuera del plan")
    hip_ref, codigo, tipo = combinaciones.pop()
    if tipo != "prediccion":
        return mal("una envolvente usa corridas de predicción")
    previstos = [e for e in datos["escenarios"] if e["tipo"] == "prediccion" and e["hipotesis_ref"] == hip_ref
                 and e["intervencion"] == codigo]
    corridas = corridas_del_plan(registro, plan_ref)
    faltan = [e["id"] for e in previstos if e["id"] not in corridas]
    if faltan:
        return mal(f"plan incompleto: {len(faltan)} escenarios sin evaluar; no se producen envolventes")
    exactas = sorted(f"{corridas[e['id']]['id']}@{corridas[e['id']]['version']}" for e in previstos if e["id"] in corridas)
    if sorted(citadas) != exactas:
        return mal(f"no cubre el plan completo: cita {len(citadas)} de {len(exactas)} corridas previstas o corridas ajenas")
    variable = cifra["contenido"]["variable"]
    if datos["modelos"].get(variable["modelo_ref"], {}).get("hipotesis_ref") != hip_ref:
        return mal("la variable no es de un modelo de esa hipótesis")
    nombre = manifiesto(vista.por_clave[variable["modelo_ref"]]).get(variable["variable_id"], {}).get("nombre")
    metrica = next((m for m, n in variables_delta(vista.por_clave[variable["modelo_ref"]], vista).items() if n == nombre), None)
    if metrica is None:
        return mal("la variable no es la de delta de una métrica")
    if cifra["contenido"]["escenario"] != f"{codigo}-menos-{REFERENCIA}":
        return mal("el escenario no corresponde a la intervención de las corridas")
    valores = []
    for c in por_ref.values():
        v = _variable_metrica(vista, c["contenido"]["modelo_ref"], metrica)
        valores.append(_delta_final(registro, c, v["nombre"]))
    if inc.get("minimo") != min(valores) or inc.get("maximo") != max(valores):
        return mal(f"límites [{inc.get('minimo')}, {inc.get('maximo')}] distintos de los de las corridas "
                   f"[{min(valores)}, {max(valores)}]")
    # [R07, 0.4c] Si la envolvente declara sus valores alcanzados (las históricas no los tienen), deben ser
    # exactamente el conjunto ordenado y sin duplicados de los deltas finales de sus corridas.
    if "valores_alcanzados" in inc:
        alcanzados, esperados = inc["valores_alcanzados"], sorted(set(valores))
        if (not isinstance(alcanzados, list) or any(isinstance(v, bool) for v in alcanzados)
                or alcanzados != esperados):
            return mal(f"valores alcanzados {alcanzados} distintos de los deltas de las corridas {esperados} "
                       f"(conjunto ordenado, sin duplicados)")
    descripcion = inc.get("descripcion", "")
    if FRASE not in descripcion:
        return mal("la descripción no contiene la frase obligatoria sobre la jornada 6")
    if _conteos_no_enteros(registro, vista, list(por_ref.values())) and "SPEC002-CONTEO" not in descripcion:
        return mal("alguna corrida tiene conteos no enteros (SPEC002-CONTEO) y la descripción no lo declara")
    return []


__all__ = ["ACTOR", "FRASE", "FRASE_ALCANZADOS", "ErrorDeAnalisis", "aporte", "calcular_envolventes", "cobertura_de_fuente",
           "construir_plan", "contrastar", "contrato_spec006", "correr_plan", "corridas_del_plan", "envolventes",
           "evaluar_reproduccion", "linaje_de_muestra", "observables_que_distinguen", "rivales", "ruta_a_fuente", "tabla",
           "validar_plan", "verificar_envolvente"]
