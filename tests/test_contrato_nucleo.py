"""Pruebas unitarias e integración para el núcleo matemático desacoplado `buffalo.contrato`.

Verifica:
  1. Punto 5 (extracción incremental): paridad numérica exacta contra `prototipos.contratacion.decidir`
     y cero acoplamiento de `buffalo.contrato` con `prototipos.contratacion`.
  2. Punto 2 (canales ortogonales): bloqueo de canales derivados y fuentes compartidas, ponderación
     por bloque (verosimilitud compuesta), exclusión de canales exógenos e identificabilidad por pares
     (incluyendo reproducción del caso real C-02 enero 2025).
  3. Punto 4 (`sin_modelo` por dominio y alcance): separación `interno` vs `exogeno`, calibración
     explícita por dominio sin heredar `KAPPA_CAL` de contratación.
  4. Punto 1 (EIG epistémico): separación respecto al VOI económico, invariancia ante parámetros
     de molestia (`grupos_mecanismo`), protección anti-doble-conteo y ranking de diseños.
  5. Punto 3 (incertidumbre profunda sin `W`): dominancia, Wald, Savage y fronteras binarias
     analíticas verificadas sobre las 6 realizaciones reales de CI de campaña + contraste directo
     con `delta` en la región de veto por riesgo `[p*_ganancia, p*_riesgo)`.
"""

from __future__ import annotations

import ast
from pathlib import Path
import unittest

import numpy as np

from buffalo.contrato import (
    CanalDiseno,
    CanalObservacion,
    ErrorCanalesNoOrtogonales,
    actualizar_pesos_canales,
    auditar_canales,
    calibrar_factor_sin_modelo,
    comparar_disenos_eig,
    delta,
    delta_batch,
    eig_experimento,
    entropia_bits,
    evalua_terminal,
    evaluar_sin_W,
    evaluar_sin_modelo,
    frontera_binaria_contrato,
    log_t_batch,
    log_verosimilitud_t,
    normaliza_batch,
    sortea_estados_crn,
    umbral_sin_modelo_dominio,
    verificar_identificabilidad_empirica,
)
from prototipos.contratacion import decidir as decidir_v1_2
from prototipos.transferencia_campana import DATOS_HITO2_DIR, evaluar_p0
from tests.test_transferencia_campana import _economia_hipotetica_completa


