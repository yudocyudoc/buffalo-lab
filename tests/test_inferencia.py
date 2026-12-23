"""Pruebas del prototipo de SPEC-010: biblioteca de piezas e inferencia inversa."""
import unittest

try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    raise unittest.SkipTest("El prototipo de inferencia requiere numpy y scipy")

from prototipos.inferencia import cuenta as ct, cuestionario as cu, diario as di, fluctuacion as fl, inferencia as inf, investigar as inv, responder, turno
from prototipos.inferencia.fuentes import recomendar
from prototipos.inferencia.piezas import (INDICE, INTENSIDAD_DE, NOMBRES, NOMBRES_COMODINES, PARAMETROS_DE, limites, simular)

DIAS = 182
ENT = {"precio": np.r_[np.full(60, 50.0), np.full(122, 58.0)], "personal_programado": np.r_[np.ones(80), np.full(102, 0.75)]}


def juego(**cambios):
    x = limites(DIAS)[2].copy()
    x[INDICE["V0"]], x[INDICE["Wb"]], x[INDICE["S0"]] = 120, 4, 5
    for k, v in cambios.items():
        x[INDICE[k]] = v
    return x


def al_azar(n=40, semilla=0):
    lo, hi, _ = limites(DIAS)
    return lo + np.random.default_rng(semilla).random((n, len(lo))) * (hi - lo)


class Piezas(unittest.TestCase):
    def test_nucleo_en_equilibrio(self):
        s = simular(juego(), {}, DIAS)
        for k, v in (("visitas", 120), ("ventas_registradas", 120), ("espera", 4), ("personal", 5)):
            np.testing.assert_allclose(s[k], v, rtol=1e-9)

    def test_balance_de_clientes(self):
        s = simular(al_azar(), ENT, DIAS, detalle=True)
        C, f = s["clientes_activos"], s["_flujos"]
        np.testing.assert_allclose(np.diff(C, axis=1), (f["ingreso"] - f["salida"])[:, :-1], atol=1e-6 * C.max())
        self.assertTrue((C >= 0).all())

    def test_condiciones_extremas(self):
        X = al_azar(300)
        X[:, INDICE["compras_sin_visita"]] = 0  # solo se mueve al poner a prueba ese supuesto
        s = simular(X, ENT, DIAS)
        for k, v in s.items():
            self.assertTrue(np.isfinite(v).all() and (v >= 0).all(), k)
        self.assertTrue((s["ventas_registradas"] <= s["compras"] + 1e-9).all())
        razon = X[:, INDICE["compras_por_visita"], None]
        self.assertTrue((s["compras"] <= razon * s["visitas"] * (1 + 1e-9)).all())

    def test_intensidad_neutra_apaga_la_pieza(self):
        base = al_azar(8)
        for p in NOMBRES + NOMBRES_COMODINES:
            a = base.copy()
            a[:, INTENSIDAD_DE[p]] = 0
            b = a.copy()
            otros = [i for i in PARAMETROS_DE[p] if i != INTENSIDAD_DE[p]]
            b[:, otros] = al_azar(8, 5)[:, otros]
            ra, rb = simular(a, ENT, DIAS), simular(b, ENT, DIAS)
            for k in ra:
                np.testing.assert_allclose(ra[k], rb[k], rtol=1e-9, err_msg=p)

    def test_simular_en_lote_equivale_a_una_por_una(self):
        X = al_azar(5)
        lote = simular(X, ENT, DIAS)
        for i in range(5):
            for k, v in simular(X[i], ENT, DIAS).items():
                np.testing.assert_allclose(v[0], lote[k][i], rtol=1e-9)

    def test_precio_actua_con_retardo(self):
        s = simular(juego(pre_elasticidad=1.5, pre_retardo=20), ENT, DIAS)["visitas"][0]
        self.assertAlmostEqual(s[60], 120)
        self.assertGreater(s[65], s[100])
        self.assertAlmostEqual(s[-1], 120 * (58 / 50) ** -1.5, delta=0.5)

    def test_la_espiral_refuerza_la_caida(self):
        """Menos personal -> más espera -> menos clientes. Si el encargado lee la fila corta como
        sobrante, los clientes caen más que con el personal fijo tras una pérdida externa."""
        e = {"esp_sensibilidad": 3, "esp_retardo": 7, "ent_efecto": 0.4, "ent_fecha": 40, "ent_retardo": 2}
        fijo = simular(juego(**e), {}, DIAS)["clientes_activos"][0, -1]
        ajusta = simular(juego(**e, enc_respuesta=0.8, enc_retardo=7), {}, DIAS)["clientes_activos"][0, -1]
        self.assertLess(ajusta, fijo)


