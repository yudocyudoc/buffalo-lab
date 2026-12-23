import json
import unittest

try:
    import numpy as np
    from prototipos.contratacion import casos, cuenta, decidir, eventos, informe, investigar, jornada, medir, modelos
except ImportError:
    np = None

B = 32


def parametros(**cambia):
    p = dict(cobro=1.0, preparacion=0.7, puestos_barra=3.0, paciencia=10.0, miran=0.5, pedidos_grupo=1.4, azar=1.0, ritmo_nuevo=1.0)
    return {k: np.array([v]) for k, v in {**p, **cambia}.items()}


def personal(caja=1, barra=2):
    return {"caja": np.full(B, caja), "barra": np.full(B, barra)}


@unittest.skipIf(np is None, "requiere numpy")
class Jornada(unittest.TestCase):
    llegan = np.r_[np.full(4, 0.3), np.full(8, 1.1), np.full(20, 0.3)]

    def test_nada_aparece_ni_desaparece(self):
        s = jornada.simular(parametros(), self.llegan, personal())
        t = {k: s[k].sum() for k in ("llegan", "no_entran", "abandonan", "pagan", "pedidos", "entregan")}
        self.assertAlmostEqual(t["llegan"], t["no_entran"] + t["abandonan"] + t["pagan"] + s["quedan_grupos"][0], places=6)
        self.assertAlmostEqual(t["pedidos"], 1.4 * t["pagan"], places=6)
        self.assertAlmostEqual(t["pedidos"], t["entregan"] + s["quedan_pedidos"][0], places=6)

    def test_sin_llegadas_no_hay_fila_y_sin_barra_no_hay_entregas(self):
        s = jornada.simular(parametros(), np.zeros(B), personal())
        self.assertEqual(s["pagan"].sum(), 0)
        s = jornada.simular(parametros(), self.llegan, personal(barra=0))
        self.assertEqual(s["entregan"].sum(), 0)

    def test_la_capacidad_limita_y_la_fila_se_acumula(self):
        s = jornada.simular(parametros(cobro=2.0, paciencia=1e6), self.llegan, personal())
        self.assertLessEqual(s["pagan"].max(), jornada.BLOQUE / 2.0 + 1e-6)
        self.assertGreater(s["formados"][0, 11], s["formados"][0, 5])

    def test_mas_manos_en_caja_pasan_la_fila_a_la_barra(self):
        p = parametros(cobro=1.4, preparacion=1.3, paciencia=30.0)
        antes, despues = (jornada.simular(p, self.llegan, personal(caja=c)) for c in (1, 2))
        self.assertLess(despues["formados"][0, 4:12].mean(), antes["formados"][0, 4:12].mean())
        self.assertGreater(despues["pendientes"][0, 4:12].mean(), 1.5 * antes["pendientes"][0, 4:12].mean())

    def test_se_parece_a_eventos_discretos(self):
        m = dict(cobro=0.95, preparacion=0.7, puestos_barra=3, paciencia=10.0, miran=0.5, personas_grupo=1.5, pedidos=[0.7, 0.2, 0.1])
        dias = [eventos.resumen(*eventos.dia(m, self.llegan, personal(), np.random.default_rng(s)), B)["pagan"].sum() for s in range(60)]
        s = jornada.simular(parametros(cobro=0.95), self.llegan, personal())
        self.assertAlmostEqual(s["pagan"].sum() / np.mean(dias), 1, delta=0.07)

    def test_los_pedidos_remotos_cargan_la_barra_y_no_la_caja(self):
        p, remotos = parametros(preparacion=1.0, miran=0.0, paciencia=1e6), np.r_[np.full(4, 1.0), np.full(8, 6.0), np.full(20, 1.0)]
        sin, con = jornada.simular(p, self.llegan, personal()), jornada.simular(p, self.llegan, personal(), remotos=remotos)
        for k in ("llegan", "pagan", "formados", "uso_caja"):
            np.testing.assert_allclose(con[k], sin[k])
        self.assertAlmostEqual(con["entregan"].sum() + con["quedan_pedidos"][0], con["pedidos"].sum() + remotos.sum(), places=6)
        self.assertGreater(con["espera_barra"][0, 4:12].mean(), sin["espera_barra"][0, 4:12].mean())
        cero = jornada.simular(p, self.llegan, personal(), remotos=np.zeros(B))
        np.testing.assert_array_equal(cero["pendientes"], sin["pendientes"])

    def test_con_dos_rutas_tambien_se_parece_a_eventos_discretos(self):
        remotos = self.llegan * 0.6
        m = dict(cobro=0.7, preparacion=0.6, puestos_barra=3, paciencia=15.0, miran=0.5, personas_grupo=1.5, pedidos=[0.7, 0.2, 0.1], remotos=remotos, pedidos_remotos=[0.5, 0.3, 0.2])
        dias = [eventos.resumen(*eventos.dia(m, self.llegan, personal(), np.random.default_rng(s)), B) for s in range(80)]
        s = jornada.simular(parametros(cobro=0.7, preparacion=0.6, paciencia=15.0), self.llegan, personal(), remotos=remotos * jornada.BLOQUE * 1.7)
        self.assertAlmostEqual(s["pagan"].sum() / np.mean([d["pagan"].sum() for d in dias]), 1, delta=0.07)
        self.assertAlmostEqual(s["uso_barra"][0, 4:12].mean(), 0.6 * (1.4 * s["pagan"][0, 4:12].sum() + 1.7 * remotos[4:12].sum() * jornada.BLOQUE) / 240, delta=0.05)

    def test_recupera_las_llegadas_que_produjeron_los_tickets(self):
        p = parametros()
        y = jornada.simular(p, self.llegan, personal())["pagan"][0]
        x, s = jornada.llegadas_que_explican(p, y, personal())
        self.assertLess(np.abs(s["pagan"][0] - y).max(), 0.3)
        self.assertAlmostEqual(x[0].sum() / self.llegan.sum(), 1, delta=0.03)


