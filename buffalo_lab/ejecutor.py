"""Ejecutor local de corridas (SPEC-003 v0.2).

Corre modelos Vensim con PySD, guarda resultados reproducibles y registra corridas y cifras
simuladas por el canal del motor. Cada requisito citado entre corchetes remite a
docs/specs/SPEC-003-corridas-y-cifras.md.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import math
import shutil
import tempfile
import warnings
from pathlib import Path

from .conformidad import bateria
from .registro import canonico, diag, separar_ref

ACTOR = {"clase": "motor", "id": "pysd"}
METRICAS = ("entregados_total", "pendientes_final", "pendientes_maximo")
CONTROLES_DE_TIEMPO = {"INITIAL TIME", "FINAL TIME", "TIME STEP", "SAVEPER"}
CONFIGURACION = {"inicio": 0, "fin": 60, "dt": 1, "unidad_tiempo": "minuto", "metodo": "euler"}
MINUTOS = 60
PERIODO_JORNADA = {"inicio": 0, "fin": 59, "unidad_tiempo": "minuto"}


class ErrorDeEjecucion(Exception):
    def __init__(self, diagnosticos):
        super().__init__("; ".join(f"{d['codigo']}: {d['mensaje']}" for d in diagnosticos))
        self.diagnosticos = diagnosticos


def _error(codigo, lugar, mensaje):
    raise ErrorDeEjecucion([diag(codigo, lugar, mensaje)])


# --------------------------------------------------------------------------
# Artefactos [R03, R04]
# --------------------------------------------------------------------------

class Almacen:
    """Archivos identificados por su sha256 dentro del directorio del expediente."""

    def __init__(self, directorio: Path):
        self.directorio = Path(directorio) / "artefactos"
        self.directorio.mkdir(parents=True, exist_ok=True)

    def guardar(self, contenido: bytes) -> str:
        sha = hashlib.sha256(contenido).hexdigest()
        ruta = self.directorio / sha
        if not ruta.exists():
            ruta.write_bytes(contenido)
        return sha

    def leer(self, sha: str) -> bytes:
        """[R10] Devuelve el contenido solo si coincide con su hash."""
        ruta = self.directorio / sha
        if not ruta.exists():
            _error("SPEC003-ARTEFACTO", sha, "el artefacto no está en el almacén")
        contenido = ruta.read_bytes()
        if hashlib.sha256(contenido).hexdigest() != sha:
            _error("SPEC003-ARTEFACTO", sha, "el contenido del artefacto no coincide con su hash")
        return contenido


def resultados_de(registro, corrida: dict) -> dict:
    sha = corrida["contenido"]["resultados"]["sha256"]
    return json.loads(Almacen(registro.directorio).leer(sha))


def manifiesto(modelo: dict) -> dict:
    return {v["id"]: v for v in modelo["contenido"]["variables"]}


def variables_delta(modelo: dict, vista) -> dict:
    """[R08] Variables de delta declaradas: las que `representa`n un fenómeno cuyo nombre es una
    métrica. Devuelve {métrica: nombre de la variable}. La compuerta de modelos (SPEC-002 R01)
    usa este mismo criterio para decidir si un modelo es pareado."""
    deltas = {}
    for v in modelo["contenido"]["variables"]:
        for corr in v.get("correspondencias", []):
            fen = vista.por_clave.get(corr["fenomeno_ref"])
            if (corr["relacion"] == "representa" and fen and fen["tipo"] == "fenomeno"
                    and fen["contenido"]["nombre"] in METRICAS):
                deltas[fen["contenido"]["nombre"]] = v["nombre"]
    return deltas


# --------------------------------------------------------------------------
# Contrato de SPEC-003 dentro del registro [R06, R09]
# --------------------------------------------------------------------------

def contrato_spec003(registro, lote: list, actor: dict) -> list:
    """Se instala en `Registro.contratos_extra`. Aplica a cualquier canal."""
    errores = []
    vista = registro.vista(extra=lote)
    for el in lote:
        clave = f"{el['id']}@{el['version']}"
        simulada = el["tipo"] == "cifra" and el["atributos"]["procedencia"]["tipo"] == "simulado"
        if (el["tipo"] == "corrida" or simulada) and actor != ACTOR:
            errores.append(diag("SPEC003-CANAL", clave, "solo el ejecutor registra corridas y cifras simuladas"))
            continue
        if simulada:
            errores.extend(_c5(registro, vista, el, clave))
    return errores


def _c5(registro, vista, cifra, clave) -> list:
    c = cifra["contenido"]
    corrida = vista.por_clave.get(cifra["atributos"]["procedencia"]["corrida_ref"])
    modelo = vista.por_clave.get(c["variable"]["modelo_ref"])
    if corrida is None or modelo is None:
        return [diag("C5", clave, "no se encuentran la corrida o el modelo")]
    try:
        resultados = resultados_de(registro, corrida)
    except ErrorDeEjecucion as exc:
        return [diag("C5", clave, f"resultados ilegibles: {exc}")]
    variable = manifiesto(modelo).get(c["variable"]["variable_id"])
    errores = []
    if variable is None or variable["nombre"] not in resultados["salidas"]:
        return [diag("C5", clave, "la variable no está en los resultados de la corrida")]
    serie = resultados["salidas"][variable["nombre"]]
    if c.get("estadistico") != "final" or len(serie) != MINUTOS + 1:
        errores.append(diag("C5", clave, "el estadístico debe ser 'final' sobre una variable de estado"))
    elif "valor" not in c:
        errores.append(diag("C5", clave, "una cifra simulada debe tener valor"))
    elif c["valor"] != serie[-1]:
        errores.append(diag("C5", clave, f"valor {c['valor']}, la corrida da {serie[-1]}"))
    if c["escenario"] != corrida["contenido"]["escenario"]:
        errores.append(diag("C5", clave, "escenario distinto del de la corrida"))
    if c["unidad"] != variable.get("unidad"):
        errores.append(diag("C5", clave, "unidad distinta de la del manifiesto"))
    if c["periodo"] != PERIODO_JORNADA:
        errores.append(diag("C5", clave, "periodo distinto de la jornada (minutos 0 a 59)"))
    return errores


# --------------------------------------------------------------------------
# Ejecutor
# --------------------------------------------------------------------------

class Ejecutor:
    def __init__(self, registro, certificado: dict | None = None):
        self.registro = registro
        self.almacen = Almacen(registro.directorio)
        # [R01] La batería se ejecuta al iniciar; un certificado no aprobado impide correr.
        self.certificado = certificado if certificado is not None else bateria.ejecutar()

    # ---------------- traducción [R10] ----------------

    def _traducir(self, modelo: dict, tmp: Path):
        contenido = self.almacen.leer(modelo["contenido"]["artefacto"]["sha256"])
        ruta = tmp / "modelo.mdl"
        ruta.write_bytes(contenido)
        import pysd
        try:
            return pysd.read_vensim(str(ruta))
        except Exception as exc:  # noqa: BLE001
            _error("SPEC003-ARTEFACTO", "modelo", f"PySD no pudo traducir el archivo: {exc}")

    # ---------------- comprobaciones ----------------

    def _origen(self, nombre: str, p: dict) -> None:
        """[R05] El valor de cada parámetro corresponde a su origen."""
        vista = self.registro.vista()
        origen = vista.por_clave.get(p.get("origen")) if isinstance(p.get("origen"), str) else None
        if origen is None or origen["tipo"] not in ("supuesto", "fuente"):
            _error("SPEC003-ORIGEN", nombre, "el parámetro no cita un supuesto o una fuente del expediente")
        if origen["tipo"] == "supuesto":
            valor = p.get("valor")
            if not isinstance(valor, (int, float)) or isinstance(valor, bool) or not math.isfinite(valor):
                _error("SPEC003-ORIGEN", nombre, "un supuesto solo da valores numéricos finitos")
            c, inc = origen["contenido"], origen["atributos"]["incertidumbre"]
            if "valor" in c:
                if valor != c["valor"]:
                    _error("SPEC003-ORIGEN", nombre, f"el supuesto fija {c['valor']}, no {valor}")
            elif inc["forma"] == "intervalo":
                if not inc["minimo"] <= valor <= inc["maximo"]:
                    _error("SPEC003-ORIGEN", nombre, f"{valor} está fuera de [{inc['minimo']}, {inc['maximo']}]")
            else:
                _error("SPEC003-ORIGEN", nombre, "el supuesto no fija valor ni intervalo")
            return
        serie = p.get("serie")
        if not isinstance(serie, list) or len(serie) != MINUTOS:
            _error("SPEC003-ORIGEN", nombre, "una fuente da una serie de 60 valores")
        artefacto = origen["contenido"].get("artefacto")
        if not artefacto:
            _error("SPEC003-ORIGEN", nombre, "la fuente no tiene artefacto")
        filas = list(csv.DictReader(io.StringIO(self.almacen.leer(artefacto["sha256"]).decode("utf-8"))))
        observable, jornada = p.get("observable_id"), p.get("jornada")
        datos = sorted((int(f["minuto"]), float(f[observable])) for f in filas
                       if observable in f and str(f.get("jornada")) == str(jornada))
        if [v for _, v in datos] != [float(v) for v in serie]:
            _error("SPEC003-ORIGEN", nombre, f"la serie no coincide con {observable} de la jornada {jornada} en la fuente")

    def _comprobar(self, modelo_py, modelo: dict, parametros: dict) -> None:
        cfg = (modelo_py.components.initial_time(), modelo_py.components.final_time(),
               modelo_py.components.time_step(), modelo_py.components.saveper())
        if cfg != (0, 60, 1, 1):
            _error("SPEC003-CONFIGURACION", "modelo", f"inicio, fin, paso y guardado son {cfg}; se exige (0, 60, 1, 1)")
        doc = modelo_py.doc
        reales = set(doc["Real Name"].dropna())
        faltan = [v["nombre"] for v in modelo["contenido"]["variables"] if v["nombre"] not in reales]
        if faltan:
            _error("SPEC003-MANIFIESTO", "modelo", f"variables del manifiesto ausentes del archivo: {', '.join(faltan)}")
        constantes = set(doc.loc[doc["Type"] == "Constant", "Real Name"]) - CONTROLES_DE_TIEMPO
        ajenos = sorted(set(parametros) - constantes)
        if ajenos:
            _error("SPEC003-PARAMETRO", ", ".join(ajenos), "no son constantes del modelo")
        sin_valor = sorted(constantes - set(parametros))
        if sin_valor:
            _error("SPEC003-ORIGEN", ", ".join(sin_valor), "constantes del modelo sin valor explícito")
        for nombre, p in parametros.items():
            self._origen(nombre, p)

    @staticmethod
    def _params_pysd(parametros: dict):
        import pandas as pd
        salida = {}
        for nombre, p in parametros.items():
            if "serie" in p:
                salida[nombre] = pd.Series(list(p["serie"]) + [0], index=range(MINUTOS + 1), dtype=float)
            else:
                salida[nombre] = p["valor"]
        return salida

    @staticmethod
    def _correr(modelo_py, params):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            return modelo_py.run(params=params, return_timestamps=list(range(MINUTOS + 1)))

    def _pareado(self, modelo_py, modelo: dict, parametros: dict, neutros: dict) -> None:
        """[R08] Variables de delta con su métrica y corrida de neutralidad."""
        deltas = variables_delta(modelo, self.registro.vista())
        faltan = [m for m in METRICAS if m not in deltas]
        if faltan:
            _error("SPEC003-PAREADO", "modelo", f"faltan variables de delta para: {', '.join(faltan)}")
        if not neutros or set(neutros) - set(parametros):
            _error("SPEC003-PAREADO", "modelo", "los parámetros de intervención neutros deben ser parámetros de la corrida")
        neutral = dict(parametros)
        neutral.update({k: {"valor": v, "origen": parametros[k]["origen"]} for k, v in neutros.items()})
        salida = self._correr(modelo_py, self._params_pysd(neutral))
        for metrica, variable in deltas.items():
            if any(abs(x) > 1e-12 for x in salida[variable]):
                _error("SPEC003-PAREADO", variable, "con la intervención neutra el delta no es 0: los brazos no comparten la entrada")

    # ---------------- operación principal ----------------

    def correr(self, modelo_ref: str, corrida_id: str, escenario: str, parametros: dict,
               neutros: dict | None = None, cifras: list | None = None, clave: str | None = None) -> dict:
        """Ejecuta un modelo y registra la corrida y las cifras pedidas.

        `parametros`: {nombre de constante: {"valor": x, "origen": ref} o
        {"serie": [60 valores], "origen": ref de fuente, "observable_id": ..., "jornada": ...}}.
        `neutros`: valores neutros de los parámetros de intervención; si se dan, el modelo se trata
        como pareado [R08]. `cifras`: [{"id": ..., "variable_id": ...}] con estadístico `final`.
        """
        if self.certificado.get("resultado") != "pasa":
            _error("SPEC003-MOTOR", "", f"batería de conformidad {self.certificado.get('resultado')}: "
                   + "; ".join(self.certificado.get("fallas", [])[:3]))
        modelo = self.registro.elemento(modelo_ref)
        if modelo is None or modelo["tipo"] != "modelo":
            _error("C3", modelo_ref, "no es un modelo del expediente")
        tmp = Path(tempfile.mkdtemp(prefix="corrida-"))
        try:
            modelo_py = self._traducir(modelo, tmp)
            self._comprobar(modelo_py, modelo, parametros)
            if neutros is not None:
                self._pareado(modelo_py, modelo, parametros, neutros)
            params = self._params_pysd(parametros)
            salida, repetida = self._correr(modelo_py, params), self._correr(modelo_py, params)
            if not salida.equals(repetida):
                _error("SPEC003-DETERMINISMO", modelo_ref, "dos ejecuciones iguales dieron resultados distintos")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

        # [R04, R11] Flujos: 60 intervalos; demás variables: 61 estados.
        salidas = {}
        for v in modelo["contenido"]["variables"]:
            valores = [float(x) for x in salida[v["nombre"]]]
            salidas[v["nombre"]] = valores[:MINUTOS] if v["tipo"] == "flujo" else valores
        resultados = {
            "modelo_sha256": modelo["contenido"]["artefacto"]["sha256"],
            "motor": {"nombre": "pysd", "version": self.certificado["pysd_version"]},
            "conformidad": {k: self.certificado[k] for k in ("bateria_sha256", "pysd_version", "resultado")},
            "configuracion": CONFIGURACION,
            "escenario": escenario,
            "tiempo": {"intervalos": MINUTOS, "estados": MINUTOS + 1,
                       "nota": "el estado en t=60 es el cierre del minuto 59; no hay servicio en t=60"},
            "parametros": {n: {k: p[k] for k in p} for n, p in sorted(parametros.items())},
            "salidas": salidas,
        }
        sha = self.almacen.guardar(canonico(resultados))

        version = len(self.registro.historial(corrida_id)) + 1
        corrida_ref = f"{corrida_id}@{version}"
        origenes = sorted({p["origen"] for p in parametros.values()})
        corrida = {
            "id": corrida_id, "tipo": "corrida", "motivo": f"Corrida del escenario {escenario}",
            "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [modelo_ref] + origenes},
                          "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"modelo_ref": modelo_ref, "motor": {"nombre": "pysd", "version": self.certificado["pysd_version"]},
                          "escenario": escenario, "configuracion": CONFIGURACION,
                          "resultados": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}},
        }
        elementos = [corrida]
        variables = manifiesto(modelo)
        for pedido in cifras or []:
            variable = variables.get(pedido["variable_id"])
            if variable is None:
                _error("C5", pedido["variable_id"], "la variable no está en el manifiesto")
            serie = salidas[variable["nombre"]]
            elementos.append({
                "id": pedido["id"], "tipo": "cifra", "motivo": f"Lectura de {variable['nombre']} en {corrida_ref}",
                "atributos": {"procedencia": {"tipo": "simulado", "corrida_ref": corrida_ref},
                              "incertidumbre": {"forma": "puntual", "descripcion": "valor de una corrida; sus supuestos transmiten sus limitaciones"},
                              "soporte": {"estado": "SIMULATED"}},
                "contenido": {"valor": serie[-1], "unidad": variable.get("unidad", ""),
                              "variable": {"modelo_ref": modelo_ref, "variable_id": variable["id"]},
                              "escenario": escenario, "periodo": dict(PERIODO_JORNADA), "estadistico": "final"},
            })
        clave = clave or f"corrida-{corrida_ref}-{sha[:12]}"
        recibo = self.registro.proponer(ACTOR, self.registro.cabecera["id"], self.registro.revision, clave, elementos)
        recibo["resultados_sha256"] = sha
        return recibo


def modelo_desde_archivo(registro, ruta) -> str:
    """Guarda un archivo .mdl en el almacén y devuelve su sha256 para el elemento modelo."""
    return Almacen(registro.directorio).guardar(Path(ruta).read_bytes())


__all__ = ["ACTOR", "Almacen", "Ejecutor", "ErrorDeEjecucion", "contrato_spec003", "modelo_desde_archivo",
           "resultados_de", "separar_ref"]
