"""¿Lo que varió es un cambio o cabe en la fluctuación propia de este negocio?

Un negocio tranquilo y otro que va por rachas no se comparan con la misma vara. Aquí la fluctuación se describe con
dos números que salen de sus propias semanas: cuánto se mueve y cuánto se parece una semana a la anterior (`phi`).
Se simulan negocios que fluctúan igual y en los que nada cambió, y se cuenta cuántos muestran por azar algo tan
marcado como lo observado. Con poca historia `phi` queda mal determinado: se prueban todos los valores que las
semanas admiten y se exige que la conclusión valga en todos.

Solo responde si algo cambió respecto a la fluctuación habitual. Que falte historia para eso no detiene lo demás.
"""
from functools import lru_cache

import numpy as np

P_AZAR = 0.01                                       # la misma exigencia que el resto de la cuenta
PHI = np.array([0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95])
CAIDA = 1.92                                        # logverosimilitud que separa los phi admitidos de los que no (95 %)
BORDE, TRAMO_MAX = 2, 13                            # semanas, como en `cuenta`
TRANSICIONES = (0, 4, 8, 12)                        # semanas que tarda en completarse un cambio que sigue
SUELTA = 3                                          # veces lo que se mueve de una semana a otra
HISTORIAS = (26, 39, 52, 78, 104)                   # semanas totales con las que se pregunta si alcanzaría
SE_VERIA = 0.8
# Solo para esta pregunta: con menos semanas, unas cuantas malas pasan por cambio hasta en 1 de cada 7 negocios. No es un
# requisito de Buffalo: otra pregunta, como si la caja se satura, puede responderse con observaciones de unos días.
MINIMAS = 20


def formas(n):
    """Cambios que se buscan: (desde, hasta, transición). De golpe o graduales si siguen; de golpe si terminan."""
    a = range(BORDE, n - BORDE + 1)
    return [(i, n, r) for r in TRANSICIONES for i in a if i + r <= n] + \
           [(i, j, 0) for i in a for j in a if BORDE <= j - i <= TRAMO_MAX]


def _perfil(forma, n):
    a, b, r = forma
    x = np.zeros(n)
    x[a:b] = np.minimum((np.arange(b - a) + 1) / (r + 1), 1)
    return x


def _sin_memoria(x, f):
    """Quita a cada semana lo que hereda de la anterior; así los errores quedan independientes."""
    return np.concatenate([x[..., :1] * np.sqrt(1 - f * f), x[..., 1:] - f * x[..., :-1]], -1)


@lru_cache(None)
def _preparar(n):
    F = formas(n)
    X = np.array([_perfil(q, n) for q in F])
    partes = []
    for f in PHI:
        nivel = _sin_memoria(np.ones(n), f)
        nivel /= np.sqrt(nivel @ nivel)
        d = _sin_memoria(X, f)
        d -= (d @ nivel)[:, None] * nivel
        largo = np.sqrt((d * d).sum(1))
        partes.append((nivel, d / largo[:, None], largo))
    return F, partes


def _sin_semanas_sueltas(Z):
    """Una semana que se aparta mucho de la anterior y de la siguiente es un tropiezo, no otro comportamiento: toma el
    valor central de las tres. Dos semanas malas seguidas se conservan."""
    M = np.concatenate([Z[:, 2:3], Z, Z[:, -3:-2]], 1)
    M = np.median(np.stack([M[:, :-2], M[:, 1:-1], M[:, 2:]]), 0)
    d = np.abs(Z - M)
    return np.where(d > SUELTA * 1.4826 * np.median(np.abs(Z[:, 1:] - Z[:, :-1]), 1)[:, None] / np.sqrt(2), M, Z)


