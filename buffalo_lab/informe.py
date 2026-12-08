"""Explicación mínima de lo aprendido (SPEC-007 v0.1, con las precisiones de su aprobación).

El informe es una vista del expediente en una revisión, compuesta con plantillas deterministas a partir
de campos de los elementos citados. No es evidencia nueva ni una entrega del custodio. La lista de
expresiones prohibidas es una protección complementaria, no una garantía semántica. Cada requisito citado
entre corchetes remite a docs/specs/SPEC-007-explicacion-minima.md.
"""
from __future__ import annotations

import re
from dataclasses import replace

from .ejecutor import Almacen
from .registro import diag

ACTOR = {"clase": "motor", "id": "informe"}
PREFIJO = "fuente-informe-"
SIN_ELEMENTOS = "Sin elementos en esta revisión."
TITULO_COMENTARIO = "Comentario propuesto (no verificado por el software)"
PROHIBIDAS = ("identificación discriminante", "mecanismo identificado", "se identificó el mecanismo", "queda demostrado",
              "válido para cafeterías reales", "aplicable a cafeterías reales")
COBERTURA = "informe derivado del expediente con plantillas deterministas; no es una entrega del custodio"
COBERTURA_MUNDO = "La evidencia de esta sección es de un mundo sintético; no es evidencia de cafeterías reales."
SECCIONES = ("1. Sistema y pregunta", "2. Modelos y supuestos", "3. Entregas importadas",
             "4. Qué distinguen las entregas", "5. Experimento y predicciones", "6. Resultado y contraste",
             "7. Qué cambió después del contraste")
CITA = re.compile(r"\[([^\[\]]+)\]$")
REF = re.compile(r"[a-z0-9][a-z0-9_.-]*@\d+")


class ErrorDeInforme(Exception):
    def __init__(self, diagnosticos):
        super().__init__("; ".join(f"{d['codigo']}: {d['mensaje']}" for d in diagnosticos))
        self.diagnosticos = diagnosticos


def _ref(el):
    return f"{el['id']}@{el['version']}"


def _autor(el):
    a = el["autor"]
    return f"{a.get('clase')}/{a.get('id')}"


def _vigentes(vista, tipo):
    return [vs[-1] for _, vs in sorted(vista.versiones.items()) if vs[-1]["tipo"] == tipo]


class _Redactor:
    def __init__(self, vista):
        self.vista = vista
        self.lineas = []
        self.citas = set()

    def afirmar(self, texto, *refs):
        """[R03, R05] Una afirmación termina con sus citas y muestra las limitaciones heredadas."""
        refs = sorted(set(refs))
        lims = set()
        for r in refs:
            el = self.vista.por_clave.get(r)
            if el is not None:
                lims |= {x["limitacion"] for x in self.vista.limitaciones(el).get("limitaciones", [])}
        sufijo = f" (limitaciones: {', '.join(sorted(lims))})" if lims else ""
        self.lineas.append(f"- {texto}{sufijo} [{', '.join(refs)}]")
        self.citas |= set(refs)

    def texto(self, t=""):
        self.lineas.append(t)


def _plano(texto: str) -> str:
    """Texto de un campo en una sola línea, para citarlo sin alterarlo."""
    return " ".join(str(texto).split())


def _seccion(r, titulo, contenido):
    r.texto(f"## {titulo}")
    r.texto()
    antes = len(r.lineas)
    contenido()
    if len(r.lineas) == antes:
        r.texto(SIN_ELEMENTOS)
    r.texto()


