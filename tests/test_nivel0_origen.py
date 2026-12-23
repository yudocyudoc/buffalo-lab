"""¿Quién lo provocó? Los mismos hechos pueden tener varios orígenes, y contar supuestos no decide entre ellos.

Sale de R01 y R06, los dos casos de GPT en que la versión de927c7 afirmó un origen que sus datos no permitían afirmar
(resultados/casos-gpt-1). Las respuestas se hicieron a mano antes de cambiar el núcleo; la cuenta va al lado.
"""
import json
from pathlib import Path
import unittest
from fractions import Fraction as F

from prototipos.nivel0 import correr
from prototipos.nivel0.nucleo import Accion, Investigacion, Objetivo, Sistema
from prototipos.nivel0.relato import contar
from tests import nivel0_referencia as ref

GPT = Path(correr.__file__).parent / "resultados" / "casos-gpt-1"
QUIETO = Objetivo(0, 0, 6)
APARECIO_SOLA, LA_PROVOCO = "«otra salida» sigue igual (tramo 2)", "la intervención no movió «otra salida» (tramo 2)"
TERMINO_SOLA, LA_CERRO_DESHACER = "«otra salida» sigue igual (tramo 3)", "la intervención no movió «otra salida» (tramo 3)"
VUELVE = "«otra salida» vuelve atrás al deshacer la intervención (tramo 3)"


def solo(*supuestos):
    return frozenset(supuestos)


def caso(nombre, hasta=None):
    """El caso de GPT, con las mediciones que trae, hasta después de deshacer la intervención."""
    c = json.loads((GPT / "casos" / f"{nombre}.json").read_text(encoding="utf-8"))
    i, _ = correr.abrir(c)
    medir, aplicar, investigar, probar = c["pasos"][:4]
    i.medir(medir["medir"], medir["valor"])
    i.aplicar(aplicar["aplicar"])
    for t, v in aplicar["lecturas"]:
        i.leer(t, v)
    for q, v in investigar["investigar"].items():
        i.medir(q, v)
    if hasta != "antes de deshacer":
        i.aplicar("ajuste D")
        for t, v in probar["probar"]["ajuste D"]:
            i.leer(t, v)
    return i


