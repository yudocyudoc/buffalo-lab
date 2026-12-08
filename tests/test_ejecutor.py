"""Criterios de aceptación de SPEC-003 v0.3 (D01 a D20), con datos fabricados para desarrollo.

Uso: python -m unittest tests.test_ejecutor -v
"""
import copy
import itertools
import json
import sys
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria
from buffalo_lab.conformidad.semantica import simular_brazo
from buffalo_lab.registro import COMPUERTAS_V01, Registro

try:
    import pysd  # noqa: F401
    from buffalo_lab.ejecutor import ACTOR, Almacen, Ejecutor, ErrorDeEjecucion, contrato_spec003, resultados_de
except ImportError:  # pragma: no cover
    pysd = None

PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}
MDL = bateria.MODELO.read_text(encoding="utf-8")
MADUREZ = {"nivel_actual": 2, "nivel_objetivo": 3, "afecta_personas": False}
LLEGADAS = [4, 6, 5, 7, 3, 0, 2, 8, 1, 5] * 6  # datos de prueba fabricados, no del mundo
_claves = itertools.count()

NA = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}


def fenomeno(eid, nombre):
    return {"id": eid, "tipo": "fenomeno", "motivo": "Fenómeno", "atributos": NA,
            "contenido": {"nombre": nombre, "descripcion": f"Fenómeno {nombre}", "unidad": "pedidos"}}


def supuesto(eid, valor=None, intervalo=None):
    inc = {"forma": "intervalo", "minimo": intervalo[0], "maximo": intervalo[1]} if intervalo else {"forma": "ficticio"}
    el = {"id": eid, "tipo": "supuesto", "motivo": "Supuesto de prueba",
          "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": inc,
                        "soporte": {"estado": "BOUNDED" if intervalo else "ASSUMED"}},
          "contenido": {"enunciado": f"Supuesto {eid}", "unidad": "pedidos/minuto"}}
    if valor is not None:
        el["contenido"]["valor"] = valor
    return el


def variables(con_deltas=True):
    vs = [
        {"id": "v_ent_ref", "nombre": "Entregados ref", "tipo": "flujo", "unidad": "pedidos/minuto"},
        {"id": "v_ent_int", "nombre": "Entregados int", "tipo": "flujo", "unidad": "pedidos/minuto"},
        {"id": "v_pend_ref", "nombre": "Pendientes ref", "tipo": "stock", "unidad": "pedidos"},
        {"id": "v_pend_int", "nombre": "Pendientes int", "tipo": "stock", "unidad": "pedidos"},
        {"id": "v_acum_ref", "nombre": "Entregados acumulados ref", "tipo": "stock", "unidad": "pedidos"},
        {"id": "v_max_ref", "nombre": "Maximo pendientes ref", "tipo": "stock", "unidad": "pedidos"},
    ]
    deltas = [("v_d_ent", "Delta entregados total", "fen-m-ent@1"),
              ("v_d_fin", "Delta pendientes final", "fen-m-fin@1"),
              ("v_d_max", "Delta pendientes maximo", "fen-m-max@1")]
    for vid, nombre, fen in deltas[: 3 if con_deltas else 2]:
        vs.append({"id": vid, "nombre": nombre, "tipo": "auxiliar", "unidad": "pedidos",
                   "correspondencias": [{"fenomeno_ref": fen, "relacion": "representa"}]})
    return vs


def modelo(eid, sha, vs=None):
    return {"id": eid, "tipo": "modelo", "motivo": "Modelo pareado de prueba", "atributos": NA,
            "contenido": {"rama": "prototipo", "via_origen": "edicion",
                          "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "vensim"},
                          "variables": vs or variables()}}


