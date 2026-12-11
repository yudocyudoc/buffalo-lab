import itertools
import json
from pathlib import Path
import unittest

import identidad
import soporte as s


class Soporte(unittest.TestCase):
    def test_universo_vacio_fila_ajena_y_brazo_omitido(self):
        datos = {(b, 6, 0, "a"): 0 for b in s.BRAZOS}
        datos["referencia", 11, 0, "a"] = 5
        self.assertEqual(s.igualdad([], 1, datos)["estado"], "inaplicable")
        self.assertEqual(s.igualdad([6], 1, datos)["estado"], "verificada")
        pendiente = s.igualdad([6, 11], 1, datos)
        self.assertEqual((pendiente["estado"], pendiente["esperadas"], pendiente["comprobadas"]),
                         ("desconocida", 2, 1))
        self.assertEqual(pendiente["faltantes"][0]["operandos"], [("intervencion", 11, 0, "a")])
        self.assertEqual(s.igualdad([6], 1, {})["estado"], "desconocida")

    def test_retirar_el_certificado_puede_levantar_la_refutacion(self):
        datos = {("referencia", 6, 0, "a"): 1, ("intervencion", 6, 0, "a"): 0}
        self.assertEqual(s.igualdad([6], 2, datos)["estado"], "refutada")
        del datos["intervencion", 6, 0, "a"]
        self.assertEqual(s.igualdad([6], 2, datos)["estado"], "desconocida")
        self.assertTrue(s.permite("desconocida", "asumida"))
        self.assertFalse(s.permite("desconocida", "a_verificar"))
        for d in ("asumida", "a_verificar"):
            self.assertFalse(s.permite("refutada", d))
            self.assertFalse(s.permite("inaplicable", d))

    def test_inicio_individual_no_fuerza_inicio_comun(self):
        inicios = dict(zip(((b, 6) for b in s.BRAZOS), (0, 3)))
        datos = {(b, j, 0, k): v for (b, j), q in inicios.items()
                 for k, v in zip(("a", "d", "q"), (0, min(q, 2), max(0, q-2)))}
        self.assertEqual(s.inicio(inicios, datos)["estado"], "verificada")
        del datos["referencia", 6, 0, "q"]
        datos["intervencion", 6, 0, "q"] = 2
        self.assertEqual(s.inicio(inicios, datos)["estado"], "refutada")

    def test_perfil_observado_frente_a_declarado(self):
        grupos = [(b, 6) for b in s.BRAZOS]
        datos = {("referencia", 6, 0, "a"): 3}
        self.assertEqual(s.perfiles(grupos, 1, datos, {(3,)})["estado"], "desconocida")
        self.assertEqual(s.perfiles(grupos, 1, datos, {(2,)})["estado"], "refutada")
        with self.assertRaises(ValueError):
            s.perfiles(grupos, 1, datos, set())

    def test_contrato_del_lema_distingue_premisas_direccion_y_ambito(self):
        pred = {"brazo": "referencia", "agregado": "pendientes_maximo", "operador": ">", "valor": 0}
        prem = [{"premisa": p, "ambito": "familia"} for p in (s.EQ, s.COMUN, s.CODICIOSO, s.CONSTANTE)]
        prem.append({"premisa": s.AUMENTO, "ambito": {"hipotesis": ["B"]}})
        alcance = {"predicado": pred, "conclusion": {"via": "E4", "objeto": "trayectorias"},
                   "caracter": "suficiente", "premisas_requeridas": prem}
        self.assertFalse(s.aplicacion_formal("G06", alcance, "B")["sin_vinculo_en_diccionario"])
        prem[1]["premisa"] = s.INI
        alcance["caracter"] = "necesaria"
        alcance["conclusion"]["via"] = "E3"
        r = s.aplicacion_formal("G06", alcance, "A")
        self.assertEqual(set(r["sin_vinculo_en_diccionario"]), {(s.COMUN, "familia"), (s.AUMENTO, ("A",))})
        self.assertFalse(r["direccion_concuerda"])
        self.assertFalse(r["conclusion_concuerda"])

    def test_g06_en_trazas_exactas_y_limite_de_proyeccion(self):
        def traza(q, entradas, c):
            cierres, entregas = [], []
            for a in entradas:
                d = min(q + a, c)
                q += a - d
                cierres.append(q)
                entregas.append(d)
            return cierres, entregas
        for inicial, c, entradas in itertools.product(range(3), (1, 2, 3), itertools.product((0, 1, 4), repeat=2)):
            ref = traza(inicial, entradas, c)
            inter = traza(inicial, entradas, c + 1)
            self.assertEqual(max(ref[0]) > 0, ref != inter)
            self.assertEqual(sum(inter[1]) - sum(ref[1]), ref[0][-1] - inter[0][-1])
        ref, inter = traza(0, (3, 0), 2), traza(0, (3, 0), 3)
        self.assertNotEqual(ref, inter)
        self.assertEqual(ref[0][-1], inter[0][-1])
        self.assertTrue(all(abs(a-b) <= 1 for a, b in zip(ref[1], inter[1])))

    def test_relectura_de_las_admisiones_congeladas(self):
        ruta = Path(__file__).parent / "evidencia" / "id01-a9b71bd.json"
        informe = json.loads(ruta.read_bytes())
        for nombre, familia in informe["familias"].items():
            self.assertEqual(identidad.contrastar(familia["casos"], nombre == "compartido"), [])
