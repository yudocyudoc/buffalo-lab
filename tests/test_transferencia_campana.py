"""Pruebas de aceptación P0 para el adaptador aislado de campaña (Buffalo_03 v0.3 §6).

Cubre:
  1. Lector/validador de esquemas, tripletas, unidades, stocks, balance físico y control nulo.
  2. Identidad contable en flujos físicos con casos calculables a mano (80->56, migración 50->56,
     compras/merma/inventario remanente sin doble conteo, devengo recepción vs pedido, bloqueo económico).
  3. Reutilización directa (`is`) de `decidir.evalua_terminal` y `decidir.delta` sin modificar contratación.
  4. Evaluación real sobre el snapshot congelado del artefacto CI `campana-contrato` (run 53289103243).
"""

import copy
import csv
import json
import tempfile
import unittest
from pathlib import Path

from prototipos.contratacion import decidir
from prototipos.transferencia_campana import (
    DATOS_HITO2_DIR,
    ErrorValidacionP0,
    FUNCIONES_REUTILIZADAS_V1_2,
    calcular_J_flujos_fisicos,
    cargar_economia,
    cargar_escenarios,
    economia as mod_economia,
    evaluar_p0,
    evaluar_tripleta_puntual_con_decidir,
    identidad_condicional_delta_J,
    validar_y_resumir_trayectorias,
    verificar_bloqueo_economico,
)


def _economia_hipotetica_completa(devengo: str = "recepcion") -> dict:
    """Economía explícitamente hipotética para pruebas aritméticas calculables a mano."""
    return {
        "moneda": "MXN",
        "convencion_devengo": devengo,
        "precios": {
            "americano": {"valor": 50.0, "unidad": "MXN/pieza", "estatus": "hipotetico"},
            "pan": {"valor": 30.0, "unidad": "MXN/pieza", "estatus": "hipotetico"},
            "paquete": {"valor": 56.0, "unidad": "MXN/paquete", "estatus": "hipotetico", "base": 80.0, "descuento": 0.30},
        },
        "costo_unitario": {
            "pan": {"valor": 12.0, "unidad": "MXN/pieza", "estatus": "hipotetico"},
            "cafe": {"valor": 200.0, "unidad": "MXN/kg", "estatus": "hipotetico"},
            "leche": {"valor": 28.0, "unidad": "MXN/L", "estatus": "hipotetico"},
            "avena": {"valor": 42.0, "unidad": "MXN/L", "estatus": "hipotetico"},
        },
        "costos_variables_otros": {"A0": {"valor": 0.0, "estatus": "hipotetico"}, "A1": {"valor": 0.0, "estatus": "hipotetico"}, "A1+pan": {"valor": 0.0, "estatus": "hipotetico"}},
        "B": {"A0": {"valor": 0.0, "estatus": "sin campaña"}, "A1": {"valor": 1000.0, "estatus": "hipotetico"}, "A1+pan": {"valor": 1000.0, "estatus": "hipotetico"}},
        "costo_implementacion": {"A0": {"valor": 0.0, "estatus": "hipotetico"}, "A1": {"valor": 0.0, "estatus": "hipotetico"}, "A1+pan": {"valor": 0.0, "estatus": "hipotetico"}},
        "costo_reversion": {"A0": {"valor": 0.0, "estatus": "hipotetico"}, "A1": {"valor": 500.0, "estatus": "hipotetico"}, "A1+pan": {"valor": 500.0, "estatus": "hipotetico"}},
        "L_max": {"valor": 2000.0, "estatus": "hipotetico"},
        "epsilon": {"valor": 250.0, "estatus": "hipotetico"},
    }


def _copiar_contrato_ci(destino: Path) -> tuple[Path, Path, Path]:
    src = DATOS_HITO2_DIR / "contrato_ci"
    esc = destino / "escenarios.csv"
    tray = destino / "trayectorias_bordes.csv"
    eco = destino / "economia.json"
    esc.write_text((src / "escenarios.csv").read_text(encoding="utf-8"), encoding="utf-8")
    tray.write_text((src / "trayectorias_bordes.csv").read_text(encoding="utf-8"), encoding="utf-8")
    eco.write_text((src / "economia.json").read_text(encoding="utf-8"), encoding="utf-8")
    return esc, tray, eco