class R01_LaFugaDesapareceAlDeshacer(unittest.TestCase):
    """Entran 4; salen 7, 4 y otra vez 7. Con el ajuste A se van 1 más por otro lado, y al deshacerlo dejan de irse."""
    HISTORIAS = [solo(LA_PROVOCO), solo(APARECIO_SOLA, TERMINO_SOLA), solo(APARECIO_SOLA, LA_CERRO_DESHACER)]

    def test_nombra_todos_los_origenes_que_dan_los_mismos_datos(self):
        i = caso("R01")
        self.assertCountEqual(i.explicaciones(), self.HISTORIAS)
        self.assertEqual([contar(i, e) for e in self.HISTORIAS],
                         ["la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3)",
                          "«otra salida» apareció por su cuenta (tramo 2) y terminó por su cuenta (tramo 3)",
                          "«otra salida» apareció por su cuenta (tramo 2) y deshacer la intervención la terminó (tramo 3)"])

    def test_sabe_que_paso_pero_no_quien_lo_provoco(self):
        i = caso("R01")
        self.assertEqual(i.que_medir(causa=True), [solo()])
        self.assertIsNone(i.que_medir(origen=True))
        self.assertEqual(i.efecto(tramo=2), (3, 3))
        self.assertEqual(i.efecto(total=True, tramo=2), (2, 3))             # -3 + 1 si la provocó; si no, los 3 enteros

    def test_la_recomendacion_dice_si_cambia_segun_cual_sea_cierta(self):
        # Si la provocó, repetir A la abre otra vez: 4 - 4 - 1 = -1, y hace falta B: 4 + 3 - 7 = 0. Si terminó sola, con A
        # basta: 4 - 4 = 0, por $6 y no $9.
        i = caso("R01")
        d = i.decidir(QUIETO)
        self.assertEqual((d.acciones, d.costo, d.medir), (["ajuste B"], 9, []))
        self.assertEqual({e: d.segun[e] for e in self.HISTORIAS},
                         {self.HISTORIAS[0]: ["ajuste B"], self.HISTORIAS[1]: ["ajuste A"], self.HISTORIAS[2]: ["ajuste A"]})

    def test_repetir_la_intervencion_las_separaria(self):
        self.assertEqual(caso("R01").que_probar()["ajuste A"],
                         {self.HISTORIAS[0]: (-1, -1), self.HISTORIAS[1]: (0, 0), self.HISTORIAS[2]: (0, 0)})

    def test_si_al_repetirla_vuelve_la_coincidencia_ya_pide_dos_fallas_mas(self):
        i = caso("R01")
        i.aplicar("ajuste A")
        i.leer(20, 42), i.leer(22, 40)                                      # 44, 42, 40: otra vez -1
        self.assertEqual(i.explicaciones(), [solo(LA_PROVOCO)])
        self.assertEqual((i.efecto(total=True, tramo=2), i.efecto(total=True)), ((2, 2), (2, 2)))

    def test_si_al_repetirla_no_vuelve_todas_piden_dos_fallas(self):
        i = caso("R01")
        i.medir("entrada", 4), i.medir("desagüe", 7)
        i.aplicar("ajuste A")
        i.leer(20, 44), i.leer(22, 44)
        i.medir("agua", 44), i.medir("entrada", 4), i.medir("desagüe", 4)
        otra = solo(LA_PROVOCO, "repetir la intervención mueve «otra salida» lo mismo (tramo 4)")
        # O la fuga está y la tapa una entrada de 1 que nadie mide: desde que se deshizo, si seguía; si volvió, desde ahora.
        tapada = [solo(APARECIO_SOLA, "«otra entrada» sigue igual (tramo 3)"), solo(LA_PROVOCO, "«otra entrada» sigue igual (tramo 4)"),
                  solo(APARECIO_SOLA, "la intervención no movió «otra entrada» (tramo 3)"),
                  solo(LA_PROVOCO, "repetir la intervención mueve «otra entrada» lo mismo (tramo 4)")]
        self.assertCountEqual(i.explicaciones(), [*self.HISTORIAS[1:], otra, *tapada])
        self.assertEqual(contar(i, otra), "la intervención provocó «otra salida» (tramo 2), que volvió atrás al deshacerla (tramo 3); "
                                          "repetir la intervención no movió «otra salida» lo mismo (tramo 4)")
        self.assertEqual(i.efecto(total=True), (2, 3))                      # 2 si la volvió a abrir y otra cosa la tapa


class R06_LaFugaSigueAlDeshacer(unittest.TestCase):
    """Entran 5; salen 8, 5 y otra vez 8. Con el ajuste A se va 1 más por otro lado, y al deshacerlo se sigue yendo."""
    HISTORIAS = [solo(APARECIO_SOLA), solo(LA_PROVOCO, VUELVE)]

    def test_nombra_tambien_el_dano_que_no_se_revierte(self):
        i = caso("R06")
        self.assertCountEqual(i.explicaciones(), self.HISTORIAS)
        self.assertEqual([contar(i, e) for e in self.HISTORIAS],
                         ["«otra salida» apareció por su cuenta (tramo 2)",
                          "la intervención provocó «otra salida» (tramo 2), que no volvió atrás al deshacerla (tramo 3)"])

    def test_no_dice_que_ya_se_sabe_el_origen(self):
        i = caso("R06")
        self.assertEqual(i.que_medir(causa=True), [solo()])
        self.assertIsNone(i.que_medir(origen=True))
        self.assertEqual(i.piezas(), {"otra salida": (1, 1)})
        self.assertEqual(i.efecto(total=True, tramo=2), (2, 3))
        self.assertEqual(i.efecto(total=True), (-3, -3))                    # deshacer soltó 3 y no cerró nada

    def test_ninguna_accion_cumple_sea_cual_sea_el_origen(self):            # falta 4 y lo más que se recupera es 3
        d = caso("R06").decidir(QUIETO)
        self.assertEqual((d.acciones, d.costo), ([], None))
        self.assertEqual({e: d.segun[e] for e in self.HISTORIAS}, {e: [] for e in self.HISTORIAS})

    def test_de_un_dano_que_no_volvio_no_promete_cuanto_haria_repetirlo(self):
        i = caso("R06")
        self.assertEqual(i.vale("balance", accion="ajuste B"), (-1, -1))
        self.assertIsNone(i.vale("balance", accion="ajuste A")[0])          # pudo quedarse así o agrandarse
        self.assertEqual(i.que_probar(), {})


