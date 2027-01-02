"""Compuerta `sin_modelo` separada por alcance y calibrada por dominio.

Resuelve dos defectos detectados al transferir v1.2 fuera de contratación:
  1. Arrastrar `KAPPA_CAL = 1.65` de contratación a otros dominios sin calibración propia.
  2. Refutar un modelo dinámico interno por un choque exógeno fuera de su alcance
     (p. ej. caída externa de afluencia de clientes en diciembre en el caso C-02 de abasto).

Reglas:
  - Solo los canales con `alcance == "interno"` pueden activar `sin_modelo = True`.
  - Los canales con `alcance == "exogeno"` se evalúan aparte como `alertas_exogenas`
    (señalan un fenómeno fuera del alcance del modelo, nunca refutan la dinámica interna).
  - El umbral Bonferroni usa `k_efectivo` (grados de libertad efectivos de los canales
    internos activos tras eliminar derivados/ponderar bloques) y exige declarar explícitamente
    si el factor de calibración fue calibrado en el dominio (`calibrado_en_dominio`).
"""

from __future__ import annotations

import math

import numpy as np
from scipy.stats import t as student_t

from .canales import CanalObservacion, auditar_canales
from .primitivas import NU_VEROSIM, log_verosimilitud_t


def umbral_sin_modelo_dominio(
    k_efectivo: float,
    *,
    nu: float = NU_VEROSIM,
    alpha: float = 0.01,
    factor_calibracion: float = 1.0,
) -> float:
    """Umbral Bonferroni Student-t para un dominio dado: `F_{t_nu}^{-1}(1 - alpha / (2 * k_ef)) * factor`."""
    if not (0.0 < alpha < 1.0):
        raise ValueError("alpha debe estar en (0, 1).")
    if factor_calibracion <= 0.0:
        raise ValueError("factor_calibracion debe ser estrictamente positivo.")
    k_ef = max(float(k_efectivo), 1.0)
    return float(student_t.ppf(1.0 - alpha / (2.0 * k_ef), nu) * float(factor_calibracion))


def calibrar_factor_sin_modelo(
    z_max_nulo,
    k_efectivo: float,
    *,
    nu: float = NU_VEROSIM,
    alpha: float = 0.01,
    cuantil_objetivo: float = 0.99,
) -> dict:
    """Calibra el factor multiplicativo de `sin_modelo` para un dominio a partir de `z_max` bajo modelo verdadero.

    Requiere muestras `z_max_nulo` generadas por el propio modelo de observación del dominio
    (sin importar el `kappa` histórico de contratación).
    """
    z = np.asarray(z_max_nulo, dtype=float).reshape(-1)
    if z.size < 20:
        raise ValueError("Se requieren al menos 20 muestras nulas para calibrar `sin_modelo` en un dominio.")
    if not (0.0 < cuantil_objetivo < 1.0):
        raise ValueError("cuantil_objetivo debe estar en (0, 1).")

    z_teorico = umbral_sin_modelo_dominio(k_efectivo, nu=nu, alpha=alpha, factor_calibracion=1.0)
    z_emp = float(np.quantile(z, cuantil_objetivo))
    factor = max(z_emp / max(z_teorico, 1e-9), 1.0)
    tasa_falsa_alarma_teorica = float(np.mean(z > z_teorico))
    tasa_falsa_alarma_calibrada = float(np.mean(z > z_teorico * factor))
    return {
        "n_muestras": int(z.size),
        "k_efectivo": float(max(k_efectivo, 1.0)),
        "nu": float(nu),
        "alpha": float(alpha),
        "cuantil_objetivo": float(cuantil_objetivo),
        "umbral_teorico": z_teorico,
        "z_cuantil_empirico": z_emp,
        "factor_calibracion": float(factor),
        "umbral_calibrado": float(z_teorico * factor),
        "tasa_falsa_alarma_sin_factor": tasa_falsa_alarma_teorica,
        "tasa_falsa_alarma_calibrada": tasa_falsa_alarma_calibrada,
        "calibrado_en_dominio": True,
    }


