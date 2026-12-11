"""Planes de diagnóstico, E4 y E5 (SPEC-008 0.2.2 R08–R10, R15; SPEC-006 0.4 d/e), PR 5 de T0/T1.

Un plan de diagnóstico es una decisión de clase `avance` cuyo artefacto JSON declara `"clase": "diagnostico"`
y está vinculado a una afirmación de un compromiso (`compromiso_ref` versionado y `afirmacion_ref` local).
Sus escenarios, todos de tipo `diagnostico`, son exactamente el producto modelo × vector del dominio ×
perfil; los corre el ejecutor de SPEC-003 con contexto de plan. Las trayectorias simuladas salen solo de
esas corridas registradas: este módulo no simula nada.

E4 compara cada fila de la máscara de la afirmación con la variable que le corresponde según los brazos
declarados del plan (SPEC-003 R14): el flujo en t con el valor del minuto t y el estado en t + 1 con el
cierre del minuto t (SPEC-003, sección 3). Ninguna regla lee nombres de mecanismos ni constantes del caso
(R03, R16): los roles los declara el compromiso.

El módulo no importa `mundo` ni el oráculo.
"""
from __future__ import annotations

import itertools
import json
import math
from collections import Counter

from .contrato import MENU, REFERENCIA
from .ejecutor import Almacen, ErrorDeEjecucion, manifiesto, resultados_de, variables_delta
from .registro import diag, es_compromiso
from .validacion import clave_de

CLASE = "diagnostico"
CUMPLE, NO_CUMPLE, PARCIAL, NO_EVALUADO, FUERA_DE_ALCANCE, FUERA_DE_CAPACIDAD = (
    "cumple", "no_cumple", "parcial", "no_evaluado", "fuera_de_alcance", "fuera_de_capacidad")
ALCANCES = ("finito_exhaustivo", "muestra")
# Restricciones vigentes del ejecutor pareado de SPEC-003 (documentadas en SPEC-003 0.3.1): una sola serie
# de entrada para ambos brazos, reloj de 60 pasos de un minuto y estado inicial 0 en ambas colas.
HORIZONTE_EJECUTOR = 60
NOTA_LIMITACION = ("Limitación del ejecutor pareado vigente (SPEC-003 0.3.1), no exclusión matemática: ")


def es_plan_diagnostico(datos) -> bool:
    return isinstance(datos, dict) and datos.get("clase") == CLASE


def _sin_version(ref: str) -> str:
    return ref.rsplit("@", 1)[0]


def _canon(x) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


# --------------------------------------------------------------------------
# Familia de una afirmación: rivales y testigos con su dominio [R01, R01a, R08]
# --------------------------------------------------------------------------

def familia(datos_comp: dict, afirmacion: dict) -> dict:
    """{modelo_ref: {"rol", "hipotesis_ref" (solo rivales), "alcance", "vectores", "observables" (testigos)}}."""
    dominio = afirmacion["dominio"]
    por_modelo = dominio.get("alcance_por_modelo", {})
    salida = {}
    for r in datos_comp["familia"]["rivales"]:
        for m in r["modelo_refs"]:
            salida[m] = {"rol": "rival", "hipotesis_ref": r["hipotesis_ref"],
                         "alcance": por_modelo.get(m, dominio["alcance"]),
                         "vectores": [v["valores"] for v in dominio["vectores"] if v["modelo_ref"] == m]}
    for t in datos_comp["familia"].get("testigos", []):
        if t["afirmacion_ref"] != afirmacion["id"]:
            continue
        d = t["dominio"]
        salida[t["modelo_ref"]] = {
            "rol": "testigo", "alcance": d.get("alcance_por_modelo", {}).get(t["modelo_ref"], d["alcance"]),
            "vectores": [v["valores"] for v in d["vectores"] if v["modelo_ref"] == t["modelo_ref"]],
            "observables": sorted({o["observable_id"] for o in t["observables"]})}
    return salida


def validar_familia_trayectoria(datos_comp: dict, afirmacion: dict, mal) -> None:
    """Comprobaciones de una afirmación de adecuación o atribución sobre su dominio (SPEC008-COMPROMISO)."""
    fam = familia(datos_comp, afirmacion)
    dominio = afirmacion["dominio"]
    for i, v in enumerate(dominio["vectores"]):
        if fam.get(v["modelo_ref"], {}).get("rol") != "rival":
            mal(f"/dominio/vectores/{i}", f"{v['modelo_ref']} no es un modelo de una rival del compromiso")
    for m in dominio.get("alcance_por_modelo", {}):
        if fam.get(m, {}).get("rol") != "rival":
            mal("/dominio/alcance_por_modelo", f"{m} no es un modelo de una rival del compromiso")
    vistos = {}
    for m, f in sorted(fam.items()):
        # [R09] Sin vectores no hay realización que examinar: no se admite un dominio vacío por verdad vacía.
        if not f["vectores"]:
            mal("/dominio", f"{m} ({f['rol']}) no tiene ningún vector en su dominio")
        canon = [_canon(v) for v in f["vectores"]]
        if len(set(canon)) != len(canon):
            mal("/dominio", f"{m}: vector repetido en el dominio")
        claves = {tuple(sorted(v)) for v in f["vectores"]}
        if len(claves) > 1:
            mal("/dominio", f"{m}: todos los vectores deben dar valor a los mismos parámetros")
        vistos[m] = f
    for i, t in enumerate(datos_comp["familia"].get("testigos", [])):
        if t["afirmacion_ref"] == afirmacion["id"]:
            for v in t["dominio"]["vectores"]:
                if v["modelo_ref"] != t["modelo_ref"]:
                    mal(f"/familia/testigos/{i}/dominio", f"vector de {v['modelo_ref']} en el dominio del testigo {t['modelo_ref']}")
    fuentes = {o["fuente_ref"] for o in afirmacion["observables"]}
    if len(fuentes) != 1:
        mal("/observables", "una afirmación de trayectoria compromete observables de una sola fuente en T1")


# [R06a] Observable físico que necesita cada agregado (copia local: este módulo no importa adjudicacion al cargarse).
FISICO_AGREGADO = {"entregados_total": "entregados", "pendientes_final": "pendientes", "pendientes_maximo": "pendientes"}


def minutos_agregado(agregado: str, horizonte: int) -> list:
    return [horizonte - 1] if agregado == "pendientes_final" else list(range(horizonte))


def jornadas_delta(afirmacion: dict) -> list:
    """[R08] Jornadas de la fila Δ de una atribución con métrica y vía E4: las que tienen los dos brazos en la
    máscara. Vacío en cualquier otra afirmación."""
    if afirmacion.get("tipo") != "atribucion" or not afirmacion.get("metrica") or not afirmacion["dominio"]["vectores"]:
        return []
    mascara = {(m["brazo"], m["jornada"]) for o in afirmacion["observables"] for m in o["mascara"]}
    return sorted(j for j in {j for _, j in mascara} if ("referencia", j) in mascara and ("intervencion", j) in mascara)


