"""La comparación con el ATMS también se comprueba: que la referencia sea completa y que detecte una tabla equivocada."""
from itertools import combinations
import random
import unittest
from unittest.mock import patch

from prototipos.nivel0 import contra_atms
from prototipos.nivel0.contra_atms import comparar, cortes, menor_corte
from prototipos.nivel0.nucleo import CONSTANTES, Accion, Investigacion, Objetivo, Sistema

NADA = Objetivo(0, 0, 5)


def recipiente(*pasos):
    """Baja 2 por minuto con entrada 3; «A» debería dejarlo quieto. Los pasos son mediciones o lecturas tras «A»."""
    s = Sistema("agua", ["entrada"], ["desagüe"], {"agua": 1, "entrada": 2, "desagüe": 2},
                {"M": Accion(0), "A": Accion(4, {"desagüe": -2}), "B": Accion(6, {"entrada": 1})}, 200)
    i = Investigacion(s, [(0, 100), (2, 96), (6, 88)])
    for paso in pasos:
        if isinstance(paso, dict):
            for q, v in paso.items():
                i.medir(q, v)
        else:
            i.aplicar("A")
            for t, v in paso:
                i.leer(t, v)
    return i


class Cortes(unittest.TestCase):
    def test_coinciden_con_probar_todos_los_subconjuntos(self):
        azar = random.Random(7)
        for _ in range(60):
            conjuntos = [frozenset(azar.sample("abcdefg", azar.randint(1, 4))) for _ in range(azar.randint(1, 6))]
            permitidos = frozenset(azar.sample("abcdefg", azar.randint(4, 7)))
            valen = [frozenset(f) for n in range(8) for f in combinations(sorted(permitidos), n) if all(c & set(f) for c in conjuntos)]
            self.assertEqual(cortes(conjuntos, permitidos), {f for f in valen if not any(o < f for o in valen)})
            self.assertEqual(menor_corte(conjuntos, permitidos), min(map(len, valen), default=None))


class Referencia(unittest.TestCase):
    def test_las_etiquetas_coinciden_con_recalcular_cada_subconjunto(self):
        i = recipiente({"entrada": 3, "agua": 88})
        r, todos = contra_atms.Referencia(i, NADA), sorted(i.supuestos)
        for n in range(len(todos) + 1):
            for contexto in map(frozenset, combinations(todos, n)):
                for clave in (c for c in r.etiqueta if c[0] == "cantidad"):
                    _, q, k, valor = clave
                    expresion, supone = i._cantidad(q, tramo=k)
                    self.assertEqual(r.sostiene(clave, i.supuestos - contexto),
                                     supone <= contexto and i._rango(expresion, contexto) == (valor, valor))

    def test_una_medicion_suelta_cae_con_una_falla_y_una_confirmada_con_dos(self):
        i = recipiente({"entrada": 3}, [(7, 88), (10, 88)], {"entrada": 3})
        r = contra_atms.Referencia(i, NADA)
        self.assertEqual(r.fallas_para_tumbar(("cantidad", "entrada", 1, 3)), 2)
        self.assertEqual(r.fallas_para_tumbar(("cantidad", "desagüe", 1, 3)), 1)


class Comparacion(unittest.TestCase):
    def test_una_tabla_equivocada_se_detecta(self):
        i, buenas = recipiente({"entrada": 3}), contra_atms.afirmaciones
        self.assertEqual(comparar(i, NADA)["errores"], [])
        for cambio, tipo in (({"estado": "comprobada midiendo"}, "midiendo"), ({"estado": "en 1 de 2 explicaciones"}, "donde"),
                             ({"estado": "deducida; se sostiene aunque falle cualquiera de sus supuestos"}, "depende"),
                             ({"para_explicar": "aguanta una falla más"}, "en_limite"), ({"para_actuar": "todavía no se puede decidir"}, "decidido"),
                             ({"para_actuar": "no"}, "testigo")):
            def mala(*datos):
                filas = buenas(*datos)
                n = next(n for n, f in enumerate(filas) if f["afirmacion"].startswith("el balance" if tipo in ("testigo", "midiendo") else "«desagüe»"))
                filas[n] = {**filas[n], **cambio}
                return filas
            with self.subTest(tipo), patch.object(contra_atms, "afirmaciones", mala):
                self.assertIn(tipo, {e["tipo"] for e in comparar(recipiente({"entrada": 3}), NADA)["errores"]})

    def test_una_explicacion_que_falta_en_la_lista_se_detecta(self):
        i = recipiente({"entrada": 3}, [(7, 87), (10, 84)])
        self.assertEqual([e for e in comparar(i, NADA)["errores"] if e["tipo"] == "listado"], [])
        with patch.object(Investigacion, "alternativas", lambda self: []):
            self.assertIn("listado", {e["tipo"] for e in comparar(recipiente({"entrada": 3}, [(7, 87), (10, 84)]), NADA)["errores"]})


if __name__ == "__main__":
    unittest.main()
