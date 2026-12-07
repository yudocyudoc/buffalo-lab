"""Conformidad temporal de PySD (SPEC-003 R01), con datos fabricados.

Uso: python -m unittest tests.test_conformidad_pysd -v
Si PySD no está instalado la prueba se omite, y una prueba omitida no acredita conformidad:
el ejecutor ejecuta la batería por su cuenta antes de cualquier corrida.
"""
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria

try:
    import pysd  # noqa: F401
except ImportError:  # pragma: no cover
    pysd = None


@unittest.skipIf(pysd is None, "PySD no está instalado; esta omisión no acredita conformidad")
class ConformidadPySD(unittest.TestCase):

    def test_bateria_pasa(self):
        certificado = bateria.ejecutar()
        self.assertEqual(certificado["resultado"], "pasa", certificado["fallas"])
        self.assertEqual(certificado["casos"], len(bateria.casos()))

    def test_bateria_detecta_servicio_antes_de_la_aceptacion(self):
        """Si el servicio no incluye lo aceptado en el minuto, la batería debe fallar."""
        original = bateria.MODELO.read_text(encoding="utf-8")
        alterado = original.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                                    "MIN(Capacidad ref, Pendientes ref / TIME STEP)")
        self.assertNotEqual(alterado, original)
        with tempfile.TemporaryDirectory() as tmp:
            ruta = Path(tmp) / "alterado.mdl"
            ruta.write_text(alterado, encoding="utf-8")
            certificado = bateria.ejecutar(ruta)
        self.assertEqual(certificado["resultado"], "falla")


if __name__ == "__main__":
    unittest.main()
