"""El examen con mundos escritos por otra persona: que el simulador diga la verdad y que el ejemplo de EXAMEN.md funcione."""
from contextlib import redirect_stdout
import copy
import io
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from prototipos.nivel0 import examen
from prototipos.nivel0.correr import legible

NIVEL0 = Path(examen.__file__).parent
EJEMPLO = dict(zip(("visible.json", "oculto.json", "clave.json"), map(json.loads, re.findall(r"```json\n(.*?)```", (NIVEL0 / "EXAMEN.md").read_text(encoding="utf-8"), re.S))))
# Los cuatro mundos de las doce investigaciones, en el formato nuevo.
DOCE = {"nada falla": [], "medidor defectuoso": [{"que": "desvío del medidor", "suma": -1, "cuando": {"al_aplicar": "cualquiera"}}],
        "fuga inducida": [{"que": "otra salida", "suma": 1, "mientras": {"flujo": "desagüe", "menos_de": 5}}],
        "fuga independiente": [{"que": "otra salida", "suma": 1, "cuando": {"al_aplicar": "cualquiera"}}]}


class ElSimulador(unittest.TestCase):
    def test_contesta_lo_mismo_que_el_de_las_doce(self):
        problema = json.loads((NIVEL0 / "doce/encargo.json").read_text(encoding="utf-8"))
        for corrida in json.loads((NIVEL0 / "resultados/doce/primera-corrida.json").read_text(encoding="utf-8"))["corridas"]:
            mundo = examen.Mundo(problema, {"nivel": 100, "flujos": {"entrada": 3, "desagüe": 5}}, DOCE[corrida["mundo"]])
            for turno in corrida["acta"]["turnos"][:-1]:
                self.assertEqual(legible(mundo.pedir(turno["orden"])), turno["respuesta"], (corrida["mundo"], corrida["proposito"], turno["turno"]))
            self.assertEqual(legible(mundo.verdad()), corrida["verdad"])

    def mundo(self, *fenomenos, nivel=300):
        return examen.Mundo(EJEMPLO["visible.json"]["P1"], {**EJEMPLO["oculto.json"]["P1"], "nivel": nivel}, list(fenomenos))

    def test_cada_fenomeno(self):
        baja, espera = {"aplicar": "bajar salida 2"}, {"esperar": 2}        # hay 292 en el minuto 4, y al bajar la salida queda en 0
        for fenomeno, marcas in (({"que": "otra salida", "suma": 1, "cuando": {"minuto": 5}}, [291, 289]),
                                 ({"que": "otra salida", "suma": 1, "cuando": {"minuto": 5}, "hasta": {"minuto": 6}}, [291, 291]),
                                 ({"accion": "bajar salida 2", "vez": 1, "hace": {"cambia": {"salida": -1}}}, [290, 288]),
                                 ({"accion": "bajar salida 2", "vez": 2, "hace": {}}, [292, 292]),
                                 ({"que": "entrada", "suma": -2, "cuando": {"al_aplicar": "bajar salida 2"}}, [288, 284]),
                                 ({"que": "desvío del medidor", "suma": 3, "cuando": {"minuto": 5}}, [295, 301])):
            m = self.mundo(fenomeno)
            m.pedir(baja)
            self.assertEqual([m.pedir(espera)[1] for _ in range(2)], marcas, fenomeno)
        self.assertEqual(self.mundo({"que": "error fijo del medidor", "suma": 5, "cuando": "desde el principio"}, nivel=295).lecturas_iniciales, [[0, 300], [2, 296], [4, 292]])
        mala = self.mundo({"medicion": "agua", "vez": 2, "suma": 3})
        self.assertEqual([mala.pedir({"medir": "agua"}) for _ in range(3)], [292, 295, 292])

    def test_vacio_se_queda_en_cero(self):
        m = self.mundo()
        self.assertEqual(m.pedir({"esperar": 200})[1], 0)
        self.assertTrue(m.incidentes)


