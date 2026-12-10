"""Ejecutor local de corridas (SPEC-003 v0.3).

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
TOLERANCIA = 1e-9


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


def colas(modelo: dict) -> list:
    """Roles de las colas de servicio declaradas (SPEC-002 R01)."""
    return [m["roles"] for m in modelo["contenido"].get("mecanismos_declarados", [])
            if m.get("mecanismo") == "cola_de_servicio"]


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
        # [R05, 0.3.1] En una fuente con columna `brazo`, la serie es la de un brazo declarado.
        con_brazos = bool(filas) and "brazo" in filas[0]
        if con_brazos and not isinstance(p.get("brazo"), str):
            _error("SPEC003-ORIGEN", nombre, "la fuente tiene columna brazo: la serie debe declarar su brazo")
        if not con_brazos and "brazo" in p:
            _error("SPEC003-ORIGEN", nombre, "la serie declara un brazo y la fuente no tiene columna brazo")
        datos = sorted((int(f["minuto"]), float(f[observable])) for f in filas
                       if observable in f and str(f.get("jornada")) == str(jornada)
                       and (not con_brazos or f.get("brazo") == p["brazo"]))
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

    # ---------------- contexto de plan [R12] ----------------

    def _plan(self, plan: dict, modelo_ref: str, parametros: dict) -> dict:
        """Comprueba que la corrida es la que declara el escenario citado y devuelve el artefacto del plan."""
        if not isinstance(plan, dict) or not isinstance(plan.get("ref"), str) or not isinstance(plan.get("escenario_id"), str):
            _error("SPEC003-PLAN", "plan", "el contexto de plan es {'ref': ..., 'escenario_id': ...}")
        decision = self.registro.elemento(plan["ref"])
        if decision is None or decision["tipo"] != "decision":
            _error("SPEC003-PLAN", plan["ref"], "el plan no es una decision del expediente")
        artefacto = decision["contenido"].get("artefacto")
        if not artefacto:
            _error("SPEC003-PLAN", plan["ref"], "la decision no identifica su artefacto en contenido.artefacto")
        try:
            datos = json.loads(self.almacen.leer(artefacto["sha256"]))
        except json.JSONDecodeError:
            _error("SPEC003-PLAN", plan["ref"], "el artefacto del plan no es JSON")
        escenarios = [e for e in datos.get("escenarios", []) if isinstance(e, dict) and e.get("id") == plan["escenario_id"]]
        if len(escenarios) != 1:
            _error("SPEC003-PLAN", plan["escenario_id"], "el escenario no existe en el plan, o está repetido")
        esc = escenarios[0]
        if esc.get("modelo_ref") != modelo_ref:
            _error("SPEC003-PLAN", plan["escenario_id"], f"el escenario declara el modelo {esc.get('modelo_ref')}, no {modelo_ref}")
        valores = {n: p["valor"] for n, p in parametros.items() if "serie" not in p}
        series = {n: dict({"fuente_ref": p.get("origen"), "observable_id": p.get("observable_id"), "jornada": p.get("jornada")},
                          **({"brazo": p["brazo"]} if "brazo" in p else {}))
                  for n, p in parametros.items() if "serie" in p}
        if valores != esc.get("parametros", {}) or set(valores) != set(esc.get("parametros", {})):
            _error("SPEC003-PLAN", plan["escenario_id"], "los parámetros no son los que declara el escenario")
        if series != esc.get("series", {}):
            _error("SPEC003-PLAN", plan["escenario_id"], "las series de entrada no son las que declara el escenario")
        return datos

    @staticmethod
    def _brazos(datos: dict, modelo: dict, modelo_ref: str) -> dict:
        """[R14] Brazos declarados en el plan, que deben corresponder a dos colas distintas del modelo."""
        brazos = datos.get("brazos", {}).get(modelo_ref) if isinstance(datos.get("brazos"), dict) else None
        if not isinstance(brazos, dict) or set(brazos) != {"referencia", "intervencion"}:
            _error("SPEC003-PLAN", modelo_ref, "el plan no declara los brazos referencia e intervencion del modelo pareado")
        pares = [(r.get("pendientes"), r.get("entregados")) for r in colas(modelo)]
        declarados = []
        for nombre in ("referencia", "intervencion"):
            b = brazos[nombre]
            par = (b.get("pendientes"), b.get("entregados")) if isinstance(b, dict) else None
            if par not in pares:
                _error("SPEC003-PLAN", modelo_ref, f"el brazo {nombre} no corresponde a una cola declarada del modelo")
            declarados.append(par)
        if declarados[0] == declarados[1]:
            _error("SPEC003-PLAN", modelo_ref, "los dos brazos declaran la misma cola")
        return brazos

    # ---------------- restricciones de la corrida efectiva [R13, R14] ----------------

    @staticmethod
    def _restricciones(salida, modelo: dict, parametros: dict) -> None:
        """[R13] Finitud y restricciones de cada cola en la trayectoria realmente ejecutada."""
        man = manifiesto(modelo)
        for v in modelo["contenido"]["variables"]:
            valores = [float(x) for x in salida[v["nombre"]]]
            valores = valores[:MINUTOS] if v["tipo"] == "flujo" else valores
            if not all(math.isfinite(x) for x in valores):
                _error("SPEC003-COLA", v["nombre"], "la variable toma un valor no finito")
        for r in colas(modelo):
            try:
                P = [float(x) for x in salida[man[r["pendientes"]]["nombre"]]]
                E = [float(x) for x in salida[man[r["entregados"]]["nombre"]]][:MINUTOS]
                pa = parametros[man[r["aceptados"]]["nombre"]]
            except KeyError:
                _error("SPEC003-COLA", "modelo", "los roles de una cola no resuelven a variables y parámetros de la corrida")
            A = [float(x) for x in pa["serie"]] if "serie" in pa else [float(pa["valor"])] * MINUTOS
            nombre = man[r["pendientes"]]["nombre"]
            if abs(P[0]) > TOLERANCIA:
                _error("SPEC003-COLA", nombre, f"condición inicial: pendientes en t=0 vale {P[0]}")
            for t in range(MINUTOS):
                if abs(P[t + 1] - (P[t] + A[t] - E[t])) > TOLERANCIA:
                    _error("SPEC003-COLA", nombre, f"balance en t={t}: {P[t + 1]} ≠ {P[t]} + {A[t]} − {E[t]}")
                if E[t] < -TOLERANCIA or E[t] > P[t] + A[t] + TOLERANCIA:
                    _error("SPEC003-COLA", nombre, f"disponibilidad en t={t}: entregados {E[t]} con {P[t] + A[t]} disponibles")
            if any(x < -TOLERANCIA for x in P):
                _error("SPEC003-COLA", nombre, f"no negatividad: mínimo {min(P)}")

    @staticmethod
    def _deltas(salida, neutral, modelo: dict, brazos: dict, deltas: dict) -> None:
        """[R14] Referencia declarada inalterada y deltas recalculados con la orientación declarada."""
        man = manifiesto(modelo)

        def tray(df, brazo):
            P = [float(x) for x in df[man[brazo["pendientes"]]["nombre"]]]
            E = [float(x) for x in df[man[brazo["entregados"]]["nombre"]]][:MINUTOS]
            return P, E

        ref, ref_neutral = tray(salida, brazos["referencia"]), tray(neutral, brazos["referencia"])
        for a, b in zip(ref[0] + ref[1], ref_neutral[0] + ref_neutral[1]):
            if abs(a - b) > TOLERANCIA:
                _error("SPEC003-PAREADO", "brazo de referencia",
                       "la trayectoria del brazo de referencia declarado cambia con los parámetros de intervención")
        (P_r, E_r), (P_i, E_i) = ref, tray(salida, brazos["intervencion"])
        recalculados = {"entregados_total": sum(E_i) - sum(E_r),
                        "pendientes_final": P_i[MINUTOS] - P_r[MINUTOS],
                        "pendientes_maximo": max(P_i[1:]) - max(P_r[1:])}
        for metrica, variable in deltas.items():
            declarado = float(salida[variable].iloc[-1])
            if abs(declarado - recalculados[metrica]) > TOLERANCIA:
                _error("SPEC003-DELTA", variable, f"{variable} vale {declarado} en t=60; desde los brazos, "
                       f"intervención menos referencia, {metrica} = {recalculados[metrica]}")

    def _pareado(self, modelo_py, modelo: dict, parametros: dict, neutros: dict):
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
        return salida, deltas

    # ---------------- operación principal ----------------

    def correr(self, modelo_ref: str, corrida_id: str, escenario: str, parametros: dict,
               neutros: dict | None = None, cifras: list | None = None, clave: str | None = None,
               plan: dict | None = None) -> dict:
        """Ejecuta un modelo y registra la corrida y las cifras pedidas.

        `parametros`: {nombre de constante: {"valor": x, "origen": ref} o
        {"serie": [60 valores], "origen": ref de fuente, "observable_id": ..., "jornada": ...[, "brazo": ...]}}
        (`brazo` obligatorio si la fuente tiene columna brazo, 0.3.1).
        `neutros`: valores neutros de los parámetros de intervención; si se dan, el modelo se trata
        como pareado [R08]. `cifras`: [{"id": ..., "variable_id": ...}] con estadístico `final`.
        `plan`: {"ref": decision del plan, "escenario_id": ...}, contexto opcional [R12].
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
            datos_plan = self._plan(plan, modelo_ref, parametros) if plan is not None else None
            pareado = neutros is not None
            brazos = None
            if datos_plan is not None and variables_delta(modelo, self.registro.vista()):
                if not pareado:
                    _error("SPEC003-PAREADO", modelo_ref, "un modelo pareado con contexto de plan exige sus parámetros neutros")
                brazos = self._brazos(datos_plan, modelo, modelo_ref)
            neutral = deltas = None
            if pareado:
                neutral, deltas = self._pareado(modelo_py, modelo, parametros, neutros)
            params = self._params_pysd(parametros)
            salida, repetida = self._correr(modelo_py, params), self._correr(modelo_py, params)
            if not salida.equals(repetida):
                _error("SPEC003-DETERMINISMO", modelo_ref, "dos ejecuciones iguales dieron resultados distintos")
            self._restricciones(salida, modelo, parametros)
            if brazos is not None:
                self._deltas(salida, neutral, modelo, brazos, deltas)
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
        if plan is not None:  # [R04, R12] el campo no existe en corridas sin plan
            resultados["plan"] = {"ref": plan["ref"], "escenario_id": plan["escenario_id"]}
        sha = self.almacen.guardar(canonico(resultados))

        version = len(self.registro.historial(corrida_id)) + 1
        corrida_ref = f"{corrida_id}@{version}"
        origenes = sorted({p["origen"] for p in parametros.values()})
        if plan is not None:
            origenes.append(plan["ref"])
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


__all__ = ["ACTOR", "Almacen", "Ejecutor", "ErrorDeEjecucion", "colas", "contrato_spec003", "modelo_desde_archivo",
           "resultados_de", "separar_ref", "variables_delta"]
