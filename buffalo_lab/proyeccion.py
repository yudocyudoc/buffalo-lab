"""Proyección de una región parcial y adquisición de evidencia (SPEC-009 0.1.1, T2/D1).

Evaluador exacto, puro y sin estado sobre una familia finita y declarada. No identifica mecanismos, no asigna
probabilidades y no amplía la familia. Los requisitos se citan como [SPEC-009-Rnn] y los casos como T2-nn.
La persistencia en el registro (esquema 0.4.0) es del PR T2-2; aquí solo se calculan los resultados.
"""
from __future__ import annotations

import copy
import hashlib

from .registro import canonico

VERSION = "spec009-t2d1/0.1.1"
NIVELES = (0, 1, 2)
DECLARACIONES = ("asumida", "a_verificar")
ESTADOS_PREMISA = ("verificada", "refutada", "desconocida")

# Estados científicos de una región [SPEC-009-R02, R03].
SIGNO_ABIERTO = "signo_abierto"
SIGNO_IDENTIFICADO = "signo_identificado"
EFECTO_NULO = "efecto_nulo"
FAMILIA_INCOMPATIBLE = "familia_incompatible"
INCOMPLETO = "incompleto"

# Diagnósticos de una lectura, por capa (§4.2): 1 integridad, 2 autorización y pertinencia, 3 física, 5 transporte.
USADA = "usada"
CAPAS = {
    "integridad_fallida": 1, "conflicto_de_identidad": 1,
    "no_autorizada": 2, "solicitud_incoherente": 2, "operador_no_autorizado": 2, "unidad_no_autorizada": 2, "instancia_distinta": 2,
    "ausente": 2,
    "fisicamente_invalida": 3,
    "no_transportable": 5,
}

# Motivos por los que una acción del menú no es factible [SPEC-009-R05].
NO_EVALUABLES = ("costo_desconocido", "disponibilidad_desconocida", "transporte_sin_verificar")


class ErrorDeContrato(ValueError):
    """Entrada mal formada: no es un resultado científico."""


# --------------------------------------------------------------------------
# Física y utilidades
# --------------------------------------------------------------------------

def _entero(x) -> bool:
    return type(x) is int


def cierre(f, u: int, s: int) -> int:
    """Física de §3: d = min(s, f(u) · 1 turno); z = s − d."""
    return s - min(s, f[u])


def salida(f, u: int, s: int) -> int:
    return min(s, f[u])


def signo(v: int) -> int:
    return (v > 0) - (v < 0)


def huella(obj) -> str:
    return hashlib.sha256(canonico(obj)).hexdigest()


def sellar(lectura: dict) -> dict:
    """Devuelve una copia con la huella del contenido canónico (sin el campo «huella»)."""
    cuerpo = {k: v for k, v in lectura.items() if k != "huella"}
    return dict(cuerpo, huella=huella(cuerpo))


def huella_contexto_fisico(contrato: dict) -> str:
    """Identidad de la física declarada y de sus premisas (declaración y estado), sin depender del orden."""
    premisas = sorted((p for p in contrato.get("premisas_fisicas", [])), key=lambda p: canonico(p))
    return huella({"fisica": contrato.get("fisica"), "premisas_fisicas": premisas})


def huella_familia(familia: list) -> str:
    """Identidad del conjunto de candidatos: no depende del orden de presentación (MEM-10)."""
    return huella(sorted(({"id": l["id"], "f": list(l["f"])} for l in familia), key=lambda l: l["id"]))


def _premisas(premisas, lugar):
    """Clasifica premisas con procedencia (Q5): declaración y estado observacional son campos distintos."""
    bloqueantes, asumidas = [], []
    for p in premisas or []:
        if p.get("declaracion") not in DECLARACIONES or p.get("estado") not in ESTADOS_PREMISA:
            raise ErrorDeContrato(f"{lugar}: premisa {p.get('id')!r} sin declaración o estado válidos")
        if p["estado"] == "refutada":
            bloqueantes.append(dict(id=p["id"], razon="refutada"))
        elif p["estado"] == "desconocida":
            if p["declaracion"] == "a_verificar":
                bloqueantes.append(dict(id=p["id"], razon="a_verificar_sin_verificar"))
            else:
                asumidas.append(p["id"])
    return bloqueantes, asumidas