class Limitado:
    """Un negocio que solo puede dar lo indispensable: sin sensor, sin contar a los que se van y con un dueño que no acepta pruebas."""

    def __init__(self, semilla):
        self._c = casos.NegocioSintetico(semilla)
        self.negocio, self.preguntar = self._c.negocio, lambda clave: "no sé"

    def registros(self):
        return {**self._c.registros(), "entradas": None}

    def observar(self, fuente, dias=3):
        return None if fuente == "contar_salidas" else self._c.observar(fuente, dias)

    def probar(self, accion, personal, dias, alternar=True, contar=True):
        return None if alternar or accion.startswith("contratar") else self._c.probar(accion, personal, dias, alternar, contar)


@unittest.skipIf(np is None, "requiere numpy")
class Decidir(unittest.TestCase):
    def grupos(self, r):
        return decidir.grupos(np.array(r), np.ones(len(r), bool))

    def test_no_hacer_nada_gana_si_cambiar_no_se_justifica(self):
        J, g, si = np.array([[0.0, 5.0]] * 4), self.grupos(["caja"] * 4), np.ones(2, bool)
        self.assertEqual(decidir.mejor(J, g, si, tolera=10)[0], 0)
        self.assertEqual(decidir.mejor(J, g, si, tolera=1)[0], 1)

    def test_un_rival_raro_cuenta_igual_que_uno_frecuente(self):
        J = np.array([[0.0, 100.0]] * 95 + [[0.0, -300.0]] * 5)
        self.assertEqual(decidir.mejor(J, self.grupos(["caja"] * 95 + ["equipo"] * 5), np.ones(2, bool), tolera=1)[0], 0)

    def test_observar_va_antes_que_probar_y_nada_que_no_pague(self):
        f = lambda fuente, vale: {"fuente": fuente, "vale": vale}
        self.assertEqual(decidir.que_sigue([f("probar:contratar_caja", 9), f("contar_fila", 5)])["fuente"], "contar_fila")
        self.assertEqual(decidir.que_sigue([f("probar:contratar_caja", 9), f("contar_fila", -5)])["fuente"], "probar:contratar_caja")
        self.assertIsNone(decidir.que_sigue([f("probar:contratar_caja", -1), f("contar_fila", 0)]))

    def test_no_se_propone_dejar_un_puesto_vacio(self):
        n = {**casos.NegocioSintetico(8).negocio, "personal": {"caja": [1] * B, "barra": [1] * B}, "turno_movible": None}
        self.assertEqual(set(modelos.acciones(n)), {"nada", "contratar_caja", "contratar_barra"})

    def test_los_pesos_netos_cuentan_gasto_demora_y_aprendizaje(self):
        pesos = {"nada": 0, "contratar_caja": 100, "contratar_caja/novato": -50, "horario_caja": 80}
        self.assertEqual(medir.neto(pesos, [], "horario_caja", 0, 10), 800)
        self.assertEqual(medir.neto(pesos, [("nada", 3)], "horario_caja", 450, 10), 7 * 80 - 450)
        self.assertEqual(medir.neto(pesos, [("nada", 6), ("contratar_caja", 6)], "contratar_caja", 0, 40), 18 * -50 + 16 * 100)

    def test_solo_cuesta_deshacer_una_contratacion(self):
        n = {"costo_deshacer": 900}
        self.assertEqual([decidir.deshacer(a, n) for a in ("nada", "horario_caja", "contratar_caja")], [0, 0, 900])
        self.assertEqual(decidir.deshacer("contratar_caja", {}), 0)

    def test_no_tener_modelo_no_es_acertar_ni_dejar_todo_igual(self):
        r = {"plazo": 78, "aceptables": ["nada"], "neto": {"78": {"lo_mejor": 0}}, "pesos": {"nada": 0}, "costo_turno": 300}
        self.assertEqual(medir.nota(r, "sin_modelo", None), "sin_modelo")
        self.assertEqual(medir.nota(r, "falta_evidencia", "nada"), "falta_evidencia")
        self.assertEqual(medir.nota(r, "conviene_mantener", "nada"), "exacta")


