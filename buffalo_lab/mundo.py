"""Interfaz con el mundo sintético externo caf-411eee5c4607 (SPEC-005 v0.2).

Importa las entregas autorizadas, genera la única solicitud de experimento y contrasta el
resultado. No ejecuta, reproduce ni inspecciona el generador del custodio. Cada requisito citado
entre corchetes remite a docs/specs/SPEC-005-mundo-externo.md.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
from dataclasses import replace

from . import analisis
from .contrato import CASE_ID, COLUMNAS, MECANISMOS, MENU, METRICAS, REFERENCIA
from .ejecutor import PERIODO_JORNADA, Almacen, ErrorDeEjecucion, manifiesto, variables_delta
from .registro import Compuerta, diag

IMPORTADOR = {"clase": "importador", "id": f"custodio-{CASE_ID}"}
MOTOR_SOLICITUD = {"clase": "motor", "id": "solicitud"}
MOTOR_CONTRASTE = {"clase": "motor", "id": "contraste"}

COBERTURA_HASH = "hash calculado al recibir; no está comprometido por E0"
COBERTURA_MUNDO = f"mundo sintético {CASE_ID}; no es evidencia de cafeterías reales"
LIMITACIONES = ["No observa la demanda potencial.", "No observa la utilización de cada recurso.",
                "Es evidencia de un mundo sintético, no de cafeterías reales."]
COLUMNAS_E4 = ("brazo", "jornada", "minuto", "pedidos_aceptados", "entregados", "pendientes_fin")
BRAZOS_E4 = ("referencia", "intervencion")
CAMPOS_E4 = ("case_id", "experiment_id", "intervencion", "prediccion_sha256", "jornada", "metrica", "referencia",
             "intervencion_resultados", "delta_observado", "unidad", "definicion_delta")
CAMPOS_SOLICITUD = ("case_id", "experiment_id", "intervencion", "metrica", "predicciones")
EXPERIMENTO_ID = "exp-01"
NO_PREVISTA = "discriminación no prevista"
ESTADISTICO = {"entregados_total": "suma", "pendientes_final": "final", "pendientes_maximo": "maximo"}
PREFIJOS_ENTREGA = ("fuente-e0-", "fuente-e1-", "fuente-e2-", "fuente-e4-", "fuente-no-disponible")


class ErrorDeEntrega(Exception):
    def __init__(self, diagnosticos):
        super().__init__("; ".join(f"{d['codigo']}: {d['mensaje']}" for d in diagnosticos))
        self.diagnosticos = diagnosticos


def _error(codigo, lugar, mensaje):
    raise ErrorDeEntrega([diag(codigo, lugar, mensaje)])


def serializar_custodio(obj) -> bytes:
    """[R08] Serialización del custodio: el sha256 del archivo es el prediccion_sha256 que calculará."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")


def _ref(el: dict) -> str:
    return f"{el['id']}@{el['version']}"


# --------------------------------------------------------------------------
# Verificación de formato y coherencia [R02, R15]
# --------------------------------------------------------------------------

def leer_csv(contenido: bytes, columnas: tuple, jornadas: set, lugar: str, con_brazo=False) -> dict:
    """[R02] Devuelve {(brazo, jornada): {columna: [60 valores]}}; con un fallo, SPEC005-ENTREGA."""
    try:
        texto = contenido.decode("utf-8")
    except UnicodeDecodeError:
        _error("SPEC005-ENTREGA", lugar, "el archivo no está en UTF-8")
    lector = csv.reader(io.StringIO(texto))
    filas = list(lector)
    if not filas or tuple(c.strip() for c in filas[0]) != columnas:
        _error("SPEC005-ENTREGA", lugar, f"columnas {filas[0] if filas else []}; se exigen exactamente {list(columnas)}")
    datos, vistos = {}, set()
    for n, fila in enumerate(filas[1:], start=2):
        if len(fila) != len(columnas):
            _error("SPEC005-ENTREGA", lugar, f"fila {n}: {len(fila)} campos")
        registro = dict(zip(columnas, (c.strip() for c in fila)))
        brazo = registro.pop("brazo", None)
        if con_brazo and brazo not in BRAZOS_E4:
            _error("SPEC005-ENTREGA", lugar, f"fila {n}: brazo '{brazo}' no es referencia ni intervencion")
        valores = {}
        for col, v in registro.items():
            if not v.isdigit():
                _error("SPEC005-ENTREGA", lugar, f"fila {n}: {col} = '{v}' no es un entero no negativo")
            valores[col] = int(v)
        if not 0 <= valores["minuto"] <= 59:
            _error("SPEC005-ENTREGA", lugar, f"fila {n}: minuto {valores['minuto']} fuera de 0 a 59")
        if jornadas is not None and valores["jornada"] not in jornadas:
            _error("SPEC005-ENTREGA", lugar, f"fila {n}: jornada {valores['jornada']} no permitida")
        clave = (brazo, valores["jornada"], valores["minuto"])
        if clave in vistos:
            _error("SPEC005-ENTREGA", lugar, f"fila {n}: registro duplicado {clave}")
        vistos.add(clave)
        serie = datos.setdefault((brazo, valores["jornada"]), {c: [None] * 60 for c in valores if c not in ("jornada", "minuto")})
        for c in serie:
            serie[c][valores["minuto"]] = valores[c]
    brazos = BRAZOS_E4 if con_brazo else (None,)
    esperadas = {(b, j) for b in brazos for j in (jornadas if jornadas is not None else {k[1] for k in datos})}
    if set(datos) != esperadas or any(None in s for serie in datos.values() for s in serie.values()):
        _error("SPEC005-ENTREGA", lugar, "faltan jornadas, brazos o minutos")
    return datos