class LaMismaDudaEnOtraParte(unittest.TestCase):
    """Nada de esto depende de que sea una salida, ni de que la intervención se deshaga."""

    def recipiente(self, acciones):
        s = Sistema("agua", ["entrada"], ["desagüe"], {"agua": 1, "entrada": 3, "desagüe": 2},
                    {n: Accion(c, cambia) for n, (c, cambia) in {"mantener": (0, {}), **acciones}.items()})
        i = Investigacion(s, [(0, 100), (5, 90), (10, 80)])
        i.medir("entrada", 5)                                               # 5 - 7 = -2
        return i

    def test_un_flujo_declarado_que_baja_y_no_vuelve(self):
        i = self.recipiente({"bajar": (7, {"desagüe": -2}), "devolver": (2, {"desagüe": 2})})
        i.aplicar("bajar")
        i.leer(12, 78), i.leer(14, 76)                                      # se esperaba 80: -1
        i.medir("agua", 76), i.medir("entrada", 4), i.medir("desagüe", 5)
        i.aplicar("devolver")
        i.leer(16, 70), i.leer(18, 64)                                      # 4 - 7 = -3
        self.assertCountEqual([contar(i, e) for e in i.explicaciones()],
                              ["«entrada» cambió por su cuenta (tramo 2)",
                               "la intervención movió «entrada» (tramo 2), que no volvió atrás al deshacerla (tramo 3)"])

    def test_llevarla_mas_lejos_y_que_crezca_otra_vez(self):
        # Bajar 1 y luego 1 más. La fuga es de 1 y después de 2: -2 + 1 - 1 = -2, y -2 + 2 - 2 = -2.
        i = self.recipiente({"bajar": (7, {"desagüe": -1}), "bajar otro poco": (7, {"desagüe": -1})})
        i.medir("desagüe", 7)
        for accion, lecturas, sale in (("bajar", ((12, 76), (14, 72)), 6), ("bajar otro poco", ((16, 68), (18, 64)), 5)):
            i.aplicar(accion)
            for t, v in lecturas:
                i.leer(t, v)
            i.medir("agua", v), i.medir("entrada", 5), i.medir("desagüe", sale)
        self.assertCountEqual(i.explicaciones(), [solo(LA_PROVOCO), solo(APARECIO_SOLA, TERMINO_SOLA), solo(APARECIO_SOLA, LA_CERRO_DESHACER)])
        self.assertEqual(i.efecto(total=True, tramo=2), (0, 1))

    def test_si_repetirla_ya_no_puede_hacer_lo_mismo_dice_que_no_sabe(self):
        """Encontrado rompiendo el código a propósito; de927c7 también se caía aquí. Al bajar el desagüe la entrada pasó de 5
        a 1 y al devolverlo regresó. Después se baja la entrada a 3: volver a quitarle 4 la dejaría en -1."""
        i = self.recipiente({"bajar": (7, {"desagüe": -2}), "devolver": (2, {"desagüe": 2}), "menos entrada": (1, {"entrada": -2})})
        for accion, lecturas, entra, sale in (("bajar", ((12, 72), (14, 64)), 1, 5), ("devolver", ((16, 60), (18, 56)), 5, 7),
                                              ("menos entrada", ((20, 48), (22, 40)), 3, 7)):
            i.aplicar(accion)
            for t, v in lecturas:
                i.leer(t, v)
            i.medir("agua", v), i.medir("entrada", entra), i.medir("desagüe", sale)
        provocada = solo("la intervención no movió «entrada» (tramo 2)")
        self.assertIn(provocada, i.explicaciones())
        self.assertEqual(i.vale("balance", accion="bajar"), (None, None))
        self.assertEqual((i.decidir(QUIETO).acciones, i.decidir(QUIETO).segun[provocada]), ([], []))

    def test_sin_nada_que_explicar_no_inventa_historias(self):
        i = self.recipiente({"bajar": (7, {"desagüe": -2}), "devolver": (2, {"desagüe": 2})})
        i.aplicar("bajar"), i.leer(14, 80), i.aplicar("devolver"), i.leer(18, 72)
        self.assertEqual(i.explicaciones(), [solo()])