# --------------------------------------------------------------------------
# Contrato
# --------------------------------------------------------------------------

def validar_contrato(contrato: dict) -> None:
    fam = contrato.get("familia")
    if not isinstance(fam, list) or not fam:
        raise ErrorDeContrato("la familia declarada debe ser una lista no vacía")
    ids = [l.get("id") for l in fam]
    if len(set(ids)) != len(ids) or not all(isinstance(i, str) and i for i in ids):
        raise ErrorDeContrato("identificadores de ley vacíos o repetidos")
    for l in fam:
        f = l.get("f")
        if not isinstance(f, (list, tuple)) or len(f) != len(NIVELES) or not all(_entero(x) and x >= 0 for x in f):
            raise ErrorDeContrato(f"ley {l['id']}: f debe dar una capacidad entera no negativa por nivel")
        if not l.get("plantilla") or not l.get("procedencia"):
            raise ErrorDeContrato(f"ley {l['id']}: faltan plantilla o procedencia")
    p = contrato.get("pregunta") or {}
    for k in ("id", "referencia", "intervencion", "s_q", "regimen", "unidad"):
        if k not in p:
            raise ErrorDeContrato(f"pregunta sin {k}")
    if p["referencia"] not in NIVELES or p["intervencion"] not in NIVELES:
        raise ErrorDeContrato("pregunta con niveles fuera del dominio")
    if not _entero(p["s_q"]) or p["s_q"] < 0:
        raise ErrorDeContrato("s_q debe ser un entero no negativo")
    op = contrato.get("operador") or {}
    for k in ("id", "momento", "unidad", "tolerancia"):
        if k not in op:
            raise ErrorDeContrato(f"operador sin {k}")
    if op["tolerancia"] != 0:
        raise ErrorDeContrato("T2/D1 solo admite tolerancia 0")


def _delta(l: dict, pregunta: dict) -> int:
    s = pregunta["s_q"]
    return cierre(l["f"], pregunta["intervencion"], s) - cierre(l["f"], pregunta["referencia"], s)


def _efectos(leyes: list, pregunta: dict) -> dict:
    por_ley = {l["id"]: _delta(l, pregunta) for l in leyes}
    E = sorted(set(por_ley.values()))
    S = sorted({signo(v) for v in E})
    return dict(
        E=E, S=S, delta_por_ley=dict(sorted(por_ley.items())),
        testigos_E={str(v): sorted(i for i, d in por_ley.items() if d == v) for v in E},
        testigos_S={str(g): sorted(i for i, d in por_ley.items() if signo(d) == g) for g in S},
    )


def _estado(F, S, completo=True):
    if not completo:
        return INCOMPLETO
    if not F:
        return FAMILIA_INCOMPATIBLE
    if len(S) == 1:
        return EFECTO_NULO if S == [0] else SIGNO_IDENTIFICADO
    return SIGNO_ABIERTO


# --------------------------------------------------------------------------
# Admisión de lecturas (§4.2): cada capa con su diagnóstico
# --------------------------------------------------------------------------

CAMPOS_LECTURA = ("id", "raiz", "u", "s_m", "operador", "momento", "unidad", "regimen")


