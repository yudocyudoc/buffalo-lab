"""Regla contra doble conteo de evidencia en verosimilitudes (canales ortogonales y alcance).

Resuelve el defecto detectado en el caso C-02 de abasto:
  - Sumar log-verosimilitudes de canales algebraicamente derivados (p. ej. `leche_perdida`
    calculada desde `compras` y `venta_lacteos`) o provenientes de la misma tabla/fuente
    (`venta` y `dias_sin_leche` desde `pos`) infla artificialmente las probabilidades posteriores.
  - Mezclar canales exógenos (fuera del alcance del modelo dinámico, como caída externa de
    entradas) con canales internos distorsiona tanto los pesos como la compuerta `sin_modelo`.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

import numpy as np

from .primitivas import NU_VEROSIM, log_verosimilitud_t, normaliza_pesos

ALCANCES_VALIDOS = ("interno", "exogeno")
MODOS_FUENTE_COMPARTIDA = ("bloquear", "ponderar_bloque", "permitir_explicito")


class ErrorCanalesNoOrtogonales(ValueError):
    """Se lanza cuando los canales violan la regla contra doble conteo de evidencia."""


@dataclass(frozen=True)
class CanalObservacion:
    """Declaración explícita de un canal de observación para inferencia o diagnóstico."""

    nombre: str
    g_obs: float
    mu: np.ndarray
    sigma: np.ndarray | float
    fuente: str
    alcance: str = "interno"
    derivado_de: tuple[str, ...] = ()
    nu: float = NU_VEROSIM

    def __post_init__(self):
        if self.alcance not in ALCANCES_VALIDOS:
            raise ValueError(
                f"Alcance inválido '{self.alcance}' en canal '{self.nombre}'. Use uno de {ALCANCES_VALIDOS}."
            )
        if not str(self.fuente).strip():
            raise ValueError(f"El canal '{self.nombre}' debe declarar una `fuente` no vacía.")
        mu_arr = np.asarray(self.mu, dtype=float)
        if mu_arr.ndim != 1 or mu_arr.size == 0:
            raise ValueError(f"El canal '{self.nombre}' requiere `mu` 1D no vacío (una predicción por hipótesis).")
        object.__setattr__(self, "mu", mu_arr)
        sig_arr = np.asarray(self.sigma, dtype=float)
        if sig_arr.ndim == 0:
            sig_arr = np.full(mu_arr.shape, float(sig_arr), dtype=float)
        elif sig_arr.shape != mu_arr.shape:
            raise ValueError(
                f"Forma incompatible de `sigma` {sig_arr.shape} vs `mu` {mu_arr.shape} en canal '{self.nombre}'."
            )
        if np.any(sig_arr <= 0):
            raise ValueError(f"`sigma` debe ser estrictamente positivo en canal '{self.nombre}'.")
        object.__setattr__(self, "sigma", sig_arr)
        object.__setattr__(self, "derivado_de", tuple(self.derivado_de))


def auditar_canales(
    canales: list[CanalObservacion] | tuple[CanalObservacion, ...],
    *,
    modo_fuente_compartida: str = "bloquear",
    permitir_derivados: bool = False,
) -> dict:
    """Audita ortogonalidad, derivación algebraica, fuentes compartidas y alcance antes de sumar verosimilitudes.

    Reglas:
      1. Canales con `alcance == "exogeno"` quedan excluidos de la verosimilitud interna y se reportan aparte.
      2. Un canal con `derivado_de` que coincide con otro canal interno presente se considera redundante:
         - si `permitir_derivados=False` y `modo_fuente_compartida == "bloquear"`, lanza `ErrorCanalesNoOrtogonales`;
         - si `permitir_derivados=False` y `modo_fuente_compartida == "ponderar_bloque"`, se excluye automáticamente
           (peso efectivo 0.0) registrándolo en `canales_derivados_excluidos`.
      3. Si múltiples canales internos activos comparten la misma `fuente`:
         - `"bloquear"`: lanza `ErrorCanalesNoOrtogonales` exigiendo seleccionar un canal ortogonal o ponderar bloque;
         - `"ponderar_bloque"`: asigna peso efectivo `1 / n_bloque` a cada canal del bloque (verosimilitud compuesta),
           acotando el aporte total de una misma tabla/fuente a 1 grado de libertad efectivo;
         - `"permitir_explicito"`: mantiene peso 1.0 pero deja advertencia explícita en el reporte.
    """
    if modo_fuente_compartida not in MODOS_FUENTE_COMPARTIDA:
        raise ValueError(f"modo_fuente_compartida inválido: {modo_fuente_compartida}")

    canales_lista = list(canales)
    nombres_vistos = Counter(c.nombre for c in canales_lista)
    duplicados = sorted(n for n, cnt in nombres_vistos.items() if cnt > 1)
    if duplicados:
        raise ErrorCanalesNoOrtogonales(f"Nombres de canal duplicados: {duplicados}")

    internos = [c for c in canales_lista if c.alcance == "interno"]
    exogenos = [c for c in canales_lista if c.alcance == "exogeno"]
    nombres_internos = {c.nombre for c in internos}

    derivados_solapados = []
    derivados_parciales = []
    internos_activos: list[CanalObservacion] = []
    for c in internos:
        if c.derivado_de:
            padres_presentes = [p for p in c.derivado_de if p in nombres_internos]
            padres_faltantes = [p for p in c.derivado_de if p not in nombres_internos]
            if not padres_faltantes:
                # Redundancia algebraica estricta: TODOS los padres están presentes
                derivados_solapados.append({"canal": c.nombre, "padres_presentes": padres_presentes})
                if not permitir_derivados:
                    if modo_fuente_compartida == "bloquear":
                        raise ErrorCanalesNoOrtogonales(
                            f"Canal algebraicamente redundante '{c.nombre}': todos sus padres "
                            f"{padres_presentes} ya están activos; elimínelo para evitar doble conteo."
                        )
                    continue
            elif padres_presentes:
                derivados_parciales.append({
                    "canal": c.nombre,
                    "padres_presentes": padres_presentes,
                    "padres_faltantes": padres_faltantes,
                })
        internos_activos.append(c)

    conteo_fuentes = Counter(c.fuente for c in internos_activos)
    fuentes_compartidas = {f: cnt for f, cnt in conteo_fuentes.items() if cnt > 1}
    if fuentes_compartidas and modo_fuente_compartida == "bloquear":
        raise ErrorCanalesNoOrtogonales(
            f"Múltiples canales internos comparten la misma fuente ({fuentes_compartidas}). "
            f"Seleccione canales ortogonales o use `modo_fuente_compartida='ponderar_bloque'`."
        )

    pesos_efectivos: dict[str, float] = {}
    for c in internos_activos:
        if modo_fuente_compartida == "ponderar_bloque":
            pesos_efectivos[c.nombre] = 1.0 / float(conteo_fuentes[c.fuente])
        else:
            pesos_efectivos[c.nombre] = 1.0

    k_efectivo = float(sum(pesos_efectivos.values()))
    advertencias = []
    if derivados_solapados and permitir_derivados:
        advertencias.append("Se permitieron canales derivados redundantes de forma explícita: riesgo de sobreconfianza posterior.")
    if derivados_parciales:
        advertencias.append(
            f"Canales con solapamiento parcial de padres ({[d['canal'] for d in derivados_parciales]}): "
            f"aportan información del padre faltante, pero pueden correlacionarse con el padre presente."
        )
    if fuentes_compartidas and modo_fuente_compartida == "permitir_explicito":
        advertencias.append(
            f"Fuentes compartidas sin ponderación de bloque ({fuentes_compartidas}): "
            f"la verosimilitud puede sobreponderar una misma fuente de datos."
        )

    return {
        "modo_fuente_compartida": modo_fuente_compartida,
        "canales_internos_activos": [c.nombre for c in internos_activos],
        "canales_exogenos_excluidos": [c.nombre for c in exogenos],
        "canales_derivados_detectados": derivados_solapados,
        "canales_derivados_parciales": derivados_parciales,
        "fuentes_compartidas": fuentes_compartidas,
        "pesos_efectivos": pesos_efectivos,
        "k_canales_internos_brutos": len(internos),
        "k_efectivo": k_efectivo,
        "advertencias": advertencias,
        "_activos": internos_activos,
        "_exogenos": exogenos,
    }


def verificar_identificabilidad_empirica(
    canales: list[CanalObservacion] | tuple[CanalObservacion, ...],
    nombres_hipotesis: list[str] | tuple[str, ...] | None = None,
    *,
    tol: float = 1e-9,
) -> dict:
    """Detecta pares de hipótesis observacionalmente indistinguibles en los canales internos declarados."""
    internos = [c for c in canales if c.alcance == "interno"]
    if not internos:
        return {"identificable_por_pares": False, "pares_indistinguibles": [], "n_hipotesis": 0}
    k = len(internos[0].mu)
    for c in internos:
        if len(c.mu) != k:
            raise ValueError("Todos los canales deben tener el mismo número de hipótesis K.")
    etiquetas = list(nombres_hipotesis) if nombres_hipotesis is not None else [f"H{i}" for i in range(k)]

    matriz_mu = np.vstack([c.mu for c in internos])  # (C, K)
    pares = []
    for i in range(k):
        for j in range(i + 1, k):
            max_dif = float(np.max(np.abs(matriz_mu[:, i] - matriz_mu[:, j])))
            if max_dif <= tol:
                pares.append((etiquetas[i], etiquetas[j], max_dif))

    return {
        "n_hipotesis": k,
        "n_canales_internos": len(internos),
        "identificable_por_pares": len(pares) == 0,
        "pares_indistinguibles": [
            {"hipotesis_a": a, "hipotesis_b": b, "max_diff_mu": d} for a, b, d in pares
        ],
    }


def actualizar_pesos_canales(
    log_w_prior,
    canales: list[CanalObservacion] | tuple[CanalObservacion, ...],
    *,
    modo_fuente_compartida: str = "bloquear",
    permitir_derivados: bool = False,
    nombres_hipotesis: list[str] | tuple[str, ...] | None = None,
) -> dict:
    """Actualiza pesos posteriores `W` aplicando la auditoría contra doble conteo de evidencia.

    No suma canales `exogeno` ni canales derivados redundantes; cuando se usa
    `modo_fuente_compartida='ponderar_bloque'`, aplica verosimilitud compuesta con peso
    `1 / n_bloque` por fuente compartida.
    """
    lw_prior = np.asarray(log_w_prior, dtype=float).reshape(-1)
    aud = auditar_canales(
        canales,
        modo_fuente_compartida=modo_fuente_compartida,
        permitir_derivados=permitir_derivados,
    )
    activos: list[CanalObservacion] = aud["_activos"]
    if activos and any(len(c.mu) != len(lw_prior) for c in activos):
        raise ValueError("El tamaño de `log_w_prior` no coincide con el tamaño de `mu` en los canales.")

    ll_total = np.zeros_like(lw_prior, dtype=float)
    detalle_canales: dict[str, dict] = {}
    for c in activos:
        ll_c, z_c = log_verosimilitud_t(c.g_obs, c.mu, c.sigma, nu=c.nu)
        peso = aud["pesos_efectivos"][c.nombre]
        ll_total = ll_total + peso * ll_c
        detalle_canales[c.nombre] = {
            "fuente": c.fuente,
            "peso_efectivo": peso,
            "ll_bruta": ll_c,
            "ll_ponderada": peso * ll_c,
            "z_abs": z_c,
        }

    lw_post = lw_prior + ll_total
    w_prior = normaliza_pesos(lw_prior)
    w_post = normaliza_pesos(lw_post)
    ident = verificar_identificabilidad_empirica(activos, nombres_hipotesis=nombres_hipotesis)

    aud_publica = {k: v for k, v in aud.items() if not k.startswith("_")}
    return {
        "W_prior": w_prior,
        "W_post": w_post,
        "log_w_post": lw_post,
        "ll_total": ll_total,
        "detalle_canales": detalle_canales,
        "auditoria_canales": aud_publica,
        "identificabilidad": ident,
    }
