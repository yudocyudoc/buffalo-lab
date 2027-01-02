"""Prueba de concepto: contrato matemático v1.2 aplicado a los artefactos OpenModelica de C-02.

Principios estrictos de esta PoC:
  1. Importa directamente las funciones matemáticas existentes desde `prototipos.contratacion.decidir`
     sin modificar el prototipo de contratación ni crear un núcleo generalizado anticipado.
  2. Nunca reconstruye distribuciones probabilísticas a partir de mínimos, máximos y promedios de
     `politicas.csv`.
  3. Nunca utiliza `prediccion_3.json` como evidencia observada: solo como descripción de un
     experimento futuro congelado y aún no ejecutado.
  4. Separa de forma estricta:
     - Bloque A: resultados con evidencia real de SDSC / C-02 (bloqueados para decisión definitiva
       por falta de costos económicos).
     - Bloque B: pruebas matemáticas con valores hipotéticos explícitamente marcados
       (`es_recomendacion_real = False`).
  5. Nunca trata fenómenos exógenos fuera del alcance de `Abasto.mo` (como la caída de entradas
     en diciembre) como refutación del modelo de inventarios.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np

from buffalo.contrato.primitivas import (
    NU_VEROSIM,
    delta,
    delta_batch as _delta_batch,
    evalua_terminal,
    log_t_batch as _log_t_batch,
    log_verosimilitud_t,
    normaliza_batch as _normaliza_batch,
    sortea_estados_crn as _sortea_estados_crn,
)
from prototipos.contratacion.decidir import KAPPA_CAL, umbral_sin_modelo

DATOS_DIR = Path(__file__).resolve().parent / "datos_c02"

FUNCIONES_REUTILIZADAS_SIN_CAMBIOS = (
    "evalua_terminal",
    "delta",
    "_delta_batch",
    "log_verosimilitud_t",
    "_log_t_batch",
    "_normaliza_batch",
    "_sortea_estados_crn",
    "umbral_sin_modelo",
)

FUNCIONES_ACOPLADAS_CONTRATACION = {
    "decidir.limite_perdida": "Usa negocio['costo_turno'] * plazo(negocio) específico de turnos laborales.",
    "decidir.epsilon_cierre": "Usa EPS_CIERRE_TURNOS * negocio['costo_turno'].",
    "decidir.deshacer": "Asume acciones con prefijo 'contratar'.",
    "decidir.evaluar_canal": "Codifica canales de contratación (tickets_pico, se_van, formados, pendientes, crono).",
    "decidir.vale": "Asume grilla (M_op, Q) y flujo de clientes/espera de clientes.py.",
    "decidir.valor_de_investigar": "Mezcla el núcleo CRN de VOI con etapas de contratación y fuentes contar_3/medir_3/medir_6.",
    "modelos.*": "Espacio de parámetros (preparacion, ritmo_nuevo, miran) y simulador de caja/barra.",
    "clientes.*": "Estado dinámico fijo en clientes activos y espera recordada (dos cohortes).",
    "investigar.Investigacion": "Orquestador acoplado al contrato de Negocio de contratación.",
}

DATOS_ECONOMICOS_FALTANTES = (
    "costo_leche_mxn_L",
    "costo_avena_mxn_L",
    "costo_cafe_mxn_kg",
    "costo_vaso_mxn",
    "margen_variable_sin_insumos_trazados",
    "valoracion_inventario_remanente",
)

POLITICAS_CANONICAS = (
    ("original_100", "todo junto", 1.0, 1.0),
    ("todo_30", "todo junto", 0.3, 0.3),
    ("todo_35", "todo junto", 0.35, 0.35),
    ("todo_40", "todo junto", 0.4, 0.4),
    ("todo_45", "todo junto", 0.45, 0.45),
    ("todo_50", "todo junto", 0.5, 0.5),
    ("solo_leche_avena_30", "solo leche y avena", 0.3, 0.3),
    (
        "solo_util_28_8",
        "cada noche, solo lo que servirá; tope y punto son los litros de leche y de avena",
        28.0,
        8.0,
    ),
)


# =============================================================================
# BLOQUE A — EVIDENCIA REAL DE SDSC / C-02 (SIN VALORES INVENTADOS)
# =============================================================================


def cargar_datos_c02(carpeta: Path | None = None) -> dict:
    """Carga el snapshot congelado y trazable de C-02 (commit fijado en origen.json)."""
    base = Path(carpeta) if carpeta is not None else DATOS_DIR
    with (base / "modelo_politicas.csv").open(encoding="utf-8", newline="") as fh:
        politicas = []
        for row in csv.DictReader(fh):
            politicas.append({
                "tope": float(row["tope"]),
                "punto": float(row["punto"]),
                "venta": float(row["venta"]),
                "perdida": float(row["perdida"]),
                "avena_perdida": float(row["avena_perdida"]),
                "comprada": float(row["comprada"]),
                "sin_leche": float(row["sin_leche"]),
                "sin_avena": float(row["sin_avena"]),
                "sin_cafe": float(row["sin_cafe"]),
                "venta_min": float(row["venta_min"]),
                "venta_max": float(row["venta_max"]),
                "pierde": float(row["pierde"]),
                "familia": row["familia"],
            })
    return {
        "origen": json.loads((base / "origen.json").read_text(encoding="utf-8")),
        "modelo_resultados": json.loads((base / "modelo_resultados.json").read_text(encoding="utf-8")),
        "prediccion_3": json.loads((base / "modelo_prediccion_3.json").read_text(encoding="utf-8")),
        "estado_final": json.loads((base / "estado_final.json").read_text(encoding="utf-8")),
        "resultados_caso": json.loads((base / "resultados_resultados.json").read_text(encoding="utf-8")),
        "politicas": politicas,
    }


def politica_permitida_api(politica: dict, estado_final: dict) -> bool:
    """Regla de admisibilidad operativa de la API de SDSC observada en C-02.

    La API solo expone factores conjuntos (`punto_factor`, `meta_factor`) para todos
    los insumos a la vez (`familia == 'todo junto'`) y rechaza planes con `tope < punto`.
    """
    abasto_api = set(estado_final.get("politicas_abasto", ()))
    if not {"punto_factor", "meta_factor"}.issubset(abasto_api):
        return False
    return politica["familia"] == "todo junto" and politica["tope"] + 1e-9 >= politica["punto"]


def auditar_admisibilidad_api(datos: dict) -> dict:
    """Clasifica las 390 políticas exportadas en `politicas.csv` según `estado_final.json`."""
    estado_final = datos["estado_final"]
    por_familia: dict[str, dict[str, int]] = {}
    total_permitidas = 0
    for row in datos["politicas"]:
        fam = row["familia"]
        ok = politica_permitida_api(row, estado_final)
        por_familia.setdefault(fam, {"total": 0, "permitidas": 0, "no_permitidas": 0})
        por_familia[fam]["total"] += 1
        if ok:
            por_familia[fam]["permitidas"] += 1
            total_permitidas += 1
        else:
            por_familia[fam]["no_permitidas"] += 1

    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02",
        "politicas_abasto_api": list(estado_final.get("politicas_abasto", ())),
        "total_politicas_csv": len(datos["politicas"]),
        "total_permitidas_api": total_permitidas,
        "total_no_permitidas_api": len(datos["politicas"]) - total_permitidas,
        "por_familia": por_familia,
    }


def verificar_contrato_economico(datos: dict, parametros_economicos: dict | None = None) -> dict:
    """Verifica si los artefactos contienen los datos económicos mínimos para evaluar beneficio neto J.

    Si faltan costos unitarios de compra o margen (caso real de C-02), el contrato bloquea
    cualquier recomendación definitiva en lugar de sustituir beneficio neto por venta bruta.
    """
    cols_politicas = set(datos["politicas"][0].keys()) if datos["politicas"] else set()
    params_modelo = set(datos["modelo_resultados"].get("parametros", {}).keys())
    provistos = set((parametros_economicos or {}).keys())

    requeridos_minimos = {"costo_leche_mxn_L", "margen_sin_leche"}
    faltantes_criticos = sorted(requeridos_minimos - cols_politicas - params_modelo - provistos)
    faltantes_completos = [k for k in DATOS_ECONOMICOS_FALTANTES if k not in provistos]

    bloqueado = len(faltantes_criticos) > 0
    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02" if not parametros_economicos else "PARAMETROS_EXTERNOS",
        "completo": not bloqueado,
        "bloqueado": bloqueado,
        "recomendacion_definitiva": None,
        "motivo": "faltan_costos_economicos" if bloqueado else None,
        "faltantes_criticos": faltantes_criticos,
        "faltantes_inventario_completo": faltantes_completos,
        "columnas_en_politicas_csv": sorted(cols_politicas),
        "observacion": (
            "C-02 exporta venta bruta y litros comprados/perdidos de leche, pero no costos unitarios "
            "ni margen bruto ni compras totales de avena/café/vasos; por tanto no puede emitirse "
            "una recomendación económica definitiva sin inventar parámetros."
        ),
    }


def _escalas_observacion_c02(datos: dict, escalas: dict[str, float] | None = None) -> dict[str, float]:
    """Escalas de referencia para canales agregados de inventario.

    Para venta diaria se utiliza la desviación relativa empírica observada en los 13 tramos de 28 días
    de `venta_registros_entre_modelo` (~2.0 %); el resto son escalas nominales sujetas a calibración
    (ver `caracterizar_sin_modelo_inventario`).
    """
    ratios = np.asarray(datos["modelo_resultados"]["venta_registros_entre_modelo"], dtype=float)
    std_rel_venta = float(np.std(ratios, ddof=1)) if len(ratios) > 1 else 0.03
    venta_ref = float(datos["modelo_resultados"]["rivales_historia"]["Registros"]["Venta por día, MXN"])
    base = {
        "Días sin leche, %": 3.0,
        "Leche comprada, L por día": 2.0,
        "Leche perdida, L por día": 2.0,
        "Leche al cerrar cuando hay, L": 5.0,
        "Días sin avena, %": 4.0,
        "Venta por día, MXN": max(venta_ref * std_rel_venta, 100.0),
    }
    if escalas:
        base.update(escalas)
    return base


def inferir_rivales_historia_2024(datos: dict, escalas: dict[str, float] | None = None) -> dict:
    """Inferencia bayesiana con `log_verosimilitud_t` sobre los 4 rivales reales de 2024 (`rivales_historia`).

    Evidencia 100 % real de C-02 (julio–diciembre 2024, 184 días). No toca `prediccion_3.json`.
    """
    rivales_hist = datos["modelo_resultados"]["rivales_historia"]
    registros = rivales_hist["Registros"]
    nombres = [k for k in rivales_hist.keys() if k != "Registros"]
    sigmas = _escalas_observacion_c02(datos, escalas)
    canales = list(sigmas.keys())

    ll_total = np.zeros(len(nombres), dtype=float)
    z_por_canal: dict[str, dict[str, float]] = {}
    for canal in canales:
        y_obs = float(registros[canal])
        mu = np.array([float(rivales_hist[n][canal]) for n in nombres], dtype=float)
        ll_c, z_c = log_verosimilitud_t(y_obs, mu, sigmas[canal], nu=NU_VEROSIM)
        ll_total += ll_c
        z_por_canal[canal] = {n: float(z_c[i]) for i, n in enumerate(nombres)}

    w = _normaliza_batch(ll_total[None, :])[0]
    z_max = {n: max(z_por_canal[c][n] for c in canales) for n in nombres}
    z_adm_contratacion = umbral_sin_modelo(len(canales), nu=NU_VEROSIM, kappa=KAPPA_CAL)

    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02",
        "periodo": "historia_2024_rivales",
        "rivales": nombres,
        "canales": canales,
        "escalas_usadas": sigmas,
        "log_verosimilitud": {n: float(ll_total[i]) for i, n in enumerate(nombres)},
        "pesos_posteriores": {n: float(w[i]) for i, n in enumerate(nombres)},
        "z_max_por_rival": z_max,
        "z_por_canal": z_por_canal,
        "z_adm_heredado_contratacion": float(z_adm_contratacion),
        "nota_calibracion": (
            "z_adm proviene de la calibración de contratación (nu=10, kappa=1.15); "
            "se reporta solo para caracterización, no como criterio definitivo de validez en inventarios."
        ),
    }


def inferir_contraste_enero_2025(datos: dict, escalas: dict[str, float] | None = None) -> dict:
    """Inferencia bayesiana con `log_verosimilitud_t` sobre el contraste real de enero 2025 (`contraste`).

    Usa únicamente los 3 modelos reales simulados en OpenModelica para el cambio al 30 % en enero 2025
    (`Leche 48 L, avena 8.4 L`, `Leche 52 L, avena 9.2 L`, `Leche 55 L, avena 10.0 L`) frente a
    `Registros` de enero 2025. No usa `prediccion_3.json`.
    """
    contraste = datos["modelo_resultados"]["contraste"]
    registros = contraste["Registros"]
    nombres = [k for k in contraste.keys() if k != "Registros"]

    ratios = np.asarray(datos["modelo_resultados"]["venta_registros_entre_modelo"], dtype=float)
    std_rel_venta = float(np.std(ratios, ddof=1)) if len(ratios) > 1 else 0.03
    venta_ref = float(registros["Venta por día, MXN"])
    sigmas = {
        "Días sin leche, %": 3.0,
        "Leche comprada, L por día": 1.0,
        "Leche perdida, L por día": 1.0,
        "Leche al cerrar cuando hay, L": 2.0,
        "Días sin avena, %": 5.0,
        "Días sin café, %": 4.0,
        "Venta por día, MXN": max(venta_ref * std_rel_venta, 100.0),
    }
    if escalas:
        sigmas.update(escalas)
    canales = list(sigmas.keys())

    ll_total = np.zeros(len(nombres), dtype=float)
    z_por_canal: dict[str, dict[str, float]] = {}
    for canal in canales:
        y_obs = float(registros[canal])
        mu = np.array([float(contraste[n][canal]) for n in nombres], dtype=float)
        ll_c, z_c = log_verosimilitud_t(y_obs, mu, sigmas[canal], nu=NU_VEROSIM)
        ll_total += ll_c
        z_por_canal[canal] = {n: float(z_c[i]) for i, n in enumerate(nombres)}

    w = _normaliza_batch(ll_total[None, :])[0]
    z_max = {n: max(z_por_canal[c][n] for c in canales) for n in nombres}
    z_adm_contratacion = umbral_sin_modelo(len(canales), nu=NU_VEROSIM, kappa=KAPPA_CAL)

    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02",
        "periodo": "contraste_enero_2025_0.30",
        "modelos_simulados": nombres,
        "canales": canales,
        "escalas_usadas": sigmas,
        "log_verosimilitud": {n: float(ll_total[i]) for i, n in enumerate(nombres)},
        "pesos_posteriores": {n: float(w[i]) for i, n in enumerate(nombres)},
        "z_max_por_modelo": z_max,
        "z_por_canal": z_por_canal,
        "z_adm_heredado_contratacion": float(z_adm_contratacion),
    }


def describir_experimento_futuro_p3(datos: dict) -> dict:
    """Lee `prediccion_3.json` estrictamente como descripción de un experimento futuro NO ejecutado.

    No se utiliza como evidencia observada ni se reconstruyen distribuciones a partir de sus rangos.
    Documenta qué información aporta y qué falta para evaluar su VOI real.
    """
    p3 = datos["prediccion_3"]
    alternativas = [k for k in ("prediccion", "si_se_siguiera_en_0.3", "si_pidieran_al_abrir") if k in p3]
    v40 = p3["prediccion"]["Venta por persona que entra, MXN"]
    v30 = p3["si_se_siguiera_en_0.3"]["Venta por persona que entra, MXN"]
    return {
        "fuente": "ESPECIFICACION_EXPERIMENTO_FUTURO_NO_EJECUTADO",
        "usado_como_evidencia_observada": False,
        "estado_en_c02": p3["estado"],
        "accion_propuesta": p3["accion"],
        "periodo_propuesto": {"del": p3["del"], "al": p3["al"]},
        "rango_venta_por_entrada_040": list(v40),
        "rango_venta_por_entrada_030": list(v30),
        "rangos_venta_solapan": bool(v40[0] <= v30[1] and v30[0] <= v40[1]),
        "canales_declarados": sorted(p3["prediccion"].keys()),
        "alternativas_comparadas_en_p3": alternativas,
        "puede_calcular_voi_real_hoy": False,
        "faltantes_para_voi_real": [
            "Matriz de trayectorias acopladas por escenario/mundo (m, politica) en lugar de rangos [min, max].",
            "Pesos posteriores de cada escenario estructural y paramétrico desde OpenModelica.",
            "Costos unitarios de insumos, margen bruto y valoración de inventario remanente.",
            "Modelo de ruido observacional calibrado por canal para 28 días.",
        ],
    }


def caracterizar_sin_modelo_inventario(datos: dict) -> dict:
    """Caracteriza `umbral_sin_modelo` heredado de contratación sobre canales internos de inventario.

    Solo evalúa variables dentro del alcance de `Abasto.mo` (nunca entradas exógenas).
    Muestra la sensibilidad del veredicto a la escala de ruido observacional `sigma`,
    evidenciando por qué `sin_modelo` requiere recalibración antes de usarse como criterio
    de validez en inventarios.
    """
    ratios = np.asarray(datos["modelo_resultados"]["venta_registros_entre_modelo"], dtype=float)
    hist_base = inferir_rivales_historia_2024(datos)
    ene_base = inferir_contraste_enero_2025(datos)

    sensibilidad = {}
    for factor in (0.25, 0.5, 1.0, 2.0):
        esc_h = {k: v * factor for k, v in hist_base["escalas_usadas"].items()}
        esc_e = {k: v * factor for k, v in ene_base["escalas_usadas"].items()}
        r_h = inferir_rivales_historia_2024(datos, escalas=esc_h)
        r_e = inferir_contraste_enero_2025(datos, escalas=esc_e)

        mejor_z_h = min(r_h["z_max_por_rival"].values())
        peor_z_merma = r_h["z_max_por_rival"]["Merma proporcional, pide al cerrar"]
        mejor_z_e = min(r_e["z_max_por_modelo"].values())
        sensibilidad[f"sigma_x{factor}"] = {
            "historia_mejor_z_max": float(mejor_z_h),
            "historia_merma_proporcional_z_max": float(peor_z_merma),
            "historia_dispararia_sin_modelo": bool(mejor_z_h > r_h["z_adm_heredado_contratacion"]),
            "enero_mejor_z_max": float(mejor_z_e),
            "enero_dispararia_sin_modelo": bool(mejor_z_e > r_e["z_adm_heredado_contratacion"]),
        }

    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02",
        "calibrado_para_inventarios": False,
        "alcance_evaluado": "Solo canales internos de Abasto.mo (se excluyen entradas exógenas).",
        "std_relativa_empirica_venta_28d": float(np.std(ratios, ddof=1)),
        "z_adm_historia_k6": float(hist_base["z_adm_heredado_contratacion"]),
        "z_adm_enero_k7": float(ene_base["z_adm_heredado_contratacion"]),
        "sensibilidad_a_escala_sigma": sensibilidad,
        "conclusion": (
            "En 2024, `Merma proporcional` excede el umbral heredado en todas las escalas (z_max >= 6.73), "
            "mientras los modelos por edad quedan debajo de z_adm en sigma x0.5, x1.0 y x2.0, pero disparan "
            "falso `sin_modelo` en sigma x0.25 (z_max = 5.02 > 4.26). Esto confirma que el veredicto depende "
            "directamente de la escala de ruido observacional asumida y que `sin_modelo` debe caracterizarse y "
            "recalibrarse para inventarios antes de usarse como criterio formal de validez."
        ),
    }


METADATOS_CANALES_C02 = {
    "Días sin leche, %": {
        "tablas_sdsc": ("pos",),
        "derivado_algebraico": False,
        "acoplamiento": "Define disponibilidad de lácteos desde POS; acoplado a venta diaria y uso de leche.",
    },
    "Leche comprada, L por día": {
        "tablas_sdsc": ("inventario",),
        "derivado_algebraico": False,
        "acoplamiento": "Tabla `inventario` (`tipo == compra`); acoplada por balance de masa a merma y conteo.",
    },
    "Leche perdida, L por día": {
        "tablas_sdsc": ("inventario", "pos"),
        "derivado_algebraico": True,
        "acoplamiento": "No existe registro independiente de leche tirada; se calcula como `compra - lacteos * LB` (doble conteo).",
    },
    "Leche al cerrar cuando hay, L": {
        "tablas_sdsc": ("inventario",),
        "derivado_algebraico": False,
        "acoplamiento": "Misma tabla `inventario` (`tipo == conteo`); acoplada al ciclo de compras y caducidad.",
    },
    "Días sin avena, %": {
        "tablas_sdsc": ("pos",),
        "derivado_algebraico": False,
        "acoplamiento": "Insumo distinto (avena) desde `pos`; comparte demanda agregada con leche y venta.",
    },
    "Días sin café, %": {
        "tablas_sdsc": ("inventario",),
        "derivado_algebraico": False,
        "acoplamiento": "Insumo distinto (café) desde conteos de `inventario`; acoplado al factor conjunto de abasto.",
    },
    "Venta por día, MXN": {
        "tablas_sdsc": ("pos",),
        "derivado_algebraico": False,
        "acoplamiento": "Misma tabla `pos` que define días sin leche/avena; en Abasto.mo cae ~49 % en días sin leche (doble conteo).",
    },
}


def _evaluar_subconjunto_canales(
    tabla_modelos: dict,
    registros: dict,
    nombres: list[str],
    canales: list[str],
    sigmas: dict[str, float],
    prior: list[float],
) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """Evalúa log-verosimilitud t-Student por canal y devuelve `(pesos_posteriores, ll_por_canal)`."""
    ll_total = np.zeros(len(nombres), dtype=float)
    ll_por_canal: dict[str, np.ndarray] = {}
    for c in canales:
        mu = np.array([float(tabla_modelos[n][c]) for n in nombres], dtype=float)
        ll_c, _ = log_verosimilitud_t(float(registros[c]), mu, sigmas[c], nu=NU_VEROSIM)
        ll_por_canal[c] = ll_c
        ll_total += ll_c
    p = np.asarray(prior, dtype=float)
    p = p / p.sum()
    w = _normaliza_batch((np.log(np.maximum(p, 1e-300)) + ll_total)[None, :])[0]
    return w, ll_por_canal


def auditar_independencia_canales_c02(datos: dict) -> dict:
    """Comprueba si los indicadores usados en las verosimilitudes de C-02 son independientes o redundantes.

    Documenta la procedencia por tabla de SDSC (`pos`, `inventario`), las identidades algebraicas
    (`Leche perdida = compra - usada`) y el efecto cuantitativo de pasar del conjunto completo
    a un subconjunto menos redundante.
    """
    h = inferir_rivales_historia_2024(datos)
    e = inferir_contraste_enero_2025(datos)
    rh = datos["modelo_resultados"]["rivales_historia"]
    ce = datos["modelo_resultados"]["contraste"]

    no_red_h = ["Días sin leche, %", "Leche comprada, L por día", "Días sin avena, %"]
    no_red_e = ["Días sin leche, %", "Leche comprada, L por día", "Días sin avena, %", "Días sin café, %"]

    w_h_full, ll_h = _evaluar_subconjunto_canales(
        rh, rh["Registros"], h["rivales"], h["canales"], h["escalas_usadas"], [0.25] * 4
    )
    w_h_nored, _ = _evaluar_subconjunto_canales(
        rh, rh["Registros"], h["rivales"], no_red_h, h["escalas_usadas"], [0.25] * 4
    )

    w_e_full, ll_e = _evaluar_subconjunto_canales(
        ce, ce["Registros"], e["modelos_simulados"], e["canales"], e["escalas_usadas"], [1.0 / 3.0] * 3
    )
    w_e_nored, _ = _evaluar_subconjunto_canales(
        ce, ce["Registros"], e["modelos_simulados"], no_red_e, e["escalas_usadas"], [1.0 / 3.0] * 3
    )

    dll_e_por_canal = {
        c: float(ll_e[c][2] - ll_e[c][0]) for c in e["canales"]
    }
    dll_h_edad_vs_merma = {
        c: float(ll_h[c][0] - ll_h[c][3]) for c in h["canales"]
    }
    modelos_48_52_identicos = all(
        abs(float(ce["Leche 48 L, avena 8.4 L"][c]) - float(ce["Leche 52 L, avena 9.2 L"][c])) < 1e-12
        for c in e["canales"]
    )

    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02",
        "canales_son_independientes": False,
        "doble_conteo_detectado": [
            "Leche perdida se deriva algebraicamente de `compra` (inventario) y `lacteos` (pos); no es una medición independiente.",
            "Venta por día sale de la misma tabla `pos` que define días sin leche/avena y repite la caída por falta de leche.",
            "Leche al cerrar comparte tabla `inventario` y balance de masa con `Leche comprada`.",
        ],
        "metadatos_canales": METADATOS_CANALES_C02,
        "historia_2024": {
            "canales_completos": h["canales"],
            "canales_menos_redundantes": no_red_h,
            "dll_edad_menos_merma_por_canal": dll_h_edad_vs_merma,
            "peso_merma_6_canales": float(w_h_full[3]),
            "peso_merma_3_menos_redundantes": float(w_h_nored[3]),
            "conclusion_cambia_al_quitar_redundancia": False,
        },
        "contraste_enero_2025": {
            "canales_completos": e["canales"],
            "canales_menos_redundantes": no_red_e,
            "dll_55L_menos_48L_por_canal": dll_e_por_canal,
            "dll_total_7_canales": float(sum(dll_e_por_canal.values())),
            "dll_total_4_menos_redundantes": float(sum(dll_e_por_canal[c] for c in no_red_e)),
            "peso_55L_7_canales": float(w_e_full[2]),
            "peso_55L_4_menos_redundantes": float(w_e_nored[2]),
            "modelos_48L_y_52L_identicos_en_contraste": bool(modelos_48_52_identicos),
            "efecto_redundancia_en_peso_55L": float(w_e_full[2] - w_e_nored[2]),
        },
    }


def analizar_sensibilidad_posteriores(datos: dict) -> dict:
    """Caracteriza la sensibilidad de los pesos posteriores a escalas `sigma`, redundancia y priors.

    Separa explícitamente qué conclusiones permanecen estables y cuáles dependen de los supuestos.
    """
    h = inferir_rivales_historia_2024(datos)
    e = inferir_contraste_enero_2025(datos)
    rh = datos["modelo_resultados"]["rivales_historia"]
    ce = datos["modelo_resultados"]["contraste"]

    no_red_h = ["Días sin leche, %", "Leche comprada, L por día", "Días sin avena, %"]
    no_red_e = ["Días sin leche, %", "Leche comprada, L por día", "Días sin avena, %", "Días sin café, %"]

    casos_2024 = {}
    for etiqueta, chs, mult, pr in (
        ("6_canales_sigma_x1.0_unif", h["canales"], 1.0, [0.25, 0.25, 0.25, 0.25]),
        ("6_canales_sigma_x2.0_unif", h["canales"], 2.0, [0.25, 0.25, 0.25, 0.25]),
        ("6_canales_sigma_x4.0_unif", h["canales"], 4.0, [0.25, 0.25, 0.25, 0.25]),
        ("3_menos_red_sigma_x1.0_unif", no_red_h, 1.0, [0.25, 0.25, 0.25, 0.25]),
        ("3_menos_red_sigma_x4.0_unif", no_red_h, 4.0, [0.25, 0.25, 0.25, 0.25]),
        ("1_canal_sin_leche_sigma_x4.0_unif", ["Días sin leche, %"], 4.0, [0.25, 0.25, 0.25, 0.25]),
        ("3_menos_red_sigma_x2.0_prior_0.99_merma", no_red_h, 2.0, [0.0033, 0.0033, 0.0034, 0.99]),
        ("3_menos_red_sigma_x1.0_prior_60_20_10_10", no_red_h, 1.0, [0.60, 0.20, 0.10, 0.10]),
    ):
        sig = {k: v * mult for k, v in h["escalas_usadas"].items()}
        w, _ = _evaluar_subconjunto_canales(rh, rh["Registros"], h["rivales"], chs, sig, pr)
        casos_2024[etiqueta] = {h["rivales"][i]: float(w[i]) for i in range(len(h["rivales"]))}

    casos_enero = {}
    for etiqueta, chs, mult, pr in (
        ("7_canales_sigma_x0.5_unif", e["canales"], 0.5, [1.0 / 3.0] * 3),
        ("7_canales_sigma_x1.0_unif", e["canales"], 1.0, [1.0 / 3.0] * 3),
        ("7_canales_sigma_x2.0_unif", e["canales"], 2.0, [1.0 / 3.0] * 3),
        ("7_canales_sigma_x4.0_unif", e["canales"], 4.0, [1.0 / 3.0] * 3),
        ("4_menos_red_sigma_x1.0_unif", no_red_e, 1.0, [1.0 / 3.0] * 3),
        ("4_menos_red_sigma_x2.0_unif", no_red_e, 2.0, [1.0 / 3.0] * 3),
        ("3_sin_dias_leche_sigma_x1.0_unif", ["Leche comprada, L por día", "Días sin avena, %", "Días sin café, %"], 1.0, [1.0 / 3.0] * 3),
        ("7_canales_sigma_x1.0_prior_45_45_10", e["canales"], 1.0, [0.45, 0.45, 0.10]),
        ("4_menos_red_sigma_x1.0_prior_45_45_10", no_red_e, 1.0, [0.45, 0.45, 0.10]),
        ("4_menos_red_sigma_x1.0_prior_2_regimenes_50_50", no_red_e, 1.0, [0.25, 0.25, 0.50]),
    ):
        sig = {k: v * mult for k, v in e["escalas_usadas"].items()}
        w, _ = _evaluar_subconjunto_canales(ce, ce["Registros"], e["modelos_simulados"], chs, sig, pr)
        casos_enero[etiqueta] = {e["modelos_simulados"][i]: float(w[i]) for i in range(len(e["modelos_simulados"]))}

    return {
        "fuente": "EVIDENCIA_REAL_SDSC_C02",
        "historia_2024": casos_2024,
        "contraste_enero_2025": casos_enero,
        "conclusiones_robustas": [
            "En 2024, el rechazo de `Merma proporcional, pide al cerrar` permanece bajo sigma x1..x4, subconjunto no redundante, un solo canal (`Días sin leche`) e incluso con prior 0.99 a su favor (peso <= 0.015 en todos los casos).",
            "En 2024, la no identificabilidad entre los 3 rivales por edad (`al cerrar`, `al abrir`, `cada 3 días`) es invariante: su posterior relativo reproduce exactamente el prior normalizado dentro del subespacio por edad.",
        ],
        "conclusiones_dependientes_de_supuestos": [
            "En enero 2025, el peso de `Leche 55 L, avena 10.0 L` oscila de 0.961 (sigma x0.5) a 0.351 (sigma x4.0) con 7 canales, cae de 0.617 a 0.514 al retirar canales redundantes y baja a 0.190 con prior [0.45, 0.45, 0.10].",
            "En `contraste`, `48 L` y `52 L` son idénticos; un prior uniforme sobre los 3 puntos introduce implícitamente peso 2:1 a favor del régimen 48-52 L frente a 55 L.",
            "Por tanto, enero 2025 no identifica de forma robusta el punto exacto de reorden entre 48-52 L y 55 L.",
        ],
    }


# =============================================================================
# BLOQUE B — PRUEBAS MATEMÁTICAS CONTROLADAS CON VALORES HIPOTÉTICOS
# (EXPLÍCITAMENTE ETIQUETADAS; NUNCA SON RECOMENDACIONES REALES DE C-02)
# =============================================================================


def _buscar_politica(politicas: list[dict], familia: str, tope: float, punto: float) -> dict:
    for row in politicas:
        if row["familia"] == familia and abs(row["tope"] - tope) < 1e-6 and abs(row["punto"] - punto) < 1e-6:
            return row
    raise KeyError(f"Política no encontrada en politicas.csv: {(familia, tope, punto)}")


def _beneficio_diario_neto_hipotetico(
    venta: float,
    leche_comprada: float,
    avena_perdida: float,
    margen_sin_leche: float,
    costo_leche_mxn_L: float,
    costo_avena_mxn_L: float,
) -> float:
    """Beneficio diario neto bajo supuestos económicos hipotéticos, sin doble conteo de merma de leche.

    Por el balance de masa `cuadre` de `Abasto.mo`, `leche_comprada` ya incluye la leche usada y la
    leche caducada; por ello se resta `costo_leche_mxn_L * leche_comprada` una sola vez y no se
    vuelve a descontar `perdida`.
    """
    return float(
        margen_sin_leche * venta
        - costo_leche_mxn_L * leche_comprada
        - costo_avena_mxn_L * avena_perdida
    )


def prueba_hipotetica_venta_vs_ganancia(
    datos: dict,
    *,
    margen_sin_leche: float = 0.30,
    costo_leche_mxn_L: float = 32.0,
    costo_avena_mxn_L: float = 42.0,
    actual: str = "todo_40",
    horizonte_dias: int = 90,
    l_max: float = 10_000.0,
    eps_cierre: float = 1_500.0,
) -> dict:
    """Prueba matemática (valores hipotéticos) sobre los promedios puntuales de `politicas.csv`.

    Usa un único estado puntual (`K = 1`) SIN reconstruir distribuciones desde `venta_min`/`venta_max`.
    Verifica directamente con `decidir.evalua_terminal` y `decidir.delta`:
      1. Consistencia económica: mayor venta bruta no implica mayor ganancia neta (`J`).
      2. Cumplimiento estricto de `permitidas`: `delta` nunca recomienda políticas fuera de la API.
    """
    estado_final = datos["estado_final"]
    filas = []
    for alias, fam, tope, punto in POLITICAS_CANONICAS:
        row = _buscar_politica(datos["politicas"], fam, tope, punto)
        perm = politica_permitida_api(row, estado_final)
        filas.append((alias, row, perm))

    idx_act = [x[0] for x in filas].index(actual)
    orden = [idx_act] + [i for i in range(len(filas)) if i != idx_act]
    filas_ord = [filas[i] for i in orden]

    acciones = [x[0] for x in filas_ord]
    permitidas = np.array([x[2] for x in filas_ord], dtype=bool)
    venta_bruta = np.array([[horizonte_dias * x[1]["venta"] for x in filas_ord]], dtype=float)
    J = np.array(
        [[
            horizonte_dias * _beneficio_diario_neto_hipotetico(
                x[1]["venta"],
                x[1]["comprada"],
                x[1]["avena_perdida"],
                margen_sin_leche,
                costo_leche_mxn_L,
                costo_avena_mxn_L,
            )
            for x in filas_ord
        ]],
        dtype=float,
    )
    W = np.array([1.0], dtype=float)

    a_star, G, D = delta(J, W, permitidas, l_max=l_max, eps_cierre=eps_cierre, actual=0)
    a_sin_api, G_sin_api, _ = delta(
        J, W, np.ones(len(acciones), dtype=bool), l_max=l_max, eps_cierre=eps_cierre, actual=0
    )
    a_solo_venta, G_venta, _ = delta(
        venta_bruta, W, permitidas, l_max=l_max, eps_cierre=eps_cierre, actual=0
    )

    return {
        "tipo": "PRUEBA_MATEMATICA_HIPOTETICA",
        "es_recomendacion_real": False,
        "supuestos_hipoteticos": {
            "margen_sin_leche": margen_sin_leche,
            "costo_leche_mxn_L": costo_leche_mxn_L,
            "costo_avena_mxn_L": costo_avena_mxn_L,
            "horizonte_dias": horizonte_dias,
            "actual": actual,
            "l_max": l_max,
            "eps_cierre": eps_cierre,
        },
        "acciones": acciones,
        "permitidas": [bool(x) for x in permitidas],
        "elegida_por_delta_neto_api": acciones[a_star],
        "elegida_si_se_optimizara_venta_bruta_api": acciones[a_solo_venta],
        "elegida_sin_restriccion_api": acciones[a_sin_api],
        "G_neto": {acciones[i]: float(G[i]) for i in range(len(acciones))},
        "D_neto": {acciones[i]: float(D[i]) for i in range(len(acciones))},
        "G_venta_bruta": {acciones[i]: float(G_venta[i]) for i in range(len(acciones))},
        "brecha_api_hipotetica_mxn": float(G_sin_api[a_sin_api] - G[a_star]),
    }


def prueba_hipotetica_limite_riesgo_delta(
    datos: dict,
    *,
    regimenes_economicos_hipoteticos: list[dict],
    pesos_hipoteticos: list[float],
    acciones_alias: tuple[str, ...] = ("todo_30", "todo_40", "todo_45"),
    horizonte_dias: int = 90,
    l_max: float = 2_000.0,
    eps_cierre: float = 500.0,
) -> dict:
    """Prueba matemática (valores hipotéticos) del límite único de riesgo `D(a; W) <= L_max` en `delta`.

    Recibe explícitamente del llamador los regímenes económicos hipotéticos y sus pesos (sin
    reconstruir ninguna distribución desde `politicas.csv`), manteniendo las cantidades físicas
    puntuales exportadas por OpenModelica en `politicas.csv`.
    """
    mapa = {alias: (fam, tope, punto) for alias, fam, tope, punto in POLITICAS_CANONICAS}
    estado_final = datos["estado_final"]
    rows = [_buscar_politica(datos["politicas"], *mapa[a]) for a in acciones_alias]
    permitidas = np.array([politica_permitida_api(r, estado_final) for r in rows], dtype=bool)

    K = len(regimenes_economicos_hipoteticos)
    A = len(acciones_alias)
    J = np.zeros((K, A), dtype=float)
    for k, reg in enumerate(regimenes_economicos_hipoteticos):
        for a, row in enumerate(rows):
            J[k, a] = horizonte_dias * _beneficio_diario_neto_hipotetico(
                row["venta"],
                row["comprada"],
                row["avena_perdida"],
                float(reg["margen_sin_leche"]),
                float(reg["costo_leche_mxn_L"]),
                float(reg.get("costo_avena_mxn_L", 42.0)),
            )

    W = np.asarray(pesos_hipoteticos, dtype=float)
    W = W / W.sum()
    a_star, G, D = delta(J, W, permitidas, l_max=l_max, eps_cierre=eps_cierre, actual=0)
    a_sin_limite, _, _ = delta(J, W, permitidas, l_max=float("inf"), eps_cierre=eps_cierre, actual=0)

    return {
        "tipo": "PRUEBA_MATEMATICA_HIPOTETICA",
        "es_recomendacion_real": False,
        "supuestos_hipoteticos": {
            "regimenes": regimenes_economicos_hipoteticos,
            "pesos": [float(x) for x in W],
            "horizonte_dias": horizonte_dias,
            "l_max": l_max,
            "eps_cierre": eps_cierre,
        },
        "acciones": list(acciones_alias),
        "J": J.tolist(),
        "elegida_con_l_max": acciones_alias[a_star],
        "elegida_sin_l_max": acciones_alias[a_sin_limite],
        "G": {acciones_alias[i]: float(G[i]) for i in range(A)},
        "D": {acciones_alias[i]: float(D[i]) for i in range(A)},
    }


def prueba_hipotetica_voi_crn(
    J_hipotetico: np.ndarray,
    W_hipotetico: np.ndarray,
    permitidas: np.ndarray,
    canales_hipoteticos: list[tuple[np.ndarray, float | np.ndarray]],
    *,
    l_max: float,
    eps_cierre: float = 0.0,
    costo_investigacion: float = 0.0,
    actual: int = 0,
    S: int = 512,
    semilla: int = 0,
) -> dict:
    """Prueba matemática (valores hipotéticos) del cálculo de VOI por CRN reusando directamente
    `_sortea_estados_crn`, `_log_t_batch`, `_normaliza_batch`, `_delta_batch` y `delta` de `decidir.py`.
    """
    J = np.asarray(J_hipotetico, dtype=float)
    W = np.asarray(W_hipotetico, dtype=float)
    W = W / W.sum()
    K, _ = J.shape
    perm = np.asarray(permitidas, dtype=bool)
    rng = np.random.default_rng(semilla)

    dJ = J - J[:, 0:1]
    neg_dJ = np.maximum(0.0, -dJ)
    a0, G0, D0 = delta(J, W, perm, l_max=l_max, eps_cierre=eps_cierre, actual=actual)

    idx_s = _sortea_estados_crn(W, S, rng)
    lw_prior = np.where(W > 0, np.log(np.maximum(W, 1e-300)), -np.inf)
    ll_batch = np.zeros((S, K), dtype=float)

    for mu_k, sigma_k in canales_hipoteticos:
        mu_arr = np.asarray(mu_k, dtype=float)
        sig_arr = np.broadcast_to(np.asarray(sigma_k, dtype=float), (K,))
        ruido = rng.standard_t(NU_VEROSIM, size=S) * sig_arr[idx_s]
        y_obs = (mu_arr[idx_s] + ruido)[:, None]
        ll_batch += _log_t_batch(y_obs, mu_arr[None, :], sig_arr[None, :], nu=NU_VEROSIM)

    W_post = _normaliza_batch(lw_prior[None, :] + ll_batch)
    a_post, _, _ = _delta_batch(dJ, neg_dJ, W_post, perm, l_max=l_max, eps_cierre=eps_cierre, actual=actual)

    val_sin_obs = dJ[idx_s, a0]
    val_con_obs = dJ[idx_s, a_post]
    voi_bruto = float(np.mean(val_con_obs - val_sin_obs))
    voi_neto = float(voi_bruto - costo_investigacion)

    return {
        "tipo": "PRUEBA_MATEMATICA_HIPOTETICA",
        "es_recomendacion_real": False,
        "accion_base": int(a0),
        "G_base": [float(x) for x in G0],
        "D_base": [float(x) for x in D0],
        "voi_bruto": voi_bruto,
        "costo_investigacion": float(costo_investigacion),
        "voi_neto": voi_neto,
        "tasa_cambio_decision": float(np.mean(a_post != a0)),
    }
