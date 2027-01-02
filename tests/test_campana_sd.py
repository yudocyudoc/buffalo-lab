"""Pruebas automatizadas del contrato matemático v2 aplicado a `CampanaSD.mo` (`custodio-01-campana-sd`).

Verifica:
  1. Reutilización directa (`is`) de `buffalo.contrato` sin modificar el núcleo ni `prototipos/contratacion/`.
  2. Validación física independiente de los 50 casos y reconciliación al bit de los 37 pares.
  3. Bloqueo económico real (sin imputar cero a `costo_otros_alimentos`, `costo_implementacion`, `costo_capital_extra`).
  4. Dominancia estricta (`Cafe > A0` y `Cafe+Camp > Camp` en 14/14 escenarios), inmunidad de `Cafe` a `B`/`phi_otros`,
     sensibilidad a `phi_otros`, inversión de signo por convención de devengo en `BaseP10`, y detección de subsidio
     cruzado de riesgo al aislar la Palanca 2 (`Cafe+Camp` vs `Cafe`).
  5. Reducción auditable de escenarios en 2 niveles (preservando `Alto`, extremos y bordes de cambio de orden)
     y reducción de sensibilidad de inventario inicial (`5 -> 3`, conservando el salto no lineal en `3.9 kg`).
"""

from __future__ import annotations

import unittest

from buffalo import contrato
from prototipos.transferencia_campana import campana_sd
from prototipos.transferencia_campana.campana_sd import (
    FUNCIONES_CONTRATO_V2,
    evaluar_contrato_sd,
)


