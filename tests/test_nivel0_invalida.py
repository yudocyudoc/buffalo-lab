"""Cuántas fallas invalidan una conclusión, qué tan plausibles son y qué pasa si nos equivocamos. Son tres preguntas.

Respuestas hechas a mano antes de cambiar el programa. Lo que pidió Enrique: que la tabla diga qué invalida cada
afirmación y con qué consecuencia, y que reconozca lo que no se sabe. Sin probabilidades y sin otro motor de decisión.

Una falla más se cuenta sobre la explicación preferida, la que pide menos. La consecuencia es la de las historias con
menos fallas en que la afirmación es falsa.
"""
import json
import unittest

from prototipos.nivel0 import correr
from prototipos.nivel0.__main__ import contar as pagina
from prototipos.nivel0.cierre import afirmaciones, recomendacion
from tests.test_nivel0 import CONSTANTE, despues_de_actuar
from tests.test_nivel0 import recipiente as sin_medir
from tests.test_nivel0_coincidencias import QUE_NO_BAJE, QUIETO, RESULTADOS, recipiente, seguir

EXPLICA = {"explicacion": "cambia", "intervencion": "no cambia", "costo": "desconocido"}
DECIDE = {**EXPLICA, "intervencion": "cambia"}
PODRIA = {**EXPLICA, "intervencion": "podría cambiar"}


def filas(i, objetivo):
    return {a["afirmacion"]: a for a in afirmaciones(i, objetivo)}


class Tabla(unittest.TestCase):
    def revisar(self, fila, fallas, con, consecuencia):
        self.assertEqual((fila["invalida"]["fallas_mas"], fila["consecuencia"]), (fallas, consecuencia))
        if con is not None:
            self.assertCountEqual(fila["invalida"]["con"], con)


class AntesDeActuar(Tabla):
    def test_una_falla_y_dos_consecuencias_distintas(self):
        """Baja 2 por minuto y nadie midió nada. Con un error fijo hay otra cantidad de agua, pero baja lo mismo y sumar 2
        sirve igual. Si el medidor se desvía, no baja 2 y sumar 2 ya no sirve."""
        t = filas(sin_medir(), CONSTANTE)
        error, desvio = "el medidor tiene un error fijo", "el medidor se desvía desde el principio"
        self.revisar(t["«agua» es 80"], 1, [error, desvio], PODRIA)
        self.revisar(t["el balance es -2"], 1, [desvio], DECIDE)


class ElVolumenMedido(Tabla):
    def test_lo_tumba_un_error_del_instrumento_y_cambia_la_intervencion(self):
        """Se bajó el desagüe en 2 y sigue bajando 1; se midieron 74 litros. Si no fueran 74, la medición estaría mal y el
        medidor se habría empezado a desviar: el agua ya no bajaría, y sumar 1 a la entrada la haría subir. Son dos fallas en
        lugar de la que se prefiere: una más."""
        i = despues_de_actuar()
        i.medir("agua", 74)
        fila = filas(i, CONSTANTE)["«agua» es 74"]
        self.assertEqual(fila["estado"], "medida")
        self.revisar(fila, 1, ["otra historia: la medición 2 («agua») está mal; el medidor empezó a desviarse (tramo 2)"], DECIDE)