@unittest.skipIf(pysd is None, "PySD no está instalado")
class _BaseSPEC003(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.certificado = bateria.ejecutar()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.reg = Registro.crear(Path(self._tmp.name) / "exp", "prueba-spec003", "Prueba SPEC-003", MADUREZ,
                                  compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003])
        self.almacen = Almacen(self.reg.directorio)
        csv_txt = ("jornada,minuto,pedidos_aceptados\n" + "".join(f"1,{m},{a}\n" for m, a in enumerate(LLEGADAS))
                   + "".join(f"2,{m},{a}\n" for m, a in enumerate(reversed(LLEGADAS))))
        sha_csv = self.almacen.guardar(csv_txt.encode("utf-8"))
        fuente = {"id": "fuente-prueba", "tipo": "fuente", "motivo": "Datos de prueba fabricados",
                  "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                                "soporte": {"estado": "EVIDENCED"}},
                  "contenido": {"clase": "dataset", "titulo": "Datos de prueba fabricados (no son del mundo)",
                                "artefacto": {"localizador": f"artefactos/{sha_csv}", "sha256": sha_csv, "formato": "csv"},
                                "observables": [{"id": "pedidos_aceptados", "nombre": "Pedidos aceptados"}]}}
        self.sha_mdl = self.almacen.guardar(MDL.encode("utf-8"))
        lote = [fenomeno("fen-m-ent", "entregados_total"), fenomeno("fen-m-fin", "pendientes_final"),
                fenomeno("fen-m-max", "pendientes_maximo"), fuente,
                supuesto("sup-cap-m", intervalo=(2, 6)), supuesto("sup-cap-p", valor=4),
                supuesto("sup-inc-m", valor=2), supuesto("sup-inc-p", valor=0), supuesto("sup-frac", valor=2.5),
                modelo("mod-par", self.sha_mdl)]
        recibo = self.proponer(PERSONA, lote)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        self.ejecutor = Ejecutor(self.reg, certificado=self.certificado)

    def proponer(self, actor, elementos):
        return self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"k{next(_claves)}", elementos)

    def params(self, cap_m=3, **cambios):
        p = {"Aceptados": {"serie": list(LLEGADAS), "origen": "fuente-prueba@1",
                           "observable_id": "pedidos_aceptados", "jornada": 1},
             "Capacidad maquina": {"valor": cap_m, "origen": "sup-cap-m@1"},
             "Capacidad personal": {"valor": 4, "origen": "sup-cap-p@1"},
             "Incremento maquina": {"valor": 2, "origen": "sup-inc-m@1"},
             "Incremento personal": {"valor": 0, "origen": "sup-inc-p@1"}}
        p.update(cambios)
        return p

    def correr(self, modelo_ref="mod-par@1", corrida_id="corr-1", parametros=None, **kw):
        return self.ejecutor.correr(modelo_ref, corrida_id, "MAQ-menos-REF", parametros or self.params(), **kw)

    def codigo(self, funcion):
        with self.assertRaises(ErrorDeEjecucion) as ctx:
            funcion()
        return {d["codigo"] for d in ctx.exception.diagnosticos}

    def registrar_modelo(self, eid, texto, vs=None):
        sha = self.almacen.guardar(texto.encode("utf-8"))
        recibo = self.proponer(PERSONA, [modelo(eid, sha, vs)])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return f"{eid}@1"



