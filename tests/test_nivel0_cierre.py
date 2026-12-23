"""Qué se sabe del recipiente y por qué se deja de investigar. Respuestas a mano, escritas antes que `cierre.py`.

La tabla es de afirmaciones sobre el sistema. «Hace falta para actuar» quiere decir: siempre que fuera falsa, ya no
estaría asegurado que la acción elegida cumpla. Las razones de cierre son las seis aprobadas; pueden darse varias.
"""
import unittest

from prototipos.nivel0.cierre import afirmaciones, cierre
from tests.test_nivel0 import CONSTANTE, QUE_NO_BAJE, despues_de_actuar, recipiente
from tests.test_nivel0_origen import QUIETO, caso
from tests import test_nivel0_origen as origen

MEDIDA = "comprobada midiendo"


def filas(i, objetivo):
    return {a["afirmacion"]: (a["estado"], a["para_actuar"], a["para_explicar"]) for a in afirmaciones(i, objetivo)}


class LaTabla(unittest.TestCase):
    def test_el_ejemplo_aprobado(self):
        """Se bajó el desagüe de 5 a 3, el agua sigue bajando 1 y solo se comprobó el nivel: quedan seis explicaciones.
        Para que no cambie basta sumar 1 a la entrada: depende de cuánto baja, no de por dónde se va. Si no fueran 74 litros,
        el medidor se estaría desviando y el agua no bajaría 1."""
        i = despues_de_actuar()
        i.medir("agua", 74)
        t = filas(i, CONSTANTE)
        self.assertEqual(t["«agua» es 74"], (MEDIDA, "sí", "sí"))
        self.assertEqual(t["«desagüe» es 3"], ("en 4 de 6 explicaciones", "no", "sí"))
        self.assertEqual(t["«otra salida» es 1"], ("en 2 de 6 explicaciones", "no", "sí"))
        self.assertEqual(t["el balance es -1"][1:], ("sí", "sí"))
        self.assertTrue(t["el balance es -1"][0].startswith("deducida"))

    def test_quien_la_provoco_no_hace_falta_para_actuar_pero_si_para_explicar(self):
        t = filas(caso("R01", "antes de deshacer"), QUIETO)
        # 4 - 4 - 1 = -1. Aun con todo medido supone que no entra agua por otro lado: la fuga sería mayor.
        self.assertEqual(t["«otra salida» es 1"][1:], ("no", "sí"))
        self.assertRegex(t["«otra salida» es 1"][0], r"^deducida; depende de: .*«otra entrada» sigue igual \(tramo 2\)")
        self.assertEqual(t["la intervención movió «otra salida» (tramo 2)"], ("en 1 de 2 explicaciones", "no", "sí"))

    def test_lo_que_ya_paso_tambien_se_afirma(self):                                # en R01 la fuga ya terminó
        t = filas(caso("R01"), QUIETO)
        self.assertTrue(t["«otra salida» fue 1 (tramo 2)"][0].startswith("deducida"))
        self.assertEqual(t["la intervención movió «otra salida» (tramo 2)"][0], "en 1 de 3 explicaciones")

    def test_dice_de_que_supuestos_sale_lo_que_no_se_midio(self):
        # Sin medir el nivel, el balance depende de que el medidor no se desvíe; medido, ya no depende de nada solo.
        i = caso("R01")
        self.assertIn("«desvío del medidor» sigue igual (tramo 3)", filas(i, QUIETO)["el balance es -3"][0])
        i.medir("agua", 44)
        self.assertNotIn("desvío del medidor» sigue igual (tramo 3)", filas(i, QUIETO)["el balance es -3"][0])

    def test_sin_nada_que_explicar_mira_que_pasaria_con_una_falla(self):
        # Antes de actuar todo cuadra. Si el medidor se desviara, el agua no bajaría 2 y la acción fallaría; si tuviera un
        # error fijo habría otra cantidad de agua, pero bajaría lo mismo.
        t = filas(recipiente(), CONSTANTE)
        self.assertEqual((t["el balance es -2"][1], t["«agua» es 80"][1]), ("sí", "no"))