def _leer_csv(ruta: Path) -> list[dict]:
    with ruta.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


class TestValidadorEsquemaP0(unittest.TestCase):
    """Pruebas de rechazo de insumos defectuosos (Buffalo_03 v0.3 §6 P0)."""

    def test_rechaza_alternativa_faltante_en_tripleta(self):
        with tempfile.TemporaryDirectory() as tmp:
            esc, _, _ = _copiar_contrato_ci(Path(tmp))
            filas = _leer_csv(esc)
            filas = [r for r in filas if not (r["realization_id"] == "Medio" and r["action_id"] == "A1+pan")]
            with esc.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
            with self.assertRaises(ErrorValidacionP0):
                cargar_escenarios(esc)

    def test_rechaza_parametrizacion_duplicada_entre_realizaciones(self):
        with tempfile.TemporaryDirectory() as tmp:
            esc, _, _ = _copiar_contrato_ci(Path(tmp))
            filas = _leer_csv(esc)
            clon = [dict(r, realization_id="MedioClon") for r in filas if r["realization_id"] == "Medio"]
            filas.extend(clon)
            with esc.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
            with self.assertRaises(ErrorValidacionP0):
                cargar_escenarios(esc)

    def test_rechaza_unidades_incompatibles(self):
        with tempfile.TemporaryDirectory() as tmp:
            esc, tray, _ = _copiar_contrato_ci(Path(tmp))
            e = cargar_escenarios(esc)
            filas = _leer_csv(tray)
            for r in filas:
                if r["realization_id"] == "Medio" and r["action_id"] == "A1" and r["variable_id"] == "stock_leche":
                    r["unit"] = "mL"
                    break
            with tray.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
            with self.assertRaises(ErrorValidacionP0):
                validar_y_resumir_trayectorias(tray, e)

    def test_rechaza_stock_fisico_negativo(self):
        with tempfile.TemporaryDirectory() as tmp:
            esc, tray, _ = _copiar_contrato_ci(Path(tmp))
            e = cargar_escenarios(esc)
            filas = _leer_csv(tray)
            for r in filas:
                if r["realization_id"] == "Medio" and r["action_id"] == "A1" and r["t"] == "28.0" and r["variable_id"] == "stock_cafe":
                    r["value"] = "-0.05"
                    break
            with tray.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
            with self.assertRaises(ErrorValidacionP0):
                validar_y_resumir_trayectorias(tray, e)

    def test_rechaza_balance_fisico_imposible(self):
        with tempfile.TemporaryDirectory() as tmp:
            esc, tray, _ = _copiar_contrato_ci(Path(tmp))
            e = cargar_escenarios(esc)
            filas = _leer_csv(tray)
            for r in filas:
                if r["realization_id"] == "Medio" and r["action_id"] == "A1" and r["t"] == "28.0" and r["variable_id"] == "compras_pan":
                    r["value"] = str(float(r["value"]) + 5.0)
                    break
            with tray.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
            with self.assertRaises(ErrorValidacionP0):
                validar_y_resumir_trayectorias(tray, e)

    def test_rechaza_fallo_de_control_nulo(self):
        with tempfile.TemporaryDirectory() as tmp:
            esc, tray, _ = _copiar_contrato_ci(Path(tmp))
            e = cargar_escenarios(esc)
            filas = _leer_csv(tray)
            for r in filas:
                if r["realization_id"] == "Nulo" and r["action_id"] == "A1" and r["t"] == "28.0" and r["variable_id"] == "ingreso":
                    r["value"] = str(float(r["value"]) + 1.0)
                    break
            with tray.open("w", encoding="utf-8", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=list(filas[0].keys()))
                w.writeheader()
                w.writerows(filas)
            with self.assertRaises(ErrorValidacionP0):
                validar_y_resumir_trayectorias(tray, e)

    def test_rechaza_costo_turno_en_economia(self):
        with tempfile.TemporaryDirectory() as tmp:
            _, _, eco = _copiar_contrato_ci(Path(tmp))
            data = json.loads(eco.read_text(encoding="utf-8"))
            data["costo_turno"] = 250.0
            eco.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(ErrorValidacionP0):
                cargar_economia(eco)


