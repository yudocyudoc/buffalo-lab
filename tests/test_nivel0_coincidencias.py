"""Cerrar sin esconder lo que se supone. Respuestas hechas a mano antes de cambiar el programa.

Sale de S02 y S06, los dos casos de GPT en que la versión f0f4d52 cerró la explicación antes de tiempo
(resultados/casos-gpt-2). Aquí los números son otros; los dos casos de GPT se comprueban aparte, al final.

Lo que decidió Enrique: cuando solo queda por descartar una coincidencia, cerrar como «suficiente si no hubo
coincidencias» y decir cuántas harían falta y qué efecto tendría la intervención en cada historia.
"""
from collections import Counter
import json
from pathlib import Path
import unittest

from prototipos.nivel0 import correr
from prototipos.nivel0.cierre import AGUANTA, afirmaciones, cierre
from prototipos.nivel0.nucleo import Accion, Investigacion, Objetivo, Sistema
from prototipos.nivel0.relato import contar

QUIETO, QUE_NO_BAJE = Objetivo(0, 0, 5), Objetivo(0, None, 5)
RESULTADOS = Path(correr.__file__).parent / "resultados"
FALLO, OTRO_LO_MOVIO = "«desagüe» quedó como se pidió (tramo 2)", "«desagüe» no cambió por su cuenta (tramo 2)"
LA_PROVOCO, APARECIO_SOLA = "la intervención no movió «otra salida» (tramo 2)", "«otra salida» sigue igual (tramo 2)"
LA_CERRO, TERMINO_SOLA = "la intervención no movió «otra salida» (tramo 3)", "«otra salida» sigue igual (tramo 3)"
LA_REABRIO, REAPARECIO_SOLA = "repetir la intervención mueve «otra salida» lo mismo (tramo 4)", "«otra salida» sigue igual (tramo 4)"


def solo(*supuestos):
    return frozenset(supuestos)


def recipiente(**mas):
    """Entran 5 y salen 7: baja 2 por minuto. A los diez minutos hay 80 litros."""
    acciones = {"mantener": Accion(0), "bajar": Accion(7, {"desagüe": -3}), "devolver": Accion(2, {"desagüe": 3}),
                "entrada +1": Accion(8, {"entrada": 1}), "entrada +2": Accion(10, {"entrada": 2}), **mas}
    i = Investigacion(Sistema("agua", ["entrada"], ["desagüe"], {"agua": 1, "entrada": 3, "desagüe": 2}, acciones, 300), [(0, 100), (5, 90), (10, 80)])
    i.medir("entrada", 5)
    return i


def seguir(i, accion, balance, entrada=None, desague=None):
    """Aplica la acción, lee dos veces en cuatro minutos y, si se dan los flujos, mide todo."""
    nivel = i.lecturas[-1][2]
    i.aplicar(accion)
    for minutos in (2, 4):
        i.leer(i.tramos[-1][0] + minutos, nivel + minutos * balance)
    if entrada is not None:
        i.medir("agua", nivel + 4 * balance), i.medir("entrada", entrada), i.medir("desagüe", desague)
    return i