def generar(registro, revision: int | None = None, comentario_ref: str | None = None) -> tuple[str, list]:
    """[R01, R02] Devuelve (Markdown, citas) del expediente en la revisión dada; determinista."""
    n = registro.revision if revision is None else revision
    vista = registro.vista(hasta=n)
    r = _Redactor(vista)
    r.texto(f"# Informe del expediente {registro.cabecera['id']}")
    r.texto()
    r.texto(f"Revisión: {n}")
    r.texto()
    r.texto("Cada afirmación procede de una plantilla aplicada a campos del expediente y cita los elementos que la "
            "sostienen. La lista de expresiones prohibidas es una protección complementaria, no una garantía semántica.")
    r.texto()
    evals = _vigentes(vista, "evaluacion_hipotesis")
    e4 = [e for e in evals if any(b.startswith("cifra-e4-delta@") for b in e["contenido"].get("base_refs", []))]

    def s1():
        for f in _vigentes(vista, "fuente"):
            if f["id"].startswith("fuente-e0-"):
                r.afirmar(f"Fuente de E0: {f['contenido']['titulo']} (sha256 {f['contenido']['artefacto']['sha256'][:12]}…).", _ref(f))
        for fp in _vigentes(vista, "ficha_problema"):
            for p in fp["contenido"]["preguntas"]:
                r.afirmar(f"Pregunta: {p}", _ref(fp))
        for h in _vigentes(vista, "hipotesis"):
            c = h["contenido"]
            r.afirmar(f"Hipótesis {c.get('mecanismo_propuesto', 'sin mecanismo')}: {c['enunciado']}; disposición "
                      f"{c['disposicion']}; admisión {vista.admision(_ref(h))}.", _ref(h))

    def s2():
        for m in _vigentes(vista, "modelo"):
            hips = ", ".join(m["contenido"].get("hipotesis_refs", [])) or "ninguna"
            r.afirmar(f"Modelo {m['id']} (hipótesis {hips}); admisión {vista.admision(_ref(m))}.", _ref(m),
                      *m["contenido"].get("hipotesis_refs", []))
        for s in _vigentes(vista, "supuesto"):
            inc, c = s["atributos"]["incertidumbre"], s["contenido"]
            valor = f"valor {c['valor']}" if "valor" in c else (f"intervalo [{inc['minimo']}, {inc['maximo']}]"
                                                                 if inc["forma"] == "intervalo" else inc["forma"])
            r.afirmar(f"Supuesto {s['id']}: {c['enunciado']}; {valor}.", _ref(s))

    def s3():
        importadas = [f for f in _vigentes(vista, "fuente")
                      if f["autor"].get("clase") == "importador" and not f["id"].startswith("fuente-e0-")]
        for f in importadas:
            r.afirmar(f"Entrega {f['contenido']['titulo']} importada por el canal importador (sha256 "
                      f"{f['contenido']['artefacto']['sha256'][:12]}…).", _ref(f))
        if importadas:
            r.texto(COBERTURA_MUNDO)

    def s4():
        hechas = False
        for e in evals:
            if e in e4:
                continue
            c = e["contenido"]
            fuentes = [b for b in c.get("base_refs", []) if (vista.por_clave.get(b) or {}).get("tipo") == "fuente"]
            r.afirmar(f"Evaluación empírica de {c['hipotesis_ref']}: {c['estado']}, discriminante "
                      f"{str(c.get('discriminante', False)).lower()}.", _ref(e), c["hipotesis_ref"], *fuentes)
            if c.get("nota"):
                r.afirmar(f"Nota metodológica de {_ref(e)}: {_plano(c['nota'])}", _ref(e))
            hechas = True
        evals_refs = {_ref(e) for e in evals}
        for d in _vigentes(vista, "decision"):
            if evals_refs & set(d["atributos"]["procedencia"].get("derivado_de", [])):
                r.afirmar(f"Necesidad de información ({_autor(d)}): {d['contenido']['enunciado']}.", _ref(d))
        if hechas:
            r.texto(COBERTURA_MUNDO)

    def s5():
        for c in _vigentes(vista, "cifra"):
            inc = c["atributos"]["incertidumbre"]
            if c["autor"] == {"clase": "motor", "id": "analisis"} and inc.get("forma") == "intervalo":
                r.afirmar(f"Envolvente {c['contenido']['escenario']} de {c['contenido']['variable']['variable_id']} "
                          f"en {c['contenido']['variable']['modelo_ref']}: [{inc['minimo']:g}, {inc['maximo']:g}].", _ref(c))
                if inc.get("descripcion"):
                    r.afirmar(f"Limitaciones de la envolvente {_ref(c)}: {_plano(inc['descripcion'])}", _ref(c))
        for x in _vigentes(vista, "experimento"):
            r.afirmar(f"Experimento {x['id']}: intervención {x['contenido']['intervencion']}.", _ref(x))
            for nombre, crit in sorted(x["contenido"]["criterios"].items()):
                r.afirmar(f"Criterio {nombre} de {_ref(x)}: {crit['nivel']}; {_plano(crit.get('nota', 'sin nota'))}", _ref(x))
        for p in _vigentes(vista, "prediccion"):
            refs = [_ref(p), p["contenido"]["hipotesis_ref"]] + ([p["contenido"]["cifra_ref"]] if p["contenido"].get("cifra_ref") else [])
            r.afirmar(f"Predicción de {p['contenido']['hipotesis_ref']} con la cifra {p['contenido'].get('cifra_ref', 'ninguna')}.", *refs)
        for f in _vigentes(vista, "fuente"):
            if f["contenido"].get("titulo") == "solicitud.json":
                r.afirmar(f"Solicitud con sha256 {f['contenido']['artefacto']['sha256']}; {f['contenido'].get('cobertura', '')}.", _ref(f))
        for d in _vigentes(vista, "decision"):
            if d["contenido"].get("clase") == "intervencion":
                r.afirmar(f"Aprobación de la solicitud por {_autor(d)}: {d['contenido']['justificacion']}.", _ref(d),
                          *d["atributos"]["procedencia"].get("derivado_de", []))

    def s6():
        for c in _vigentes(vista, "cifra"):
            if c["id"].startswith("cifra-e4-"):
                r.afirmar(f"Observado en E4 ({c['contenido']['escenario']}): {c['contenido']['valor']} {c['contenido']['unidad']}.", _ref(c))
        for e in e4:
            c = e["contenido"]
            r.afirmar(f"Contraste de {c['hipotesis_ref']}: {c['estado']}, discriminante "
                      f"{str(c.get('discriminante', False)).lower()}.", _ref(e), *c.get("base_refs", []))
            if c.get("nota"):
                r.afirmar(f"Justificación del contraste {_ref(e)}: {_plano(c['nota'])}", _ref(e))
        if e4:
            r.texto(COBERTURA_MUNDO)

    def s7():
        """[R07] Versiones vigentes antes y después del contraste de E4, con su autor."""
        if not e4:
            return
        r0 = min(vista.revision_de[_ref(e)] for e in e4)
        for eid, vs in sorted(vista.versiones.items()):
            if vs[-1]["tipo"] not in ("hipotesis", "modelo"):
                continue
            antes = [v for v in vs if vista.revision_de[_ref(v)] <= r0]
            if not antes:
                continue
            a, d = antes[-1], vs[-1]
            if a is d:
                r.afirmar(f"{eid}: sin versiones nuevas después del contraste (vigente {_ref(a)}, de {_autor(a)}).", _ref(a))
            else:
                extra = f"; disposición {d['contenido']['disposicion']}" if d["tipo"] == "hipotesis" else ""
                r.afirmar(f"{eid}: {_ref(a)} (de {_autor(a)}) pasa a {_ref(d)} (de {_autor(d)}){extra}.", _ref(a), _ref(d))

    for titulo, contenido in zip(SECCIONES, (s1, s2, s3, s4, s5, s6, s7)):
        _seccion(r, titulo, contenido)

    if comentario_ref:
        _comentario(r, vista, comentario_ref)
    texto = "\n".join(r.lineas).rstrip() + "\n"
    errores = verificar(texto, vista, n)
    if errores:
        raise ErrorDeInforme(errores)
    return texto, sorted(r.citas | ({comentario_ref} if comentario_ref else set()))