class TestIdentidadContableAManoYDecidir(unittest.TestCase):
    """Casos calculables a mano de Buffalo_03 v0.3 §5.1 y §6 + importación directa de `decidir.py`."""

    def test_importa_directamente_decidir_sin_duplicar_logica(self):
        for nombre in FUNCIONES_REUTILIZADAS_V1_2:
            self.assertIs(getattr(mod_economia, nombre), getattr(decidir, nombre))

    def test_caso_a_mano_80_a_56_con_costo_32_y_sin_margen_porcentual_erroneo(self):
        """Ejemplo exacto de Buffalo_03 §5.1: precio 80->56 con costo físico 32 da contribución 24, no 33.6."""
        eco = _economia_hipotetica_completa()
        # 1 americano usa 0.1 kg de café ($20) y 1 pan cuesta $12 -> costo físico total = $32
        eco["B"]["A1"]["valor"] = 0.0
        s0 = {"stock_pan": 0.0, "stock_cafe": 0.0, "stock_leche": 0.0, "stock_avena": 0.0}
        sT_a0 = {
            "ingreso": 80.0,
            "compras_pan": 1.0, "consumo_pan": 1.0, "merma_pan": 0.0, "stock_pan": 0.0,
            "compras_cafe": 0.1, "consumo_cafe": 0.1, "merma_cafe": 0.0, "stock_cafe": 0.0,
            "compras_leche": 0.0, "stock_leche": 0.0, "compras_avena": 0.0, "stock_avena": 0.0,
        }
        sT_a1 = dict(sT_a0, ingreso=56.0)

        j_normal = calcular_J_flujos_fisicos(s0, sT_a0, eco, "A0", ventas_desagregadas={"americano": 1.0, "pan": 1.0})
        j_paquete = calcular_J_flujos_fisicos(s0, sT_a1, eco, "A1", ventas_desagregadas={"paquete": 1.0})

        self.assertAlmostEqual(j_normal["J"], 48.0, places=9)
        self.assertAlmostEqual(j_paquete["J"], 24.0, places=9)
        self.assertAlmostEqual(j_paquete["J"] - j_normal["J"], -24.0, places=9)
        self.assertNotAlmostEqual(j_paquete["J"], 0.60 * 56.0, places=2)  # 33.6 sería erróneo

    def test_caso_a_mano_migracion_americano_solo_50_a_56(self):
        """Ejemplo de §5.1: comprador de americano ($50) migra a paquete ($56) -> ΔR=+6, ΔJ=6-c_pan."""
        eco = _economia_hipotetica_completa()
        eco["B"]["A1"]["valor"] = 0.0
        s0 = {"stock_pan": 0.0, "stock_cafe": 0.0, "stock_leche": 0.0, "stock_avena": 0.0}
        sT_a0 = {
            "ingreso": 50.0,
            "compras_pan": 0.0, "stock_pan": 0.0,
            "compras_cafe": 0.1, "stock_cafe": 0.0,
            "compras_leche": 0.0, "stock_leche": 0.0, "compras_avena": 0.0, "stock_avena": 0.0,
        }
        sT_a1 = dict(sT_a0, ingreso=56.0, compras_pan=1.0)
        j0 = calcular_J_flujos_fisicos(s0, sT_a0, eco, "A0", ventas_desagregadas={"americano": 1.0})
        j1 = calcular_J_flujos_fisicos(s0, sT_a1, eco, "A1", ventas_desagregadas={"paquete": 1.0})
        # c_pan = 12 -> ΔJ = +6 - 12 = -6 MXN
        self.assertAlmostEqual(j1["J"] - j0["J"], 6.0 - 12.0, places=9)

    def test_compras_merma_y_stock_remanente_sin_doble_conteo_y_devengo_pedido(self):
        """Verifica `compras - (I_T - I_0) == consumo + merma` (sin restar merma 2 veces) y devengo `pedido`."""
        eco_rec = _economia_hipotetica_completa(devengo="recepcion")
        eco_rec["B"]["A1"]["valor"] = 0.0
        # Balance físico exacto: I_0=10, compras=50, consumo=35, merma=12 -> I_T=13 (costo neto = 47 * 12 = 564)
        s0 = {"stock_pan": 10.0, "stock_cafe": 0.0, "stock_leche": 0.0, "stock_avena": 0.0, "camino1_cafe": 2.0, "camino2_cafe": 0.0}
        sT = {
            "ingreso": 1050.0,
            "compras_pan": 50.0, "consumo_pan": 35.0, "merma_pan": 12.0, "stock_pan": 13.0,
            "compras_cafe": 3.0, "consumo_cafe": 2.0, "merma_cafe": 0.0, "stock_cafe": 1.0, "camino1_cafe": 4.0, "camino2_cafe": 1.0,
            "compras_leche": 0.0, "stock_leche": 0.0, "compras_avena": 0.0, "stock_avena": 0.0,
        }
        res_rec = calcular_J_flujos_fisicos(s0, sT, eco_rec, "A1")
        # Recepción: pan neto = (50 - (13 - 10)) * 12 = 47 * 12 = 564; cafe neto = (3 - (1 - 0)) * 200 = 400 -> J = 1050 - 964 = 86
        self.assertAlmostEqual(res_rec["detalle_insumos"]["pan"]["costo_neto_usado_y_merma"], 47.0 * 12.0, places=9)
        self.assertAlmostEqual(res_rec["J"], 1050.0 - 564.0 - 400.0, places=9)

        # Devengo por pedido: el incremento de café en tránsito (+3 kg = +600 MXN) se acredita en V_rem
        eco_ped = _economia_hipotetica_completa(devengo="pedido")
        eco_ped["B"]["A1"]["valor"] = 0.0
        res_ped = calcular_J_flujos_fisicos(s0, sT, eco_ped, "A1")
        self.assertAlmostEqual(res_ped["J"] - res_rec["J"], 3.0 * 200.0, places=9)

    def test_bloqueo_economico_impide_calcular_J_y_no_imputa_cero(self):
        eco_real = cargar_economia(DATOS_HITO2_DIR / "contrato_ci" / "economia.json")
        chk = verificar_bloqueo_economico(eco_real)
        self.assertTrue(chk["bloqueado"])
        self.assertEqual(chk["estatus_global"], "BLOQUEADO_FALTAN_DATOS")
        self.assertFalse(chk["es_recomendacion_real"])
        self.assertIn("costo_unitario.pan", chk["faltantes_criticos"])
        self.assertIn("B.A1", chk["faltantes_criticos"])
        with self.assertRaises(ErrorValidacionP0):
            calcular_J_flujos_fisicos({"stock_pan": 0.0}, {"ingreso": 100.0}, eco_real, "A1")

    def test_decidir_respeta_permitidas_reversion_una_vez_y_region_sin_admisible(self):
        # Caso 1: A1+pan gana en negocio, pero API no permite A1 ni A1+pan -> delta elige A0
        J_map = {"A0": 10000.0, "A1": 11000.0, "A1+pan": 12000.0}
        dec_neg = evaluar_tripleta_puntual_con_decidir(J_map, permitidas=(True, True, True), l_max=1000.0, eps_cierre=250.0)
        dec_api = evaluar_tripleta_puntual_con_decidir(J_map, permitidas=(True, False, False), l_max=1000.0, eps_cierre=250.0)
        self.assertEqual(dec_neg["accion_elegida"], "A1+pan")
        self.assertEqual(dec_api["accion_elegida"], "A0")
        self.assertTrue(dec_api["sin_alternativa_admisible_que_supere_base"])

        # Caso 2: reversión aplicada una sola vez cuando actual=1 (A1 ya puesta, retirar a A0 paga costo_reversion)
        J_perd = {"A0": 10000.0, "A1": 9700.0, "A1+pan": 9600.0}
        # Si costo_reversion=500, retirarse a A0 deja 9500 mientras mantener A1 deja 9700 (+200 frente a A0 neto)
        dec_rev = evaluar_tripleta_puntual_con_decidir(
            J_perd, permitidas=(True, True, True), l_max=1000.0, eps_cierre=250.0, actual=1, costo_reversion=500.0
        )
        self.assertAlmostEqual(dec_rev["G"]["A1"], 200.0, places=9)
        self.assertEqual(dec_rev["accion_elegida"], "A1")