def admitir(contrato: dict, lectura: dict, solicitudes: dict) -> dict:
    """Diagnóstico de una lectura. No filtra la familia: eso lo hace proyectar() con las lecturas usadas."""
    d = dict(lectura=lectura.get("id"), raiz=lectura.get("raiz"), solicitud=lectura.get("solicitud"),
             valor_original=lectura.get("z"))

    def r(estado, motivo=None, **extra):
        return dict(d, estado=estado, capa=CAPAS.get(estado), motivo=motivo, **extra)

    # 1. Integridad e identidad.
    if any(k not in lectura for k in CAMPOS_LECTURA) or "z" not in lectura:
        return r("integridad_fallida", "faltan campos de identidad o el campo del cierre")
    if lectura.get("huella") != huella({k: v for k, v in lectura.items() if k != "huella"}):
        return r("integridad_fallida", "la huella no corresponde al contenido")
    # 2. Autorización y pertinencia: la solicitud identifica el ensayo exacto.
    sol = solicitudes.get(lectura.get("solicitud"))
    if sol is None:
        return r("no_autorizada", "ninguna solicitud registrada autoriza la lectura")
    # La solicitud hereda del contrato lo que no declara; lo que declara debe coincidir con él (GPT-T2-H1).
    op = contrato["operador"]
    autorizado = {"operador": op["id"], "momento": op["momento"], "unidad": op["unidad"]}
    choques = sorted(k for k, v in autorizado.items() if k in sol and sol[k] != v)
    if choques:
        return r("solicitud_incoherente", f"la solicitud contradice el contrato en {', '.join(choques)}")
    if lectura["operador"] != op["id"] or lectura["momento"] != op["momento"]:
        return r("operador_no_autorizado", f"operador {lectura['operador']}/{lectura['momento']}")
    if lectura["unidad"] != op["unidad"]:
        return r("unidad_no_autorizada", f"unidad {lectura['unidad']}")
    if (lectura["u"], lectura["s_m"]) != (sol["u"], sol["s_m"]):
        return r("instancia_distinta", f"ensayo (u={lectura['u']}, s_m={lectura['s_m']}) distinto del solicitado")
    if lectura["z"] is None:
        return r("ausente", "cierre no registrado: no se imputa cero")
    # 3. Coherencia física.
    if lectura["u"] not in NIVELES or not _entero(lectura["s_m"]) or lectura["s_m"] < 0:
        return r("fisicamente_invalida", "nivel o disponibilidad fuera del dominio")
    if not _entero(lectura["z"]) or not 0 <= lectura["z"] <= lectura["s_m"]:
        return r("fisicamente_invalida", f"z={lectura['z']!r} fuera de 0..s_m={lectura['s_m']}")
    # 5. Transporte hacia la pregunta (la compatibilidad, capa 4, se calcula en proyectar()).
    if lectura["regimen"] != contrato["pregunta"]["regimen"] or sol.get("regimen", lectura["regimen"]) != lectura["regimen"]:
        return r("no_transportable", f"régimen {lectura['regimen']} no comparable")
    # Una lectura no retira las condiciones de su autorización: valen las premisas de ambas.
    bloqueantes, asumidas = _premisas(list(sol.get("premisas", [])) + list(lectura.get("premisas") or []),
                                      f"lectura {lectura['id']}")
    if bloqueantes:
        return r("no_transportable", "premisa de transporte bloqueante", premisas_bloqueantes=bloqueantes)
    return r(USADA, premisas_asumidas=asumidas, valor_usado=lectura["z"])


def _deduplicar(lecturas):
    """Misma identidad y cuerpo: una sola observación. Misma identidad y cuerpo distinto: conflicto (§7.5)."""
    por_id, orden = {}, []
    for lec in lecturas:
        i = lec.get("id")
        if i not in por_id:
            por_id[i] = [lec]
            orden.append(i)
        elif all(canonico(lec) != canonico(x) for x in por_id[i]):
            por_id[i].append(lec)
    return [(i, por_id[i]) for i in orden]


# --------------------------------------------------------------------------
# Proyección y restricción (§5)
# --------------------------------------------------------------------------

