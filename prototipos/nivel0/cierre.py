"""Qué se afirma del sistema, en qué se apoya, qué lo invalida, y por qué se deja de investigar.

La tabla sale de los supuestos y mediciones que sostienen cada afirmación; nada se llena a mano. No hay porcentaje de
confianza ni gobierna la investigación: para seguir se pregunta si algún resultado cambiaría la respuesta y vale lo que
cuesta. Las explicaciones se buscan con hasta una falla más que las que están en pie, y se suponen flujos constantes, como
en todo el nivel 0. Ese límite se dice en la respuesta: no haber encontrado otra no es lo mismo que no haberla buscado.

Tres preguntas distintas, que no se mezclan: cuántas fallas invalidan una afirmación (se cuenta), qué tan plausibles son
(ningún dato lo dice) y qué pasa si nos equivocamos (se sabe qué cambiaría, no cuánto costaría).
"""
from itertools import combinations

from .nucleo import CONSTANTES, DESVIO, ENTRA, SALE, _separados
from .relato import contar

SI, NO, AGUANTA, SIN_DECIDIR = "sí", "no", "aguanta una falla más", "todavía no se puede decidir"
SE_TAPAN = "dos cambios a la vez en el mismo flujo que se taparan justo"
# El caso trae el precio de medir y de actuar. No trae qué tan seguido falla cada cosa, si varias comparten una causa, ni
# cuánto cuesta equivocarse. Contar fallas no contesta ninguna de las tres.
PLAUSIBILIDAD, COSTO = "desconocida", "desconocido"


def afirmaciones(i, objetivo):
    """Una fila por afirmación: {afirmacion, estado, para_actuar, para_explicar, invalida, consecuencia}.

    Hace falta para actuar si, siempre que fuera falsa, dejaría de estar asegurado que la acción elegida cumple (o que
    ninguna cumple). Para explicar, si pudiera ser falsa: entonces habría pasado otra cosa. Las dos, con hasta una falla más.
    Qué la invalida se busca sin ese límite, y la consecuencia es la de esas historias, las que piden menos fallas."""
    if i.sin_pieza():
        return []
    en_pie, segura, filas = i.explicaciones(), _segura(i, objetivo), []
    # Una falla más es otra explicación, o cualquiera de las que están en pie con un supuesto menos.
    mundos = [*en_pie, *i.alternativas(), *(e | {s} for e in en_pie for s in sorted(i.supuestos - e - {CONSTANTES}))]
    decidido = all(map(segura, en_pie))
    lo_demas = lambda sigue: _invalida(i, sigue, segura if decidido else None)
    for q, k in _cantidades(i):
        expresion, supone = i._cantidad(q, tramo=k)
        for valor in _valores(i, q, k):
            se_sigue = lambda w: supone <= i.supuestos - w and i._rango(expresion, i.supuestos - w) == (valor, valor)
            falsa = [w for w in mundos if not se_sigue(w)]
            filas.append({"afirmacion": _nombre(i, q, k, valor), "estado": _estado(i, q, k, se_sigue, en_pie),
                          "para_actuar": SIN_DECIDIR if not decidido else AGUANTA if not falsa else NO if any(map(segura, falsa)) else SI,
                          "para_explicar": SI if falsa else AGUANTA, **lo_demas(lambda c: se_sigue(i.supuestos - c))})
    for s in sorted({s for e in en_pie for s in e if s in i.origenes and not s.startswith("«")}):
        (q, k), donde = i.origenes[s], [e for e in en_pie if s in e]
        filas.append({"afirmacion": f"{_quien(i, k)} movió «{q}» (tramo {k + 1})", "estado": _cuantas(donde, en_pie) or "deducida",
                      "para_actuar": NO if decidido else SIN_DECIDIR, "para_explicar": SI,
                      **lo_demas(lambda c: i._imposible(c | {s}))})
    return filas


def _invalida(i, sigue, segura):
    """Las historias con menos fallas en que deja de ser cierto, y si en ellas la acción elegida sigue asegurada."""
    fallas, casos = _menos_fallas(i, sigue)
    si = [segura(w) for w in casos] if segura else None
    return {"invalida": {"fallas_mas": fallas, "con": _en_palabras(i, casos if fallas else (), casos), "plausibilidad": PLAUSIBILIDAD},
            "consecuencia": {"explicacion": "cambia", "costo": COSTO,
                             "intervencion": "sin decidir" if si is None else "no cambia" if all(si) else "podría cambiar" if any(si) else "cambia"}}