def _comentario(r, vista, ref):
    """[R04] Comentario registrado y versionado antes del informe; se cita, no se redacta aquí."""
    el = vista.por_clave.get(ref)
    if el is None or el["tipo"] != "afirmacion":
        raise ErrorDeInforme([diag("SPEC007-CITA", ref, "el comentario debe ser una afirmacion registrada antes del informe")])
    resp = el["contenido"]["respaldo"]
    confirmado = resp["estado"] in ("respalda", "respalda_parcialmente") and vista.admision(ref) == "admitido"
    r.texto(f"## {TITULO_COMENTARIO}")
    r.texto()
    propuesto = vista.versiones[el["id"]][0]
    r.texto(f"Comentario {ref}, propuesto por {_autor(propuesto)} en {_ref(propuesto)}. Confirmación humana: "
            f"{'sí, ' + resp['estado'] + ' por ' + resp.get('revisor', '') if confirmado else 'pendiente'}. "
            "Una confirmación humana no equivale a una validación computacional.")
    r.texto()
    for parrafo in [p.strip() for p in el["contenido"]["texto"].split("\n\n") if p.strip()]:
        r.texto("> " + " ".join(parrafo.split()))
    r.citas.add(ref)


def verificar(texto: str, vista, revision: int) -> list:
    """[R03, R06] Citas existentes y no posteriores a la revisión; expresiones prohibidas."""
    errores = []
    for i, linea in enumerate(texto.splitlines(), start=1):
        if linea.startswith("- "):
            m = CITA.search(linea)
            refs = [x.strip() for x in m.group(1).split(",")] if m else []
            if not refs:
                errores.append(diag("SPEC007-CITA", f"línea {i}", "afirmación sin cita id@version"))
        elif linea.startswith("> "):
            refs = REF.findall(linea)
            if not refs:
                errores.append(diag("SPEC007-CITA", f"línea {i}", "párrafo del comentario sin cita id@version"))
        else:
            continue
        for ref in refs:
            el = vista.por_clave.get(ref)
            if el is None or vista.revision_de.get(ref, revision + 1) > revision:
                errores.append(diag("SPEC007-CITA", f"línea {i}", f"cita inexistente o posterior a la revisión {revision}: {ref}"))
    bajo = texto.lower()
    for frase in PROHIBIDAS:
        if frase in bajo:
            errores.append(diag("SPEC007-FRASE", "informe", f"expresión prohibida: «{frase}»"))
    return errores


