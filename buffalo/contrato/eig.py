"""Ganancia Esperada de Información epistémica (EIG) — separada del VOI económico.

Permite evaluar qué observación, medición o política experimental discrimina mejor
entre estructuras/mecanismos rivales (p. ej. modelos alternativos en OpenModelica)
**sin requerir costos, márgenes ni utilidad neta `J`**.

Propiedades garantizadas:
  - Mide `I(M; Y | d) = H(pi_prior) - E_Y[H(pi_post(Y))]` en bits (base 2), >= 0.
  - Soporta agrupación por mecanismo rival (`grupos_mecanismo`) marginalizando parámetros
    de molestia (nuisance), de modo que identificar un parámetro interno sin discriminar
    estructuras rivales reporta `0` bits sobre los mecanismos.
  - Aplica la misma auditoría de canales contra doble conteo de evidencia (`auditar_canales`),
    evitando inflar EIG con canales derivados o fuentes repetidas.
  - Usa números aleatorios comunes (CRN) y la misma verosimilitud Student-t que el núcleo.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .canales import CanalObservacion, auditar_canales
from .primitivas import (
    NU_VEROSIM,
    entropia_bits,
    log_t_batch,
    normaliza_batch,
    sortea_estados_crn,
)


@dataclass(frozen=True)
class CanalDiseno:
    """Canal predictivo de un experimento candidato `d` (antes de observar `g_obs`)."""

    nombre: str
    mu: np.ndarray
    sigma: np.ndarray | float
    fuente: str
    alcance: str = "interno"
    derivado_de: tuple[str, ...] = ()
    nu: float = NU_VEROSIM

    def a_canal_observacion_dummy(self) -> CanalObservacion:
        return CanalObservacion(
            nombre=self.nombre,
            g_obs=0.0,
            mu=self.mu,
            sigma=self.sigma,
            fuente=self.fuente,
            alcance=self.alcance,
            derivado_de=self.derivado_de,
            nu=self.nu,
        )


def _agrupar_pesos(W_batch: np.ndarray, grupos_mecanismo) -> tuple[np.ndarray, list]:
    """Agrupa masa de partículas `(S, K)` por etiqueta de mecanismo rival -> `(S, R)`."""
    if grupos_mecanismo is None:
        k = W_batch.shape[1]
        return W_batch, [f"H{i}" for i in range(k)]
    etiquetas = list(grupos_mecanismo)
    if len(etiquetas) != W_batch.shape[1]:
        raise ValueError("`grupos_mecanismo` debe tener la misma longitud K que `W_prior`.")
    unicos = list(dict.fromkeys(etiquetas))
    out = np.zeros((W_batch.shape[0], len(unicos)), dtype=float)
    for idx_g, g in enumerate(unicos):
        mask = np.array([e == g for e in etiquetas], dtype=bool)
        out[:, idx_g] = W_batch[:, mask].sum(axis=1)
    return out, unicos


def eig_experimento(
    W_prior,
    canales_diseno: list[CanalDiseno] | tuple[CanalDiseno, ...],
    *,
    grupos_mecanismo=None,
    S: int = 4096,
    semilla: int = 0,
    es_probabilidad: bool = True,
) -> dict:
    """Estima la Ganancia Esperada de Información epistémica `I(M; Y | d)` en bits mediante Monte Carlo CRN.

    Invariantes de coherencia bayesiana (revisión Carbón):
      - Exige `es_probabilidad=True`: bloquea ejecutar EIG sobre ensembles sin probabilidad defendible
        (evita reintroducir `W = 1/N` por la puerta trasera).
      - Exige estrictamente canales ortogonales (`modo_fuente_compartida="bloquear"` y `permitir_derivados=False`)
        para que el generador predictivo independiente coincida exactamente con la verosimilitud (`omega_c = 1`)
        y preserve la garantía teórica `EIG >= 0`.
      - No utiliza costos, márgenes ni utilidad neta `J` (`es_valor_economico = False`).
    """
    if not es_probabilidad:
        raise ValueError(
            "eig_experimento requiere una creencia probabilística defendible (`es_probabilidad=True`); "
            "no ejecute EIG sobre realizaciones de diseño sin probabilidad (prohibido W = 1/N)."
        )

    w = np.asarray(W_prior, dtype=float).reshape(-1)
    if w.size == 0 or np.any(w < 0) or float(w.sum()) <= 0:
        raise ValueError("W_prior debe ser un vector no negativo con suma positiva.")
    w = w / float(w.sum())
    k = w.size

    dummies = [c.a_canal_observacion_dummy() for c in canales_diseno]
    aud = auditar_canales(
        dummies,
        modo_fuente_compartida="bloquear",
        permitir_derivados=False,
    )
    activos: list[CanalObservacion] = aud["_activos"]
    for c in activos:
        if len(c.mu) != k:
            raise ValueError(f"Canal '{c.nombre}' tiene K={len(c.mu)}, esperado K={k}.")

    pi_prior_mat, nombres_grupos = _agrupar_pesos(w.reshape(1, -1), grupos_mecanismo)
    h_prior = float(entropia_bits(pi_prior_mat[0]))
    aud_publica = {key: val for key, val in aud.items() if not key.startswith("_")}

    if not activos or h_prior <= 1e-12:
        return {
            "es_valor_economico": False,
            "es_probabilidad": True,
            "eig_bits": 0.0,
            "entropia_prior_bits": h_prior,
            "entropia_posterior_esperada_bits": h_prior,
            "fraccion_incertidumbre_resuelta": 0.0,
            "error_estandar_mc_bits": 0.0,
            "n_muestras_mc": int(S),
            "mecanismos": nombres_grupos,
            "auditoria_canales": aud_publica,
        }

    rng = np.random.default_rng(int(semilla))
    idx_s = sortea_estados_crn(w, int(S), rng)
    log_w_prior = np.where(w > 0, np.log(np.where(w > 0, w, 1.0)), -np.inf)
    lw_post = np.broadcast_to(log_w_prior[None, :], (int(S), k)).copy()

    for c in activos:
        mu_c = c.mu
        sig_c = c.sigma
        # Coherencia bayesiana exacta: omega_c == 1.0 garantizado por modo "bloquear"
        ruido_t = rng.standard_t(df=c.nu, size=int(S))
        y_sim = (mu_c[idx_s] + sig_c[idx_s] * ruido_t)[:, None]  # (S, 1)
        ll_c = log_t_batch(y_sim, mu_c[None, :], sig_c[None, :], nu=c.nu)  # (S, K)
        lw_post = lw_post + ll_c

    W_post = normaliza_batch(lw_post)
    pi_post, _ = _agrupar_pesos(W_post, grupos_mecanismo)
    h_post_s = entropia_bits(pi_post)
    ganancias_s = h_prior - h_post_s

    eig = float(max(0.0, np.mean(ganancias_s)))
    h_post_esp = float(np.mean(h_post_s))
    se_mc = float(np.std(ganancias_s, ddof=1) / np.sqrt(int(S))) if int(S) > 1 else 0.0
    frac = float(min(1.0, max(0.0, eig / h_prior))) if h_prior > 0 else 0.0

    return {
        "es_valor_economico": False,
        "es_probabilidad": True,
        "eig_bits": eig,
        "entropia_prior_bits": h_prior,
        "entropia_posterior_esperada_bits": h_post_esp,
        "fraccion_incertidumbre_resuelta": frac,
        "error_estandar_mc_bits": se_mc,
        "n_muestras_mc": int(S),
        "mecanismos": nombres_grupos,
        "auditoria_canales": aud_publica,
    }


def comparar_disenos_eig(
    W_prior,
    disenos: dict[str, list[CanalDiseno] | tuple[CanalDiseno, ...]],
    *,
    grupos_mecanismo=None,
    S: int = 4096,
    semilla: int = 0,
    es_probabilidad: bool = True,
) -> dict:
    """Compara y ordena experimentos candidatos por su EIG epistémico en bits (usando CRN común)."""
    resultados = {}
    for nombre, canales in disenos.items():
        resultados[nombre] = eig_experimento(
            W_prior,
            canales,
            grupos_mecanismo=grupos_mecanismo,
            S=S,
            semilla=semilla,
            es_probabilidad=es_probabilidad,
        )
    ranking = sorted(resultados.keys(), key=lambda n: resultados[n]["eig_bits"], reverse=True)
    return {
        "es_valor_economico": False,
        "es_probabilidad": True,
        "ranking": [
            {
                "diseno": n,
                "eig_bits": resultados[n]["eig_bits"],
                "fraccion_incertidumbre_resuelta": resultados[n]["fraccion_incertidumbre_resuelta"],
                "error_estandar_mc_bits": resultados[n]["error_estandar_mc_bits"],
            }
            for n in ranking
        ],
        "mejor_diseno": ranking[0] if ranking else None,
        "detalle": resultados,
    }