def delta_directa(f: dict, afirmacion: dict) -> bool:
    """[R01a] Un testigo declara la Δ directa si cita el observable delta_<metrica> de la afirmación."""
    return f["rol"] == "testigo" and bool(afirmacion.get("metrica")) and \
        f"delta_{afirmacion['metrica']}" in f.get("observables", [])


def jornadas_efectivas(afirmacion: dict, ctx: dict, f: dict) -> list:
    """Máscara efectiva de un modelo de la familia: las jornadas de sus filas esperadas y, para un testigo con Δ
    directa, las de la fila Δ (que puede no tener filas primitivas)."""
    esperadas = _filas_esperadas(afirmacion, ctx, f.get("observables") if f["rol"] == "testigo" else None)
    jornadas = {k[1] for k in esperadas}
    if delta_directa(f, afirmacion):
        jornadas |= set(jornadas_delta(afirmacion))
    return sorted(jornadas)


def modo_delta(f: dict, esperadas: set, delta: dict, j: int) -> str:
    """[R01a, R08; S6] Modo de la Δ de la jornada j para un modelo: una rival siempre la contrasta (la admisión
    garantiza la cobertura); un testigo, de forma directa si declara delta_<metrica>, derivada si sus filas
    primitivas dentro de la máscara cubren en ambos brazos lo que el agregado necesita, y fuera de alcance en
    otro caso (nunca excluye)."""
    if f["rol"] == "rival":
        return "derivada"
    if f"delta_{delta['metrica']}" in f.get("observables", []):
        return "directa"
    fisico = FISICO_AGREGADO[delta["metrica"]]
    necesarias = {(rol, j, t, fisico) for rol in ("referencia", "intervencion")
                  for t in minutos_agregado(delta["metrica"], delta["horizonte"])}
    return "derivada" if necesarias <= esperadas else "fuera_de_alcance"


def roles_en_mascara(afirmacion: dict) -> set:
    return {m["brazo"] for o in afirmacion["observables"] for m in o["mascara"]}


def jornadas_en_mascara(afirmacion: dict) -> set:
    return {m["jornada"] for o in afirmacion["observables"] for m in o["mascara"]}


# --------------------------------------------------------------------------
# Plan de diagnóstico [SPEC-006 0.4 d/e; SPEC-008 R15; Q2–Q4]
# --------------------------------------------------------------------------

def _clave_escenario(e: dict):
    return (e.get("tipo"), e.get("modelo_ref"), e.get("hipotesis_ref"), e.get("vector"), _canon(e.get("parametros")),
            _canon(e.get("series")), e.get("intervencion"))


def escenarios_esperados(datos: dict) -> Counter:
    """Producto modelo × vector del dominio × perfil, con los valores de la intervención del plan."""
    esperados = Counter()
    for modelo_ref, cfg in sorted(datos["modelos"].items()):
        for v, valores in enumerate(datos["dominio"][modelo_ref]["vectores"]):
            for perfil in datos["perfiles"]:
                esperados[_clave_escenario({
                    "tipo": CLASE, "modelo_ref": modelo_ref, "hipotesis_ref": cfg.get("hipotesis_ref"), "vector": v,
                    "parametros": dict(valores, **cfg["intervencion"]["valores"][datos["intervencion"]]),
                    "series": {cfg["entrada"]: perfil}, "intervencion": datos["intervencion"]})] += 1
    return esperados


def construir_plan_diagnostico(compromiso_ref: str, afirmacion_ref: str, fam: dict, modelos: dict, perfiles: list,
                               intervencion: str, brazos: dict) -> dict:
    """Ayuda para formular un plan de diagnóstico: enumera el producto exacto. `fam` es familia(...) y
    `modelos` da por modelo su `entrada`, los orígenes de sus parámetros y su intervención. El plan sigue
    sujeto a validar_plan_diagnostico y a la confirmación que corresponda a su autor."""
    datos = {"clase": CLASE, "compromiso_ref": compromiso_ref, "afirmacion_ref": afirmacion_ref,
             "modelos": {}, "dominio": {}, "perfiles": perfiles, "intervencion": intervencion, "brazos": brazos}
    escenarios = []
    for m, f in sorted(fam.items()):
        cfg = dict(modelos[m], rol=f["rol"])
        if f["rol"] == "rival":
            cfg["hipotesis_ref"] = f["hipotesis_ref"]
        datos["modelos"][m] = cfg
        datos["dominio"][m] = {"alcance": f["alcance"], "vectores": f["vectores"]}
        for v, valores in enumerate(f["vectores"]):
            for perfil in perfiles:
                extra = cfg["intervencion"]["valores"][intervencion]
                if set(valores) & set(extra):
                    raise ValueError(f"{m}: parámetros del dominio y de la intervención coinciden (H2)")
                e = {"id": f"diag-{_sin_version(m)}-v{v}-j{perfil['jornada']}", "tipo": CLASE, "modelo_ref": m, "vector": v,
                     "parametros": {**valores, **extra},
                     "series": {cfg["entrada"]: perfil}, "intervencion": intervencion}
                if f["rol"] == "rival":
                    e["hipotesis_ref"] = f["hipotesis_ref"]
                escenarios.append(e)
    datos["escenarios"] = escenarios
    datos["conteo"] = {CLASE: len(escenarios)}
    return datos


def _leer_compromiso(almacen, dec):
    from .adjudicacion import leer_compromiso  # import diferido: adjudicacion importa este módulo
    return leer_compromiso(almacen, dec)