def _menos_fallas(i, sigue, yo=None):
    """(cuántas fallas más que la explicación preferida, en qué historias). Cero si ya es falso en una que está en pie.

    `yo` es la investigación con una acción puesta: entonces también se cuentan las fallas que habría al aplicarla."""
    yo, en_pie = yo or i, i.explicaciones()
    if ya := [e for e in en_pie if not sigue(yo.supuestos - e)]:
        return 0, ya
    casos = next(yo._formas({CONSTANTES}, lambda c: i._imposible(c & i.supuestos) or sigue(c)), [])
    return (len(casos[0]) - min(map(len, en_pie)) if casos else None), casos


def _en_palabras(yo, sobre, casos):
    """Solo lo que se agrega a una explicación en pie; si no se agrega a ninguna, la historia entera."""
    textos = []
    for w in casos:
        base = max((e for e in yo.explicaciones() if e < w), key=len, default=None) if sobre else None
        textos.append(contar(yo, w, w - base) if base is not None else ("otra historia: " if sobre else "") + contar(yo, w))
    return sorted(dict.fromkeys(textos), key=lambda t: t.startswith("otra historia"))


def recomendacion(i, objetivo):
    """La fila de la acción elegida, o de que ninguna cumple. None si todavía no se puede afirmar ninguna de las dos.

    Que una acción cumpla también se apoya en lo que pase al aplicarla. Por eso se cuenta aparte cuántas fallas harían falta
    solo en lo que ya ocurrió."""
    if i.sin_pieza() or not all(map(_segura(i, objetivo), i.explicaciones())):
        return None
    elegidas = i.decidir(objetivo).acciones[:1]
    segura = _segura(i, objetivo)
    ocurrido, casos = _menos_fallas(i, lambda c: segura(i.supuestos - c))
    if not elegidas:
        return {"afirmacion": "ninguna acción de la lista cumple el objetivo", "estado": "condicionada",
                "invalida": {"fallas_mas": ocurrido, "con": _en_palabras(i, casos, casos), "plausibilidad": PLAUSIBILIDAD},
                "consecuencia": {"objetivo": "alguna acción podría cumplirlo", "costo": COSTO}}
    yo, condiciones = i._condiciones(elegidas[0], objetivo)
    fallas, casos = _menos_fallas(i, lambda c: yo._cumple(condiciones, yo.supuestos - c) is True, yo)
    return {"afirmacion": f"«{elegidas[0]}» cumple el objetivo", "estado": "condicionada",
            "invalida": {"fallas_mas": fallas, "con": _en_palabras(yo, casos, casos), "fallas_mas_en_lo_ya_ocurrido": ocurrido, "plausibilidad": PLAUSIBILIDAD},
            "consecuencia": {"objetivo": "podría no cumplirse", "costo": COSTO}}


def _cantidades(i):
    """El estado de hoy, y lo que cada explicación dice que cambió antes."""
    ahora = len(i.tramos) - 1
    lista = [(i.sistema.acumulacion, ahora), ("balance", ahora), *((q, ahora) for q in i.sistema.flujos)]
    if ahora and i.tramos[ahora][1].toca:
        lista.append(("efecto total", ahora))
    for e in i.explicaciones():
        lista += [i.origenes[s] for s in sorted(e) if s in i.origenes]
    return list(dict.fromkeys(lista))


def _valores(i, q, k):
    rangos = [i._rango_en(i._cantidad(q, tramo=k), e) for e in i.explicaciones()]
    return [v for v in sorted({a for a, b in rangos if a == b and a is not None}) if v or q not in (ENTRA, SALE, DESVIO)]


def _quien(i, k):
    return "deshacer la intervención" if k in i.deshace_a else "la intervención"


def _nombre(i, q, k, valor):
    if q == "balance":
        return f"el balance es {valor}"
    if q == "efecto total":
        return f"{_quien(i, k)} cambió el balance en {valor} (tramo {k + 1})"
    return f"«{q}» es {valor}" if k == len(i.tramos) - 1 else f"«{q}» fue {valor} (tramo {k + 1})"


def _cuantas(donde, en_pie):
    return f"en {len(donde)} de {len(en_pie)} explicaciones" if len(donde) < len(en_pie) else ""


def _estado(i, q, k, se_sigue, en_pie):
    if parcial := _cuantas([e for e in en_pie if se_sigue(e)], en_pie):
        return parcial
    suyas = {f"la medición {n} («{q}») es exacta" for n, (que, j, _, _) in enumerate(i.medidas, 1) if (que, j) == (q, k)}
    if suyas and se_sigue(i.supuestos - suyas - {CONSTANTES}):
        return "medida"
    depende = sorted({s for e in en_pie for s in i.supuestos - e - {CONSTANTES} if not se_sigue(e | {s})})
    return "deducida; " + (f"depende de: {'; '.join(depende)}" if depende else "se sostiene aunque falle cualquiera de sus supuestos")


