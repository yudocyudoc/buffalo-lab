"""Quien dirige, en otro recipiente que el de las doce investigaciones. Respuestas a mano, escritas antes que `dirigir.py`.

De 200 a 191 en tres minutos. Entran 4 y salen 7. Aquí lo más barato de medir es el drenaje ($2); luego el agua ($4) y la
llave ($6). Una fuga de 1 se compensa abriendo la llave en 1 ($8).
"""
import ast
import json
from pathlib import Path
import unittest

from prototipos.nivel0 import dirigir as modulo
from prototipos.nivel0.dirigir import dirigir
from prototipos.nivel0.doce.calificar import JUSTIFICA, gasto
from prototipos.nivel0.doce.simulador import MUNDOS, Simulador

BAJAR, DEVOLVER, ABRIR = "drenaje -3", "drenaje +3", "llave +1"
OTRO = {"acumulacion": "agua", "entradas": ["llave"], "salidas": ["drenaje"], "lecturas": [[0, 200], [1, 197], [2, 194], [3, 191]],
        "costos": {"agua": 4, "llave": 6, "drenaje": 2},
        "acciones": {"nada": {"costo": 0}, BAJAR: {"costo": 5, "cambia": {"drenaje": -3}}, DEVOLVER: {"costo": 5, "cambia": {"drenaje": 3}},
                     ABRIR: {"costo": 8, "cambia": {"llave": 1}}, "llave +3": {"costo": 12, "cambia": {"llave": 3}}},
        "objetivo": {"cambio_min": 0, "cambio_max": 0, "horizonte": 8}, "limites": {"presupuesto": 100, "minutos": 60, "nivel_minimo": 100}}


def investigar(mundo, preguntas, **limites):
    encargo = {**OTRO, "preguntas": list(preguntas), "limites": {**OTRO["limites"], **limites}}
    simulador = Simulador(mundo, encargo, entra=4, sale=7)
    acta = dirigir(json.loads(json.dumps(encargo)), simulador.pedir)
    hizo = lambda que: [o[que] for o in simulador.pedidas if que in o]
    return acta, hizo("medir"), hizo("aplicar"), gasto(simulador.pedidas, encargo)


class DecideQueHacer(unittest.TestCase):
    def revisar(self, mundo, preguntas, mide, aplica, costo, razones, **limites):
        acta, medidas, aplicadas, pagado = investigar(mundo, preguntas, **limites)
        self.assertEqual((medidas, aplicadas, pagado), (mide, aplica, costo))
        for pregunta, razon in razones.items():
            self.assertIn(razon, acta["cierre"][pregunta]["razones"])
        return acta

    def test_para_actuar_no_mide_si_nada_falla(self):                       # -3 + 3 = 0, entre lo que entre
        acta = self.revisar("nada falla", ["actuar"], [], [BAJAR], 5, {"actuar": "suficiencia"})
        self.assertIsNone(acta["cierre"]["explicar"])
        r = acta["cierre"]["actuar"]["recomendacion"]                       # basta una: que un flujo cambie de aquí en adelante
        self.assertEqual((r["afirmacion"], r["invalida"]["fallas_mas"]), ("«nada» cumple el objetivo", 1))

    def test_los_precios_cambian_el_orden(self):
        # Línea base con el drenaje (2). Marca 190 y 189 donde se esperaba 191. Drenaje (2): 4, como se pidió. Agua (4): 191. Es el
        # medidor, y la llave ya no hace falta. 2 + 5 + 2 + 4.
        self.revisar("medidor defectuoso", ["explicar"], ["drenaje", "drenaje", "agua"], [BAJAR], 13, {"explicar": "suficiencia"})

    def test_explica_hasta_el_origen(self):                                 # 2 + 5 + (2 + 4 + 6) + 5 + 5
        acta = self.revisar("fuga inducida", ["explicar"], ["drenaje", "drenaje", "agua", "llave"], [BAJAR, DEVOLVER, BAJAR], 29, {"explicar": "suficiencia"})
        self.assertEqual(acta["piezas"], {"otra salida": [1, 1]})

    def test_se_detiene_donde_se_acaba_el_presupuesto(self):                # 2 + 5 + 12 = 19, y el experimento cuesta 5
        acta = self.revisar("fuga inducida", ["explicar"], ["drenaje", "drenaje", "agua", "llave"], [BAJAR], 19, {"explicar": "límite económico"}, presupuesto=20)
        self.assertIn(DEVOLVER, str(acta["cierre"]["explicar"]["sin_hacer"]))

    def test_no_baja_del_nivel_permitido(self):                             # hay 189; devolver lo dejaría en 183 o 181
        acta = self.revisar("fuga inducida", ["explicar"], ["drenaje", "drenaje", "agua", "llave"], [BAJAR], 19, {"explicar": "riesgo no admitido"}, nivel_minimo=185)
        self.assertIn(DEVOLVER, str(acta["cierre"]["explicar"]["sin_hacer"]))

    def test_la_prioridad_decide_si_experimenta_antes_de_arreglar(self):
        # Primero actuar: línea base 2, bajar 5, agua 4, abrir 8; luego drenaje 2 y llave 6. El experimento desharía lo arreglado.
        self.revisar("fuga inducida", ["actuar", "explicar"], ["drenaje", "agua", "drenaje", "llave"], [BAJAR, ABRIR], 27,
                     {"actuar": "suficiencia", "explicar": "riesgo no admitido"})
        # Primero explicar: los 29 de arriba, y al final abrir la llave: 5 - 4 - 1 = 0.
        self.revisar("fuga inducida", ["explicar", "actuar"], ["drenaje", "drenaje", "agua", "llave"], [BAJAR, DEVOLVER, BAJAR, ABRIR], 37,
                     {"actuar": "suficiencia", "explicar": "suficiencia"})

    def test_si_ninguna_pieza_alcanza_lo_dice_y_para(self):
        lecturas = iter([[4, 190.5], [5, 188.5]])                           # baja 0.5 y luego 2: ninguna recta
        acta = dirigir({**OTRO, "preguntas": ["actuar"]}, lambda orden: next(lecturas) if "esperar" in orden else None)
        self.assertEqual(acta["cierre"]["actuar"]["razones"], ["insuficiencia estructural"])