def validar_plan_diagnostico(vista, almacen: Almacen, decision: dict, datos: dict) -> list:
    """Diagnósticos SPEC006-PLAN de un plan de diagnóstico; lista vacía si es válido. Los planes de
    predicción no pasan por aquí y conservan todos sus requisitos."""
    from .analisis import _valor_admitido, serie_de_fuente  # import diferido: analisis llama a esta función
    clave = clave_de(decision) if "version" in decision else decision.get("id", "plan")
    errores = []

    def err(mensaje):
        errores.append(diag("SPEC006-PLAN", clave, mensaje))

    if decision["contenido"].get("clase") != "avance":
        err("el plan es una decision de clase avance")
    requeridos = {"compromiso_ref": str, "afirmacion_ref": str, "modelos": dict, "dominio": dict, "perfiles": list,
                  "intervencion": str, "brazos": dict, "conteo": dict, "escenarios": list}
    for campo, tipo in requeridos.items():
        if not isinstance(datos.get(campo), tipo):
            err(f"el artefacto del plan de diagnóstico necesita '{campo}'")
    if errores:
        return errores
    derivado = set(decision["atributos"]["procedencia"].get("derivado_de", []))

    # [Q2] Vínculo con el compromiso versionado y la afirmación local.
    dec = vista.por_clave.get(datos["compromiso_ref"])
    if dec is None or not es_compromiso(dec):
        err(f"{datos['compromiso_ref']} no es un compromiso registrado")
        return errores
    if datos["compromiso_ref"] not in derivado:
        err(f"el derivado_de del plan no incluye el compromiso {datos['compromiso_ref']}")
    comp, problemas = _leer_compromiso(almacen, dec)
    if problemas:
        return errores + [diag("SPEC006-PLAN", clave, p["mensaje"]) for p in problemas]
    afirmacion = next((a for a in comp["afirmaciones"] if a["id"] == datos["afirmacion_ref"]), None)
    if afirmacion is None or afirmacion["tipo"] == "prediccion_escalar":
        err(f"{datos['afirmacion_ref']} no es una afirmación de trayectoria de {datos['compromiso_ref']}")
        return errores
    fam = familia(comp, afirmacion)
    ctx = comp["contexto_comun"]
    fuente_ref = afirmacion["observables"][0]["fuente_ref"]

    # Modelos: exactamente los de la familia de la afirmación, con su rol.
    if set(datos["modelos"]) != set(fam):
        faltan, sobran = sorted(set(fam) - set(datos["modelos"])), sorted(set(datos["modelos"]) - set(fam))
        err("los modelos del plan no son la familia de la afirmación"
            + (f"; faltan {', '.join(faltan)}" if faltan else "") + (f"; ajenos {', '.join(sobran)}" if sobran else ""))
        return errores
    for m, cfg in sorted(datos["modelos"].items()):
        f = fam[m]
        modelo = vista.por_clave.get(m)
        if modelo is None or modelo["tipo"] != "modelo" or not isinstance(cfg, dict):
            err(f"{m} no es un modelo del expediente")
            continue
        if m not in derivado:
            err(f"el derivado_de del plan no incluye el modelo {m}")
        if cfg.get("rol") != f["rol"]:
            err(f"{m}: el compromiso le asigna el rol {f['rol']}")
        if f["rol"] == "rival" and cfg.get("hipotesis_ref") != f["hipotesis_ref"]:
            err(f"{m}: hipotesis_ref debe ser {f['hipotesis_ref']}")
        if f["rol"] == "testigo" and "hipotesis_ref" in cfg:
            err(f"{m}: un testigo no lleva hipotesis_ref")
        if not isinstance(cfg.get("entrada"), str):
            err(f"{m}: falta la constante de entrada")
        if m not in datos["brazos"]:
            err(f"{m}: el plan no declara sus brazos (SPEC-003 R14)")
        if not variables_delta(modelo, vista):
            err(f"{m}: un plan de diagnóstico usa modelos pareados (SPEC-003 R08)")
        parametros, interv = cfg.get("parametros"), cfg.get("intervencion")
        if not isinstance(parametros, dict) or not isinstance(interv, dict):
            err(f"{m}: faltan parámetros o intervención")
            continue
        for nombre, p in parametros.items():
            sup = vista.por_clave.get(p.get("origen")) if isinstance(p, dict) else None
            if sup is None or sup["tipo"] != "supuesto" or set(p) != {"origen"}:
                err(f"{m}: el parámetro {nombre} necesita solo un supuesto de origen (los valores los da el dominio)")
            elif p["origen"] not in derivado:
                err(f"el derivado_de del plan no incluye el supuesto {p['origen']}")
        origenes, por_codigo = interv.get("origenes"), interv.get("valores")
        if not isinstance(origenes, dict) or not isinstance(por_codigo, dict):
            err(f"{m}: la intervención necesita origenes y valores")
            continue
        # [H2] Parámetros del dominio, de la intervención y la constante de entrada son conjuntos disjuntos:
        # una intervención no puede sobrescribir un valor comprometido.
        comunes = sorted(set(parametros) & set(origenes))
        if comunes:
            err(f"{m}: parámetros del dominio y de la intervención coinciden ({', '.join(comunes)}); deben ser disjuntos")
        if cfg.get("entrada") in set(parametros) | set(origenes):
            err(f"{m}: la constante de entrada {cfg.get('entrada')} no puede ser un parámetro del dominio ni de la intervención")
        for nombre, ref in sorted(origenes.items()):
            sup = vista.por_clave.get(ref) if isinstance(ref, str) else None
            if sup is None or sup["tipo"] != "supuesto":
                err(f"{m}: el parámetro de intervención {nombre} necesita un supuesto de origen")
            elif ref not in derivado:
                err(f"el derivado_de del plan no incluye el supuesto de intervención {ref}")
        if comunes:
            continue
        for codigo in sorted({REFERENCIA, datos["intervencion"]}):
            vals = por_codigo.get(codigo)
            if not isinstance(vals, dict) or set(vals) != set(origenes):
                err(f"{m}: faltan los valores de la intervención {codigo}")
                continue
            for nombre, valor in vals.items():
                sup = vista.por_clave.get(origenes[nombre])
                if sup is None or sup["tipo"] != "supuesto" or not _valor_admitido(sup, valor):
                    err(f"{m}: el valor {valor} de {nombre} en {codigo} no corresponde a su supuesto")
        # Dominio: copia exacta del compromiso; valores dentro de su supuesto (no se exigen los extremos).
        declarado = datos["dominio"].get(m)
        if not isinstance(declarado, dict) or declarado.get("alcance") != f["alcance"] or \
                sorted(map(_canon, declarado.get("vectores", []))) != sorted(map(_canon, f["vectores"])) or \
                declarado.get("vectores") != f["vectores"]:
            err(f"{m}: el dominio del plan no es el del compromiso (vectores, orden y alcance {f['alcance']})")
            continue
        for v, valores in enumerate(f["vectores"]):
            if set(valores) != set(parametros):
                err(f"{m}: el vector {v} no da valor exactamente a los parámetros del plan")
                continue
            for nombre, valor in valores.items():
                sup = vista.por_clave.get(parametros[nombre]["origen"])
                if sup is not None and sup["tipo"] == "supuesto" and not _valor_admitido(sup, valor):
                    err(f"{m}: el valor {valor} de {nombre} del vector {v} está fuera de su supuesto")
    if errores:
        return errores

    # [Q3] Intervención: la del experimento si la máscara compromete el brazo intervenido; si no, la referencia.
    codigo = datos["intervencion"]
    if codigo not in MENU:
        err(f"intervención fuera del menú del contrato: {codigo}")
    if "intervencion" in roles_en_mascara(afirmacion):
        exp = vista.por_clave.get(afirmacion.get("experimento_ref", ""))
        if exp is None or exp["tipo"] != "experimento":
            err("la afirmación compromete el brazo intervenido y no cita su experimento")
        elif exp["contenido"].get("intervencion") != codigo:
            err(f"la intervención del plan ({codigo}) no es la del experimento {afirmacion['experimento_ref']} "
                f"({exp['contenido'].get('intervencion')})")
    elif codigo != REFERENCIA:
        err(f"sin brazo intervenido en la máscara, la intervención del plan es {REFERENCIA}")
    # [H2] Correspondencia entre fuente, experimento e intervención: si el compromiso declara el recibo de la
    # fuente, lo que el recibo declara debe coincidir con el experimento citado y con la intervención del plan.
    decl = next((f for f in comp["fuentes"] if f["fuente_ref"] == fuente_ref), {})
    if "recibo" in decl:
        rec = vista.por_clave.get(decl["recibo"]["fuente_ref"])
        try:
            doc = json.loads(almacen.leer(rec["contenido"]["artefacto"]["sha256"]).decode("utf-8"))
        except Exception:  # noqa: BLE001
            doc = None
        if not isinstance(doc, dict):
            err(f"el recibo {decl['recibo']['fuente_ref']} de la fuente no se puede leer")
        else:
            if "intervencion" in roles_en_mascara(afirmacion) and "intervencion" in doc and doc["intervencion"] != codigo:
                err(f"el recibo de la fuente declara la intervención {doc['intervencion']}, no la del plan ({codigo})")
            if afirmacion.get("experimento_ref") and "experiment_id" in doc and \
                    doc["experiment_id"] != _sin_version(afirmacion["experimento_ref"]):
                err(f"el recibo de la fuente es del experimento {doc['experiment_id']}, no de {afirmacion['experimento_ref']}")

    # [Q4] Perfiles: jornadas de la fuente adjudicada, serie del brazo de referencia.
    fuente = vista.por_clave.get(fuente_ref)
    jornadas = []
    for perfil in datos["perfiles"]:
        if not isinstance(perfil, dict) or set(perfil) != {"fuente_ref", "observable_id", "jornada", "brazo"}:
            err(f"el perfil {perfil} debe declarar fuente_ref, observable_id, jornada y brazo (SPEC-003 0.3.1)")
            continue
        if perfil["fuente_ref"] != fuente_ref:
            err(f"el perfil {perfil} no es de la fuente adjudicada {fuente_ref}")
            continue
        if perfil["fuente_ref"] not in derivado:
            err(f"el derivado_de del plan no incluye la fuente {perfil['fuente_ref']}")
        if perfil["observable_id"] != ctx["columnas"]["entradas"]:
            err(f"el perfil {perfil} no usa la columna de entradas del contexto común")
        if perfil["brazo"] != ctx["brazos"]["referencia"]:
            err(f"el perfil {perfil}: el modelo pareado recibe la serie del brazo de referencia")
        if fuente is None or serie_de_fuente(almacen, fuente, perfil["observable_id"], perfil["jornada"], perfil["brazo"]) is None:
            err(f"el perfil {perfil} no es una jornada observada completa de su fuente")
        jornadas.append(perfil["jornada"])
    if len(set(jornadas)) != len(jornadas):
        err("jornada repetida en los perfiles")
    if errores:
        return errores

    # Producto exacto y número declarado.
    declarados, ids = Counter(), Counter()
    for e in datos["escenarios"]:
        if not isinstance(e, dict) or e.get("tipo") != CLASE or not isinstance(e.get("id"), str):
            err(f"escenario mal formado o de otro tipo: {str(e)[:120]}")
            return errores
        declarados[_clave_escenario(e)] += 1
        ids[e["id"]] += 1
    repetidos = [i for i, n in ids.items() if n > 1]
    if repetidos:
        err(f"identificadores de escenario repetidos: {', '.join(repetidos[:5])}")
    esperados = escenarios_esperados(datos)
    if declarados != esperados:
        err(f"los escenarios no son exactamente el producto modelo × vector × perfil: faltan "
            f"{sum((esperados - declarados).values())}, sobran o se repiten {sum((declarados - esperados).values())}")
    if datos["conteo"] != {CLASE: len(datos["escenarios"])}:
        err(f"el número declarado de corridas {datos['conteo']} no coincide con los escenarios ({len(datos['escenarios'])})")
    return errores