def _contrastar(Z):
    """Para cada serie de Z (series, semanas): ventaja del mejor cambio frente a ninguno, y su ajuste por phi."""
    Z = _sin_semanas_sueltas(Z)
    n = Z.shape[1]
    F, partes = _preparar(n)
    L0, L1, cual, tam, disp = [], [], [], [], []
    for f, (nivel, D, largo) in zip(PHI, partes):
        e = _sin_memoria(Z, f)
        e = e - (e @ nivel)[:, None] * nivel
        g = e @ D.T
        k = np.abs(g).argmax(1)
        m = g[np.arange(len(Z)), k]
        s0 = (e * e).sum(1)
        s1 = np.maximum(s0 - m ** 2, 1e-12)
        c = .5 * np.log(1 - f * f)
        L0.append(c - n / 2 * np.log(np.maximum(s0, 1e-12)))
        L1.append(c - n / 2 * np.log(s1))
        cual.append(k), tam.append(m / largo[k]), disp.append(np.sqrt(s1 / n / (1 - f * f)))
    L0, L1 = np.array(L0), np.array(L1)
    return 2 * (L1.max(0) - L0.max(0)), L1, np.array(cual), np.array(tam), np.array(disp)


def fluctuar(rng, series, n, phi):
    """Semanas de negocios en los que nada cambia, con desviación típica 1."""
    z = np.empty((series, n))
    z[:, 0] = rng.standard_normal(series)
    for t in range(1, n):
        z[:, t] = phi * z[:, t - 1] + np.sqrt(1 - phi * phi) * rng.standard_normal(series)
    return z


@lru_cache(None)
def _sin_cambio(n, series=4000):
    """Ventajas que da el azar, para cada phi. No depende de cuánto se mueva el negocio: la ventaja no tiene escala."""
    rng = np.random.default_rng(1)
    return np.sort([_contrastar(fluctuar(rng, series, n, f))[0] for f in PHI], 1)


def azar(Z):
    """Probabilidad más desfavorable, entre los phi admitidos, de ver por azar algo tan marcado."""
    ventaja, L1, *resto = _contrastar(Z)
    N = _sin_cambio(Z.shape[1])
    p = np.array([1 + N.shape[1] - np.searchsorted(q, ventaja) for q in N]) / (1 + N.shape[1])
    return np.where(L1 >= L1.max(0) - CAIDA, p, 0).max(0), L1, *resto


def _bastaria(forma, veces, phi, n, series):
    """Primera historia con la que un cambio así se distinguiría 8 de cada 10 veces, añadiendo semanas anteriores."""
    a, b, r = forma
    rng = np.random.default_rng(2)
    for total in (h for h in HISTORIAS if h > n):
        mas = total - n
        Z = fluctuar(rng, series, total, phi) + veces * _perfil((a + mas, b + mas, r), total)
        if (azar(Z)[0] <= P_AZAR).mean() >= SE_VERIA:
            return total
    return None


def comparar(z, series=200):
    """Semanas de un negocio (sin las que no tienen datos) contra su propia fluctuación.

    `veredicto`: «cambio»; «falta historia», si con más semanas anteriores un cambio así podría distinguirse; o
    «fluctuación», si ni con dos años se distinguiría de lo que este negocio hace siempre. Como el parecido entre
    semanas se conoce mal, la historia necesaria va en un rango: con el menor parecido admitido y con el mayor."""
    n = len(z)
    p, L1, cual, tam, disp = (q[..., 0] for q in azar(np.asarray(z, float)[None]))
    i, admite = int(L1.argmax()), np.flatnonzero(L1 >= L1.max() - CAIDA)
    out = {"azar": round(float(p), 4), "se_mueve": round(float(disp[i]), 3), "parecido": float(PHI[i]),
           "parecido_entre": [float(PHI[admite[0]]), float(PHI[admite[-1]])], "semanas": n}
    if p <= P_AZAR:
        # muy marcado; con muy pocas semanas, unas cuantas malas podrían dar lo mismo
        return {"veredicto": "cambio", **out} if n >= MINIMAS else {"veredicto": "falta historia", **out, "semanas_necesarias": [HISTORIAS[0]] * 2}
    F = formas(n)
    h = [_bastaria(F[cual[k]], tam[k] / max(disp[k], 1e-9), PHI[k], n, series) for k in sorted({int(admite[0]), i, int(admite[-1])})]
    if not any(h):
        return {"veredicto": "fluctuación", **out}
    return {"veredicto": "falta historia", **out, "semanas_necesarias": [min(q for q in h if q), max(h) if all(h) else None]}
