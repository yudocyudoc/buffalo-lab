"""Lo que el programa unido no puede dejar de cumplir. No necesita SDSC: usa un negocio de mentira y piezas de mentira."""
import json
import random
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

from buffalo import compuerta, orquestador
from buffalo.contexto import Contexto, pregunta
from buffalo.memoria import Memoria
from buffalo.respuesta import Incompleta, Respuesta, revisa

INV = {t: {"filas": 2, "desde": "2027-01-04", "hasta": "2027-01-05"} for t in ("pos", "precios")}
V = {"codigo": "x"}


def resp(pieza="p", **k):
    base = dict(pudo=True, resumen="algo", periodo=["2027-01-04", "2027-01-05"], fuentes={"pos": "usada", "precios": "no hace falta"}, azar={"semilla": 0, "repeticiones": 1}, version=V)
    return Respuesta(pieza, **{**base, **k})


class Forma(unittest.TestCase):
    def test_acepta_una_respuesta_completa(self):
        revisa(resp(), INV)

    def test_rechaza_lo_que_calla(self):
        for k in ({"fuentes": {"pos": "usada"}}, {"azar": {}}, {"version": {}}, {"resumen": ""}, {"periodo": []}, {"propone": ["contratar"]}, {"desaconseja": ["contratar"]},
                  {"fuentes": {"pos": "usada", "precios": "usada", "sensor": "usada"}}, {"falta": [pregunta("precios", "algo")]},
                  {"falta": [pregunta("las fechas y montos de los cambios de precio", "algo")]}, {"falta": [pregunta("los clientes que regresan", "algo")]}):
            with self.subTest(k), self.assertRaises(Incompleta):
                revisa(resp(**k), INV)


class Compuerta(unittest.TestCase):
    def test_sin_evaluar_ni_recomienda_ni_prohibe(self):
        d = compuerta.dictamen("contratar", [resp()])
        self.assertEqual((d["estado"], d["se_ejecuta"]), (compuerta.SIN_EVALUAR, False))

    def test_dato_critico_frena_y_uno_menor_no(self):
        for critico, estado in ((True, compuerta.FALTA), (False, compuerta.RECOMENDADA)):
            r = resp(evaluo={"contratar": {}}, propone=["contratar"], falta=[pregunta("cuántos se van", "decidir", critico, ["contratar"], "medir")])
            self.assertEqual(compuerta.dictamen("contratar", [r])["estado"], estado)

    def test_dos_piezas_en_desacuerdo_no_ejecutan(self):
        a, b = resp("a", evaluo={"x": {}}, propone=["x"]), resp("b", evaluo={"x": {}}, desaconseja=["x"])
        self.assertEqual(compuerta.dictamen("x", [a, b])["estado"], compuerta.DESACUERDO)

    def test_lo_que_no_pudo_no_cuenta_como_evaluado(self):
        self.assertEqual(compuerta.dictamen("x", [resp(pudo=False, evaluo={"x": {}}, propone=["x"])])["estado"], compuerta.SIN_EVALUAR)

    def test_al_azar_nunca_se_salta_las_dos_reglas(self):
        rng, acciones = random.Random(0), ["a", "b", "c"]
        for _ in range(5000):
            rs = []
            for p in range(rng.randint(0, 3)):
                ev = {x: {} for x in acciones if rng.random() < .5}
                f = [pregunta("d", "p", rng.random() < .5, rng.choice(["todas", rng.sample(acciones, 1)]), "medir")] if rng.random() < .4 else []
                rs.append(resp(str(p), pudo=rng.random() < .8, evaluo=ev, propone=[x for x in ev if rng.random() < .5], falta=f))
                rs[-1].desaconseja = [x for x in ev if x not in rs[-1].propone and rng.random() < .5]
            for d in compuerta.todas(rs, acciones):
                evaluada = any(r.pudo and d["accion"] in r.evaluo for r in rs)
                critico = any(f["critico"] and (f["acciones"] == "todas" or d["accion"] in f["acciones"]) for r in rs for f in r.falta)
                if d["se_ejecuta"]:
                    self.assertTrue(evaluada and not critico)
                if d["estado"] in (compuerta.RECOMENDADA, compuerta.NO_CONVIENE):
                    self.assertTrue(evaluada)


class FuenteFalsa:
    caso = "falso"
    traidas = 0

    def inventario(self):
        return INV

    def trae(self, t, carpeta):
        import hashlib
        FuenteFalsa.traidas += 1
        carpeta.mkdir(parents=True, exist_ok=True)
        (carpeta / f"{t}.csv").write_bytes(b"fecha,x\n2027-01-04,1\n")
        return hashlib.sha256(b"fecha,x\n2027-01-04,1\n").hexdigest()[:16]


def modulo(responde):
    return types.SimpleNamespace(responde=responde, ARCHIVOS=("buffalo/contexto.py",))


def uno(ctx):
    ctx.tabla("pos")
    return resp("registros", fuentes=ctx.que_hizo({"precios": "no hace falta"}), datos={"cambio": {"desde": "2027-01-05"}, "sin_registrar": []})


class Orquestador(unittest.TestCase):
    def corre(self, carpeta, piezas):
        with mock.patch.object(orquestador, "ORDEN", tuple(piezas)), mock.patch.object(orquestador.importlib, "import_module", lambda n, p: modulo(piezas[n.split(".")[-1]])):
            return orquestador.investiga(FuenteFalsa(), carpeta, di=lambda *_: None)

    def test_una_pieza_rota_no_detiene_a_las_demas(self):
        with tempfile.TemporaryDirectory() as c:
            r = self.corre(c, {"registros": uno, "explicar": lambda ctx: 1 / 0, "contratar": lambda ctx: resp("contratar")})
            self.assertFalse(r["respuestas"]["explicar"]["pudo"])
            self.assertTrue(r["respuestas"]["contratar"]["pudo"])

    def test_la_orden_se_escribe_antes_y_no_se_repite(self):
        with tempfile.TemporaryDirectory() as c:
            veces = []

            def dos(ctx):
                veces.append(Memoria(c).hechos[-1]["que"])
                return resp("contratar")
            a, b = (self.corre(c, {"registros": uno, "contratar": dos}) for _ in range(2))
            self.assertEqual(veces, ["orden"])
            self.assertEqual(a["huella"], b["huella"])

    def test_un_renglon_a_medias_no_rompe_la_memoria(self):
        with tempfile.TemporaryDirectory() as c:
            a = self.corre(c, {"registros": uno})
            with open(Path(c) / "memoria.jsonl", "a", encoding="utf-8") as f:
                f.write('{"n": 99, "que": "resp')
            self.assertEqual(self.corre(c, {"registros": uno})["huella"], a["huella"])
            for x in (Path(c) / "memoria.jsonl").read_text(encoding="utf-8").splitlines():
                json.loads(x)

    def test_lo_usado_sale_de_lo_que_se_abrio(self):
        with tempfile.TemporaryDirectory() as c:
            FuenteFalsa().trae("pos", Path(c))
            ctx = Contexto(Path(c), INV)
            self.assertEqual(ctx.que_hizo({"pos": "no se usó", "precios": "x"})["pos"], "no se usó")
            ctx.tabla("pos")
            self.assertEqual(ctx.que_hizo({"pos": "no se usó", "precios": "x"})["pos"], "usada")

    def test_dato_del_dueno_desconocido(self):
        with tempfile.TemporaryDirectory() as c, self.assertRaises(ValueError):
            orquestador.investiga(FuenteFalsa(), c, {"margen": 3})


if __name__ == "__main__":
    unittest.main()
