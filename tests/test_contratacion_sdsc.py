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
        self.assertAlmostEqual(q["costo"], s.negocio.negocio["costo_turno"], delta=0.05)
        self.assertEqual([len(q["personal"]["barra_nuevo"]), sum(q["personal"]["barra_nuevo"]), np.flatnonzero(q["personal"]["barra_nuevo"])[0]], [52, 16, 4])
        mueve = caso.negocio["opciones"]["horario_T6_caja_08-12"]
        self.assertEqual((sum(mueve["personal"]["caja"]), mueve["costo"]), (sum(caso.negocio["personal"]["caja"]), 0))

    def test_un_dia_observado_se_cuenta_una_vez_y_los_topes_bajan(self):
        s = self.abre()
        caso = self.caso(s)
        caso.registros()
        self.assertEqual(caso.limites(), {"dias": 24, "avances": 4, "fuentes": ["contar_3", "medir_3", "medir_6", "contar", "probar"], "puntos": 10})
        x = caso.observar("medir_3", 3)
        self.assertEqual(len(x["contar_fila"]), 3)
        self.assertTrue(all(d["miran"] is None for d in x["contar_salidas"]))
        self.assertEqual(caso.limites(), {"dias": 21, "avances": 3, "fuentes": ["contar", "probar"], "puntos": 5})
        pico, crono = s.negocio.planes
        self.assertEqual(pico["fechas"], crono["fechas"])

    def test_los_tiempos_pasan_de_lote_a_articulo(self):
        caso = self.caso(self.abre())
        caso.por_ticket = 1.5
        filas = [{"fecha": "2027-07-05", "actividad": "preparacion", "minutos": m, "unidades": u} for m, u in [(2, 1), (4, 2), (6, 3)] * 2]
        with mock.patch.object(caso.s, "datos", return_value=filas):
            t = caso._tiempos([adaptador.dia("2027-07-05")])
        self.assertNotIn("cobro", t)
        self.assertAlmostEqual(np.mean(t["preparacion"]), 2.0)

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
class LoQueContestoGPT(unittest.TestCase):
    """Los supuestos que la primera versión tenía mal y su servidor de mentira compartía, por eso nada los vio."""
    abre, caso = Adaptador.abre, Adaptador.caso
    setUp = Adaptador.setUp

    def a_mano(self, caso, dias, por_hora=((8, 20, 1, "efectivo"), (8, 10, 4, "app"), (15, 5, 1, "tarjeta"), (15, 1, 4, "app"))):
        """Registro escrito a mano: (hora, tickets, artículos de cada uno, pago)."""
        filas = [{"fecha": (adaptador.dia("2027-07-04") - timedelta(d)).isoformat(), "hora": f"{h:02d}:{k % 60:02d}", "ticket_id": f"{d}-{h}-{k}-{pago}", "articulo": "café",
                  "cantidad": q, "precio_unitario": 50.0, "pago": pago} for d in dias for h, n, q, pago in por_hora for k in range(n)]
        return mock.patch.object(caso.s, "datos", return_value=filas)

    def test_contratar_cuesta_las_horas_de_la_opcion(self):
        s = self.abre(13)
        n = self.caso(s).negocio
        for horas, opcion in ((6, "contratar_caja_12-18"), (4, "contratar_caja_13-17")):
            self.assertAlmostEqual(n["opciones"][opcion]["costo"], horas * s.negocio.estado()["personal"]["salario_hora_mxn"])
        self.assertEqual(n["costo_turno"], s.negocio.negocio["costo_turno"])
        self.assertEqual({q["costo"] for a, q in n["opciones"].items() if not a.startswith("contratar")}, {0})

    def test_despues_de_probar_manda_la_nomina(self):
        s = self.abre(13)
        caso = self.caso(s)
        caso.registros()
        antes = {a: q["costo"] for a, q in caso.negocio["opciones"].items()}
        paga = simulado.paga
        with mock.patch.object(simulado, "paga", lambda n, op: 1.5 * paga(n, op)):
            caso.probar("contratar_caja_12-18", None, 6, alternar=False, contar=False)
        for a, q in caso.negocio["opciones"].items():
            self.assertAlmostEqual(q["costo"], 1.5 * antes[a], delta=0.05 * antes[a])
        self.assertTrue(any("El refuerzo costó" in q for q in caso.avisos))

    def test_un_lote_de_varios_articulos_no_infla_ni_encoge_el_tiempo_por_articulo(self):
        s = self.abre(8, lote_maximo=3)
        caso = self.caso(s)
        caso.registros()
        t = caso.observar("medir_3", 3)["cronometrar"]["preparacion"]
        lotes = [f for f in s.negocio.filas["cronometro"] if f["actividad"] == "preparacion"]
        self.assertGreater(max(f["unidades"] for f in lotes), 1)
        self.assertAlmostEqual(np.mean(t), sum(f["minutos"] for f in lotes) / sum(f["unidades"] for f in lotes))

    def test_una_nomina_vacia_es_un_dato_que_falta_y_no_una_inasistencia(self):
        s = self.abre(13)
        s.negocio.publica_nomina = False
        caso = self.caso(s)
        caso.registros()
        costo = caso.negocio["opciones"]["contratar_barra_13-17"]["costo"]
        x = caso.probar("contratar_barra_13-17", None, 6, alternar=True, contar=False)
        self.assertEqual([sum(d["con"] for d in x), len(x)], [3, 6])
        self.assertIn("no trae ninguno", caso.negocio["sin_dato"][0])
        self.assertFalse(any("faltó" in q for q in caso.avisos))
        self.assertEqual(caso.negocio["opciones"]["contratar_barra_13-17"]["costo"], costo)

    def test_una_ausencia_suelta_si_es_una_inasistencia(self):
        s = self.abre(13)
        caso = self.caso(s)
        caso.registros()
        s.negocio._v["asiste"] = 0.6
        x = caso.probar("contratar_barra_13-17", None, 6, alternar=False, contar=False)
        vino = {p["fecha"] for p in s.negocio.nomina}
        self.assertEqual(sum(d["con"] for d in x), len(vino))
        self.assertLess(len(vino), 6)
        self.assertNotIn("sin_dato", caso.negocio)
        self.assertTrue(any("faltó" in q for q in caso.avisos))

    def test_la_nomina_vacia_llega_al_informe_y_a_la_entrega(self):
        s = self.abre(13)
        s.negocio.publica_nomina = False
        with mock.patch.object(investigar, "CANDIDATOS", 250), mock.patch.object(investigar, "MINIMO_EN_PIE", 40):
            e = correr.correr(s.url, simulado.CLAVE, self.carpeta, "buffalo")
        aplico = [d for d in e["diario"] if d["paso"] == "comparacion" and d["accion"].startswith("contratar")]
        self.assertTrue(aplico)
        self.assertEqual(e["datos_que_faltan"], aplico[-1]["sin_dato"])
        self.assertIn("**Falta un dato:**", (self.carpeta / f"informe_{len(e['proyecciones']) + 1}.md").read_text())

    def test_los_pedidos_por_app_van_a_la_barra_y_a_ningun_otro_lado(self):
        caso = self.caso(self.abre(), con_sensor=False)
        with self.a_mano(caso, range(1, 60)):
            r = caso.registros()
        n, pico = caso.negocio, np.array(caso.negocio["pico"])
        self.assertTrue((r["tickets"].sum(1) == 25).all())                       # solo los que pasan por la caja
        self.assertEqual(caso.remotos_pico, 10)
        self.assertAlmostEqual(np.array(n["remotos"])[pico].sum(), 40)           # artículos de app en el pico
        # la barra recibe todos los artículos del día, ni uno más ni uno menos
        self.assertAlmostEqual(25 * n["pedidos_grupo"] + sum(n["remotos"]), 25 + 44)
        self.assertAlmostEqual(n["escala_pendientes"], caso.por_ticket)
        self.assertEqual(set(caso.fuera_del_pico.values()), {5.0})

    def test_sin_pedidos_por_app_todo_queda_como_antes(self):
        caso = self.caso(self.abre(), con_sensor=False)
        with self.a_mano(caso, range(1, 60), ((8, 20, 1, "efectivo"), (8, 10, 2, None))):
            caso.registros()
        self.assertNotIn("remotos", caso.negocio)
        self.assertAlmostEqual(caso.negocio["pedidos_grupo"], 4 / 3)
        self.assertAlmostEqual(caso.negocio["lote"], 1.5)
        self.assertAlmostEqual(caso.negocio["escala_pendientes"], 4 / 3)
        self.assertEqual(caso.remotos_pico, 0.0)

    def test_mas_pedidos_por_app_no_pasan_por_ventas_del_cambio(self):
        s = self.abre(6)
        caso = self.caso(s)
        caso.registros()
        s.negocio._v["remotos"] = 3 * s.negocio._v["remotos"]
        x = caso.probar("contratar_caja_08-12", None, 6, alternar=False, contar=False)
        app = {f["ticket_id"] for f in s.negocio.filas["pos"] if f["pago"] == "app"}
        for d, fecha in zip(x, sorted({f["fecha"] for f in s.negocio.filas["pos"] if f["fecha"] > "2027-07-04"})):
            hubo = {f["ticket_id"] for f in s.negocio.filas["pos"] if f["fecha"] == fecha and 8 <= int(f["hora"][:2]) < 11}
            self.assertEqual(d["remotos_pico"], len(hubo & app))
        self.assertGreater(np.mean([d["remotos_pico"] for d in x]), 2 * caso.remotos_pico)
        self.assertTrue(any("No se atribuyen al cambio" in q for q in caso.avisos))

    def test_doce_fotos_por_hora_cubren_todos_los_abandonos(self):
        s = self.abre(3)
        caso = self.caso(s)
        caso.registros()
        self.assertEqual(caso.negocio["cobertura_salidas"], 1)
        x = caso.observar("contar", 3)
        horas = s.negocio.negocio["fin_pico"] - s.negocio.negocio["inicio_pico"]
        self.assertEqual({len([f for f in s.negocio.filas["pico"] if f["fecha"] == d.isoformat()]) for d in s.negocio.planes[0]["fechas"]}, {12 * horas})
        self.assertEqual(caso.negocio["cobertura_salidas"], 1)
        self.assertEqual(sum(d["se_van"] for d in x["contar_salidas"]), sum(f["se_van"] for f in s.negocio.filas["pico"]))
        s.negocio.filas["pico"] = [f for f in s.negocio.filas["pico"] if f["hora"][3:] in ("10", "40")]      # si llegaran menos, se nota
        caso._conteos(s.negocio.planes[0]["fechas"])
        self.assertAlmostEqual(caso.negocio["cobertura_salidas"], 1 / 6)

    def test_la_regla_usa_el_mismo_costo(self):
        for semilla, opcion in ((13, "contratar_barra_13-17"), (12, "contratar_caja_08-12")):           # la larga se publica antes en uno y después en otro
            caso = adaptador.NegocioSDSC(sesion.Sesion(self.abre(semilla).url, simulado.CLAVE))
            for a in [a for a in caso.publicadas if not a.startswith("contratar")]:
                del caso.publicadas[a]
            fila = {"formados": 0.0, "pendientes": 0.0, {"barra": "pendientes", "caja": "formados"}[opcion.split("_")[1]]: 5.0}
            self.assertEqual(regla.elige(caso, **fila)[0], opcion)

    def test_la_regla_resta_la_nomina_y_no_cuenta_pedidos_por_app(self):
        def probar(a, *_, **__):
            caso.negocio["opciones"][a]["costo"] = 200.0
            return [{"con": True, "dia_semana": 0, "tickets_pico": 65.0, "remotos_pico": 40, "formados": 0.0, "pendientes": 10.0}] * 6
        pico = np.repeat([False, True, False], [4, 12, 36])
        caso = SimpleNamespace(horas_pico=(8, 11), publicadas={"contratar_caja_08-11": {"accion": "contratar", "puesto": "caja", "inicio": 8, "fin": 11}}, remotos_pico=40.0, probar=probar,
                               negocio={"pico": pico, "bloque_minutos": 15, "margen_ticket": [50, 50], "espera_extra_aceptable": 100, "opciones": {"contratar_caja_08-11": {"costo": 100.0}}},
                               registros=lambda: {"tickets": np.tile(pico * 5.0, (12, 1)), "dia_semana": np.zeros(12, int)},
                               observar=lambda *a: {"contar_fila": [{"formados": 6.0, "pendientes": 0.0}] * 3}, limites=lambda: {"dias": 24, "avances": 3, "fuentes": ["contar"]})
        dice, _, pasos = regla.investigar(caso)
        self.assertEqual((dice, pasos[-1]["pesos_por_dia"]), ("cambiar", 5 * 50 - 200))
        self.assertAlmostEqual(pasos[-1]["espera_extra_min"], 10 / (65 + 40) * 180 - 6 / 60 * 180)


