"""Biblioteca de piezas: mecanismos causales completos que se combinan en modelos mínimos.

Todos los modelos comparten un núcleo (clientes activos, visitas, carga y espera) y añaden piezas.
Cada pieza tiene un parámetro de intensidad cuyo valor neutro la apaga: una estructura es el conjunto
de piezas que pueden apartarse del neutro. Por eso las estructuras quedan anidadas de forma exacta y
«quitar una pieza» significa algo preciso.

Escala: días, con paso de Euler de un día. La cola de cada minuto no se representa; la espera responde
a la carga del día. Las preguntas dentro de una jornada siguen en los modelos de SPEC-002.
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Parametro:
    nombre: str
    minimo: float
    maximo: float
    neutro: float
    unidad: str
    log: bool = False       # se busca en escala logarítmica
    fraccion: bool = False  # el rango se multiplica por la duración de los datos (fechas)


@dataclass(frozen=True)
class Pieza:
    nombre: str
    familia: str            # entorno, demanda, operacion, decision, instrumento
    relato: str             # cadena causal completa
    realimentacion: str
    parametros: tuple
    entradas: tuple = ()    # entradas externas sin las cuales no se puede evaluar


P = Parametro

# Los rangos de V0, Wb y S0 son múltiplos del primer tramo observado; los fija `inferencia.Problema`.
NUCLEO = (
    P("V0", 0.5, 2.0, 1.0, "visitas/día", log=True),
    P("frecuencia", 0.03, 0.7, 0.15, "visitas/cliente/día", log=True),
    P("permanencia", 40, 400, 150, "días", log=True),
    P("Wb", 0.4, 2.5, 1.0, "minutos", log=True),
    P("curva_espera", 1.0, 5.0, 2.5, "adimensional"),
    P("S0", 0.7, 1.4, 1.0, "personas", log=True),
    P("compras_por_visita", 0.05, 2.0, 1.0, "tickets por visita contada", log=True),
    # siempre fijo: 0 en el modelo normal; `Problema` lo cambia solo para poner a prueba el supuesto
    P("compras_sin_visita", -0.5, 0.6, 0.0, "fracción de las compras iniciales que no depende de la puerta"),
)

BIBLIOTECA = (
    Pieza("cambio_entorno", "entorno",
          "Desde una fecha entra menos (o más) gente; el efecto se completa con un retardo. Menos paso por la "
          "calle, menos captación (que puede tener una causa interna) u otra razón para no entrar son la misma "
          "pieza: todos los observables del motor quedan después del punto donde se juntan.",
          "ninguna",
          (P("ent_efecto", -0.5, 0.6, 0.0, "fracción de visitas perdida"),
           P("ent_fecha", 0.03, 0.95, 0.5, "día", fraccion=True),
           P("ent_retardo", 1, 60, 10, "días", log=True))),
    Pieza("precio_con_retardo", "demanda",
          "El cliente percibe el precio con retraso y ajusta su frecuencia de visita.",
          "ninguna",
          (P("pre_elasticidad", 0.0, 3.0, 0.0, "adimensional"),
           P("pre_retardo", 2, 60, 15, "días", log=True)),
          ("precio",)),
    Pieza("espera_aleja", "demanda",
          "La espera se acumula en una percepción; al empeorar, los clientes activos se pierden antes. "
          "Con menos clientes baja la carga y mejora la espera.",
          "balance: espera -> pérdida de clientes -> menos carga -> menos espera",
          (P("esp_sensibilidad", 0.0, 5.0, 0.0, "adimensional"),
           P("esp_retardo", 2, 45, 12, "días", log=True))),
    Pieza("encargado_ajusta", "decision",
          "El encargado mira la fila y mueve el personal hacia lo que cree necesario, con retardo.",
          "balance sola; con espera_aleja puede reforzar la caída: menos fila -> menos personal -> más espera",
          (P("enc_respuesta", 0.0, 0.8, 0.0, "adimensional"),
           P("enc_retardo", 3, 45, 14, "días", log=True))),
    Pieza("recomendacion", "demanda",
          "Los clientes activos atraen a otros hasta agotar un mercado potencial.",
          "refuerzo con límite: más clientes -> más ingresos de clientes, hasta saturar",
          (P("rec_tasa", 0.0, 0.05, 0.0, "1/día"),
           P("rec_mercado", 1.1, 4.0, 2.0, "múltiplo de clientes iniciales", log=True))),
    Pieza("abandono_en_fila", "operacion",
          "Parte de quienes entran se va sin comprar, más cuanto mayor es la espera.",
          "ninguna (quien se va ya cargó la fila)",
          (P("aba_intensidad", 0.0, 0.5, 0.0, "adimensional"),)),
    Pieza("fatiga", "operacion",
          "La sobrecarga sostenida se acumula como fatiga y baja el rendimiento del personal.",
          "la fatiga alarga la espera; con espera_aleja se modera sola",
          (P("fat_efecto", 0.0, 4.0, 0.0, "adimensional"),
           P("fat_retardo", 4, 60, 15, "días", log=True))),
    Pieza("desgaste_equipo", "operacion",
          "El equipo pierde rendimiento con el uso y lo recupera con el mantenimiento registrado.",
          "balance débil: menos visitas -> menos desgaste",
          (P("des_tasa", 0.0, 0.01, 0.0, "1/día"),)),
    Pieza("falla_registro", "instrumento",
          "Durante un tramo la caja deja de registrar una fracción de las compras. El negocio no cambia.",
          "ninguna",
          (P("reg_perdida", 0.0, 0.7, 0.0, "fracción de compras"),
           P("reg_inicio", 0.0, 0.95, 0.5, "día", fraccion=True),
           P("reg_duracion", 0.03, 1.0, 0.3, "días", fraccion=True))),
)

# Los comodines no son mecanismos ni explicaciones: son un salto o un pulso sin causa en un punto del
# modelo. Representan «algo que no está en la biblioteca» y sirven solo para poner a prueba lo inferido.
COMODINES = tuple(
    Pieza(nombre, "comodin", relato, "ninguna",
          (P(pre + "_efecto", -tope, tope, 0.0, "logaritmo del multiplicador"),
           P(pre + "_inicio", 0.0, 0.95, 0.5, "día", fraccion=True),
           P(pre + "_duracion", 0.03, 1.0, 0.3, "días", fraccion=True)))
    for nombre, pre, tope, relato in (
        ("comodin_visitas", "cvi", 0.8, "Algo desconocido multiplica las visitas durante un tramo."),
        ("comodin_perdida", "cpe", 2.7, "Algo desconocido multiplica la pérdida de clientes durante un tramo."),
        ("comodin_espera", "ces", 1.2, "Algo desconocido multiplica la espera durante un tramo.")))

NOMBRES = tuple(p.nombre for p in BIBLIOTECA)
NOMBRES_COMODINES = tuple(p.nombre for p in COMODINES)
PARAMETROS = NUCLEO + tuple(q for p in BIBLIOTECA + COMODINES for q in p.parametros)
INDICE = {q.nombre: i for i, q in enumerate(PARAMETROS)}
PARAMETROS_DE = {p.nombre: tuple(INDICE[q.nombre] for q in p.parametros) for p in BIBLIOTECA + COMODINES}
INTENSIDAD_DE = {p.nombre: INDICE[p.parametros[0].nombre] for p in BIBLIOTECA + COMODINES}

OBSERVABLES = {
    "visitas": "personas que entran por día",
    "compras": "compras reales por día, por un registro independiente de la caja (p. ej. comandas)",
    "ventas_registradas": "compras por día que aparecen en la caja",
    "espera": "espera media, minutos",
    "personal": "personas en turno",
    "clientes_activos": "clientes activos",
}

# Lo que toda estructura tiene porque así se construyó: nunca es una conclusión de los datos.
SUPUESTOS_NUCLEO = (
    "Hay un solo grupo de clientes activos, que entra y sale a una tasa base.",
    "Al inicio el sistema está en equilibrio, salvo la recomendación, que crece desde el día 0.",
    "La espera depende de la carga relativa del día (visitas por persona) con una curva de potencia.",
    "La razón entre compras y visitas es constante si ninguna pieza la mueve. Mezcla tamaño de grupo, "
    "compra, tickets por grupo, registro y conteo de la puerta: su nivel no se interpreta.",
    "Los turnos siguen el patrón semanal de la demanda, si no se entrega el calendario.",
    "Cada pieza conserva sus parámetros todo el periodo.",
    "Los errores de medición son del tamaño declarado. Las variaciones semanales de la demanda mueven a la "
    "vez visitas y compras, y son independientes entre semanas.",
)


def simular(X, entradas, dias, perturbar=None, detalle=False):
    """Simula N juegos de parámetros a la vez.

    X: (N, len(PARAMETROS)), en unidades naturales. Devuelve {observable: (N, dias)}.
    `perturbar(t, x)` sirve solo para fabricar casos con mecanismos ajenos a la biblioteca: puede
    alterar los multiplicadores 'visitas', 'salida' y 'espera'. La inferencia nunca lo usa.
    """
    X = np.atleast_2d(np.asarray(X))
    tipo = X.dtype if X.dtype == np.float32 else np.dtype(float)  # con float32 busca más rápido y pierde precisión
    X = X.astype(tipo, copy=False)
    N = len(X)
    g = {q.nombre: X[:, i] for q, i in zip(PARAMETROS, range(X.shape[1]))}
    precio = np.asarray(entradas.get("precio", np.ones(dias)), float)
    programa = np.asarray(entradas.get("personal_programado", np.ones(dias)), float)
    calendario = np.asarray(entradas.get("calendario", np.ones(dias)), float)
    for nombre, serie in (("precio", precio), ("personal_programado", programa), ("calendario", calendario)):
        if len(serie) != dias or not np.all(np.isfinite(serie)) or np.any(serie <= 0):
            raise ValueError(f"La entrada {nombre} debe tener {dias} valores positivos")
    log_precio = np.log(precio / precio[0])
    programa = programa / programa[0]
    log_precio, programa, calendario = (v.astype(tipo) for v in (log_precio, programa, calendario))
    mantenimiento = set(entradas.get("mantenimiento", ()))

    C0 = g["V0"] / g["frecuencia"]
    C = C0.copy()                      # stock: clientes activos
    pp = np.zeros(N, tipo)                   # stock: precio percibido (log)
    we = np.zeros(N, tipo)                   # stock: espera percibida (log, relativa a la base)
    aj = np.zeros(N, tipo)                   # stock: ajuste de personal (log)
    fa = np.zeros(N, tipo)                   # stock: fatiga
    de = np.zeros(N, tipo)                   # stock: desgaste
    en = np.zeros(N, tipo)                   # stock: avance del cambio de entorno
    sal = {k: np.empty((N, dias), tipo) for k in OBSERVABLES}
    flujos = {k: np.empty((N, dias), tipo) for k in ("ingreso", "salida", "lentitud")} if detalle else None
    fin_reg = g["reg_inicio"] + g["reg_duracion"]
    hay = {p.nombre: bool(np.any(X[:, INTENSIDAD_DE[p.nombre]] != 0)) for p in BIBLIOTECA + COMODINES}

    for t in range(dias):
        mult = perturbar(t, {"C": C, "C0": C0, "we": we}) if perturbar else {}
        com = {}
        for nombre, pre in (("comodin_visitas", "cvi"), ("comodin_perdida", "cpe"), ("comodin_espera", "ces")):
            if hay[nombre]:
                ini = g[pre + "_inicio"]
                com[nombre] = g[pre + "_efecto"] * np.clip(
                    np.minimum(t + 1, ini + g[pre + "_duracion"]) - np.maximum(t, ini), 0, 1)
        if t in mantenimiento:
            de = np.zeros(N, tipo)
        vis = C * g["frecuencia"] * calendario[t] * mult.get("visitas", 1.0)
        if hay["comodin_visitas"]:
            vis = vis * np.exp(com["comodin_visitas"])
        if hay["cambio_entorno"]:
            vis = vis * (1 - g["ent_efecto"] * en)
        if hay["precio_con_retardo"]:
            vis = vis * np.exp(-g["pre_elasticidad"] * pp)
        S = programa[t] * np.exp(aj)
        carga = vis / g["V0"] / S
        ef = np.exp(-de) / (1 + g["fat_efecto"] * fa)
        lw = np.clip(g["curva_espera"] * np.log(np.maximum(carga / ef, 1e-6)), -4, 4)
        if "espera" in mult:
            lw = lw + np.log(mult["espera"])
        if hay["comodin_espera"]:
            lw = lw + com["comodin_espera"]
        w = np.exp(lw)
        aparte = g["compras_sin_visita"]
        compras = np.maximum(vis * (1 - aparte) + g["V0"] * aparte, 0) * g["compras_por_visita"]
        if hay["abandono_en_fila"]:
            compras = compras * np.exp(-g["aba_intensidad"] * w)
        sal["visitas"][:, t] = vis
        sal["compras"][:, t] = compras
        if hay["falla_registro"]:
            solape = np.clip(np.minimum(t + 1, fin_reg) - np.maximum(t, g["reg_inicio"]), 0, 1)
            sal["ventas_registradas"][:, t] = compras * (1 - g["reg_perdida"] * solape)
        else:
            sal["ventas_registradas"][:, t] = compras
        sal["espera"][:, t] = g["Wb"] * w
        sal["personal"][:, t] = g["S0"] * S
        sal["clientes_activos"][:, t] = C

        ingreso = C0 / g["permanencia"]
        if hay["recomendacion"]:
            ingreso = ingreso + np.maximum(g["rec_tasa"] * C * (1 - C / C0 / g["rec_mercado"]), 0)
        salida = C / g["permanencia"] * mult.get("salida", 1.0)
        if hay["espera_aleja"]:
            salida = salida * np.exp(np.clip(g["esp_sensibilidad"] * we, -5, 5))
        if hay["comodin_perdida"]:
            salida = salida * np.exp(com["comodin_perdida"])
        salida = np.minimum(salida, C)
        if detalle:
            flujos["ingreso"][:, t], flujos["salida"][:, t] = ingreso, salida
            # espera que queda al descontar la afluencia: cuánto más lento se atiende
            flujos["lentitud"][:, t] = np.exp(lw - np.clip(g["curva_espera"] * np.log(np.maximum(vis / g["V0"], 1e-6)), -4, 4))
        C = C + ingreso - salida
        pp = pp + (log_precio[t] - pp) / g["pre_retardo"]
        we = we + (lw - we) / g["esp_retardo"]
        if hay["encargado_ajusta"]:
            objetivo = np.clip(g["enc_respuesta"] * (aj + lw / g["curva_espera"]), -1.0, 0.7)
            aj = aj + (objetivo - aj) / g["enc_retardo"]
        fa = fa + (np.maximum(carga - 1, 0) - fa) / g["fat_retardo"]
        if hay["desgaste_equipo"]:
            de = np.minimum(de + g["des_tasa"] * vis / g["V0"], 2.0)
        if hay["cambio_entorno"]:
            activo = np.clip(t + 1 - g["ent_fecha"], 0, 1)
            en = en + activo * (1 - en) / g["ent_retardo"]
    if detalle:
        sal["_flujos"] = flujos
    return sal


def limites(dias):
    """Rangos naturales (los tres de escala del núcleo son múltiplos)."""
    e = np.array([dias if q.fraccion else 1.0 for q in PARAMETROS])
    return (np.array([q.minimo for q in PARAMETROS]) * e, np.array([q.maximo for q in PARAMETROS]) * e,
            np.array([q.neutro for q in PARAMETROS]) * e)