class TestParidadYDesacoplamientoPunto5(unittest.TestCase):
    """Punto 5 (paso 1): paridad exacta con v1.2 y cero dependencia hacia contratación."""

    def test_buffalo_contrato_no_importa_prototipos_contratacion(self):
        raiz = Path(__file__).resolve().parents[1] / "buffalo" / "contrato"
        archivos = sorted(raiz.glob("*.py"))
        self.assertGreaterEqual(len(archivos), 5)
        for ruta in archivos:
            tree = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertFalse(alias.name.startswith("prototipos"), f"{ruta}: importa {alias.name}")
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertFalse(mod.startswith("prototipos"), f"{ruta}: importa desde {mod}")

    def test_paridad_numerica_exacta_con_decidir_v1_2(self):
        rng = np.random.default_rng(42)
        mu = rng.normal(10.0, 3.0, size=12)
        sigma = rng.uniform(0.5, 2.5, size=12)
        ll_new, z_new = log_verosimilitud_t(11.3, mu, sigma)
        ll_old, z_old = decidir_v1_2.log_verosimilitud_t(11.3, mu, sigma)
        np.testing.assert_allclose(ll_new, ll_old, rtol=1e-13, atol=1e-13)
        np.testing.assert_allclose(z_new, z_old, rtol=1e-13, atol=1e-13)

        y_obs = rng.normal(10.0, 2.0, size=(16, 1))
        lt_new = log_t_batch(y_obs, mu[None, :], sigma[None, :])
        lt_old = decidir_v1_2._log_t_batch(y_obs, mu[None, :], sigma[None, :])
        np.testing.assert_allclose(lt_new, lt_old, rtol=1e-13, atol=1e-13)

        wb_new = normaliza_batch(lt_new)
        wb_old = decidir_v1_2._normaliza_batch(lt_old)
        np.testing.assert_allclose(wb_new, wb_old, rtol=1e-13, atol=1e-13)

        W = rng.dirichlet(np.ones(12))
        idx_new = sortea_estados_crn(W, 64, np.random.default_rng(7))
        idx_old = decidir_v1_2._sortea_estados_crn(W, 64, np.random.default_rng(7))
        np.testing.assert_array_equal(idx_new, idx_old)

        J = rng.normal(1000.0, 250.0, size=(12, 4))
        perm = np.array([True, True, False, True])
        for actual, c_des in [(0, 0.0), (1, 180.0)]:
            g_new, d_new = evalua_terminal(J, W, actual=actual, costo_deshacer=c_des)
            g_old, d_old = decidir_v1_2.evalua_terminal(J, W, actual=actual, costo_deshacer=c_des)
            np.testing.assert_allclose(g_new, g_old, rtol=1e-13, atol=1e-13)
            np.testing.assert_allclose(d_new, d_old, rtol=1e-13, atol=1e-13)

            a_new, gn2, dn2 = delta(J, W, perm, l_max=150.0, eps_cierre=30.0, actual=actual, costo_deshacer=c_des)
            a_old, go2, do2 = decidir_v1_2.delta(J, W, perm, l_max=150.0, eps_cierre=30.0, actual=actual, costo_deshacer=c_des)
            self.assertEqual(a_new, a_old)
            np.testing.assert_allclose(gn2, go2, rtol=1e-13, atol=1e-13)
            np.testing.assert_allclose(dn2, do2, rtol=1e-13, atol=1e-13)

        dJ = J - J[:, 0:1]
        neg_dJ = np.maximum(0.0, -dJ)
        ab_new, gb_new, db_new = delta_batch(dJ, neg_dJ, wb_new, perm, l_max=150.0, eps_cierre=30.0)
        ab_old, gb_old, db_old = decidir_v1_2._delta_batch(dJ, neg_dJ, wb_old, perm, l_max=150.0, eps_cierre=30.0)
        np.testing.assert_array_equal(ab_new, ab_old)
        np.testing.assert_allclose(gb_new, gb_old, rtol=1e-13, atol=1e-13)
        np.testing.assert_allclose(db_new, db_old, rtol=1e-13, atol=1e-13)