def _segura(i, objetivo):
    """¿Está asegurado, en una explicación, que la acción elegida cumple? Si no hay ninguna elegida, ¿que ninguna cumple?"""
    elegidas = i.decidir(objetivo).acciones[:1]
    armadas = [i._condiciones(n, objetivo) for n in elegidas or i.sistema.acciones]
    return lambda w: all(yo._cumple(c, w) is bool(elegidas) for yo, c in armadas)


def cierre(i, objetivo):
    """{«actuar» y «explicar»: {razones: por qué se puede parar, pendiente: lo que todavía cambiaría la respuesta}}.

    Para explicar dice además qué casualidades se da por supuesto que no ocurrieron, con cuántas fallas más pide cada una, y
    hasta dónde se buscaron otras explicaciones."""
    if i.sin_pieza():
        return {p: {"razones": ["insuficiencia estructural"], "pendiente": None} for p in ("actuar", "explicar")}
    explicar = _cerrar_explicar(i)
    if explicar["razones"] and i.quedan_mas():         # si aún queda algo que probar, no haber buscado más no es razón para parar
        explicar["razones"].append("límite computacional")
    return {"actuar": _cerrar_actuar(i, objetivo),
            "explicar": {**explicar, "supone": _supone(i),
                         "busqueda": {"hasta_fallas_mas": 1, "encontradas": len(i.alternativas()),
                                      "mas_alla": "hay otras, sin examinar" if i.quedan_mas() else "ninguna otra forma mínima de cuadrar"}}}


def _supone(i):
    ultima = len(i.tramos) - 1
    casualidades = [{"que_no_paso": contar(i, e), "fallas_mas": n, "efecto_total": i._efecto_en(e, ultima, True)} for e, n in i.coincidencias().items()]
    # Que un cambio tape justo a otro en el mismo flujo no deja rastro: siempre cuadra, y entonces no se sabe cuánto hizo ella.
    return casualidades + [{"que_no_paso": SE_TAPAN, "fallas_mas": 2}] * any(a.toca for _, a in i.tramos[1:])


def _precio(i, plan):
    return {"medir": sorted(plan), "costo": sum(i.sistema.costos[q] for q in plan)}


def _cerrar_actuar(i, objetivo):
    d = i.decidir(objetivo)
    if d.medir:
        return {"razones": [], "pendiente": _precio(i, d.medir[0])}
    if not all(map(_segura(i, objetivo), i.explicaciones())):       # alguna podría cumplir y medir no lo aclara
        podrian = [n for n in i.sistema.acciones if any(yo._cumple(c, e) is not False for yo, c in [i._condiciones(n, objetivo)] for e in i.explicaciones())]
        return {"razones": ["indistinguibilidad"], "pendiente": None, "podrian_cumplir": podrian}
    razones = ["suficiencia"] + ["robustez"] * (len(i.explicaciones()) > 1) + ["límite económico"] * d.medir_no_compensa
    return {"razones": razones, "pendiente": None}


def _cerrar_explicar(i):
    pares = list(combinations(i.explicaciones(), 2))
    if not pares:
        return {"razones": ["suficiencia"], "pendiente": None}
    midiendo = [p for p in pares if i._distingue(i.sistema.costos, *p)]
    marcas = {n: {e for e in combinations(m, 2) if _separados(m[e[0]], m[e[1]])} for n, m in i.que_probar().items()}
    probando = {frozenset(p) for ps in marcas.values() for p in ps}
    nunca = [p for p in pares if p not in midiendo and frozenset(p) not in probando]
    # Si cuentan hechos distintos, otro instrumento o una medición hecha a tiempo los habría separado.
    a_destiempo = any(i._que_cambio(a) != i._que_cambio(b) for a, b in nunca)
    razones = ["indistinguibilidad"] * bool(nunca) + ["límite material"] * a_destiempo
    if midiendo:
        pendiente = _precio(i, (i.que_medir(causa=True) or i.que_medir(causa=True, lo_que_se_pueda=True))[0])
    else:
        acciones = i._mas_baratas([n for n, ps in marcas.items() if ps])
        pendiente = {"probar": acciones, "costo": i.sistema.acciones[acciones[0]].costo} if acciones else None
    return {"razones": razones, "pendiente": pendiente}