class LoQueSeSupone(unittest.TestCase):
    def test_declara_que_prefiere_la_de_menos_fallas(self):
        """Las que cuentan otros hechos con una falla más no se afirman ni se esconden, y dice si aguanta la acción."""
        i = caso("R01")
        otras = i.alternativas()
        self.assertFalse(set(otras) & set(i.explicaciones()))
        # Si la fuga sigue y además entra 1 más desde que se deshizo, hoy también marca -3: B deja 5 + 3 - 7 - 1 = 0.
        self.assertIn(solo(APARECIO_SOLA, "«entrada» sigue igual (tramo 3)"), otras)
        # Si la fuga sigue y lo que cambió es el medidor, hoy el balance es -4 aunque marque -3: B lo deja en -1.
        aguanta = i.decidir(QUIETO).si_hay_otra_falla
        self.assertIs(aguanta[solo(APARECIO_SOLA, "«entrada» sigue igual (tramo 3)")], True)
        self.assertIs(aguanta[solo(APARECIO_SOLA, "«desvío del medidor» sigue igual (tramo 3)")], False)


class ElMedidorYElAgua(unittest.TestCase):
    def test_r04_lo_que_registro_el_medidor_no_es_lo_que_cambio(self):      # 1/2 de -3/2 a 1/2; el agua, de -3/2 a 0
        c = json.loads((GPT / "casos" / "R04.json").read_text(encoding="utf-8"))
        r = correr.legible(correr.correr(c))[-1]
        self.assertEqual((r["cambio_registrado"], r["cambio_fisico"], r["piezas"]),
                         ([2, 2], ["3/2", "3/2"], {"desvío del medidor": ["1/2", "1/2"]}))

    def test_sin_comprobar_el_medidor_solo_el_registrado_es_seguro(self):
        i = caso("R01", "antes de deshacer")
        self.assertEqual((i.cambio_registrado(), i.cambio_fisico()), ((2, 2), (2, 2)))