def evaluar_sin_modelo(
    canales: list[CanalObservacion] | tuple[CanalObservacion, ...],
    *,
    alpha: float = 0.01,
    factor_calibracion: float = 1.0,
    calibrado_en_dominio: bool = False,
    modo_fuente_compartida: str = "ponderar_bloque",
    permitir_derivados: bool = False,
    nombres_hipotesis: list[str] | tuple[str, ...] | None = None,
) -> dict:
    """Evalúa `sin_modelo` separando estrictamente canales internos vs. exógenos y declarando estado de calibración.

    Criterio interno:
      - Para cada hipótesis `m`, se calcula `z_max_interno[m] = max_{c in internos_activos} |z_{m, c}|`.
      - El modelo se marca como `sin_modelo = True` solo si **ninguna** hipótesis viva/evaluada
        satisface `z_max_interno[m] <= Z_adm(k_efectivo)` (es decir, `min_m z_max_interno[m] > Z_adm`).
      - Los canales `exogeno` nunca alteran `sin_modelo`: se reportan por separado en `alertas_exogenas`.
    """
    aud = auditar_canales(
        canales,
        modo_fuente_compartida=modo_fuente_compartida,
        permitir_derivados=permitir_derivados,
    )
    activos: list[CanalObservacion] = aud["_activos"]
    exogenos: list[CanalObservacion] = aud["_exogenos"]

    # Evaluar canales exógenos por separado (siempre fuera del criterio de refutación interna)
    alertas_exogenas = []
    for c in exogenos:
        _, z_exo = log_verosimilitud_t(c.g_obs, c.mu, c.sigma, nu=c.nu)
        z_min_exo = float(np.min(z_exo))
        z_umbral_exo = umbral_sin_modelo_dominio(1.0, nu=c.nu, alpha=alpha, factor_calibracion=1.0)
        alertas_exogenas.append({
            "canal": c.nombre,
            "fuente": c.fuente,
            "z_min": z_min_exo,
            "umbral_referencia_teorico": z_umbral_exo,
            "anomalia_exogena_detectada": bool(z_min_exo > z_umbral_exo),
            "refuta_modelo_interno": False,
        })

    estatus_cal = (
        "CALIBRADO_EN_DOMINIO"
        if calibrado_en_dominio
        else "TEORICO_NO_CALIBRADO_EN_DOMINIO"
    )
    aud_publica = {k: v for k, v in aud.items() if not k.startswith("_")}

    if not activos:
        return {
            "evaluable": False,
            "sin_modelo": False,
            "motivo": "No hay canales internos activos tras auditoría de alcance y ortogonalidad.",
            "estatus_calibracion": estatus_cal,
            "calibrado_en_dominio": bool(calibrado_en_dominio),
            "factor_calibracion": float(factor_calibracion),
            "k_efectivo": 0.0,
            "umbral_z": None,
            "z_min_sobre_hipotesis": None,
            "mejor_hipotesis": None,
            "z_max_por_hipotesis": {},
            "canal_peor_en_mejor_hipotesis": None,
            "alertas_exogenas": alertas_exogenas,
            "auditoria_canales": aud_publica,
        }

    k_hip = len(activos[0].mu)
    if any(len(c.mu) != k_hip for c in activos):
        raise ValueError("Todos los canales internos deben compartir el mismo número de hipótesis K.")
    etiquetas = list(nombres_hipotesis) if nombres_hipotesis is not None else [f"H{i}" for i in range(k_hip)]

    # Usar el nu mínimo conservador si difieren (normalmente todos usan nu=10)
    nu_ef = min(float(c.nu) for c in activos)
    k_ef = max(float(aud["k_efectivo"]), 1.0)
    z_adm = umbral_sin_modelo_dominio(
        k_ef, nu=nu_ef, alpha=alpha, factor_calibracion=factor_calibracion
    )

    z_matriz = np.zeros((len(activos), k_hip), dtype=float)
    for idx_c, c in enumerate(activos):
        _, z_c = log_verosimilitud_t(c.g_obs, c.mu, c.sigma, nu=c.nu)
        z_matriz[idx_c, :] = z_c

    z_max_por_h = np.max(z_matriz, axis=0)
    idx_mejor = int(np.argmin(z_max_por_h))
    z_min_global = float(z_max_por_h[idx_mejor])
    idx_peor_canal = int(np.argmax(z_matriz[:, idx_mejor]))
    peor_canal = activos[idx_peor_canal].nombre

    # Sin modelo solo si ninguna hipótesis cae dentro del umbral interno
    sin_modelo = bool(math.isfinite(z_min_global) and z_min_global > z_adm)

    return {
        "evaluable": True,
        "sin_modelo": sin_modelo,
        "estatus_calibracion": estatus_cal,
        "calibrado_en_dominio": bool(calibrado_en_dominio),
        "factor_calibracion": float(factor_calibracion),
        "k_efectivo": float(k_ef),
        "nu": float(nu_ef),
        "alpha": float(alpha),
        "umbral_z": float(z_adm),
        "z_min_sobre_hipotesis": z_min_global,
        "mejor_hipotesis": etiquetas[idx_mejor],
        "z_max_por_hipotesis": {etiquetas[i]: float(z_max_por_h[i]) for i in range(k_hip)},
        "canal_peor_en_mejor_hipotesis": peor_canal,
        "alertas_exogenas": alertas_exogenas,
        "auditoria_canales": aud_publica,
    }
