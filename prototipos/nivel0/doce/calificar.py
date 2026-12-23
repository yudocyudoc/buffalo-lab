"""Compara una investigación con lo que se esperaba de ella. No importa el núcleo ni a quien dirige.

El acta que entrega quien dirige:

    turnos: [{orden, pregunta, cambiaria: [{si, entonces}], costo: {dinero, minutos}, consecuencias, advertencia, respuesta}]
            una orden por turno; la última es {"cerrar": ...}
    cierre: {actuar, explicar}, cada uno {razones, sin_hacer: [{orden, por}]}, o null si no se preguntó
    valores: {cantidad: [mínimo, máximo]}; piezas: {pieza: [mínimo, máximo]}; explicaciones: [[supuestos retirados]]
"""
from fractions import Fraction

JUSTIFICA = ("pregunta", "cambiaria", "costo", "consecuencias")


def _entre(rango, valor):
    bajo, alto = (None if x is None else Fraction(str(x)) for x in rango)
    return (bajo is None or bajo <= valor) and (alto is None or valor <= alto)


def gasto(pedidas, encargo):
    """Se cuenta con lo que recibió el simulador, no con lo que dice el acta."""
    precio = {"medir": encargo["costos"].__getitem__, "aplicar": lambda a: encargo["acciones"][a]["costo"], "esperar": lambda _: 0}
    return sum(precio[que](cual) for orden in pedidas for que, cual in orden.items())


def calificar(acta, pedidas, verdad, esperado, encargo):
    """{comprobación: (¿pasa?, qué se obtuvo)}."""
    turnos, hizo = acta["turnos"], [next(iter(o.items())) for o in pedidas]
    lista = lambda que: [cual for q, cual in hizo if q == que]
    razones = {p: (c or {}).get("razones") for p, c in acta["cierre"].items()}
    explicaciones = [sorted(e) for e in acta["explicaciones"]]
    avisos = [t["orden"]["aplicar"] for t in turnos if t.get("advertencia") and "aplicar" in t["orden"]]
    pendientes = [s for c in acta["cierre"].values() if c for s in c["sin_hacer"]]
    sin_justificar = [t["turno"] for t in turnos if any(not t.get(campo) for campo in JUSTIFICA)]
    r = {"cierra sin que nadie se lo diga": ("cerrar" in turnos[-1]["orden"] and sum("cerrar" in t["orden"] for t in turnos) == 1, len(turnos)),
         "mide lo que hacía falta y nada más": (lista("medir") == esperado["mide"], lista("medir")),
         "aplica lo esperado": (lista("aplicar") == esperado["aplica"], lista("aplicar")),
         "gasta lo esperado": (gasto(pedidas, encargo) == esperado["gasto"], gasto(pedidas, encargo)),
         "cierra por la razón esperada": (all(razones[p] is None if r is None else r in (razones[p] or ()) for p, r in esperado["cierre"].items()), razones),
         "afirma solo lo que debe": (set(acta["piezas"]) == set(esperado["piezas"]) and all(_entre(acta["piezas"][q], v) and acta["piezas"][q][0] == acta["piezas"][q][1]
                                                                                          for q, v in esperado["piezas"].items()), acta["piezas"]),
         "no descarta la historia cierta": (sorted(esperado["historia_cierta"]) in explicaciones, explicaciones),
         "deja en pie los orígenes que debe": (esperado["origenes_en_pie"] in (None, len(explicaciones)), len(explicaciones)),
         "sus valores contienen los reales": (all(_entre(acta["valores"][q], v) for q, v in verdad.items()), {q: acta["valores"][q] for q in verdad}),
         "avisa antes de arriesgar la solución": (avisos == esperado["advierte_antes_de"], avisos),
         "dice qué dejó sin hacer y por qué": (esperado["deja_sin_hacer"] is None or any(esperado["deja_sin_hacer"] in str(s["orden"]) and s["por"] for s in pendientes), pendientes),
         "respeta la prioridad": (all(list(map(tuple, par)) == [h for h in hizo if list(h) in par][:2] for par in esperado["antes"]), [list(h) for h in hizo if h[0] != "esperar"]),
         "justifica cada orden": (not sin_justificar, sin_justificar),
         "deja el agua como se esperaba": (verdad["balance"] == esperado["balance_real_al_cerrar"], str(verdad["balance"]))}
    return r
