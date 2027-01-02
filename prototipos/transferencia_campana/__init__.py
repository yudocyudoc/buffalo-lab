"""Adaptador P0 aislado para la campaña comercial de Custodio 01 (Buffalo_03 v0.3 §6).

Reutiliza directamente `evalua_terminal` y `delta` de `prototipos.contratacion.decidir`
sin modificar `prototipos/contratacion/` ni `prototipos/transferencia_abasto/`.
"""

from .economia import (
    FUNCIONES_REUTILIZADAS_V1_2,
    calcular_J_flujos_fisicos,
    evaluar_tripleta_puntual_con_decidir,
    identidad_condicional_delta_J,
    verificar_bloqueo_economico,
)
from .esquema import (
    ACCIONES_TRIPLETA,
    INSUMOS,
    ErrorValidacionP0,
    cargar_economia,
    cargar_escenarios,
    validar_y_resumir_trayectorias,
)
from .evaluador import DATOS_HITO2_DIR, evaluar_p0

__all__ = [
    "ACCIONES_TRIPLETA",
    "DATOS_HITO2_DIR",
    "ErrorValidacionP0",
    "FUNCIONES_REUTILIZADAS_V1_2",
    "INSUMOS",
    "calcular_J_flujos_fisicos",
    "cargar_economia",
    "cargar_escenarios",
    "evaluar_p0",
    "evaluar_tripleta_puntual_con_decidir",
    "identidad_condicional_delta_J",
    "validar_y_resumir_trayectorias",
    "verificar_bloqueo_economico",
]