def proyectar(contrato: dict, lecturas=(), solicitudes=None, limite_leyes=None) -> dict:
    """F(D), E(D) y S(D) exactos con testigos, exclusiones, cobertura y diagnósticos [SPEC-009-R01–R04].

    limite_leyes simula un límite operativo: las leyes no evaluadas no se excluyen ni se certifican (T2-20).
    """
    validar_contrato(contrato)
    familia, pregunta = contrato["familia"], contrato["pregunta"]
    solicitudes = {s["id"]: s for s in (solicitudes or [])}

    diagnosticos, usadas = [], []
    for i, versiones in _deduplicar(lecturas):
        if len(versiones) > 1:
            for v in versiones:
                diagnosticos.append(dict(lectura=i, raiz=v.get("raiz"), solicitud=v.get("solicitud"),
                                         valor_original=v.get("z"), estado="conflicto_de_identidad", capa=1,
                                         motivo="misma identidad con contenido distinto"))
            continue
        dg = admitir(contrato, versiones[0], solicitudes)
        diagnosticos.append(dg)
        if dg["estado"] == USADA:
            usadas.append(dict(versiones[0], z=dg["valor_usado"]))

    evaluadas = familia if limite_leyes is None else familia[:limite_leyes]
    no_evaluadas = sorted(l["id"] for l in familia if l not in evaluadas)
    exclusiones, supervivientes = {}, []
    for l in evaluadas:
        contra = [dict(lectura=r["id"], u=r["u"], s_m=r["s_m"], previsto=cierre(l["f"], r["u"], r["s_m"]),
                       observado=r["z"], residuo=r["z"] - cierre(l["f"], r["u"], r["s_m"]))
                  for r in usadas if cierre(l["f"], r["u"], r["s_m"]) != r["z"]]
        if contra:
            exclusiones[l["id"]] = contra
        else:
            supervivientes.append(l)

    completo = not no_evaluadas
    # Premisas físicas (GPT-T2-H2): el cálculo bajo la física declarada se conserva como contrafactual, pero
    # una premisa refutada, o a verificar y desconocida, impide acreditar la conclusión y certificar el vacío.
    fis_bloq, fis_asumidas = _premisas(contrato.get("premisas_fisicas"), "premisas físicas")
    usadas_ids = {r["id"] for r in usadas}
    con_lectura_usada = {d["solicitud"] for d in diagnosticos if d["lectura"] in usadas_ids}
    asumidas = sorted({p for d in diagnosticos for p in d.get("premisas_asumidas", [])})
    F = sorted(l["id"] for l in supervivientes)
    salida_ = dict(
        version=VERSION,
        pregunta=copy.deepcopy(pregunta),
        familia_huella=huella_familia(familia),
        contexto_fisico_huella=huella_contexto_fisico(contrato),
        familia_ids=sorted(l["id"] for l in familia),
        operador=copy.deepcopy(contrato["operador"]),
        F_antes=sorted(l["id"] for l in familia),
        exclusiones=dict(sorted(exclusiones.items())),
        diagnosticos=diagnosticos,
        lecturas_usadas=sorted(usadas_ids),
        cobertura=dict(
            esperada=sorted(solicitudes),
            recibida=sorted({d["solicitud"] for d in diagnosticos if d["solicitud"] in solicitudes}),
            usada=sorted(con_lectura_usada & set(solicitudes)),
            pendiente=sorted(set(solicitudes) - con_lectura_usada),
        ),
        premisas_asumidas=asumidas,
        mecanismo_identificado=False,
        cota_fisica=_cota_fisica(fis_bloq),
        alcance=dict(conclusion_autorizada=not fis_bloq, premisas_fisicas_bloqueantes=fis_bloq,
                     premisas_fisicas_asumidas=fis_asumidas,
                     nota="sin premisas físicas bloqueantes" if not fis_bloq else
                     "cálculo condicionado a una física cuya premisa necesaria está bloqueada: no acredita la respuesta"),
        estado_ejecucion=dict(completa=completo, leyes_evaluadas=len(evaluadas), no_evaluadas=no_evaluadas),
    )
    salida_["evidencia_incompleta"] = bool(salida_["cobertura"]["pendiente"])
    if completo:
        ef = _efectos(supervivientes, pregunta)
        salida_.update(F=F, **ef, estado=_estado(F, ef["S"]), certificado_vacio=not F and not fis_bloq,
                       magnitud_identificada=len(ef["E"]) == 1, conjunto_exacto_completo=True)
    else:
        # Sin certificado de vacío, sin signo acreditado y sin conjunto exacto (MEM-02, MEM-03).
        parcial = _efectos(supervivientes, pregunta)
        salida_.update(F=None, E=None, S=None, estado=INCOMPLETO, certificado_vacio=False,
                       magnitud_identificada=False, conjunto_exacto_completo=False,
                       supervivientes_evaluadas=F, efectos_de_evaluadas_no_exactos=parcial["E"])
    salida_["garantia"] = ("condicionada a la familia declarada, a la física de §3, a las premisas asumidas "
                           "y solo a las lecturas usadas")
    return salida_


def _cota_fisica(bloqueantes):
    return dict(enunciado="0 <= z <= s y d + z = s para toda capacidad no negativa",
                condicion="física declarada de §3; no depende de que sobreviva una ley",
                disponible=not bloqueantes, premisas_bloqueantes=bloqueantes)


# --------------------------------------------------------------------------
# Adquisición (§6)
# --------------------------------------------------------------------------