class ComoSeNombraLoQuePaso(unittest.TestCase):
    """Los renglones de la tabla de EXAMEN.md: escrita así, la historia cierta queda entre las que Buffalo no descarta."""

    def test_la_historia_cierta_no_se_descarta(self):
        problema, baja, otra = copy.deepcopy(EJEMPLO["visible.json"]["P1"]), "bajar salida 2", {"que": "otra salida", "suma": 1}
        problema["encargos"] = {"E": {"preguntas": ["explicar"], "limites": {"presupuesto": 100, "minutos": 60, "nivel_minimo": 200}}}
        provoco, vuelve = "la intervención no movió «otra salida» (tramo 2)", "«otra salida» vuelve atrás al deshacer la intervención (tramo 3)"
        for fenomeno, historia in (({**otra, "mientras": {"flujo": "salida", "menos_de": 8}}, [provoco]),
                                   ({**otra, "cuando": {"al_aplicar": baja}}, [provoco, vuelve]),
                                   ({**otra, "cuando": {"minuto": 4}}, ["«otra salida» sigue igual (tramo 2)"]),
                                   ({"accion": baja, "hace": {"cambia": {"salida": -1}}}, ["«salida» quedó como se pidió (tramo 2)"]),
                                   ({"que": "desvío del medidor", "suma": -1, "cuando": {"al_aplicar": baja}}, ["«desvío del medidor» sigue igual (tramo 2)"])):
            c = examen.investigar(problema, {**EJEMPLO["oculto.json"]["P1"], "mundos": {"M": [fenomeno]}}, "M", "E")
            notas = examen._notas(c, examen._encargo(problema, "E"), {"historia_cierta": historia})
            self.assertEqual([n for n, x in notas.items() if not x["pasa"]], [], (fenomeno, c["acta"]["en_palabras"]))


class LosArchivos(unittest.TestCase):
    def test_a_buffalo_solo_le_llega_lo_visible(self):
        recibe = examen._encargo(EJEMPLO["visible.json"]["P1"], "E1")
        self.assertEqual(set(recibe), {"acumulacion", "entradas", "salidas", "lecturas", "costos", "acciones", "objetivo", "preguntas", "limites"})

    def test_avisa_donde_esta_mal_sin_decir_que(self):
        def roto(archivo, cambiar):
            x = copy.deepcopy(EJEMPLO)
            cambiar(x[archivo]["P1"])
            return examen.revisar(*x.values())
        self.assertEqual(examen.revisar(*EJEMPLO.values()), [])
        self.assertEqual(roto("oculto.json", lambda p: p["flujos"].update(salida=9)), ["oculto/P1/M1: no reproduce las lecturas de visible.json", "oculto/P1/M2: no reproduce las lecturas de visible.json"])
        self.assertEqual(roto("oculto.json", lambda p: p["mundos"]["M2"][0].update(que="una tubería rota")), ["oculto/P1/M2, fenómeno 1: no se conoce esa cantidad"])
        self.assertEqual(roto("visible.json", lambda p: p["encargos"]["E1"]["limites"].pop("nivel_minimo")), ["visible/P1/encargos/E1/limites: falta «nivel_minimo»"])
        self.assertEqual(roto("clave.json", lambda p: p["M1"]["E1"].update(cierre={"actuar": "porque sí"})), ["clave/P1/M1/E1: «cierre» lleva «actuar» o «explicar» y una de las razones conocidas"])

    def test_el_ejemplo_corre_y_coincide_con_su_clave(self):
        with TemporaryDirectory() as carpeta, redirect_stdout(salida := io.StringIO()):
            for nombre, x in EJEMPLO.items():
                (Path(carpeta) / nombre).write_text(json.dumps(x, ensure_ascii=False), encoding="utf-8")
            for que in ("revisar", "correr"):
                examen.principal(que, carpeta)
            self.assertNotIn("otra salida", salida.getvalue())          # al correr no se ve lo oculto
            examen.principal("calificar", carpeta)
            corridas = json.loads((Path(carpeta) / "calificado.json").read_text(encoding="utf-8"))["corridas"]
            self.assertEqual(len(corridas), 4)
            for c in corridas:
                self.assertEqual([n for n, x in c["notas"].items() if not x["pasa"]], [], (c["mundo"], c["proposito"], c["pedidas"]))
            with self.assertRaises(SystemExit):                         # una corrida guardada no se pisa
                examen.principal("correr", carpeta)

    def test_solo_corre_la_version_congelada(self):
        self.assertEqual(examen.huella_de_buffalo(), examen.HUELLA)


if __name__ == "__main__":
    unittest.main()
