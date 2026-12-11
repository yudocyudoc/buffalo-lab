"""Controles independientes del registro para la frontera y la comparación de ID-01."""

import copy
import unittest

import identidad as regla
from identidad_registro import filas_observadas


def matriz(compartido):
    casos = []
    for indice, etiquetas in enumerate(regla.ETIQUETAS):
        hip, modelos = regla.referencias(compartido, etiquetas)
        for orden in regla.ORDENES:
            e4 = [["A", "mA", "cumple", [0], False], ["C", "mC", "no_cumple", [], True]]
            e4.append(["B", "mA", "cumple", [0], False] if compartido else ["B", "mB", "no_cumple", [], True])
            casos.append({"orden": orden, "etiquetas": indice, "hipotesis": hip, "modelos": modelos,
                          "orden_en_compromiso": [hip[h] for h in orden], "insumos_sha256": "iguales",
                          "admision": "admitido", "e4": sorted(e4),
                          "e6": ["abstencion", None, None, None] if compartido else
                                ["cumple", "A", "estructural_condicionada", "preferencia_condicionada"]})
    return casos


class IdentidadViva(unittest.TestCase):
    def test_acepta_ambas_representaciones_y_un_ganador_exclusivo(self):
        self.assertEqual(regla.contrastar(matriz(False), False), [])
        casos = matriz(True)
        self.assertEqual(regla.contrastar(casos, True), [])
        for c in casos:
            c["admision"] = "rechazo_representacion"
            del c["e4"], c["e6"]
        self.assertEqual(regla.contrastar(casos, True), [])

    def test_rechazo_asimetrico_y_rechazo_de_familia_representable(self):
        casos = matriz(True)
        casos[0]["admision"] = "rechazo_representacion"
        self.assertIn("La transformación cambia la admisión", regla.contrastar(casos, True))
        casos = matriz(False)
        for c in casos:
            c["admision"] = "rechazo_representacion"
        self.assertTrue(regla.contrastar(casos, False))

    def test_diagnostico_generico_no_pasa_como_restriccion(self):
        def diag(mensaje):
            return {"nivel": "error", "codigo": "SPEC008-COMPROMISO", "mensaje": mensaje}
        correcto = diag("Restricción de representación de T1: la vía E4 asocia cada modelo a una sola hipótesis")
        ajeno = diag("Referencia de modelo inexistente")
        self.assertTrue(regla.rechazo_representacion([correcto]))
        for lista in ([], [ajeno], [correcto, ajeno], [dict(correcto, codigo="SPEC008-OPERACION")]):
            self.assertFalse(regla.rechazo_representacion(lista))

    def test_detecta_ganador_falso_incluso_si_es_invariante(self):
        casos = matriz(True)
        for c in casos:
            c["e6"] = ["cumple", "A", "estructural_condicionada", "preferencia_condicionada"]
        self.assertEqual(len(regla.contrastar(casos, True)), 4)

    def test_perder_un_vinculo_no_se_oculta_tras_una_abstencion(self):
        casos = matriz(True)
        casos[1]["e4"].pop(1)
        fallos = regla.contrastar(casos, True)
        self.assertTrue(any("asociaciones" in x for x in fallos))
        self.assertTrue(any("invertir" in x for x in fallos))

    def test_dominio_orden_o_biyeccion_incorrectos_invalidan_el_contraste(self):
        for campo, valor in [("insumos_sha256", "otro"), ("orden_en_compromiso", []),
                             ("modelos", {}), ("etiquetas", 1)]:
            casos = matriz(True)
            casos[0][campo] = valor
            with self.subTest(campo=campo), self.assertRaises(ValueError):
                regla.contrastar(casos, True)
        with self.assertRaises(ValueError):
            regla.referencias(False, ("x", "x", "z"))

    def test_asociacion_plural_se_invierte_sin_perder_rivales(self):
        hip, modelos = regla.referencias(True, regla.ETIQUETAS[1])
        inversa = {v: k for k, v in (hip | modelos).items()}
        fila = {"rol": "rival", "modelo_ref": modelos["mA"], "hipotesis_refs": [hip["B"], hip["A"]],
                "estado": "cumple", "vectores_compatibles": [0], "exclusion_exhaustiva": False}
        otras = []
        for h in "AB":
            row = copy.deepcopy(fila)
            del row["hipotesis_refs"]
            otras.append(dict(row, hipotesis_ref=hip[h]))
        self.assertEqual(regla.proyectar_e4([fila], inversa), regla.proyectar_e4(otras, inversa))

    def test_trazas_fijadas_y_primera_fila_discriminante(self):
        filas = filas_observadas()
        self.assertEqual(len(filas), 120)
        for brazo, capacidad in [("referencia", 3), ("intervencion", 4)]:
            q = 0
            for fila in [f for f in filas if f["brazo"] == brazo]:
                n = q + fila["pedidos_aceptados"]
                d = min(n, capacidad)
                q = n - d
                self.assertEqual((d, q), (fila["entregados"], fila["pendientes_fin"]))
        fila = next(f for f in filas if f["brazo"] == "intervencion" and f["minuto"] == 57)
        self.assertEqual(fila["entregados"], 4)
        self.assertNotEqual(min(8, 5), fila["entregados"])
        self.assertNotEqual(min(8, 3), fila["entregados"])
