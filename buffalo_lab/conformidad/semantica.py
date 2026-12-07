"""Semántica declarada en el contrato público del mundo (E0), escrita como referencia para las
pruebas de conformidad del motor.

No es el mundo sintético ni lo reproduce: no contiene mecanismos, parámetros ni datos reservados.
Solo codifica las reglas públicas de un minuto: primero la aceptación, después el servicio,
limitado por la capacidad y por los pedidos disponibles, y al final el conteo de pendientes al
cierre; cada jornada empieza sin pendientes.
"""


def simular_brazo(aceptados, capacidad):
    """Devuelve (entregados, pendientes_fin) por minuto. `capacidad` es una lista por minuto."""
    pendientes, entregados, cierre = 0.0, [], []
    for a, c in zip(aceptados, capacidad):
        disponibles = pendientes + a
        servidos = min(c, disponibles)
        pendientes = disponibles - servidos
        entregados.append(servidos)
        cierre.append(pendientes)
    return entregados, cierre


def metricas(entregados, cierre):
    return {
        "entregados_total": sum(entregados),
        "pendientes_final": cierre[-1],
        "pendientes_maximo": max(cierre),
    }