class TestEvaluacionContratoCampanaSD(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.rep = evaluar_contrato_sd()

    def test_reutiliza_directamente_buffalo_contrato_sin_duplicar(self):
        for nombre in FUNCIONES_CONTRATO_V2:
            self.assertIs(getattr(campana_sd, nombre), getattr(contrato, nombre))

    def test_validacion_fisica_50_casos_y_reconciliacion_37_pares(self):
        v = self.rep["validacion_fisica"]
        self.assertTrue(v["pasa_validacion_fisica"])
        self.assertEqual(v["n_casos_validados"], 50)
        self.assertEqual(v["n_pares_reconciliados"], 37)
        self.assertGreaterEqual(v["min_stock_global"], -1e-6)
        self.assertLessEqual(v["max_error_balance_reportado"], 1e-5)
        self.assertLessEqual(v["max_error_balance_recalculado"], 1e-5)
        self.assertLessEqual(v["max_diff_coeficientes_comparaciones"], 1e-12)
        self.assertLessEqual(v["max_diff_ingresoOtros_Cafe_vs_Base"], 1e-8)

    def test_bloqueo_economico_real_sin_imputar_ceros_a_rubros_nulos(self):
        b = self.rep["bloqueo_economico"]
        self.assertTrue(b["bloqueado_para_recomendacion_real"])
        self.assertFalse(b["es_recomendacion_real"])
        self.assertEqual(b["estatus_real"], "BLOQUEADO_FALTAN_DATOS")
        self.assertEqual(
            b["campos_nulos_no_imputables"],
            ["costo_otros_alimentos", "costo_implementacion", "costo_capital_extra"],
        )

    def test_cafe_solo_inmune_a_B_y_phi_otros_y_devengo_invierte_signo_en_BaseP10(self):
        c = self.rep["cafe_solo_inmune_a_B_y_phi_otros"]
        self.assertAlmostEqual(c["delta_ingreso_otros"], 0.0, places=6)
        self.assertAlmostEqual(c["contribucion_4ins_recepcion"], 11237.70, places=2)
        self.assertAlmostEqual(c["techo_costos_omitidos_Cimpl_mas_Ccap_para_superar_eps"], 10987.70, places=2)

        # Inversión de signo en BaseP10 con B=10,000 según devengo: recepción (<10k) vs pedido (>10k)
        dev_b10 = self.rep["sensibilidad_devengo_P10"]["BaseP10_vs_BaseA0"]
        self.assertLess(dev_b10["recepcion_sin_B"], 10000.0)
        self.assertGreater(dev_b10["pedido_sin_B"], 10000.0)

    def test_dominancia_estricta_sinergia_y_riesgo_aislado_palanca_2(self):
        for clave_phi in ("0.00", "0.40", "1.00"):
            blq = self.rep["evaluacion_dueno_sintetico_por_phi_otros"][clave_phi]
            self.assertFalse(blq["es_recomendacion_real"])
            ev4 = blq["evaluacion_4_alternativas_negocio"]
            ev4_api = blq["evaluacion_4_alternativas_api"]
            self.assertFalse(ev4["es_probabilidad"])

            # En API ninguna alternativa distinta de A0 está permitida
            for tag, det in ev4_api["por_realizacion"].items():
                self.assertEqual(det["delta_puntual"], "A0", f"API debía forzar A0 en {tag}")

            # Dominancia estricta invariante en todo phi_otros ∈ [0, 1]
            doms = {(d["dominante"], d["dominada"]) for d in ev4["dominancia"]["estricta"]}
            self.assertIn(("Cafe", "A0"), doms)
            self.assertIn(("Cafe+Camp", "Camp"), doms)
            if clave_phi == "1.00":
                self.assertIn(("Cafe", "Camp"), doms)

            # Wald siempre elige Cafe; Savage siempre elige Cafe+Camp
            self.assertEqual(ev4["wald_maximin"]["accion"], "Cafe")
            self.assertEqual(ev4["savage_minimax_regret"]["accion"], "Cafe+Camp")

            # Palanca 2 aislada (Cafe+Camp vs Cafe): revela riesgo a la baja de -11,355 en P00
            pal2 = blq["palanca_2_aislada_CafeCamp_vs_Cafe"]
            self.assertAlmostEqual(pal2["por_realizacion"]["P00"]["delta_J_neto"]["Cafe+Camp"], -11355.16, places=1)
            self.assertAlmostEqual(pal2["cotas_simplex"]["Cafe+Camp"]["p_adversa_max_suficiente"], 2000.0 / 11355.16, places=3)
            fb_p00_p10 = next(
                f for f in pal2["fronteras_binarias"]["Cafe+Camp"]
                if f["realizacion_adversa"] == "P00" and f["realizacion_favorable"] == "P10"
            )
            self.assertTrue(fb_p00_p10["riesgo_veta_ganancia_positiva"])
            self.assertAlmostEqual(fb_p00_p10["p_critico_riesgo"], 0.8239, places=3)

        # Sinergia superaditiva en P10: +7,868 MXN (independiente de phi_otros porque dOtros cancela)
        sin_p10 = self.rep["evaluacion_dueno_sintetico_por_phi_otros"]["0.40"]["fronteras_presupuesto_y_sinergia"]["P10"]["sinergia_superaditiva"]
        self.assertAlmostEqual(sin_p10, 7868.03, places=1)

    def test_reduccion_escenarios_dos_niveles_y_sensibilidad_inventario_inicial(self):
        red = self.rep["reduccion_escenarios"]
        self.assertFalse(red["es_probabilidad"])

        # Nivel 1 (4 alternativas): 14 -> 12, elimina solo P09 y P14, preserva Alto
        n1 = red["nivel_1_cuatro_alternativas"]
        self.assertEqual(n1["n_original"], 14)
        self.assertEqual(n1["n_reducido"], 12)
        self.assertEqual([e["escenario"] for e in n1["eliminados"]], ["P09", "P14"])
        self.assertIn("Alto", [c["escenario"] for c in n1["conservados"]])

        # Nivel 2 (sin alternativa dominada Camp): 14 -> 6 (P00, P05, P08, P10, P30, Alto)
        n2 = red["nivel_2_sin_alternativa_dominada_Camp"]
        self.assertEqual(n2["n_original"], 14)
        self.assertEqual(n2["n_reducido"], 6)
        self.assertEqual([c["escenario"] for c in n2["conservados"]], ["P00", "P05", "P08", "P10", "P30", "Alto"])

        # Sensibilidad cafe0: 5 -> 3 (agrupa 3.4/3.5/3.6 kg, conserva 3.7 kg y el salto en 3.9 kg)
        sens = red["sensibilidad_inventario_inicial"]
        self.assertEqual(sens["n_original"], 5)
        self.assertEqual(sens["n_reducido"], 3)
        self.assertEqual([g["miembros"] for g in sens["grupos_equivalentes"]], [["3.4kg", "3.5kg", "3.6kg"], ["3.7kg"], ["3.9kg"]])
        # En 3.4..3.6 kg Camp sola tiene ΔJ ∈ (+27, +108) < eps=250 -> delta retiene A0 en los 5 niveles
        for item in sens["detalle"]:
            self.assertFalse(item["camp_supera_eps_phi0"])
            self.assertTrue(item["both_supera_eps_phi0"])

    def test_dias_negativos_caen_de_7_a_1_al_corregir_politica_de_cafe(self):
        dn = self.rep["episodios_diarios_negativos"]
        self.assertEqual(dn["BaseP10_vs_BaseA0"]["dias_con_delta_R_negativo"], 7)
        self.assertEqual(dn["CafeP10_vs_CafeA0"]["dias_con_delta_R_negativo"], 1)


if __name__ == "__main__":
    unittest.main()
