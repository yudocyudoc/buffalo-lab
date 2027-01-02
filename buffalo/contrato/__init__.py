"""Núcleo matemático independiente de dominio del contrato Buffalo (extracción incremental v2).

Integra las primitivas puras de v1.2 junto con las cuatro correcciones derivadas de las pruebas
de transferencia en abasto (C-02) y campaña comercial:
  1. `eig`: ganancia esperada de información epistémica (en bits, sin costos ni márgenes).
  2. `canales`: auditoría contra doble conteo de evidencia (derivados, fuentes compartidas, alcance).
  3. `incertidumbre_profunda`: modo formal sin `W` defendible (dominancia, Wald, Savage y fronteras binarias).
  4. `sin_modelo`: compuerta separada por alcance (`interno` vs `exogeno`) y calibrable por dominio.
"""

from .canales import (
    ALCANCES_VALIDOS,
    MODOS_FUENTE_COMPARTIDA,
    CanalObservacion,
    ErrorCanalesNoOrtogonales,
    actualizar_pesos_canales,
    auditar_canales,
    verificar_identificabilidad_empirica,
)
from .eig import CanalDiseno, comparar_disenos_eig, eig_experimento
from .incertidumbre_profunda import (
    cotas_simplex_contrato,
    evaluar_sin_W,
    frontera_binaria_contrato,
)
from .primitivas import (
    NU_VEROSIM,
    delta,
    delta_batch,
    entropia_bits,
    evalua_terminal,
    log_t_batch,
    log_verosimilitud_t,
    normaliza_batch,
    normaliza_pesos,
    sortea_estados_crn,
)
from .sin_modelo import (
    calibrar_factor_sin_modelo,
    evaluar_sin_modelo,
    umbral_sin_modelo_dominio,
)

__all__ = [
    "ALCANCES_VALIDOS",
    "MODOS_FUENTE_COMPARTIDA",
    "NU_VEROSIM",
    "CanalDiseno",
    "CanalObservacion",
    "ErrorCanalesNoOrtogonales",
    "actualizar_pesos_canales",
    "auditar_canales",
    "calibrar_factor_sin_modelo",
    "comparar_disenos_eig",
    "cotas_simplex_contrato",
    "delta",
    "delta_batch",
    "eig_experimento",
    "entropia_bits",
    "evalua_terminal",
    "evaluar_sin_W",
    "evaluar_sin_modelo",
    "frontera_binaria_contrato",
    "log_t_batch",
    "log_verosimilitud_t",
    "normaliza_batch",
    "normaliza_pesos",
    "sortea_estados_crn",
    "umbral_sin_modelo_dominio",
    "verificar_identificabilidad_empirica",
]
