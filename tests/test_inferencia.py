"""Pruebas del prototipo de SPEC-010 (borrador): biblioteca de piezas e inferencia inversa."""
import unittest

try:
    import numpy as np
    import scipy  # noqa: F401
except ImportError:
    raise unittest.SkipTest("El prototipo de inferencia requiere numpy y scipy")

from prototipos.inferencia import inferencia as inf, responder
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
        s = simular(al_azar(300), ENT, DIAS)
        for k, v in s.items():
            self.assertTrue(np.isfinite(v).all() and (v >= 0).all(), k)
        self.assertTrue((s["ventas_registradas"] <= s["compras"] + 1e-9).all())
        self.assertTrue((s["compras"] <= s["visitas"] + 1e-9).all())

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
        d = datos(juego(conversion=0.6), ("visitas", "ventas_registradas"))
        self.assertEqual(corta(d, self.PIEZAS)["veredicto"], "nucleo_basta")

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