class TestCanalesOrtogonalesPunto2(unittest.TestCase):
    """Punto 2: regla contra doble conteo de evidencia y detección de no-identificabilidad."""

    def _canales_c02_enero(self) -> list[CanalObservacion]:
        # Estructura real diagnosticada en C-02 enero 2025: 3 hipótesis [48 L, 52 L, 55 L],
        # donde 48 L y 52 L producen predicciones idénticas, `venta` y `dias_sin_leche` comparten
        # fuente `pos`, `leche_perdida` es derivada algebraicamente y `entradas` es exógena.
        return [
            CanalObservacion("venta", 1420.0, np.array([1400.0, 1400.0, 1425.0]), 35.0, fuente="pos"),
            CanalObservacion("dias_sin_leche", 0.0, np.array([2.5, 2.5, 0.2]), 1.0, fuente="pos"),
            CanalObservacion(
                "leche_perdida",
                12.0,
                np.array([18.0, 18.0, 11.5]),
                3.0,
                fuente="inventario",
                derivado_de=("venta",),
            ),
            CanalObservacion(
                "entradas_clientes",
                70.0,
                np.array([110.0, 110.0, 110.0]),
                5.0,
                fuente="conteo_puerta",
                alcance="exogeno",
            ),
        ]

    def test_bloquea_derivados_y_fuentes_compartidas_por_defecto(self):
        canales = self._canales_c02_enero()
        with self.assertRaises(ErrorCanalesNoOrtogonales):
            auditar_canales(canales, modo_fuente_compartida="bloquear", permitir_derivados=False)

        # Quitando el derivado todavía debe bloquear por fuente compartida `pos`
        sin_derivado = [c for c in canales if c.nombre != "leche_perdida"]
        with self.assertRaises(ErrorCanalesNoOrtogonales):
            auditar_canales(sin_derivado, modo_fuente_compartida="bloquear")

    def test_ponderar_bloque_elimina_derivados_evita_inflacion_y_detecta_gemelos(self):
        canales = self._canales_c02_enero()
        lw0 = np.zeros(3)

        res_bloque = actualizar_pesos_canales(
            lw0,
            canales,
            modo_fuente_compartida="ponderar_bloque",
            permitir_derivados=False,
            nombres_hipotesis=["48L", "52L", "55L"],
        )
        res_ingenuo = actualizar_pesos_canales(
            lw0,
            canales,
            modo_fuente_compartida="permitir_explicito",
            permitir_derivados=True,
            nombres_hipotesis=["48L", "52L", "55L"],
        )

        # `leche_perdida` excluido, `entradas_clientes` exógeno excluido, `pos` ponderado 0.5 + 0.5 = 1.0
        self.assertEqual(res_bloque["auditoria_canales"]["canales_internos_activos"], ["venta", "dias_sin_leche"])
        self.assertEqual(res_bloque["auditoria_canales"]["canales_exogenos_excluidos"], ["entradas_clientes"])
        self.assertAlmostEqual(res_bloque["auditoria_canales"]["k_efectivo"], 1.0, places=9)
        self.assertAlmostEqual(res_bloque["auditoria_canales"]["pesos_efectivos"]["venta"], 0.5, places=9)
        self.assertAlmostEqual(res_bloque["auditoria_canales"]["pesos_efectivos"]["dias_sin_leche"], 0.5, places=9)

        # Evita inflación artificial de P(55L) respecto a la suma ingenua
        self.assertLess(res_bloque["W_post"][2], res_ingenuo["W_post"][2])
        # 48L y 52L deben empatar exactamente y ser detectados como indistinguibles
        self.assertAlmostEqual(res_bloque["W_post"][0], res_bloque["W_post"][1], places=12)
        self.assertFalse(res_bloque["identificabilidad"]["identificable_por_pares"])
        pares = res_bloque["identificabilidad"]["pares_indistinguibles"]
        self.assertEqual(len(pares), 1)
        self.assertEqual((pares[0]["hipotesis_a"], pares[0]["hipotesis_b"]), ("48L", "52L"))

        # Verificar que cambiar la observación exógena no altera W_post en absoluto
        canales_exo_extremo = list(canales[:-1]) + [
            CanalObservacion("entradas_clientes", 5.0, np.array([110.0, 110.0, 110.0]), 5.0, fuente="conteo_puerta", alcance="exogeno")
        ]
        res_exo = actualizar_pesos_canales(lw0, canales_exo_extremo, modo_fuente_compartida="ponderar_bloque")
        np.testing.assert_allclose(res_bloque["W_post"], res_exo["W_post"], rtol=1e-13, atol=1e-13)


class TestSinModeloPorAlcanceYDominioPunto4(unittest.TestCase):
    """Punto 4: separación interno/exógeno y calibración explícita de `sin_modelo` por dominio."""

    def test_choque_exogeno_no_refuta_modelo_interno_y_reporta_alerta_aparte(self):
        canales = [
            CanalObservacion("dias_sin_leche", 0.3, np.array([0.2, 2.5]), 0.8, fuente="pos", alcance="interno"),
            CanalObservacion("entradas_diciembre", 40.0, np.array([100.0, 100.0]), 5.0, fuente="puerta", alcance="exogeno"),
        ]
        res = evaluar_sin_modelo(canales, nombres_hipotesis=["al_cerrar", "al_inicio"])
        self.assertTrue(res["evaluable"])
        self.assertFalse(res["sin_modelo"])
        self.assertEqual(res["estatus_calibracion"], "TEORICO_NO_CALIBRADO_EN_DOMINIO")
        self.assertFalse(res["calibrado_en_dominio"])
        self.assertEqual(len(res["alertas_exogenas"]), 1)
        self.assertTrue(res["alertas_exogenas"][0]["anomalia_exogena_detectada"])
        self.assertFalse(res["alertas_exogenas"][0]["refuta_modelo_interno"])

    def test_fallo_interno_activa_sin_modelo_y_calibracion_en_dominio_controla_falsa_alarma(self):
        canales_rotos = [
            CanalObservacion("dias_sin_leche", 15.0, np.array([0.5, 1.0]), 1.0, fuente="pos", alcance="interno"),
        ]
        res_roto = evaluar_sin_modelo(canales_rotos, nombres_hipotesis=["M1", "M2"])
        self.assertTrue(res_roto["sin_modelo"])

        # Calibración empírica del dominio sobre muestras nulas con ruido más grueso que t_10 puro
        rng = np.random.default_rng(123)
        z_max_nulo = np.max(np.abs(rng.standard_t(df=5.0, size=(2000, 3))), axis=1)
        cal = calibrar_factor_sin_modelo(z_max_nulo, k_efectivo=3.0, alpha=0.01, cuantil_objetivo=0.99)
        self.assertTrue(cal["calibrado_en_dominio"])
        self.assertGreater(cal["factor_calibracion"], 1.0)
        self.assertLessEqual(cal["tasa_falsa_alarma_calibrada"], 0.012)

        res_cal = evaluar_sin_modelo(
            canales_rotos,
            factor_calibracion=cal["factor_calibracion"],
            calibrado_en_dominio=cal["calibrado_en_dominio"],
        )
        self.assertEqual(res_cal["estatus_calibracion"], "CALIBRADO_EN_DOMINIO")
        self.assertAlmostEqual(
            res_cal["umbral_z"],
            umbral_sin_modelo_dominio(1.0, factor_calibracion=cal["factor_calibracion"]),
            places=12,
        )


