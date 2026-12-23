"""El método mínimo: nada sale en firme si se apoya solo en supuestos, y el modelo crece solo con lo comprobado."""
import unittest

try:
    import scipy  # noqa: F401
except ImportError:
    raise unittest.SkipTest("El método mínimo requiere numpy y scipy")

from prototipos import metodo_minimo as m

ESPERA, AFUERA = ("espera_aleja",), ("cambio_entorno",)


class NadaEnFirmeSoloConSupuestos(unittest.TestCase):
    def test_una_conclusion_sin_nada_medido_no_sale_en_firme(self):
        a = m.armar([(["S1", "D1"], "contratar"), ([m.DICE[ESPERA]], "la fila cuesta ventas")], [], ["M1"])
        self.assertEqual(m.estado(a, "contratar")[0], "sin comprobar")
        self.assertEqual(m.estado(a, "la fila cuesta ventas")[0], "sin comprobar")

    def test_lo_medido_mas_un_supuesto_queda_condicionado_y_lo_nombra(self):
        a = m.armar([(["M1", "S1"], "contratar")], [], ["M1"])
        self.assertEqual(m.estado(a, "contratar"), ("condicionado a", ["S1"]))

    def test_no_se_admite_una_conclusion_sin_premisas(self):
        with self.assertRaises(ValueError):
            m.armar([([], "contratar")], [], ["M1"])


class ElModeloCreceConLoComprobado(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.antes = m.registros(m.VERDAD)
        cls.vivas, cls.caen, _ = m.que_lo_produce(cls.antes)
        cls.datos = m.registros(m.VERDAD, m.ANTES + 42, 1)
        cls.despues, cls.caen_despues, caben = m.que_lo_produce(cls.datos)
        cls.a = m.apoyar(cls.antes, cls.caen, cls.datos, cls.despues, cls.caen_despues, caben)

    def test_antes_del_experimento_hay_dos_explicaciones_y_ninguna_causa(self):
        self.assertIn((), self.caen)
        self.assertEqual(set(self.vivas), {ESPERA, AFUERA})
        a = m.apoyar(self.antes, self.caen)
        self.assertEqual({r.consequent for r in a.justifications}, {m.BAJARON})

    def test_el_experimento_tumba_una_y_la_otra_entra_condicionada(self):
        self.assertEqual(set(self.despues), {ESPERA})
        self.assertEqual(m.estado(self.a, "Causa: " + m.DICE[ESPERA]), ("condicionado a", ["S1", "S2"]))
        self.assertEqual(m.estado(self.a, m.PAGA), ("condicionado a", ["D1", "S1", "S3"]))

    def test_al_retirar_el_supuesto_cae_la_causa_y_vuelve_la_rival(self):
        caen, vuelven = m.si_se_retira(self.a, "S1")
        self.assertIn("Causa: " + m.DICE[ESPERA], caen)
        self.assertIn(m.PAGA, caen)
        self.assertIn(m.DICE[AFUERA], vuelven)

    def test_si_la_causa_es_de_afuera_no_dice_que_contratar_paga(self):
        verdad = {"ent_efecto": 0.2, "ent_fecha": 35, "ent_retardo": 10}
        antes, datos = m.registros(verdad), m.registros(verdad, m.ANTES + 42, 1)
        _, caen, _ = m.que_lo_produce(antes)
        a = m.apoyar(antes, caen, datos, *m.que_lo_produce(datos))
        self.assertEqual({r.consequent for r in a.justifications}, {m.BAJARON})


if __name__ == "__main__":
    unittest.main()