def datos(x, observables, perturbar=None, semilla=0, error=0.03):
    rng = np.random.default_rng(semilla)
    s = simular(x, ENT, DIAS, perturbar)
    o = {}
    for k in observables:
        y = s[k][0].reshape(-1, 7).mean(1)
        o[k] = {"valores": (y * (1 + error * rng.standard_normal(len(y)))).tolist(), "error_relativo": error}
    return {"dias": DIAS, "bloque": 7, "entradas": ENT, "observables": o}


def corta(d, piezas, **k):
    return inf.inferir(d, max_piezas=2, piezas=piezas, gens=60, pob=30, **k)


class Turno(unittest.TestCase):
    def caso(self, factor=lambda t: 1.0, **extra):
        rng = np.random.default_rng(3)
        t = rng.poisson([120 * factor(i) for i in range(DIAS)])
        return {"caso": "x", "diarias": {"tickets": t.tolist(), "importe": (t * 80.0).tolist()}, **extra}

    def test_sin_cambios_no_gasta(self):
        t, _ = turno.turno(self.caso(), max_piezas=2)
        self.assertTrue(t["estado"].startswith("sin señal"))
        self.assertIsNone(t["pedir"])

    def test_una_caida_solo_en_ventas_no_se_concluye(self):
        t, _ = turno.turno(self.caso(lambda i: 0.65 if i >= 90 else 1.0), max_piezas=2)
        self.assertEqual(t["estado"], "no puedo concluir todavía")
        self.assertIsNotNone(t["pedir"])
        self.assertTrue(t["pedir"]["motivos"])
        self.assertFalse(any("precios" in q for q in t["preguntas_al_encargado"]))

    def test_sin_presupuesto_ni_entrevista_se_suspende(self):
        t, _ = turno.turno(self.caso(lambda i: 0.65 if i >= 90 else 1.0,
                                     evidencia={"presupuesto": 0, "pedidas": ["entrevista"]}), max_piezas=2)
        self.assertIn("suspender", t["estado"])

    def test_ticket_medio_delata_un_cambio_de_precio(self):
        c = self.caso()
        c["diarias"]["importe"] = [v * (1.1 if i >= 70 else 1) for i, v in enumerate(c["diarias"]["importe"])]
        m = turno.ticket_medio(**c["diarias"])
        self.assertTrue(m["claro"])
        self.assertEqual(m["semana"], 10)


def dias_de(nivel, rng, factor=lambda t: 1.0):
    semana = [1.1, 1.1, 1.1, 1.1, 1.1, 0.9, 0.6]
    return rng.poisson([nivel * semana[t % 7] * factor(t) for t in range(DIAS)]).astype(float).tolist()


class Diario(unittest.TestCase):
    H = {"id": "h1", "origen": "entrevista", "sobre": "pago_con_tarjeta", "efecto": "baja", "inicio": 78, "dias": 3, "margen": 2}

    def series(self, corte=None, semilla=0):
        rng = np.random.default_rng(semilla)
        t = np.array(dias_de(110, rng))
        c = rng.binomial(t.astype(int), 0.6).astype(float)
        if corte:
            c[slice(*corte)] = 0
        return {"tickets": t.tolist(), "cobros_tarjeta": c.tolist(), "cobros_efectivo": (t - c).tolist()}

    def test_recuerdo_respaldado_por_otra_fuente(self):
        r = di.contrastar(self.H, self.series((79, 82)))
        self.assertEqual((r["estado"], r["desde"], r["hasta"]), ("respaldada", 79, 81))
        self.assertIn("tickets_de_menos", r["efecto_en_ventas"])

    def test_recuerdo_falso_no_se_acepta(self):
        for corte in (None, (140, 143)):
            self.assertEqual(di.contrastar(self.H, self.series(corte))["estado"], "no respaldada")

    def test_recuerdo_sin_otra_fuente_pide_una(self):
        r = di.contrastar(self.H, {"tickets": self.series()["tickets"]})
        self.assertEqual(r["estado"], "sin contrastar")
        self.assertEqual(r["fuentes"][0], "desglose_cobros")

    def test_un_dia_flojo_no_es_un_problema_de_tarjetas(self):
        """Si viene menos gente también hay menos tarjetas: la proporción no cambia."""
        s = self.series()
        for k in s:
            s[k] = [v * (0.5 if 100 <= i < 104 else 1) for i, v in enumerate(s[k])]
        self.assertNotIn("cobros_tarjeta", [i["serie"] for i in di.incidentes(s)])

    def test_la_misma_compra_no_cuenta_dos_veces(self):
        """Añadir comandas idénticas a los tickets no debe parecer más variación ni más evidencia."""
        t = dias_de(110, np.random.default_rng(1))
        def prob(s):
            return inf.Problema({"dias": DIAS, "bloque": 1, "observables": di.a_observables(s), "entradas": {}})
        uno, dos = prob({"tickets": t}), prob({"tickets": t, "comandas": t})
        self.assertLess(dos.exceso, 1.5)
        x = uno.unitario(uno.neutro)[None]
        x[0, INDICE["V0"]] += 0.1
        a, b = (float((p.residuos(x) ** 2).sum()) for p in (uno, dos))
        self.assertLess(b, 1.5 * a)

    def test_fila_a_igual_afluencia(self):
        rng = np.random.default_rng(0)
        n = np.tile([60.0, 50, 36], (DIAS, 1))
        f = rng.poisson(n * [0.05, 0.1, 0.2]).astype(float)
        igual = di.atencion({"fila_por_carga": f.tolist(), "tramos_por_carga": n.tolist()}, 90)
        self.assertLess(igual["min"], 1)
        self.assertGreater(igual["max"], 1)
        f[90:] = rng.poisson(n[90:] * [0.1, 0.2, 0.4])
        self.assertGreater(di.atencion({"fila_por_carga": f.tolist(), "tramos_por_carga": n.tolist()}, 90)["min"], 1.5)