def disenar(contrato: dict, region: dict, menu: list, presupuesto) -> dict:
    """Particiones, W y selección lexicográfica (W, costo) con coóptimas [SPEC-009-R05, R06]."""
    if not _entero(presupuesto) or presupuesto < 0:
        raise ErrorDeContrato("presupuesto inválido")
    pregunta = contrato["pregunta"]
    base = dict(presupuesto=presupuesto, criterio_desempate="orden_de_menu", recomendacion=None, cooptimas=[],
                W=None, costo=None, acciones={}, orden_menu=[a.get("id") for a in menu])
    # La región debe ser de esta pregunta, esta familia y este operador (GPT-T2-H3): no se mezclan.
    distintos = [k for k, a, b in (("pregunta", region.get("pregunta"), pregunta),
                                   ("familia", region.get("familia_huella"), huella_familia(contrato["familia"])),
                                   ("operador", region.get("operador"), contrato["operador"]),
                                   ("contexto físico", region.get("contexto_fisico_huella"),
                                    huella_contexto_fisico(contrato))) if a != b]
    if distintos:
        raise ErrorDeContrato(f"la región no corresponde al contrato ({', '.join(distintos)}): recalcularla "
                              "desde la evidencia con proyectar()")
    if region["estado"] == INCOMPLETO:
        return dict(base, adquisicion="no_evaluable", motivo="región incompleta: no hay conjunto exacto")
    if not region["alcance"]["conclusion_autorizada"]:
        return dict(base, adquisicion="no_evaluable",
                    motivo="premisa física bloqueante: no se declara resuelta la pregunta ni se recomienda adquirir",
                    premisas_fisicas_bloqueantes=region["alcance"]["premisas_fisicas_bloqueantes"])
    familia = {l["id"]: l for l in contrato["familia"]}
    F = [familia[i] for i in region["F"]]
    nS = len(region["S"])
    ids = [a.get("id") for a in menu]
    if len(set(ids)) != len(ids) or not all(ids):
        raise ErrorDeContrato("acciones del menú sin identificador o repetidas")

    acciones = {}
    for a in menu:
        motivos = []
        costo = a.get("costo")
        if costo is None:
            motivos.append("costo_desconocido")
        elif not _entero(costo) or costo < 0:
            raise ErrorDeContrato(f"acción {a['id']}: costo inválido")
        u, s_m = a.get("u"), a.get("s_m")
        if u not in NIVELES or (s_m is not None and (not _entero(s_m) or s_m < 0)):
            raise ErrorDeContrato(f"acción {a['id']}: nivel o stock fuera del dominio físico")
        if a.get("disponibilidad") != "conocida" or s_m is None:
            # Sin stock conocido no hay ensayo definido, aunque la disponibilidad figure como conocida (GPT-T2-H4).
            motivos.append("disponibilidad_desconocida")
        bloqueantes, asumidas = _premisas(a.get("premisas"), f"acción {a['id']}")
        if a.get("regimen", pregunta["regimen"]) != pregunta["regimen"] or any(
                b["razon"] == "refutada" for b in bloqueantes):
            motivos.append("no_transportable")
        elif bloqueantes:
            motivos.append("transporte_sin_verificar")
        if a.get("operador", contrato["operador"]["id"]) != contrato["operador"]["id"]:
            motivos.append("operador_no_autorizado")
        if costo is not None and costo > presupuesto:
            motivos.append("excede_presupuesto")
        particion, W = {}, None
        # Sin transporte, la partición no dice nada de la pregunta: no se calcula (W desconocido).
        transportable = not {"no_transportable", "transporte_sin_verificar"} & set(motivos)
        if transportable and u in NIVELES and _entero(s_m) and s_m >= 0 and F:
            for y in sorted({cierre(l["f"], u, s_m) for l in F}):
                celda = [l for l in F if cierre(l["f"], u, s_m) == y]
                ef = _efectos(celda, pregunta)
                particion[str(y)] = dict(leyes=sorted(l["id"] for l in celda), E=ef["E"], S=ef["S"])
            W = max(len(c["S"]) for c in particion.values())
        acciones[a["id"]] = dict(u=u, s_m=s_m, costo=costo, factible=not motivos, motivos=motivos,
                                 particion=particion, W=W, informativa=W is not None and W < nS,
                                 premisas_asumidas=asumidas, premisas_bloqueantes=bloqueantes)
    base["acciones"] = acciones
    if not F:
        return dict(base, adquisicion="revision_humana",
                    motivo="familia incompatible: no se adquiere para confirmar una rival eliminada")
    if nS == 1:
        return dict(base, adquisicion="pregunta_resuelta", motivo="un solo signo en la región")
    elegibles = [i for i in ids if acciones[i]["factible"] and acciones[i]["informativa"]]
    if not elegibles:
        # No evaluable (faltan costo o disponibilidad de una acción que podría informar) frente a no informativo.
        no_eval = any(set(acc["motivos"]) & set(NO_EVALUABLES) and (acc["W"] is None or acc["informativa"])
                      for acc in acciones.values())
        return dict(base, adquisicion="sin_accion_informativa", no_evaluable=no_eval,
                    motivos={i: (acc["motivos"] or ["no_informativa"]) for i, acc in acciones.items()})
    clave = min((acciones[i]["W"], acciones[i]["costo"]) for i in elegibles)
    coopt = [i for i in elegibles if (acciones[i]["W"], acciones[i]["costo"]) == clave]
    return dict(base, adquisicion="recomendada", recomendacion=coopt[0], cooptimas=coopt, W=clave[0],
                costo=clave[1], no_evaluable=False)