class TodoSalioBien(Tabla):
    """Entran 5; se bajó el desagüe de 7 a 4; sube 1 por minuto. Se midió todo: 84 litros, 5 y 4."""

    def setUp(self):
        self.i = seguir(recipiente(), "bajar", 1, 5, 4)
        self.t = filas(self.i, QUE_NO_BAJE)

    def test_el_desague_necesita_dos_fallas_y_solo_cambia_la_explicacion(self):
        """La medición está mal y, además, algo entraba o salía sin declarar desde el principio: entonces el desagüe era otro,
        se bajó en 3 y quedó en otro. El balance no cambia, así que no hacer nada sirve igual."""
        self.revisar(self.t["«desagüe» es 4"], 2,
                     [f"la medición 4 («desagüe») está mal; ya había «otra {q}» desde el principio" for q in ("entrada", "salida")], EXPLICA)

    def test_el_volumen_necesita_dos_y_no_cambia_la_intervencion(self):
        """La medición mal y el medidor con un error fijo. Sube 1 igual, y no puede desbordarse: cuando el medidor marcó 100
        cabía en 300, así que hoy hay 284 como mucho, y en cinco minutos 289. Yo había puesto que cambiaba la intervención."""
        fila = self.t["«agua» es 84"]
        self.assertEqual(fila["estado"], "medida")
        self.revisar(fila, 2, ["el medidor tiene un error fijo; la medición 2 («agua») está mal"], EXPLICA)

    def test_el_balance_necesita_tres(self):
        # El medidor desviado; el nivel medido mal, o un error fijo que lo tape; y un flujo mal medido o uno sin declarar. Si
        # es otra entrada, sube más y no hacer nada sirve igual; si es otra salida, no. Yo había puesto que cambiaba siempre.
        fila = self.t["el balance es 1"]
        self.assertEqual((fila["invalida"]["fallas_mas"], fila["consecuencia"]), (3, PODRIA))
        self.assertEqual(self.t["«entrada» es 5"]["invalida"]["fallas_mas"], 3)

    def test_la_accion_es_condicionada_y_equivocarse_incumple_el_objetivo(self):
        """No hacer nada cumple mientras nada cambie por su cuenta: basta una falla de aquí en adelante. Con lo que ya pasó
        harían falta tres. Si aparece otra entrada, el recipiente podría desbordarse."""
        fila = recomendacion(self.i, QUE_NO_BAJE)
        self.assertEqual((fila["afirmacion"], fila["estado"]), ("«mantener» cumple el objetivo", "condicionada"))
        self.revisar(fila, 1, ["«entrada» cambió por su cuenta (tramo 3)", "«desagüe» cambió por su cuenta (tramo 3)",
                               "«otra entrada» apareció por su cuenta (tramo 3)", "«otra salida» apareció por su cuenta (tramo 3)"],
                     {"objetivo": "podría no cumplirse", "costo": "desconocido"})
        self.assertEqual(fila["invalida"]["fallas_mas_en_lo_ya_ocurrido"], 3)

    def test_que_ninguna_accion_cumpla_tambien_es_una_afirmacion(self):
        """Para que no suba ni baje habría que restar 1, y la lista no lo ofrece. Yo había puesto tres fallas, que el balance no
        sea +1. Bastan dos: la primera vez provocó algo y otro cambio lo tapó justo; repetirla podría volver a provocarlo. Ese
        otro cambio pudo ser ajeno o también suyo."""
        fila = recomendacion(self.i, QUIETO)
        self.assertEqual((fila["afirmacion"], fila["estado"]), ("ninguna acción de la lista cumple el objetivo", "condicionada"))
        self.revisar(fila, 2, [f"la intervención provocó «otra {a}» (tramo 2); «otra {b}» apareció por su cuenta (tramo 2)"
                               for a, b in (("entrada", "salida"), ("salida", "entrada"))]
                     + ["la intervención provocó «otra entrada» (tramo 2); la intervención provocó «otra salida» (tramo 2)"], {"objetivo": "alguna acción podría cumplirlo", "costo": "desconocido"})