class TestEIGEpistemicoPunto1(unittest.TestCase):
    """Punto 1: EIG epistémico en bits sin costos, con marginalización de nuisance y anti-doble-conteo."""

    def test_eig_es_cero_en_ruido_puro_y_cerca_de_un_bit_en_rivales_separados(self):
        w = np.array([0.5, 0.5])
        c_nulo = [CanalDiseno("sin_senal", np.array([10.0, 10.0]), 1.0, fuente="sensor_a")]
        c_fuerte = [CanalDiseno("discriminador", np.array([0.0, 20.0]), 1.0, fuente="sensor_a")]

        res_nulo = eig_experimento(w, c_nulo, S=2048, semilla=11)
        res_fuerte = eig_experimento(w, c_fuerte, S=2048, semilla=11)

        self.assertFalse(res_nulo["es_valor_economico"])
        self.assertAlmostEqual(res_nulo["entropia_prior_bits"], 1.0, places=9)
        self.assertLess(res_nulo["eig_bits"], 1e-3)
        self.assertGreater(res_fuerte["eig_bits"], 0.99)
        self.assertLessEqual(res_fuerte["eig_bits"], 1.0 + 1e-9)

    def test_eig_con_grupos_mecanismo_marginaliza_nuisance_y_ordena_disenos(self):
        # 2 mecanismos rivales (M_A, M_B), cada uno con 2 valores de parámetro de molestia `punto` (bajo, alto):
        #   - Diseno `solo_nuisance` identifica `punto` perfectamente ([0, 20, 0, 20]), pero NO distingue M_A vs M_B -> EIG ~ 0 bits.
        #   - Diseno `politica_030` separa M_A de M_B pese a variación en `punto` ([0.0, 0.5, 8.0, 9.0]) -> EIG ~ 1 bit.
        w = np.full(4, 0.25)
        grupos = ["M_A", "M_A", "M_B", "M_B"]
        disenos = {
            "solo_nuisance": [CanalDiseno("metrica_nuisance", np.array([0.0, 20.0, 0.0, 20.0]), 1.0, fuente="pos")],
            "politica_030": [CanalDiseno("dias_sin_leche", np.array([0.0, 0.5, 8.0, 9.0]), 1.0, fuente="pos")],
        }
        comp = comparar_disenos_eig(w, disenos, grupos_mecanismo=grupos, S=2048, semilla=5)
        self.assertFalse(comp["es_valor_economico"])
        self.assertEqual(comp["mejor_diseno"], "politica_030")
        self.assertLess(comp["detalle"]["solo_nuisance"]["eig_bits"], 0.02)
        self.assertGreater(comp["detalle"]["politica_030"]["eig_bits"], 0.90)

        # Además debe bloquear canales derivados en modo estricto
        with self.assertRaises(ErrorCanalesNoOrtogonales):
            eig_experimento(
                w,
                [
                    CanalDiseno("venta", np.array([1.0, 1.0, 5.0, 5.0]), 1.0, fuente="pos"),
                    CanalDiseno("leche_perdida", np.array([2.0, 2.0, 6.0, 6.0]), 1.0, fuente="inv", derivado_de=("venta",)),
                ],
                grupos_mecanismo=grupos,
                S=256,
            )


