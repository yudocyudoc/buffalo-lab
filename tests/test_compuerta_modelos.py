"""Criterios de aceptación de SPEC-002 v0.1 (E01 a E14), con modelos y sondas fabricados.

Uso: python -m unittest tests.test_compuerta_modelos -v
"""
import copy
import itertools
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria
from buffalo_lab.registro import COMPUERTAS_V01, Registro

SIMPLE = """{UTF-8}
Pendientes= INTEG (Aceptados-Entregados, 0)
	~	pedidos
	~	|

Aceptados=
	0
	~	pedidos/minuto
	~	|

Capacidad=
	0
	~	pedidos/minuto
	~	|

Entregados=
	MIN(Capacidad, Pendientes / TIME STEP + Aceptados)
	~	pedidos/minuto
	~	|

FINAL TIME  = 60
	~	minuto
	~	|

INITIAL TIME  = 0
	~	minuto
	~	|

SAVEPER  = TIME STEP
	~	minuto
	~	|

TIME STEP  = 1
	~	minuto
	~	|
"""

try:
    import pysd  # noqa: F401
    from buffalo_lab.compuerta_modelos import contrato_conteos, instalar
    from buffalo_lab.ejecutor import Almacen, Ejecutor, ErrorDeEjecucion, contrato_spec003
except ImportError:  # pragma: no cover
    pysd = None

PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}
MDL = bateria.MODELO.read_text(encoding="utf-8")
MADUREZ = {"nivel_actual": 2, "nivel_objetivo": 3, "afecta_personas": False}
NA = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}
_claves = itertools.count()


def fenomeno(eid):
    return {"id": eid, "tipo": "fenomeno", "motivo": "Fenómeno", "atributos": NA,
            "contenido": {"nombre": eid, "descripcion": f"Fenómeno {eid}"}}


def supuesto(eid, fen, valor=None, intervalo=None):
    inc = {"forma": "intervalo", "minimo": intervalo[0], "maximo": intervalo[1]} if intervalo else {"forma": "ficticio"}
    el = {"id": eid, "tipo": "supuesto", "motivo": "Supuesto de prueba",
          "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": inc,
                        "soporte": {"estado": "BOUNDED" if intervalo else "ASSUMED"}},
          "contenido": {"enunciado": f"Supuesto {eid}", "fenomeno_ref": f"{fen}@1", "unidad": "pedidos/minuto"}}
    if valor is not None:
        el["contenido"]["valor"] = valor
    return el


def var(vid, nombre, tipo, fen=None, unidad="pedidos"):
    v = {"id": vid, "nombre": nombre, "tipo": tipo, "unidad": unidad}
    if fen:
        v["correspondencias"] = [{"fenomeno_ref": f"{fen}@1", "relacion": "representa"}]
    return v


def manifiesto_completo():
    return [
        var("aceptados", "Aceptados", "constante", "fen-acept", "pedidos/minuto"),
        var("cap_m", "Capacidad maquina", "constante", "fen-cap-m", "pedidos/minuto"),
        var("cap_p", "Capacidad personal", "constante", "fen-cap-p", "pedidos/minuto"),
        var("inc_m", "Incremento maquina", "constante", "fen-inc-m", "pedidos/minuto"),
        var("inc_p", "Incremento personal", "constante", "fen-inc-p", "pedidos/minuto"),
        var("pend_ref", "Pendientes ref", "stock"), var("pend_int", "Pendientes int", "stock"),
        var("ent_ref", "Entregados ref", "flujo", unidad="pedidos/minuto"),
        var("ent_int", "Entregados int", "flujo", unidad="pedidos/minuto"),
        var("acum_ref", "Entregados acumulados ref", "stock"), var("acum_int", "Entregados acumulados int", "stock"),
        var("max_ref", "Maximo pendientes ref", "stock"), var("max_int", "Maximo pendientes int", "stock"),
    ]


COLAS = [{"mecanismo": "cola_de_servicio", "roles": {"pendientes": "pend_ref", "aceptados": "aceptados", "entregados": "ent_ref"}},
         {"mecanismo": "cola_de_servicio", "roles": {"pendientes": "pend_int", "aceptados": "aceptados", "entregados": "ent_int"}}]
SUPUESTOS = ["sup-cap-m@1", "sup-cap-p@1", "sup-inc-m@1", "sup-inc-p@1"]