class ElAjusteNoSeNota(Tabla):
    """Se pidió bajar el desagüe de 7 a 4 y se midió 7: falló, o funcionó y otro cambio lo tapó."""

    def setUp(self):
        self.i = seguir(recipiente(), "bajar", -2, 5, 7)
        self.t = filas(self.i, QUIETO)

    def test_lo_que_ya_es_falso_en_otra_explicacion_no_necesita_mas_fallas(self):
        self.revisar(self.t["la intervención cambió el balance en 0 (tramo 2)"], 0,
                     ["«desagüe» quedó como se pidió, pero otro cambio lo movió (tramo 2)"], EXPLICA)
        self.revisar(self.t["la intervención cambió el balance en 3 (tramo 2)"], 0, ["«desagüe» no quedó como se pidió (tramo 2)"], EXPLICA)

    def test_el_desague_necesita_una(self):
        # El desagüe sí bajó a 4, la medición está mal y salen 3 por otro lado: dos fallas en lugar de una.
        self.revisar(self.t["«desagüe» es 7"], 1, [f"otra historia: la medición 4 («desagüe») está mal; {quien} (tramo 2)"
                                                 for quien in ("la intervención provocó «otra salida»", "«otra salida» apareció por su cuenta")], EXPLICA)

    def test_la_entrada_y_el_balance_necesitan_dos(self):
        self.assertEqual([self.t[a]["invalida"]["fallas_mas"] for a in ("«entrada» es 5", "el balance es -2")], [2, 2])

    def test_la_accion_dice_que_puede_volver_a_fallar(self):
        """Sumar 2 a la entrada cumple en las dos. Puede fallar por lo mismo que quizá falló antes."""
        fila = recomendacion(self.i, QUIETO)
        self.assertEqual((fila["afirmacion"], fila["invalida"]["fallas_mas"]), ("«entrada +2» cumple el objetivo", 1))
        con = fila["invalida"]["con"]
        self.assertIn("«entrada» no quedó como se pidió (tramo 3)", con)
        self.assertIn("la intervención movió «desagüe» (tramo 3)", con)
        self.assertEqual(len(con), 8)       # la entrada: falló u otro la movió. Los otros tres flujos: lo hizo ella, o solos
        self.assertEqual(fila["invalida"]["fallas_mas_en_lo_ya_ocurrido"], 2)


class LoQueNoSeSabe(Tabla):
    def test_sin_una_accion_segura_no_se_recomienda_nada(self):
        i = seguir(recipiente(), "bajar", -1)                               # falta medir: hay seis historias o más
        self.assertIsNone(recomendacion(i, QUIETO))

    def test_siempre_dice_que_la_plausibilidad_y_el_costo_no_se_conocen(self):
        """Ningún caso trae qué tan seguido falla cada cosa, si varias comparten una causa, ni cuánto cuesta equivocarse."""
        for nombre in ("S02", "S06", "S07"):
            caso = json.loads((RESULTADOS / "casos-gpt-2" / "casos" / f"{nombre}.json").read_text(encoding="utf-8"))
            final = correr.correr(caso)[-1]
            tabla = [*final["afirmaciones"], *filter(None, [final["recomendacion"]])]
            self.assertEqual((len(tabla) > 4, final["recomendacion"] is None), (True, nombre == "S02"))
            self.assertEqual({(a["invalida"]["plausibilidad"], a["consecuencia"]["costo"]) for a in tabla}, {("desconocida", "desconocido")}, nombre)

    def test_en_s02_la_coincidencia_ya_no_se_esconde_detras_de_aguanta_una_falla(self):
        """El efecto de la última A es 2 salvo que haya dos coincidencias; entonces es 4."""
        caso = json.loads((RESULTADOS / "casos-gpt-2" / "casos" / "S02.json").read_text(encoding="utf-8"))
        fila = next(a for a in correr.correr(caso)[-1]["afirmaciones"] if a["afirmacion"] == "la intervención cambió el balance en 2 (tramo 4)")
        self.assertEqual((fila["invalida"]["fallas_mas"], fila["consecuencia"]["intervencion"]), (2, "sin decidir"))

    def test_ninguna_afirmacion_es_absoluta(self):
        for i, objetivo in ((sin_medir(), CONSTANTE), (seguir(recipiente(), "bajar", 1, 5, 4), QUE_NO_BAJE)):
            self.assertTrue(all(a["invalida"]["fallas_mas"] is not None for a in filas(i, objetivo).values()))


class LaPagina(unittest.TestCase):
    def test_tiene_las_cuatro_columnas_y_dice_lo_que_no_sabe(self):
        texto = pagina()
        self.assertIn("| Afirmación | Estado | Qué la invalida | Consecuencia |", texto)
        self.assertIn("Qué tan plausibles son esas fallas: desconocido", texto)
        self.assertIn("Cuánto costaría equivocarse: desconocido", texto)
        self.assertNotIn("no está en duda", texto)


if __name__ == "__main__":
    unittest.main()