class TestIntegracionCIRealCampana(unittest.TestCase):
    """Pruebas sobre el snapshot congelado real de CI 53289103243 (`campana-contrato`)."""

    @classmethod
    def setUpClass(cls):
        cls.rep = evaluar_p0(DATOS_HITO2_DIR / "contrato_ci")
        cls.por_rid = {t["realization_id"]: t for t in cls.rep["tripletas"]}
        cls.resumen_ci = json.loads((DATOS_HITO2_DIR / "revision_neon_resumen.json").read_text(encoding="utf-8"))

    def test_validacion_fisica_y_control_nulo_pasan_sobre_artefacto_ci(self):
        v = self.rep["validacion_fisica_y_esquema"]
        self.assertGreaterEqual(v["min_stock_global"], -1e-6)
        self.assertLessEqual(v["max_error_balance_reportado"], 1e-5)
        self.assertLessEqual(v["max_error_balance_recalculado"], 1e-5)
        self.assertEqual(v["controles_nulos_verificados"], ["Nulo"])
        self.assertLessEqual(v["max_diff_control_nulo"], 1e-9)
        self.assertIn("grupos_sin_pago", v["variables_no_disponibles"])
        self.assertIn("espera", v["variables_no_disponibles"])

    def test_bloqueo_economico_y_no_probabilidades_en_rangos_ema(self):
        self.assertTrue(self.rep["bloqueo_economico"]["bloqueado"])
        self.assertIsNone(self.rep["dominancia_condicional"])
        self.assertFalse(self.rep["rangos_diseno_ema"]["es_probabilidad"])
        self.assertEqual(self.rep["rangos_diseno_ema"]["n_realizaciones_no_nulas"], 6)
        for t in self.rep["tripletas"]:
            self.assertIsNone(t["evaluacion_economica_puntual"])

    def test_reconcilia_identidades_condicionales_con_revision_neon_resumen(self):
        # 1. MedioA1: ΔJ = 10,341.40 - 2.45031 c_cafe - 9.43018 c_leche - 0.82539 c_avena - B - O
        medio = self.por_rid["Medio"]
        id_m = medio["identidad_condicional_A1_vs_A0"]
        self.assertAlmostEqual(id_m["delta_ingreso"], 10341.40, places=1)
        self.assertAlmostEqual(id_m["coeficientes_costo_unitario"]["pan"], 0.0, places=5)
        self.assertAlmostEqual(id_m["coeficientes_costo_unitario"]["cafe"], 2.45031, places=4)
        self.assertAlmostEqual(id_m["coeficientes_costo_unitario"]["leche"], 9.43018, places=4)
        self.assertAlmostEqual(id_m["coeficientes_costo_unitario"]["avena"], 0.82539, places=4)
        # Equilibrio parcial palanca pan en Medio: 11.984 MXN/pieza
        self.assertAlmostEqual(medio["equilibrio_parcial_palanca_pan"]["c_pan_equilibrio_mxn"], 11.984, places=2)
        # Falta de café explica ~93.4 % de los faltantes incrementales de bebida
        self.assertAlmostEqual(medio["operativo_A1_vs_A0"]["delta_faltantes_bebidas"]["cafe"], 142.4917, places=2)

        # 2. MedioVida2A1: el stock útil final de pan cae en -13.75 -> coef_pan = +13.75
        mv2 = self.por_rid["MedioVida2"]["identidad_condicional_A1_vs_A0"]
        self.assertAlmostEqual(mv2["coeficientes_costo_unitario"]["pan"], 13.75, places=4)

        # 3. MedioSinRespaldo: retirar respaldo optimista reduce ΔR de A1 y aumenta el margen de A1+pan vs A1
        msr = self.por_rid["MedioSinRespaldo"]
        self.assertAlmostEqual(msr["operativo_A1_vs_A0"]["delta_ingreso"], 10087.15, places=1)
        self.assertAlmostEqual(msr["identidad_condicional_A1pan_vs_A1"]["delta_ingreso"], 1439.41, places=1)
        self.assertGreater(
            msr["equilibrio_parcial_palanca_pan"]["c_pan_equilibrio_mxn"],
            medio["equilibrio_parcial_palanca_pan"]["c_pan_equilibrio_mxn"],
        )

    def test_evaluacion_con_costos_hipoteticos_se_etiqueta_y_no_emite_recomendacion_real(self):
        eco_hip = _economia_hipotetica_completa()
        eco_hip["B"]["A1"]["valor"] = 10000.0
        eco_hip["B"]["A1+pan"]["valor"] = 10000.0
        rep_hip = evaluar_p0(DATOS_HITO2_DIR / "contrato_ci", economia_override=eco_hip)
        self.assertFalse(rep_hip["bloqueo_economico"]["bloqueado"])
        self.assertEqual(rep_hip["bloqueo_economico"]["estatus_global"], "HIPOTETICO_NO_RECOMENDACION")
        self.assertFalse(rep_hip["bloqueo_economico"]["es_recomendacion_real"])
        self.assertIsNotNone(rep_hip["dominancia_condicional"])
        self.assertFalse(rep_hip["dominancia_condicional"]["es_recomendacion_real"])
        # Bajo B=10,000, en 'Bajo' (0 incremento) ninguna alternativa supera a A0
        self.assertIn("Bajo", rep_hip["dominancia_condicional"]["realizaciones_sin_alternativa_admisible_mejor_que_A0_negocio"])
        # En API (permitidas=(True,False,False)), todas eligen A0
        for t in rep_hip["tripletas"]:
            self.assertEqual(t["evaluacion_economica_puntual"]["evaluacion_decidir_api"]["accion_elegida"], "A0")

    def test_experimento_dueno_sintetico_seis_realizaciones_y_contraste_argmax_J(self):
        """Reproduce y verifica exactamente docs/EXPERIMENTO_DUENO_SINTETICO_CAMPANA.md (sin probabilidades)."""
        eco = _economia_hipotetica_completa(devengo="recepcion")
        eco["B"]["A1"]["valor"] = 10000.0
        eco["B"]["A1+pan"]["valor"] = 10000.0
        rep = evaluar_p0(DATOS_HITO2_DIR / "contrato_ci", economia_override=eco)

        esperado = {
            "Bajo":             (-10745.62, -11961.34, "A0", "A0", "A0"),
            "Medio":            (-447.38,   -449.04,   "A0", "A0", "A0"),
            "Alto":             (+8678.90,  +8572.02,  "A1", "A1", "A0"),
            "MedioVida2":       (+43.42,    +29.75,    "A1", "A0", "A0"),
            "MedioCarga":       (-1156.47,  -1168.40,  "A0", "A0", "A0"),
            "MedioSinRespaldo": (-690.95,   -509.51,   "A0", "A0", "A0"),
        }

        por_rid = {t["realization_id"]: t for t in rep["tripletas"] if not t["es_control_nulo"]}
        self.assertEqual(set(por_rid.keys()), set(esperado.keys()))

        for rid, (dj_a1, dj_ap, argmax_esp, neg_esp, api_esp) in esperado.items():
            ev = por_rid[rid]["evaluacion_economica_puntual"]
            J = ev["J"]
            dn = ev["evaluacion_decidir_negocio"]
            da = ev["evaluacion_decidir_api"]

            self.assertAlmostEqual(ev["delta_J_vs_A0"]["A1"], dj_a1, places=2)
            self.assertAlmostEqual(ev["delta_J_vs_A0"]["A1+pan"], dj_ap, places=2)

            argmax_j = max(("A0", "A1", "A1+pan"), key=lambda a: J[a])
            self.assertEqual(argmax_j, argmax_esp)
            self.assertEqual(dn["accion_elegida"], neg_esp)
            self.assertEqual(da["accion_elegida"], api_esp)

            # Propiedad matemática exacta bajo W = [1.0]: G(a) = ΔJ(a) y D(a) = max(0, -ΔJ(a))
            for a in ("A0", "A1", "A1+pan"):
                dj = ev["delta_J_vs_A0"][a]
                self.assertAlmostEqual(dn["G"][a], dj, places=9)
                self.assertAlmostEqual(dn["D"][a], max(0.0, -dj), places=9)
                if dj > 0:
                    self.assertEqual(dn["D"][a], 0.0)


if __name__ == "__main__":
    unittest.main()
