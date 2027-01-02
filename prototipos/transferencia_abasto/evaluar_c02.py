"""Script ejecutable de la PoC: evalúa el contrato v1.2 sobre C-02 separando evidencia real y pruebas hipotéticas."""

from __future__ import annotations

import json

import numpy as np

from prototipos.transferencia_abasto.abasto_c02 import (
    DATOS_ECONOMICOS_FALTANTES,
    FUNCIONES_ACOPLADAS_CONTRATACION,
    FUNCIONES_REUTILIZADAS_SIN_CAMBIOS,
    analizar_sensibilidad_posteriores,
    auditar_admisibilidad_api,
    auditar_independencia_canales_c02,
    caracterizar_sin_modelo_inventario,
    cargar_datos_c02,
    describir_experimento_futuro_p3,
    inferir_contraste_enero_2025,
    inferir_rivales_historia_2024,
    prueba_hipotetica_limite_riesgo_delta,
    prueba_hipotetica_venta_vs_ganancia,
    prueba_hipotetica_voi_crn,
    verificar_contrato_economico,
)


def ejecutar_reporte() -> dict:
    datos = cargar_datos_c02()

    # =========================================================================
    # BLOQUE A — EVIDENCIA REAL DE SDSC / C-02 (SIN VALORES INVENTADOS)
    # =========================================================================
    chequeo_eco_real = verificar_contrato_economico(datos)
    admisibilidad_real = auditar_admisibilidad_api(datos)
    inf_hist_real = inferir_rivales_historia_2024(datos)
    inf_enero_real = inferir_contraste_enero_2025(datos)
    exp_futuro_p3 = describir_experimento_futuro_p3(datos)
    caract_sin_modelo = caracterizar_sin_modelo_inventario(datos)
    indep_canales = auditar_independencia_canales_c02(datos)
    sensibilidad_post = analizar_sensibilidad_posteriores(datos)

    # =========================================================================
    # BLOQUE B — PRUEBAS MATEMÁTICAS CONTROLADAS CON VALORES HIPOTÉTICOS
    # (NO SON RECOMENDACIONES REALES DE C-02)
    # =========================================================================
    prueba_venta_gan = prueba_hipotetica_venta_vs_ganancia(
        datos,
        margen_sin_leche=0.30,
        costo_leche_mxn_L=32.0,
        costo_avena_mxn_L=42.0,
        actual="todo_40",
        horizonte_dias=90,
        l_max=10_000.0,
        eps_cierre=1_500.0,
    )

    # Dos regímenes hipotéticos de costo/margen donde `todo_40` gana mucho en uno y pierde en otro
    regimenes_riesgo = [
        {"margen_sin_leche": 0.45, "costo_leche_mxn_L": 22.0, "costo_avena_mxn_L": 42.0},
        {"margen_sin_leche": 0.15, "costo_leche_mxn_L": 38.0, "costo_avena_mxn_L": 42.0},
    ]
    prueba_riesgo = prueba_hipotetica_limite_riesgo_delta(
        datos,
        regimenes_economicos_hipoteticos=regimenes_riesgo,
        pesos_hipoteticos=[0.55, 0.45],
        acciones_alias=("todo_30", "todo_40"),
        horizonte_dias=90,
        l_max=1_200.0,
        eps_cierre=500.0,
    )

    J_voi = np.asarray(prueba_riesgo["J"], dtype=float)
    W_voi = np.asarray([0.55, 0.45], dtype=float)
    perm_voi = np.array([True, True], dtype=bool)
    prueba_voi_informativa = prueba_hipotetica_voi_crn(
        J_voi,
        W_voi,
        perm_voi,
        canales_hipoteticos=[(np.array([22.0, 38.0]), 1.0)],
        l_max=1_200.0,
        eps_cierre=500.0,
        costo_investigacion=200.0,
        S=512,
        semilla=42,
    )
    prueba_voi_ruido = prueba_hipotetica_voi_crn(
        J_voi,
        W_voi,
        perm_voi,
        canales_hipoteticos=[(np.array([0.0, 0.0]), 10.0)],
        l_max=1_200.0,
        eps_cierre=500.0,
        costo_investigacion=200.0,
        S=512,
        semilla=42,
    )

    return {
        "origen_c02": datos["origen"],
        "auditoria_reutilizacion": {
            "reutilizadas_sin_cambios": list(FUNCIONES_REUTILIZADAS_SIN_CAMBIOS),
            "acopladas_contratacion": FUNCIONES_ACOPLADAS_CONTRATACION,
            "datos_economicos_faltantes_en_c02": list(DATOS_ECONOMICOS_FALTANTES),
        },
        "clasificacion_tres_niveles": {
            "reutilizacion_matematica_demostrada": [
                "Importación directa sin cambios de 8 primitivas puras de `decidir.py`.",
                "Admisibilidad operativa `permitidas` verificada sobre las 390 políticas de C-02 y `estado_final.json`.",
                "Bloqueo económico real al faltar costos unitarios y margen en C-02.",
                "Preservación intacta de `prototipos/contratacion/` y sus 101 pruebas.",
            ],
            "transferencia_estadistica_pendiente": [
                "Modelar dependencia/covarianza entre canales derivados de las mismas tablas (`pos`, `inventario`) para evitar doble conteo en log-verosimilitud.",
                "Caracterizar ruido observacional empírico y recalibrar `sin_modelo` para el dominio de inventarios.",
                "Aportar trayectorias acopladas por mundo/política y costos reales para evaluar VOI real (p. ej. `prediccion_3.json`).",
                "Encadenar estado inicial/final en `Abasto.mo` para verificar continuidad dinámica entre intervenciones.",
            ],
            "propiedades_verificadas_solo_con_valores_hipoteticos": [
                "Distinción venta bruta vs. ganancia neta sin doble conteo de merma (`delta` con costos hipotéticos).",
                "Bloqueo de acción con ganancia esperada positiva cuando `D(a; W) > L_max` (`delta` en regímenes hipotéticos).",
                "VOI por CRN estrictamente positivo en señal discriminante y nulo en ruido puro.",
            ],
        },
        "bloque_A_evidencia_real_sdsc_c02": {
            "contrato_economico": chequeo_eco_real,
            "admisibilidad_api": admisibilidad_real,
            "inferencia_rivales_historia_2024": inf_hist_real,
            "inferencia_contraste_enero_2025": inf_enero_real,
            "auditoria_independencia_canales": indep_canales,
            "sensibilidad_posteriores": sensibilidad_post,
            "experimento_futuro_prediccion_3": exp_futuro_p3,
            "caracterizacion_sin_modelo": caract_sin_modelo,
        },
        "bloque_B_pruebas_matematicas_hipoteticas": {
            "nota": "Valores económicos y pesos hipotéticos usados exclusivamente para comprobar propiedades matemáticas; no constituyen una recomendación real para C-02.",
            "venta_vs_ganancia_y_permitidas": prueba_venta_gan,
            "limite_riesgo_delta": prueba_riesgo,
            "voi_crn_senal_discriminante": prueba_voi_informativa,
            "voi_crn_ruido_puro": prueba_voi_ruido,
        },
    }


def main() -> None:
    rep = ejecutar_reporte()
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