@unittest.skipIf(pysd is None, "PySD no está instalado")
class CriteriosSPEC003(_BaseSPEC003):

    # D01, D01b, D02 [R01]
    def test_D01_bateria_ejecutada_y_aprobada(self):
        self.assertEqual(self.certificado["resultado"], "pasa", self.certificado["fallas"])
        recibo = self.correr()
        resultados = resultados_de(self.reg, self.reg.elemento(recibo["elementos"][0]["ref"]))
        self.assertEqual(resultados["conformidad"]["resultado"], "pasa")
        self.assertEqual(resultados["conformidad"]["bateria_sha256"], bateria.hash_bateria())

    def test_D01b_sin_pysd_no_hay_conformidad(self):
        guardado = sys.modules.get("pysd")
        sys.modules["pysd"] = None
        try:
            certificado = bateria.ejecutar()
        finally:
            sys.modules["pysd"] = guardado
        self.assertEqual(certificado["resultado"], "no_ejecutada")
        ejecutor = Ejecutor(self.reg, certificado=certificado)
        self.assertEqual(self.codigo(lambda: ejecutor.correr("mod-par@1", "c", "e", self.params())), {"SPEC003-MOTOR"})

    def test_D02_bateria_que_falla(self):
        alterado = Path(self._tmp.name) / "alterado.mdl"
        alterado.write_text(MDL.replace("Pendientes ref / TIME STEP + Aceptados", "Pendientes ref / TIME STEP"), encoding="utf-8")
        certificado = bateria.ejecutar(alterado)
        self.assertEqual(certificado["resultado"], "falla")
        ejecutor = Ejecutor(self.reg, certificado=certificado)
        self.assertEqual(self.codigo(lambda: ejecutor.correr("mod-par@1", "c", "e", self.params())), {"SPEC003-MOTOR"})

    # D03 [R02]
    def test_D03_configuracion(self):
        ref = self.registrar_modelo("mod-dt", MDL.replace("TIME STEP  = 1", "TIME STEP  = 0.25"))
        self.assertEqual(self.codigo(lambda: self.correr(ref)), {"SPEC003-CONFIGURACION"})

    # D04 [R03]
    def test_D04_manifiesto(self):
        vs = variables() + [{"id": "v_x", "nombre": "Variable inexistente", "tipo": "auxiliar"}]
        ref = self.registrar_modelo("mod-man", MDL, vs)
        self.assertEqual(self.codigo(lambda: self.correr(ref)), {"SPEC003-MANIFIESTO"})

    # D05 [R05]
    def test_D05_origen_de_parametros(self):
        casos = [
            (self.params(**{"Capacidad maquina": {"valor": 3}}), "SPEC003-ORIGEN"),
            ({k: v for k, v in self.params().items() if k != "Incremento personal"}, "SPEC003-ORIGEN"),
            (self.params(cap_m=9), "SPEC003-ORIGEN"),
            (self.params(Aceptados={"serie": [0] * 60, "origen": "fuente-prueba@1",
                                    "observable_id": "pedidos_aceptados", "jornada": 1}), "SPEC003-ORIGEN"),
            (self.params(**{"Constante ajena": {"valor": 1, "origen": "sup-cap-p@1"}}), "SPEC003-PARAMETRO"),
        ]
        for parametros, esperado in casos:
            with self.subTest(esperado=esperado):
                self.assertEqual(self.codigo(lambda: self.correr(parametros=parametros)), {esperado})

    # D06, D08 [R04-R07]
    def test_D06_D08_corrida_registrada_y_reproducible(self):
        recibo = self.correr()
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        corrida = self.reg.elemento("corr-1@1")
        self.assertEqual(corrida["autor"], ACTOR)
        self.assertEqual(corrida["contenido"]["resultados"]["sha256"], recibo["resultados_sha256"])
        self.assertIn("sup-cap-m@1", corrida["atributos"]["procedencia"]["derivado_de"])
        self.assertIn("fuente-prueba@1", corrida["atributos"]["procedencia"]["derivado_de"])
        otra = self.correr(corrida_id="corr-2")
        self.assertEqual(otra["resultados_sha256"], recibo["resultados_sha256"])

    # D07 [R06]
    def test_D07_canal(self):
        self.correr(cifras=[{"id": "cifra-ok", "variable_id": "v_d_ent"}])
        corrida = {k: v for k, v in self.reg.elemento("corr-1@1").items()
                   if k not in ("version", "registrado_en", "autor", "admision")}
        corrida["id"] = "corr-llm"
        recibo = self.proponer(LLM, [corrida])
        self.assertIn("SPEC003-CANAL", {d["codigo"] for d in recibo["diagnosticos"]})
        cifra = {k: v for k, v in self.reg.elemento("cifra-ok@1").items()
                 if k not in ("version", "registrado_en", "autor", "admision")}
        cifra["id"] = "cifra-llm"
        recibo = self.proponer(LLM, [cifra])
        self.assertIn("SPEC003-CANAL", {d["codigo"] for d in recibo["diagnosticos"]})

    # D09 [R08]
    def test_D09_pareado(self):
        neutros = {"Incremento maquina": 0, "Incremento personal": 0}
        ref = self.registrar_modelo("mod-sin-delta", MDL, variables(con_deltas=False))
        self.assertEqual(self.codigo(lambda: self.correr(ref, neutros=neutros)), {"SPEC003-PAREADO"})
        distinto = (MDL.replace("Pendientes int= INTEG (Aceptados-Entregados int", "Pendientes int= INTEG (2*Aceptados-Entregados int")
                    .replace("Pendientes int / TIME STEP + Aceptados", "Pendientes int / TIME STEP + 2*Aceptados")
                    .replace("Pendientes int + (Aceptados - Entregados int)", "Pendientes int + (2*Aceptados - Entregados int)"))
        self.assertNotEqual(distinto, MDL)
        ref = self.registrar_modelo("mod-entradas", distinto)
        self.assertEqual(self.codigo(lambda: self.correr(ref, neutros=neutros)), {"SPEC003-PAREADO"})
        recibo = self.correr(neutros=neutros)  # el modelo bien pareado pasa la neutralidad
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])

    # D10, D11 [R09]
    def test_D10_D11_contrato_C5(self):
        recibo = self.correr(cifras=[{"id": "cifra-ok", "variable_id": "v_d_ent"}])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        base = {k: v for k, v in self.reg.elemento("cifra-ok@1").items()
                if k not in ("version", "registrado_en", "autor", "admision")}
        cambios = [("valor", lambda c: c["contenido"].update(valor=c["contenido"]["valor"] + 1)),
                   ("escenario", lambda c: c["contenido"].update(escenario="PER-menos-REF")),
                   ("unidad", lambda c: c["contenido"].update(unidad="pedidos/minuto")),
                   ("periodo", lambda c: c["contenido"].update(periodo={"inicio": 0, "fin": 30, "unidad_tiempo": "minuto"})),
                   ("estadistico", lambda c: c["contenido"].update(estadistico="maximo"))]
        for nombre, cambiar in cambios:
            cifra = copy.deepcopy(base)
            cifra["id"] = f"cifra-{nombre}"
            cambiar(cifra)
            with self.subTest(campo=nombre):
                recibo = self.proponer(ACTOR, [cifra])
                self.assertEqual(recibo["resultado"], "rechazado_en_entrada")
                self.assertEqual({d["codigo"] for d in recibo["diagnosticos"] if d["nivel"] == "error"}, {"C5"})

    # D12 [R10]
    def test_D12_codigo_del_archivo_identificado(self):
        variante = MDL.replace("MIN(Capacidad maquina, Capacidad personal)", "MIN(Capacidad maquina, Capacidad personal) - 1")
        ref_b = self.registrar_modelo("mod-b", variante)
        a = self.correr(cifras=[{"id": "c-a", "variable_id": "v_acum_ref"}])
        b = self.correr(ref_b, corrida_id="corr-b", cifras=[{"id": "c-b", "variable_id": "v_acum_ref"}])
        self.assertNotEqual(self.reg.elemento("c-a@1")["contenido"]["valor"], self.reg.elemento("c-b@1")["contenido"]["valor"])
        self.assertNotEqual(a["resultados_sha256"], b["resultados_sha256"])
        (self.almacen.directorio / self.sha_mdl).write_text(MDL + "\n{alterado}", encoding="utf-8")
        self.assertEqual(self.codigo(lambda: self.correr(corrida_id="corr-alterado")), {"SPEC003-ARTEFACTO"})

    # D13 [sección 3]
    def test_D13_conformidad_del_modelo_no_es_de_esta_spec(self):
        p = self.params(**{"Capacidad maquina": {"valor": 2.5, "origen": "sup-frac@1"}})
        recibo = self.correr(parametros=p, cifras=[{"id": "c-frac", "variable_id": "v_acum_ref"}])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        salidas = json.loads(self.almacen.leer(recibo["resultados_sha256"]))["salidas"]
        self.assertTrue(any(v % 1 for v in salidas["Entregados ref"]), "se esperaban conteos no enteros")

    # D14 [R11]
    def test_D14_intervalos_y_estados(self):
        recibo = self.correr()
        salidas = json.loads(self.almacen.leer(recibo["resultados_sha256"]))["salidas"]
        self.assertEqual(len(salidas["Entregados ref"]), 60)
        self.assertEqual(len(salidas["Pendientes ref"]), 61)
        entregados, cierre = simular_brazo(LLEGADAS, [3] * 60)
        self.assertEqual(salidas["Pendientes ref"][60], cierre[59])
        self.assertEqual(salidas["Entregados ref"], entregados)


