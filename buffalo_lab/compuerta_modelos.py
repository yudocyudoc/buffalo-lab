"""Compuerta mínima de modelos (SPEC-002 v0.1).

Conformidad de cada modelo con la semántica declarada en E0: integridad computacional y
restricciones físicas y temporales de sus colas. No impone la forma del servicio ni un
mecanismo. Cada requisito citado entre corchetes remite a docs/specs/SPEC-002-compuerta-de-modelos.md.
"""
from __future__ import annotations

import json
import math
import random
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

from .conformidad import bateria
from .ejecutor import METRICAS, Almacen, Ejecutor, ErrorDeEjecucion, manifiesto, variables_delta
from .registro import Compuerta, diag

TOLERANCIA = 1e-9
MINUTOS = 60
CONTROLES_DE_TIEMPO = {"INITIAL TIME", "FINAL TIME", "TIME STEP", "SAVEPER"}


def sondas() -> dict:
    """[R04] Series de llegadas fabricadas; nunca datos del mundo."""
    rnd = random.Random(2002)
    return {
        "S0": [0] * MINUTOS,
        "S1": [1] * MINUTOS,
        "S2": [10] * MINUTOS,
        "S3": [12] * 10 + [0] * 50,
        "S4": [rnd.randint(0, 8) for _ in range(MINUTOS)],
    }


def _es_entero(x: float) -> bool:
    return abs(x - round(x)) <= TOLERANCIA


def es_pareado(modelo: dict, vista) -> bool:
    """Un modelo es pareado si declara variables de delta de las métricas, con el mismo criterio
    que el ejecutor (SPEC-003 R08): relación `representa`. Otras relaciones no declaran deltas."""
    return bool(variables_delta(modelo, vista))


def colas(modelo: dict) -> list:
    return [m["roles"] for m in modelo["contenido"].get("mecanismos_declarados", []) if m["mecanismo"] == "cola_de_servicio"]