class ElAjusteFalloOAlgoLoTapo(unittest.TestCase):
    """Se pide bajar el desagüe de 7 a 4 y se queda en 7."""

    def setUp(self):
        self.i = seguir(recipiente(), "bajar", -2, 5, 7)

    def test_son_dos_historias(self):
        self.assertCountEqual(self.i.explicaciones(), [solo(FALLO), solo(OTRO_LO_MOVIO)])
        self.assertEqual([contar(self.i, solo(s)) for s in (FALLO, OTRO_LO_MOVIO)],
                         ["«desagüe» no quedó como se pidió (tramo 2)", "«desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2)"])

    def test_el_efecto_es_uno_en_cada_historia(self):
        # Si falló, no hizo nada: 0. Si funcionó, hizo +3 y sin ella hoy habría 72 - 4·3 = 60.
        self.assertEqual([self.i._efecto_en(solo(s), 1, True) for s in (FALLO, OTRO_LO_MOVIO)], [(0, 0), (3, 3)])
        self.assertEqual((self.i.efecto(), self.i.sin_intervenir()), ((0, 3), (60, 72)))

    def test_no_dice_que_ya_se_sabe_cuanto_hizo(self):
        self.assertIsNone(self.i.que_medir(efecto=True))
        self.assertIsNone(self.i.que_medir(origen=True))
        self.assertEqual(self.i.que_medir(causa=True), [solo()])                # qué cambió sí se sabe: el desagüe

    def test_no_cierra_la_explicacion_por_suficiencia(self):
        c = cierre(self.i, QUIETO)["explicar"]
        self.assertEqual((c["razones"], c["pendiente"]), (["indistinguibilidad", "límite computacional"], None))

    def test_la_tabla_dice_que_el_efecto_no_se_sabe(self):
        estados = {a["afirmacion"]: a["estado"] for a in afirmaciones(self.i, QUIETO)}
        self.assertEqual(estados["la intervención cambió el balance en 0 (tramo 2)"], "en 1 de 2 explicaciones")
        self.assertEqual(estados["la intervención cambió el balance en 3 (tramo 2)"], "en 1 de 2 explicaciones")

    def test_a_medias_tambien(self):                                            # queda en 5: hizo 2, o hizo 3 y otro cambio le quitó 1
        i = seguir(recipiente(), "bajar", 0, 5, 5)
        self.assertEqual(({e: i._efecto_en(e, 1, True) for e in i.explicaciones()}), {solo(FALLO): (2, 2), solo(OTRO_LO_MOVIO): (3, 3)})

    def test_y_al_fijar_un_valor(self):                                         # se cierra y siguen saliendo 1: quitó 6, o quitó 7 y se reabrió
        i = seguir(recipiente(cerrar=Accion(4, fija={"desagüe": 0})), "cerrar", 4, 5, 1)
        self.assertEqual({e: i._efecto_en(e, 1, True) for e in i.explicaciones()}, {solo(FALLO): (6, 6), solo(OTRO_LO_MOVIO): (7, 7)})