class R08_LasParejas(unittest.TestCase):
    """Entrada 4 medida antes. El agua baja 5; se pide bajar el desagüe en 5 y baja 3. Después: 92 litros, entrada 3, desagüe 6.

    La referencia escribe las ecuaciones aparte y prueba las 78 parejas de fallas posibles, y las 13 fallas solas.
    n nivel inicial, c error fijo; e entrada, d desagüe, s otra salida, i otra entrada, w desvío; 0 antes y 1 después."""
    LECTURAS = [({"n": 1, "c": 1}, 150), ({"e0": 1, "d0": -1, "s0": -1, "i0": 1, "w0": 1}, -5),
                ({"e1": 1, "d1": -1, "s1": -1, "i1": 1, "w1": 1}, -3)]
    SUPUESTOS = {"error fijo": ({"c": 1}, 0), "otra salida antes": ({"s0": 1}, 0), "otra entrada antes": ({"i0": 1}, 0), "desvío antes": ({"w0": 1}, 0),
                 "cambia entrada": ({"e1": 1, "e0": -1}, 0), "cambia otra salida": ({"s1": 1, "s0": -1}, 0),
                 "cambia otra entrada": ({"i1": 1, "i0": -1}, 0), "cambia desvío": ({"w1": 1, "w0": -1}, 0), "ajuste mal hecho": ({"d1": 1, "d0": -1}, -5),
                 "medición 1": ({"e0": 1}, 4), "medición 3": ({"e1": 1}, 3), "medición 4": ({"d1": 1}, 6),
                 "medición 2": ({"n": 1, **{q + k: signo * dura for q, signo in (("e", 1), ("d", -1), ("s", -1), ("i", 1)) for k, dura in (("0", 8), ("1", 6))}}, 92)}
    FLUJOS = [q + k for q in "edsi" for k in "01"]

    def test_son_validas_y_no_falta_ninguna(self):
        self.assertEqual(ref.fallas_que_cuadran(self.LECTURAS, self.SUPUESTOS, 1, self.FLUJOS), {})
        parejas = ref.fallas_que_cuadran(self.LECTURAS, self.SUPUESTOS, 2, self.FLUJOS)
        hechos = {p: tuple(v[q] for q in ("e0", "e1", "d0", "d1")) for p, v in parejas.items()}
        self.assertEqual(hechos, {solo("cambia entrada", "ajuste mal hecho"): (4, 3, 9, 6),        # la que construyó GPT
                                  solo("medición 1", "cambia entrada"): (6, 3, 11, 6),
                                  solo("medición 1", "ajuste mal hecho"): (3, 3, 8, 6)})
        # Son tres historias. La entrada pudo cambiar sola o por la intervención; el desagüe quedar mal porque el ajuste falló o
        # porque otro cambio lo movió. Las dos cosas, 2 · 2; solo la entrada, 2; solo el desagüe, 2: ocho.
        c = json.loads((GPT / "casos" / "R08.json").read_text(encoding="utf-8"))
        SOLA, MOVIDA = "«entrada» sigue igual (tramo 2)", "la intervención no movió «entrada» (tramo 2)"
        MAL_HECHO, MAL_MEDIDA = "«desagüe» quedó como se pidió (tramo 2)", "la medición 1 («entrada») es exacta"
        OTRO = "«desagüe» no cambió por su cuenta (tramo 2)"
        self.assertCountEqual([set(e) for e in correr.correr(c)[-1]["explicaciones"]],
                              [{SOLA, MAL_HECHO}, {MOVIDA, MAL_HECHO}, {MAL_MEDIDA, SOLA}, {MAL_MEDIDA, MOVIDA}, {MAL_MEDIDA, MAL_HECHO},
                               {SOLA, OTRO}, {MOVIDA, OTRO}, {MAL_MEDIDA, OTRO}])


class ConHistoriasAlAzar(unittest.TestCase):
    """La referencia no importa el núcleo: simula cada historia y se queda con las que dan las mismas lecturas."""

    def test_no_descarta_la_cierta_y_recomienda_lo_mismo_que_la_referencia(self):
        for semilla in range(40000, 40040):
            with self.subTest(semilla=semilla):
                h = ref.historia(semilla)
                s = Sistema("agua", ["a"], ["b"], {"agua": 1, "a": 1, "b": 1}, {n: Accion(c, m) for n, (c, m) in h.acciones.items()})
                i = Investigacion(s, h.lecturas[0])
                i.medir("a", h.medidas[0]["a"])
                for k, accion in ((1, "actuar"), (2, "deshacer")):
                    i.aplicar(accion)
                    for t, v in h.lecturas[k]:
                        i.leer(t, v)
                    for q in ("agua", "a", "b"):
                        i.medir(q, h.medidas[k][q])
                self.assertEqual(i.efecto(total=True, tramo=2), h.efecto_total)
                self.assertIsNone(i.que_medir(origen=True))
                d = i.decidir(Objetivo(0, 0, 5))
                self.assertEqual(set(d.acciones), h.mejores)
                self.assertEqual({frozenset(x) for x in d.segun.values()}, h.mejores_segun)


if __name__ == "__main__":
    unittest.main()