def planes_vinculados(vista, almacen: Almacen, compromiso_ref: str, afirmacion_id: str, extra=()) -> list:
    """Planes de diagnóstico vigentes vinculados a una afirmación: [(plan_ref, datos)]."""
    from .analisis import datos_de_plan
    salida = []
    for eid, versiones in sorted(vista.versiones.items()):
        el = versiones[-1]
        if el["tipo"] != "decision":
            continue
        datos = datos_de_plan(vista, almacen, el)
        if es_plan_diagnostico(datos) and datos.get("compromiso_ref") == compromiso_ref \
                and datos.get("afirmacion_ref") == afirmacion_id:
            salida.append((clave_de(el), datos))
    return salida


# --------------------------------------------------------------------------
# Limitaciones del ejecutor pareado [Q4]
# --------------------------------------------------------------------------

def limitaciones(ctx: dict, afirmacion: dict, filas: dict) -> list:
    """Motivos por los que el ejecutor pareado vigente no puede representar el contexto de la afirmación.
    No son exclusiones: E4 queda `fuera_de_capacidad` (Q4)."""
    motivos = []
    reloj = ctx["reloj"]
    if reloj["horizonte"] != HORIZONTE_EJECUTOR or reloj["paso"] != {"valor": 1, "unidad": "minuto"}:
        motivos.append(f"el reloj del compromiso ({reloj['horizonte']} pasos de {reloj['paso']['valor']} "
                       f"{reloj['paso']['unidad']}) no es el del ejecutor (60 pasos de 1 minuto)")
    iniciales = [ctx["estado_inicial"]["pendientes"]] + [p["pendientes"] for p in ctx["estado_inicial"].get("por_grupo", [])]
    if any(q != 0 for q in iniciales):
        motivos.append("estado inicial declarado distinto de 0: las colas del ejecutor parten de 0")
    if "intervencion" in roles_en_mascara(afirmacion):
        perfiles = {(p["brazo"], p["jornada"]): p["valores"] for p in ctx["entradas"]["perfiles"]}
        for j in sorted(jornadas_en_mascara(afirmacion)):
            ref = [filas.get(("referencia", j, t), {}).get("entradas") for t in range(reloj["horizonte"])]
            inter = [filas.get(("intervencion", j, t), {}).get("entradas") for t in range(reloj["horizonte"])]
            distintas = any(a is not None and b is not None and a != b for a, b in zip(ref, inter))
            # [R08, P5] No exigir entradas idénticas no basta como motivo: si las series observadas y los perfiles
            # declarados de los dos brazos coinciden en la jornada, basta una serie.
            coinciden = all(a is not None and b is not None and a == b for a, b in zip(ref, inter))
            if distintas or perfiles.get(("referencia", j)) != perfiles.get(("intervencion", j)) or \
                    (not ctx["entradas_identicas_entre_brazos"] and not coinciden):
                motivos.append(f"jornada {j}: los brazos requieren entradas independientes y el modelo pareado recibe "
                               "una sola serie")
    return motivos


