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
    cotas_simplex_contrato,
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

    def test_fuente_unica_de_verdad_identidad_entre_dominios(self):
        """Paso 3 + Paso 2: contratación, abasto y campaña comparten la misma identidad de objeto (`is`)."""
        from prototipos.transferencia_abasto import abasto_c02
        from prototipos.transferencia_campana import economia as campana_eco

        # Contratación (decidir.py) re-exporta las primitivas exactas de buffalo.contrato
        self.assertIs(decidir_v1_2.evalua_terminal, evalua_terminal)
        self.assertIs(decidir_v1_2.delta, delta)
        self.assertIs(decidir_v1_2._delta_batch, delta_batch)
        self.assertIs(decidir_v1_2.log_verosimilitud_t, log_verosimilitud_t)
        self.assertIs(decidir_v1_2._log_t_batch, log_t_batch)
        self.assertIs(decidir_v1_2._normaliza_batch, normaliza_batch)
        self.assertIs(decidir_v1_2._sortea_estados_crn, sortea_estados_crn)

        # Abasto y campaña comparten la misma identidad con buffalo.contrato y con decidir.py
        self.assertIs(abasto_c02.delta, delta)
        self.assertIs(abasto_c02.evalua_terminal, evalua_terminal)
        self.assertIs(abasto_c02.log_verosimilitud_t, log_verosimilitud_t)
        self.assertIs(campana_eco.delta, delta)
        self.assertIs(campana_eco.evalua_terminal, evalua_terminal)

        # transferencia_campana ya tiene cero importaciones de prototipos.contratacion
        raiz_camp = Path(__file__).resolve().parents[1] / "prototipos" / "transferencia_campana"
        for ruta in sorted(raiz_camp.glob("*.py")):
            tree = ast.parse(ruta.read_text(encoding="utf-8"), filename=str(ruta))
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertFalse(mod.startswith("prototipos.contratacion"), f"{ruta}: importa desde {mod}")