@unittest.skipIf(np is None, "requiere numpy")
class Ciclo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.caso = casos.NegocioSintetico(8)
        cls.x = investigar.hasta_proyectar(cls.caso, 8)

    def test_la_cuenta_descarta_contratar_si_ni_el_techo_paga(self):
        n = {**self.caso.negocio, "costo_turno": 1e5}
        self.assertIsNotNone(cuenta.cuenta_rapida(n, self.caso.registros())["cierra"])
        self.assertIsNone(cuenta.cuenta_rapida(self.caso.negocio, self.caso.registros())["cierra"])

    def test_el_recorrido_guarda_cada_paso(self):
        pasos = [d["paso"] for d in self.x.diario]
        self.assertEqual(pasos[:3], ["pregunta", "cuenta_rapida", "modelos_en_pie"])
        self.assertEqual(pasos[-1], "proyeccion_fijada")
        json.dumps(self.x.diario)
        for q in self.x.estado().values():
            self.assertTrue(q["cae_si"])

    def test_la_verdad_no_llega_a_la_investigacion(self):
        texto = json.dumps(self.x.diario) + json.dumps(investigar._limpio(self.x.negocio))
        for clave in ("situacion", "paciencia", "miran_", "se_asoman", "_cabe"):
            self.assertNotIn(f'"{clave}"', texto)

    def test_la_huella_cambia_si_se_toca_la_proyeccion(self):
        p = dict(self.x.proyeccion)
        antes = investigar.huella(p)
        p["accion"] = "otra"
        self.assertNotEqual(antes, investigar.huella(p))

    def test_los_pedidos_pueden_acumularse_un_rato_en_la_barra(self):
        """Caso 529: con 2.28 minutos por pedido, la barra no saca en cada cuarto de hora todo lo que se cobra, y aun así hay modelos."""
        c = casos.NegocioSintetico(529)
        x = investigar.Investigacion(c, 529)
        x.empezar()
        x.usar("cronometrar")
        self.assertTrue(x.hay_modelo)
        self.assertIn("barra", x.en_pie())

    def test_sin_modelo_lo_dice_y_no_recomienda(self):
        x = investigar.Investigacion(self.caso, 8)
        x.empezar()
        x.aprende(investigar.Evidencia("algo imposible", lambda c: np.full(len(c), 5.0)))
        d = x.recomienda()
        self.assertEqual((d["conclusion"], d["accion"]), ("sin_modelo", None))
        self.assertIn("algo imposible", d["no_cuadra"])
        x.buscar_evidencia()
        x.proyectar()
        texto = informe.escribe(x.diario, x.proyeccion, False)
        self.assertIn("No tengo un modelo que permita decidir", texto)
        self.assertNotIn("Conviene mantener", texto)

    def test_lo_que_cae_al_comparar_ya_no_sigue_en_pie(self):
        x = investigar.hasta_proyectar(casos.NegocioSintetico(0), 0)
        x.avanzar()
        c = next(d for d in x.diario if d["paso"] == "comparacion")
        caen = {k for k, q in c["por_rival"].items() if q["queda"] == "cae"}
        self.assertTrue(caen)
        self.assertFalse(caen & set(x.en_pie()))

    def test_un_resultado_que_nadie_esperaba_no_deja_en_pie_lo_que_no_lo_reproduce(self):
        class Raro(casos.NegocioSintetico):
            def probar(self, *a, **k):
                return [{**d, "tickets_pico": d["tickets_pico"] + 500} for d in super().probar(*a, **k)]
        x = investigar.hasta_proyectar(Raro(0), 0)
        aplicada = x.plan["accion"]
        x.avanzar()
        self.assertTrue(next(d for d in x.diario if d["paso"] == "comparacion")["sorprende_a_todas"])
        self.assertEqual((x.decision["conclusion"], x.decision["accion"], x.decision["dejar_puesto"]), ("sin_modelo", None, aplicada))
        self.assertIn("déjalo puesto", informe.escribe(x.diario, x.proyeccion, False))

    def test_sigue_con_lo_minimo_del_contrato(self):
        x = investigar.hasta_proyectar(Limitado(522), 522)
        vueltas = 0
        while x.plan and vueltas < 8:
            x.avanzar()
            vueltas += 1
            informe.escribe(x.diario, x.proyeccion, bool(x.plan))
        self.assertIsNone(x.plan)
        self.assertIn("cambio_no_aceptado", [d["paso"] for d in x.diario])


if __name__ == "__main__":
    unittest.main()