# --------------------------------------------------------------------------
# E4 [R08, R09, R13, R14]
# --------------------------------------------------------------------------

def _filas_esperadas(afirmacion: dict, ctx: dict, observables=None) -> set:
    """{(rol, jornada, minuto, físico)} de la máscara; `observables` restringe a un subconjunto (testigo)."""
    fisico_de = {ctx["columnas"]["entregados"]: "entregados", ctx["columnas"]["pendientes"]: "pendientes"}
    salida = set()
    for o in afirmacion["observables"]:
        if observables is not None and o["observable_id"] not in observables:
            continue
        for m in o["mascara"]:
            for t in range(m["desde"], m["hasta"] + 1):
                salida.add((m["brazo"], m["jornada"], t, fisico_de[o["observable_id"]]))
    return salida


def _etiqueta(k):
    return [k[0], k[1], k[2], k[3]]


def _simulado(salidas: dict, man: dict, brazos_m: dict, rol: str, fisico: str, t: int):
    var = man[brazos_m[rol][fisico]]
    serie = salidas[var["nombre"]]
    return serie[t] if var["tipo"] == "flujo" else serie[t + 1]


def agregado_simulado(salidas: dict, man: dict, brazos_m: dict, rol: str, metrica: str, horizonte: int):
    """Agregado de un brazo en una corrida, con la misma correspondencia de tiempos que las filas (flujos en t,
    existencias al cierre de t). Vocabulario mínimo de T0/T1."""
    if metrica == "entregados_total":
        return sum(_simulado(salidas, man, brazos_m, rol, "entregados", t) for t in range(horizonte))
    serie = [_simulado(salidas, man, brazos_m, rol, "pendientes", t) for t in range(horizonte)]
    return serie[-1] if metrica == "pendientes_final" else max(serie)


def fila_delta(salidas: dict, man: dict, brazos_m: dict, delta: dict, j: int) -> tuple:
    """[PR 6, Q2] Fila Δ de E4 de una realización en la jornada j: el Δ simulado sale de los dos brazos de la
    MISMA corrida (modelo pareado, mismo vector y jornada) y se compara con el Δ observado con la tolerancia
    comprometida. Devuelve (fila, certificado o None). Sin Δ observado la fila queda sin evaluar."""
    m, h = delta["metrica"], delta["horizonte"]
    sim = (agregado_simulado(salidas, man, brazos_m, "intervencion", m, h)
           - agregado_simulado(salidas, man, brazos_m, "referencia", m, h))
    obs = delta["observado"].get(j)
    fila = {"jornada": j, "metrica": m, "simulado": sim, "observado": obs, "evaluada": obs is not None}
    if obs is not None and abs(sim - obs) > delta["tolerancia"]:
        return fila, {"fila": ["delta", m, j], "observado": obs, "simulado": sim, "residuo": sim - obs}
    return fila, None


def evaluar_vector_escenario(salidas, man, brazos_m, esperadas_j, filas, tol) -> tuple:
    """(certificados, evaluadas) de un escenario sobre las filas esperadas de su jornada."""
    certificados, evaluadas = [], []
    for k in sorted(esperadas_j):
        rol, j, t, fisico = k
        obs = filas.get((rol, j, t), {}).get(fisico)
        if obs is None:
            continue
        evaluadas.append(k)
        sim = _simulado(salidas, man, brazos_m, rol, fisico, t)
        if abs(sim - obs) > tol.get(fisico, 0):
            certificados.append({"fila": _etiqueta(k), "observado": obs, "simulado": sim, "residuo": sim - obs})
    return certificados, evaluadas


