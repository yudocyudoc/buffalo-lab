"""El adaptador contra un servidor de mentira, por HTTP y en este equipo. No abre ninguna sesión real."""
import json
import tempfile
import unittest
import urllib.error
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

try:
    import numpy as np
    from prototipos.contratacion import casos, informe, investigar, puerta
    from prototipos.contratacion.sdsc import adaptador, correr, regla, sesion, simulado
except ImportError:
    np = None


@unittest.skipIf(np is None, "requiere numpy")
class Adaptador(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.carpeta = Path(self.tmp.name)

    def abre(self, semilla=1, **que):
        s = simulado.Servidor(semilla, **que)
        s.__enter__()
        self.addCleanup(s.__exit__)
        return s

    def caso(self, s, **que):
        return adaptador.NegocioSDSC(sesion.Sesion(s.url, simulado.CLAVE, self.carpeta), **que)

    def test_exige_version_y_perfil(self):
        s = self.abre()
        for falta in ({"version": 1}, {"perfil": "completo"}):
            e = s.negocio.estado()
            e["personal"].update(falta)
            with mock.patch.object(s.negocio, "estado", return_value=e), self.assertRaises(sesion.PerfilIncorrecto):
                adaptador.NegocioSDSC(sesion.Sesion(s.url, simulado.CLAVE))

    def test_solo_las_opciones_publicadas_y_sin_tocarlas(self):
        s = self.abre()
        caso = self.caso(s)
        self.assertEqual(list(caso.publicadas.values()), s.negocio.opciones)
        q = caso.negocio["opciones"]["contratar_barra_08-12"]
        self.assertEqual(q["costo"], s.negocio.negocio["costo_turno"])
        self.assertEqual([len(q["personal"]["barra_nuevo"]), sum(q["personal"]["barra_nuevo"]), np.flatnonzero(q["personal"]["barra_nuevo"])[0]], [52, 16, 4])
        mueve = caso.negocio["opciones"]["horario_T6_caja_08-12"]
        self.assertEqual((sum(mueve["personal"]["caja"]), mueve["costo"]), (sum(caso.negocio["personal"]["caja"]), 0))

    def test_un_dia_observado_se_cuenta_una_vez_y_los_topes_bajan(self):
        s = self.abre()
        caso = self.caso(s)
        caso.registros()
        self.assertEqual(caso.limites(), {"dias": 24, "avances": 4, "fuentes": ["medir_3", "medir_6", "contar", "probar"], "puntos": 10})
        x = caso.observar("medir_3", 3)
        self.assertEqual(len(x["contar_fila"]), 3)
        self.assertTrue(all(d["miran"] is None for d in x["contar_salidas"]))
        self.assertEqual(caso.limites(), {"dias": 21, "avances": 3, "fuentes": ["contar", "probar"], "puntos": 5})
        pico, crono = s.negocio.planes
        self.assertEqual(pico["fechas"], crono["fechas"])

    def test_los_tiempos_pasan_de_lote_a_ticket(self):
        caso = self.caso(self.abre())
        caso.por_ticket = 1.5
        filas = [{"fecha": "2027-07-05", "actividad": "preparacion", "minutos": m, "unidades": u} for m, u in [(2, 1), (4, 2), (6, 3)] * 2]
        with mock.patch.object(caso.s, "datos", return_value=filas):
            t = caso._tiempos([adaptador.dia("2027-07-05")])
        self.assertNotIn("cobro", t)
        self.assertAlmostEqual(np.mean(t["preparacion"]), 3.0)

    def test_alterna_todos_los_dias_de_la_semana_y_descuenta_las_faltas(self):
        s = self.abre()
        caso = self.caso(s)
        caso.registros()
        s.negocio._v["asiste"] = 0.6
        x = caso.probar("contratar_barra_08-12", None, 12, alternar=True, contar=True)
        fueron = {adaptador.dia(p["fecha"]) for p in s.negocio.nomina}
        self.assertLess(len(fueron), 6)
        self.assertEqual(sum(d["con"] for d in x), len(fueron))
        self.assertEqual(len(x), 12)
        pide = next(json.loads(q)["envia"][2] for q in (self.carpeta / "bitacora.jsonl").read_text().splitlines() if "/experimento" in q)
        self.assertEqual({k: v for k, v in pide["plan"].items() if k != "fechas"}, {"puesto": "barra", "inicio": 8, "fin": 12})
        self.assertEqual(sorted(adaptador.dia(f).weekday() for f in pide["plan"]["fechas"]), [0, 1, 2, 3, 4, 5])

    def test_un_cambio_de_toda_la_demanda_se_descuenta(self):
        caso = self.caso(self.abre())
        caso.registros()
        dias = [adaptador.dia("2027-07-05") + timedelta(i) for i in range(6)]
        fuera = {d: 0.8 * caso.fuera_del_pico[d.weekday()] for d in dias}
        self.assertAlmostEqual(caso._resto_del_dia(fuera), 1 - 0.2 * adaptador.PARTE_QUE_SE_DESCUENTA)

    def test_no_reenvia_un_avance_que_si_llego(self):
        s = self.abre(corta=1)
        caso = self.caso(s)
        caso.registros()
        self.assertEqual(len(caso.observar("contar", 3)["contar_fila"]), 3)
        self.assertEqual((s.negocio.cupo, s.negocio.dias), (3, 25))

    def test_lo_rechazado_no_cuesta_y_se_dice(self):
        s = self.abre()
        caso = self.caso(s)
        caso.registros()
        s.negocio.opciones = []
        self.assertIsNone(caso.probar("contratar_barra_08-12", None, 6, alternar=False, contar=False))
        self.assertEqual(s.negocio.cupo, 4)
        self.assertIn("no aceptó", caso.avisos[-1])

    def test_clave_mala_detiene_y_la_clave_no_se_escribe(self):
        s = self.abre()
        with self.assertRaises(urllib.error.HTTPError):
            sesion.Sesion(s.url, "otra-clave", self.carpeta).estado()
        self.assertNotIn("otra-clave", (self.carpeta / "bitacora.jsonl").read_text())

    def test_sin_margen_no_se_decide_ni_se_gasta(self):
        s = self.abre()
        s.negocio.negocio["margen_ticket"] = None
        e = correr.correr(s.url, simulado.CLAVE, self.carpeta, "buffalo")
        self.assertEqual((e["conclusion"], e["opcion"], e["gastado"]["puntos"]), ("falta_evidencia", None, 0))

    def test_la_entrega_se_repite_sin_servidor(self):
        s = self.abre()
        una = correr.correr(s.url, simulado.CLAVE, self.carpeta, "regla")
        dos = correr.correr("http://127.0.0.1:9", "ninguna", self.carpeta, "regla")
        self.assertEqual(una, dos)
        self.assertEqual(una["miran"], "desconocido")
        self.assertIn(una["opcion"], [None, *s.negocio.opciones])

    def test_buffalo_de_principio_a_fin(self):
        s = self.abre()
        with mock.patch.object(investigar, "CANDIDATOS", 250), mock.patch.object(investigar, "MINIMO_EN_PIE", 40):
            e = correr.correr(s.url, simulado.CLAVE, self.carpeta, "buffalo")
        self.assertIn(e["conclusion"], ("cambiar", "conviene_mantener", "nada_compensa", "falta_evidencia", "sin_modelo"))
        self.assertTrue(e["opcion"] in s.negocio.opciones if e["conclusion"] == "cambiar" else e["opcion"] is None)
        g = e["gastado"]
        self.assertTrue(g["puntos"] <= 12 and g["dias_naturales"] <= 28 and g["avances"] <= 4)
        lineas = [json.loads(q) for q in (self.carpeta / "bitacora.jsonl").read_text().splitlines()]
        predicho = [q["envia"][2]["prediccion"] for q in lineas if "envia" in q and q["envia"][1] == "/experimento" and "plan" in q["envia"][2]]
        self.assertEqual(len(predicho), len(e["proyecciones"]))
        for texto, p in zip(predicho, e["proyecciones"]):
            self.assertIn(p["huella"], texto)
            self.assertEqual(investigar.huella({k: v for k, v in p.items() if k != "huella"}), p["huella"])
        self.assertIn("No es cero", (self.carpeta / "informe_1.md").read_text())
        self.assertIn("Nadie los contó", e["sensibilidad_miran"]["en_palabras"])
        self.assertTrue({"contar_fila", "contar_salidas", "cronometrar"} <= {q["pedido"] for q in e["evidencia"]})


@unittest.skipIf(np is None, "requiere numpy")
class QuienesMiran(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.object(investigar, "CANDIDATOS", 400):
            cls.x = investigar.Investigacion(casos.NegocioSintetico(104))
            cls.x.negocio["no_mide_desistir"] = True
            cls.x.empezar()
        cls.x.decision = cls.x.recomienda()
        cls.x.quienes_miran()
        cls.q = cls.x.diario[-1]

    def test_cada_ticket_se_cuenta_en_un_solo_origen(self):
        c, r = self.x.c, puerta._recupera(self.x.c, "contratar_caja")
        np.testing.assert_allclose(r["de_los_que_miran"] + r["de_los_que_dejan_la_fila"], c.efecto("contratar_caja")["pagan"] - c.base["pagan"], atol=1e-9)
        self.assertLessEqual(np.max(r["de_los_que_miran"] - np.maximum(c.base["no_entran"] - c.efecto("contratar_caja")["no_entran"], 0)), 1e-9)

    def test_el_umbral_sale_de_los_tramos(self):
        t = self.q["tramos"]
        self.assertTrue(all(a["miran_y_siguen_por_pico"][1] <= b["miran_y_siguen_por_pico"][0] for a, b in zip(t, t[1:])))
        cambios = [(a["decision"], b["decision"]) for a, b in zip(t, t[1:]) if a["decision"] != b["decision"]]
        self.assertEqual(cambios, [(u["por_debajo"], u["por_encima"]) for u in self.q["umbrales"]])
        self.assertEqual(self.q["cambia"], bool(cambios))
        self.assertEqual("en_la_puerta" in self.q, bool(cambios))

    def test_si_falta_el_modelo_dice_que_falta_y_no_inventa(self):
        texto = "\n".join(informe.quienes_miran({"insumos_que_faltan": ["un modelo"], "tickets_por_dia_para_pagar_un_turno": [4, 5]}, informe.HACER))
        self.assertIn("Falta: un modelo", texto)
        self.assertIn("4 a 5 tickets", texto)


@unittest.skipIf(np is None, "requiere numpy")
class Regla(unittest.TestCase):
    def caso(self, cabe="sí"):
        opciones = [{"accion": "contratar", "puesto": "caja", "inicio": 8, "fin": 12}, {"accion": "contratar", "puesto": "barra", "inicio": 8, "fin": 12},
                    {"accion": "mover_turno", "puesto": "caja", "inicio": 8, "fin": 12, "codigo": "T6"}, {"accion": "reasignar", "puesto": "barra", "inicio": 8, "fin": 12, "codigo": "T1"}]
        return SimpleNamespace(horas_pico=(8, 12), publicadas=dict(enumerate(opciones)), preguntar=lambda clave: cabe)

    def test_elige_sin_simular(self):
        for formados, pendientes, cabe, espera in ((0.4, 0.3, "sí", None), (1, 1.9, "sí", 1), (5, 0, "sí", 2), (0.5, 4, "sí", 3), (1.5, 4, "sí", 1), (0.5, 4, "no", None)):
            self.assertEqual(regla.elige(self.caso(cabe), formados, pendientes)[0], espera)


if __name__ == "__main__":
    unittest.main()