def registrar(registro, revision: int | None = None, comentario_ref: str | None = None) -> dict:
    """[R01] Registra el informe como fuente derivada, distinta de las entregas del custodio."""
    n = registro.revision if revision is None else revision
    texto, citas = generar(registro, n, comentario_ref)
    contenido = texto.encode("utf-8")
    sha = Almacen(registro.directorio).guardar(contenido)
    eid = f"{PREFIJO}r{n}" + ("-comentado" if comentario_ref else "")
    previo = registro.historial(eid)
    if previo and previo[-1]["contenido"]["artefacto"]["sha256"] == sha:
        return {"texto": texto, "sha256": sha, "fuente_ref": _ref(previo[-1]), "recibo": None}
    fuente = {"id": eid, "tipo": "fuente", "motivo": f"Informe de lo aprendido en la revisión {n}",
              "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": citas},
                            "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
              "contenido": {"clase": "documento", "titulo": f"informe-r{n}.md", "cobertura": COBERTURA,
                            "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "markdown"}}}
    recibo = registro.proponer(ACTOR, registro.cabecera["id"], registro.revision, f"informe-{sha[:16]}", [fuente])
    if recibo["resultado"] != "registrado":
        raise ErrorDeInforme(recibo["diagnosticos"])
    return {"texto": texto, "sha256": sha, "fuente_ref": recibo["elementos"][0]["ref"], "recibo": recibo}


def es_informe(el: dict) -> bool:
    return el.get("tipo") == "fuente" and el.get("id", "").startswith(PREFIJO)


def contrato_spec007(registro, lote: list, actor: dict) -> list:
    errores = []
    for el in lote:
        if not es_informe(el):
            continue
        clave = _ref(el)
        if actor != ACTOR:
            errores.append(diag("SPEC007-CANAL", clave, "solo el canal motor/informe registra informes"))
            continue
        try:
            texto = Almacen(registro.directorio).leer(el["contenido"]["artefacto"]["sha256"]).decode("utf-8")
        except Exception as exc:  # noqa: BLE001
            errores.append(diag("SPEC007-CITA", clave, f"artefacto ilegible: {exc}"))
            continue
        m = re.search(r"^Revisión: (\d+)$", texto, flags=re.M)
        if not m:
            errores.append(diag("SPEC007-CITA", clave, "el informe no declara su revisión"))
            continue
        errores += verificar(texto, registro.vista(hasta=int(m.group(1))), int(m.group(1)))
    return errores


def instalar(registro) -> None:
    """[R04] Un informe sin comentario, o con un comentario confirmado, no requiere confirmación propia;
    con un comentario sin confirmar queda pendiente. Agrega el contrato de SPEC-007."""
    nuevas = []
    for c in registro.compuertas:
        if c.nombre == "confirmacion_persona":
            original = c.evaluar

            def evaluar(el, ctx, original=original):
                if ctx.actor == ACTOR and es_informe(el):
                    for ref in el["atributos"]["procedencia"].get("derivado_de", []):
                        dep = ctx.vista.por_clave.get(ref)
                        if dep is not None and dep["tipo"] == "afirmacion":
                            resp = dep["contenido"]["respaldo"]["estado"]
                            if resp not in ("respalda", "respalda_parcialmente") or ctx.vista.admision(ref) != "admitido":
                                return "no_evaluado", f"El comentario {ref} no está confirmado por una persona"
                    return "pasa", "Informe compuesto por plantillas; no incluye comentarios sin confirmar"
                return original(el, ctx)
            c = replace(c, evaluar=evaluar)
        nuevas.append(c)
    registro.compuertas = nuevas
    registro.contratos_extra.append(contrato_spec007)


__all__ = ["ACTOR", "PROHIBIDAS", "SECCIONES", "ErrorDeInforme", "contrato_spec007", "es_informe", "generar", "instalar",
           "registrar", "verificar"]