def comprobar_coherencia(aceptados: list, entregados: list, pendientes: list, lugar: str) -> None:
    """[R15] Condición inicial, balance y disponibilidad con la semántica declarada en E0.

    Con conteos enteros no negativos (R02), el balance implica la disponibilidad; la regla se comprueba
    igual porque la especificación la nombra y da un diagnóstico más claro."""
    anterior = 0  # al inicio de cada jornada no hay pendientes
    for t in range(60):
        if entregados[t] > anterior + aceptados[t]:
            _error("SPEC005-COHERENCIA", lugar, f"minuto {t}: {entregados[t]} entregados con {anterior + aceptados[t]} disponibles")
        if pendientes[t] != anterior + aceptados[t] - entregados[t]:
            _error("SPEC005-COHERENCIA", lugar, f"minuto {t}: pendientes {pendientes[t]} ≠ {anterior} + {aceptados[t]} − {entregados[t]}")
        anterior = pendientes[t]


# --------------------------------------------------------------------------
# Importador [R01 a R06, R12, R15, R16]
# --------------------------------------------------------------------------

class Importador:
    def __init__(self, registro, compromiso: dict):
        self.registro = registro
        self.almacen = Almacen(registro.directorio)
        self.compromiso = compromiso

    # ---------------- apoyo ----------------

    def _vigente(self, eid):
        vs = self.registro.historial(eid)
        return vs[-1] if vs else None

    def _fuente(self, eid, titulo, clase, contenido: bytes, formato, observables=(), evidencia=True, extra_cobertura=""):
        sha = self.almacen.guardar(contenido)
        cobertura = COBERTURA_HASH + (f"; {COBERTURA_MUNDO}" if evidencia else "") + extra_cobertura
        el = {"id": eid, "tipo": "fuente", "motivo": f"Entrega del custodio: {titulo}",
              "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                            "soporte": {"estado": "EVIDENCED" if evidencia else "NO_APLICA"}},
              "contenido": {"clase": clase, "titulo": titulo, "cobertura": cobertura,
                            "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": formato}}}
        if observables:
            el["contenido"]["observables"] = [{"id": o, "nombre": o, "unidad": "pedidos" if o not in ("jornada", "minuto", "brazo") else ""}
                                              for o in observables]
            for o in el["contenido"]["observables"]:
                if not o["unidad"]:
                    del o["unidad"]
        return el

    def _sistemas(self, fuente_ref, observables, fenomenos: dict):
        salida = []
        for obs in observables:
            fen = fenomenos.get(obs)
            el = self.registro.elemento(fen) if fen else None
            if el is None or el["tipo"] != "fenomeno":
                _error("SPEC005-ORDEN", obs, f"falta el fenómeno registrado para el observable {obs}")
            salida.append({
                "id": f"so-{fuente_ref.split('@')[0]}-{obs}".replace("_", "-"), "tipo": "sistema_observacion",
                "motivo": "Sistema de observación de una entrega del custodio",
                "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                              "soporte": {"estado": "NO_APLICA"}},
                "contenido": {"fenomeno_ref": fen, "observable": {"fuente_ref": fuente_ref, "observable_id": obs},
                              "operador": {"forma": "formal", "expresion": "y_t = x_t",
                                           "descripcion": "Censo exacto de los eventos definidos, sin ruido instrumental"},
                              "limitaciones": list(LIMITACIONES)}})
        return salida

    def _registrar(self, elementos, etiqueta):
        recibo = self.registro.proponer(IMPORTADOR, self.registro.cabecera["id"], self.registro.revision,
                                        f"importar-{etiqueta}-{hashlib.sha256(repr(elementos).encode()).hexdigest()[:16]}",
                                        elementos)
        if recibo["resultado"] != "registrado":
            raise ErrorDeEntrega(recibo["diagnosticos"])
        return recibo

    def _rechazar(self, exc: ErrorDeEntrega, etiqueta):
        """Una entrega rechazada no registra nada; queda en la bitácora [R02]."""
        self.registro._rechazar(IMPORTADOR, None, None, {"entrega": etiqueta}, exc.diagnosticos)
        raise exc

    def _con_bitacora(self, etiqueta, funcion):
        try:
            return funcion()
        except ErrorDeEntrega as exc:
            self._rechazar(exc, etiqueta)

    # ---------------- E0 ----------------

    def importar_e0(self, contrato: bytes, compromiso: bytes) -> dict:
        def hacer():
            try:
                datos = json.loads(compromiso)
            except ValueError:
                _error("SPEC005-ENTREGA", "E0", "E0_compromiso.json no es JSON")
            if datos.get("case_id") != CASE_ID or datos != self.compromiso:
                _error("SPEC005-ENTREGA", "E0", "el compromiso no corresponde al caso")
            return self._registrar([
                self._fuente("fuente-e0-contrato", "SPEC-005-CONTRATO-PUBLICO.md", "documento", contrato, "markdown", evidencia=False),
                self._fuente("fuente-e0-compromiso", "E0_compromiso.json", "registro", compromiso, "json", evidencia=False),
            ], "e0")
        return self._con_bitacora("e0", hacer)

    # ---------------- E1 ----------------

    def _orden_e1(self):
        vista = self.registro.vista()
        faltan = [f for f in ("fuente-e0-contrato", "fuente-e0-compromiso") if not vista.versiones.get(f)]
        if faltan:
            _error("SPEC005-ORDEN", "E1", f"faltan las fuentes de E0: {', '.join(faltan)}")
        fichas = [vs[-1] for vs in vista.versiones.values() if vs[-1]["tipo"] == "ficha_problema" and vs[-1]["contenido"]["preguntas"]]
        if not fichas:
            _error("SPEC005-ORDEN", "E1", "falta una ficha_problema con al menos una pregunta")
        mecanismos = {vs[-1]["contenido"].get("mecanismo_propuesto") for vs in vista.versiones.values() if vs[-1]["tipo"] == "hipotesis"}
        if not set(MECANISMOS) <= mecanismos:
            _error("SPEC005-ORDEN", "E1", f"falta una hipótesis por mecanismo declarado ({', '.join(MECANISMOS)})")

    def importar_e1(self, contenido: bytes, fenomenos: dict) -> dict:
        """`fenomenos`: {observable: ref del fenómeno} para los sistemas de observación (los formula la persona o la función LLM)."""
        def hacer():
            self._orden_e1()
            leer_csv(contenido, COLUMNAS["E1"], set(range(1, 6)), "E1")
            fuente = self._fuente("fuente-e1-pos", "E1_pos.csv", "dataset", contenido, "csv", COLUMNAS["E1"])
            return self._registrar([fuente] + self._sistemas("fuente-e1-pos@1", ["pedidos_aceptados"], fenomenos), "e1")
        return self._con_bitacora("e1", hacer)

    # ---------------- E2 ----------------

    def _orden_e2(self):
        vista = self.registro.vista()
        e1 = self._vigente("fuente-e1-pos")
        if e1 is None:
            _error("SPEC005-ORDEN", "E2", "E1 no está importado")
        e1_ref = _ref(e1)
        hipotesis = {eid: vs[-1] for eid, vs in vista.versiones.items()
                     if vs[-1]["tipo"] == "hipotesis" and vs[-1]["contenido"].get("mecanismo_propuesto") in MECANISMOS}
        decisiones = [vs[-1] for vs in vista.versiones.values() if vs[-1]["tipo"] == "decision"]

        def es_necesidad(d):
            texto = (d["contenido"]["enunciado"] + " " + d["contenido"]["justificacion"]).lower()
            if "flujo" not in texto and "cola" not in texto:
                return False
            derivado = d["atributos"]["procedencia"].get("derivado_de", [])
            cubiertas = set()
            for ref in derivado:
                ev = vista.por_clave.get(ref)
                if (ev and ev["tipo"] == "evaluacion_hipotesis" and ev["contenido"]["dimension"] == "empirica"
                        and e1_ref in ev["contenido"].get("base_refs", [])):
                    cubiertas.add(ev["contenido"]["hipotesis_ref"].rsplit("@", 1)[0])
            return set(hipotesis) <= cubiertas

        necesidades = [d for d in decisiones if es_necesidad(d)]
        if not necesidades:
            _error("SPEC005-ORDEN", "E2", "falta la necesidad de información basada en las evaluaciones de E1")
        refs = {_ref(d) for d in necesidades}
        confirmadas = [d for d in decisiones if d["autor"].get("clase") == "persona"
                       and refs & set(d["atributos"]["procedencia"].get("derivado_de", []))]
        if not confirmadas:
            _error("SPEC005-ORDEN", "E2", "la necesidad de información no está confirmada por una persona")
        return e1

    def importar_e2(self, contenido: bytes, fenomenos: dict) -> dict:
        def hacer():
            e1 = self._orden_e2()
            datos_e2 = leer_csv(contenido, COLUMNAS["E2"], None, "E2")  # las jornadas se comparan con E1 [R15]
            datos_e1 = leer_csv(self.almacen.leer(e1["contenido"]["artefacto"]["sha256"]), COLUMNAS["E1"], set(range(1, 6)), "E1")
            if set(datos_e2) != set(datos_e1):
                _error("SPEC005-COHERENCIA", "E2", "las jornadas de E2 no son las de E1")
            for clave, serie in sorted(datos_e2.items()):
                comprobar_coherencia(datos_e1[clave]["pedidos_aceptados"], serie["entregados"], serie["pendientes_fin"],
                                     f"E2 jornada {clave[1]}")
            fuente = self._fuente("fuente-e2-flujo", "E2_flujo.csv", "dataset", contenido, "csv", COLUMNAS["E2"])
            return self._registrar([fuente] + self._sistemas("fuente-e2-flujo@1", ["entregados", "pendientes_fin"], fenomenos), "e2")
        return self._con_bitacora("e2", hacer)

    # ---------------- respuesta "no disponible" ----------------

    def importar_no_disponible(self, contenido: bytes) -> dict:
        def hacer():
            try:
                datos = json.loads(contenido)
            except ValueError:
                _error("SPEC005-ENTREGA", "no_disponible", "no es JSON")
            if (not isinstance(datos, dict) or set(datos) != {"case_id", "solicitud_ref", "estado", "motivo"}
                    or datos["case_id"] != CASE_ID or datos["estado"] != "no_disponible"):
                _error("SPEC005-ENTREGA", "no_disponible", "se exigen case_id, solicitud_ref, estado = no_disponible y motivo")
            if self.registro.elemento(str(datos["solicitud_ref"])) is None:
                _error("SPEC005-ORDEN", "no_disponible", "la solicitud de información no está registrada")
            n = sum(1 for vs in self.registro.vista().versiones if vs.startswith("fuente-no-disponible")) + 1
            return self._registrar([self._fuente(f"fuente-no-disponible-{n}", "respuesta no_disponible", "registro",
                                                 contenido, "json", evidencia=False)], "no-disponible")
        return self._con_bitacora("no-disponible", hacer)

    # ---------------- E4 ----------------

    def importar_e4(self, resultado: bytes, experimento_csv: bytes, fenomenos: dict) -> dict:
        def hacer():
            entregada = solicitud_entregada(self.registro)
            if entregada is None:
                _error("SPEC005-ORDEN", "E4", "no hay una solicitud aprobada por el investigador")
            fuente_sol, solicitud = entregada
            try:
                r = json.loads(resultado)
            except ValueError:
                _error("SPEC005-ENTREGA", "E4", "E4_resultado.json no es JSON")
            if not isinstance(r, dict) or set(CAMPOS_E4) - set(r):
                _error("SPEC005-ENTREGA", "E4", f"faltan campos: {sorted(set(CAMPOS_E4) - set(r or {}))}")
            for brazo in ("referencia", "intervencion_resultados"):
                if not isinstance(r[brazo], dict) or set(METRICAS) - set(r[brazo]):
                    _error("SPEC005-ENTREGA", "E4", f"{brazo} debe traer {', '.join(METRICAS)}")
            # [R12] coincidencia con la solicitud entregada
            for campo in ("case_id", "experiment_id", "intervencion", "metrica"):
                if r[campo] != solicitud[campo]:
                    _error("SPEC005-ENTREGA", "E4", f"{campo} = {r[campo]!r}; la solicitud dice {solicitud[campo]!r}")
            if r["prediccion_sha256"] != fuente_sol["contenido"]["artefacto"]["sha256"]:
                _error("SPEC005-ENTREGA", "E4", "prediccion_sha256 no es el hash de la solicitud entregada")
            if r["jornada"] != 6:
                _error("SPEC005-ENTREGA", "E4", f"jornada {r['jornada']}; se exige 6")
            m = r["metrica"]
            if r["delta_observado"] != r["intervencion_resultados"][m] - r["referencia"][m]:
                _error("SPEC005-ENTREGA", "E4", "delta_observado no es intervención menos referencia")
            datos = leer_csv(experimento_csv, COLUMNAS_E4, {6}, "E4", con_brazo=True)
            ref, inter = datos[("referencia", 6)], datos[("intervencion", 6)]
            if ref["pedidos_aceptados"] != inter["pedidos_aceptados"]:
                _error("SPEC005-COHERENCIA", "E4", "los brazos no tienen la misma secuencia de pedidos aceptados")
            for nombre, serie in (("referencia", ref), ("intervencion", inter)):
                comprobar_coherencia(serie["pedidos_aceptados"], serie["entregados"], serie["pendientes_fin"], f"E4 {nombre}")
            for nombre, serie, agregados in (("referencia", ref, r["referencia"]), ("intervencion", inter, r["intervencion_resultados"])):
                calculados = {"entregados_total": sum(serie["entregados"]), "pendientes_final": serie["pendientes_fin"][59],
                              "pendientes_maximo": max(serie["pendientes_fin"])}
                if any(agregados[k] != v for k, v in calculados.items()):
                    _error("SPEC005-ENTREGA", "E4", f"los agregados del brazo {nombre} no coinciden con el CSV")
            fen_metrica = next((_ref(vs[-1]) for vs in self.registro.vista().versiones.values()
                                if vs[-1]["tipo"] == "fenomeno" and vs[-1]["contenido"]["nombre"] == m), None)
            if fen_metrica is None:
                _error("SPEC005-ORDEN", "E4", f"falta el fenómeno de la métrica {m}")
            f_res = self._fuente("fuente-e4-resultado", "E4_resultado.json", "registro", resultado, "json")
            f_csv = self._fuente("fuente-e4-experimento", "E4_experimento.csv", "dataset", experimento_csv, "csv", COLUMNAS_E4)
            cifras = []
            for cid, escenario, valor in (("cifra-e4-referencia", "referencia", r["referencia"][m]),
                                          ("cifra-e4-intervencion", "intervencion", r["intervencion_resultados"][m]),
                                          ("cifra-e4-delta", f"{r['intervencion']}-menos-{REFERENCIA}", r["delta_observado"])):
                cifras.append({"id": cid, "tipo": "cifra", "motivo": f"{m} observado en E4 ({escenario})",
                               "atributos": {"procedencia": {"tipo": "importado", "fuente_ref": "fuente-e4-resultado@1"},
                                             "incertidumbre": {"forma": "puntual", "descripcion": "censo exacto del mundo sintético"},
                                             "soporte": {"estado": "EVIDENCED"}},
                               "contenido": {"valor": valor, "unidad": r["unidad"], "fenomeno_ref": fen_metrica,
                                             "escenario": escenario, "periodo": dict(PERIODO_JORNADA),
                                             "estadistico": ESTADISTICO[m]}})
            exp_ref = next(x for x in fuente_sol["atributos"]["procedencia"]["derivado_de"] if x.startswith(f"{EXPERIMENTO_ID}@"))
            resultado_el = {"id": "resultado-exp-01", "tipo": "resultado", "motivo": "Resultado del experimento (E4)",
                            "atributos": {"procedencia": {"tipo": "importado", "fuente_ref": "fuente-e4-resultado@1"},
                                          "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "EVIDENCED"}},
                            "contenido": {"experimento_ref": exp_ref,
                                          "descripcion": f"{m}: referencia {r['referencia'][m]}, intervención "
                                                         f"{r['intervencion_resultados'][m]}, delta {r['delta_observado']} ({r['definicion_delta']})",
                                          "cifra_refs": [f"{c['id']}@1" for c in cifras],
                                          "fuente_refs": ["fuente-e4-resultado@1", "fuente-e4-experimento@1"]}}
            sistemas = self._sistemas("fuente-e4-experimento@1", ["pedidos_aceptados", "entregados", "pendientes_fin"], fenomenos)
            return self._registrar([f_res, f_csv] + sistemas + cifras + [resultado_el], "e4")
        return self._con_bitacora("e4", hacer)


# --------------------------------------------------------------------------
# Solicitud [R07 a R10]
# --------------------------------------------------------------------------

def _es_solicitud(el: dict) -> bool:
    return el.get("tipo") == "fuente" and el.get("contenido", {}).get("titulo") == "solicitud.json"


def _hipotesis_de_modelo(vista, cifra: dict) -> set:
    salida = set()
    for ref in cifra["atributos"]["procedencia"].get("derivado_de", []):
        corrida = vista.por_clave.get(ref)
        if corrida and corrida["tipo"] == "corrida":
            modelo = vista.por_clave.get(corrida["contenido"]["modelo_ref"])
            salida.add(tuple(sorted(modelo["contenido"].get("hipotesis_refs", []))) if modelo else ())
    return salida


def validar_solicitud(solicitud: dict) -> list:
    """[R09]"""
    errores = []

    def err(m):
        errores.append(diag("SPEC005-SOLICITUD", "solicitud", m))

    if not isinstance(solicitud, dict) or set(solicitud) != set(CAMPOS_SOLICITUD):
        err(f"se exigen exactamente los campos {list(CAMPOS_SOLICITUD)}")
        return errores
    if solicitud["case_id"] != CASE_ID:
        err("case_id distinto del compromiso E0")
    if solicitud["intervencion"] not in MENU:
        err("intervención fuera del menú")
    if solicitud["metrica"] not in METRICAS:
        err("métrica fuera del contrato")
    preds = solicitud["predicciones"]
    if (not isinstance(preds, list) or len(preds) != 2 or len({p.get("hipotesis_id") for p in preds}) != 2
            or sorted(p.get("mecanismo") for p in preds) != sorted(MECANISMOS)):
        err("se exigen dos predicciones con hipotesis_id distintos y un mecanismo de cada clase")
        return errores
    for p in preds:
        lo, hi = p.get("min"), p.get("max")
        if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and -360 <= x <= 360 for x in (lo, hi)) or lo > hi:
            err(f"límites inválidos en {p.get('hipotesis_id')}: min {lo}, max {hi}")
    return errores