class TestIncertidumbreProfundaSinWPunto3(unittest.TestCase):
    """Punto 3: modo formal sin `W` defendible aplicado a las 6 realizaciones reales de CI de campaña."""

    def test_modo_sin_W_sobre_ci_campana_y_verificacion_region_veto_por_riesgo(self):
        eco = _economia_hipotetica_completa(devengo="recepcion")
        eco["B"]["A1"]["valor"] = 10000.0
        eco["B"]["A1+pan"]["valor"] = 10000.0
        rep = evaluar_p0(DATOS_HITO2_DIR / "contrato_ci", economia_override=eco)

        J_por_rid = {
            t["realization_id"]: t["evaluacion_economica_puntual"]["J"]
            for t in rep["tripletas"]
            if not t["es_control_nulo"]
        }
        res = evaluar_sin_W(
            J_por_rid,
            ("A0", "A1", "A1+pan"),
            permitidas=(True, True, True),
            l_max=2000.0,
            eps_cierre=250.0,
        )

        self.assertEqual(res["modo"], "INCERTIDUMBRE_PROFUNDA_SIN_W")
        self.assertFalse(res["es_probabilidad"])
        self.assertFalse(res["riesgo_D_activo_puntualmente"])
        # Ninguna acción domina estrictamente a otra en todas las realizaciones
        self.assertEqual(res["dominancia"]["estricta"], [])
        # Wald (maximin ΔJ) y Savage (minimax regret) eligen A0
        self.assertEqual(res["wald_maximin"]["accion"], "A0")
        self.assertEqual(res["savage_minimax_regret"]["accion"], "A0")
        self.assertAlmostEqual(res["savage_minimax_regret"]["arrepentimiento_max_por_accion"]["A0"], 8678.90, places=2)
        self.assertAlmostEqual(res["savage_minimax_regret"]["arrepentimiento_max_por_accion"]["A1"], 10745.62, places=2)

        # Frontera binaria exacta para A1 entre Bajo (-10,745.62) y Alto (+8,678.90)
        pares_a1 = {
            (p["realizacion_adversa"], p["realizacion_favorable"]): p
            for p in res["fronteras_binarias"]["A1"]
        }
        fb = pares_a1[("Bajo", "Alto")]
        self.assertFalse(fb["es_probabilidad_asignada"])
        self.assertTrue(fb["riesgo_veta_ganancia_positiva"])
        self.assertAlmostEqual(fb["p_critico_ganancia"], 0.56607, places=4)
        self.assertAlmostEqual(fb["p_critico_riesgo"], 0.81388, places=4)
        self.assertAlmostEqual(fb["p_critico_contrato"], fb["p_critico_riesgo"], places=9)

        # Verificación directa con `delta` en dos puntos de la mezcla binaria (Bajo, Alto):
        J_bin = np.array([
            [J_por_rid["Bajo"]["A0"], J_por_rid["Bajo"]["A1"]],
            [J_por_rid["Alto"]["A0"], J_por_rid["Alto"]["A1"]],
        ])
        # p = 0.70 cae dentro de [p*_ganancia, p*_riesgo): G > 250 pero D > 2000 -> delta veta A1 y elige A0
        a_veto, G_veto, D_veto = delta(J_bin, np.array([0.30, 0.70]), np.array([True, True]), l_max=2000.0, eps_cierre=250.0)
        self.assertGreater(G_veto[1], 250.0)
        self.assertGreater(D_veto[1], 2000.0)
        self.assertEqual(a_veto, 0)

        # p = 0.85 supera p*_contrato (~0.8139): G > 250 y D <= 2000 -> delta elige A1
        a_ok, G_ok, D_ok = delta(J_bin, np.array([0.15, 0.85]), np.array([True, True]), l_max=2000.0, eps_cierre=250.0)
        self.assertGreater(G_ok[1], 250.0)
        self.assertLessEqual(D_ok[1], 2000.0)
        self.assertEqual(a_ok, 1)

    def test_entropia_y_frontera_validan_entradas(self):
        self.assertAlmostEqual(entropia_bits(np.array([0.5, 0.5])), 1.0, places=12)
        self.assertAlmostEqual(entropia_bits(np.array([1.0, 0.0])), 0.0, places=12)
        with self.assertRaises(ValueError):
            frontera_binaria_contrato(10.0, 20.0, l_max=100.0)


if __name__ == "__main__":
    unittest.main()
