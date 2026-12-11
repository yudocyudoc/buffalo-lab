"""Controles que ponen a prueba al linter, independientes del checkout auditado."""

import copy
from itertools import product
import unittest
from unittest.mock import Mock

import contrato
import experimental as exp
import permutacion


class Pertinencia(unittest.TestCase):
    def test_sustituciones_con_y_sin_contraejemplo(self):
        colisiones = contrato.colisiones_g05(contrato.CAMPOS_R11A)
        condiciones = {(c["sustitucion"]["operador"], c["sustitucion"]["valor"]) for c in colisiones}
        self.assertEqual(condiciones, {("=", 0), (">=", 0), ("!=", 1), ("!=", 2)})

    def test_al_enlazar_predicado_completo_desaparece_esta_colision(self):
        campos = (*contrato.CAMPOS_R11A, "brazo", "operador", "valor")
        self.assertEqual(contrato.colisiones_g05(campos), [])


class Observacion(unittest.TestCase):
    def test_operandos_independientes(self):
        casos = [
            ({"entregados": [0, 2], "pendientes": [None, 3]},
             {"entregados_total": 2, "pendientes_final": 3}),
            ({"entregados": [None, 2], "pendientes": [4, 3]},
             {"pendientes_final": 3, "pendientes_maximo": 4}),
            ({"entregados": [0, 0], "pendientes": [4, None]}, {"entregados_total": 0}),
        ]
        for dato, esperado in casos:
            with self.subTest(dato=dato):
                self.assertEqual(exp.agregados_exigibles(dato), esperado)

    def test_no_penaliza_informacion_adicional(self):
        modulo = Mock()
        modulo.agregados.return_value = {("intervencion", 6): {"entregados_total": 0, "pendientes_maximo": 4}}
        caso = exp.Caso("OBS-01", "control", "extra", {"entregados": [0, 0], "pendientes": [4, None]})
        self.assertTrue(exp.comparar(modulo, caso)["coincide"])

    def test_magnitud_requerida_ausente_es_detectada(self):
        modulo = Mock()
        modulo.agregados.return_value = {}
        caso = exp.Caso("OBS-01", "control", "cero", {"entregados": [0], "pendientes": [None]})
        self.assertFalse(exp.comparar(modulo, caso)["coincide"])


class Refutacion(unittest.TestCase):
    def test_compara_con_todas_las_completaciones_binarias_de_dos_minutos(self):
        for parcial in product([0, 1, None], repeat=4):
            verdades = set()
            for relleno in product([0, 1], repeat=parcial.count(None)):
                valores = iter(relleno)
                completa = [next(valores) if x is None else x for x in parcial]
                verdades.add(completa[:2] == completa[2:])
            esperado = {frozenset({True}): "cumple", frozenset({False}): "no_cumple",
                        frozenset({True, False}): "no_evaluable"}[frozenset(verdades)]
            entrada = {"referencia": parcial[:2], "intervencion": parcial[2:]}
            with self.subTest(entrada=entrada):
                self.assertEqual(exp.igualdad_exigible(entrada), esperado)

    def test_los_casos_generados_cubren_ambos_ordenes(self):
        ordenes = set()
        for caso in exp.casos_refutacion():
            if caso.origen == "generado":
                pares = list(zip(*caso.entrada.values()))
                hueco, = (i for i, p in enumerate(pares) if None in p)
                desigual, = (i for i, (a, b) in enumerate(pares) if None not in (a, b) and a != b)
                ordenes.add(hueco < desigual)
        self.assertEqual(ordenes, {True, False})


class Identidad(unittest.TestCase):
    def setUp(self):
        self.comp = {"familia": {"rivales": [{"hipotesis_ref": h, "modelo_refs": ["M"]}
                                             for h in ("A", "B", "C")]}, "dominio": [2, 3]}
        self.permutado = copy.deepcopy(self.comp)
        self.permutado["familia"]["rivales"].reverse()

    def test_tres_rivales_con_abstencion_o_ganador_invertido(self):
        pausa = {"estado": "abstencion"}
        self.assertTrue(permutacion.comparar_orden(self.comp, pausa, self.permutado, pausa)["coincide"])
        a, b = ({"estado": "cumple", "favorece": h} for h in ("A", "B"))
        self.assertFalse(permutacion.comparar_orden(self.comp, a, self.permutado, b)["coincide"])

    def test_cambio_de_dominio_invalida_la_comparacion(self):
        self.permutado["dominio"].append(4)
        with self.assertRaises(ValueError):
            permutacion.comparar_orden(self.comp, {}, self.permutado, {})

    def test_orden_identico_no_aporta_un_contraste(self):
        with self.assertRaises(ValueError):
            permutacion.comparar_orden(self.comp, {}, self.comp, {})


if __name__ == "__main__":
    unittest.main()
