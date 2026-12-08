"""Constantes del contrato público del mundo caf-411eee5c4607 (mundos/caf-411eee5c4607/publico).

Solo lo que el contrato declara públicamente: mecanismos candidatos, menú de intervenciones con su
costo, métricas y columnas de las entregas. Ningún parámetro, semilla ni resultado reservado.
"""

CASE_ID = "caf-411eee5c4607"

# Espacio de hipótesis declarado en E0 (sección 1 del contrato), no resultados.
MECANISMOS = ("MAQ", "PER")

# Menú de experimentos (sección 3): código -> costo abstracto en puntos.
MENU = {"REF": 0, "MAQ": 3, "PER": 1, "AMB": 4}
REFERENCIA = "REF"

# Métricas (sección 4): intervención menos referencia, en pedidos.
METRICAS = ("entregados_total", "pendientes_final", "pendientes_maximo")

# Columnas de las entregas (sección 2).
COLUMNAS = {
    "E1": ("jornada", "minuto", "pedidos_aceptados"),
    "E2": ("jornada", "minuto", "entregados", "pendientes_fin"),
}
