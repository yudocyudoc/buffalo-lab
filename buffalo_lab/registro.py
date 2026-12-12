"""Registro local y persistente del expediente (SPEC-001 v0.3.3).

Implementación mínima: un solo proceso, archivos JSON en un directorio, sin servicios.
Cada requisito citado entre corchetes ([R06]) remite a docs/specs/SPEC-001-registro-y-admision.md.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .validacion import canonico, clave_de, referencias_declaradas, validar, valores_en

# Versión con que se crean los expedientes nuevos. Un expediente creado con 0.2.0, 0.3.0 o 0.3.1 se abre sin
# reescribir su cabecera: abrir no es migrar (SPEC-008 R18).
VERSION_ESQUEMA = "0.4.0"
FORMATO_EXPORTACION = "buffalo-lab/exportacion"
VERSION_FORMATO = "0.1"
HASH_INICIAL = hashlib.sha256(b"").hexdigest()

TIPOS_SOLO_REGISTRO = {
    "justificacion", "nogood", "corrida", "cifra", "evaluacion_hipotesis", "prediccion", "resultado", "decision",
    "adjudicacion",
    # SPEC-001 0.3.3 (SPEC-009 T2/D1): el contrato de proyección es admisible; lo demás es solo registro.
    "solicitud_lectura", "lectura", "proyeccion",
}
TIPOS_T2 = {"contrato_proyeccion", "solicitud_lectura", "lectura", "proyeccion"}
# SPEC-009: canal único de solicitudes y proyecciones (C21).
MOTOR_PROYECCION = {"clase": "motor", "id": "proyeccion"}
# SPEC-008: canal único de las adjudicaciones (C16).
MOTOR_ADJUDICACION = {"clase": "motor", "id": "adjudicacion"}
CAMPOS_RESERVADOS = ("version", "registrado_en", "autor", "admision")
MOTOR_REGISTRO = {"clase": "motor", "id": "registro"}

# Campos de dependencia [6.2]: (tipo o "*", ruta).
DEPENDENCIAS = [
    ("*", "atributos/procedencia/fuente_ref"),
    ("*", "atributos/procedencia/corrida_ref"),
    ("*", "atributos/procedencia/derivado_de/*"),
    ("justificacion", "contenido/antecedentes/*"),
    ("sistema_observacion", "contenido/fenomeno_ref"),
    ("sistema_observacion", "contenido/observable/fuente_ref"),
    ("modelo", "contenido/supuesto_refs/*"),
    ("modelo", "contenido/hipotesis_refs/*"),
    ("corrida", "contenido/modelo_ref"),
    ("cifra", "contenido/variable/modelo_ref"),
    ("cifra", "contenido/observable/fuente_ref"),
    ("evaluacion_hipotesis", "contenido/base_refs/*"),
    ("resultado", "contenido/cifra_refs/*"),
    ("resultado", "contenido/fuente_refs/*"),
    # SPEC-001 0.3.2 (SPEC-008).
    ("adjudicacion", "contenido/compromiso_ref"),
    ("adjudicacion", "contenido/evaluaciones/*/base_refs/*"),
    ("adjudicacion", "contenido/origenes/*/fuente_ref"),
    # SPEC-001 0.3.3 (SPEC-009 T2/D1).
    ("solicitud_lectura", "contenido/contrato_ref"),
    ("solicitud_lectura", "contenido/proyeccion_ref"),
    ("lectura", "contenido/contrato_ref"),
    ("lectura", "contenido/solicitud_ref"),
    ("proyeccion", "contenido/contrato_ref"),
    ("proyeccion", "contenido/solicitud_refs/*"),
    ("proyeccion", "contenido/lectura_refs/*"),
]


# --------------------------------------------------------------------------
# Utilidades
# --------------------------------------------------------------------------

def encadenar(hash_anterior: str, revision: int, actor: dict, elementos: list) -> str:
    """[R16] sha256(bytes del hash anterior || forma canónica de {revision, actor, elementos})."""
    cuerpo = canonico({"revision": revision, "actor": actor, "elementos": elementos})
    return hashlib.sha256(bytes.fromhex(hash_anterior) + cuerpo).hexdigest()


def contenido_comparable(el: dict) -> bytes:
    """Contenido de un elemento sin motivo [3]: tipo, atributos y contenido."""
    return canonico({k: el.get(k) for k in ("tipo", "atributos", "contenido")})


def ahora_utc() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def diag(codigo: str, lugar: str, mensaje: str, nivel: str = "error") -> dict:
    return {"codigo": codigo, "lugar": lugar, "mensaje": mensaje, "nivel": nivel}


def es_compromiso(el: dict) -> bool:
    return el.get("tipo") == "decision" and isinstance(el.get("contenido"), dict) \
        and el["contenido"].get("clase") == "compromiso"


def es_solo_registro(el: dict) -> bool:
    """Tipos que no pasan por admisión. Excepción (SPEC-001 0.3.2): una decisión de clase compromiso
    es admisible, porque una adjudicación exige que una persona la haya confirmado (C18)."""
    return isinstance(el.get("tipo"), str) and el["tipo"] in TIPOS_SOLO_REGISTRO and not es_compromiso(el)


def es_concluyente(el: dict) -> bool:
    c = el.get("contenido", {})
    if el.get("tipo") == "evaluacion_hipotesis":
        return c.get("dimension") == "empirica" and c.get("estado") in ("compatible", "contradicho")
    if el.get("tipo") == "decision":
        return c.get("clase") in ("intervencion", "descarte")
    return False


def separar_ref(ref: str) -> tuple[str, int]:
    eid, v = ref.rsplit("@", 1)
    return eid, int(v)


# --------------------------------------------------------------------------
# Compuertas
# --------------------------------------------------------------------------

@dataclass
class Compuerta:
    """Procedimiento que verifica un elemento. `evaluar(elemento, contexto)` devuelve (resultado, detalle)."""
    nombre: str
    tipos: set
    garantia: str
    obligatoria: bool
    de_admision: bool
    evaluar: Callable


def _confirmacion_persona(el, ctx):
    if ctx.actor.get("clase") == "persona":
        return "pasa", "Confirmado por una persona"
    if ctx.serie_confirmada(el):
        return "pasa", "Una persona ya confirmó este mismo contenido"
    return "no_evaluado", "Requiere la confirmación de una persona"


def _respaldo_revisado(el, ctx):
    estado = el["contenido"]["respaldo"]["estado"]
    if estado == "no_revisado":
        return "no_evaluado", "Respaldo sin revisar"
    return "pasa", f"Respaldo revisado: {estado}"


COMPUERTAS_V01 = [
    Compuerta("confirmacion_persona",
              {"fenomeno", "ficha_sistema", "ficha_problema", "fuente", "sistema_observacion", "supuesto",
               "hipotesis", "experimento", "decision",  # decision: solo llega aquí un compromiso
               "contrato_proyeccion"},  # SPEC-001 0.3.3 (C20)
              "especificacion", True, True, _confirmacion_persona),
    Compuerta("respaldo_revisado", {"afirmacion"}, "especificacion", True, True, _respaldo_revisado),
]


# --------------------------------------------------------------------------
# Vista del expediente en una revisión
# --------------------------------------------------------------------------

@dataclass
class Vista:
    """Elementos registrados (y, durante una operación, los del lote) con la revisión de cada uno."""
    elementos: list
    revision_de: dict
    hasta: int | None = None

    def __post_init__(self):
        self.por_clave = {}
        self.versiones = {}
        for el in self.elementos:
            clave = clave_de(el)
            if self.hasta is not None and self.revision_de[clave] > self.hasta:
                continue
            self.por_clave[clave] = el
            self.versiones.setdefault(el["id"], []).append(el)
        for vs in self.versiones.values():
            vs.sort(key=lambda e: e["version"])

    def serie(self, clave: str) -> list:
        """Versiones contiguas con el mismo contenido que `clave` [R12]."""
        el = self.por_clave.get(clave)
        if el is None:
            return []
        vs = self.versiones[el["id"]]
        i = next(n for n, e in enumerate(vs) if e["version"] == el["version"])
        base = contenido_comparable(el)
        ini, fin = i, i
        while ini > 0 and contenido_comparable(vs[ini - 1]) == base:
            ini -= 1
        while fin + 1 < len(vs) and contenido_comparable(vs[fin + 1]) == base:
            fin += 1
        return vs[ini:fin + 1]

    def admision(self, clave: str) -> str | None:
        """Admisión vigente del contenido de `clave` en esta vista [R12, R20]."""
        serie = self.serie(clave)
        return serie[-1]["admision"]["estado"] if serie else None

    def cierre(self, el: dict) -> list:
        """Elementos alcanzables por campos de dependencia, sin el propio elemento [6.2]."""
        visto, pila, salida = {clave_de(el)}, [el], []
        while pila:
            actual = pila.pop()
            for tipo, ruta in DEPENDENCIAS:
                if tipo not in ("*", actual["tipo"]):
                    continue
                for _, ref in valores_en(actual, ruta.split("/")):
                    if isinstance(ref, str) and ref in self.por_clave and ref not in visto:
                        visto.add(ref)
                        dep = self.por_clave[ref]
                        salida.append(dep)
                        pila.append(dep)
        return salida

    def limitaciones(self, el: dict) -> dict:
        """[6.3, R14] Limitaciones heredadas y, si es concluyente, su condición."""
        lims = []
        cierre = self.cierre(el)
        for dep in cierre:
            ref = clave_de(dep)
            if not es_solo_registro(dep):
                estado = self.admision(ref)
                if estado in ("pendiente", "rechazado"):
                    lims.append({"limitacion": estado, "origen": ref})
            if dep["atributos"]["incertidumbre"]["forma"] == "ficticio":
                lims.append({"limitacion": "ficticio", "origen": ref})
            if dep["atributos"]["soporte"]["estado"] in ("ASSUMED", "BOUNDED"):
                lims.append({"limitacion": "supuesto", "origen": ref})
            if any(v["atributos"]["soporte"].get("retractado") for v in self.versiones[dep["id"]]):
                lims.append({"limitacion": "retractado", "origen": ref})
        salida = {"limitaciones": lims}
        if es_concluyente(el):
            if not any(d["atributos"]["soporte"]["estado"] == "EVIDENCED" for d in cierre):
                lims.append({"limitacion": "sin_evidencia", "origen": None})
            salida["condicion"] = "provisional" if lims else "sin_limitaciones_formales"
        return salida


# --------------------------------------------------------------------------
# Registro
# --------------------------------------------------------------------------

@dataclass
class _Contexto:
    actor: dict
    vista: Vista

    def serie_confirmada(self, el: dict) -> bool:
        for v in self.vista.serie(clave_de(el)):
            for ver in v["admision"].get("verificaciones", []):
                if ver["verificador"] == "confirmacion_persona" and ver["resultado"] == "pasa":
                    return True
        return False


class ErrorDeIntegridad(Exception):
    """El almacenamiento no coincide con su cadena de hashes."""


@dataclass
class Registro:
    directorio: Path
    cabecera: dict
    compuertas: list = field(default_factory=lambda: list(COMPUERTAS_V01))
    # Contratos que otras especificaciones agregan a la validación previa: f(registro, lote, actor) -> errores.
    contratos_extra: list = field(default_factory=list)
    reloj: Callable = ahora_utc
    elementos: list = field(default_factory=list)
    revision_de: dict = field(default_factory=dict)
    lotes: list = field(default_factory=list)
    bitacora_entrada: list = field(default_factory=list)
    idempotencia: dict = field(default_factory=dict)

    # ---------------- creación y apertura ----------------

    @classmethod
    def crear(cls, directorio, expediente_id, titulo, madurez, descripcion=None, **kw) -> "Registro":
        """[4.0] Crea el expediente vacío en la revisión 0."""
        directorio = Path(directorio)
        directorio.mkdir(parents=True, exist_ok=False)
        reloj = kw.get("reloj", ahora_utc)
        cabecera = {"version_esquema": VERSION_ESQUEMA, "id": expediente_id, "titulo": titulo,
                    "creado_en": reloj(), "madurez": madurez}
        if descripcion:
            cabecera["descripcion"] = descripcion
        doc = dict(cabecera, elementos=[])
        errores = validar(doc)
        if errores:
            raise ValueError(f"Cabecera inválida: {errores}")
        (directorio / "cabecera.json").write_text(json.dumps(cabecera, ensure_ascii=False, indent=2), encoding="utf-8")
        (directorio / "operaciones.jsonl").touch()
        return cls(directorio=directorio, cabecera=cabecera, **kw)

    @classmethod
    def abrir(cls, directorio, **kw) -> "Registro":
        directorio = Path(directorio)
        cabecera = json.loads((directorio / "cabecera.json").read_text(encoding="utf-8"))
        reg = cls(directorio=directorio, cabecera=cabecera, **kw)
        hash_actual = HASH_INICIAL
        for linea in (directorio / "operaciones.jsonl").read_text(encoding="utf-8").splitlines():
            op = json.loads(linea)
            if op["tipo"] == "lote":
                esperado = encadenar(hash_actual, op["revision"], op["actor"], op["cuerpos"])
                if esperado != op["hash_estado"] or op["revision"] != len(reg.lotes) + 1:
                    raise ErrorDeIntegridad(f"La cadena no coincide en la revisión {op['revision']}")
                hash_actual = esperado
                reg._aplicar_lote(op)
            elif op["tipo"] == "bitacora":
                reg.bitacora_entrada.append(op)
            if op.get("clave_idempotencia"):
                reg.idempotencia[op["clave_idempotencia"]] = (op["huella"], op["recibo"])
        return reg

    # ---------------- estado ----------------

    @property
    def revision(self) -> int:
        return len(self.lotes)

    @property
    def hash_estado(self) -> str:
        return self.lotes[-1]["hash_estado"] if self.lotes else HASH_INICIAL

    def vista(self, hasta: int | None = None, extra: list | None = None) -> Vista:
        elementos = list(self.elementos)
        revision_de = dict(self.revision_de)
        for el in extra or []:
            elementos.append(el)
            revision_de[clave_de(el)] = self.revision + 1
        return Vista(elementos, revision_de, hasta)

    def documento(self, extra: list | None = None) -> dict:
        """Copia independiente del expediente; modificarla no afecta al registro."""
        return copy.deepcopy(dict(self.cabecera, elementos=list(self.elementos) + list(extra or [])))

    # ---------------- persistencia ----------------

    def _escribir(self, op: dict) -> None:
        with open(self.directorio / "operaciones.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(op, ensure_ascii=False, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def _aplicar_lote(self, op: dict) -> None:
        for el in op["cuerpos"]:
            self.elementos.append(el)
            self.revision_de[clave_de(el)] = op["revision"]
        self.lotes.append({k: op[k] for k in ("revision", "actor", "clave_idempotencia", "elementos", "hash_estado", "recibo")})

    def _registrar(self, actor, clave, huella, cuerpos, recibo) -> dict:
        """[R03, R16] Registro atómico: una línea por lote, escrita de una vez."""
        revision = self.revision + 1
        hash_estado = encadenar(self.hash_estado, revision, actor, cuerpos)
        recibo.update(resultado="registrado", revision=revision, hash_estado=hash_estado)
        op = {"tipo": "lote", "revision": revision, "actor": actor, "clave_idempotencia": clave, "huella": huella,
              "elementos": [clave_de(e) for e in cuerpos], "cuerpos": cuerpos, "hash_estado": hash_estado,
              "recibo": recibo}
        self._escribir(op)
        self._aplicar_lote(op)
        self.idempotencia[clave] = (huella, recibo)
        return recibo

    def _rechazar(self, actor, clave, huella, propuesta, diagnosticos) -> dict:
        """[R06, R07] Rechazo en la entrada: a la bitácora, el expediente no cambia."""
        recibo = {"resultado": "rechazado_en_entrada", "revision": self.revision, "elementos": [],
                  "diagnosticos": diagnosticos, "hash_estado": self.hash_estado}
        op = {"tipo": "bitacora", "actor": actor, "clave_idempotencia": clave, "huella": huella,
              "propuesta": propuesta, "recibo": recibo}
        self._escribir(op)
        self.bitacora_entrada.append(op)
        if clave is not None:
            self.idempotencia[clave] = (huella, recibo)
        return recibo

    def _previo(self, clave, huella, revision_base):
        """[R15, R17, R18] Idempotencia antes que concurrencia."""
        if clave in self.idempotencia:
            huella_original, recibo = self.idempotencia[clave]
            if huella_original == huella:
                return copy.deepcopy(recibo)
            return "idempotencia"
        if revision_base != self.revision:
            return {"resultado": "conflicto", "revision": self.revision, "elementos": [],
                    "diagnosticos": [diag("CONFLICTO", "", f"revision_base {revision_base}, revisión actual {self.revision}")],
                    "hash_estado": self.hash_estado}
        return None

    # ---------------- admisión ----------------

    def _admitir(self, el: dict, actor: dict, vista: Vista) -> dict:
        """[R09, R10, R11] Devuelve la admisión del elemento."""
        if es_solo_registro(el):
            return {"estado": "solo_registro"}
        verificaciones = []
        rechazados = [r for _, r in valores_en(el, ["atributos", "procedencia", "derivado_de", "*"])
                      if vista.admision(r) == "rechazado"]
        verificaciones.append({"garantia": "integridad", "verificador": "dependencias",
                               "resultado": "falla" if rechazados else "pasa",
                               "detalle": f"Depende de elementos rechazados: {', '.join(rechazados)}" if rechazados
                               else "Ninguna dependencia rechazada"})
        if rechazados:
            return {"estado": "rechazado", "verificaciones": verificaciones,
                    "motivo": "Depende de elementos rechazados"}
        ctx = _Contexto(actor, vista)
        de_admision, fallas = [], []
        for c in self.compuertas:
            if el["tipo"] not in c.tipos:
                continue
            try:
                resultado, detalle = c.evaluar(el, ctx)
            except Exception as exc:  # noqa: BLE001 - una compuerta que falla deja el elemento pendiente
                resultado, detalle = "no_evaluado", f"La compuerta no pudo ejecutarse: {exc}"
            verificaciones.append({"garantia": c.garantia, "verificador": c.nombre, "resultado": resultado,
                                   "detalle": detalle})
            if c.obligatoria and resultado == "falla":
                fallas.append(f"{c.nombre}: {detalle}")
            if c.obligatoria and c.de_admision:
                de_admision.append(resultado)
        if fallas:
            return {"estado": "rechazado", "verificaciones": verificaciones, "motivo": "; ".join(fallas)}
        if de_admision and all(r == "pasa" for r in de_admision):
            return {"estado": "admitido", "verificaciones": verificaciones}
        return {"estado": "pendiente", "verificaciones": verificaciones}

    # ---------------- contratos de entrada ----------------

    def _contratos_entrada(self, lote: list, actor: dict) -> tuple[list, list]:
        """[R08, R14] Contratos que no dependen de la admisión. Devuelve (errores, avisos)."""
        errores, avisos = [], []
        vista = self.vista(extra=lote)
        resultados_por_exp = {separar_ref(e["contenido"]["experimento_ref"])[0]
                              for e in vista.por_clave.values() if e["tipo"] == "resultado"}
        for el in lote:
            clave, c = clave_de(el), el["contenido"]
            if el["tipo"] == "prediccion" and separar_ref(c["experimento_ref"])[0] in resultados_por_exp:
                errores.append(diag("C6", clave, "ya existe un resultado de ese experimento"))
            if actor.get("clase") != "persona":
                if el["tipo"] == "afirmacion" and c["respaldo"]["estado"] != "no_revisado":
                    errores.append(diag("C8", clave, "el respaldo solo lo registra una persona"))
                if el["tipo"] == "experimento" and c.get("revision_etica", {}).get("estado") == "aprobada":
                    errores.append(diag("C8", clave, "la aprobación ética solo la registra una persona"))
            soporte = el["atributos"]["soporte"]
            if soporte.get("retractado"):
                destino = soporte["retractado_por"]
                previas = [e for e in vista.versiones[el["id"]] if e["version"] < el["version"]]
                if destino == clave or separar_ref(destino)[0] == el["id"]:
                    errores.append(diag("C9", clave, "una retractación no puede apuntar al propio elemento ni a otra versión suya"))
                elif not previas:
                    errores.append(diag("C9", clave, "solo se retracta un contenido registrado antes"))
                elif vista.revision_de[destino] <= vista.revision_de[clave_de(previas[-1])]:
                    errores.append(diag("C9", clave, f"{destino} no se registró después del elemento retractado"))
            if (self.cabecera["madurez"]["afecta_personas"] and el["tipo"] == "experimento"
                    and c["ambito"] == "campo" and c.get("revision_etica", {}).get("nivel") == "no_requerida"):
                errores.append(diag("C10", clave, "la investigación afecta a personas"))
            if (el["tipo"] == "decision" and c["clase"] in ("intervencion", "descarte", "compromiso")
                    and el["atributos"]["procedencia"]["tipo"] != "derivado"):
                errores.append(diag("SPEC001-FUNDAMENTO", clave, f"una decisión de {c['clase']} debe declarar derivado_de"))
            # C16 (SPEC-001 0.3.2): solo motor/adjudicacion registra adjudicaciones.
            if el["tipo"] == "adjudicacion" and actor != MOTOR_ADJUDICACION:
                errores.append(diag("SPEC008-CANAL", clave, "una adjudicación solo la registra motor/adjudicacion"))
            for ruta, ref, _ in referencias_declaradas(el):
                destino = vista.por_clave.get(ref)
                if destino is None:
                    continue
                posteriores = [v for v in vista.versiones[destino["id"]] if v["version"] > destino["version"]]
                if any(contenido_comparable(v) != contenido_comparable(destino) for v in posteriores):
                    avisos.append(diag("C11", f"{clave}{ruta}", f"{ref} tiene una versión posterior con otro contenido", "aviso"))
        # C20–C24 (SPEC-001 0.3.3, SPEC-009 T2/D1). Import diferido: proyeccion importa este módulo.
        if any(e["tipo"] in TIPOS_T2 for e in lote):
            from .registro_proyeccion import contratos_entrada
            errores.extend(contratos_entrada(self, vista, lote, actor))
        # C17 (SPEC-001 0.3.2): un lote con una adjudicación no versiona elementos existentes de otros tipos.
        if any(e["tipo"] == "adjudicacion" for e in lote):
            for el in lote:
                if el["tipo"] != "adjudicacion" and el["version"] > 1:
                    errores.append(diag("SPEC008-HISTORIA", clave_de(el),
                                        "un lote con una adjudicación no puede versionar elementos existentes"))
        return errores, avisos

    def _orden_lote(self, lote: list):
        """[R06 etapa 6] Orden topológico del lote por campos de dependencia; None si hay un ciclo."""
        claves = {clave_de(e): e for e in lote}
        deps = {}
        for clave, el in claves.items():
            deps[clave] = set()
            for tipo, ruta in DEPENDENCIAS:
                if tipo in ("*", el["tipo"]):
                    deps[clave] |= {r for _, r in valores_en(el, ruta.split("/")) if r in claves and r != clave}
        orden, hechos = [], set()
        while len(orden) < len(claves):
            listos = [k for k in claves if k not in hechos and deps[k] <= hechos]
            if not listos:
                return None, sorted(k for k in claves if k not in hechos)
            for k in listos:
                hechos.add(k)
                orden.append(claves[k])
        return orden, []

    @staticmethod
    def _compromiso_confirmado(el: dict, vista: Vista) -> list:
        """C18 (SPEC-001 0.3.2): la adjudicación cita un compromiso con confirmación humana válida y vigente.
        No basta que su admisión no sea pendiente: un compromiso rechazado tampoco está confirmado."""
        clave, ref = clave_de(el), el["contenido"]["compromiso_ref"]
        dec = vista.por_clave.get(ref)
        if dec is None or not es_compromiso(dec):
            return []  # C3 y SPEC008-COMPROMISO ya lo reportan
        serie = vista.serie(ref)
        if serie[-1] is not vista.versiones[dec["id"]][-1]:
            return [diag("C18", clave, f"{ref} no está vigente: tiene una versión posterior con otro contenido")]
        estado = serie[-1]["admision"]["estado"]
        if estado != "admitido":
            return [diag("C18", clave, f"{ref} no está confirmado por una persona: admisión {estado}")]
        if not _Contexto({}, vista).serie_confirmada(dec):
            return [diag("C18", clave, f"{ref} está admitido sin confirmación de una persona")]
        return []

    # ---------------- operaciones ----------------

    def proponer(self, actor: dict, expediente_id: str, revision_base: int, clave_idempotencia: str, elementos) -> dict:
        """[4.1, R06] Propone un lote. El actor lo entrega el contexto de ejecución [R05]."""
        try:
            huella = hashlib.sha256(canonico({"op": "proponer", "actor": actor, "expediente_id": expediente_id,
                                               "revision_base": revision_base, "elementos": elementos})).hexdigest()
        except (TypeError, ValueError) as exc:
            return self._rechazar(actor, None, None, repr(elementos)[:2000],
                                  [diag("ESQUEMA", "elementos", f"la propuesta no es JSON válido: {exc}")])
        previo = self._previo(clave_idempotencia, huella, revision_base)
        if previo == "idempotencia":
            return self._rechazar(actor, None, huella, elementos, [diag("SPEC001-IDEMPOTENCIA", "", "clave ya usada con otro contenido")])
        if previo is not None:
            return previo
        rechazar = lambda ds: self._rechazar(actor, clave_idempotencia, huella, elementos, ds)  # noqa: E731

        if expediente_id != self.cabecera["id"]:
            return rechazar([diag("SPEC001-EXPEDIENTE", "", f"expediente {expediente_id} no es {self.cabecera['id']}")])
        if not isinstance(elementos, list) or not elementos:
            doc = dict(self.cabecera, elementos=elementos)
            return rechazar([diag("ESQUEMA", "elementos", "la propuesta debe ser una lista no vacía de elementos")]
                            + [diag(d.codigo, d.lugar, d.mensaje) for d in validar(doc)])

        # Etapa 3: forma de la propuesta [R02, R04].
        errores = []
        vista_actual = self.vista()
        for i, el in enumerate(elementos):
            if not isinstance(el, dict):
                continue
            presentes = [c for c in CAMPOS_RESERVADOS if c in el]
            if presentes:
                errores.append(diag("SPEC001-CAMPO-RESERVADO", f"elementos/{i}", f"campos que asigna el registro: {', '.join(presentes)}"))
            eid = el.get("id")
            if isinstance(eid, str) and eid in vista_actual.versiones:
                if contenido_comparable(el) == contenido_comparable(vista_actual.versiones[eid][-1]):
                    errores.append(diag("SPEC001-SIN-CAMBIO", f"elementos/{i}", f"mismo contenido que la versión vigente de {eid}"))
        if errores:
            return rechazar(errores)

        # Etapa 4: asignación de campos y admisión provisional [R02].
        ultimo = self.elementos[-1]["registrado_en"] if self.elementos else self.cabecera["creado_en"]
        instante = max(self.reloj(), ultimo)
        siguiente = {eid: vs[-1]["version"] for eid, vs in vista_actual.versiones.items()}
        lote = []
        for el in elementos:
            el = copy.deepcopy(el)
            if isinstance(el, dict):
                if isinstance(el.get("id"), str):
                    siguiente[el["id"]] = siguiente.get(el["id"], 0) + 1
                    el["version"] = siguiente[el["id"]]
                el["registrado_en"] = instante
                el["autor"] = copy.deepcopy(actor)
                el["admision"] = {"estado": "solo_registro" if es_solo_registro(el) else "pendiente"}
            lote.append(el)

        # Etapa 5: validación previa [R06].
        estructurales = validar(self.documento(lote))
        if estructurales:
            return rechazar([diag(d.codigo, d.lugar, d.mensaje) for d in estructurales])
        errores, avisos = self._contratos_entrada(lote, actor)
        for contrato in self.contratos_extra:
            for d in contrato(self, lote, actor):
                (avisos if d.get("nivel") == "aviso" else errores).append(d)
        if errores:
            return rechazar(errores + avisos)

        # Etapa 6: orden del lote.
        orden, ciclo = self._orden_lote(lote)
        if orden is None:
            return rechazar([diag("SPEC001-CICLO", ", ".join(ciclo), "ciclo de dependencias dentro del lote")])

        # Etapa 7: dependencias y compuertas, en orden [R09-R11].
        for el in orden:
            el["admision"] = self._admitir(el, actor, self.vista(extra=lote))

        # Etapa 8: contratos que dependen de la admisión [R08 C7, R14].
        vista = self.vista(extra=lote)
        for el in lote:
            clave = clave_de(el)
            if el["tipo"] == "justificacion":
                for ref in el["contenido"]["antecedentes"]:
                    if vista.admision(ref) == "rechazado":
                        errores.append(diag("C7", clave, f"antecedente rechazado: {ref}"))
            if el["tipo"] == "adjudicacion":
                errores.extend(self._compromiso_confirmado(el, vista))
            if es_concluyente(el):
                rechazados = [clave_de(d) for d in vista.cierre(el) if vista.admision(clave_de(d)) == "rechazado"]
                if rechazados:
                    errores.append(diag("SPEC001-USO", clave, f"depende de elementos rechazados: {', '.join(rechazados)}"))
        if errores:
            return rechazar(errores + avisos)

        # Etapa 9: validación final.
        finales = validar(self.documento(lote))
        if finales:
            return rechazar([diag(d.codigo, d.lugar, d.mensaje) for d in finales])

        # Etapa 10: registro atómico.
        recibo = {"elementos": [dict(ref=clave_de(el), admision=el["admision"]["estado"], **vista.limitaciones(el))
                                for el in lote],
                  "diagnosticos": avisos}
        return self._registrar(actor, clave_idempotencia, huella, lote, recibo)

    def reevaluar(self, actor: dict, expediente_id: str, revision_base: int, clave_idempotencia: str, ref: str) -> dict:
        """[4.2, R12] Vuelve a ejecutar las compuertas sobre un contenido vigente."""
        huella = hashlib.sha256(canonico({"op": "reevaluar", "actor": actor, "expediente_id": expediente_id,
                                           "revision_base": revision_base, "ref": ref})).hexdigest()
        previo = self._previo(clave_idempotencia, huella, revision_base)
        if previo == "idempotencia":
            return self._rechazar(actor, None, huella, ref, [diag("SPEC001-IDEMPOTENCIA", "", "clave ya usada con otro contenido")])
        if previo is not None:
            return previo
        vista = self.vista()
        el = vista.por_clave.get(ref) if isinstance(ref, str) else None
        if el is None or expediente_id != self.cabecera["id"]:
            return self._rechazar(actor, clave_idempotencia, huella, ref, [diag("C3", str(ref), "referencia sin resolver")])
        serie = vista.serie(ref)
        if es_solo_registro(el) or serie[-1] is not vista.versiones[el["id"]][-1]:
            return self._rechazar(actor, clave_idempotencia, huella, ref,
                                  [diag("SPEC001-REEVALUACION", ref, "solo se reevalúa el contenido vigente de un tipo admisible")])
        actual = serie[-1]
        nueva = self._admitir(actual, actor, vista)
        if nueva["estado"] == actual["admision"]["estado"]:
            recibo = {"resultado": "sin_cambio", "revision": self.revision, "elementos": [],
                      "diagnosticos": [], "hash_estado": self.hash_estado}
            self.idempotencia[clave_idempotencia] = (huella, recibo)
            self._escribir({"tipo": "sin_cambio", "actor": actor, "clave_idempotencia": clave_idempotencia,
                            "huella": huella, "propuesta": ref, "recibo": recibo})
            return recibo
        dictamen = copy.deepcopy(actual)
        dictamen["version"] = actual["version"] + 1
        dictamen["registrado_en"] = max(self.reloj(), self.elementos[-1]["registrado_en"])
        dictamen["autor"] = copy.deepcopy(actor) if actor.get("clase") == "persona" else dict(MOTOR_REGISTRO)
        dictamen["motivo"] = f"Dictamen de admisión: {actual['admision']['estado']} -> {nueva['estado']}"
        dictamen["admision"] = nueva
        finales = validar(self.documento([dictamen]))
        if finales:
            return self._rechazar(actor, clave_idempotencia, huella, ref, [diag(d.codigo, d.lugar, d.mensaje) for d in finales])
        vista_nueva = self.vista(extra=[dictamen])
        recibo = {"elementos": [dict(ref=clave_de(dictamen), admision=nueva["estado"], **vista_nueva.limitaciones(dictamen))],
                  "diagnosticos": []}
        return self._registrar(actor, clave_idempotencia, huella, [dictamen], recibo)

    # ---------------- consultas [4.3] ----------------

    def elemento(self, ref: str) -> dict | None:
        el = self.vista().por_clave.get(ref)
        return copy.deepcopy(el) if el else None

    def historial(self, eid: str) -> list:
        return copy.deepcopy(self.vista().versiones.get(eid, []))

    def vigentes(self, tipo: str | None = None, admision: str | None = None) -> list:
        vista = self.vista()
        salida = []
        for vs in vista.versiones.values():
            el = vs[-1]
            if (tipo is None or el["tipo"] == tipo) and (admision is None or vista.admision(clave_de(el)) == admision):
                salida.append(copy.deepcopy(el))
        return salida

    def admision(self, ref: str, revision: int | None = None) -> str | None:
        return self.vista(hasta=revision).admision(ref)

    def limitaciones(self, ref: str, revision: int | None = None) -> dict | None:
        vista = self.vista(hasta=revision)
        el = vista.por_clave.get(ref)
        return vista.limitaciones(el) if el else None

    def bitacora(self) -> list:
        return copy.deepcopy(self.bitacora_entrada)

    # ---------------- exportación [4.4] ----------------

    def exportar(self) -> dict:
        """Contenedor de exportación [4.4]; es una copia independiente del registro."""
        return copy.deepcopy({
            "formato": FORMATO_EXPORTACION,
            "version_formato": VERSION_FORMATO,
            "expediente": self.documento(),
            "lotes": [{k: lote[k] for k in ("revision", "actor", "clave_idempotencia", "elementos", "hash_estado")}
                      for lote in self.lotes],
        })


def verificar_contenedor(contenedor: dict) -> list:
    """[R16, R19] Reconstrucción histórica: valida el expediente, comprueba que cada elemento
    pertenece exactamente a un lote, en el mismo orden, y recalcula la cadena."""
    if not isinstance(contenedor, dict) or contenedor.get("formato") != FORMATO_EXPORTACION:
        return [diag("CADENA", "", "no es un contenedor de exportación")]
    errores = [diag(d.codigo, d.lugar, d.mensaje) for d in validar(contenedor.get("expediente"))]
    if errores:
        return errores
    lotes = contenedor.get("lotes")
    if not isinstance(lotes, list):
        return [diag("CADENA", "lotes", "falta la lista de lotes")]
    claves_expediente = [clave_de(e) for e in contenedor["expediente"]["elementos"]]
    claves_lotes = [k for lote in lotes for k in lote.get("elementos", [])]
    repetidas = sorted({k for k in claves_lotes if claves_lotes.count(k) > 1})
    if repetidas:
        errores.append(diag("CADENA", "lotes", f"elementos en más de un lote: {', '.join(repetidas)}"))
    fuera = sorted(set(claves_expediente) - set(claves_lotes))
    if fuera:
        errores.append(diag("CADENA", "expediente", f"elementos fuera de la cadena: {', '.join(fuera)}"))
    ausentes = sorted(set(claves_lotes) - set(claves_expediente))
    if ausentes:
        errores.append(diag("CADENA", "lotes", f"los lotes citan elementos ausentes: {', '.join(ausentes)}"))
    if not errores and claves_lotes != claves_expediente:
        errores.append(diag("CADENA", "expediente", "el orden de los elementos no coincide con el de los lotes"))
    if [lote.get("revision") for lote in lotes] != list(range(1, len(lotes) + 1)):
        errores.append(diag("CADENA", "lotes", "las revisiones no son consecutivas desde 1"))
    if errores:
        return errores
    por_clave = {clave_de(e): e for e in contenedor["expediente"]["elementos"]}
    hash_actual = HASH_INICIAL
    for lote in lotes:
        cuerpos = [por_clave[k] for k in lote["elementos"]]
        hash_actual = encadenar(hash_actual, lote["revision"], lote["actor"], cuerpos)
        if hash_actual != lote["hash_estado"]:
            errores.append(diag("CADENA", f"revision {lote['revision']}", "el hash no coincide"))
    return errores
