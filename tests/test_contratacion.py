import json
import unittest
from unittest import mock

try:
    import numpy as np
    from prototipos.contratacion import casos, clientes, cuenta, decidir, eventos, informe, investigar, jornada, medir, modelos, revision
    from prototipos.inferencia import piezas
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

    def test_desistimiento_y_abandono_no_son_excluyentes_y_conservan_grupos(self):
        s = jornada.simular(parametros(cobro=1.6, miran=1.0, paciencia=8.0), self.llegan, personal())
        t = {k: s[k].sum() for k in ("llegan", "no_entran", "abandonan", "pagan")}
        self.assertGreater(t["no_entran"], 0.0)
        self.assertGreater(t["abandonan"], 0.0, "mirar desde la puerta no impide abandonar si se entra a una fila larga")
        self.assertAlmostEqual(t["llegan"], t["no_entran"] + t["abandonan"] + t["pagan"] + s["quedan_grupos"][0], places=6)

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

    def test_barra_paralela_reduce_espera_en_tickets_multibebida(self):
        """Con tickets de 2 artículos y carga moderada, pasar de 1 a 2 baristas baja minutos_pico >= 0.7 min y coincide con eventos.dia()."""
        llegan = np.r_[np.full(4, 0.06), np.full(8, 0.11), np.full(20, 0.06)]
        pico = np.r_[np.zeros(4, bool), np.ones(8, bool), np.zeros(20, bool)]
        p = parametros(cobro=0.8, preparacion=1.8, puestos_barra=3.0, paciencia=30.0, miran=0.0, pedidos_grupo=2.0)
        neg = {"lote": 2.0, "pendientes_sin_empezar": True, "escala_pendientes": 2.0}
        r1 = modelos._resume(jornada.simular(p, llegan, personal(caja=1, barra=1), lote=2.0), pico, neg, p)
        r2 = modelos._resume(jornada.simular(p, llegan, personal(caja=1, barra=2), lote=2.0), pico, neg, p)
        self.assertLess(r1["en_cola"][0], 0.4)
        self.assertGreaterEqual(r1["minutos_pico"][0] - r2["minutos_pico"][0], 0.7)
        self.assertLess(r2["minutos_pico"][0], 0.8 + 2.0 * 1.8)
        # Contraste directo contra eventos discretos (2 artículos por ticket, cv=0.5)
        m = dict(cobro=0.8, preparacion=1.8, puestos_barra=3, paciencia=30.0, miran=0.0, personas_grupo=1.0, pedidos=[0.0, 1.0])
        for b, res in ((1, r1), (2, r2)):
            ws = []
            for seed in range(60):
                grupos, _ = eventos.dia(m, llegan, personal(caja=1, barra=b), np.random.default_rng(seed))
                ws.extend(g["entregado"] - g["t"] for g in grupos if g["estado"] == "listo" and 60 <= g["t"] < 180)
            self.assertAlmostEqual(res["minutos_pico"][0] / np.mean(ws), 1.0, delta=0.10)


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

    def test_actualizacion_bayesiana_es_invariante_ante_ruido_puro(self):
        """Añadir una señal sin información (misma media y desvío para todos) no cambia ni la acción ni el pago esperado."""
        J = np.array([[0.0, 20000.0]] * 20 + [[0.0, -15000.0]] * 40)
        g = self.grupos(["barra"] * 20 + ["equipo"] * 40)
        log_p0 = decidir._log_prior(g, len(J))
        permitidas = np.ones(2, bool)
        a0 = decidir._elige_bayes(log_p0, J, permitidas)
        cols_ruido = [(np.zeros(len(J)), np.ones(len(J)))]
        for y in (-3.0, 0.0, 4.2):
            post = log_p0 + decidir._log_verosimilitud(cols_ruido, [y])
            self.assertEqual(decidir._elige_bayes(post, J, permitidas), a0)

    def test_valor_bruto_de_informacion_no_es_negativo_en_rival_puntual_vs_difuso(self):
        """Replica el fallo de 2031 (equipo puntual en 0 vs barra difuso con cola alta): con Bayes exacto, añadir medidas no empeora."""
        rng = np.random.default_rng(7)
        n_b, n_e = 60, 100
        N = n_b + n_e
        # barra difuso: algunos candidatos moderados (+2k) y cola alta (+35k); equipo puntual (-16k)
        J_b = np.concatenate([np.full(40, 2000.0), np.full(20, 35000.0)])
        J = np.column_stack([np.zeros(N), np.concatenate([J_b, np.full(n_e, -16000.0)])])
        g = self.grupos(["barra"] * n_b + ["equipo"] * n_e)
        log_p0 = decidir._log_prior(g, N)
        permitidas = np.ones(2, bool)
        # Medida 1 (tickets): ruidosa y poco informativa; medidas 2..4 (cola): equipo=0 puntual, barra=-1.0..-0.2
        d1 = np.concatenate([np.linspace(1.0, 3.0, n_b), np.zeros(n_e)])
        s1 = np.full(N, 2.5)
        d_extra = [np.concatenate([np.linspace(-0.2, -1.5, n_b), np.zeros(n_e)]) for _ in range(3)]
        s_extra = [np.full(N, 0.35) for _ in range(3)]
        ve_solo = [(d1, s1)]
        ve_con = [(d1, s1), *zip(d_extra, s_extra)]
        ideal = J.max(1)
        reg_solo, reg_con = [], []
        for m in g:
            idx = np.flatnonzero(m)
            eps = rng.normal(size=(len(idx), 4))
            rs, rc = [], []
            for j, e in zip(idx, eps):
                y_con = [d[j] + ek * s[j] for (d, s), ek in zip(ve_con, e)]
                a_s = decidir._elige_bayes(log_p0 + decidir._log_verosimilitud(ve_solo, y_con[:1]), J, permitidas)
                a_c = decidir._elige_bayes(log_p0 + decidir._log_verosimilitud(ve_con, y_con), J, permitidas)
                rs.append(ideal[j] - J[j, a_s])
                rc.append(ideal[j] - J[j, a_c])
            reg_solo.append(np.mean(rs))
            reg_con.append(np.mean(rc))
        self.assertGreaterEqual(np.mean(reg_solo) - np.mean(reg_con), 0.0)
        self.assertGreater(np.mean(reg_solo) - np.mean(reg_con), 1000.0)

    def test_cuantos_contar_elige_ventana_breve_si_supera_a_la_larga(self):
        """Si contar 3 días tiene valor neto positivo y 6 días negativo, elige 3 días en vez de apagar el conteo."""
        x = investigar.Investigacion(casos.NegocioSintetico(8), 8)
        x.negocio["contar_al_seguir"] = True
        x.contado = {"formados": 0.5, "pendientes": 0.8, "dias": 3}
        x.acciones, x.permitidas, x.decision = ["nada", "contratar_barra"], np.ones(2, bool), {"depende_de": []}
        x.c, x.n_con, x.n_sin = mock.MagicMock(), 24, 36
        falso_vdc = lambda *a, **k: 600.0 if a[7][0] == investigar.DIAS_COMPROBAR else -50.0
        with mock.patch.object(decidir, "valor_de_contar", side_effect=falso_vdc):
            self.assertEqual(x._cuantos_contar("contratar_barra"), investigar.DIAS_COMPROBAR)

    def test_regla_delta_rechaza_mezcla_50_50_y_acepta_barra_95_con_perdida_en_q0(self):
        """Reemplaza prueba credal legada (§3.2): D(a; W) <= L_max rechaza 50% equipo/sin_perdida y acepta 95% barra aunque q=0 pierda 0.45 turnos/día."""
        c_turno, H0 = 300.0, 78
        l_max = decidir.BETA_RIESGO * c_turno * H0           # 0.20 * 300 * 78 = 4,680
        eps = decidir.EPS_CIERRE_TURNOS * c_turno            # 450
        permitidas = np.ones(2, bool)
        # 2 partículas operativas (0: barra, 1: equipo/sin_perdida) x Q=9 nodos (w_0=1/3, w_1..8=1/12)
        pesos_q = clientes.PESOS_Q
        # En barra: q=0 pierde 0.45 turnos/día (-10,530); q=1..8 ganan +25,000. En equipo: todos pierden 1 turno/día (-23,400)
        J = np.zeros((2, 9, 2), float)
        J[0, 0, 1] = -0.45 * c_turno * H0
        J[0, 1:, 1] = 25000.0
        J[1, :, 1] = -1.0 * c_turno * H0
        # 1. Mezcla 50 % barra / 50 % equipo -> D > L_max -> elige "nada"
        W_50 = np.vstack([0.50 * pesos_q, 0.50 * pesos_q])
        a50, G50, D50 = decidir.delta(J, W_50, permitidas, l_max, eps)
        self.assertEqual(a50, 0)
        self.assertGreater(D50[1], l_max)
        # 2. Barra 95 % / equipo 5 % -> D = 0.05*23400 + 0.95*(1/3)*10530 = 4,504.5 <= 4,680 y G > 0 -> acepta contratar
        W_95 = np.vstack([0.95 * pesos_q, 0.05 * pesos_q])
        a95, G95, D95 = decidir.delta(J, W_95, permitidas, l_max, eps)
        self.assertEqual(a95, 1)
        self.assertLessEqual(D95[1], l_max)
        self.assertGreater(G95[1], eps)

    def test_ausencia_de_paradoja_oracular(self):
        """Si contratar_4h es elegida por delta frente a 'nada', agregar contratar_8h de alta varianza nunca revierte a 'nada'."""
        c_turno, H0 = 300.0, 78
        l_max = decidir.BETA_RIESGO * c_turno * H0
        eps = decidir.EPS_CIERRE_TURNOS * c_turno
        W = np.array([0.5, 0.5], float)
        # Menú 1: [nada, contratar_4h] -> contratar_4h gana +12,000 con D=0 <= L_max
        J_2 = np.array([[0.0, 10000.0], [0.0, 14000.0]])
        a_2, _, _ = decidir.delta(J_2, W, np.ones(2, bool), l_max, eps)
        self.assertEqual(a_2, 1)
        # Menú 2: agregar contratar_8h con varianza extrema (+100,000 / -80,000 -> D = 40,000 >> L_max)
        J_3 = np.column_stack([J_2, np.array([100000.0, -80000.0])])
        a_3, _, _ = decidir.delta(J_3, W, np.ones(3, bool), l_max, eps)
        self.assertNotEqual(a_3, 0, "agregar una opción riesgosa nunca debe revertir a 'nada'")
        self.assertEqual(a_3, 1)

    def test_valor_de_investigar_evalua_todas_las_acciones_permitidas(self):
        """La mejor acción económica en media no es necesariamente el mejor experimento: todas las permitidas se evalúan."""
        x = investigar.Investigacion(casos.NegocioSintetico(8), 8)
        x.empezar()
        c, n = x.c, x.negocio
        # Dos opciones de barra permitidas: una más barata (4 h) y otra más cara (6 h) con mayor ganancia media si barra es cierta
        bar_base = n["personal"]["barra"]
        pico = np.array(n["pico"], bool)
        n["opciones"] = {
            "contratar_barra_4h": {"personal": {**n["personal"], "barra_nuevo": pico.astype(float)}, "costo": n["costo_turno"]},
            "contratar_barra_6h": {"personal": {**n["personal"], "barra_nuevo": pico.astype(float)}, "costo": 1.5 * n["costo_turno"]},
        }
        c.personal = modelos.acciones(n)
        acciones = ["nada", "contratar_barra_4h", "contratar_barra_6h"]
        permitidas = np.ones(len(acciones), bool)
        filas = decidir.valor_de_investigar(c, n, 75, acciones, permitidas, np.random.default_rng(1),
                                            usadas=("contar_fila", "contar_salidas", "cronometrar"), por_rival=10)
        fuentes = {f["fuente"] for f in filas}
        self.assertIn("probar:contratar_barra_4h", fuentes)
        self.assertIn("probar:contratar_barra_6h", fuentes)
        # Cuando ambas enseñan igual, la prueba de 4 h debe valer más por ser más barata
        por_nombre = {f["fuente"]: f["vale"] for f in filas}
        self.assertGreater(por_nombre["probar:contratar_barra_4h"], por_nombre["probar:contratar_barra_6h"])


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
        caso = casos.NegocioSintetico(8)
        caso._cabe = "no sé"
        caso.negocio["contar_al_seguir"] = True
        x = investigar.hasta_proyectar(caso, 8)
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
        x = investigar.hasta_proyectar(Limitado(521), 521)
        vueltas = 0
        while x.plan and vueltas < 8:
            x.avanzar()
            vueltas += 1
            informe.escribe(x.diario, x.proyeccion, bool(x.plan))
        self.assertIsNone(x.plan)
        self.assertIn("cambio_no_aceptado", [d["paso"] for d in x.diario])