def generar_solicitud(registro, compromiso: dict) -> dict:
    """[R07, R08, R09] Genera solicitud.json desde el expediente y la registra como fuente."""
    vista = registro.vista()

    def falla(m):
        _error("SPEC005-SOLICITUD", "solicitud", m)

    vs = vista.versiones.get(EXPERIMENTO_ID)
    if not vs:
        falla("no hay experimento exp-01")
    exp = vs[-1]
    c = exp["contenido"]
    if c["ambito"] != "campo" or c["intervencion"] not in MENU:
        falla("exp-01 debe ser de campo con una intervención del menú")
    if c.get("revision_etica", {}).get("nivel") != "no_requerida" or "mundo sintético, sin personas" not in c["revision_etica"].get("nota", ""):
        falla("la revisión ética debe ser no_requerida con la nota 'mundo sintético, sin personas'")
    if any(not crit.get("nota") for crit in c["criterios"].values()):
        falla("todos los criterios de valor de información deben estar justificados")
    if str(MENU[c["intervencion"]]) not in c["criterios"]["costo"]["nota"]:
        falla(f"el costo debe tomarse del menú del contrato ({MENU[c['intervencion']]} puntos)")
    exp_ref = _ref(exp)
    preds = [v[-1] for v in vista.versiones.values() if v[-1]["tipo"] == "prediccion" and v[-1]["contenido"]["experimento_ref"] == exp_ref]
    if len(preds) != 2:
        falla(f"se esperan dos predicciones de {exp_ref}; hay {len(preds)}")
    entradas, metricas = [], set()
    for p in sorted(preds, key=lambda x: x["id"]):
        hip = vista.por_clave.get(p["contenido"]["hipotesis_ref"])
        cifra = vista.por_clave.get(p["contenido"].get("cifra_ref", ""))
        if hip is None or cifra is None:
            falla(f"{p['id']}: falta la hipótesis o la cifra de intervalo")
        inc = cifra["atributos"]["incertidumbre"]
        if inc.get("forma") != "intervalo" or "valor" in cifra["contenido"] or "variable" not in cifra["contenido"]:
            falla(f"{p['id']}: la cifra no es un intervalo sin valor central sobre una variable")
        cc = cifra["contenido"]
        modelo = vista.por_clave.get(cc["variable"]["modelo_ref"])
        nombre = manifiesto(modelo).get(cc["variable"]["variable_id"], {}).get("nombre") if modelo else None
        metrica = next((mm for mm, n in variables_delta(modelo, vista).items() if n == nombre), None) if modelo else None
        if metrica is None:
            falla(f"{p['id']}: la variable de la cifra no es el delta de una métrica")
        if cc["escenario"] != f"{c['intervencion']}-menos-{REFERENCIA}":
            falla(f"{p['id']}: la cifra es de otra intervención ({cc['escenario']})")
        if cc["periodo"] != PERIODO_JORNADA or cc["unidad"] != "pedidos":
            falla(f"{p['id']}: periodo o unidad distintos de la jornada predicha en pedidos")
        # La cifra debe ser una envolvente de SPEC-006 verificada: registrada por motor/analisis, derivada de
        # un plan y que cubre exactamente sus escenarios (SPEC-006 R06, R07).
        almacen = Almacen(registro.directorio)
        planes = [r for r in cifra["atributos"]["procedencia"].get("derivado_de", [])
                  if analisis.datos_de_plan(vista, almacen, vista.por_clave.get(r)) is not None]
        if cifra.get("autor") != analisis.ACTOR or len(planes) != 1:
            falla(f"{p['id']}: la cifra no es una envolvente de SPEC-006 (debe registrarla motor/analisis y derivar de un plan)")
        datos = analisis.datos_de_plan(vista, almacen, vista.por_clave[planes[0]])
        problemas = analisis.verificar_envolvente(registro, vista, cifra, _ref(cifra), planes[0], datos)
        if problemas:
            falla(f"{p['id']}: la envolvente no se verifica contra su plan: {problemas[0]['mensaje']}")
        hips = _hipotesis_de_modelo(vista, cifra)
        if not hips or any(p["contenido"]["hipotesis_ref"] not in h for h in hips):
            falla(f"{p['id']}: las corridas de la cifra usan un modelo que no cita {p['contenido']['hipotesis_ref']}")
        metricas.add(metrica)
        entradas.append({"hipotesis_id": p["contenido"]["hipotesis_ref"], "mecanismo": hip["contenido"].get("mecanismo_propuesto"),
                         "min": inc["minimo"], "max": inc["maximo"]})
    if len(metricas) != 1:
        falla("las dos cifras deben ser de la misma métrica")
    solicitud = {"case_id": compromiso["case_id"], "experiment_id": EXPERIMENTO_ID, "intervencion": c["intervencion"],
                 "metrica": metricas.pop(), "predicciones": sorted(entradas, key=lambda e: e["mecanismo"] or "")}
    errores = validar_solicitud(solicitud)
    if errores:
        raise ErrorDeEntrega(errores)
    a, b = solicitud["predicciones"]
    separados = a["max"] < b["min"] or b["max"] < a["min"]
    contenido = serializar_custodio(solicitud)
    sha = Almacen(registro.directorio).guardar(contenido)
    previa = next((v[-1] for v in vista.versiones.values() if _es_solicitud(v[-1]) and v[-1]["contenido"]["artefacto"]["sha256"] == sha), None)
    if previa is not None:
        return {"archivo": contenido, "sha256": sha, "fuente_ref": _ref(previa), "separados": separados, "solicitud": solicitud}
    n = sum(1 for v in vista.versiones.values() if _es_solicitud(v[-1])) + 1
    fuente = {"id": f"fuente-solicitud-{n}", "tipo": "fuente", "motivo": "Solicitud de experimento generada desde el expediente",
              "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [exp_ref] + sorted(_ref(p) for p in preds)},
                            "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
              "contenido": {"clase": "registro", "titulo": "solicitud.json",
                            "cobertura": "intervalos separados" if separados else
                            f"{NO_PREVISTA}: los intervalos se solapan; el investigador debe reconocerlo al aprobar",
                            "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}}}
    recibo = registro.proponer(MOTOR_SOLICITUD, registro.cabecera["id"], registro.revision, f"solicitud-{sha[:16]}", [fuente])
    if recibo["resultado"] != "registrado":
        raise ErrorDeEntrega(recibo["diagnosticos"])
    return {"archivo": contenido, "sha256": sha, "fuente_ref": recibo["elementos"][0]["ref"], "separados": separados,
            "solicitud": solicitud}


def solicitud_entregada(registro, vista=None):
    """(fuente, solicitud) de la primera solicitud aprobada por una persona [R10], o None.

    El presupuesto lo fija el historial: se recorren todas las versiones de todas las decisiones, no solo
    las vigentes, de modo que versionar o reclasificar una aprobación no restaura el presupuesto."""
    vista = vista or registro.vista()
    aprobaciones = []
    for vs in vista.versiones.values():
        for d in vs:
            if d["tipo"] == "decision" and d["contenido"].get("clase") == "intervencion" and d["autor"].get("clase") == "persona":
                for ref in d["atributos"]["procedencia"].get("derivado_de", []):
                    f = vista.por_clave.get(ref)
                    if f is not None and _es_solicitud(f):
                        aprobaciones.append((vista.revision_de[_ref(d)], f))
    if not aprobaciones:
        return None
    _, f = min(aprobaciones, key=lambda a: a[0])
    return f, json.loads(Almacen(registro.directorio).leer(f["contenido"]["artefacto"]["sha256"]))


# --------------------------------------------------------------------------
# Contraste de E4 [R13, R14]
# --------------------------------------------------------------------------

NOTA_CONTRADICHO = ("Una observación fuera de la envolvente contradice la predicción condicionada al mecanismo, a los "
                    "parámetros y a los perfiles de llegadas con que se calculó; no demuestra por sí sola que el mecanismo "
                    "sea falso.")


def contrastar_e4(registro) -> dict:
    """[R13] Una evaluación por hipótesis con las predicciones exactas de la solicitud aprobada."""
    vista = registro.vista()
    entregada = solicitud_entregada(registro, vista)
    if entregada is None:
        _error("SPEC005-ORDEN", "contraste", "no hay solicitud aprobada")
    fuente_sol, solicitud = entregada
    delta = vista.versiones.get("cifra-e4-delta")
    if not delta:
        _error("SPEC005-ORDEN", "contraste", "E4 no está importado")
    delta = delta[0]
    observado = delta["contenido"]["valor"]
    preds = [vista.por_clave[r] for r in fuente_sol["atributos"]["procedencia"]["derivado_de"] if vista.por_clave[r]["tipo"] == "prediccion"]
    dentro = {}
    for p in preds:
        cifra = vista.por_clave[p["contenido"]["cifra_ref"]]
        inc = cifra["atributos"]["incertidumbre"]
        dentro[_ref(p)] = (inc["minimo"] <= observado <= inc["maximo"], p, cifra)
    n_dentro = sum(1 for d, _, _ in dentro.values() if d)
    discriminante = n_dentro == 1
    elementos = []
    for pref, (esta, p, cifra) in sorted(dentro.items()):
        estado = "compatible" if esta else "contradicho"
        inc = cifra["atributos"]["incertidumbre"]
        partes = [f"Delta observado {observado:g} frente al intervalo cerrado [{inc['minimo']:g}, {inc['maximo']:g}]."]
        if n_dentro == 2:
            partes.append("El delta cae en los dos intervalos: resultado indeterminado, no es una identificación.")
        if n_dentro == 0:
            partes.append("El delta no cae en ningún intervalo: fallaron las dos predicciones; corresponde revisar supuestos y "
                          "modelos, no elegir la hipótesis menos mala.")
        if not esta:
            partes.append(NOTA_CONTRADICHO)
        partes.append("El motor no cambia la disposición de las hipótesis; eso lo decide el investigador.")
        elementos.append({"id": f"eval-e4-{p['contenido']['hipotesis_ref'].replace('@', 'v')}", "tipo": "evaluacion_hipotesis",
                          "motivo": "Contraste automático del resultado del experimento (SPEC-005 R13)",
                          "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [_ref(delta), pref, _ref(cifra)]},
                                        "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                          "contenido": {"hipotesis_ref": p["contenido"]["hipotesis_ref"], "dimension": "empirica",
                                        "estado": estado, "discriminante": discriminante,
                                        "base_refs": [_ref(delta), pref, _ref(cifra)], "nota": " ".join(partes)}})
    return registro.proponer(MOTOR_CONTRASTE, registro.cabecera["id"], registro.revision, f"contraste-e4-{registro.revision}", elementos)


# --------------------------------------------------------------------------
# Contrato y compuerta dentro del registro [R01, R10, R16]
# --------------------------------------------------------------------------

TITULOS_ENTREGA = ("SPEC-005-CONTRATO-PUBLICO.md", "E0_compromiso.json", "E1_pos.csv", "E2_flujo.csv", "E4_resultado.json",
                   "E4_experimento.csv", "respuesta no_disponible")


def _dice_ser_entrega(el: dict) -> bool:
    """[R01] Una fuente se presenta como entrega del custodio por su identificador, por el nombre de un
    archivo de entrega o por la marca de hash del importador. Mencionar el caso no basta: los documentos
    derivados del expediente, como el informe de SPEC-007, pueden nombrarlo sin ser entregas."""
    if el["tipo"] != "fuente":
        return False
    c = el["contenido"]
    return (el["id"].startswith(PREFIJOS_ENTREGA) or c.get("titulo") in TITULOS_ENTREGA
            or COBERTURA_HASH in c.get("cobertura", ""))


def contrato_spec005(registro, lote: list, actor: dict) -> list:
    errores = []
    vista = registro.vista(extra=lote)
    for el in lote:
        clave = _ref(el)
        if _dice_ser_entrega(el) and actor != IMPORTADOR:
            errores.append(diag("SPEC005-CANAL", clave, "solo el canal importador registra fuentes de las entregas"))
        if el["tipo"] == "cifra" and el["atributos"]["procedencia"].get("tipo") == "importado":
            fuente = vista.por_clave.get(el["atributos"]["procedencia"].get("fuente_ref", ""))
            if fuente is not None and _dice_ser_entrega(fuente) and actor != IMPORTADOR:
                errores.append(diag("SPEC005-CANAL", clave, "solo el canal importador registra las cifras observadas de E4"))
        if el["tipo"] == "decision" and el["contenido"].get("clase") == "intervencion":
            solicitudes = [vista.por_clave.get(r) for r in el["atributos"]["procedencia"].get("derivado_de", [])]
            solicitudes = [s for s in solicitudes if s is not None and _es_solicitud(s)]
            if not solicitudes:
                continue
            if actor.get("clase") != "persona":
                errores.append(diag("SPEC005-APROBACION", clave, "solo una persona aprueba la entrega de la solicitud"))
                continue
            sol = solicitudes[0]
            if NO_PREVISTA in sol["contenido"].get("cobertura", "") and NO_PREVISTA not in el["contenido"]["justificacion"].lower():
                errores.append(diag("SPEC005-APROBACION", clave, f"los intervalos se solapan: la decisión debe reconocer la {NO_PREVISTA}"))
            previa = solicitud_entregada(registro)
            if previa is not None and previa[0]["contenido"]["artefacto"]["sha256"] != sol["contenido"]["artefacto"]["sha256"]:
                errores.append(diag("SPEC005-PRESUPUESTO", clave, "ya se entregó otra solicitud: el experimento es único"))
    return errores


def instalar(registro) -> None:
    """Agrega la compuerta de conformidad de la entrega [R16] y el contrato de SPEC-005."""
    nuevas = []
    for c in registro.compuertas:
        if c.nombre == "confirmacion_persona":
            original = c.evaluar

            def evaluar(el, ctx, original=original):
                if ctx.actor == IMPORTADOR and el["tipo"] in ("fuente", "sistema_observacion"):
                    return "pasa", "No se requiere persona: la sustituye la conformidad de la entrega (SPEC-005 R16)"
                return original(el, ctx)
            c = replace(c, evaluar=evaluar)
        nuevas.append(c)

    def conformidad(el, ctx):
        if ctx.actor == IMPORTADOR:
            return "pasa", "Entrega recibida por el canal importador tras verificar R02, R03 y R15"
        return "pasa", "No aplica: el elemento no es una entrega del custodio"
    nuevas.append(Compuerta("conformidad_entrega", {"fuente", "sistema_observacion"}, "integridad", True, True, conformidad))
    registro.compuertas = nuevas
    registro.contratos_extra.append(contrato_spec005)


__all__ = ["IMPORTADOR", "MOTOR_CONTRASTE", "MOTOR_SOLICITUD", "ErrorDeEntrega", "Importador", "comprobar_coherencia",
           "contrastar_e4", "contrato_spec005", "generar_solicitud", "instalar", "leer_csv", "serializar_custodio",
           "solicitud_entregada", "validar_solicitud"]
