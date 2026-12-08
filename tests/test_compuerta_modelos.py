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

try:
    import pysd  # noqa: F401
    from buffalo_lab.compuerta_modelos import instalar
    from buffalo_lab.ejecutor import Almacen, Ejecutor, contrato_spec003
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
class CriteriosSPEC002(unittest.TestCase):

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


if __name__ == "__main__":
    unittest.main()