def evaluar_modelo(modelo_ref: str, f: dict, esperadas: set, filas: dict, escenarios: dict, corridas: dict,
                   fallos: dict, man: dict, brazos_m: dict, tol: dict, registro, parametros_libres: bool,
                   observables_afirmacion: set, delta: dict | None = None) -> dict:
    """E4 de un modelo. `escenarios`: {(vector, jornada): escenario}. Separa el estado lógico de cada
    vector (certificado, compatible, indeterminado) de la cobertura operativa de su realización
    (ejecutada, pendiente, fallida) y aplica R08 literalmente. Con `delta` (PR 6, atribución con métrica),
    cada realización de una jornada con ambos brazos comprometidos añade su fila Δ: un residuo es un
    certificado y una fila Δ sin evaluar impide la compatibilidad."""
    jornadas_plan = sorted({j for _, j in escenarios})
    jornadas_esperadas = sorted({k[1] for k in esperadas})
    # [R01a, S6] Proyección del testigo: sus observables primitivos (sin delta_<metrica>). Coincidir en una
    # proyección estricta deja el vector indeterminado, nunca compatible con la afirmación completa.
    primitivos = {o for o in f.get("observables", observables_afirmacion) if not o.startswith("delta_")}
    subconjunto = f["rol"] == "testigo" and primitivos < observables_afirmacion
    modos = {j: modo_delta(f, esperadas, delta, j) for j in delta["jornadas"]} if delta else {}
    jornadas_delta = sorted(j for j, md in modos.items()
                            if md == "directa" or (md == "derivada" and j in jornadas_esperadas))
    jornadas_modelo = sorted(set(jornadas_esperadas) | set(jornadas_delta))
    vectores, por_jornada, evaluadas_modelo = [], {}, set()
    for v, valores in enumerate(f["vectores"]):
        certificados, evaluadas, operativo, diagnosticos = [], set(), {}, {}
        por_j, deltas = {}, []
        for j in jornadas_modelo:
            esperadas_j = {k for k in esperadas if k[1] == j}
            e = escenarios.get((v, j))
            if e is None:  # jornada fuera del plan: sus filas no se evalúan (G07)
                por_j[j] = {"estado": "sin_escenario"}
                continue
            if e["id"] in corridas:
                resultados = resultados_de(registro, corridas[e["id"]])
                # [Q3] Parámetros efectivos de la corrida iguales a los del escenario.
                efectivos = {n: p["valor"] for n, p in resultados["parametros"].items() if "valor" in p}
                if efectivos != e["parametros"]:
                    operativo[e["id"]] = "fallida"
                    diagnosticos[e["id"]] = ["los parámetros efectivos de la corrida no son los del escenario"]
                    por_j[j] = {"estado": "fallida"}
                    continue
                c, ev = evaluar_vector_escenario(resultados["salidas"], man, brazos_m, esperadas_j, filas, tol)
                delta_ok = True
                if j in jornadas_delta:
                    fd, cert = fila_delta(resultados["salidas"], man, brazos_m, delta, j)
                    deltas.append(fd)
                    c = c + ([cert] if cert else [])
                    delta_ok = fd["evaluada"]
                certificados += c
                evaluadas |= set(ev)
                operativo[e["id"]] = "ejecutada"
                completa_j = set(ev) == esperadas_j and delta_ok
                por_j[j] = {"estado": "incompatible" if c else "compatible" if completa_j and not subconjunto
                            else "indeterminado", "corrida_ref": clave_de(corridas[e["id"]])}
            elif e["id"] in fallos:
                operativo[e["id"]] = "fallida"
                diagnosticos[e["id"]] = [d.get("mensaje", str(d)) if isinstance(d, dict) else str(d) for d in fallos[e["id"]]]
                por_j[j] = {"estado": "fallida"}
            else:
                operativo[e["id"]] = "pendiente"
                por_j[j] = {"estado": "pendiente"}
        estados_op = set(operativo.values())
        ejecucion = "fallida" if "fallida" in estados_op else "pendiente" if "pendiente" in estados_op else "ejecutada"
        completa = evaluadas == esperadas and {d["jornada"] for d in deltas if d["evaluada"]} == set(jornadas_delta)
        logico = ("incompatible" if certificados else
                  "compatible" if completa and ejecucion == "ejecutada" and not subconjunto else "indeterminado")
        evaluadas_modelo |= evaluadas
        fuera_mascara = sorted(e["id"] for (vv, j), e in escenarios.items() if vv == v and j not in jornadas_modelo)
        vectores.append({"vector": v, "valores": valores, "estado": logico, "ejecucion": ejecucion,
                         "escenarios_fuera_de_mascara": fuera_mascara,
                         "certificados": certificados[:20], "filas_con_residuo": len(certificados),
                         "evaluadas": len(evaluadas), "cobertura_completa": completa,
                         "escenarios": {e_id: s for e_id, s in sorted(operativo.items())},
                         "diagnosticos": diagnosticos, "por_jornada": {str(j): s for j, s in por_j.items()}})
        if delta:
            vectores[-1]["delta"] = deltas
        for j, s in por_j.items():
            por_jornada.setdefault(j, {})[v] = s["estado"]

    alcance = f["alcance"]
    pendientes = [x["vector"] for x in vectores if x["ejecucion"] == "pendiente"]
    fallidas = [x["vector"] for x in vectores if x["ejecucion"] == "fallida"]
    indeterminadas = [x["vector"] for x in vectores if x["estado"] == "indeterminado"]
    recibidas = {k for k in esperadas if filas.get(k[:3], {}).get(k[3]) is not None}
    fisicos = {k[3] for k in esperadas}
    ausente = any(not any(k[3] == o for k in recibidas) for o in fisicos)
    evaluo_algo = any(x["evaluadas"] or x["certificados"] or any(d["evaluada"] for d in x.get("delta", []))
                      for x in vectores)

    if parametros_libres:
        # [K02, H1] Valores libres por jornada: la realización comprometida es una combinación (un vector por
        # jornada), no un vector compartido. Conjuntos compatibles por jornada y sus combinaciones, sin
        # atribuirles constancia global; una combinación falla si falla en alguna jornada. Las combinaciones
        # se cuentan con las cardinalidades por jornada y solo se enumeran las primeras 64.
        compatibles_j = {j: sorted(v for v, s in d.items() if s == "compatible") for j, d in sorted(por_jornada.items())}
        cumple = bool(compatibles_j) and set(compatibles_j) == set(jornadas_modelo) and all(compatibles_j.values())
        todo_ejecutado = not pendientes and not fallidas
        todas_fallan = todo_ejecutado and any(all(s == "incompatible" for s in d.values()) for d in por_jornada.values())
        numero = math.prod(len(vs) for vs in compatibles_j.values()) if cumple else 0
        combinaciones = [list(c) for c in itertools.islice(itertools.product(*compatibles_j.values()), MAX_COMBINACIONES)] \
            if cumple else []
        compatibles = {"por_jornada": {str(j): vs for j, vs in compatibles_j.items()},
                       "combinaciones": combinaciones, "numero_combinaciones": numero}
        hay_compatible = cumple
    else:
        compatibles = [x["vector"] for x in vectores if x["estado"] == "compatible"]
        hay_compatible = bool(compatibles)
        todas_fallan = bool(vectores) and not pendientes and not fallidas and all(x["estado"] == "incompatible" for x in vectores)
    if hay_compatible:
        estado = CUMPLE
    elif todas_fallan:
        estado = NO_CUMPLE
    elif ausente or not evaluo_algo:
        estado = NO_EVALUADO
    else:
        estado = PARCIAL
    exhaustiva = estado == NO_CUMPLE and alcance == "finito_exhaustivo"
    parametros = "libres_por_jornada" if parametros_libres else "compartidos"
    # [H1] La enumeración es completa solo si ninguna realización comprometida (vector compartido o
    # combinación por jornada) queda sin decidir.
    realizaciones = resumen_realizaciones({"vectores": vectores, "parametros": parametros})
    completa_enum = (alcance == "finito_exhaustivo" and not pendientes and not fallidas
                     and realizaciones["indeterminadas"] == 0)
    salida = {
        "modelo_ref": modelo_ref, "rol": f["rol"], "estado": estado, "alcance_dominio": alcance,
        "vectores_compatibles": compatibles, "enumeracion_completa": completa_enum,
        "exclusion_exhaustiva": exhaustiva, "exclusion_puntos_explorados": estado == NO_CUMPLE,
        "pendientes": pendientes, "fallidas": fallidas, "indeterminadas": indeterminadas,
        "parametros": parametros, "realizaciones": realizaciones,
        "cobertura_realizaciones": {"esperadas": len(vectores), "ejecutadas": len(vectores) - len(pendientes) - len(fallidas),
                                    "pendientes": len(pendientes), "fallidas": len(fallidas)},
        "cobertura_filas": {"esperadas": len(esperadas), "recibidas": len(recibidas), "evaluadas": len(evaluadas_modelo),
                            "completa": evaluadas_modelo == esperadas,
                            "no_recibidas": rangos4(esperadas - recibidas), "recibidas_no_evaluadas": rangos4(recibidas - evaluadas_modelo)},
        "observable_no_recibido": ausente, "vectores": vectores, "_evaluadas": evaluadas_modelo}
    if f["rol"] == "rival":
        salida["hipotesis_ref"] = f["hipotesis_ref"]
    if subconjunto:
        salida["observables_testigo"] = f["observables"]
    if delta:
        salida["modo_delta"] = {str(j): md for j, md in sorted(modos.items())}
        salida["cobertura_delta"] = {"jornadas": jornadas_delta,
                                     "fuera_de_alcance": sorted(j for j, md in modos.items() if md == "fuera_de_alcance")}
    salida["nota"] = nota_modelo(salida)
    return salida