class TestCanalesOrtogonalesPunto2(unittest.TestCase):
    """Punto 2: regla contra doble conteo de evidencia y detección de no-identificabilidad."""

    def _canales_c02_enero(self) -> list[CanalObservacion]:
        # Estructura real diagnosticada en C-02 enero 2025: 3 hipótesis [48 L, 52 L, 55 L],
        # donde 48 L y 52 L producen predicciones idénticas, `venta` y `dias_sin_leche` comparten
        # fuente `pos`, `leche_perdida` es derivada algebraicamente de (`compras_leche`, `venta`)
        # y `entradas` es exógena.
        return [
            CanalObservacion("compras_leche", 16.03, np.array([15.5, 15.5, 15.79]), 1.2, fuente="inventario"),
            CanalObservacion("venta", 1420.0, np.array([1400.0, 1400.0, 1425.0]), 35.0, fuente="pos"),
            CanalObservacion("dias_sin_leche", 0.0, np.array([2.5, 2.5, 0.2]), 1.0, fuente="pos"),
            CanalObservacion(
                "leche_perdida",
                12.0,
                np.array([18.0, 18.0, 11.5]),
                3.0,
                fuente="balance",
                derivado_de=("compras_leche", "venta"),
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

    def test_bloquea_derivados_solo_cuando_estan_todos_los_padres_y_fuentes_compartidas(self):
        canales = self._canales_c02_enero()
        # Con ambos padres (`compras_leche`, `venta`) presentes, `leche_perdida` es redundante y bloquea
        with self.assertRaises(ErrorCanalesNoOrtogonales):
            auditar_canales(canales, modo_fuente_compartida="bloquear", permitir_derivados=False)

        # Si falta uno de los padres (`compras_leche`), `leche_perdida` aporta información nueva (solo solapamiento parcial)
        sin_compras_y_sin_dsl = [c for c in canales if c.nombre not in ("compras_leche", "dias_sin_leche")]
        aud_parcial = auditar_canales(sin_compras_y_sin_dsl, modo_fuente_compartida="bloquear", permitir_derivados=False)
        self.assertIn("leche_perdida", aud_parcial["canales_internos_activos"])
        self.assertEqual(aud_parcial["canales_derivados_detectados"], [])
        self.assertEqual(len(aud_parcial["canales_derivados_parciales"]), 1)
        self.assertEqual(aud_parcial["canales_derivados_parciales"][0]["padres_faltantes"], ["compras_leche"])

        # Quitando el derivado pero dejando `venta` + `dias_sin_leche` todavía bloquea por fuente compartida `pos`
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

        # `leche_perdida` excluido, `entradas_clientes` exógeno excluido, `inventario` (1.0) + `pos` (0.5 + 0.5) = 2.0
        self.assertEqual(
            res_bloque["auditoria_canales"]["canales_internos_activos"],
            ["compras_leche", "venta", "dias_sin_leche"],
        )
        self.assertEqual(res_bloque["auditoria_canales"]["canales_exogenos_excluidos"], ["entradas_clientes"])
        self.assertAlmostEqual(res_bloque["auditoria_canales"]["k_efectivo"], 2.0, places=9)
        self.assertAlmostEqual(res_bloque["auditoria_canales"]["pesos_efectivos"]["compras_leche"], 1.0, places=9)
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
    """Punto 4: Boole con len(activos), hook de refinamiento local, alcance interno/exógeno y calibración."""

    def test_bonferroni_usa_len_activos_por_boole_y_no_k_efectivo_con_fuente_compartida(self):
        canales = [
            CanalObservacion("venta", 1420.0, np.array([1400.0, 1425.0]), 35.0, fuente="pos", alcance="interno"),
            CanalObservacion("dias_sin_leche", 0.3, np.array([2.5, 0.2]), 0.8, fuente="pos", alcance="interno"),
        ]
        res = evaluar_sin_modelo(canales, modo_fuente_compartida="ponderar_bloque")
        # k_efectivo = 1.0 por ponderación de bloque, pero Boole sobre max de 2 canales exige k_bonferroni = 2
        self.assertAlmostEqual(res["k_efectivo"], 1.0, places=9)
        self.assertEqual(res["k_bonferroni"], 2)
        z_boole = umbral_sin_modelo_dominio(2.0, alpha=0.01, factor_calibracion=1.0)
        z_kef = umbral_sin_modelo_dominio(1.0, alpha=0.01, factor_calibracion=1.0)
        self.assertGreater(z_boole, z_kef)
        self.assertAlmostEqual(res["umbral_z"], z_boole, places=12)

    def test_choque_exogeno_no_refuta_modelo_interno_y_reporta_alerta_aparte(self):
        canales = [
            CanalObservacion("dias_sin_leche", 0.3, np.array([0.2, 2.5]), 0.8, fuente="pos", alcance="interno"),
            CanalObservacion("entradas_diciembre", 40.0, np.array([100.0, 100.0]), 5.0, fuente="puerta", alcance="exogeno"),
        ]
        llamado = []
        res = evaluar_sin_modelo(
            canales,
            nombres_hipotesis=["al_cerrar", "al_inicio"],
            refinar_hipotesis_fn=lambda act: llamado.append(len(act)) or 0.1,
        )
        self.assertTrue(res["evaluable"])
        self.assertFalse(res["sin_modelo"])
        # No debe invocar refinamiento local si la malla discreta ya pasa
        self.assertEqual(llamado, [])
        self.assertFalse(res["refinamiento_local"]["invocado"])
        self.assertEqual(res["estatus_calibracion"], "TEORICO_NO_CALIBRADO_EN_DOMINIO")
        self.assertFalse(res["calibrado_en_dominio"])
        self.assertEqual(len(res["alertas_exogenas"]), 1)
        self.assertTrue(res["alertas_exogenas"][0]["anomalia_exogena_detectada"])
        self.assertFalse(res["alertas_exogenas"][0]["refuta_modelo_interno"])

    def test_hook_refinamiento_local_rescata_malla_discreta_y_calibracion_en_dominio_controla_falsa_alarma(self):
        canales_rotos = [
            CanalObservacion("dias_sin_leche", 15.0, np.array([0.5, 1.0]), 1.0, fuente="pos", alcance="interno"),
        ]
        res_roto = evaluar_sin_modelo(canales_rotos, nombres_hipotesis=["M1", "M2"])
        self.assertTrue(res_roto["sin_modelo"])

        # Si el refinamiento local encuentra una hipótesis continua con z = 1.2 <= umbral, rescata el modelo
        res_rescatado = evaluar_sin_modelo(canales_rotos, refinar_hipotesis_fn=lambda _act: 1.2)
        self.assertFalse(res_rescatado["sin_modelo"])
        self.assertTrue(res_rescatado["refinamiento_local"]["invocado"])
        self.assertTrue(res_rescatado["refinamiento_local"]["rescato_modelo"])
        self.assertAlmostEqual(res_rescatado["z_min_sobre_hipotesis"], 1.2, places=9)

        # Si el refinamiento local tampoco baja del umbral (z = 9.0), mantiene sin_modelo = True
        res_persistente = evaluar_sin_modelo(canales_rotos, refinar_hipotesis_fn=lambda _act: 9.0)
        self.assertTrue(res_persistente["sin_modelo"])
        self.assertTrue(res_persistente["refinamiento_local"]["invocado"])
        self.assertFalse(res_persistente["refinamiento_local"]["rescato_modelo"])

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
    """Punto 1: EIG epistémico coherente bayesianamente, sin costos y bloqueado si es_probabilidad=False."""

    def test_eig_bloquea_es_probabilidad_false_y_fuentes_compartidas(self):
        w = np.array([0.5, 0.5])
        c_ok = [CanalDiseno("discriminador", np.array([0.0, 20.0]), 1.0, fuente="sensor_a")]
        with self.assertRaises(ValueError):
            eig_experimento(w, c_ok, S=256, es_probabilidad=False)
        with self.assertRaises(ValueError):
            comparar_disenos_eig(w, {"d1": c_ok}, S=256, es_probabilidad=False)

        # Bloquea fuentes compartidas estrictamente (sin modo ponderar_bloque)
        with self.assertRaises(ErrorCanalesNoOrtogonales):
            eig_experimento(
                w,
                [
                    CanalDiseno("venta", np.array([0.0, 5.0]), 1.0, fuente="pos"),
                    CanalDiseno("dias_sin_leche", np.array([0.0, 3.0]), 1.0, fuente="pos"),
                ],
                S=256,
            )

    def test_eig_es_cero_en_ruido_puro_y_cerca_de_un_bit_en_rivales_separados(self):
        w = np.array([0.5, 0.5])
        c_nulo = [CanalDiseno("sin_senal", np.array([10.0, 10.0]), 1.0, fuente="sensor_a")]
        c_fuerte = [CanalDiseno("discriminador", np.array([0.0, 20.0]), 1.0, fuente="sensor_a")]

        res_nulo = eig_experimento(w, c_nulo, S=2048, semilla=11)
        res_fuerte = eig_experimento(w, c_fuerte, S=2048, semilla=11)

        self.assertFalse(res_nulo["es_valor_economico"])
        self.assertTrue(res_nulo["es_probabilidad"])
        self.assertAlmostEqual(res_nulo["entropia_prior_bits"], 1.0, places=9)
        self.assertLess(res_nulo["eig_bits"], 1e-3)
        self.assertGreater(res_fuerte["eig_bits"], 0.99)
        self.assertLessEqual(res_fuerte["eig_bits"], 1.0 + 1e-9)

    def test_eig_con_grupos_mecanismo_marginaliza_nuisance_y_ordena_disenos(self):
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

        # También bloquea derivados cuando todos los padres están presentes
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
    """Punto 3: modo formal sin `W`, costo_deshacer en Savage/argmax y cotas cerradas en Δ^{N-1}."""

    def test_costo_deshacer_se_aplica_en_argmax_y_savage_cuando_actual_no_es_cero(self):
        # actual=1 (A1 ya puesta), costo_deshacer=500:
        # En s1: J bruto = (10000, 9700), pero al descontar 500 a A0 -> J_neto = (9500, 9700) -> gana A1!
        # En s2: J bruto = (10000, 9000) -> J_neto = (9500, 9000) -> gana A0 por 500 (regret de A1 = 500, no 1000).
        J_map = {
            "s1": {"A0": 10000.0, "A1": 9700.0},
            "s2": {"A0": 10000.0, "A1": 9000.0},
        }
        res = evaluar_sin_W(J_map, ("A0", "A1"), l_max=1000.0, eps_cierre=250.0, actual=1, costo_deshacer=500.0)
        self.assertEqual(res["por_realizacion"]["s1"]["argmax_J_permitida"], "A1")
        self.assertEqual(res["por_realizacion"]["s1"]["delta_puntual"], "A1")
        self.assertAlmostEqual(res["por_realizacion"]["s1"]["J_neto"]["A0"], 9500.0, places=9)
        self.assertAlmostEqual(res["por_realizacion"]["s1"]["J_neto"]["A1"], 9700.0, places=9)
        # Regret en s1: A0 tiene regret 200, A1 tiene 0. En s2: A0 tiene 0, A1 tiene 500.
        self.assertAlmostEqual(res["savage_minimax_regret"]["arrepentimiento_max_por_accion"]["A0"], 200.0, places=9)
        self.assertAlmostEqual(res["savage_minimax_regret"]["arrepentimiento_max_por_accion"]["A1"], 500.0, places=9)
        self.assertEqual(res["savage_minimax_regret"]["accion"], "A0")

    def test_modo_sin_W_y_cotas_simplex_sobre_ci_campana_verificadas_por_montecarlo(self):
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
        self.assertEqual(res["dominancia"]["estricta"], [])
        self.assertEqual(res["wald_maximin"]["accion"], "A0")
        self.assertEqual(res["savage_minimax_regret"]["accion"], "A0")
        self.assertAlmostEqual(res["savage_minimax_regret"]["arrepentimiento_max_por_accion"]["A0"], 8678.90, places=2)
        self.assertAlmostEqual(res["savage_minimax_regret"]["arrepentimiento_max_por_accion"]["A1"], 10745.62, places=2)

        # Cotas cerradas sobre todo Δ^5 para A1
        cs = res["cotas_simplex"]["A1"]
        self.assertTrue(cs["factible_en_simplex"])
        self.assertAlmostEqual(cs["p_favorable_necesaria_min"], 0.07641, places=4)
        self.assertFalse(cs["suficiente_en_simplex"])  # MedioVida2 tiene +43.42 < eps=250
        self.assertAlmostEqual(cs["p_material_suficiente_min"], 0.81388, places=4)
        self.assertAlmostEqual(cs["p_adversa_max_suficiente"], 2000.0 / 10745.620990869851, places=6)

        # Verificación Monte Carlo sobre 5,000 creencias aleatorias en Δ^5
        rids = list(J_por_rid.keys())
        d_vec = np.array([res["por_realizacion"][r]["delta_J_neto"]["A1"] for r in rids])
        mask_fav = d_vec > 0.0
        mask_mat = d_vec >= 250.0
        rng = np.random.default_rng(2027)
        W_mc = rng.dirichlet(np.ones(len(rids)), size=5000)
        G_mc = W_mc @ d_vec
        D_mc = W_mc @ np.maximum(0.0, -d_vec)
        admisible_mc = (G_mc >= 250.0) & (D_mc <= 2000.0)
        p_fav_mc = W_mc[:, mask_fav].sum(axis=1)
        p_mat_mc = W_mc[:, mask_mat].sum(axis=1)

        # 1) Cota necesaria: ningún punto con p_fav < p_favorable_necesaria_min es admisible
        self.assertFalse(np.any(admisible_mc[p_fav_mc < cs["p_favorable_necesaria_min"] - 1e-12]))
        # 2) Cota suficiente material: todo punto con p_mat >= p_material_suficiente_min es admisible
        self.assertTrue(np.all(admisible_mc[p_mat_mc >= cs["p_material_suficiente_min"] + 1e-12]))

        # También verificar un caso donde todos los favorables superan eps -> cota suficiente total válida
        d_ej = np.array([-4000.0, -500.0, +1000.0, +3000.0])
        cs_ej = cotas_simplex_contrato(d_ej, l_max=1000.0, eps_cierre=200.0)
        self.assertTrue(cs_ej["suficiente_en_simplex"])
        W_ej = rng.dirichlet(np.ones(4), size=4000)
        G_ej = W_ej @ d_ej
        D_ej = W_ej @ np.maximum(0.0, -d_ej)
        adm_ej = (G_ej >= 200.0) & (D_ej <= 1000.0)
        p_fav_ej = W_ej[:, 2:].sum(axis=1)
        self.assertFalse(np.any(adm_ej[p_fav_ej < cs_ej["p_favorable_necesaria_min"] - 1e-12]))
        self.assertTrue(np.all(adm_ej[p_fav_ej >= cs_ej["p_favorable_suficiente_min"] + 1e-12]))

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
        a_veto, G_veto, D_veto = delta(J_bin, np.array([0.30, 0.70]), np.array([True, True]), l_max=2000.0, eps_cierre=250.0)
        self.assertGreater(G_veto[1], 250.0)
        self.assertGreater(D_veto[1], 2000.0)
        self.assertEqual(a_veto, 0)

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