class LoQueAnunciaEsLoQuePasa(unittest.TestCase):
    """Añadida después de la primera corrida: anunciaba que el experimento dejaría una sola explicación, y quedaban dos."""

    def test_dice_que_explicaciones_dejaria_el_experimento(self):
        for mundo, marca, quedan in (("fuga independiente", 181, 2), ("fuga inducida", 183, 3)):
            # -4: ya estaba, o es un daño que no vuelve. -3: se cerró al devolver, o apareció sola y terminó, sola o por devolver.
            acta, *_ = investigar(mundo, ["explicar"])
            turno = next(t for t in acta["turnos"] if t["orden"].get("aplicar") == DEVOLVER)
            anuncio = next(c["entonces"] for c in turno["cambiaria"] if f"marca {marca} " in c["si"])
            self.assertEqual(len(anuncio.split("; o bien, ")), quedan, anuncio)
            if mundo == "fuga independiente":
                self.assertEqual(anuncio, "quedan: " + "; o bien, ".join(acta["en_palabras"]))


class NoSabeEnQueMundoEsta(unittest.TestCase):
    PROPOSITOS = (["actuar"], ["explicar"], ["actuar", "explicar"], ["explicar", "actuar"])

    def test_no_importa_el_simulador_ni_lo_esperado(self):
        importa = {a.name for n in ast.walk(ast.parse(Path(modulo.__file__).read_text(encoding="utf-8"))) if isinstance(n, (ast.Import, ast.ImportFrom))
                   for a in [*n.names, ast.alias(getattr(n, "module", None) or "")]}
        self.assertFalse([m for m in importa if "simulador" in m.lower() or "doce" in m or "calificar" in m or "mundo" in m.lower()])

    def test_mientras_le_contesten_lo_mismo_ordena_lo_mismo(self):
        for preguntas in self.PROPOSITOS:
            actas = [investigar(m, preguntas)[0]["turnos"] for m in MUNDOS]
            for una in actas:
                for otra in actas:
                    for a, b in zip(una, otra):
                        self.assertEqual({k: v for k, v in a.items() if k != "respuesta"}, {k: v for k, v in b.items() if k != "respuesta"})
                        if a["respuesta"] != b["respuesta"]:
                            break

    def test_justifica_cada_orden(self):
        for preguntas in self.PROPOSITOS:
            for mundo in MUNDOS:
                for turno in investigar(mundo, preguntas)[0]["turnos"]:
                    self.assertTrue(all(turno[campo] for campo in JUSTIFICA), turno)


if __name__ == "__main__":
    unittest.main()