@unittest.skipIf(np is None, "requiere numpy")
class DiasEspeciales(unittest.TestCase):
    def test_semana_santa_y_los_descansos_no_son_dias_normales(self):
        """Las ventas de Semana Santa bajan solas; tomarlas como efecto del cambio hacía quitar refuerzos que sí convenían."""
        for d, espera in (("2027-03-22", "Semana Santa"), ("2027-03-27", "Semana Santa"), ("2027-03-29", None), ("2026-04-03", "Semana Santa"),
                          ("2027-02-01", "descanso obligatorio"), ("2027-02-08", None), ("2027-03-15", "descanso obligatorio"), ("2027-12-25", "descanso obligatorio")):
            self.assertEqual(adaptador.dia_especial(adaptador.dia(d)), espera, d)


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
        return SimpleNamespace(horas_pico=(8, 12), publicadas=dict(enumerate(opciones)), preguntar=lambda clave: cabe, negocio={"opciones": {i: {"costo": 0} for i in range(4)}})

    def test_elige_sin_simular(self):
        for formados, pendientes, cabe, espera in ((0.4, 0.3, "sí", None), (1, 1.9, "sí", 1), (5, 0, "sí", 2), (0.5, 4, "sí", 3), (1.5, 4, "sí", 1), (0.5, 4, "no", None)):
            self.assertEqual(regla.elige(self.caso(cabe), formados, pendientes)[0], espera)

    def test_dos_semanas_no_descartan_a_los_clientes_que_tardan_en_volver(self):
        """Sin ventas de más: si la espera bajó queda abierto; si no bajó, no compensa."""
        for despues, espera in ((0.5, "falta_evidencia"), (4.0, "nada_compensa")):
            caso = self.caso()
            caso.negocio.update(pico=[True], bloque_minutos=60, margen_ticket=[50, 50], espera_extra_aceptable=2, opciones={i: {"costo": 200} for i in range(4)})
            dias = [{"dia_semana": 0, "tickets_pico": 50, "remotos_pico": 0, "formados": 0.5, "pendientes": despues} for _ in range(12)]
            caso.remotos_pico = 0
            caso.registros = lambda: {"dia_semana": np.zeros(6, int), "tickets": np.full((6, 1), 50.0)}
            caso.observar = lambda *_: {"contar_fila": [{"formados": 0.5, "pendientes": 4.0}] * 3}
            caso.limites = lambda: {"dias": 25, "avances": 3, "fuentes": ["contar"]}
            caso.probar = lambda *_, **__: dias
            self.assertEqual(regla.investigar(caso)[0], espera)


if __name__ == "__main__":
    unittest.main()
