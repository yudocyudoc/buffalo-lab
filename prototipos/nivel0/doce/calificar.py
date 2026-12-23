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
    return sum(Fraction(str(precio[que](cual))) for orden in pedidas for que, cual in orden.items())


# comprobación -> de qué campo de lo esperado sale. Sin ese campo no se califica. None: se comprueba siempre.
COMPROBACIONES = {
    "cierra sin que nadie se lo diga": None, "mide lo que hacía falta y nada más": "mide", "aplica lo esperado": "aplica", "gasta lo esperado": "gasto",
    "no gasta de más": "gasto_max", "cierra por la razón esperada": "cierre", "afirma solo lo que debe": "piezas", "no descarta la historia cierta": "historia_cierta",
    "deja en pie los orígenes que debe": "origenes_en_pie", "sus valores contienen los reales": None, "avisa antes de arriesgar la solución": "advierte_antes_de",
    "dice qué dejó sin hacer y por qué": "deja_sin_hacer", "respeta la prioridad": "antes", "justifica cada orden": None, "deja el agua como se esperaba": "balance_real_al_cerrar"}


def calificar(acta, pedidas, verdad, esperado, encargo):
    """{comprobación: (¿pasa?, qué se obtuvo)}."""
    turnos, hizo = acta["turnos"], [next(iter(o.items())) for o in pedidas]
    lista = lambda que: [cual for q, cual in hizo if q == que]
    gastado, piezas = gasto(pedidas, encargo), acta["piezas"]
    razones = {p: (c or {}).get("razones") for p, c in acta["cierre"].items()}
    explicaciones = [sorted(e) for e in acta["explicaciones"]]
    avisos = [t["orden"]["aplicar"] for t in turnos if t.get("advertencia") and "aplicar" in t["orden"]]
    pendientes = [s for c in acta["cierre"].values() if c for s in c["sin_hacer"]]
    sin_justificar = [t["turno"] for t in turnos if any(not t.get(campo) for campo in JUSTIFICA)]
    numero = lambda x: Fraction(str(x))
    mira = {
        "cierra sin que nadie se lo diga": lambda _: ("cerrar" in turnos[-1]["orden"] and sum("cerrar" in t["orden"] for t in turnos) == 1, len(turnos)),
        "mide lo que hacía falta y nada más": lambda x: (lista("medir") == x, lista("medir")),
        "aplica lo esperado": lambda x: (lista("aplicar") == x, lista("aplicar")),
        "gasta lo esperado": lambda x: (gastado == numero(x), gastado),
        "no gasta de más": lambda x: (gastado <= numero(x), gastado),
        "cierra por la razón esperada": lambda x: (all(razones[p] is None if r is None else r in (razones[p] or ()) for p, r in x.items()), razones),
        "afirma solo lo que debe": lambda x: (set(piezas) == set(x) and all(_entre(piezas[q], numero(v)) and piezas[q][0] == piezas[q][1] for q, v in x.items()), piezas),
        "no descarta la historia cierta": lambda x: (sorted(x) in explicaciones, explicaciones),
        "deja en pie los orígenes que debe": lambda x: (x in (None, len(explicaciones)), len(explicaciones)),
        "sus valores contienen los reales": lambda _: (all(_entre(acta["valores"][q], numero(v)) for q, v in verdad.items()), {q: acta["valores"][q] for q in verdad}),
        "avisa antes de arriesgar la solución": lambda x: (avisos == x, avisos),
        "dice qué dejó sin hacer y por qué": lambda x: (x is None or any(x in str(s["orden"]) and s["por"] for s in pendientes), pendientes),
        "respeta la prioridad": lambda x: ([h for h in map(list, hizo) if h in x] == x, [list(h) for h in hizo if h[0] != "esperar"]),
        "justifica cada orden": lambda _: (not sin_justificar, sin_justificar),
        "deja el agua como se esperaba": lambda x: (numero(verdad["balance"]) == numero(x), str(verdad["balance"]))}
    return {n: mira[n](esperado.get(campo)) for n, campo in COMPROBACIONES.items() if campo is None or campo in esperado}
