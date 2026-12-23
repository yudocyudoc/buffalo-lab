"""Qué valores puede tomar una cantidad si se cumplen unas ecuaciones y otras cantidades no son negativas.

Una expresión es un diccionario {variable: coeficiente}, con la constante en la clave "". Los números son enteros o fracciones exactas, nunca decimales.
"""
from fractions import Fraction


def suma(*terminos):
    """suma((2, a), (-1, b)) = 2a - b."""
    total = {}
    for factor, expresion in terminos:
        for v, c in expresion.items():
            total[v] = total.get(v, 0) + factor * c
    return {v: c for v, c in total.items() if c}


def _inverso(c):
    c = c if c in (1, -1) else Fraction(1) / c
    return c.numerator if c.denominator == 1 else c


def _sustituir(expresion, despejes):
    for v, valor in despejes:
        if v in expresion:
            expresion = suma((1, {k: c for k, c in expresion.items() if k != v}), (expresion[v], valor))
    return expresion


def despejar(ecuaciones):
    """Cada ecuación (expresión = 0) despeja una variable. None si se contradicen entre sí."""
    despejes = []
    for e in ecuaciones:
        e = _sustituir(e, despejes)
        v = next((k for k in e if k), None)
        if v is not None:
            despejes.append((v, suma((-_inverso(e[v]), {k: c for k, c in e.items() if k != v}))))
        elif e:
            return None
    return despejes


def determinada(expresion, ecuaciones):
    """¿Queda fijada por estas ecuaciones, valgan lo que valgan sus constantes? (Lo que aportaría una medición futura.)"""
    sin_constante = [{v: c for v, c in e.items() if v} for e in ecuaciones]
    return not any(_sustituir(expresion, despejar(sin_constante)).keys() - {""})


def _eliminar(v, desigualdades):
    """Fourier-Motzkin: las mismas restricciones, ya sin la variable v."""
    suben, bajan, quedan = [], [], []
    for d in desigualdades:
        (suben if d.get(v, 0) > 0 else bajan if d.get(v, 0) < 0 else quedan).append(d)
    return quedan + [suma((-b[v], s), (s[v], b)) for s in suben for b in bajan]


def _simplificar(desigualdades):
    """De las que dicen lo mismo con distinta constante, la más estricta. None si alguna es imposible."""
    unicas = {}
    for d in desigualdades:
        variables = sorted(v for v in d if v)
        if not variables:
            if d.get("", 0) < 0:
                return None
            continue
        d = suma((abs(_inverso(d[variables[0]])), d))
        clave = tuple((v, d[v]) for v in variables)
        if clave not in unicas or d.get("", 0) < unicas[clave].get("", 0):
            unicas[clave] = d
    return list(unicas.values())


def rango(expresion, ecuaciones, no_negativas):
    """(mínimo, máximo) de la expresión; None en un extremo si no tiene tope. None si nada cumple todo a la vez."""
    despejes = despejar(ecuaciones)
    if despejes is None:
        return None
    z = _sustituir(expresion, despejes)
    if z.keys() - {""}:                     # aún depende de algo: se le da nombre propio y se despeja una de sus variables
        despejes += despejar([suma((1, z), (-1, {"valor buscado": 1}))])
        z = {"valor buscado": 1}
    resto = _simplificar(_sustituir(d, despejes) for d in no_negativas)
    while resto is not None:
        variables = {v for d in resto for v in d if v} - {"valor buscado"}
        if not variables:
            break
        def trabajo(v):
            return sum(d.get(v, 0) > 0 for d in resto) * sum(d.get(v, 0) < 0 for d in resto), v
        resto = _simplificar(_eliminar(min(variables, key=trabajo), resto))
    if resto is None:
        return None
    if z.keys() <= {""}:
        return z.get("", Fraction(0)), z.get("", Fraction(0))
    minimos = [Fraction(-d.get("", 0)) / d["valor buscado"] for d in resto if d["valor buscado"] > 0]
    maximos = [Fraction(-d.get("", 0)) / d["valor buscado"] for d in resto if d["valor buscado"] < 0]
    bajo, alto = max(minimos, default=None), min(maximos, default=None)
    return None if None not in (bajo, alto) and bajo > alto else (bajo, alto)
