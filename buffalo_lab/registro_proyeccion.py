"""Persistencia de T2/D1 en el registro del expediente (SPEC-009 §7; SPEC-001 0.3.3; esquema 0.4.0).

Los cuatro tipos se registran por el registro existente; no hay otro ledger ni artefactos opacos:

- `contrato_proyeccion`: compromiso admisible (pregunta, familia, física y premisas, operador, menú, presupuesto).
- `solicitud_lectura`: registrada por motor/proyeccion antes de abrir la lectura, desde la proyección vigente.
- `lectura`: cuerpo entregado con su sello, ligado a su contrato y, si existe, a su solicitud.
- `proyeccion`: cálculo y diseño sobre toda la evidencia registrada del contrato; el registro lo recalcula.

El cálculo es el de `proyeccion.py` (T2-1, sin cambios). Este módulo solo traduce entre elementos y entradas,
impone los contratos de entrada C20–C24 y reconstruye el resultado al reabrir el expediente.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

from . import proyeccion as P
from .registro import MOTOR_PROYECCION, Registro, canonico, diag, separar_ref
from .validacion import clave_de, sello_valido, validar

CAMPOS_REF_SOLICITUD = ("contrato_ref", "proyeccion_ref")
SIN_ATRIBUTOS = {"incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}


# --------------------------------------------------------------------------
# Traducción entre elementos y entradas del evaluador
# --------------------------------------------------------------------------

def contrato_de(el: dict) -> dict:
    return copy.deepcopy(el["contenido"])


def solicitud_de(el: dict) -> dict:
    c = el["contenido"]
    return dict(id=el["id"], **{k: copy.deepcopy(v) for k, v in c.items() if k not in CAMPOS_REF_SOLICITUD})


def lectura_de(el: dict) -> dict:
    return copy.deepcopy(el["contenido"]["cuerpo"])


def _orden(vista, els):
    """Orden de registro (revisión y posición): el mismo con que el evaluador recibió la evidencia."""
    pos = {clave_de(e): i for i, e in enumerate(vista.elementos)}
    return sorted(els, key=lambda e: (vista.revision_de[clave_de(e)], pos[clave_de(e)]))


def evidencia(vista, contrato_ref: str) -> tuple[list, list]:
    """Solicitudes y lecturas (todas las versiones) registradas para el contrato, en orden de registro."""
    sols = [e for e in vista.por_clave.values() if e["tipo"] == "solicitud_lectura"
            and e["contenido"]["contrato_ref"] == contrato_ref]
    lecs = [e for e in vista.por_clave.values() if e["tipo"] == "lectura"
            and e["contenido"]["contrato_ref"] == contrato_ref]
    return _orden(vista, sols), _orden(vista, lecs)


NO_AUTORIZADA_POR_LINAJE = ("la lectura no cita una solicitud registrada antes que ella: no la autoriza una solicitud "
                            "posterior con el mismo nombre (GPT-T2P-H1)")


def _autorizadas_por_linaje(lecs: list) -> tuple[list, list]:
    """Separa las lecturas que el evaluador puede autorizar de las que no tienen linaje autorizante (GPT-T2P-H1).

    La autorización en el expediente es la referencia `solicitud_ref`, que C23 solo acepta hacia una solicitud
    registrada antes que la lectura; el nombre en el cuerpo no basta, porque una solicitud registrada después con
    ese nombre la promovería. Una identidad con cuerpos distintos sigue siendo conflicto (capa 1), con o sin linaje.
    """
    cuerpos = {}
    for e in lecs:
        cuerpos.setdefault(e["id"], set()).add(canonico(e["contenido"]["cuerpo"]))
    pasan, aparte = [], []
    for e in lecs:
        (pasan if len(cuerpos[e["id"]]) > 1 or "solicitud_ref" in e["contenido"] else aparte).append(e)
    return pasan, aparte


def calcular(contrato_el: dict, sols: list, lecs: list) -> dict:
    """Resultado y diseño de §5–§6 sobre la evidencia dada. No lee nada fuera de los elementos.

    El evaluador de T2-1 no cambia: solo recibe las lecturas con linaje autorizante. Las demás conservan su
    diagnóstico de no autorizadas, en orden de registro, sin entrar en la cobertura ni en el filtro."""
    contrato = contrato_de(contrato_el)
    solicitudes = [solicitud_de(e) for e in sols]
    restante = contrato["presupuesto"] - sum(s["costo"] for s in solicitudes)
    pasan, aparte = _autorizadas_por_linaje(lecs)
    resultado = P.proyectar(contrato, [lectura_de(e) for e in pasan], solicitudes)
    if aparte:
        posicion = {}
        for i, e in enumerate(lecs):
            posicion.setdefault(e["id"], i)
        extra = [dict(P.admitir(contrato, lectura_de(e), {}), motivo=NO_AUTORIZADA_POR_LINAJE) for e in aparte]
        orden = sorted(enumerate(resultado["diagnosticos"] + extra), key=lambda x: (posicion[x[1]["lectura"]], x[0]))
        resultado["diagnosticos"] = [d for _, d in orden]
    diseno = P.disenar(contrato, resultado, contrato["menu"], restante)
    return dict(contrato_ref=clave_de(contrato_el), solicitud_refs=[clave_de(e) for e in sols],
                lectura_refs=[clave_de(e) for e in lecs], presupuesto_restante=restante,
                resultado=resultado, diseno=diseno)


def _distintos(a: dict, b: dict) -> list:
    return sorted(k for k in set(a) | set(b) if canonico(a.get(k)) != canonico(b.get(k)))


# --------------------------------------------------------------------------
# Contratos de entrada C20–C24 (los llama Registro._contratos_entrada)
# --------------------------------------------------------------------------

def _confirmado(vista, ref: str) -> str | None:
    """Contrato vigente, admitido y confirmado por una persona (como C18 para el compromiso de T1)."""
    el = vista.por_clave.get(ref)
    if el is None or el["tipo"] != "contrato_proyeccion":
        return None  # C3 ya lo reporta
    serie = vista.serie(ref)
    if serie[-1] is not vista.versiones[el["id"]][-1]:
        return f"{ref} no está vigente: tiene una versión posterior con otro contenido"
    if serie[-1]["admision"]["estado"] != "admitido":
        return f"{ref} no está confirmado por una persona: admisión {serie[-1]['admision']['estado']}"
    confirmado = any(v["verificador"] == "confirmacion_persona" and v["resultado"] == "pasa"
                     for e in serie for v in e["admision"].get("verificaciones", []))
    return None if confirmado else f"{ref} está admitido sin confirmación de una persona"


def contratos_entrada(reg: Registro, vista, lote: list, actor: dict) -> list:
    errores = []
    previa = reg.vista()
    de_motor = [e for e in lote if e["tipo"] in ("solicitud_lectura", "lectura", "proyeccion")]
    if de_motor and len(lote) > 1:
        errores.append(diag("SPEC009-LOTE", clave_de(de_motor[0]),
                            "una solicitud, una lectura o una proyección se registra sola en su lote"))
        return errores
    for el in lote:
        clave, c, tipo = clave_de(el), el["contenido"], el["tipo"]
        if tipo == "contrato_proyeccion":
            # C20: el contrato es evaluable por T2/D1 (familia, pregunta, operador, menú y presupuesto válidos).
            try:
                contrato = copy.deepcopy(c)
                P.disenar(contrato, P.proyectar(contrato), contrato["menu"], contrato["presupuesto"])
            except P.ErrorDeContrato as exc:
                errores.append(diag("SPEC009-CONTRATO", clave, str(exc)))
            continue
        # C21: canal e inmutabilidad.
        if tipo in ("solicitud_lectura", "proyeccion"):
            if actor != MOTOR_PROYECCION:
                errores.append(diag("SPEC009-CANAL", clave, f"una {tipo} solo la registra motor/proyeccion"))
            if el["version"] > 1:
                errores.append(diag("SPEC009-INMUTABLE", clave, f"una {tipo} no se versiona: se registra otra"))
        if tipo == "lectura" and actor.get("clase") not in ("importador", "persona"):
            errores.append(diag("SPEC009-CANAL", clave, "una lectura la entrega un importador o una persona"))
        if errores:
            continue
        if tipo == "lectura":
            errores.extend(_contrato_lectura(previa, el))
            continue
        problema = _confirmado(previa, c["contrato_ref"])
        if problema:
            errores.append(diag("SPEC009-CONTRATO", clave, problema))
            continue
        contrato_el = previa.por_clave[c["contrato_ref"]]
        sols, lecs = evidencia(previa, c["contrato_ref"])
        if tipo == "solicitud_lectura":
            errores.extend(_contrato_solicitud(previa, el, contrato_el, sols, lecs))
        else:
            errores.extend(_contrato_proyeccion(el, contrato_el, sols, lecs))
    return errores


def previa_versiones(vista, eid) -> list:
    return [e for e in vista.versiones.get(eid, []) if e["tipo"] == "lectura"]


def _contrato_lectura(previa, el) -> list:
    """C23: linaje de la lectura. El sello y la identidad (C23a) los comprueba el validador."""
    clave, c = clave_de(el), el["contenido"]
    # Remanente H1 × T2-21: la misma identidad con el mismo cuerpo sellado ya registrado no se registra otra vez con
    # otro envoltorio; su linaje y su autorización quedan los de la primera entrega.
    for anterior in previa_versiones(previa, el["id"]):
        if canonico(anterior["contenido"]["cuerpo"]) == canonico(c["cuerpo"]):
            return [diag("SPEC009-LINAJE", clave, f"el mismo cuerpo ya está registrado como {clave_de(anterior)}: "
                                                  "su linaje no se modifica después")]
    nombrada = c["cuerpo"].get("solicitud")
    registrada = next((vs[-1] for eid, vs in previa.versiones.items()
                       if eid == nombrada and vs[-1]["tipo"] == "solicitud_lectura"), None)
    ref = c.get("solicitud_ref")
    if ref is None:
        if registrada is not None:
            return [diag("SPEC009-LINAJE", clave, f"el cuerpo nombra la solicitud registrada {nombrada} sin citarla")]
        return []  # lectura no autorizada: se conserva y la proyección la diagnostica
    sol = previa.por_clave.get(ref)
    if sol is None:
        return [diag("SPEC009-ORDEN", clave, f"{ref} no estaba registrada antes de la lectura")]
    if sol["tipo"] != "solicitud_lectura":
        return []  # C3
    errores = []
    if sol["id"] != nombrada:
        errores.append(diag("SPEC009-LINAJE", clave, f"cita {ref} pero el cuerpo nombra la solicitud {nombrada!r}"))
    if sol["contenido"]["contrato_ref"] != c["contrato_ref"]:
        errores.append(diag("SPEC009-LINAJE", clave, f"{ref} pertenece a {sol['contenido']['contrato_ref']}"))
    return errores


def _contrato_solicitud(previa, el, contrato_el, sols, lecs) -> list:
    """C22: la solicitud sale de la proyección vigente (una adquisición por episodio) y coincide con su diseño."""
    clave, c = clave_de(el), el["contenido"]
    proy = previa.por_clave.get(c["proyeccion_ref"])
    if proy is None or proy["tipo"] != "proyeccion":
        return []  # C3
    pc = proy["contenido"]
    if pc["contrato_ref"] != c["contrato_ref"]:
        return [diag("SPEC009-SOLICITUD", clave, f"{c['proyeccion_ref']} es de otro contrato")]
    if pc["solicitud_refs"] != [clave_de(e) for e in sols] or pc["lectura_refs"] != [clave_de(e) for e in lecs]:
        return [diag("SPEC009-VIGENTE", clave, f"{c['proyeccion_ref']} no es la proyección vigente: hay evidencia "
                                               "o solicitudes posteriores")]
    dis = pc["diseno"]
    if dis["adquisicion"] != "recomendada" or c["accion"] != dis["recomendacion"]:
        return [diag("SPEC009-SOLICITUD", clave, f"el diseño citado no recomienda {c['accion']} "
                                                 f"(adquisición {dis['adquisicion']}, recomendación {dis['recomendacion']})")]
    contrato = contrato_de(contrato_el)
    esperada = P.solicitud_para(contrato, pc["resultado"], dis, contrato["menu"])
    esperada.pop("id")
    distintos = _distintos(esperada, {k: v for k, v in c.items() if k not in CAMPOS_REF_SOLICITUD})
    if distintos:
        return [diag("SPEC009-SOLICITUD", clave, f"difiere del diseño registrado en {', '.join(distintos)}")]
    return []


def _contrato_proyeccion(el, contrato_el, sols, lecs) -> list:
    """C24: la proyección cubre toda la evidencia registrada del contrato y coincide con el recálculo."""
    clave, c = clave_de(el), el["contenido"]
    try:
        esperado = calcular(contrato_el, sols, lecs)
    except P.ErrorDeContrato as exc:
        return [diag("SPEC009-CALCULO", clave, f"no se puede recalcular: {exc}")]
    errores = []
    for campo in ("solicitud_refs", "lectura_refs"):
        if c[campo] != esperado[campo]:
            errores.append(diag("SPEC009-EVIDENCIA", clave, f"{campo} debe ser toda la evidencia registrada del "
                                                            f"contrato, en orden de registro: {esperado[campo]}"))
    if errores:
        return errores
    distintos = _distintos(esperado, c)
    if distintos:
        errores.append(diag("SPEC009-CALCULO", clave, f"no coincide con el recálculo en {', '.join(distintos)}"))
    return errores


# --------------------------------------------------------------------------
# Operaciones
# --------------------------------------------------------------------------

def _proponer(reg: Registro, actor: dict, clave: str, elemento: dict) -> dict:
    return reg.proponer(actor, reg.cabecera["id"], reg.revision, clave, [elemento])


def _elemento(eid, tipo, motivo, contenido, procedencia):
    return dict(id=eid, tipo=tipo, motivo=motivo, contenido=contenido,
                atributos=dict(procedencia=procedencia, **copy.deepcopy(SIN_ATRIBUTOS)))


def registrar_contrato(reg: Registro, actor: dict, eid: str, contrato: dict, motivo: str = "Contrato de proyección T2/D1") -> dict:
    """Propone el contrato. Solo queda admitido si lo propone o lo reevalúa una persona (C20)."""
    el = _elemento(eid, "contrato_proyeccion", motivo, copy.deepcopy(contrato), {"tipo": "declarado"})
    return _proponer(reg, actor, f"t2/contrato/{eid}/{hashlib.sha256(canonico(contrato)).hexdigest()}", el)


def _siguiente(vista, tipo: str, contrato_ref: str) -> int:
    """Número del siguiente elemento de `tipo` del contrato, contando todas sus versiones: una versión nueva del
    contrato no reutiliza identidades de la anterior."""
    cid = separar_ref(contrato_ref)[0]
    return sum(1 for e in vista.por_clave.values() if e["tipo"] == tipo
               and separar_ref(e["contenido"]["contrato_ref"])[0] == cid) + 1


def ultima_proyeccion(vista, contrato_ref: str):
    ps = [e for e in vista.por_clave.values() if e["tipo"] == "proyeccion" and e["contenido"]["contrato_ref"] == contrato_ref]
    return _orden(vista, ps)[-1] if ps else None


def registrar_proyeccion(reg: Registro, contrato_ref: str) -> dict:
    """Registra la proyección de toda la evidencia del contrato. Si la última ya la cubre, no hay evento nuevo."""
    vista = reg.vista()
    # C20 también en la ruta sin evento nuevo (GPT-T2P-H2): una proyección anterior no es vigente para operar si
    # el contrato no está confirmado o fue superado.
    problema = _confirmado(vista, contrato_ref)
    if problema:
        return dict(ref=None, nuevo_evento=False, recibo=None, diagnosticos=[diag("SPEC009-CONTRATO", contrato_ref, problema)])
    sols, lecs = evidencia(vista, contrato_ref)
    ultima = ultima_proyeccion(vista, contrato_ref)
    refs = ([clave_de(e) for e in sols], [clave_de(e) for e in lecs])
    if ultima and (ultima["contenido"]["solicitud_refs"], ultima["contenido"]["lectura_refs"]) == refs:
        return dict(ref=clave_de(ultima), nuevo_evento=False, recibo=None)
    contenido = calcular(vista.por_clave[contrato_ref], sols, lecs)
    eid = f"{separar_ref(contrato_ref)[0]}.proy-{_siguiente(vista, 'proyeccion', contrato_ref)}"
    derivado = sorted({contrato_ref, *refs[0], *refs[1]})
    el = _elemento(eid, "proyeccion", "Proyección de SPEC-009 §5–§6 sobre la evidencia registrada", contenido,
                   {"tipo": "derivado", "derivado_de": derivado})
    recibo = _proponer(reg, MOTOR_PROYECCION, f"t2/proyeccion/{eid}", el)
    return dict(ref=f"{eid}@1" if recibo["resultado"] == "registrado" else None, nuevo_evento=recibo["resultado"] == "registrado",
                recibo=recibo)


def registrar_solicitud(reg: Registro, proyeccion_ref: str) -> dict:
    """Registra, antes de abrir la lectura, la solicitud que recomienda el diseño de la proyección vigente."""
    vista = reg.vista()
    proy = vista.por_clave[proyeccion_ref]["contenido"]
    contrato_ref = proy["contrato_ref"]
    contrato = contrato_de(vista.por_clave[contrato_ref])
    sol = P.solicitud_para(contrato, proy["resultado"], proy["diseno"], contrato["menu"])
    eid = f"{separar_ref(contrato_ref)[0]}.sol-{sol['accion']}-{_siguiente(vista, 'solicitud_lectura', contrato_ref)}"
    contenido = dict(contrato_ref=contrato_ref, proyeccion_ref=proyeccion_ref,
                     **{k: v for k, v in sol.items() if k != "id"})
    el = _elemento(eid, "solicitud_lectura", f"Solicitud de lectura de la acción {sol['accion']}", contenido,
                   {"tipo": "derivado", "derivado_de": [proyeccion_ref]})
    recibo = _proponer(reg, MOTOR_PROYECCION, f"t2/solicitud/{eid}", el)
    ok = recibo["resultado"] == "registrado"
    return dict(ref=f"{eid}@1" if ok else None, solicitud=dict(sol, id=eid) if ok else None, recibo=recibo)


def incorporar_lectura(reg: Registro, actor: dict, contrato_ref: str, lectura: dict) -> dict:
    """Registra una lectura entregada (§7.5). Misma identidad y mismo cuerpo: el recibo original, sin evento ni
    costo nuevos. Misma identidad y otro cuerpo: versión nueva, que la proyección trata como conflicto.
    Sello alterado: rechazo en la entrada con diagnóstico de integridad; el expediente no cambia."""
    vista = reg.vista()
    eid = lectura.get("id")
    nombrada = lectura.get("solicitud")
    sol = vista.versiones.get(nombrada, [None])[-1] if isinstance(nombrada, str) else None
    contenido = dict(contrato_ref=contrato_ref, cuerpo=copy.deepcopy(lectura))
    if sol is not None and sol["tipo"] == "solicitud_lectura":
        contenido["solicitud_ref"] = clave_de(sol)
    # Se compara el cuerpo sellado, no el envoltorio: la solicitud disponible ahora no cambia el linaje de una
    # entrega anterior (remanente H1 × T2-21).
    for previa in previa_versiones(vista, eid) if isinstance(eid, str) else []:
        if canonico(previa["contenido"]["cuerpo"]) == canonico(contenido["cuerpo"]):
            original = reg.lotes[vista.revision_de[clave_de(previa)] - 1]["recibo"]
            return dict(ref=clave_de(previa), nuevo_evento=False, recibo=copy.deepcopy(original))
    el = _elemento(eid, "lectura", "Lectura entregada", contenido, {"tipo": "declarado"})
    huella = hashlib.sha256(canonico(contenido)).hexdigest()
    recibo = _proponer(reg, actor, f"t2/lectura/{eid}/{huella}", el)
    ok = recibo["resultado"] == "registrado"
    return dict(ref=recibo["elementos"][0]["ref"] if ok else None, nuevo_evento=ok, recibo=recibo)


def episodio_registrado(reg: Registro, contrato_ref: str, entregar, actor_entrega: dict) -> dict:
    """§7: proyección vigente → solicitud registrada → lectura → proyección. Una adquisición por episodio."""
    antes = registrar_proyeccion(reg, contrato_ref)
    if antes["ref"] is None:
        return dict(parada="proyeccion_rechazada", antes=antes, solicitud=None, lectura=None, costo_consumido=0)
    proy = reg.vista().por_clave[antes["ref"]]["contenido"]
    dis = proy["diseno"]
    salida = dict(antes=antes["ref"], diseno=dis, solicitud=None, lectura=None, despues=antes["ref"],
                  costo_consumido=0, presupuesto_restante=proy["presupuesto_restante"])
    if dis["adquisicion"] != "recomendada":
        return dict(salida, parada=dis["adquisicion"], accion=None)
    sol = registrar_solicitud(reg, antes["ref"])
    if sol["ref"] is None:
        return dict(salida, parada="solicitud_rechazada", recibo_solicitud=sol["recibo"])
    salida.update(solicitud=sol["ref"], accion=sol["solicitud"]["accion"], costo_consumido=sol["solicitud"]["costo"],
                  presupuesto_restante=proy["presupuesto_restante"] - sol["solicitud"]["costo"],
                  particion_esperada=sol["solicitud"]["predicciones"])
    lectura = entregar(copy.deepcopy(sol["solicitud"]))
    previas = {e["id"] for e in evidencia(reg.vista(), contrato_ref)[1]}
    if lectura.get("solicitud") != sol["solicitud"]["id"] or lectura.get("id") in previas:
        repetida = incorporar_lectura(reg, actor_entrega, contrato_ref, lectura) if lectura.get("id") in previas else None
        despues = registrar_proyeccion(reg, contrato_ref)
        return dict(salida, lectura=None, recibo_lectura=repetida and repetida["recibo"], despues=despues["ref"],
                    celda_realizada=None, dentro_de_particion=None, parada="recibo_no_corresponde",
                    motivo="la lectura entregada no es una lectura nueva de la solicitud emitida")
    inc = incorporar_lectura(reg, actor_entrega, contrato_ref, lectura)
    despues = registrar_proyeccion(reg, contrato_ref)
    res = reg.vista().por_clave[despues["ref"]]["contenido"]["resultado"]
    dg = next((d for d in res["diagnosticos"] if d["lectura"] == lectura.get("id")), None)
    usada = dg is not None and dg["estado"] == P.USADA
    celda = str(lectura["z"]) if usada else None
    if res["estado"] in (P.SIGNO_IDENTIFICADO, P.EFECTO_NULO):
        parada = "pregunta_resuelta"
    elif res["estado"] == P.FAMILIA_INCOMPATIBLE:
        parada = "revision_humana"
    else:
        parada = "una_adquisicion_por_episodio"
    return dict(salida, lectura=inc["ref"], recibo_lectura=inc["recibo"], diagnostico_lectura=dg,
                despues=despues["ref"], celda_realizada=celda,
                dentro_de_particion=celda in sol["solicitud"]["predicciones"] if usada else None, parada=parada)


# --------------------------------------------------------------------------
# Integridad de recibos y reconstrucción (T2-21, T2-22)
# --------------------------------------------------------------------------

def verificar_recibo(reg: Registro, recibo: dict) -> list:
    """Un recibo de registro corresponde a un lote de la cadena. Se comprueban resultado, revisión, hash de estado,
    referencias de los elementos y, para cada uno, su admisión (frente al elemento encadenado), su condición y sus
    limitaciones (frente a la vista en esa revisión) (GPT-T2P-H3). Los avisos del recibo no están encadenados ni
    se recalculan: no se les atribuye integridad. No es una firma externa."""
    rev = recibo.get("revision") if isinstance(recibo, dict) else None
    if not isinstance(rev, int) or not 1 <= rev <= reg.revision or recibo.get("resultado") != "registrado":
        return [diag("SPEC009-RECIBO", str(rev), "el recibo no corresponde a ningún lote registrado")]
    lote = reg.lotes[rev - 1]
    errores = []
    if recibo.get("hash_estado") != lote["hash_estado"]:
        errores.append(diag("SPEC009-RECIBO", f"revision {rev}", "el hash de estado del recibo no es el de la cadena"))
    if [e.get("ref") for e in recibo.get("elementos", [])] != lote["elementos"]:
        errores.append(diag("SPEC009-RECIBO", f"revision {rev}", "los elementos del recibo no son los del lote"))
        return errores
    vista = reg.vista(hasta=rev)
    for e in recibo["elementos"]:
        el = vista.por_clave[e["ref"]]
        if e.get("admision") != el["admision"]["estado"]:
            errores.append(diag("SPEC009-RECIBO", e["ref"], f"admisión {e.get('admision')!r} en el recibo; "
                                                            f"el elemento encadenado dice {el['admision']['estado']!r}"))
        esperado = vista.limitaciones(el)
        for campo in ("limitaciones", "condicion"):
            if canonico(e.get(campo)) != canonico(esperado.get(campo)):
                errores.append(diag("SPEC009-RECIBO", e["ref"], f"{campo} del recibo no coincide con la vista en la revisión {rev}"))
    return errores


def reconstruir(reg: Registro, contrato_ref: str | None = None) -> dict:
    """Recupera, solo desde el expediente, pregunta, familia, contexto físico, solicitudes, lecturas y
    proyecciones; recalcula cada proyección con su propia evidencia y la vigente con toda la registrada."""
    vista = reg.vista()
    diagnosticos = [dict(codigo=d.codigo, lugar=d.lugar, mensaje=d.mensaje) for d in validar(reg.documento())]
    for lote in reg.lotes:
        if any(vista.por_clave[k]["tipo"] in ("solicitud_lectura", "lectura", "proyeccion") for k in lote["elementos"]):
            diagnosticos.extend(verificar_recibo(reg, lote["recibo"]))
    contratos = [e for e in vista.por_clave.values() if e["tipo"] == "contrato_proyeccion"]
    if contrato_ref is None:
        if not contratos:
            return dict(expediente=reg.cabecera["id"], revision=reg.revision, hash_estado=reg.hash_estado,
                        contratos=[], diagnosticos=diagnosticos)
        contrato_ref = clave_de(_orden(vista, contratos)[-1])
    contrato_el = vista.por_clave[contrato_ref]
    contrato = contrato_de(contrato_el)
    problema_contrato = _confirmado(vista, contrato_ref)
    serie = vista.serie(contrato_ref)
    estado_contrato = dict(
        vigente=serie[-1] is vista.versiones[contrato_el["id"]][-1], admision=vista.admision(contrato_ref),
        confirmado_por_persona=any(v["verificador"] == "confirmacion_persona" and v["resultado"] == "pasa"
                                   for e in serie for v in e["admision"].get("verificaciones", [])),
        apto_para_operar=problema_contrato is None, problema=problema_contrato)
    sols, lecs = evidencia(vista, contrato_ref)
    proys = _orden(vista, [e for e in vista.por_clave.values() if e["tipo"] == "proyeccion"
                           and e["contenido"]["contrato_ref"] == contrato_ref])
    por_clave = vista.por_clave
    recalculos = []
    for p in proys:
        c = p["contenido"]
        rehecho = calcular(contrato_el, [por_clave[r] for r in c["solicitud_refs"]], [por_clave[r] for r in c["lectura_refs"]])
        distintos = _distintos(rehecho, c)
        # Autorización histórica: la que tenía al registrarse, cuando C20 exigía el contrato vigente y confirmado.
        recalculos.append(dict(ref=clave_de(p), coincide=not distintos, distintos=distintos,
                               registrada_en_revision=vista.revision_de[clave_de(p)],
                               autorizacion_historica=c["resultado"]["alcance"]["conclusion_autorizada"]))
        if distintos:
            diagnosticos.append(diag("SPEC009-CALCULO", clave_de(p), f"no coincide con el recálculo en {', '.join(distintos)}"))
    vigente = calcular(contrato_el, sols, lecs)
    registrada = proys[-1]["contenido"] if proys else None
    al_dia = registrada is not None and not _distintos(vigente, registrada)
    res = vigente["resultado"]
    solicitudes = []
    for s in sols:
        c = s["contenido"]
        solicitudes.append(dict(ref=clave_de(s), accion=c["accion"], u=c["u"], s_m=c["s_m"], costo=c["costo"],
                                proyeccion_ref=c["proyeccion_ref"], region_previa=c["region_previa"],
                                region_previa_huella=c["region_previa_huella"],
                                digest_coincide=P.huella(c["region_previa"]) == c["region_previa_huella"],
                                predicciones=c["predicciones"], registrada_en_revision=vista.revision_de[clave_de(s)]))
    lecturas = [dict(ref=clave_de(e), raiz=e["contenido"]["cuerpo"]["raiz"], solicitud_ref=e["contenido"].get("solicitud_ref"),
                     huella=e["contenido"]["cuerpo"]["huella"], sello_valido=sello_valido(e["contenido"]["cuerpo"]),
                     registrada_en_revision=vista.revision_de[clave_de(e)]) for e in lecs]
    return dict(
        expediente=reg.cabecera["id"], version_esquema=reg.cabecera["version_esquema"], revision=reg.revision,
        hash_estado=reg.hash_estado, evaluador=P.VERSION, contrato_ref=contrato_ref,
        admision_contrato=vista.admision(contrato_ref), estado_contrato=estado_contrato,
        pregunta=contrato["pregunta"], familia=dict(ids=sorted(l["id"] for l in contrato["familia"]),
                                                    huella=P.huella_familia(contrato["familia"])),
        contexto_fisico_huella=P.huella_contexto_fisico(contrato), operador=contrato["operador"],
        presupuesto=contrato["presupuesto"], presupuesto_restante=vigente["presupuesto_restante"],
        solicitudes=solicitudes, lecturas=lecturas, proyecciones=recalculos,
        proyeccion_registrada_al_dia=al_dia, vigente_para_operar=al_dia and problema_contrato is None,
        calculo=dict(F_antes=res["F_antes"], F=res["F"], E=res["E"], S=res["S"], estado=res["estado"],
                     exclusiones=res["exclusiones"], cobertura=res["cobertura"],
                     diagnosticos=[{k: d.get(k) for k in ("lectura", "estado", "capa", "motivo")} for d in res["diagnosticos"]]),
        # GPT-T2P-H2: la conclusión vigente exige la autorización física y el contrato vigente y confirmado (C20);
        # ninguna de las dos se oculta.
        autorizacion=dict(conclusion_autorizada=res["alcance"]["conclusion_autorizada"] and problema_contrato is None,
                          autorizacion_fisica=res["alcance"]["conclusion_autorizada"],
                          contrato_vigente_y_confirmado=problema_contrato is None,
                          premisas_fisicas_bloqueantes=res["alcance"]["premisas_fisicas_bloqueantes"],
                          premisas_asumidas=sorted(set(res["premisas_asumidas"]) | set(res["alcance"]["premisas_fisicas_asumidas"])),
                          garantia=res["garantia"]),
        adquisicion=dict(adquisicion=vigente["diseno"]["adquisicion"], recomendacion=vigente["diseno"]["recomendacion"],
                         W=vigente["diseno"]["W"], costo=vigente["diseno"]["costo"],
                         operable=problema_contrato is None),
        diagnosticos=diagnosticos)


# --------------------------------------------------------------------------
# CLI local
# --------------------------------------------------------------------------

PERSONA = {"clase": "persona", "id": "el-investigador"}
IMPORTADOR = {"clase": "importador", "id": "banco-sintetico"}


def recorrido(directorio, contrato: dict, ley: str, contrato_id: str = "contrato-d1") -> dict:
    """Recorrido §7 con una lectura sintética de desarrollo generada por la ley `ley` (la política no la ve)."""
    reg = Registro.crear(directorio, "t2-d1", "Recorrido T2/D1", {"nivel_actual": 1, "nivel_objetivo": 1, "afecta_personas": False})
    rec = registrar_contrato(reg, PERSONA, contrato_id, contrato)
    if rec["resultado"] != "registrado":
        raise SystemExit(json.dumps(rec, ensure_ascii=False, indent=2))
    f = next(l["f"] for l in contrato["familia"] if l["id"] == ley)

    def entregar(sol):
        return P.sellar(dict(id=f"lec-{sol['accion']}-1", raiz=f"lec-{sol['accion']}-1", solicitud=sol["id"],
                             u=sol["u"], s_m=sol["s_m"], z=P.cierre(f, sol["u"], sol["s_m"]),
                             operador=sol["operador"], momento=sol["momento"], unidad=sol["unidad"],
                             regimen=sol["regimen"], clase="sintetica_de_desarrollo", premisas=[]))
    return episodio_registrado(reg, f"{contrato_id}@1", entregar, IMPORTADOR)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m buffalo_lab.registro_proyeccion")
    sub = ap.add_subparsers(dest="orden", required=True)
    r = sub.add_parser("reconstruir", help="reabre el expediente y reconstruye el resultado de T2/D1")
    r.add_argument("directorio")
    r.add_argument("--contrato")
    g = sub.add_parser("recorrido", help="crea un expediente y registra un episodio con una lectura sintética")
    g.add_argument("directorio")
    g.add_argument("--contrato-json", required=True)
    g.add_argument("--ley", required=True)
    a = ap.parse_args(argv)
    if a.orden == "recorrido":
        contrato = json.loads(Path(a.contrato_json).read_text(encoding="utf-8"))
        salida = recorrido(a.directorio, contrato, a.ley)
    else:
        salida = reconstruir(Registro.abrir(a.directorio), a.contrato)
    json.dump(salida, sys.stdout, ensure_ascii=False, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 1 if salida.get("diagnosticos") else 0


if __name__ == "__main__":
    raise SystemExit(main())
