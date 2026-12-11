"""Expectativas de cobertura y aplicación de lemas; independientes del adaptador de Buffalo-Lab."""

from itertools import product


BRAZOS = ("referencia", "intervencion")
EQ = "contexto_comun.entradas_identicas_entre_brazos"
INI = "contexto_comun.estado_inicial_declarado"
PLAN = "perfiles_del_plan:plan-e2@1"


def universal(obligaciones, datos, relacion):
    """Cada obligación declara los operandos y su orden antes de inspeccionar los datos."""
    faltantes, refutaciones = [], []
    for clave, operandos in obligaciones.items():
        valores = [datos.get(celda) for celda in operandos]
        ausentes = [c for c, valor in zip(operandos, valores, strict=True) if valor is None]
        if ausentes:
            faltantes.append({"instancia": clave, "operandos": ausentes})
        elif not relacion(clave, valores):
            refutaciones.append({"instancia": clave, "operandos": operandos, "valores": valores})
    estado = ("inaplicable" if not obligaciones else "refutada" if refutaciones else
              "desconocida" if faltantes else "verificada")
    return {"estado": estado, "esperadas": len(obligaciones), "comprobadas": len(obligaciones) - len(faltantes),
            "faltantes": faltantes, "refutaciones": refutaciones}


def igualdad(jornadas, horizonte, datos):
    obligaciones = {(j, t): [(b, j, t, "a") for b in BRAZOS] for j, t in product(jornadas, range(horizonte))}
    return universal(obligaciones, datos, lambda _, v: v[0] == v[1])


def inicio(inicios, datos):
    obligaciones = {(b, j): [(b, j, 0, k) for k in ("a", "d", "q")] for b, j in inicios}
    def balance(grupo, v):
        a, d, q = v
        return 0 <= d <= inicios[grupo] + a and q == inicios[grupo] + a - d
    return universal(obligaciones, datos, balance)


def perfiles(grupos, horizonte, datos, catalogo):
    if not catalogo or any(len(p) != horizonte for p in catalogo):
        raise ValueError("Se requiere un plan legible de perfiles completos con el horizonte declarado")
    obligaciones = {(b, j): [(b, j, t, "a") for t in range(horizonte)] for b, j in grupos}
    return universal(obligaciones, datos, lambda _, v: tuple(v) in catalogo)


def permite(estado, declaracion):
    if declaracion not in ("asumida", "a_verificar"):
        raise ValueError(declaracion)
    if estado not in ("verificada", "desconocida", "refutada", "inaplicable"):
        raise ValueError(estado)
    return estado == "verificada" or (estado == "desconocida" and declaracion == "asumida")


# Diccionario revisado para las dos fichas materializadas en el protocolo histórico.
# Una premisa sobre cada inicio respecto de su propio valor no prueba igualdad entre brazos.
COMUN = "Igual estado inicial entre ambos brazos"
CODICIOSO = "Servicio codicioso"
CONSTANTE = "Capacidad constante en cada brazo durante la jornada"
MONOTONA = "La intervención no reduce la capacidad efectiva"
AUMENTO = "Aumento efectivo de capacidad bajo la intervención (holgura positiva)"


def aplicacion_formal(lema, alcance, hip_aumento="hip-per@2"):
    base = {(p, "familia") for p in (EQ, COMUN, CODICIOSO, CONSTANTE)}
    if lema == "G05":
        requeridas = base | {(MONOTONA, "familia")}
        via, agregado, objeto, direccion = "E3", "pendientes_final", "entregados_total", "necesaria"
    elif lema == "G06":
        requeridas = base | {(AUMENTO, (hip_aumento,))}
        via, agregado, objeto, direccion = "E4", "pendientes_maximo", "trayectorias", "suficiente"
    else:
        raise ValueError(lema)
    presentes = set()
    for p in alcance["premisas_requeridas"]:
        ambito = p["ambito"]
        presentes.add((p["premisa"], ambito if isinstance(ambito, str) else tuple(sorted(ambito["hipotesis"]))))
    predicado = {"brazo": "referencia", "agregado": agregado, "operador": ">", "valor": 0}
    return {"sin_vinculo_en_diccionario": sorted(requeridas - presentes, key=str),
            "predicado_concuerda": alcance["predicado"] == predicado,
            "direccion_concuerda": alcance["caracter"] == direccion,
            "conclusion_concuerda": alcance["conclusion"] == {"via": via, "objeto": objeto}}
