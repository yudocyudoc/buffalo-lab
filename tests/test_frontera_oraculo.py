"""Frontera del oráculo (T0/T1): el producto nunca importa ni lee `oraculo/`.

El oráculo independiente de SPEC-008 (oraculo/spec008_t0_t1/) es una referencia externa para
contrastar la implementación; si el producto lo importara o leyera, la comprobación sería circular.
"""
import ast
import pathlib
import unittest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
PRODUCTO = RAIZ / "buffalo_lab"


class FronteraOraculo(unittest.TestCase):
    def test_el_producto_no_importa_el_oraculo(self):
        archivos = sorted(PRODUCTO.rglob("*.py"))
        self.assertTrue(archivos)
        for ruta in archivos:
            arbol = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
            for nodo in ast.walk(arbol):
                if isinstance(nodo, ast.Import):
                    nombres = [a.name for a in nodo.names]
                elif isinstance(nodo, ast.ImportFrom):
                    nombres = [nodo.module or ""]
                else:
                    continue
                for n in nombres:
                    self.assertFalse(n.split(".")[0] in ("oraculo", "spec008_t0_t1"), f"{ruta}: importa {n}")

    def test_el_producto_no_menciona_la_ruta_del_oraculo(self):
        for ruta in sorted(PRODUCTO.rglob("*")):
            if ruta.is_file() and ruta.suffix in (".py", ".json", ".toml", ".cfg", ".txt"):
                texto = ruta.read_text(encoding="utf-8", errors="replace")
                self.assertNotIn("oraculo", texto, f"{ruta} menciona el oráculo")


if __name__ == "__main__":
    unittest.main()