class Cuenta(unittest.TestCase):
    def test_que_cuando_y_cuanto(self):
        t = dias_de(110, np.random.default_rng(1), lambda d: 0.75 if d >= 97 else 1)
        q = ct.cuenta_rapida({"tickets": t})["tickets"]
        self.assertTrue(q["hay"] and q["hasta"] is None and q["entre"][0] <= -0.25 <= q["entre"][1])
        self.assertLessEqual(abs(q["desde"] - 97), 3)

    def test_lo_que_empieza_y_termina(self):
        t = dias_de(110, np.random.default_rng(2), lambda d: 0.65 if 60 <= d < 95 else 1)
        q = ct.cuenta_rapida({"tickets": t})["tickets"]
        self.assertTrue(q["hay"] and abs(q["desde"] - 60) <= 3 and abs(q["hasta"] - 94) <= 3)

    def test_sin_cambio_casi_nunca_avisa(self):
        avisos = sum(ct.cuenta_rapida({"tickets": dias_de(110, np.random.default_rng(k))})["tickets"]["hay"] for k in range(40))
        self.assertLessEqual(avisos, 2)

    def test_punto_del_recorrido(self):
        rng = np.random.default_rng(3)
        ent = np.array(dias_de(150, rng))
        com = rng.binomial(ent.astype(int), 0.8)
        caja = np.where(np.arange(DIAS) >= 90, rng.binomial(com, 0.75), com)
        s = {"tickets": caja.astype(float).tolist(), "comandas": com.astype(float).tolist(), "entradas": ent.tolist()}
        c = ct.cuenta_rapida(s)
        self.assertEqual(ct.punto_de_partida(c), "registrar")
        self.assertTrue(ct.observa("registro", c, False)[0])
        self.assertFalse(ct.observa("demanda", c, False)[0])

    def test_una_racha_no_es_un_cambio(self):
        """Se observa igual, pero solo se llama cambio si no cabe en lo que fluctúa el negocio, no depende de una semana y
        no la explica la lluvia."""
        def ve(f, clima=True):
            t = dias_de(400, np.random.default_rng(2), f)
            q = ct.cambio(*ct._limpia({"entradas": t}, "entradas", (), None))
            self.assertTrue(q["hay"])
            return ct.cambio_de_comportamiento("entradas", q, clima)[0]
        self.assertTrue(ve(lambda d: 0.7 if d >= 97 else 1))
        self.assertTrue(ve(lambda d: 0.7 if 70 <= d < 105 else 1))
        self.assertTrue(ve(lambda d: 0.7 if 70 <= d < 91 else 1))  # corto, pero en un negocio que casi no fluctúa
        self.assertEqual([ve(lambda d: 0.87 if d >= 97 else 1, q) for q in (False, True)], [False, True])
        una = {"cambio": -0.15, "sin_su_peor_semana": -0.03, "dias": 40}
        self.assertFalse(ct.cambio_de_comportamiento("entradas", una, True)[0])
        self.assertTrue(ct.cambio_de_comportamiento("registrado", {"cambio": -0.2, "dias": 15}, True)[0])

    def test_la_vara_es_la_fluctuacion_del_negocio(self):
        """La misma caída es un cambio en un negocio tranquilo y no lo es en uno que va por rachas."""
        rng = np.random.default_rng(0)
        baja = np.where(np.arange(26) >= 13, -0.2, 0)
        self.assertEqual(fl.comparar(baja + 0.03 * fl.fluctuar(rng, 1, 26, 0.3)[0])["veredicto"], "cambio")
        self.assertNotEqual(fl.comparar(baja + 0.15 * fl.fluctuar(rng, 1, 26, 0.8)[0])["veredicto"], "cambio")
        for phi in (0, 0.6, 0.9):  # sin ningún cambio, lo que se mueva y lo que dure cada racha no deben importar
            falsos = (fl.azar(0.1 * fl.fluctuar(rng, 400, 26, phi))[0] <= fl.P_AZAR).mean()
            self.assertLessEqual(falsos, 0.05)

    def test_dice_cuanta_historia_falta(self):
        rng = np.random.default_rng(1)
        lenta = -0.25 * np.clip((np.arange(26) - 8) / 14, 0, 1) + 0.04 * fl.fluctuar(rng, 1, 26, 0.4)[0]
        q = fl.comparar(lenta)
        self.assertEqual((q["veredicto"], q["semanas"]), ("falta historia", 26))
        self.assertIn(q["semanas_necesarias"][0], fl.HISTORIAS[1:])
        pocas = fl.comparar(np.where(np.arange(14) >= 7, -0.4, 0) + 0.02 * rng.standard_normal(14))
        self.assertEqual(pocas["veredicto"], "falta historia")

    def test_una_semana_suelta_no_cuenta_dos_si(self):
        z = 0.03 * np.random.default_rng(2).standard_normal((1, 26))
        una, dos = z.copy(), z.copy()
        una[0, 12] = dos[0, 12] = dos[0, 13] = -0.4
        self.assertGreater(fl._sin_semanas_sueltas(una)[0, 12], -0.1)
        self.assertTrue(np.allclose(fl._sin_semanas_sueltas(dos)[0, 12:14], -0.4))

    def test_recuerdo_de_algo_que_sigue(self):
        ent = dias_de(150, np.random.default_rng(4), lambda d: 0.7 if d >= 97 else 1)
        c = ct.cuenta_rapida({"tickets": ent, "entradas": ent})
        h = {"id": "h1", "sobre": "gente_que_entra", "efecto": "baja", "inicio": 98, "dias": None, "margen": 2}
        self.assertEqual(ct.contrastar_permanente(h, c)["estado"], "respaldada")
        self.assertEqual(ct.contrastar_permanente({**h, "sobre": "gente_que_llega"}, c)["estado"], "compatible")
        self.assertEqual(ct.contrastar_permanente({**h, "inicio": 40}, c)["estado"], "contradicha")
        self.assertEqual(ct.contrastar_permanente({**h, "efecto": "sube"}, c)["estado"], "contradicha")
        self.assertEqual(ct.contrastar_permanente({**h, "sobre": "registro_en_caja"}, c)["estado"], "sin contrastar")
        q = dias_de(150, np.random.default_rng(5))
        self.assertEqual(ct.contrastar_permanente(h, ct.cuenta_rapida({"tickets": q, "entradas": q}))["estado"], "no respaldada")