MAX_COMBINACIONES = 64
EJECUTADOS = ("compatible", "incompatible", "indeterminado")


def resumen_realizaciones(m: dict) -> dict:
    """[H1] Cobertura lógica de las realizaciones comprometidas de un modelo, a partir de los estados por
    vector y jornada del detalle (no se recalcula ninguna corrida). Con parámetros compartidos la realización
    es un vector; con `libres_por_jornada`, una combinación de un vector por jornada, que es compatible si lo
    es en todas sus jornadas, incompatible si lo es en alguna (certificado) e indeterminada en otro caso.
    Las combinaciones se cuentan con productos de cardinalidades por jornada, sin materializarlas.
    `ejecutadas` son las realizaciones con todas sus corridas ejecutadas y `ejecutadas_sin_certificado` las
    de ellas que no tienen certificado de incompatibilidad."""
    vectores = m["vectores"]
    if m.get("parametros") != "libres_por_jornada":
        ejecutados = [x for x in vectores if x["ejecucion"] == "ejecutada"]
        return {"total": len(vectores),
                "compatibles": sum(x["estado"] == "compatible" for x in vectores),
                "incompatibles": sum(x["estado"] == "incompatible" for x in vectores),
                "indeterminadas": sum(x["estado"] == "indeterminado" for x in vectores),
                "ejecutadas": len(ejecutados),
                "ejecutadas_sin_certificado": sum(x["estado"] != "incompatible" for x in ejecutados)}
    jornadas = sorted({j for x in vectores for j in x["por_jornada"]})
    if not jornadas or not vectores:
        return {"total": 0, "compatibles": 0, "incompatibles": 0, "indeterminadas": 0, "ejecutadas": 0,
                "ejecutadas_sin_certificado": 0}

    def producto(admite) -> int:
        return math.prod(sum(1 for x in vectores if admite(x["por_jornada"].get(j, {}).get("estado"))) for j in jornadas)
    total = len(vectores) ** len(jornadas)
    compatibles = producto(lambda s: s == "compatible")
    sin_certificado = producto(lambda s: s != "incompatible")
    return {"total": total, "compatibles": compatibles, "incompatibles": total - sin_certificado,
            "indeterminadas": sin_certificado - compatibles, "ejecutadas": producto(lambda s: s in EJECUTADOS),
            "ejecutadas_sin_certificado": producto(lambda s: s in ("compatible", "indeterminado"))}


def rangos4(claves) -> list:
    """Filas (rol, jornada, minuto, físico) en rangos compactos por brazo, jornada y observable [R13]."""
    from .adjudicacion import rangos
    salida = []
    for fisico in sorted({k[3] for k in claves}):
        for r in rangos({k[:3] for k in claves if k[3] == fisico}):
            salida.append(dict(r, observable=fisico))
    return salida


def nota_modelo(m: dict) -> str:
    partes = []
    if m["estado"] == CUMPLE:
        partes.append("Existe al menos un vector compatible con cobertura de filas completa (propiedad existencial).")
        if not m["enumeracion_completa"]:
            partes.append("La lista de vectores compatibles es una enumeración parcial (cobertura de realizaciones "
                          "incompleta, vectores indeterminados o dominio de muestra), no el conjunto completo de L1.")
        else:
            partes.append("Dominio finito exhaustivo con cobertura de realizaciones completa: la lista es el conjunto completo.")
    elif m["estado"] == NO_CUMPLE:
        if m["exclusion_exhaustiva"]:
            partes.append("Exclusión exhaustiva: cada vector del dominio finito tiene su certificado de incompatibilidad.")
        else:
            partes.append("Exclusión de los puntos explorados (dominio de muestra): no excluye el modelo fuera de esos puntos.")
    elif m["estado"] == NO_EVALUADO:
        partes.append("No evaluado: " + ("un observable comprometido no se recibió (no recibido)." if m["observable_no_recibido"]
                                         else "ninguna fila evaluada ni realización ejecutada."))
    else:
        partes.append("Parcial: ningún vector ejecutado reproduce y quedan filas o realizaciones sin evaluar; no es exclusión.")
    if m["pendientes"] or m["fallidas"]:
        partes.append(f"Realizaciones pendientes {m['pendientes']} y fallidas {m['fallidas']}: estados operativos, no evidencia en contra.")
    if m["parametros"] == "libres_por_jornada":
        r = m["realizaciones"]
        partes.append("Parámetros por jornada: los conjuntos compatibles por jornada no implican un mecanismo de parámetros "
                      f"constantes. Combinaciones: {r['total']}, compatibles {r['compatibles']}, con certificado "
                      f"{r['incompatibles']}, indeterminadas {r['indeterminadas']}.")
    if "observables_testigo" in m:
        partes.append("Testigo evaluado en un subconjunto estricto de los observables: puede quedar excluido por sus "
                      "certificados, pero no acredita compatibilidad respecto de la afirmación completa.")
    if m.get("cobertura_delta", {}).get("fuera_de_alcance"):
        partes.append("Fila Δ fuera del alcance del testigo en las jornadas "
                      f"{m['cobertura_delta']['fuera_de_alcance']}: no se compara y nunca excluye (R01a, R08).")
    return " ".join(partes)


def indicadores(modelos: list) -> dict:
    """Los cuatro indicadores estructurados [R08, R09]. Nunca dominio vacío por verdad vacía."""
    vacio = bool(modelos) and all(m["exclusion_exhaustiva"] and not m["pendientes"] and not m["fallidas"] for m in modelos)
    hay = any(m["estado"] == CUMPLE for m in modelos)
    incompleta = any(m["pendientes"] or m["fallidas"] or m["alcance_dominio"] == "muestra" for m in modelos)
    # [H1] Sobre las realizaciones comprometidas (vectores o combinaciones por jornada), no sobre los vectores.
    res = [resumen_realizaciones(m) for m in modelos]
    sin_superv = (sum(r["ejecutadas"] for r in res) > 0 and sum(r["ejecutadas_sin_certificado"] for r in res) == 0
                  and incompleta and not hay)
    return {"dominio_compatible_vacio": vacio, "sin_supervivientes_en_busqueda_incompleta": sin_superv,
            "rival_compatible": any(m["estado"] == CUMPLE and m["rol"] == "rival" for m in modelos),
            "realizacion_compatible": hay}