def solicitud_para(contrato: dict, region: dict, diseno: dict, menu: list, n: int = 1) -> dict:
    """Solicitud versionada, registrada antes de abrir la lectura, con la región previa y sus predicciones."""
    a = next(x for x in menu if x["id"] == diseno["recomendacion"])
    previa = dict(F=region["F"], E=region["E"], S=region["S"], familia_huella=region["familia_huella"])
    return dict(id=f"sol-{a['id']}-{n}", accion=a["id"], u=a["u"], s_m=a["s_m"], costo=a["costo"],
                regimen=a.get("regimen", contrato["pregunta"]["regimen"]), operador=contrato["operador"]["id"],
                momento=contrato["operador"]["momento"], unidad=contrato["operador"]["unidad"],
                premisas=copy.deepcopy(a.get("premisas", [])),
                region_previa=previa, region_previa_huella=huella(previa),
                predicciones=diseno["acciones"][a["id"]]["particion"], regla="SPEC-009 §5 y §6; tolerancia 0")


def episodio(contrato: dict, menu: list, presupuesto: int, entregar, lecturas_previas=(), solicitudes_previas=()):
    """Una decisión de adquisición y una incorporación (§6 R06, §7). entregar(solicitud) devuelve la lectura;
    la política no ve qué ley la genera."""
    antes = proyectar(contrato, lecturas_previas, solicitudes_previas)
    dis = disenar(contrato, antes, menu, presupuesto)
    informe = dict(version=VERSION, antes=antes, diseno=dis, presupuesto=presupuesto, costo_comprometido=0,
                   costo_consumido=0, presupuesto_restante=presupuesto, solicitud=None, lectura=None,
                   despues=antes)
    if dis["adquisicion"] != "recomendada":
        return dict(informe, parada=dis["adquisicion"], accion=None)
    sol = solicitud_para(contrato, antes, dis, menu, n=len(solicitudes_previas) + 1)
    informe.update(solicitud=sol, accion=sol["accion"], costo_comprometido=sol["costo"])
    lectura = entregar(copy.deepcopy(sol))
    # El recibo debe ser una lectura nueva de la solicitud recién emitida (GPT-T2-H1): una lectura previa o de
    # otra solicitud no es la celda realizada de esta acción y no se incorpora como tal.
    previas_ids = {x.get("id") for x in lecturas_previas}
    if lectura.get("solicitud") != sol["id"] or lectura.get("id") in previas_ids:
        despues = proyectar(contrato, lecturas_previas, list(solicitudes_previas) + [sol])
        return dict(informe, lectura=copy.deepcopy(lectura), diagnostico_lectura=None, despues=despues,
                    costo_consumido=sol["costo"], presupuesto_restante=presupuesto - sol["costo"],
                    particion_esperada=sol["predicciones"], celda_realizada=None, dentro_de_particion=None,
                    parada="recibo_no_corresponde",
                    motivo="la lectura entregada no es una lectura nueva de la solicitud emitida")
    despues = proyectar(contrato, list(lecturas_previas) + [lectura], list(solicitudes_previas) + [sol])
    diag = next((d for d in despues["diagnosticos"] if d["lectura"] == lectura.get("id")), None)
    usada = diag is not None and diag["estado"] == USADA
    celda = str(lectura["z"]) if usada else None
    if despues["estado"] in (SIGNO_IDENTIFICADO, EFECTO_NULO):
        parada = "pregunta_resuelta"
    elif despues["estado"] == FAMILIA_INCOMPATIBLE:
        parada = "revision_humana"
    else:
        parada = "una_adquisicion_por_episodio"
    return dict(informe, lectura=copy.deepcopy(lectura), diagnostico_lectura=diag, despues=despues,
                costo_consumido=sol["costo"], presupuesto_restante=presupuesto - sol["costo"],
                particion_esperada=sol["predicciones"], celda_realizada=celda,
                dentro_de_particion=celda in sol["predicciones"] if usada else None, parada=parada)