class Cuestionario(unittest.TestCase):
    def test_pregunta_por_tramos_sin_pieza(self):
        """Ninguna pieza trata de cobros, y aun así se pregunta por ellos."""
        self.assertIn("pagar", cu.tramos_abiertos([("cambio_entorno",)], True, {"tickets": []}, {}))

    def test_no_pregunta_lo_descartado_ni_lo_contestado(self):
        s = {"tickets": [], "comandas": [], "cobros_tarjeta": []}
        t = cu.tramos_abiertos([("falla_registro",)], True, s, {})
        self.assertEqual(t, ["registrar"])
        self.assertEqual(cu.tramos_abiertos([("falla_registro",)], True, s, {"registrar": {"respuesta": "no lo sé"}}), [])

    def test_respuestas_que_no_se_interpretan(self):
        h, notas, premisas = cu.procesar({
            "pagar": {"respuesta": "otro", "texto": "cambiamos de banco"}, "llegar": {"respuesta": "no lo sé"},
            "esperar": {"respuesta": "la pregunta parte de un supuesto incorrecto", "texto": "no hay fila, es autoservicio"},
            "entrar": {"respuesta": "sí", "afecta": "gente que entra"}}, "2027-01-04")
        self.assertEqual(h, [])
        self.assertEqual([n["tramo"] for n in notas], ["pagar", "entrar"])
        self.assertEqual(premisas[0]["tramo"], "esperar")
        with self.assertRaises(ValueError):
            cu.procesar({"pagar": {"respuesta": "tal vez"}}, "2027-01-04")