@unittest.skipIf(pysd is None, "PySD no está instalado")
class _BaseSPEC002(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.certificado = bateria.ejecutar()

    def setUp(self, certificado=None):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.reg = Registro.crear(Path(self._tmp.name) / "exp", "prueba-spec002", "Prueba SPEC-002", MADUREZ,
                                  compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003])
        instalar(self.reg, certificado or self.certificado)
        self.almacen = Almacen(self.reg.directorio)
        lote = [fenomeno(f) for f in ("fen-acept", "fen-cap-m", "fen-cap-p", "fen-inc-m", "fen-inc-p")]
        lote += [supuesto("sup-cap-m", "fen-cap-m", intervalo=(2, 6)), supuesto("sup-cap-p", "fen-cap-p", valor=4),
                 supuesto("sup-inc-m", "fen-inc-m", valor=2), supuesto("sup-inc-p", "fen-inc-p", valor=0),
                 supuesto("sup-frac", "fen-cap-m", valor=2.5)]
        recibo = self.proponer(PERSONA, lote)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])

    def proponer(self, actor, elementos):
        return self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"k{next(_claves)}", elementos)

    def modelo(self, eid, texto=MDL, variables=None, colas=COLAS, supuestos=SUPUESTOS, sha=None):
        sha = sha or self.almacen.guardar(texto.encode("utf-8"))
        return {"id": eid, "tipo": "modelo", "motivo": "Modelo de prueba", "atributos": NA,
                "contenido": {"rama": "prototipo", "via_origen": "edicion",
                              "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "vensim"},
                              "supuesto_refs": supuestos, "variables": variables or manifiesto_completo(),
                              "mecanismos_declarados": copy.deepcopy(colas)}}

    def admitir(self, actor, el):
        recibo = self.proponer(actor, [el])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        ref = recibo["elementos"][0]["ref"]
        verifs = {v["verificador"]: v for v in self.reg.elemento(ref)["admision"]["verificaciones"]}
        return ref, recibo["elementos"][0]["admision"], verifs