def estado_e4(modelos: list, ind: dict) -> str:
    """Estado agregado (auxiliar) de E4: el detalle por modelo es el resultado."""
    if ind["dominio_compatible_vacio"]:
        return NO_CUMPLE
    if ind["realizacion_compatible"]:
        return CUMPLE
    if all(m["estado"] == NO_EVALUADO for m in modelos):
        return NO_EVALUADO
    return PARCIAL


def evaluar_e4(registro, vista, plan_ref: str, plan: dict, comp: dict, afirmacion: dict, filas: dict,
               fallos: dict | None = None, delta: dict | None = None) -> dict:
    """E4 de una afirmación de trayectoria con su plan de diagnóstico. `delta` (PR 6): configuración de la
    fila Δ ({metrica, jornadas, observado, tolerancia, horizonte}) o None."""
    from .analisis import corridas_del_plan
    ctx = comp["contexto_comun"]
    fallos = fallos or {}
    fam = familia(comp, afirmacion)
    tol_obs = {t["observable_id"]: t["valor"] for t in comp["regla_aceptacion"]["tolerancias"]}
    fisico_de = {ctx["columnas"]["entregados"]: "entregados", ctx["columnas"]["pendientes"]: "pendientes"}
    tol = {fisico_de[o]: v for o, v in tol_obs.items() if o in fisico_de}
    corridas = corridas_del_plan(registro, plan_ref)
    obs_afirmacion = {o["observable_id"] for o in afirmacion["observables"]}
    ajenos = sorted(set(fallos) - {e["id"] for e in plan["escenarios"]})
    modelos = []
    for m, f in sorted(fam.items()):
        modelo = vista.por_clave[m]
        man = manifiesto(modelo)
        esperadas = _filas_esperadas(afirmacion, ctx, f.get("observables") if f["rol"] == "testigo" else None)
        escenarios = {(e["vector"], e["series"][plan["modelos"][m]["entrada"]]["jornada"]): e
                      for e in plan["escenarios"] if e["modelo_ref"] == m}
        modelos.append(evaluar_modelo(m, f, esperadas, filas, escenarios, corridas, fallos, man, plan["brazos"][m], tol,
                                      registro, afirmacion["parametros"] == "libres_por_jornada", obs_afirmacion, delta))
    ind = indicadores(modelos)
    evaluadas = set()
    for m in modelos:
        evaluadas |= m.pop("_evaluadas")
    salida = {"estado": estado_e4(modelos, ind), "estado_es_auxiliar": True, "modelos": modelos, "indicadores": ind,
            "filas_evaluadas": sorted(evaluadas),
            "plan_ref": plan_ref, "corridas": sorted(clave_de(c) for c in corridas.values()),
            "fallos_ajenos_al_plan": ajenos}
    if delta:
        salida["delta"] = {k: delta[k] for k in ("metrica", "jornadas", "tolerancia")}
        salida["delta"]["observado"] = {str(j): v for j, v in sorted(delta["observado"].items())}
    return salida


def nota_e4(e4: dict) -> str:
    ind = e4["indicadores"]
    partes = ["Estado auxiliar: el resultado es el detalle por modelo (artefacto)."]
    for m in e4["modelos"]:
        partes.append(f"{m['modelo_ref']} ({m['rol']}): {m['estado']}.")
    if ind["dominio_compatible_vacio"]:
        partes.append("Dominio compatible vacío: todas las realizaciones de un dominio finito exhaustivo ejecutadas y "
                      "certificadas como incompatibles. La fuente y sus cifras conservan su admisión; conviene revisar "
                      "familia, sensor, intervención o datos (R09).")
    if ind["sin_supervivientes_en_busqueda_incompleta"]:
        partes.append("Sin supervivientes en una búsqueda incompleta: no es dominio vacío (R09).")
    if ind["realizacion_compatible"] and not ind["rival_compatible"]:
        partes.append("Un testigo compatible sin rival compatible no favorece a ninguna rival (R08).")
    partes.append("Compatibilidad en el contexto observado con un plan de diagnóstico retrospectivo: no es una garantía "
                  "prospectiva ni identifica un mecanismo (R14, R15a).")
    return " ".join(partes)


# --------------------------------------------------------------------------
# E5 como componente [R10; Q1, Q8]
# --------------------------------------------------------------------------

def evaluar_e5(modelos: list) -> dict:
    """R10 en orden. `conclusion_diferente` no se interpreta: el compromiso confirmado declara que cada
    testigo representa una conclusión alternativa (Q8). La compatibilidad de un testigo no refuta a
    ninguna rival. En el PR 5 es un componente: no se registra (Q1)."""
    rivales = [m for m in modelos if m["rol"] == "rival"]
    testigos = [m for m in modelos if m["rol"] == "testigo"]
    if not testigos:
        return {"estado": FUERA_DE_CAPACIDAD, "nota": "Sin testigos declarados: identificabilidad fuera de capacidad; "
                                                      "no equivale a «sin contraejemplos» (R10.1)."}
    if not any(m["estado"] == CUMPLE for m in rivales):
        return {"estado": NO_EVALUADO, "nota": "Ninguna rival compatible: no hay conclusión que identificar (R10.2)."}
    compatibles = sorted(m["modelo_ref"] for m in testigos if m["estado"] == CUMPLE)
    if compatibles:
        return {"estado": NO_CUMPLE, "testigos_indistinguibles": compatibles,
                "nota": "Algún testigo reproduce los observables comprometidos: la conclusión no se distingue de la "
                        "alternativa que el compromiso le atribuye (R10.3). No refuta a ninguna rival."}
    no_excluidos = sorted(m["modelo_ref"] for m in testigos if not m["exclusion_exhaustiva"])
    if no_excluidos:
        return {"estado": PARCIAL, "testigos_no_excluidos": no_excluidos,
                "nota": "Ningún testigo compatible encontrado en lo explorado; esto no es exclusión (R10.4)."}
    return {"estado": CUMPLE, "alcance": "identificada_frente_a_testigos",
            "nota": "Todos los testigos declarados excluidos exhaustivamente: identificada frente a los testigos "
                    "declarados, nunca identificación general (R10.5)."}


__all__ = ["CLASE", "agregado_simulado", "construir_plan_diagnostico", "fila_delta", "es_plan_diagnostico", "escenarios_esperados", "estado_e4",
           "evaluar_e4", "evaluar_e5", "evaluar_modelo", "familia", "indicadores", "limitaciones", "nota_e4",
           "planes_vinculados", "resumen_realizaciones", "validar_familia_trayectoria", "validar_plan_diagnostico"]