class _Evaluacion:
    """Ejecuta las sondas una vez por modelo y guarda las verificaciones de R05 y R06."""

    def __init__(self, el: dict, vista, almacen: Almacen, certificado: dict):
        self.el, self.vista, self.almacen, self.certificado = el, vista, almacen, certificado
        self.integridad = ("no_evaluado", "")
        self.conformidad = ("no_evaluado", "")
        self._evaluar()

    def _evaluar(self):
        if self.certificado.get("resultado") != "pasa":
            self.integridad = ("no_evaluado", "el motor no tiene conformidad aprobada (SPEC-003 R01)")
            self.conformidad = ("no_evaluado", "la integridad no se evaluó")
            return
        tmp = Path(tempfile.mkdtemp(prefix="compuerta-"))
        try:
            self._ejecutar(tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _parametros(self, constantes: set, roles_aceptados: set):
        """[R03] Valores de cada constante desde los supuestos del modelo; None si falta alguno."""
        man = {v["nombre"]: v for v in self.el["contenido"]["variables"]}
        supuestos = [self.vista.por_clave.get(r) for r in self.el["contenido"].get("supuesto_refs", [])]
        por_fenomeno = {s["contenido"].get("fenomeno_ref"): s for s in supuestos if s}
        valores, faltan = {}, []
        for nombre in sorted(constantes):
            if nombre in roles_aceptados:
                continue
            variable = man.get(nombre)
            supuesto = None
            for corr in (variable or {}).get("correspondencias", []):
                supuesto = supuesto or por_fenomeno.get(corr["fenomeno_ref"])
            if supuesto is None:
                faltan.append(nombre)
                continue
            inc = supuesto["atributos"]["incertidumbre"]
            if "valor" in supuesto["contenido"]:
                valores[nombre] = (supuesto["contenido"]["valor"],) * 2
            elif inc["forma"] == "intervalo":
                valores[nombre] = (inc["minimo"], inc["maximo"])
            else:
                faltan.append(nombre)
        return valores, faltan

    def _ejecutar(self, tmp: Path):
        el = self.el
        try:
            contenido = self.almacen.leer(el["contenido"]["artefacto"]["sha256"])
        except ErrorDeEjecucion as exc:
            self.integridad = ("falla", str(exc))
            return
        ruta = tmp / "modelo.mdl"
        ruta.write_bytes(contenido)
        import pysd
        try:
            modelo_py = pysd.read_vensim(str(ruta))
        except Exception as exc:  # noqa: BLE001
            self.integridad = ("falla", f"PySD no pudo traducir el archivo: {exc}")
            return
        c = modelo_py.components
        cfg = (c.initial_time(), c.final_time(), c.time_step(), c.saveper())
        if cfg != (0, 60, 1, 1):
            self.integridad = ("falla", f"configuración {cfg}; se exige (0, 60, 1, 1)")
            return
        doc = modelo_py.doc
        reales = set(doc["Real Name"].dropna())
        man = manifiesto(el)
        nombres = {v["nombre"] for v in man.values()}
        ausentes = sorted(nombres - reales)
        if ausentes:
            self.integridad = ("falla", f"variables del manifiesto ausentes del archivo: {', '.join(ausentes)}")
            return
        stocks = set(doc.loc[doc["Subtype"] == "Integ", "Real Name"])
        ocultos = sorted(stocks - nombres)
        if ocultos:
            self.integridad = ("falla", f"stocks fuera del manifiesto: {', '.join(ocultos)}")
            return
        roles = colas(el)
        constantes = set(doc.loc[doc["Type"] == "Constant", "Real Name"]) - CONTROLES_DE_TIEMPO
        error_roles = self._roles(roles, man, constantes, es_pareado(el, self.vista))
        if error_roles:
            self.integridad = ("no_evaluado", "sin roles válidos no se pueden correr las sondas")
            self.conformidad = ("falla", error_roles)
            return
        roles_aceptados = {man[r["aceptados"]]["nombre"] for r in roles}
        valores, faltan = self._parametros(constantes, roles_aceptados)
        if faltan:
            motivo = f"constantes sin supuesto que las respalde: {', '.join(faltan)}"
            self.integridad = ("no_evaluado", motivo)
            self.conformidad = ("no_evaluado", motivo)
            return
        corridas = []
        for nombre_sonda, serie in sondas().items():
            for extremo in (0, 1):
                params = {n: {"valor": v[extremo]} for n, v in valores.items()}
                for n in roles_aceptados:
                    params[n] = {"serie": serie}
                try:
                    salida = Ejecutor._correr(modelo_py, Ejecutor._params_pysd(params))
                except Exception as exc:  # noqa: BLE001
                    self.integridad = ("falla", f"la sonda {nombre_sonda} no terminó: {exc}")
                    return
                for nombre in nombres:
                    if not all(math.isfinite(float(x)) for x in salida[nombre]):
                        self.integridad = ("falla", f"{nombre} no es finita en la sonda {nombre_sonda}")
                        return
                enteros = all(isinstance(v[extremo], int) or float(v[extremo]).is_integer() for v in valores.values())
                corridas.append((f"{nombre_sonda}/{'min' if extremo == 0 else 'max'}", serie, salida, enteros))
        self.integridad = ("pasa", f"{len(corridas)} corridas de sonda finitas")
        self.conformidad = self._conformidad(roles, man, corridas)

    @staticmethod
    def _roles(roles, man, constantes, pareado):
        """[R01] Devuelve el error de roles, o None si son válidos."""
        if not roles:
            return "roles: no hay ninguna cola_de_servicio declarada"
        tipos = {"pendientes": "stock", "aceptados": "constante", "entregados": "flujo"}
        for r in roles:
            for rol, tipo in tipos.items():
                v = man.get(r.get(rol))
                if v is None or v["tipo"] != tipo:
                    return f"roles: {rol} debe apuntar a una variable de tipo {tipo}"
            if man[r["aceptados"]]["nombre"] not in constantes:
                return f"roles: aceptados ({man[r['aceptados']]['nombre']}) no es una constante del archivo"
        # Se compara la variable del archivo a la que resuelve cada rol, no el identificador del
        # manifiesto: dos identificadores con el mismo nombre son la misma variable de PySD.
        archivo = {r_id: man[r_id]["nombre"] for r in roles for r_id in r.values()}
        for rol in ("pendientes", "entregados"):
            usados = [archivo[r[rol]] for r in roles]
            if len(set(usados)) != len(usados):
                return f"roles: dos colas resuelven {rol} a la misma variable del archivo"
        if pareado:
            if len(roles) != 2:
                return f"roles: un modelo pareado declara exactamente dos colas, una por brazo; hay {len(roles)}"
            if archivo[roles[0]["aceptados"]] != archivo[roles[1]["aceptados"]]:
                return "roles: las dos colas de un modelo pareado deben compartir aceptados"
        return None

    @staticmethod
    def _conformidad(roles, man, corridas):
        """[R06] Restricciones de cada cola en cada corrida de sonda."""
        violaciones = {}
        for etiqueta, serie, salida, enteros in corridas:
            for r in roles:
                P = [float(x) for x in salida[man[r["pendientes"]]["nombre"]]]
                E = [float(x) for x in salida[man[r["entregados"]]["nombre"]]][:MINUTOS]
                A = serie
                def anotar(regla, texto):
                    violaciones.setdefault(regla, f"{texto} (sonda {etiqueta})")
                if abs(P[0]) > TOLERANCIA:
                    anotar("condición inicial", f"pendientes en t=0 vale {P[0]}")
                for t in range(MINUTOS):
                    if abs(P[t + 1] - (P[t] + A[t] - E[t])) > TOLERANCIA:
                        anotar("balance", f"en t={t}: {P[t + 1]} ≠ {P[t]} + {A[t]} − {E[t]}")
                    if E[t] < -TOLERANCIA or E[t] > P[t] + A[t] + TOLERANCIA:
                        anotar("disponibilidad", f"en t={t}: entregados {E[t]} con {P[t] + A[t]} disponibles")
                if any(p < -TOLERANCIA for p in P):
                    anotar("no negatividad", f"pendientes negativos (mínimo {min(P)})")
                if enteros and not all(_es_entero(x) for x in P + E):
                    anotar("conteos enteros", "conteos no enteros con entradas y parámetros enteros")
        if violaciones:
            return ("falla", "; ".join(f"{regla}: {texto}" for regla, texto in violaciones.items()))
        return ("pasa", f"{len(corridas)} corridas de sonda sin violaciones")


def instalar(registro, certificado: dict | None = None) -> dict:
    """Agrega al registro las compuertas de SPEC-002, la confirmación por persona para modelos
    [R07] y el aviso de conteos [R08]. Devuelve el certificado del motor usado."""
    certificado = certificado if certificado is not None else bateria.ejecutar()
    almacen = Almacen(registro.directorio)
    ultima = {"ctx": None, "el": None, "evaluacion": None}

    def evaluacion(el, ctx):
        """Las dos compuertas comparten el cálculo solo dentro de una misma evaluación (el mismo
        contexto y el mismo elemento). Cada admisión o reevaluación vuelve a leer y verificar el
        artefacto."""
        if ultima["ctx"] is not ctx or ultima["el"] is not el:
            ultima.update(ctx=ctx, el=el, evaluacion=_Evaluacion(el, ctx.vista, almacen, certificado))
        return ultima["evaluacion"]

    nuevas = []
    for c in registro.compuertas:
        if c.nombre == "confirmacion_persona":
            c = replace(c, tipos=set(c.tipos) | {"modelo"})
        nuevas.append(c)
    nuevas += [
        Compuerta("modelo_integridad", {"modelo"}, "integridad", True, True, lambda el, ctx: evaluacion(el, ctx).integridad),
        Compuerta("modelo_conformidad", {"modelo"}, "especificacion", True, True, lambda el, ctx: evaluacion(el, ctx).conformidad),
    ]
    registro.compuertas = nuevas
    registro.contratos_extra.append(contrato_conteos)
    return certificado


def contrato_conteos(registro, lote: list, actor: dict) -> list:
    """[R08] Error para salidas no finitas en las colas; aviso para conteos no enteros finitos."""
    avisos = []
    vista = registro.vista(extra=lote)
    almacen = Almacen(registro.directorio)
    for el in lote:
        if el["tipo"] != "corrida":
            continue
        modelo = vista.por_clave.get(el["contenido"]["modelo_ref"])
        if modelo is None or modelo["tipo"] != "modelo":
            continue
        try:
            salidas = json.loads(almacen.leer(el["contenido"]["resultados"]["sha256"]))["salidas"]
        except (ErrorDeEjecucion, KeyError, ValueError):
            continue
        man = manifiesto(modelo)
        clave = f"{el['id']}@{el['version']}"
        for r in colas(modelo):
            for rol in ("pendientes", "entregados"):
                nombre = man.get(r.get(rol), {}).get("nombre")
                if nombre not in salidas:
                    continue
                valores = [float(x) for x in salidas[nombre]]
                if not all(math.isfinite(x) for x in valores):
                    avisos.append(diag("SPEC002-NO-FINITO", clave, f"{nombre} tiene valores no finitos"))
                elif not all(_es_entero(x) for x in valores):
                    avisos.append(diag("SPEC002-CONTEO", clave, f"{nombre} tiene conteos no enteros", "aviso"))
    return avisos