class CadaRepeticionPideUnaCoincidenciaMas(unittest.TestCase):
    """Al bajar el desagüe se van 2 por otro lado: -2 + 3 - 2 = -1. Al devolverlo deja de irse. Y así cada vez."""

    def hasta(self, veces):
        i = recipiente()
        for n in range(veces):
            seguir(i, *(("bajar", -1, 5, 4) if n % 2 == 0 else ("devolver", -2, 5, 7)))
        return i

    def test_al_aplicar_no_cuesta_nada_al_deshacer_una_al_repetir_dos(self):
        self.assertCountEqual(self.hasta(1).explicaciones(), [solo(LA_PROVOCO), solo(APARECIO_SOLA)])
        dos = self.hasta(2)
        self.assertCountEqual(dos.explicaciones(), [solo(LA_PROVOCO), solo(APARECIO_SOLA, TERMINO_SOLA), solo(APARECIO_SOLA, LA_CERRO)])
        self.assertEqual((self.hasta(1).coincidencias(), dos.coincidencias()), ({}, {}))
        tres = self.hasta(3)
        self.assertEqual(tres.explicaciones(), [solo(LA_PROVOCO)])
        self.assertEqual(tres.coincidencias(), {solo(APARECIO_SOLA, b, c): 2 for b in (TERMINO_SOLA, LA_CERRO) for c in (REAPARECIO_SOLA, LA_REABRIO)})

    def test_a_la_cuarta_la_pura_coincidencia_pide_tres(self):
        # Si la segunda vez sí la provocó, al deshacer se cierra sin pedir nada más: esas dos siguen en 2. Si también la
        # segunda vez apareció sola, algo tuvo que cerrarla otra vez: 2 · 2 = 4 historias con 3.
        self.assertEqual(Counter(self.hasta(4).coincidencias().values()), {2: 2, 3: 4})

    def test_cierra_diciendo_que_supone(self):
        i = self.hasta(3)
        c = cierre(i, QUIETO)["explicar"]
        self.assertEqual((c["razones"], c["pendiente"]), (["suficiencia", "límite computacional"], None))
        self.assertEqual(c["supone"][0]["fallas_mas"], 2)
        historias = {s["que_no_paso"]: s.get("efecto_total") for s in c["supone"]}
        # Si la fuga fue ajena las dos veces, bajar el desagüe hizo los 3 enteros; en las demás, 3 - 2 = 1.
        self.assertEqual(historias["«otra salida» apareció por su cuenta (tramo 2) y terminó por su cuenta (tramo 3) y apareció por su cuenta (tramo 4)"], (3, 3))
        self.assertEqual(historias["«otra salida» apareció por su cuenta (tramo 2) y terminó por su cuenta (tramo 3); "
                                   "repetir la intervención no movió «otra salida» lo mismo (tramo 4)"], (1, 1))

    def test_cada_historia_lleva_su_nivel_sin_intervenir_y_su_accion(self):
        # Hay 80 - 4 - 8 - 4 = 64 litros. Sin la última intervención: 64 - 4·1 = 60, o 64 - 4·3 = 52 si la fuga fue ajena.
        r = {c["fallas_mas"]: c for c in correr.responder(self.hasta(3), QUIETO)["coincidencias"] if c["efecto_total"] == (3, 3)}[2]
        self.assertEqual((r["nivel_sin_intervenir"], r["mejor_accion_si_fuera_cierta"], r["la_accion_cumpliria"]), ((52, 52), ["entrada +1"], True))

    def test_dice_si_la_accion_seria_otra(self):
        # Todo devuelto, baja 2. Si bajar el desagüe abre la fuga, deja -1 y hace falta subir la entrada en 2 ($10). Si las
        # dos veces fue casualidad, bajarlo ($7) deja +1.
        i = self.hasta(4)
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, ["entrada +2"])
        mejores = {tuple(c["mejor_accion_si_fuera_cierta"]) for c in correr.responder(i, QUE_NO_BAJE)["coincidencias"] if c["fallas_mas"] == 3}
        self.assertEqual(mejores, {("bajar",)})


class LoNormalTambienSupone(unittest.TestCase):
    def test_si_todo_salio_como_se_pidio_supone_que_nada_se_tapo(self):
        # Se pidió 3 y bajó 3. También cuadra que no hiciera nada y el desagüe bajara 3 solo: dos cambios que se tapan.
        c = cierre(seguir(recipiente(), "bajar", 1, 5, 4), QUIETO)["explicar"]
        self.assertEqual(c["razones"], ["suficiencia"])
        self.assertEqual([(s["que_no_paso"], s["fallas_mas"]) for s in c["supone"]],
                         [("dos cambios a la vez en el mismo flujo que se taparan justo", 2)])

    def test_antes_de_intervenir_no_hay_a_quien_atribuir_nada(self):
        self.assertEqual(cierre(recipiente(), QUIETO)["explicar"]["supone"], [])


class HastaDondeSeBusco(unittest.TestCase):
    def test_lo_dice_siempre(self):
        for i in (recipiente(), seguir(recipiente(), "bajar", -2, 5, 7)):
            b = cierre(i, QUIETO)["explicar"]["busqueda"]
            self.assertEqual((b["hasta_fallas_mas"], b["encontradas"]), (1, len(i.alternativas())))

    def test_si_quedan_explicaciones_sin_examinar_es_una_razon_de_cierre(self):
        # El medidor marca 0 y el agua sube 1. También cuadra con tres fallas, sin que sobre ninguna: entran 4 desde que se
        # intervino, y las mediciones del agua (84) y de la entrada (5) están mal.
        i = seguir(recipiente(), "bajar", 0)
        i.medir("agua", 84), i.medir("entrada", 5), i.medir("desagüe", 4)
        c = cierre(i, QUIETO)["explicar"]
        self.assertEqual(c["busqueda"]["mas_alla"], "hay otras, sin examinar")
        self.assertEqual(c["razones"], ["suficiencia", "límite computacional"])

    def test_si_no_queda_ninguna_no_la_pone(self):
        c = cierre(seguir(recipiente(), "bajar", 1, 5, 4), QUIETO)["explicar"]
        self.assertEqual((c["busqueda"]["mas_alla"], "límite computacional" in c["razones"]), ("ninguna otra forma mínima de cuadrar", False))