@unittest.skipIf(np is None, "requiere numpy")
class ElBucleEntraEnLaDecision(unittest.TestCase):
    """El error de 1e3a194: Buffalo calculaba que los clientes que vuelven podían invertir la decisión y no lo usaba para decidir."""

    @classmethod
    def setUpClass(cls):
        cls.x = x = investigar.Investigacion(casos.NegocioSintetico(1), 1)
        x.empezar()
        c, a = x.c, "contratar_barra"
        # negocios donde contratar baja la espera pero, con los clientes de hoy, no paga; y donde la espera sí aleja a la gente
        inmediato, baja = c.valor(a), np.log(c.efecto(a)["minutos"] / c.base["minutos"])
        cls.cuales = np.flatnonzero((c.rival() == "barra") & (inmediato < -0.35 * x.negocio["costo_turno"]) & (baja < -0.15))
        assert len(cls.cuales) >= 5, "el negocio de la prueba ya no sirve: hay que elegir otro"
        c.quedan(cls.cuales)
        c.distancia = np.zeros(len(c))
        x.acciones = ["nada", a]

    def decide(self, sensibilidad):
        c = self.x.c
        c.reaccion = {**c.reaccion, clientes.SENSIBLE: np.full(len(c), sensibilidad), clientes.TASA: np.zeros(len(c)), "permanencia": np.full(len(c), 80.0), "esp_retardo": np.full(len(c), 10.0)}
        c._olvida()
        self.x.decision = self.x.recomienda()
        self.x.cierra()
        return self.x.decision

    def test_la_decision_cambia_si_la_espera_aleja_a_los_clientes(self):
        self.assertEqual(self.decide(0.0)["accion"], "nada")
        self.assertEqual(self.decide(4.0)["accion"], "contratar_barra")

    def test_si_alguien_desconecta_el_bucle_esta_prueba_se_entera(self):
        """Comprueba la prueba anterior: con el bucle desconectado, la decisión ya no depende de los clientes."""
        apagada = lambda c, a, dias, reaccion=None, encendidas=None, sigue=clientes.trayectoria: sigue(c, a, dias, {clientes.SENSIBLE: np.zeros(len(c))})
        with mock.patch.object(clientes, "trayectoria", apagada):
            self.assertEqual(self.decide(4.0)["accion"], "nada")

    def test_no_se_dice_en_firme_que_nada_compensa_si_una_pieza_lo_cambiaria(self):
        d = self.decide(0.0)
        self.assertEqual(d["conclusion"], "falta_evidencia")
        self.assertFalse(d["alcanza_para_decidir"])
        q = next(q for q in d["depende_de"] if q["de"] == "espera_aleja")
        self.assertEqual((q["resultado"], q["convendria"]), (revision.CAMBIA, "contratar_barra"))
        self.assertGreater(q["desde"]["tickets_de_mas_al_final"], 0)
        texto = informe._respuesta(d, None, {**informe.HACER, **self.x.diario[0]["opciones"]})
        self.assertIn("cuánto aleja la espera", texto)

    def test_ninguna_pieza_se_queda_fuera_en_silencio(self):
        self.assertEqual({q["pieza"] for q in self.decide(0.0)["piezas"]}, set(piezas.NOMBRES))
        self.assertTrue(all(q["por_que"] and q["resultado"] for q in self.x.decision["piezas"]))
        iguales = lambda c, p, acciones, *resto: ((0, [0, 0]), [(e, (0, [0, 0])) for e in revision.ESCALERA])
        with mock.patch.object(revision, "_prueba", iguales):
            self.assertEqual(self.decide(0.0)["conclusion"], "nada_compensa")
            # una pieza de la biblioteca que nadie ha revisado para esta pregunta
            with mock.patch.dict(revision.TRATO):
                del revision.TRATO["fatiga"]
                d = self.decide(0.0)
        self.assertEqual((d["conclusion"], d["depende_de"][0]["resultado"]), ("falta_evidencia", revision.NO_SE_PUDO))

    def test_una_pieza_que_falla_al_encenderse_tambien_bloquea(self):
        with mock.patch.object(revision, "_prueba", side_effect=ValueError("sin datos")):
            d = self.decide(0.0)
        self.assertEqual(d["conclusion"], "falta_evidencia")
        self.assertIn(revision.NO_SE_PUDO, [q["resultado"] for q in d["depende_de"]])

    def test_lo_que_se_deja_fuera_de_verdad_no_lo_mueve_la_espera(self):
        """Con una sola de esas piezas encendida, bajar la espera no cambia a los clientes, al personal ni las visitas."""
        for p in piezas.BIBLIOTECA:
            if revision.TRATO[p.nombre][0] != revision.NO_LA_MUEVE:
                continue
            X = np.array([[q.neutro for q in piezas.PARAMETROS]])
            for q in p.parametros:
                X[0, piezas.INDICE[q.nombre]] = 0.7 * q.maximo if not q.fraccion else 5
            con, sin = (piezas.simular(X, {}, 60, lambda t, x, m=m: {"espera": m}) for m in (0.6, 1.0))
            for k in ("visitas", "compras", "personal", "clientes_activos"):
                np.testing.assert_allclose(con[k], sin[k], err_msg=p.nombre)

    def test_sin_cambio_el_negocio_sigue_como_en_los_registros(self):
        c = self.x.c
        q = clientes.trayectoria(c, "nada", 78)
        np.testing.assert_allclose(q["clientes"], 1, atol=1e-6)
        base_tk = c.base["tickets_dia"][:, None] if q["tickets_dia"].ndim == 3 else c.base["tickets_dia"]
        np.testing.assert_allclose(q["tickets_dia"][..., -1], np.broadcast_to(base_tk, q["tickets_dia"][..., -1].shape), rtol=1e-6)

    def test_unas_semanas_sin_ventas_de_mas_no_adelantan_la_revision_acordada(self):
        x, caro = self.x, np.array([1e6, 0.0])            # quitarlo podría costar mucho
        with mock.patch.multiple(x, puesto="contratar_barra", agenda=[("contratar_barra", 20)], acordado={"accion": "contratar_barra", "dia": 36, "tickets_de_mas_por_dia": 3.0},
                                 visto={"tickets_pico": -2.0, "pendientes": -0.4}):
            self.assertTrue(x._espera_revision(caro))
            self.assertFalse(x._espera_revision(np.zeros(2)), "quitarlo ya no cuesta nada")
            self.assertTrue(x._espera_revision(np.array([0.0, 1e6]), 1), "tampoco se cambia por otra opción antes de ese día")
            x.visto["pendientes"] = 0.1
            self.assertFalse(x._espera_revision(caro), "la espera no bajó: no hay clientes que esperar")
            x.visto["pendientes"] = -0.4
            x.agenda = [("contratar_barra", 36)]
            self.assertFalse(x._espera_revision(caro), "ya llegó el día")

    def test_no_se_espera_a_la_revision_si_nada_podria_cambiar_la_decision(self):
        x = self.x
        self.decide(0.0)
        for cambia, accion in ((True, "contratar_barra"), (False, "nada")):
            fila = {"pieza": "espera_aleja", "trato": revision.DENTRO, "por_que": "prueba", "resultado": revision.CAMBIA if cambia else revision.NO_CAMBIA, "convendria": "contratar_barra", "desde": {"valor": 1}}
            with mock.patch.multiple(x, puesto="contratar_barra", agenda=[("contratar_barra", 20)], acordado={"accion": "contratar_barra", "dia": 36, "tickets_de_mas_por_dia": 3.0}, visto={"pendientes": -0.4}), \
                    mock.patch.object(revision, "piezas", lambda *_: [fila]), mock.patch.object(investigar.Investigacion, "tolera", -1.0), mock.patch.object(investigar.Investigacion, "quienes_miran", lambda s: None), \
                    mock.patch.dict(x.cuenta, pico_segunda_mitad_contra_primera={"fuera_de_lo_habitual": False}):
                x.decision = x.recomienda()
                self.assertTrue(x.decision["sostiene_hasta_revisar"])
                x.cierra()
            self.assertEqual(x.decision["accion"], accion)

    def test_solo_la_revision_puede_cerrar_en_firme(self):
        self.x.decision = self.x.recomienda()
        self.assertNotIn(self.x.decision["conclusion"], ("nada_compensa", "conviene_mantener"))

    def test_no_se_sostiene_si_faltan_dias_de_sesion_o_conteo_de_espera(self):
        x, caro = self.x, np.array([1e6, 0.0])
        with mock.patch.multiple(x, puesto="contratar_barra", agenda=[("contratar_barra", 21)], acordado={"accion": "contratar_barra", "dia": 24, "tickets_de_mas_por_dia": 3.0},
                                 visto={"tickets_pico": -1.0}):
            self.assertFalse(x._espera_revision(caro), "sin conteo de espera no debe sostener a ciegas")
            x.visto["pendientes"] = -0.3
            with mock.patch.object(investigar.Investigacion, "limites", {"dias": 0, "avances": 2, "fuentes": []}):
                self.assertFalse(x._espera_revision(caro), "no quedan días para llegar a la revisión acordada")
            with mock.patch.object(investigar.Investigacion, "limites", {"dias": 10, "avances": 0, "fuentes": []}):
                self.assertFalse(x._espera_revision(caro), "no quedan avances para llegar a la revisión acordada")
            with mock.patch.object(investigar.Investigacion, "limites", {"dias": 3, "avances": 1, "fuentes": []}):
                self.assertTrue(x._espera_revision(caro), "con días y avances suficientes sí sostiene hasta revisar")

    def test_vale_cuenta_el_plazo_completo(self):
        c = self.x.c
        np.testing.assert_allclose(decidir.vale(c, self.x.acciones, 78), decidir.total(c, self.x.acciones, 78))

    def test_no_recomienda_cambiar_en_firme_si_podria_perder_supera_tolera(self):
        x = self.x
        hacer = {**informe.HACER, **x.diario[0]["opciones"]}
        base_dec = {"conclusion": "cambiar", "accion": "contratar_barra", "alcanza_para_decidir": False,
                    "podria_perder": 5000, "plazo_dias": 54, "tabla": {}, "sostiene_hasta_revisar": False,
                    "hoy_dirian": None, "perderia_hoy": None}
        # 1. Sin aplicar todavía: baja a falta_evidencia, pero mantiene accion para poder probar
        with mock.patch.multiple(x, puesto="nada", visto={}, decision=dict(base_dec)), \
                mock.patch.object(investigar.Investigacion, "tolera", 3000.0), \
                mock.patch.object(revision, "piezas", lambda *_: []), \
                mock.patch.object(investigar.Investigacion, "quienes_miran", lambda s: None), \
                mock.patch.dict(x.cuenta, pico_segunda_mitad_contra_primera={"fuera_de_lo_habitual": False}):
            x.cierra()
            self.assertEqual((x.decision["conclusion"], x.decision["accion"]), ("falta_evidencia", "contratar_barra"))
            self.assertNotIn("dejar_puesto", x.decision)
            self.assertIn("Todavía no alcanza para recomendar en firme", informe._respuesta(x.decision, None, hacer))
        # 2. Ya aplicado y pagando su costo diario: falta_evidencia en firme, pero marca dejar_puesto provisional
        with mock.patch.multiple(x, puesto="contratar_barra", visto={"tickets_pico": 50.0}, decision=dict(base_dec)), \
                mock.patch.object(investigar.Investigacion, "tolera", 3000.0), \
                mock.patch.object(revision, "piezas", lambda *_: []), \
                mock.patch.object(investigar.Investigacion, "quienes_miran", lambda s: None), \
                mock.patch.dict(x.cuenta, pico_segunda_mitad_contra_primera={"fuera_de_lo_habitual": False}):
            x.cierra()
            self.assertEqual((x.decision["conclusion"], x.decision["dejar_puesto"]), ("falta_evidencia", "contratar_barra"))
            self.assertIn("provisional", informe._respuesta(x.decision, None, hacer))
        # 3. Ya aplicado y perdiendo dinero: falta_evidencia y dejar_puesto=None
        with mock.patch.multiple(x, puesto="contratar_barra", visto={"tickets_pico": 0.0}, decision=dict(base_dec)), \
                mock.patch.object(investigar.Investigacion, "tolera", 3000.0), \
                mock.patch.object(revision, "piezas", lambda *_: []), \
                mock.patch.object(investigar.Investigacion, "quienes_miran", lambda s: None), \
                mock.patch.dict(x.cuenta, pico_segunda_mitad_contra_primera={"fuera_de_lo_habitual": False}):
            x.cierra()
            self.assertEqual((x.decision["conclusion"], x.decision["dejar_puesto"]), ("falta_evidencia", None))

    def test_si_recomienda_cambiar_cuando_es_firme_aunque_falten_quienes_miran(self):
        x = self.x
        base_dec = {"conclusion": "cambiar", "accion": "contratar_barra", "alcanza_para_decidir": False,
                    "podria_perder": 500, "plazo_dias": 54, "tabla": {}, "sostiene_hasta_revisar": False,
                    "hoy_dirian": None, "perderia_hoy": None}
        qm_entry = {"paso": "quienes_miran", "cambia": True, "si_ninguno_comprara": "nada",
                    "umbrales": [{"por_debajo": "nada", "por_encima": "contratar_barra"}]}
        with mock.patch.multiple(x, puesto="contratar_barra", decision=dict(base_dec)), \
                mock.patch.object(investigar.Investigacion, "tolera", 3000.0), \
                mock.patch.object(revision, "piezas", lambda *_: []), \
                mock.patch.object(investigar.Investigacion, "quienes_miran", lambda s: s.diario.append(qm_entry)), \
                mock.patch.dict(x.cuenta, pico_segunda_mitad_contra_primera={"fuera_de_lo_habitual": False}):
            x.cierra()
            self.assertEqual(x.decision["conclusion"], "cambiar")
            self.assertFalse(x.decision["alcanza_para_decidir"])

    def test_una_pieza_que_rompe_la_firmeza_impide_cerrar_aunque_no_gane_otra_por_margen(self):
        """Caso 2027: peor[nada] salta de 1,700 a 23,700 (> tolera), pero peor[contratar]=23,600; no puede salir nada_compensa en firme."""
        hacer = {**informe.HACER, **self.x.diario[0]["opciones"]}

        def empate_caro(c, pieza, acciones, *resto):
            if pieza != "espera_aleja":
                return (0, [1000.0, 20000.0]), [(e, (0, [1000.0, 20000.0])) for e in revision.ESCALERA]
            # En e=0.5 sigue prefiriendo nada pero ya rebasa tolera; en e=1.0 cambia por 100 pesos (< tolera)
            pasos = [(e, (0, [1700.0, 23000.0]) if e < 0.5 else (0, [12000.0, 23300.0]) if e < 1.0 else (1, [23700.0, 23600.0])) for e in revision.ESCALERA]
            return (0, [1700.0, 23000.0]), pasos

        with mock.patch.object(revision, "_prueba", empate_caro):
            d = self.decide(0.0)
        self.assertEqual(d["conclusion"], "falta_evidencia")
        self.assertFalse(d["alcanza_para_decidir"])
        q = next(q for q in d["depende_de"] if q["de"] == "espera_aleja")
        self.assertEqual(q["resultado"], revision.IMPIDE_CERRAR)
        self.assertEqual(q["convendria"], "contratar_barra")
        self.assertIn("no permite cerrar en firme", "\n".join(informe._que_la_movio(d, hacer)))
        self.assertIn("Impide cerrar", "\n".join(informe._piezas(d, hacer)))

    def test_pieza_que_no_mueve_un_riesgo_previo_no_se_culpa_como_impide_cerrar(self):
        """Si una pieza SE_ENCIENDE deja igual un arrepentimiento ya alto, sigue siendo NO_CAMBIA."""
        plano = lambda c, p, acciones, *resto: ((0, [12000.0, 20000.0]), [(e, (0, [12000.0, 20000.0])) for e in revision.ESCALERA])
        with mock.patch.object(revision, "_prueba", plano):
            filas = revision.piezas(self.x.c, self.x.acciones, 75, {}, lambda J: (0, [0.0, 0.0]), 0, 5000.0)
        for nombre in ("fatiga", "encargado_ajusta"):
            fila = next(q for q in filas if q["pieza"] == nombre)
            self.assertEqual(fila["resultado"], revision.NO_CAMBIA)

    def test_recomienda_cambiar_con_etapas_y_alcanza_falso_si_depende_de_espera_aleja(self):
        """Reemplaza prueba legada (§3.2): si cambiar es firme (D <= L_max) pero depende de espera_aleja, mantiene cambiar con etapas y alcanza_para_decidir=False."""
        x = self.x
        base_dec = {"conclusion": "cambiar", "accion": "contratar_barra", "alcanza_para_decidir": False,
                    "podria_perder": 500, "plazo_dias": 54, "tabla": {}, "sostiene_hasta_revisar": False,
                    "hoy_dirian": None, "perderia_hoy": None}
        fila = {"pieza": "espera_aleja", "trato": revision.DENTRO, "por_que": "prueba",
                "resultado": revision.CAMBIA, "convendria": "nada", "desde": {"valor": 0.0}}
        with mock.patch.multiple(x, create=True, puesto="contratar_barra", visto={"tickets_pico": 1.0}, decision=dict(base_dec)), \
                mock.patch.object(investigar.Investigacion, "tolera", 3000.0), \
                mock.patch.object(revision, "piezas", lambda *a, **k: [fila]), \
                mock.patch.object(investigar.Investigacion, "quienes_miran", lambda s: None), \
                mock.patch.dict(x.cuenta, pico_segunda_mitad_contra_primera={"fuera_de_lo_habitual": False}):
            x.cierra()
            self.assertEqual(x.decision["conclusion"], "cambiar")
            self.assertFalse(x.decision["alcanza_para_decidir"])
            self.assertIn("espera_aleja", [q["de"] for q in x.decision["depende_de"]])
            self.assertIsNotNone(x.decision.get("etapas"))

    def test_proyectar_no_ejecuta_sin_decision_firme_ni_prueba_autorizada(self):
        """Caso 3037/3009: si falta evidencia y no se autorizó prueba, proyectar() no despliega un cambio continuo."""
        x = self.x
        base_dec = {"conclusion": "falta_evidencia", "accion": "contratar_barra", "alcanza_para_decidir": False,
                    "podria_perder": 9000, "plazo_dias": 75, "tabla": {}, "depende_de": [], "piezas": []}
        # 1. falta_evidencia sin prueba autorizada -> no ejecuta nada
        with mock.patch.multiple(x, create=True, decision=dict(base_dec), prueba=None):
            x.proyectar()
            self.assertIsNone(x.plan)
        # 2. falta_evidencia CON prueba autorizada -> ejecuta la prueba alternada
        with mock.patch.multiple(x, create=True, decision=dict(base_dec), prueba="contratar_barra"):
            x.proyectar()
            self.assertIsNotNone(x.plan)
            self.assertTrue(x.plan["alternar"])
            self.assertEqual(x.plan["accion"], "contratar_barra")
        # 3. cambiar en firme sin prueba -> ejecuta el cambio continuo con seguimiento
        firme_dec = {**base_dec, "conclusion": "cambiar", "podria_perder": 100}
        with mock.patch.multiple(x, create=True, decision=firme_dec, prueba=None):
            x.proyectar()
            self.assertIsNotNone(x.plan)
            self.assertFalse(x.plan["alternar"])
            self.assertEqual(x.plan["accion"], "contratar_barra")

    def test_cohortes_pico_y_resto_no_diluyen_retorno_en_horas_valle(self):
        """Cuando el refuerzo cubre solo el pico, el retorno se concentra en el pico sin inflar artificialmente el valle."""
        c = self.x.c
        a = "contratar_barra_solo_pico"
        c.personal[a] = {**c.personal["nada"], "barra_nuevo": c.pico.astype(float)}
        try:
            reac = {clientes.SENSIBLE: np.full(len(c), 4.0), clientes.TASA: np.zeros(len(c)), "permanencia": np.full(len(c), 60.0), "esp_retardo": np.full(len(c), 10.0)}
            q = clientes.trayectoria(c, a, 60, reaccion=reac)
            rel_pico = ((q["pagan"][:, -1] - c.base["pagan"]) / np.maximum(c.base["pagan"], 1e-6)).mean()
            rel_resto = (((q["tickets_dia"][:, -1] - q["pagan"][:, -1]) - c.base["tickets_resto"]) / np.maximum(c.base["tickets_resto"], 1e-6)).mean()
            self.assertGreater(rel_pico, 0.15, "la cohorte del pico debe crecer al bajar su espera")
            self.assertGreater(rel_pico, 2.0 * max(rel_resto, 0.0), "el retorno del pico supera con claridad al arrastre hacia el resto del día")
        finally:
            c.personal.pop(a, None)
            c._curva.pop(a, None)
            c._efecto.pop((a, False), None)
            c._efecto.pop((a, True), None)

    def test_continuidad_semigrupo_28d_igual_12d_mas_16d(self):
        """Simular 28 días continuos de una acción coincide exactamente con 12 días + 16 días desde estado_final, y coincide al 1e-12 con piezas.simular."""
        c = self.x.c
        a = "contratar_barra"
        costo = modelos.cuesta(a, self.x.negocio)
        reac = {
            clientes.SENSIBLE: np.full(len(c), 3.0),
            clientes.TASA: np.full(len(c), 0.01),
            "permanencia": np.full(len(c), 50.0),
            "esp_retardo": np.full(len(c), 12.0),
            "rec_mercado": np.full(len(c), 2.5),
            "curva_espera": np.full(len(c), 2.0),
        }
        q28 = clientes.trayectoria(c, a, 28, reaccion=reac)
        q12 = clientes.trayectoria(c, a, 12, reaccion=reac)
        q16 = clientes.trayectoria(c, a, 16, reaccion=reac, estado_inicial=q12["estado_final"], dias_ya_trabajados=12)
        for k in ("tickets_dia", "pagan", "clientes", "espera"):
            np.testing.assert_allclose(q28[k], np.concatenate([q12[k], q16[k]], axis=1), rtol=1e-12, atol=1e-12)
        for k, v in q28["estado_final"].items():
            np.testing.assert_allclose(v, q16["estado_final"][k], rtol=1e-12, atol=1e-12)
        p1, p2 = clientes.flujo_dos_tramos(c, a, 12, a, 16, costo, costo, reaccion=reac)
        p28 = clientes.acumulado(c, a, 28, costo, reaccion=reac)[:, -1]
        np.testing.assert_allclose(p1 + p2, p28, rtol=1e-11, atol=1e-11)
        # Equivalencia exacta al 1e-12 contra piezas.simular cuando arranca en equilibrio
        X = np.tile(np.array([q.neutro for q in piezas.PARAMETROS], float), (len(c), 1))
        for k in ("V0", "frecuencia"):
            X[:, piezas.INDICE[k]] = 1.0
        for k, v in reac.items():
            u = clientes.PARAMETRO[k].unidad
            X[:, piezas.INDICE[k]] = v * clientes.HABILES if u == "días" else v / clientes.HABILES if u == "1/día" else v
        t, base = clientes.curvas(c, a), clientes.curvas(c, "nada")
        apr = c.efecto(a, True)["minutos_pico"] - c.efecto(a)["minutos_pico"]
        nuevo = np.arange(28) < clientes.APRENDIZAJE
        estable = 1 + X[:, piezas.INDICE[clientes.TASA]] * (1 - 1 / X[:, piezas.INDICE["rec_mercado"]]) * X[:, piezas.INDICE["permanencia"]]
        est = np.ones((len(c), 28))
        est[:, :] = estable[:, None]
        curva = X[:, piezas.INDICE["curva_espera"]]
        hoy = np.maximum(base["minutos_pico"][:, 1], 0.05)
        pert = lambda d, st: {
            "espera": np.maximum(clientes._lee(t["minutos_pico"], st["C"]) + (apr if nuevo[d] else 0.0), 0.05) / hoy / np.maximum(st["C"], 1e-3) ** curva,
            "salida": estable,
        }
        ref = piezas.simular(X, {}, 28, perturbar=pert)
        # Día por día en la cohorte pico: comparar directamente contra _simula_cohorte al 1e-12
        _, C_p, esp_out, _ = clientes._simula_cohorte(X, lambda k: X[:, piezas.INDICE[k]], estable, 28,
                                                      t["pagan"], t["minutos_pico"], base["minutos_pico"][:, 1],
                                                      c.efecto(a, True)["pagan"] - c.efecto(a)["pagan"], apr, {})
        np.testing.assert_allclose(C_p, ref["clientes_activos"], rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(esp_out, ref["espera"] / X[:, piezas.INDICE["Wb"], None], rtol=1e-12, atol=1e-12)

    def test_arrastre_positivo_al_retirar_tras_etapa_continua(self):
        """Tras 12 días de refuerzo en barra, volver a 'nada' en los días 13..78 tiene flujo > 0 si esp_sensibilidad > 0 y == 0 si == 0."""
        c = self.x.c
        a = "contratar_barra"
        costo = modelos.cuesta(a, self.x.negocio)
        reac_pos = {clientes.SENSIBLE: np.full(len(c), 1.0), clientes.TASA: np.zeros(len(c)), "permanencia": np.full(len(c), 60.0), "esp_retardo": np.full(len(c), 15.0)}
        reac_cero = {**reac_pos, clientes.SENSIBLE: np.zeros(len(c))}
        _, arrastre_pos = clientes.flujo_dos_tramos(c, a, 12, "nada", 66, costo, 0.0, reaccion=reac_pos)
        _, arrastre_cero = clientes.flujo_dos_tramos(c, a, 12, "nada", 66, costo, 0.0, reaccion=reac_cero)
        self.assertTrue(np.all(arrastre_pos > 0.0), f"se esperaba arrastre > 0 en todos los candidatos, min={arrastre_pos.min()}")
        np.testing.assert_allclose(arrastre_cero, 0.0, atol=1e-8)

    def test_verosimilitud_secuencial_no_cuenta_doble_linea_base(self):
        """En un modelo analítico con Y_0 en base y Y_1 en etapa continua, _incorpora(Y_0) + etapa(Y_1) coincide con la posterior conjunta exacta p(theta | Y_0, Y_1) y difiere de restar Y_1 - Y_0."""
        c = self.x.c
        a = "contratar_barra"
        n0, n1 = 3, 6
        f0, p0 = 1.2, 2.4
        f1, p1 = 0.8, 0.7
        ch_base = ("contar_fila", {"dias": n0, "accion": None, "formados": (f0, decidir.ERROR_FILA), "pendientes": (p0, decidir.ERROR_FILA)})
        ch_etapa = ("contar_fila", {"dias": n1, "accion": a, "novato": True, "formados": (f1, decidir.ERROR_FILA), "pendientes": (p1, decidir.ERROR_FILA)})
        # Posterior secuencial exacta (canales independientes: Y_0 en base + nivel crudo Y_1 en etapa)
        ll0, _ = decidir.evaluar_canal(c, ch_base)
        ll1, _ = decidir.evaluar_canal(c, ch_etapa)
        lw_seq = c.log_peso_base[:, None] + np.log(c.pesos_q)[None, :] + ll0 + ll1
        # Posterior conjunta exacta evaluada de golpe
        ll_joint, _, _, _ = decidir.evaluar_canales(c, [ch_base, ch_etapa])
        lw_joint = c.log_peso_base[:, None] + np.log(c.pesos_q)[None, :] + ll_joint
        norm = lambda lw: np.exp(lw - lw.max()) / np.exp(lw - lw.max()).sum()
        w_seq, w_joint = norm(lw_seq), norm(lw_joint)
        np.testing.assert_allclose(w_seq, w_joint, rtol=1e-12, atol=1e-12)
        # Comparar contra la posterior sesgada que usaría Y_0 y (Y_1 - Y_0) como independientes
        dif = decidir.diferencia(c, a, n1, n0, contados=(n1, n0), registros=True)
        ll_sesgada = decidir._log_verosimilitud([dif["formados"], dif["pendientes"]], [f1 - f0, p1 - p0])[:, None]
        w_sesgada = norm(c.log_peso_base[:, None] + np.log(c.pesos_q)[None, :] + ll0 + ll_sesgada)
        self.assertGreater(float(np.abs(w_seq - w_sesgada).sum()), 0.05)

    def test_smc_balance_heuristic_imparcial_con_asignacion_desigual(self):
        """Al rejuvenecer con asignación 1800 / 124 / 124 entre 3 rivales, las masas pi_t(r) y la marginal de miran (no medida) permanecen sin sesgo (< 0.03)."""
        caso = casos.NegocioSintetico(1)
        x = investigar.Investigacion(caso, 1)
        x.empezar()
        c0 = x.c
        masas0 = c0.masas_rivales()
        miran0 = float(c0.pesos_op() @ c0.p["miran"])
        activos = sorted([k for k, v in masas0.items() if v > 0.05], key=lambda k: -masas0[k])[:3]
        self.assertEqual(len(activos), 3)
        asig = {activos[0]: 1800, activos[1]: 124, activos[2]: 124}
        eval_fn = lambda cand: decidir.evaluar_canales(cand, x.canales_observados)[0]
        c1 = modelos.rejuvenecer(c0, x.medias, np.random.default_rng(42), eval_canales=eval_fn, mide_miran=False, asignacion=asig)
        masas1 = c1.masas_rivales()
        miran1 = float(c1.pesos_op() @ c1.p["miran"])
        for rv in activos:
            self.assertLess(abs(masas1[rv] - masas0[rv]), 0.03, f"sesgo en masa de {rv}: {masas0[rv]:.4f} vs {masas1[rv]:.4f}")
        self.assertLess(abs(miran1 - miran0), 0.03, f"sesgo en marginal de miran: {miran0:.4f} vs {miran1:.4f}")

    def test_calibracion_tasa_falso_sin_modelo_y_guarda_particulas(self):
        """En 200 corridas sintéticas propias (M_op=2048), falso sin_modelo <= 1.5 % (<= 3/200); ante salto imposible (+500 tickets) declara sin_modelo tras refinamiento local."""
        caso = casos.NegocioSintetico(1)
        x = investigar.Investigacion(caso, 1)
        x.empezar()
        c0 = x.c
        rng = np.random.default_rng(77)
        idx_true = rng.choice(len(c0), size=200, p=c0.pesos_op())
        n_obs, df_t = 3, decidir.NU_VEROSIM
        sig_fila = float(np.hypot(decidir.ERROR_FILA / np.sqrt(n_obs), decidir.ERROR_MODELO))
        falsos = 0
        for idx in idx_true:
            cob = float(c0.p["cobro"][idx] * np.exp(rng.standard_t(df_t) * np.hypot(0.05, 0.05)))
            prep = float(c0.p["preparacion"][idx] * np.exp(rng.standard_t(df_t) * np.hypot(0.05, 0.05)))
            fm = float(max(np.exp(np.log(c0.base["formados"][idx] + 0.5) + rng.standard_t(df_t) * sig_fila) - 0.5, 0.0))
            pm = float(max(np.exp(np.log(c0.base["pendientes_a_la_vista"][idx] + 0.5) + rng.standard_t(df_t) * sig_fila) - 0.5, 0.0))
            mu_sv, sig_sv = decidir._salidas_anscombe(c0.base["abandonan"][idx], n_obs, c0.negocio.get("cobertura_salidas", 1.0))
            sv = max(float(max(mu_sv + rng.standard_t(df_t) * sig_sv, np.sqrt(0.375))) ** 2 - 0.375, 0.0)
            ch = [
                ("pos_base", {"con_entradas": "entradas" in x.medias}),
                ("cronometrar", {"cobro": (cob, 0.05), "preparacion": (prep, 0.05)}),
                ("contar_fila", {"dias": n_obs, "accion": None, "formados": (fm, decidir.ERROR_FILA), "pendientes": (pm, decidir.ERROR_FILA)}),
                ("contar_salidas", {"dias": n_obs, "accion": None, "se_van": sv}),
            ]
            _, z_max, _, k_obs = decidir.evaluar_canales(c0, ch)
            if float(z_max.min()) > decidir.umbral_sin_modelo(k_obs):
                falsos += 1
        self.assertLessEqual(falsos, 3, f"demasiados falsos sin_modelo: {falsos}/200")
        # Ante salto físicamente imposible (+500 tickets) debe declarar sin_modelo tras ejecutar el refinamiento local
        x._agrega_canales([("etapa_tickets", {"accion": "contratar_barra", "R": 12, "n_sin": 36, "delta_y": 500.0, "y0": 100.0, "y1": 600.0})])
        self.assertFalse(x.hay_modelo)
        self.assertEqual(x.recomienda()["conclusion"], "sin_modelo")

    @staticmethod
    def _mezcla_sintetica(semilla, pesos_rival, n_por_rival=24, costo_obs=150.0, clonar_equipo=False):
        """Construye una población compacta con pesos exactos por rival para pruebas limpias de etapas y VOI."""
        caso = casos.NegocioSintetico(semilla)
        x = investigar.Investigacion(caso, semilla)
        x.empezar()
        c = x.c
        r = c.rival()
        manos_b = float(np.array(c.negocio["personal"]["barra"])[c.pico].min())
        sel, log_w = [], []
        idx_barra = None
        for rv, masa in pesos_rival.items():
            if rv == "equipo" and clonar_equipo and idx_barra is not None:
                continue
            idx = np.flatnonzero(r == rv)
            if rv == "barra":
                j_b = decidir.vale(c, ["nada", "contratar_barra"], 78)[idx, :, 1] @ c.pesos_q
                # Candidatos barra rentables (cuartil superior sin extremos)
                orden = idx[np.argsort(-j_b)]
                toma = orden[min(10, len(orden) // 4):min(10, len(orden) // 4) + n_por_rival]
                idx_barra = toma
            elif rv == "equipo":
                j_e = decidir.vale(c, ["nada", "contratar_barra"], 78)[idx, :, 1] @ c.pesos_q
                toma = idx[np.argsort(j_e)][:n_por_rival]
            elif rv == "sin_perdida":
                toma = idx[np.argsort(c.base["pendientes_a_la_vista"][idx] + c.base["formados"][idx])][:n_por_rival]
            else:
                toma = idx[:n_por_rival]
            assert len(toma) >= 5, f"faltan candidatos del rival {rv}"
            sel.append(toma)
            log_w.append(np.full(len(toma), np.log(masa / len(toma))))
        if clonar_equipo and "equipo" in pesos_rival and idx_barra is not None:
            # Clonar exactamente los candidatos `barra` pero con puestos_barra = manos (idénticos en línea base, solo difieren al contratar)
            sel.append(idx_barra)
            log_w.append(np.full(len(idx_barra), np.log(pesos_rival["equipo"] / len(idx_barra))))
        idx_all = np.concatenate(sel)
        c.quedan(idx_all)
        if clonar_equipo and "equipo" in pesos_rival and idx_barra is not None:
            c.p["puestos_barra"][-len(idx_barra):] = manos_b
            c._olvida()
        c.distancia = np.zeros(len(c))
        lw_op = np.concatenate(log_w)
        c.log_peso_base = lw_op
        c.log_peso = lw_op[:, None] + np.log(c.pesos_q)[None, :]
        x.negocio["costo_observar_dia"] = costo_obs
        c.negocio["costo_observar_dia"] = costo_obs
        return x

    def test_etapa_reversible_supera_compromiso_irrevocable_bajo_duda_equipo(self):
        """Con mezcla 55 % barra / 45 % equipo, cerrar hoy elige 'nada' (D > L_max), pero la etapa continua de 12 días es admisible y V_etapa > 0."""
        x = self._mezcla_sintetica(4, {"barra": 0.55, "equipo": 0.45}, n_por_rival=25, clonar_equipo=True)
        c, n = x.c, x.negocio
        acciones = ["nada", "contratar_barra"]
        permitidas = np.ones(2, bool)
        H = decidir.plazo(n)
        J = decidir.vale(c, acciones, H)
        l_max, eps = decidir.limite_perdida(n), decidir.epsilon_cierre(n)
        a0, G0, D0 = decidir.delta(J, c.pesos(), permitidas, l_max, eps)
        self.assertEqual(a0, 0, "cerrar hoy debe elegir 'nada' por duda de equipo (D > L_max)")
        self.assertGreater(D0[1], l_max)
        filas = decidir.valor_de_investigar(
            c, n, H, acciones, permitidas, np.random.default_rng(11),
            usadas=("contar_fila", "contar_salidas", "cronometrar"), dias_registro=36,
        )
        etapas_cont = [f for f in filas if f["tipo"] == "etapa" and f["accion"] == "contratar_barra"]
        self.assertTrue(etapas_cont, "debe evaluar etapas continuas de 12 días")
        mejor_et = max(etapas_cont, key=lambda f: f["vale"])
        self.assertTrue(mejor_et["admisible"], f"la etapa continua debe ser admisible (D_camp={mejor_et['D_camp']} vs L_max={l_max:.0f})")
        self.assertGreater(mejor_et["vale"], 0, f"V_etapa - V_cerrar debe ser > 0, salió {mejor_et}")

    def test_voi_dos_etapas_captura_triaje_de_contar_3(self):
        """En mezcla 55 % sin_perdida / 25 % barra / 20 % equipo, el VOI a 2 pasos de contar_3 es > 0 aunque en 1 paso no baste para contratar."""
        x = self._mezcla_sintetica(4, {"sin_perdida": 0.55, "barra": 0.25, "equipo": 0.20}, n_por_rival=25, clonar_equipo=True)
        c, n = x.c, x.negocio
        n["fuentes"] = {"contar_3": {"da": ["contar_fila", "contar_salidas"], "dias": 3, "observadores": 1, "puntos": 3}}
        acciones = ["nada", "contratar_barra"]
        permitidas = np.ones(2, bool)
        H = decidir.plazo(n)
        lim = {"dias": 24, "avances": 4, "fuentes": ["contar_3", "contar", "probar"], "puntos": 10}
        # 1 paso sin etapa posterior: separar sin_perdida deja 55/45 barra/equipo que aún no contrata en firme
        f_1paso = decidir.valor_de_investigar(
            c, n, H, acciones, permitidas, np.random.default_rng(19), dias_registro=36,
            limites=lim, incluir_etapas=False,
        )
        c3_1 = next(f for f in f_1paso if f["fuente"] == "contar_3")
        self.assertLessEqual(c3_1["vale"], 0, f"sin etapa posterior contar_3 no debe bastar para contratar: {c3_1}")
        # 2 pasos con triaje a etapa de 12 días: contar_3 descarta sin_perdida y habilita etapa en barra/equipo -> VOI > 0
        f_2pasos = decidir.valor_de_investigar(
            c, n, H, acciones, permitidas, np.random.default_rng(19), dias_registro=36,
            limites=lim, incluir_etapas=True,
        )
        c3_2 = next(f for f in f_2pasos if f["fuente"] == "contar_3")
        self.assertGreater(c3_2["vale"], 0, f"con triaje a 2 pasos el VOI de contar_3 debe ser > 0: {c3_2}")

    def test_voi_bruto_no_negativo_empirico(self):
        """Con costo_observar_dia=0 y demora=0, V_obs(o) >= V_cerrar - tol_mc en batería de escenarios (puntual vs difuso, cerca de L_max)."""
        escenarios = [
            {"barra": 0.55, "equipo": 0.45},
            {"barra": 0.85, "equipo": 0.15},
            {"sin_perdida": 0.55, "barra": 0.25, "equipo": 0.20},
            {"caja": 0.50, "barra": 0.50},
        ]
        tol_mc = 450.0
        for idx_e, mez in enumerate(escenarios):
            x = self._mezcla_sintetica(1, mez, n_por_rival=20, costo_obs=0.0)
            c, n = x.c, x.negocio
            n["fuentes"] = {
                "contar_0": {"da": ["contar_fila", "contar_salidas"], "dias": 0, "observadores": 1},
                "crono_0": {"da": ["cronometrar"], "dias": 0, "observadores": 1},
            }
            # Para dias=0 en observación instantánea usar ruido equivalente a 3 días con demora 0
            n["fuentes"]["contar_0"]["dias"] = 3
            n["fuentes"]["crono_0"]["dias"] = 1
            acciones = ["nada", "contratar_barra", "contratar_caja"]
            permitidas = np.ones(3, bool)
            # Evaluar con demora efectiva 0 parcheando solo el descuento de horizonte en _fuentes
            orig_f = decidir._fuentes

            def sin_demora(c_, n_, a_p):
                out = orig_f(c_, n_, a_p)
                return {k: (cols, 0.0, 0, pr) for k, (cols, _, _, pr) in out.items()}

            with mock.patch.object(decidir, "_fuentes", side_effect=sin_demora):
                filas = decidir.valor_de_investigar(
                    c, n, decidir.plazo(n), acciones, permitidas, np.random.default_rng(30 + idx_e),
                    dias_registro=36, incluir_etapas=False, s_ext_obs=96,
                )
            for f in filas:
                if f["tipo"] == "observar":
                    self.assertGreaterEqual(f["vale"], -tol_mc, f"VOI bruto negativo en escenario {mez} ({f['fuente']}): {f['vale']}")


if __name__ == "__main__":
    unittest.main()