class CriteriosSPEC002(_BaseSPEC002):

    def test_E01_modelo_correcto_propuesto_por_persona(self):
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-ok"))
        self.assertEqual(v["modelo_integridad"]["resultado"], "pasa", v["modelo_integridad"])
        self.assertEqual(v["modelo_conformidad"]["resultado"], "pasa", v["modelo_conformidad"])
        self.assertEqual(estado, "admitido")

    def test_E02_modelo_de_la_funcion_llm_requiere_confirmacion(self):
        ref, estado, v = self.admitir(LLM, self.modelo("mod-llm"))
        self.assertEqual((v["modelo_integridad"]["resultado"], v["modelo_conformidad"]["resultado"],
                          v["confirmacion_persona"]["resultado"]), ("pasa", "pasa", "no_evaluado"))
        self.assertEqual(estado, "pendiente")
        recibo = self.reg.reevaluar(PERSONA, self.reg.cabecera["id"], self.reg.revision, f"k{next(_claves)}", ref)
        self.assertEqual(recibo["elementos"][0]["admision"], "admitido")

    def test_E03_integridad_archivo_y_configuracion(self):
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-sin-archivo", sha="0" * 64))
        self.assertEqual((v["modelo_integridad"]["resultado"], estado), ("falla", "rechazado"))
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-dt", MDL.replace("TIME STEP  = 1", "TIME STEP  = 0.25")))
        self.assertEqual((v["modelo_integridad"]["resultado"], estado), ("falla", "rechazado"))

    def test_E04_stock_fuera_del_manifiesto(self):
        variables = [v for v in manifiesto_completo() if v["id"] != "max_int"]
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-oculto", variables=variables))
        self.assertEqual(v["modelo_integridad"]["resultado"], "falla")
        self.assertIn("Maximo pendientes int", v["modelo_integridad"]["detalle"])

    def conformidad_falla(self, eid, texto, regla):
        self.assertNotEqual(texto, MDL)
        _, estado, v = self.admitir(PERSONA, self.modelo(eid, texto))
        self.assertEqual(v["modelo_integridad"]["resultado"], "pasa", v["modelo_integridad"])
        self.assertEqual(v["modelo_conformidad"]["resultado"], "falla")
        self.assertIn(regla, v["modelo_conformidad"]["detalle"])
        self.assertEqual(estado, "rechazado")

    def test_E05_condicion_inicial(self):
        self.conformidad_falla("mod-ini", MDL.replace("INTEG (Aceptados-Entregados ref, 0)", "INTEG (Aceptados-Entregados ref, 3)"),
                               "condición inicial")

    def test_E06_balance(self):
        self.conformidad_falla("mod-bal", MDL.replace("INTEG (Aceptados-Entregados ref, 0)", "INTEG (Aceptados-Entregados ref-1, 0)"),
                               "balance")

    def test_E07_disponibilidad(self):
        texto = MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)", "Capacidad ref")
        self.conformidad_falla("mod-disp", texto, "disponibilidad")
        _, _, v = self.admitir(PERSONA, self.modelo("mod-disp-2", texto))
        self.assertIn("no negatividad", v["modelo_conformidad"]["detalle"])

    def test_E08_conteos_enteros(self):
        self.conformidad_falla("mod-frac", MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                                                       "0.5 * MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)"),
                               "conteos enteros")

    def test_E09_no_impone_la_forma_del_servicio(self):
        texto = (MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)", "MIN(Capacidad ref, Pendientes ref / TIME STEP)")
                 .replace("MIN(Capacidad int, Pendientes int / TIME STEP + Aceptados)", "MIN(Capacidad int, Pendientes int / TIME STEP)"))
        self.assertNotEqual(texto, MDL)
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-siguiente", texto))
        self.assertEqual((v["modelo_integridad"]["resultado"], v["modelo_conformidad"]["resultado"], estado),
                         ("pasa", "pasa", "admitido"))

    def test_E10_roles(self):
        _, _, v = self.admitir(PERSONA, self.modelo("mod-sin-colas", colas=[]))
        self.assertEqual(v["modelo_conformidad"]["resultado"], "falla")
        self.assertIn("roles", v["modelo_conformidad"]["detalle"])
        colas = copy.deepcopy(COLAS)
        colas[0]["roles"]["entregados"] = "acum_ref"
        _, _, v = self.admitir(PERSONA, self.modelo("mod-rol-stock", colas=colas))
        self.assertEqual(v["modelo_conformidad"]["resultado"], "falla")
        self.assertIn("entregados", v["modelo_conformidad"]["detalle"])

    def test_E11_constante_sin_supuesto(self):
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-sin-sup", supuestos=SUPUESTOS[:-1]))
        self.assertEqual(v["modelo_conformidad"]["resultado"], "no_evaluado")
        self.assertIn("Incremento personal", v["modelo_conformidad"]["detalle"])
        self.assertEqual(estado, "pendiente")

    def test_E12_motor_sin_conformidad(self):
        self.doCleanups()
        self.setUp(certificado={"resultado": "no_ejecutada", "fallas": ["prueba"]})
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-sin-motor"))
        self.assertEqual(v["modelo_integridad"]["resultado"], "no_evaluado")
        self.assertEqual(estado, "pendiente")

    def test_E13_aviso_de_conteos_no_enteros(self):
        ref, estado, _ = self.admitir(PERSONA, self.modelo("mod-ok"))
        self.assertEqual(estado, "admitido")
        lleg = [3] * 60  # datos de prueba fabricados
        sha_csv = self.almacen.guardar(("jornada,minuto,pedidos_aceptados\n" + "".join(f"1,{m},3\n" for m in range(60))).encode())
        fuente = {"id": "fuente-prueba", "tipo": "fuente", "motivo": "Datos de prueba fabricados",
                  "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                                "soporte": {"estado": "EVIDENCED"}},
                  "contenido": {"clase": "dataset", "titulo": "Datos de prueba fabricados (no son del mundo)",
                                "artefacto": {"localizador": f"artefactos/{sha_csv}", "sha256": sha_csv, "formato": "csv"},
                                "observables": [{"id": "pedidos_aceptados", "nombre": "Pedidos aceptados"}]}}
        self.assertEqual(self.proponer(PERSONA, [fuente])["resultado"], "registrado")
        params = {"Aceptados": {"serie": lleg, "origen": "fuente-prueba@1", "observable_id": "pedidos_aceptados", "jornada": 1},
                  "Capacidad maquina": {"valor": 2.5, "origen": "sup-frac@1"},
                  "Capacidad personal": {"valor": 4, "origen": "sup-cap-p@1"},
                  "Incremento maquina": {"valor": 2, "origen": "sup-inc-m@1"},
                  "Incremento personal": {"valor": 0, "origen": "sup-inc-p@1"}}
        recibo = Ejecutor(self.reg, certificado=self.certificado).correr(ref, "corr-frac", "prueba", params)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        self.assertIn("SPEC002-CONTEO", {d["codigo"] for d in recibo["diagnosticos"] if d["nivel"] == "aviso"})

    def test_E14_sondas_no_se_registran(self):
        self.admitir(PERSONA, self.modelo("mod-ok"))
        self.assertEqual(self.reg.vigentes(tipo="corrida"), [])