HASH_D06_V02 = "3d4d9072be27bad6113454794f12f4bfb77b21a9ec51ce3635665c764cc9ef80"  # implementación 0.2, commit 42ecfc3
NEUTROS = {"Incremento maquina": 0, "Incremento personal": 0}
COLAS = [{"mecanismo": "cola_de_servicio", "roles": {"pendientes": "v_pend_ref", "aceptados": "v_acept", "entregados": "v_ent_ref"}},
         {"mecanismo": "cola_de_servicio", "roles": {"pendientes": "v_pend_int", "aceptados": "v_acept", "entregados": "v_ent_int"}}]
BRAZOS = {"referencia": {"pendientes": "v_pend_ref", "entregados": "v_ent_ref"},
          "intervencion": {"pendientes": "v_pend_int", "entregados": "v_ent_int"}}
SERIE = {"Aceptados": {"fuente_ref": "fuente-prueba@1", "observable_id": "pedidos_aceptados", "jornada": 1}}


@unittest.skipIf(pysd is None, "PySD no está instalado")
class CriteriosSPEC003v03(_BaseSPEC003):
    """D15 a D20: contexto de plan y garantías de la corrida efectiva."""

    def modelo_con_colas(self, eid, texto=MDL):
        vs = variables() + [{"id": "v_acept", "nombre": "Aceptados", "tipo": "constante", "unidad": "pedidos/minuto"}]
        sha = self.almacen.guardar(texto.encode("utf-8"))
        el = modelo(eid, sha, vs)
        el["contenido"]["mecanismos_declarados"] = copy.deepcopy(COLAS)
        recibo = self.proponer(PERSONA, [el])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return f"{eid}@1"

    def plan(self, pid, escenarios, brazos=None, con_artefacto=True):
        datos = {"escenarios": escenarios, "brazos": brazos or {}}
        sha = self.almacen.guardar(json.dumps(datos, sort_keys=True).encode("utf-8"))
        contenido = {"clase": "avance", "enunciado": "Plan de prueba fabricado", "justificacion": "Pruebas de SPEC-003 R12"}
        if con_artefacto:
            contenido["artefacto"] = {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}
        recibo = self.proponer(PERSONA, [{"id": pid, "tipo": "decision", "motivo": "Plan", "atributos": NA, "contenido": contenido}])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return f"{pid}@1", sha

    @staticmethod
    def escenario(eid, modelo_ref, cap_m=3, **cambios):
        e = {"id": eid, "modelo_ref": modelo_ref, "series": copy.deepcopy(SERIE),
             "parametros": {"Capacidad maquina": cap_m, "Capacidad personal": 4, "Incremento maquina": 2, "Incremento personal": 0}}
        e.update(cambios)
        return e

    # D15 [R04, R07, R12]
    def test_D15_sin_plan_conserva_el_hash_de_02(self):
        recibo = self.correr()
        self.assertEqual(recibo["resultados_sha256"], HASH_D06_V02)
        self.assertNotIn("plan", json.loads(self.almacen.leer(recibo["resultados_sha256"])))

    # D16 [R07, R12]
    def test_D16_mismo_contexto_mismo_hash(self):
        mod = self.modelo_con_colas("mod-colas")
        plan_ref, _ = self.plan("plan-1", [self.escenario("E1", mod)], {mod: BRAZOS})
        ctx = {"ref": plan_ref, "escenario_id": "E1"}
        a = self.correr(mod, "corr-a", neutros=NEUTROS, plan=ctx)
        b = self.correr(mod, "corr-b", neutros=NEUTROS, plan=ctx)
        self.assertEqual(a["resultado"], "registrado", a["diagnosticos"])
        self.assertEqual(a["resultados_sha256"], b["resultados_sha256"])
        self.assertIn(plan_ref, self.reg.elemento("corr-a@1")["atributos"]["procedencia"]["derivado_de"])
        self.assertEqual(json.loads(self.almacen.leer(a["resultados_sha256"]))["plan"], ctx)
        sin = self.correr(mod, "corr-sin", neutros=NEUTROS)
        self.assertNotEqual(sin["resultados_sha256"], a["resultados_sha256"])

    # D17 [R12, R14]
    def test_D17_corrida_distinta_del_escenario(self):
        mod = self.modelo_con_colas("mod-colas")
        otro = self.modelo_con_colas("mod-colas-b")
        plan_ref, sha = self.plan("plan-1", [self.escenario("E1", mod)], {mod: BRAZOS, otro: BRAZOS})
        ctx = {"ref": plan_ref, "escenario_id": "E1"}
        serie_2 = dict(self.params()["Aceptados"], jornada=2, serie=list(reversed(LLEGADAS)))
        casos = {
            "otro valor": dict(parametros=self.params(cap_m=4)),
            "parámetro de más": dict(parametros=dict(self.params(), **{"Inexistente": {"valor": 1, "origen": "sup-cap-p@1"}})),
            "otra jornada": dict(parametros=self.params(Aceptados=serie_2)),
            "otro modelo": dict(modelo_ref=otro),
            "identificador inexistente": dict(plan={"ref": plan_ref, "escenario_id": "E9"}),
        }
        for nombre, kw in casos.items():
            with self.subTest(caso=nombre):
                args = dict(modelo_ref=mod, corrida_id="corr-x", neutros=NEUTROS, plan=ctx)
                args.update(kw)
                codigos = self.codigo(lambda: self.correr(**args))
                # un parámetro que no es constante del modelo o una serie que no está en la fuente se detectan antes (R05)
                self.assertTrue(codigos & {"SPEC003-PLAN", "SPEC003-PARAMETRO", "SPEC003-ORIGEN"}, codigos)
                if nombre != "parámetro de más":
                    self.assertEqual(codigos, {"SPEC003-PLAN"})
                self.assertIsNone(self.reg.elemento("corr-x@1"))
        sin_artefacto, _ = self.plan("plan-sin", [self.escenario("E1", mod)], {mod: BRAZOS}, con_artefacto=False)
        sin_brazos, _ = self.plan("plan-sb", [self.escenario("E1", mod)])
        brazo_ajeno, _ = self.plan("plan-ba", [self.escenario("E1", mod)],
                                   {mod: {"referencia": {"pendientes": "v_acum_ref", "entregados": "v_ent_ref"},
                                          "intervencion": BRAZOS["intervencion"]}})
        misma_cola, _ = self.plan("plan-mc", [self.escenario("E1", mod)],
                                  {mod: {"referencia": BRAZOS["referencia"], "intervencion": BRAZOS["referencia"]}})
        for nombre, ref in (("sin artefacto", sin_artefacto), ("sin brazos", sin_brazos),
                            ("brazo que no es cola", brazo_ajeno), ("misma cola", misma_cola)):
            with self.subTest(caso=nombre):
                self.assertEqual(self.codigo(lambda: self.correr(mod, "corr-y", neutros=NEUTROS,
                                                                 plan={"ref": ref, "escenario_id": "E1"})), {"SPEC003-PLAN"})
        (self.almacen.directorio / sha).write_text("{}", encoding="utf-8")
        self.assertEqual(self.codigo(lambda: self.correr(mod, "corr-z", neutros=NEUTROS, plan=ctx)), {"SPEC003-ARTEFACTO"})

    # D18 [R13]
    def test_D18_restricciones_en_la_corrida_efectiva(self):
        variantes = {
            "no finito": MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                                     "MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados) + 0 * LN(ABS(Capacidad maquina - 4))"),
            "sirve de mas": MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                                        "MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados) + IF THEN ELSE(Capacidad maquina = 4, 1, 0)"),
        }
        for nombre, texto in variantes.items():
            with self.subTest(caso=nombre):
                self.assertNotEqual(texto, MDL)
                mod = self.modelo_con_colas(f"mod-{nombre.replace(' ', '-')}", texto)
                self.assertEqual(self.codigo(lambda: self.correr(mod, f"corr-{nombre.replace(' ', '-')}",
                                                                 parametros=self.params(cap_m=4))), {"SPEC003-COLA"})
                recibo = self.correr(mod, f"corr-ok-{nombre.replace(' ', '-')}", parametros=self.params(cap_m=2))
                self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])

    # D19 [R14]
    def test_D19_deltas_recalculados_desde_los_brazos(self):
        entregados_i, cierre_i = simular_brazo(LLEGADAS, [4] * 60)
        self.assertNotEqual(max(cierre_i), cierre_i[-1], "el fixture debe distinguir máximo de final")
        variantes = {
            "maximo como final": MDL.replace("Maximo pendientes int - Maximo pendientes ref", "Pendientes int - Pendientes ref"),
            "referencia menos intervencion": (MDL.replace("Entregados acumulados int - Entregados acumulados ref", "Entregados acumulados ref - Entregados acumulados int")
                                              .replace("Pendientes int - Pendientes ref", "Pendientes ref - Pendientes int")
                                              .replace("Maximo pendientes int - Maximo pendientes ref", "Maximo pendientes ref - Maximo pendientes int")),
            "correcto": MDL,
        }
        for nombre, texto in variantes.items():
            with self.subTest(caso=nombre):
                eid = "mod-" + nombre.replace(" ", "-")
                mod = self.modelo_con_colas(eid, texto)
                plan_ref, _ = self.plan(f"plan-{eid}", [self.escenario("E1", mod, cap_m=2)], {mod: BRAZOS})
                pedir = lambda: self.correr(mod, f"corr-{eid}", parametros=self.params(cap_m=2), neutros=NEUTROS,
                                            plan={"ref": plan_ref, "escenario_id": "E1"})
                if nombre == "correcto":
                    self.assertEqual(pedir()["resultado"], "registrado")
                else:
                    self.assertEqual(self.codigo(pedir), {"SPEC003-DELTA"})

    # D20 [R14]
    def test_D20_referencia_declarada_que_cambia(self):
        solo_ref = (MDL.replace("Capacidad ref=\n\tMIN(Capacidad maquina, Capacidad personal)", "Capacidad ref=\n\tMIN(Capacidad maquina + Incremento maquina, Capacidad personal + Incremento personal)")
                       .replace("Capacidad int=\n\tMIN(Capacidad maquina + Incremento maquina, Capacidad personal + Incremento personal)", "Capacidad int=\n\tMIN(Capacidad maquina, Capacidad personal)"))
        ambos = MDL.replace("Capacidad ref=\n\tMIN(Capacidad maquina, Capacidad personal)", "Capacidad ref=\n\tMIN(Capacidad maquina + Incremento maquina, Capacidad personal)")
        for nombre, texto in (("solo referencia", solo_ref), ("ambos brazos", ambos)):
            with self.subTest(caso=nombre):
                self.assertNotEqual(texto, MDL)
                eid = "mod-" + nombre.replace(" ", "-")
                mod = self.modelo_con_colas(eid, texto)
                plan_ref, _ = self.plan(f"plan-{eid}", [self.escenario("E1", mod, cap_m=2)], {mod: BRAZOS})
                self.assertEqual(self.codigo(lambda: self.correr(mod, f"corr-{eid}", parametros=self.params(cap_m=2), neutros=NEUTROS,
                                                                 plan={"ref": plan_ref, "escenario_id": "E1"})), {"SPEC003-PAREADO"})


if __name__ == "__main__":
    unittest.main()