class Investigacion(unittest.TestCase):
    RAPIDO = {"max_piezas": 1, "gens": 40, "pob": 24, "piezas": ("cambio_entorno", "falla_registro", "abandono_en_fila", "desgaste_equipo")}

    def correr(self, tickets, fuentes, tramos=None, presupuesto=6):
        caso = inv.Caso("x", "2027-01-04", {"tickets": tickets}, presupuesto=presupuesto, opciones=self.RAPIDO)
        return inv.investigar(caso, lambda p: (tramos or {}) if p["tipo"] == "tramos" else None, fuentes.get)

    def test_ventas_sin_registrar(self):
        rng = np.random.default_rng(5)
        com = np.array(dias_de(110, rng))
        caja = np.array([rng.binomial(int(c), 0.75 if t >= 90 else 1) for t, c in enumerate(com)], float)
        r = self.correr(caja.tolist(), {"comandas": {"comandas": com.tolist()}})
        self.assertEqual((r["estado"], [c["familia"] for c in r["conclusiones"]]), ("concluye", ["registro"]))
        self.assertLessEqual(abs((inv.date.fromisoformat(r["conclusiones"][0]["desde"]["mejor"]) - inv.date(2027, 1, 4)).days - 90), 2)
        self.assertIn("si lo que no se registró se cobró", r["no_se_puede_saber"])
        self.assertEqual((r["conclusiones"][0]["certeza"], r["cuenta_rapida"]["donde_empieza"]), ("firme", "registrar"))

    def test_lo_que_nadie_vio_queda_en_posible(self):
        """Sin sensor ni comandas no se afirma, aunque solo quede una explicación en pie."""
        t = dias_de(110, np.random.default_rng(7), lambda d: 0.7 if d >= 97 else 1)
        dicho = {"llegar": {"respuesta": "sí", "afecta": "gente que pasa", "efecto": "baja", "inicio": "2027-04-11", "dias": "sigue",
                            "seguridad": "seguro"}}
        r = self.correr(t, {}, dicho)
        self.assertFalse([c for c in r["conclusiones"] if c["certeza"] == "firme"])
        self.assertEqual(r["lo_que_recuerda_el_encargado"][0]["estado"], "sin contrastar")
        ent = np.random.default_rng(8).binomial(np.array(t, int), 0.99) + 5.0
        r = self.correr(t, {"sensor_entrada": {"entradas": ent.tolist()}}, dicho)
        q = r["lo_que_recuerda_el_encargado"][0]
        self.assertEqual((q["estado"], q["explicaciones_con_esa_fecha"][0]), ("compatible", ["cambio_entorno"]))

    def test_tres_niveles(self):
        """Lo observado, el cambio y la causa se informan aparte; medir hoy no explica una baja pasada."""
        t = dias_de(150, np.random.default_rng(7), lambda d: 0.7 if d >= 97 else 1)
        ent = np.random.default_rng(8).binomial(np.array(t, int), 0.99) + 5.0
        r = self.correr(t, {"sensor_entrada": {"entradas": ent.tolist()}})
        self.assertEqual(r["estado"], "hay un cambio, sin causa conocida")
        self.assertTrue(any("las entradas: -3" in q or "las entradas: -2" in q for q in r["observado"]))
        self.assertIn(("entradas", "firme"), [(c["serie"], c["certeza"]) for c in r["cambios_de_comportamiento"]])
        self.assertFalse([c for c in r["conclusiones"] if c["certeza"] == "firme"])
        self.assertTrue(r["causas_posibles_de_que_entre_menos_gente"])
        calle = next(q for q in r["que_medir"] if "calle" in q["dato"])
        self.assertEqual((calle["si_ya_existe_el_historial"], calle["si_se_empieza_hoy"]), (inv.REDUCE, inv.LINEA_BASE))
        self.assertTrue(all(b["para"] for b in r["bitacora"] if b["accion"] == "pedir"))

    def test_racha_y_explicaciones_que_no_la_necesitan(self):
        def cambios(f, vivas):
            t = dias_de(150, np.random.default_rng(2), f)
            caso = inv.Caso("x", "2027-01-04", {"tickets": t, "entradas": t})
            return {c["serie"]: c["certeza"] for c in caso._cambios(caso.cuenta(), vivas)}["entradas"]
        self.assertEqual(cambios(lambda d: 0.7 if d >= 97 else 1, [("cambio_entorno",)]), "firme")
        self.assertEqual(cambios(lambda d: 0.7 if d >= 97 else 1, [("cambio_entorno",), ("falla_registro",)]), "posible")
        malas = np.exp(0.12 * fl.fluctuar(np.random.default_rng(15), 1, 26, 0.8)[0])
        self.assertEqual(cambios(lambda d: malas[d // 7], [("cambio_entorno",)]), "sin evidencia suficiente")

    def test_la_cuenta_cierra_una_pregunta_descriptiva(self):
        """Sin motor, y pagando solo la fuente que describe lo que se pregunta."""
        rng = np.random.default_rng(5)
        com = np.array(dias_de(110, rng))
        caja = np.array([rng.binomial(int(c), 0.75 if t >= 90 else 1) for t, c in enumerate(com)], float)
        caso = inv.Caso("x", "2027-01-04", {"tickets": caja.tolist()})
        caso.inferencia = None  # si alguien lo llamara, fallaría
        r = inv.describir(caso, {"comandas": {"comandas": com.tolist()}}.get, "registrado")
        self.assertEqual((r["estado"], r["puntos_gastados"], len(r["observado"])), ("descrito", 2, 1))
        self.assertTrue(r["lo_que_falta_en_caja"]["folios_sin_registrar"] > 0 and r["queda_abierto"])
        self.assertIn("falta la fuente", inv.describir(inv.Caso("x", "2027-01-04", {"tickets": caja.tolist()}), {}.get, "entradas")["estado"])

    def negocio(self, factor, dinero=None):
        t = dias_de(110, np.random.default_rng(3), factor)
        caso = inv.Caso("x", "2027-01-04", {"tickets": t, "importe": [90 * v for v in t]})
        caso.dinero = dinero
        return caso, caso.senal([])

    def test_senal_no_es_cambio(self):
        """Tres semanas con 15 % menos: no alcanza para afirmar un cambio, sí para averiguar si sale a cuenta."""
        def tres_semanas(d):
            return 0.85 if d >= DIAS - 21 else 1
        caso, s = self.negocio(tres_semanas)
        self.assertEqual((s["conviene"], s["falta"]), (None, ["lo que le queda de cada peso vendido", "costo de averiguarlo"]))
        self.assertGreater(s["probabilidad"], 0.5)
        self.assertIn("No está demostrado que sea un cambio", s["texto"])
        self.assertTrue(self.negocio(tres_semanas, {"margen": 0.6, "costo": 2000})[1]["conviene"])
        self.assertFalse(self.negocio(tres_semanas, {"margen": 0.6, "costo": 90000})[1]["conviene"])
        solo_margen = self.negocio(tres_semanas, {"margen": 0.6})[1]
        self.assertTrue(solo_margen["conviene"] is None and solo_margen["conviene_si_cuesta_menos_de"] > 2000)

    def test_sin_baja_en_curso_no_hay_senal(self):
        self.assertIsNone(self.negocio(lambda d: 1)[1])
        self.assertIsNone(self.negocio(lambda d: 0.7 if 60 <= d < 90 else 1)[1])  # ya terminó: esperar no cuesta
        self.assertIsNone(self.negocio(lambda d: 1.2 if d >= DIAS - 21 else 1)[1])
        caso, _ = self.negocio(lambda d: 0.7 if d >= 100 else 1)
        self.assertIsNone(caso.senal([{"serie": "tickets", "certeza": "firme", "cambio": -0.3, "hasta": None}]))  # ya está respaldado

    def test_pide_el_dinero_que_falta_una_sola_vez(self):
        t = dias_de(110, np.random.default_rng(3), lambda d: 0.88 if d >= DIAS - 21 else 1)
        for dicho, conviene in (({"margen": 0.6, "costo": 2000}, True), (None, None)):
            caso, pedidas = inv.Caso("x", "2027-01-04", {"tickets": t, "importe": [90 * v for v in t]},
                                     opciones={"gens": 20, "pob": 12, "max_piezas": 1, "con_comodines": False}), []

            def responder(p):
                pedidas.append(p["tipo"])
                return dicho if p["tipo"] == "dinero" else {}
            r = inv.investigar(caso, responder, {}.get)
            self.assertEqual((pedidas.count("dinero"), r["conviene_investigar"]["conviene"]), (1, conviene))
            self.assertEqual(r["hasta_donde_llega"]["nivel"], "señal")
            self.assertNotIn("firme", [c["certeza"] for c in r["cambios_de_comportamiento"]])

    def test_la_poca_historia_no_frena_lo_demas(self):
        """Sin saber cuánto fluctúa el negocio, lo que falta en caja se cuenta igual y las causas siguen en estudio."""
        rng = np.random.default_rng(8)
        com = np.array(dias_de(110, rng))[:112]
        caja = np.array([rng.binomial(int(c), 0.7 if t >= 63 else 1) for t, c in enumerate(com)], float)
        caso = inv.Caso("x", "2027-01-04", {"tickets": caja.tolist(), "comandas": com.tolist()})
        c = {q["serie"]: q for q in caso._cambios(caso.cuenta())}
        self.assertEqual((c["registrado"]["certeza"], c["tickets"]["certeza"]), ("firme", "sin evidencia suficiente"))
        self.assertIn("fluctuación habitual", c["tickets"]["por_que_no_es_firme"])
        self.assertTrue(inv._abierto(c["tickets"]))

    def test_recuerdo_se_contrasta_antes_de_concluir(self):
        rng = np.random.default_rng(6)
        t = np.array(dias_de(110, rng))
        c = rng.binomial(t.astype(int), 0.6).astype(float)
        c[78:81] = 0
        dicho = {"pagar": {"respuesta": "sí", "afecta": "tarjetas", "efecto": "baja", "inicio": "2027-03-23", "dias": 3,
                           "seguridad": "aproximado"}}
        cobros = {"desglose_cobros": {"cobros_tarjeta": c.tolist(), "cobros_efectivo": (t - c).tolist()}}
        r = self.correr(t.tolist(), cobros, dicho)
        self.assertEqual((r["fuentes"], [q["familia"] for q in r["conclusiones"]]), (["desglose_cobros"], ["incidente"]))
        r = self.correr(t.tolist(), {}, dicho)
        self.assertEqual((r["estado"], r["conclusiones"]), ("sin señal", []))
        self.assertTrue(any("sin contrastar" in q for q in r["no_se_puede_saber"]))


class Inferencia(unittest.TestCase):
    PIEZAS = ("cambio_entorno", "espera_aleja", "encargado_ajusta", "falla_registro")

    def test_recupera_la_combinacion(self):
        x = juego(reg_perdida=0.35, reg_inicio=100, reg_duracion=40, enc_respuesta=0.6, enc_retardo=10)
        r = corta(datos(x, ("visitas", "ventas_registradas", "personal", "espera")), self.PIEZAS)
        self.assertEqual(r["veredicto"], "una_combinacion")
        self.assertEqual(set(r["minimas"][0]["piezas"]), {"falla_registro", "encargado_ajusta"})
        p = r["procedencia"]["falla_registro"]
        self.assertEqual(p["estado"], "inferida")
        self.assertIn("donde", p["descarte"])

    def test_no_distingue_y_dice_que_medir(self):
        """Solo con la caja, una caída permanente puede venir del entorno o del registro."""
        x = juego(ent_efecto=0.3, ent_fecha=90, ent_retardo=2)
        r = corta(datos(x, ("ventas_registradas",)), ("cambio_entorno", "falla_registro"))
        self.assertEqual(r["veredicto"], "no_distinguible")
        self.assertEqual({tuple(m["piezas"]) for m in r["minimas"]}, {("cambio_entorno",), ("falla_registro",)})
        medir = {q["observable"] for q in r["que_los_distingue"] if q["accion"] == "medir el mismo periodo"}
        self.assertTrue({"visitas", "compras"} & medir)

    def test_la_fila_puede_esconder_que_se_atiende_mas_lento(self):
        """Prueba permanente, no quitarla. Se atiende más lento, los clientes se van, llegan menos y la fila deja de crecer:
        el servicio empeora y su indicador parece sano. Buffalo descartaba este mecanismo porque esperaba una fila mayor."""
        from types import SimpleNamespace
        ent = {"precio": np.full(DIAS, 50.0), "personal_programado": np.ones(DIAS), "calendario": np.ones(DIAS), "mantenimiento": ()}
        x = juego(frecuencia=0.2, permanencia=70, curva_espera=2.5, esp_sensibilidad=4, esp_retardo=10, des_tasa=0.003)
        prob = SimpleNamespace(natural=lambda u: u, entradas=ent, dias=DIAS)
        s = simular(x[None], ent, DIAS, detalle=True)
        lento = s["_flujos"]["lentitud"][0]
        self.assertLess(s["visitas"][0, 90:].mean(), 0.85 * s["visitas"][0, :90].mean())
        self.assertGreater(lento[90:].mean() / lento[:90].mean(), 1.5)
        self.assertLess(inf._lentitud(prob, {"admisibles": x[None]}, 90), 1.2)

    def test_que_no_todos_compren_no_exige_piezas(self):
        d = datos(juego(compras_por_visita=0.6), ("visitas", "ventas_registradas"))
        self.assertEqual(corta(d, self.PIEZAS)["veredicto"], "nucleo_basta")

    def test_pregunta_que_cuenta_la_puerta_solo_si_importa(self):
        x = juego(compras_por_visita=0.6, ent_efecto=0.35, ent_fecha=90, ent_retardo=2)
        d = datos(x, ("visitas", "ventas_registradas"))
        r = corta(d, self.PIEZAS)
        self.assertIn("cada_visita_es_un_cliente", [q["supuesto"] for q in r["preguntas"]])
        d["observables"]["visitas"]["unidad"] = "personas"
        self.assertNotIn("cada_visita_es_un_cliente", [q["supuesto"] for q in corta(d, self.PIEZAS)["preguntas"]])
        solo = corta(datos(x, ("ventas_registradas",)), self.PIEZAS)
        self.assertNotIn("cada_visita_es_un_cliente", [q["supuesto"] for q in solo["preguntas"]])

    def test_semana_rara_se_pregunta_y_no_se_explica(self):
        x = juego()
        festivo = lambda t, _: {"visitas": 0.7 if 84 <= t < 91 else 1.0}
        prob = inf.Problema(datos(x, ("visitas", "ventas_registradas"), festivo))
        self.assertEqual(prob.atipicas, [12])

    def test_fuente_gratis_primero_y_sin_utilidad_aparte(self):
        q = [{"supuesto": "a", "pregunta": "¿a?", "cuanto_cambia": 1.0}]
        op = [{"accion": "medir el mismo periodo", "observable": "compras", "pares_que_separa": 1, "pares": 1,
               "separa": [["falla_registro", "cambio_entorno"]]}]
        r = recomendar({"terminal": {"costo": 3, "mide": ["compras"], "periodo": "pasado"},
                        "entrevista": {"costo": 0, "aclara": "todos", "fiabilidad": 0.6},
                        "salon": {"costo": 5}}, op, q,
                       [("falla_registro",), ("cambio_entorno",)])
        self.assertEqual([o["fuente"] for o in r["orden"]], ["entrevista", "terminal"])
        self.assertTrue(r["orden"][0]["orienta_pero_no_descarta"])
        self.assertEqual(r["sin_utilidad_aqui"], ["salon"])

    def test_sin_cambios_no_exige_piezas(self):
        r = corta(datos(juego(), ("visitas",)), ("cambio_entorno", "falla_registro"))
        self.assertEqual(r["veredicto"], "nucleo_basta")
        self.assertEqual(r["procedencia"]["falla_registro"]["estado"], "no evaluable")

    def test_reconoce_que_no_alcanza(self):
        ciclo = lambda t, x: {"visitas": 1 + 0.25 * np.sin(t / 8)}
        r = corta(datos(juego(), ("visitas", "ventas_registradas"), ciclo), self.PIEZAS)
        self.assertEqual(r["veredicto"], "biblioteca_insuficiente")
        self.assertEqual(r["compatibles"], [])
        self.assertTrue(r["si_no_alcanza"]["mejores_intentos"])

    def test_mecanismo_ausente_imitado_no_se_da_por_afirmado(self):
        """Una pérdida súbita de clientes, sin causa en la biblioteca, no debe dejar piezas afirmadas."""
        golpe = lambda t, x: {"salida": 9.0 if 80 <= t < 95 else 1.0}
        r = corta(datos(juego(), ("ventas_registradas", "clientes_activos"), golpe), self.PIEZAS)
        self.assertNotIn("afirmada", responder.resumir("x", r)["piezas"].values())

    def test_respuesta_ignora_y_anota_observables_desconocidos(self):
        d = datos(juego(), ("visitas",))
        d["observables"]["ruido_de_calle"] = {"valores": [1.0] * 26}
        d["entradas"] = {**ENT, "calendario": None}
        limpio, ignorados = responder.preparar(d)
        self.assertEqual(ignorados, ["ruido_de_calle"])
        self.assertEqual(responder.resumir("x", corta(limpio, ("cambio_entorno",)))["veredicto"], "nucleo_basta")

    def test_precio_sin_serie_no_es_evaluable(self):
        d = datos(juego(), ("visitas",))
        d["entradas"] = {}
        prob = inf.Problema(d)
        self.assertIn("falta la entrada precio", inf.piezas_no_evaluables(prob)["precio_con_retardo"])

    def test_misma_semilla_mismo_resultado(self):
        d = datos(juego(ent_efecto=0.3, ent_fecha=90), ("visitas",))
        a, b = (corta(d, ("cambio_entorno",)) for _ in range(2))
        for r in (a, b):
            r["ronda"].pop("segundos")
        self.assertEqual(a, b)

    def test_entradas_invalidas(self):
        d = datos(juego(), ("visitas",))
        for cambio in ({"dias": 180}, {"observables": {}}, {"observables": {"clima": {"valores": []}}},
                       {"observables": {"visitas": {"valores": [100.0] * 26}}}):
            with self.assertRaises(ValueError):
                inf.Problema({**d, **cambio})


if __name__ == "__main__":
    unittest.main()
