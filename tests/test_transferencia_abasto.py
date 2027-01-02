"""Pruebas de transferencia del contrato matemático v1.2 al caso C-02 (abasto en OpenModelica).

Separa explícitamente:
  - TestEvidenciaRealC02: pruebas sobre evidencia real de SDSC / C-02 (sin valores inventados).
  - TestPropiedadesHipoteticasInventario: pruebas matemáticas de propiedades con valores
    explícitamente hipotéticos (nunca recomendaciones reales).
"""

import unittest

import numpy as np

from prototipos.contratacion import decidir
from prototipos.transferencia_abasto import (
    FUNCIONES_REUTILIZADAS_SIN_CAMBIOS,
    abasto_c02,
    auditar_admisibilidad_api,
    caracterizar_sin_modelo_inventario,
    cargar_datos_c02,
    describir_experimento_futuro_p3,
    inferir_contraste_enero_2025,
    inferir_rivales_historia_2024,
    politica_permitida_api,
    prueba_hipotetica_limite_riesgo_delta,
    prueba_hipotetica_venta_vs_ganancia,
    prueba_hipotetica_voi_crn,
    verificar_contrato_economico,
)
from prototipos.transferencia_abasto.evaluar_c02 import ejecutar_reporte


class TestEvidenciaRealC02(unittest.TestCase):
    """Pruebas estrictamente sobre los artefactos reales de C-02 (sin costos ni probabilidades inventadas)."""

    @classmethod
    def setUpClass(cls):
        cls.datos = cargar_datos_c02()

    def test_importa_directamente_primitivas_del_contrato_v1_2(self):
        """Independencia de dominio: reutiliza las funciones exactas de decidir.py sin reimplementarlas."""
        for nombre in FUNCIONES_REUTILIZADAS_SIN_CAMBIOS:
            self.assertIs(getattr(abasto_c02, nombre), getattr(decidir, nombre))

    def test_bloquea_recomendacion_definitiva_cuando_faltan_costos_en_c02(self):
        """C-02 no trae costos unitarios ni margen: el contrato bloquea en vez de optimizar venta bruta."""
        res = verificar_contrato_economico(self.datos)
        self.assertEqual(res["fuente"], "EVIDENCIA_REAL_SDSC_C02")
        self.assertTrue(res["bloqueado"])
        self.assertFalse(res["completo"])
        self.assertEqual(res["motivo"], "faltan_costos_economicos")
        self.assertIsNone(res["recomendacion_definitiva"])
        self.assertIn("costo_leche_mxn_L", res["faltantes_criticos"])
        self.assertIn("margen_sin_leche", res["faltantes_criticos"])

    def test_admisibilidad_operativa_api_sobre_390_politicas_y_rechazo_tope_menor_punto(self):
        """Solo `todo junto` con `tope >= punto` es admisible en la API real de SDSC."""
        aud = auditar_admisibilidad_api(self.datos)
        self.assertEqual(aud["total_politicas_csv"], 390)
        self.assertEqual(aud["total_permitidas_api"], 190)
        self.assertEqual(aud["total_no_permitidas_api"], 200)
        self.assertEqual(aud["por_familia"]["todo junto"]["permitidas"], 190)
        self.assertEqual(aud["por_familia"]["solo leche y avena"]["permitidas"], 0)
        # Regla adicional de la API (solicitudes.json): rechaza tope < punto incluso en `todo junto`
        invalida = {"familia": "todo junto", "tope": 0.30, "punto": 0.45}
        self.assertFalse(politica_permitida_api(invalida, self.datos["estado_final"]))

    def test_inferencia_rivales_2024_descarta_merma_proporcional_y_conserva_empate_no_identificable(self):
        """Evidencia real de 2024: `Merma proporcional` colapsa y los 3 rivales por edad empatan."""
        inf = inferir_rivales_historia_2024(self.datos)
        w = inf["pesos_posteriores"]
        self.assertAlmostEqual(sum(w.values()), 1.0, places=9)
        self.assertLess(w["Merma proporcional, pide al cerrar"], 1e-10)
        for rival_edad in (
            "Por edad, pide al cerrar",
            "Por edad, pide al abrir",
            "Por edad, pide cada 3 días",
        ):
            self.assertAlmostEqual(w[rival_edad], 1.0 / 3.0, places=3)

    def test_contraste_enero_2025_actualiza_pesos_sin_usar_prediccion_3(self):
        """Evidencia real de enero 2025 (`contraste`): favorece 55 L / 10 L sobre 48 L y 52 L."""
        inf = inferir_contraste_enero_2025(self.datos)
        w = inf["pesos_posteriores"]
        self.assertAlmostEqual(sum(w.values()), 1.0, places=9)
        self.assertGreater(w["Leche 55 L, avena 10.0 L"], w["Leche 48 L, avena 8.4 L"])
        self.assertGreater(w["Leche 55 L, avena 10.0 L"], w["Leche 52 L, avena 9.2 L"])

    def test_prediccion_3_solo_se_describe_como_experimento_futuro_no_ejecutado(self):
        """`prediccion_3.json` no se usa como evidencia observada ni permite VOI real sin trayectorias/costos."""
        p3 = describir_experimento_futuro_p3(self.datos)
        self.assertFalse(p3["usado_como_evidencia_observada"])
        self.assertEqual(p3["estado_en_c02"], "CONGELADA, SIN EJECUTAR")
        self.assertTrue(p3["rangos_venta_solapan"])
        self.assertFalse(p3["puede_calcular_voi_real_hoy"])
        self.assertGreaterEqual(len(p3["faltantes_para_voi_real"]), 3)

    def test_sin_modelo_se_caracteriza_sin_declararse_calibrado_ni_usar_entradas_exogenas(self):
        """Caracteriza la sensibilidad de `sin_modelo` en canales internos de inventario."""
        car = caracterizar_sin_modelo_inventario(self.datos)
        self.assertFalse(car["calibrado_para_inventarios"])
        sens = car["sensibilidad_a_escala_sigma"]
        # En todas las escalas probadas, `Merma proporcional` excede el umbral heredado
        for clave in ("sigma_x0.25", "sigma_x0.5", "sigma_x1.0", "sigma_x2.0"):
            self.assertGreater(sens[clave]["historia_merma_proporcional_z_max"], car["z_adm_historia_k6"])
        # Al encoger sigma a x0.25, el umbral heredado dispara falso `sin_modelo` en los modelos por edad
        self.assertFalse(sens["sigma_x1.0"]["historia_dispararia_sin_modelo"])
        self.assertTrue(sens["sigma_x0.25"]["historia_dispararia_sin_modelo"])