# --------------------------------------------------------------------------
# Comparadores (§8)
# --------------------------------------------------------------------------

POLITICAS = ("no_adquirir", "basal", "mas_costosa_factible", "minimax")


def elegir(politica: str, contrato: dict, region: dict, menu: list, presupuesto: int):
    """Acción de una política. Todas reciben la misma familia, evidencia, menú y presupuesto, y comparten la
    parada por pregunta resuelta o familia vacía."""
    dis = disenar(contrato, region, menu, presupuesto)
    if dis["adquisicion"] in ("pregunta_resuelta", "revision_humana", "no_evaluable") or politica == "no_adquirir":
        return None
    factibles = [a["id"] for a in menu if dis["acciones"][a["id"]]["factible"]]
    if politica == "basal":
        return next((i for i in factibles if dis["acciones"][i]["u"] == 0), None)
    if politica == "mas_costosa_factible":
        return max(factibles, key=lambda i: dis["acciones"][i]["costo"], default=None)
    if politica == "minimax":
        return dis["recomendacion"]
    raise ErrorDeContrato(f"política desconocida {politica}")


def comparar(contrato: dict, menu: list, presupuesto: int, lecturas_previas=(), solicitudes_previas=()) -> dict:
    """Contrasta las políticas en todas las ramas: cada ley de F genera la lectura, que la política no ve."""
    antes = proyectar(contrato, lecturas_previas, solicitudes_previas)
    familia = {l["id"]: l for l in contrato["familia"]}
    fuera = [a["id"] for a in menu if a.get("costo") is not None and a["costo"] > presupuesto]
    res = dict(presupuesto=presupuesto, S_antes=antes["S"], politicas={},
               referencia_fuera_de_presupuesto=max(fuera, key=lambda i: next(a["costo"] for a in menu if a["id"] == i))
               if fuera else None)
    for pol in POLITICAS:
        accion = elegir(pol, contrato, antes, menu, presupuesto) if antes["estado"] != INCOMPLETO else None
        ramas = {}
        a = next((x for x in menu if x["id"] == accion), None)
        for ley in (antes["F"] or []):
            if a is None:
                ramas[ley] = dict(S=antes["S"], costo=0, falso_descarte=False, certificacion_falsa=False)
                continue
            z = cierre(familia[ley]["f"], a["u"], a["s_m"])
            sol = dict(id=f"sol-{pol}-{ley}", u=a["u"], s_m=a["s_m"], regimen=contrato["pregunta"]["regimen"])
            lec = sellar(dict(id=f"lec-{pol}-{ley}", raiz=f"generada-{ley}", solicitud=sol["id"], u=a["u"],
                              s_m=a["s_m"], z=z, operador=contrato["operador"]["id"],
                              momento=contrato["operador"]["momento"], unidad=contrato["operador"]["unidad"],
                              regimen=contrato["pregunta"]["regimen"], clase="sintetica_de_desarrollo"))
            d = proyectar(contrato, list(lecturas_previas) + [lec], list(solicitudes_previas) + [sol])
            ramas[ley] = dict(S=d["S"], costo=a["costo"], falso_descarte=ley not in (d["F"] or []),
                              certificacion_falsa=d["estado"] == FAMILIA_INCOMPATIBLE)
        peor = max((len(r["S"]) for r in ramas.values()), default=0)
        res["politicas"][pol] = dict(accion=accion, costo=a["costo"] if a else 0, peor_numero_de_signos=peor,
                                     resuelve_siempre=bool(ramas) and peor == 1, ramas=ramas)
    return res
