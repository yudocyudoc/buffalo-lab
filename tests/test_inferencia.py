"""Pruebas del prototipo de SPEC-010 (borrador): biblioteca de piezas e inferencia inversa."""
import unittest

try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    raise unittest.SkipTest("El prototipo de inferencia requiere numpy y scipy")

from prototipos.inferencia import inferencia as inf, responder, turno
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
