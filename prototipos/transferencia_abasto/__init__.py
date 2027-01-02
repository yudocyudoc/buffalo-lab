"""Prueba de concepto: transferencia del contrato matemático v1.2 de Buffalo al caso C-02 (abasto en OpenModelica).

Separa explícitamente:
  - Bloque A: evaluación con evidencia real de SDSC / C-02 (sin valores inventados ni recomendación definitiva).
  - Bloque B: pruebas matemáticas controladas con valores hipotéticos explícitamente etiquetados.
"""

from .abasto_c02 import (
    DATOS_ECONOMICOS_FALTANTES,
    FUNCIONES_ACOPLADAS_CONTRATACION,
    FUNCIONES_REUTILIZADAS_SIN_CAMBIOS,
    METADATOS_CANALES_C02,
    analizar_sensibilidad_posteriores,
    auditar_admisibilidad_api,
    auditar_independencia_canales_c02,
    caracterizar_sin_modelo_inventario,
    cargar_datos_c02,
    describir_experimento_futuro_p3,
    inferir_contraste_enero_2025,
    inferir_rivales_historia_2024,
    politica_permitida_api,
    prueba_hipotetica_limite_riesgo_delta,
    prueba_hipotetica_venta_vs_ganancia,
    prueba_hipotetica_voi_crn,
    verificar_contrato_economico,
)

__all__ = [
    "DATOS_ECONOMICOS_FALTANTES",
    "FUNCIONES_ACOPLADAS_CONTRATACION",
    "FUNCIONES_REUTILIZADAS_SIN_CAMBIOS",
    "METADATOS_CANALES_C02",
    "analizar_sensibilidad_posteriores",
    "auditar_admisibilidad_api",
    "auditar_independencia_canales_c02",
    "caracterizar_sin_modelo_inventario",
    "cargar_datos_c02",
    "describir_experimento_futuro_p3",
    "inferir_contraste_enero_2025",
    "inferir_rivales_historia_2024",
    "politica_permitida_api",
    "prueba_hipotetica_limite_riesgo_delta",
    "prueba_hipotetica_venta_vs_ganancia",
    "prueba_hipotetica_voi_crn",
    "verificar_contrato_economico",
]
