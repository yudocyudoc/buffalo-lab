"""Conformidad temporal de PySD con la semántica declarada: aceptación, servicio, conteo.

Usa solo datos de prueba fabricados para desarrollo; no usa entregas del mundo sintético.
Uso: python -m unittest tests.test_conformidad_pysd -v
"""
import random
import sys
import unittest
import warnings
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "conformidad" / "pysd"))

from semantica import metricas, simular_brazo  # noqa: E402

try:
    import pandas as pd
    import pysd
except ImportError:  # pragma: no cover
    pysd = None

MODELO = RAIZ / "conformidad" / "pysd" / "cola_pareada.mdl"
MINUTOS = 60


def fixtures():
    """Casos fabricados: (nombre, aceptados, cap_maquina, cap_personal, inc_maquina, inc_personal)."""
    rnd = random.Random(20261207)
    ceros = [0] * MINUTOS
    casos = [
        ("sin llegadas", ceros, 3, 4, 2, 0),
        ("sin saturacion", [1] * MINUTOS, 5, 6, 2, 0),
        ("saturado desde el inicio", [6] * MINUTOS, 3, 4, 0, 2),
        ("rafaga y vaciado", [9] * 10 + [0] * 50, 4, 5, 2, 0),
        ("llegada en el ultimo minuto", [0] * 59 + [7], 3, 3, 2, 2),
        ("capacidades iguales", [5] * 30 + [1] * 30, 3, 3, 2, 0),
        ("capacidad fraccionaria", [3] * MINUTOS, 2.5, 4, 0, 1.5),
    ]
    for n in range(8):
        aceptados = [rnd.choice([0, 1, 2, 3, 4, 5, 6, 8]) for _ in range(MINUTOS)]
        casos.append((f"aleatorio {n}", aceptados, rnd.randint(1, 6), rnd.randint(1, 6),
                      rnd.choice([0, 2]), rnd.choice([0, 2])))
    return casos


@unittest.skipIf(pysd is None, "PySD no está instalado")
class ConformidadPySD(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.modelo = pysd.read_vensim(str(MODELO))

    def correr(self, aceptados, cap_m, cap_p, inc_m, inc_p, cap_m_serie=None):
        serie = pd.Series(list(aceptados) + [0], index=range(MINUTOS + 1), dtype=float)
        params = {"Aceptados": serie, "Capacidad maquina": cap_m, "Capacidad personal": cap_p,
                  "Incremento maquina": inc_m, "Incremento personal": inc_p}
        if cap_m_serie is not None:
            params["Capacidad maquina"] = pd.Series(list(cap_m_serie) + [cap_m_serie[-1]],
                                                    index=range(MINUTOS + 1), dtype=float)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            return self.modelo.run(params=params, return_timestamps=list(range(MINUTOS + 1)))

    def comprobar(self, nombre, salida, aceptados, cap_ref, cap_int):
        esperado = {}
        for brazo, cap in (("ref", cap_ref), ("int", cap_int)):
            entregados, cierre = simular_brazo(aceptados, cap)
            esperado[brazo] = metricas(entregados, cierre)
            for t in range(MINUTOS):
                with self.subTest(caso=nombre, brazo=brazo, minuto=t):
                    self.assertAlmostEqual(salida.loc[t, f"Entregados {brazo}"], entregados[t], places=9)
                    self.assertAlmostEqual(salida.loc[t, f"Pendientes cierre {brazo}"], cierre[t], places=9)
                    self.assertAlmostEqual(salida.loc[t + 1, f"Pendientes {brazo}"], cierre[t], places=9)
            with self.subTest(caso=nombre, brazo=brazo, metrica="agregados"):
                self.assertAlmostEqual(salida.loc[MINUTOS, f"Entregados acumulados {brazo}"], esperado[brazo]["entregados_total"], places=9)
                self.assertAlmostEqual(salida.loc[MINUTOS, f"Pendientes {brazo}"], esperado[brazo]["pendientes_final"], places=9)
                self.assertAlmostEqual(salida.loc[MINUTOS, f"Maximo pendientes {brazo}"], esperado[brazo]["pendientes_maximo"], places=9)
        for metrica, variable in (("entregados_total", "Delta entregados total"),
                                  ("pendientes_final", "Delta pendientes final"),
                                  ("pendientes_maximo", "Delta pendientes maximo")):
            with self.subTest(caso=nombre, delta=metrica):
                self.assertAlmostEqual(salida.loc[MINUTOS, variable],
                                       esperado["int"][metrica] - esperado["ref"][metrica], places=9)

    def test_casos_fabricados(self):
        for nombre, aceptados, cap_m, cap_p, inc_m, inc_p in fixtures():
            salida = self.correr(aceptados, cap_m, cap_p, inc_m, inc_p)
            cap_ref = [min(cap_m, cap_p)] * MINUTOS
            cap_int = [min(cap_m + inc_m, cap_p + inc_p)] * MINUTOS
            self.comprobar(nombre, salida, aceptados, cap_ref, cap_int)

    def test_capacidad_variable_por_minuto(self):
        rnd = random.Random(7)
        aceptados = [rnd.randint(0, 6) for _ in range(MINUTOS)]
        cap_m = [rnd.randint(1, 5) for _ in range(MINUTOS)]
        salida = self.correr(aceptados, 0, 4, 2, 0, cap_m_serie=cap_m)
        self.comprobar("capacidad variable", salida, aceptados,
                       [min(c, 4) for c in cap_m], [min(c + 2, 4) for c in cap_m])

    def test_servicio_del_mismo_minuto(self):
        """Un pedido aceptado en el minuto t puede servirse en t (orden aceptación, servicio, conteo)."""
        salida = self.correr([2] + [0] * 59, 5, 5, 0, 0)
        self.assertEqual(salida.loc[0, "Entregados ref"], 2)
        self.assertEqual(salida.loc[0, "Pendientes cierre ref"], 0)

    def test_corridas_deterministas(self):
        a = self.correr([3] * MINUTOS, 2, 4, 0, 2)
        b = self.correr([3] * MINUTOS, 2, 4, 0, 2)
        self.assertTrue(a.equals(b))


if __name__ == "__main__":
    unittest.main()