class PorQueSePara(unittest.TestCase):
    def revisar(self, i, objetivo, actuar, explicar):
        c = cierre(i, objetivo)
        self.assertEqual([(c[p]["razones"], c[p]["pendiente"]) for p in ("actuar", "explicar")], [actuar, explicar])

    def test_una_medicion_barata_cambiaria_la_respuesta_todavia_no_se_cierra(self):
        # Si es el medidor, no hacer nada cumple: medirlo cuesta 1 y evita gastar 5.
        c = cierre(despues_de_actuar(), QUE_NO_BAJE)["actuar"]
        self.assertEqual((c["razones"], c["pendiente"]), ([], {"medir": ["agua"], "costo": 1}))

    def test_si_medir_cuesta_mas_de_lo_que_ahorra_se_para(self):
        i = despues_de_actuar(costos={"agua": 20, "entrada": 3, "desagüe": 5})
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, ["entrada +1"])
        c = cierre(i, QUE_NO_BAJE)["actuar"]
        self.assertEqual((c["razones"], c["pendiente"]), (["suficiencia", "robustez", "límite económico"], None))

    def test_alcanza_para_actuar_y_no_para_explicar(self):
        # Con el nivel comprobado, sumar 1 cumple en las seis. Para explicar falta medir los dos flujos ($8), y ni así se
        # sabría si la intervención lo provocó: eso no lo separa ninguna medición ni ninguna acción de la lista.
        i = despues_de_actuar()
        i.medir("agua", 74)
        self.revisar(i, CONSTANTE, (["suficiencia", "robustez"], None), (["indistinguibilidad"], {"medir": ["desagüe", "entrada"], "costo": 8}))

    def test_queda_un_experimento(self):
        # Antes de deshacer, el experimento separa las dos que quedan; por eso todavía no hay razón para cerrar.
        self.revisar(caso("R01", "antes de deshacer"), QUIETO, (["suficiencia", "robustez"], None), ([], {"probar": ["ajuste D"], "costo": 3}))
        self.revisar(caso("R01"), QUIETO, (["suficiencia", "robustez"], None), (["indistinguibilidad", "límite computacional"], {"probar": ["ajuste A"], "costo": 6}))

    def test_un_dano_que_no_se_revierte_y_uno_ajeno_no_se_pueden_separar(self):
        # Si es ajeno, ninguna acción cumple. Si fue un daño, tampoco hay ninguna segura, pero no se sabe qué haría volver a
        # mover el desagüe. Yo había puesto «suficiencia»: olvidé esa parte.
        self.revisar(caso("R06"), QUIETO, (["indistinguibilidad"], None), (["indistinguibilidad", "límite computacional"], None))
        self.assertEqual(cierre(caso("R06"), QUIETO)["actuar"]["podrian_cumplir"], ["ajuste A", "ajuste C"])
        self.assertEqual({f[1] for f in filas(caso("R06"), QUIETO).values()}, {"todavía no se puede decidir"})

    def completo(self, nombre):
        import json
        from prototipos.nivel0 import correr
        c = json.loads((origen.GPT / "casos" / f"{nombre}.json").read_text(encoding="utf-8"))
        return correr.correr(c)[-1]

    def test_lo_que_no_se_midio_antes_ya_no_se_puede_saber(self):
        # R10: ¿cambió la entrada o el desagüe quedó mal? Hoy son 5 y 6; nadie midió cuánto eran antes.
        c = self.completo("R10")["cierre"]
        self.assertEqual((c["actuar"]["razones"], c["explicar"]["razones"]), (["suficiencia", "robustez"], ["indistinguibilidad", "límite material", "límite computacional"]))
        self.assertEqual(c["explicar"]["pendiente"], {"probar": ["ajuste D"], "costo": 3})      # separa solo si la movió la intervención

    def test_saber_que_nada_cumple_tambien_es_saber(self):
        c = self.completo("R07")["cierre"]
        self.assertEqual((c["actuar"]["razones"], c["explicar"]["razones"]), (["suficiencia"], ["suficiencia"]))

    def test_medido_todo_dos_veces_una_falla_sola_no_cambia_nada(self):
        dudas = {(a["para_actuar"], a["para_explicar"]) for a in self.completo("R02")["afirmaciones"]}
        self.assertEqual(dudas, {("aguanta una falla más", "aguanta una falla más")})

    def test_ninguna_pieza_alcanza(self):
        i = despues_de_actuar([(12, 78), (14, 77), (16, 76.5)])
        self.revisar(i, CONSTANTE, (["insuficiencia estructural"], None), (["insuficiencia estructural"], None))


if __name__ == "__main__":
    unittest.main()