class LaTablaCumpleSuLimite(unittest.TestCase):
    def test_una_medicion_suelta_puede_estar_mal_aunque_ya_haya_algo_que_explicar(self):
        # Nadie midió la entrada antes. Después da 5: si esa medición está mal, la entrada no se sabe. Eso es una falla.
        s = recipiente().sistema
        i = seguir(Investigacion(s, [(0, 100), (5, 90), (10, 80)]), "bajar", -1)
        i.medir("agua", 76), i.medir("entrada", 5)
        fila = next(a for a in afirmaciones(i, QUIETO) if a["afirmacion"] == "«entrada» es 5")
        self.assertEqual((fila["estado"], fila["para_actuar"], fila["para_explicar"]), ("medida", "no", "sí"))

    def test_medida_antes_y_despues_aguanta_una(self):
        fila = next(a for a in afirmaciones(seguir(recipiente(), "bajar", 1, 5, 4), QUIETO) if a["afirmacion"] == "«entrada» es 5")
        self.assertEqual((fila["para_explicar"], AGUANTA), ("aguanta una falla más", "aguanta una falla más"))


class LosDosCasosDeGPT(unittest.TestCase):
    """Ya son de desarrollo: que pasen confirma la corrección, no mide generalización."""

    def final(self, nombre):
        return correr.correr(json.loads((RESULTADOS / "casos-gpt-2" / "casos" / f"{nombre}.json").read_text(encoding="utf-8")))[-1]

    def test_s02(self):
        r = self.final("S02")
        self.assertEqual({(tuple(c["efecto_total"]), tuple(c["nivel_sin_intervenir"])) for c in r["coincidencias"]}, {((2, 2), (100, 100)), ((4, 4), (92, 92))})
        self.assertEqual({c["fallas_mas"] for c in r["coincidencias"]}, {2})
        self.assertIn("suficiencia", r["cierre"]["explicar"]["razones"])
        self.assertEqual(len(r["cierre"]["explicar"]["supone"]), 5)             # las cuatro, y la de siempre

    def test_s06(self):
        r = self.final("S06")
        self.assertEqual((r["efecto_total"], r["nivel_sin_intervenir"], len(r["explicaciones"])), ([0, 3], [75, 87], 2))
        self.assertIn("indistinguibilidad", r["cierre"]["explicar"]["razones"])
        self.assertIsNone(r["medir_para_saber_cuanto_hizo"])


class LoQueSeMidioIgualNoCambio(unittest.TestCase):
    def test_no_cuenta_como_movido_un_flujo_medido_igual_antes_y_despues(self):
        """En S08 y S10 la entrada se midió igual antes y después de la primera A: no la movió. Desde f0f4d52 había
        una explicación en que «la movió» cero, y 1cc0801 añadió una coincidencia igual. Se vio al comparar dos versiones."""
        for nombre in ("S08", "S10"):
            final = correr.correr(json.loads((RESULTADOS / "casos-gpt-2" / "casos" / f"{nombre}.json").read_text(encoding="utf-8")))[-1]
            historias = [*final["en_palabras"], *(c["en_palabras"] for c in final["coincidencias"])]
            self.assertEqual([h for h in historias if "movió «entrada» (tramo 2)" in h], [], nombre)


if __name__ == "__main__":
    unittest.main()