class RegresionesSPEC002(_BaseSPEC002):
    """Hallazgos de la revisión retrospectiva del PR #7."""

    def _delta_vars(self):
        vs = manifiesto_completo()
        lote = [dict(fenomeno(f"fen-m-{m}"), contenido={"nombre": m, "descripcion": m})
                for m in ("entregados_total", "pendientes_final", "pendientes_maximo")]
        self.assertEqual(self.proponer(PERSONA, lote)["resultado"], "registrado")
        for vid, nombre, m in (("d_ent", "Delta entregados total", "entregados_total"),
                               ("d_fin", "Delta pendientes final", "pendientes_final"),
                               ("d_max", "Delta pendientes maximo", "pendientes_maximo")):
            vs.append({"id": vid, "nombre": nombre, "tipo": "auxiliar", "unidad": "pedidos",
                       "correspondencias": [{"fenomeno_ref": f"fen-m-{m}@1", "relacion": "representa"}]})
        return vs

    def test_R1_reevaluacion_vuelve_a_leer_el_artefacto(self):
        ref, estado, _ = self.admitir(LLM, self.modelo("mod-alterado"))
        self.assertEqual(estado, "pendiente")
        sha = self.reg.elemento(ref)["contenido"]["artefacto"]["sha256"]
        (self.almacen.directorio / sha).write_text(MDL.replace("INTEG (Aceptados-Entregados ref, 0)",
                                                               "INTEG (Aceptados-Entregados ref, 3)"), encoding="utf-8")
        recibo = self.reg.reevaluar(PERSONA, self.reg.cabecera["id"], self.reg.revision, f"k{next(_claves)}", ref)
        self.assertEqual(recibo["elementos"][0]["admision"], "rechazado")

    def test_R2_brazo_sin_verificar_en_modelo_pareado(self):
        texto = MDL.replace("INTEG (Aceptados-Entregados int, 0)", "INTEG (Aceptados-Entregados int, 3)")
        vs = self._delta_vars()
        for nombre, colas in (("solo-ref", COLAS[:1]), ("ref-dos-veces", [COLAS[0], COLAS[0]])):
            with self.subTest(caso=nombre):
                _, estado, v = self.admitir(PERSONA, self.modelo(f"mod-{nombre}", texto, variables=vs, colas=colas))
                self.assertEqual(estado, "rechazado")
                self.assertIn("roles", v["modelo_conformidad"]["detalle"])
        alias = vs + [var("pend_ref_bis", "Pendientes ref", "stock"),
                      var("ent_ref_bis", "Entregados ref", "flujo", unidad="pedidos/minuto")]
        dos_ids = [COLAS[0], {"mecanismo": "cola_de_servicio",
                              "roles": {"pendientes": "pend_ref_bis", "aceptados": "aceptados", "entregados": "ent_ref_bis"}}]
        with self.subTest(caso="ref-con-otros-identificadores"):
            _, estado, v = self.admitir(PERSONA, self.modelo("mod-ref-alias", texto, variables=alias, colas=dos_ids))
            self.assertEqual(estado, "rechazado")
            self.assertIn("misma variable del archivo", v["modelo_conformidad"]["detalle"])
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-pareado-int3", texto, variables=vs))
        self.assertEqual(estado, "rechazado")  # con las dos colas correctas se detecta el brazo intervenido
        self.assertIn("condición inicial", v["modelo_conformidad"]["detalle"])
        _, estado, _ = self.admitir(PERSONA, self.modelo("mod-pareado-ok", variables=vs))
        self.assertEqual(estado, "admitido")

    def test_R2b_modelo_simple_con_una_cola(self):
        vs = [var("aceptados", "Aceptados", "constante", "fen-acept", "pedidos/minuto"),
              var("cap", "Capacidad", "constante", "fen-cap-m", "pedidos/minuto"),
              var("pend", "Pendientes", "stock"), var("ent", "Entregados", "flujo", unidad="pedidos/minuto")]
        colas = [{"mecanismo": "cola_de_servicio", "roles": {"pendientes": "pend", "aceptados": "aceptados", "entregados": "ent"}}]
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-simple", SIMPLE, variables=vs, colas=colas,
                                                         supuestos=["sup-cap-m@1"]))
        self.assertEqual(estado, "admitido", v)
        # Una relación distinta de `representa` con una métrica no declara un delta (SPEC-003 R08).
        lote = [dict(fenomeno("fen-m-pf"), contenido={"nombre": "pendientes_final", "descripcion": "pendientes_final"})]
        self.assertEqual(self.proponer(PERSONA, lote)["resultado"], "registrado")
        relacionada = copy.deepcopy(vs)
        relacionada[2]["correspondencias"] = [{"fenomeno_ref": "fen-m-pf@1", "relacion": "relacionada"}]
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-simple-rel", SIMPLE, variables=relacionada, colas=colas,
                                                         supuestos=["sup-cap-m@1"]))
        self.assertEqual(estado, "admitido", v)

    def test_R3_aceptados_debe_ser_constante_del_archivo(self):
        texto = MDL.replace("Aceptados=\n\t0\n", "Aceptados=\n\tCapacidad personal - 1\n")
        self.assertNotEqual(texto, MDL)
        _, estado, v = self.admitir(PERSONA, self.modelo("mod-acept-calc", texto))
        self.assertEqual(estado, "rechazado")
        self.assertIn("no es una constante", v["modelo_conformidad"]["detalle"])

    def test_R4_corrida_con_salida_no_finita(self):
        texto = MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                            "MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados) + 0 * LN(ABS(Capacidad maquina - 4))")
        self.assertNotEqual(texto, MDL)
        ref, estado, _ = self.admitir(PERSONA, self.modelo("mod-nan", texto))
        self.assertEqual(estado, "admitido")  # las sondas usan los extremos 2 y 6
        sha_csv = self.almacen.guardar(("jornada,minuto,pedidos_aceptados\n" + "".join(f"1,{m},3\n" for m in range(60))).encode())
        fuente = {"id": "fuente-prueba", "tipo": "fuente", "motivo": "Datos de prueba fabricados",
                  "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                                "soporte": {"estado": "EVIDENCED"}},
                  "contenido": {"clase": "dataset", "titulo": "Datos de prueba fabricados (no son del mundo)",
                                "artefacto": {"localizador": f"artefactos/{sha_csv}", "sha256": sha_csv, "formato": "csv"},
                                "observables": [{"id": "pedidos_aceptados", "nombre": "Pedidos aceptados"}]}}
        self.proponer(PERSONA, [fuente])
        params = {"Aceptados": {"serie": [3] * 60, "origen": "fuente-prueba@1", "observable_id": "pedidos_aceptados", "jornada": 1},
                  "Capacidad maquina": {"valor": 4, "origen": "sup-cap-m@1"},
                  "Capacidad personal": {"valor": 4, "origen": "sup-cap-p@1"},
                  "Incremento maquina": {"valor": 2, "origen": "sup-inc-m@1"},
                  "Incremento personal": {"valor": 0, "origen": "sup-inc-p@1"}}
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            # Desde SPEC-003 0.3 (R13) el ejecutor detecta la salida no finita antes de proponer la corrida.
            with self.assertRaises(ErrorDeEjecucion) as ctx:
                Ejecutor(self.reg, certificado=self.certificado).correr(ref, "corr-nan", "prueba", params)
        self.assertEqual({d["codigo"] for d in ctx.exception.diagnosticos}, {"SPEC003-COLA"})
        self.assertIsNone(self.reg.elemento("corr-nan@1"))
        # El contrato de SPEC-002 R08 sigue rechazando, sin excepción, una corrida con salidas no finitas.
        sha = self.almacen.guardar(b'{"salidas": {"Pendientes ref": [0, NaN], "Entregados ref": [0]}}')
        corrida = {"id": "corr-nan", "version": 1, "tipo": "corrida",
                   "contenido": {"modelo_ref": ref, "resultados": {"sha256": sha}}}
        diags = contrato_conteos(self.reg, [corrida], {"clase": "motor", "id": "pysd"})
        self.assertIn("SPEC002-NO-FINITO", {d["codigo"] for d in diags})


if __name__ == "__main__":
    unittest.main()