class TestPropiedadesHipoteticasInventario(unittest.TestCase):
    """Pruebas matemáticas con valores explícitamente hipotéticos (nunca recomendaciones reales)."""

    @classmethod
    def setUpClass(cls):
        cls.datos = cargar_datos_c02()

    def test_venta_no_equivale_a_ganancia_y_delta_respeta_permitidas(self):
        """Con costos hipotéticos explícitos: `delta` distingue venta de ganancia y respeta `permitidas`."""
        res = prueba_hipotetica_venta_vs_ganancia(
            self.datos,
            margen_sin_leche=0.30,
            costo_leche_mxn_L=32.0,
            costo_avena_mxn_L=42.0,
            actual="todo_40",
            horizonte_dias=90,
            l_max=10_000.0,
            eps_cierre=1_500.0,
        )
        self.assertEqual(res["tipo"], "PRUEBA_MATEMATICA_HIPOTETICA")
        self.assertFalse(res["es_recomendacion_real"])
        # Venta bruta elegiría 0.45 (y 0.50 supera a 0.40 en venta), pero en ganancia neta ambos pierden
        self.assertEqual(res["elegida_si_se_optimizara_venta_bruta_api"], "todo_45")
        self.assertGreater(res["G_venta_bruta"]["todo_45"], 0.0)
        self.assertGreater(res["G_venta_bruta"]["todo_50"], 0.0)
        self.assertLess(res["G_neto"]["todo_45"], 0.0)
        self.assertLess(res["G_neto"]["todo_50"], 0.0)
        # Dentro de la API, `delta` elige `todo_35` y nunca las familias inadmisibles aunque dominen
        self.assertEqual(res["elegida_por_delta_neto_api"], "todo_35")
        self.assertEqual(res["elegida_sin_restriccion_api"], "solo_util_28_8")
        self.assertGreater(res["brecha_api_hipotetica_mxn"], 0.0)

    def test_delta_bloquea_accion_con_ganancia_positiva_si_riesgo_supera_l_max(self):
        """En regímenes hipotéticos explícitos, `D(a; W) > L_max` bloquea una acción con `G > 0`."""
        regimenes = [
            {"margen_sin_leche": 0.45, "costo_leche_mxn_L": 22.0, "costo_avena_mxn_L": 42.0},
            {"margen_sin_leche": 0.15, "costo_leche_mxn_L": 38.0, "costo_avena_mxn_L": 42.0},
        ]
        res = prueba_hipotetica_limite_riesgo_delta(
            self.datos,
            regimenes_economicos_hipoteticos=regimenes,
            pesos_hipoteticos=[0.55, 0.45],
            acciones_alias=("todo_30", "todo_40"),
            horizonte_dias=90,
            l_max=1_200.0,
            eps_cierre=500.0,
        )
        self.assertFalse(res["es_recomendacion_real"])
        self.assertGreater(res["G"]["todo_40"], 500.0)
        self.assertGreater(res["D"]["todo_40"], 1_200.0)
        self.assertEqual(res["elegida_sin_l_max"], "todo_40")
        self.assertEqual(res["elegida_con_l_max"], "todo_30")

    def test_voi_crn_es_positivo_con_senal_discriminante_y_nulo_con_ruido_puro(self):
        """Propiedades de VOI con primitivas CRN de `decidir.py` en escenarios hipotéticos."""
        regimenes = [
            {"margen_sin_leche": 0.45, "costo_leche_mxn_L": 22.0, "costo_avena_mxn_L": 42.0},
            {"margen_sin_leche": 0.15, "costo_leche_mxn_L": 38.0, "costo_avena_mxn_L": 42.0},
        ]
        base = prueba_hipotetica_limite_riesgo_delta(
            self.datos,
            regimenes_economicos_hipoteticos=regimenes,
            pesos_hipoteticos=[0.55, 0.45],
            acciones_alias=("todo_30", "todo_40"),
            horizonte_dias=90,
            l_max=1_200.0,
            eps_cierre=500.0,
        )
        J = np.asarray(base["J"], dtype=float)
        W = np.asarray([0.55, 0.45], dtype=float)
        perm = np.array([True, True], dtype=bool)

        voi_info = prueba_hipotetica_voi_crn(
            J, W, perm, [(np.array([22.0, 38.0]), 1.0)],
            l_max=1_200.0, eps_cierre=500.0, costo_investigacion=200.0, S=512, semilla=42,
        )
        voi_ruido = prueba_hipotetica_voi_crn(
            J, W, perm, [(np.array([0.0, 0.0]), 10.0)],
            l_max=1_200.0, eps_cierre=500.0, costo_investigacion=200.0, S=512, semilla=42,
        )
        self.assertGreater(voi_info["voi_bruto"], 2_000.0)
        self.assertGreater(voi_info["voi_neto"], 0.0)
        self.assertGreater(voi_info["tasa_cambio_decision"], 0.3)
        self.assertGreaterEqual(voi_ruido["voi_bruto"], -1e-6)
        self.assertAlmostEqual(voi_ruido["voi_bruto"], 0.0, places=6)
        self.assertLess(voi_ruido["voi_neto"], 0.0)

    def test_reporte_completo_mantiene_separacion_bloque_A_y_bloque_B(self):
        """El reporte ejecutable separa estrictamente evidencia real de pruebas hipotéticas."""
        rep = ejecutar_reporte()
        self.assertIn("bloque_A_evidencia_real_sdsc_c02", rep)
        self.assertIn("bloque_B_pruebas_matematicas_hipoteticas", rep)
        self.assertTrue(rep["bloque_A_evidencia_real_sdsc_c02"]["contrato_economico"]["bloqueado"])
        for clave in (
            "venta_vs_ganancia_y_permitidas",
            "limite_riesgo_delta",
            "voi_crn_senal_discriminante",
            "voi_crn_ruido_puro",
        ):
            self.assertFalse(rep["bloque_B_pruebas_matematicas_hipoteticas"][clave]["es_recomendacion_real"])


if __name__ == "__main__":
    unittest.main()
