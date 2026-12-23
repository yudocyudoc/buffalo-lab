"""Cuenta rápida: qué cambió, cuándo y cuánto, sin simular nada y sin decir por qué.

Va antes del motor y se entrega junto a su resultado. Parte cada serie en un antes y un después, o en un tramo que
empieza y termina, y pregunta si barajar las semanas daría un salto igual. Eso basta para describir. Para llamarlo cambio de
comportamiento se compara con la fluctuación propia del negocio, que respeta sus rachas (`fluctuacion.py`).
"""
import numpy as np

from . import diario as di
from .fluctuacion import azar, comparar

P_AZAR = 0.01             # probabilidad de ver un salto así barajando semanas
MINIMO = 0.05             # por debajo no se informa: la deriva admitida (3 %) más el error de estimarla
FILA_MINIMO = 0.12        # lo que se tolera a la forma de la curva de espera
BORDE, SEMANAS_BORDE, TRAMO_MAX = 14, 2, 91
NOMBRE = {"tickets": "los tickets", "comandas": "las compras", "entradas": "las entradas",
          "tarjeta": "la parte de los tickets que se paga con tarjeta", "efectivo": "la parte de los tickets que se paga en efectivo",
          "registrado": "la parte de las compras que queda en caja", "conversion": "las compras por entrada"}


def _limpia(series, s, fuera, clima):
    """Serie diaria sin patrón semanal ni efecto medido de la lluvia. Las razones no los necesitan."""
    razon = {"registrado": ("tickets", "comandas"), "conversion": ("comandas" if "comandas" in series else "tickets", "entradas"),
             "tarjeta": ("cobros_tarjeta", "tickets"), "efectivo": ("cobros_efectivo", "tickets")}.get(s)
    if razon:
        num, den = di._num(series[razon[0]]), di._num(series[razon[1]])
    else:
        num = di._num(series[s])
        den = di.patron_semanal(num, fuera) * (clima["factor"] if clima else 1.0)
    num, den = num.copy(), np.asarray(den, float).copy()
    mal = ~(np.isfinite(num) & np.isfinite(den) & (den > 0))
    mal[list(fuera)] = True
    num[mal] = den[mal] = 0
    return num, den


def _cortes(n, borde, tramo_max):
    """Escalones [a, n) y tramos [a, b) que dejan `borde` a cada lado."""
    a = np.arange(borde, n - borde + 1)
    esc = np.column_stack([a, np.full(len(a), n)])
    i, j = np.meshgrid(a, a, indexing="ij")
    ok = (j - i >= borde) & (j - i <= tramo_max)
    return esc, np.column_stack([i[ok], j[ok]])


def _entre(Z, W, pares):
    """Suma de cuadrados que explica cada partición. Z: (series, tiempo); W: pesos."""
    cz, cw = (np.concatenate([np.zeros((len(q), 1)), np.cumsum(q, 1)], 1) for q in (Z * W, W))
    a, b = pares.T
    zi, wi = cz[:, b] - cz[:, a], cw[:, b] - cw[:, a]
    zt, wt = cz[:, -1:], cw[:, -1:]
    wo = wt - wi
    return np.where((wi > 0) & (wo > 0), zi ** 2 / np.maximum(wi, 1e-9) + (zt - zi) ** 2 / np.maximum(wo, 1e-9) - zt ** 2 / wt, 0)


def semanas(num, den):
    """Cada semana frente al promedio, su peso y si tiene datos suficientes. Nada si hay menos de 10 útiles."""
    n = len(num) // 7 * 7
    N, D = num[:n].reshape(-1, 7), den[:n].reshape(-1, 7)
    util = (D > 0).sum(1) > 3
    if util.sum() < 10:
        return None
    ws = np.where(util, D.sum(1), 0)
    zs = np.where(util, N.sum(1) / np.maximum(ws, 1e-9), 0)
    medio = N[util].sum() / ws.sum()
    return np.where(util, zs / medio - 1, 0), ws, util, medio


def cambio(num, den, semilla=0, vueltas=999):
    """Mejor cambio de una serie: fecha, tamaño e intervalos. `hay` dice si pasa del azar y del mínimo."""
    rng = np.random.default_rng(semilla)
    q = semanas(num, den)
    if q is None:
        return None
    zs, ws, util, medio = q
    esc, tra = _cortes(len(zs), SEMANAS_BORDE, TRAMO_MAX // 7)
    todos = np.concatenate([esc, tra])
    real = _entre(zs[None], ws[None], todos).max()
    k = np.flatnonzero(util)
    P = np.tile(np.arange(len(zs)), (vueltas, 1))
    P[:, k] = rng.permuted(np.tile(k, (vueltas, 1)), axis=1)
    p = (1 + (_entre(zs[P], ws[P], todos).max(1) >= real).sum()) / (vueltas + 1)
    # la fecha se busca por días
    z, w = np.where(den > 0, num / np.maximum(den, 1e-9) / medio - 1, 0), den
    mejor = None
    for forma, pares in zip(("sigue", "termina"), _cortes(len(z), BORDE, TRAMO_MAX)):
        g = _entre(z[None], w[None], pares)[0]
        resto = (w * (z - (w * z).sum() / w.sum()) ** 2).sum() - g
        costo = (w > 0).sum() * np.log(np.maximum(resto, 1e-12)) + (2 if forma == "sigue" else 3) * np.log((w > 0).sum())
        i = int(costo.argmin())
        if mejor is None or costo[i] < mejor[0]:
            # fechas que ajustan casi igual de bien
            cerca = pares[resto <= resto[i] * (1 + 3.84 / (w > 0).sum())]
            mejor = (costo[i], pares[i], cerca, forma)
    _, (a, b), cerca, forma = mejor
    dentro = np.zeros(len(z), bool)
    dentro[a:b] = True

    def razon(i, o):
        return num[i].sum() / max(den[i].sum(), 1e-9) / max(num[o].sum() / max(den[o].sum(), 1e-9), 1e-9) - 1
    sem = np.arange(len(z)) // 7
    gi, go = ([np.flatnonzero(m & (sem == s) & (den > 0)) for s in np.unique(sem[m & (den > 0)])] for m in (dentro, ~dentro))
    r = [razon(np.concatenate([gi[q] for q in rng.integers(0, len(gi), len(gi))]),
               np.concatenate([go[q] for q in rng.integers(0, len(go), len(go))])) for _ in range(300)]
    lo, hi = np.percentile(r, [2.5, 97.5])
    c = float(razon(dentro, ~dentro))
    # el cambio que queda al quitar la semana que más lo sostiene: una sola semana mala no es otro comportamiento
    queda = min((razon(np.concatenate(gi[:q] + gi[q + 1:]), np.concatenate(go)) * np.sign(c) for q in range(len(gi))), default=0) \
        if len(gi) > 1 else 0
    # lo que esta serie habría dejado ver, partida por la mitad
    ruido = float(np.sqrt(np.average((zs[util][1:] - zs[util][:-1]) ** 2) / 2))
    # barajar se queda corto con los cambios breves: de 26 semanas, tres muy bajas salen juntas por azar en 1 de cada 100
    hay = abs(c) >= MINIMO and lo * hi > 0 and (p <= P_AZAR or bool(azar(zs[None, util])[0][0] <= P_AZAR))
    return {"hay": bool(hay), **({"fluctuacion": comparar(zs[util])} if hay else {}), "cambio": round(c, 3), "entre": [round(float(lo), 3), round(float(hi), 3)],
            "desde": int(a), "desde_entre": [int(cerca[:, 0].min()), int(cerca[:, 0].max())],
            "hasta": None if forma == "sigue" else int(b - 1), "azar": round(float(p), 3),
            "dias": int(b - a), "sin_su_peor_semana": round(float(queda * np.sign(c)), 3),
            "se_habria_visto": round(max(MINIMO, 3.5 * ruido * 2 / np.sqrt(util.sum())), 3)}


def cuenta_rapida(series, fuera=()):
    """Un cambio por serie disponible, y la fila a igual afluencia. No atribuye causas."""
    hay = [s for s in ("tickets", "comandas", "entradas") if s in series]
    hay += ["registrado"] if {"tickets", "comandas"} <= set(series) else []
    hay += ["conversion"] if "entradas" in series else []
    hay += [s for s in ("tarjeta", "efectivo") if "cobros_" + s in series]
    clima = di.efecto_del_clima(series, fuera)
    out = {}
    for s in hay:
        c = cambio(*_limpia(series, s, fuera, clima))
        if c:
            out[s] = {"que": NOMBRE[s], **c}
    if "fila_por_carga" in series:
        guia = next((out[s] for s in ("entradas", "comandas", "tickets") if s in out and out[s]["hay"]), None)
        # sin una fecha que la guíe se compara la primera mitad con la segunda: un deterioro lento también se ve
        d, h = (guia["desde"], guia["hasta"]) if guia else (len(series["tickets"]) // 2, None)
        a = di.atencion(series, d, hasta=h)
        if a:
            out["fila"] = {"que": "la fila a igual afluencia", "hay": a["min"] > 1 and a["razon"] >= 1 + FILA_MINIMO,
                           "descarta_que_creciera": a["max"] < 1 + FILA_MINIMO, "cambio": round(a["razon"] - 1, 3),
                           "entre": [round(a["min"] - 1, 3), round(a["max"] - 1, 3)], "desde": d, "hasta": h}
    return out


def punto_de_partida(c):
    """Primer punto del recorrido donde se ve el cambio, si las series que lo rodean están medidas. No dice la causa."""
    if c.get("entradas", {}).get("hay"):
        return "entrar"
    if c.get("conversion", {}).get("hay") and "registrado" in c and not c["registrado"]["hay"]:
        return "entre entrar y comprar"
    if c.get("registrado", {}).get("hay"):
        return "registrar"
    return None


CLIMA = 0.15       # juicio de partida: por debajo, y sin el dato de lluvia, el clima podría bastar
SIN_CLIMA = "es del tamaño que puede causar la lluvia, y no se miró el clima"
SERIE_DE = {"gente_que_llega": "entradas", "gente_que_entra": "entradas", "registro_en_caja": "registrado", "ventas": "comandas",
            "espera": "fila", "pago_con_tarjeta": "tarjeta", "pago_en_efectivo": "efectivo"}


def observa(familia, c, con_clima):
    """¿Se ve directamente lo que afirma esta explicación? Devuelve (sí o no, por qué no)."""
    if familia == "registro":
        q = c.get("registrado")
        return (True, None) if q and q["hay"] and q["cambio"] < 0 else (False, "las comandas no muestran que falten tickets"
                if q else "no se compararon los tickets con las comandas")
    if familia == "espera":
        q = c.get("fila")
        return (True, None) if q and q["hay"] else (False, "la fila a igual afluencia no crece con claridad" if q else
                                                    "nadie midió la fila")
    if familia == "demanda":
        q, f = c.get("entradas"), c.get("fila")
        if not q:
            return False, "no se midieron las entradas"
        if not q["hay"]:
            return False, "las entradas no muestran un cambio que se distinga del azar"
        if abs(q["cambio"]) < CLIMA and not con_clima:
            return False, "el cambio en las entradas es del tamaño que puede causar la lluvia, y no se miró el clima"
        if not f or not f["descarta_que_creciera"]:
            return False, "no se descarta que la fila creciera y que los clientes se fueran por eso"
        return True, None
    return False, "ninguna fuente lo muestra directamente"


def cambio_de_comportamiento(serie, q, con_clima):
    """Lo que varió, ¿es otro comportamiento o cabe en lo que este negocio fluctúa? Devuelve sí o no, por qué no y,
    si lo que impide decidir es la poca historia, cuánta hay y cuánta haría falta."""
    if serie == "registrado":  # se cuenta compra por compra: no tiene una fluctuación habitual con la que confundirse
        return True, None, None
    if serie == "fila":
        return False, "la fila a igual afluencia es una pista por comprobar, no una prueba", None
    if serie in ("tickets", "comandas", "entradas") and abs(q["cambio"]) < CLIMA and not con_clima:
        return False, SIN_CLIMA, None
    if q["sin_su_peor_semana"] * np.sign(q["cambio"]) < MINIMO:
        return False, "casi toda la variación viene de una sola semana", None
    f = q["fluctuacion"]
    if f["veredicto"] == "falta historia":
        lo, hi = f["semanas_necesarias"]
        cuantas = f"al menos {lo}, y quizá no basten dos años," if hi is None else f"unas {lo}" if lo == hi else f"entre {lo} y {hi}"
        return False, (f"para saber si cambió respecto a su fluctuación habitual no alcanzan {f['semanas']} semanas: harían falta "
                       f"{cuantas} para distinguir un cambio como este de una racha. Otras preguntas pueden necesitar menos"), f
    if f["veredicto"] == "fluctuación":
        return False, "cabe en la fluctuación habitual de este negocio: ni con dos años de historia se distinguiría de una de sus rachas", None
    return True, None, None


def contrastar_permanente(h, c):
    """Un recuerdo de algo que empezó y sigue, contra la serie donde debería verse. La memoria nunca basta sola."""
    s = SERIE_DE[h["sobre"]]
    q, signo = c.get(s), -1 if h["efecto"] == "baja" or s == "registrado" else 1
    if q is None:
        return {"estado": "sin contrastar", "motivo": "falta una fuente que muestre su efecto"}
    if s == "fila":
        ok = q["hay"] if signo > 0 else q["entre"][1] < 0
        return {"estado": "compatible" if ok else "no respaldada", "motivo": "la fila a igual afluencia " +
                ("cambió en ese sentido, sin fecha propia" if ok else "no cambió en ese sentido")}
    if not q["hay"]:
        if q["se_habria_visto"] > CLIMA:
            return {"estado": "indecisa", "motivo": f"{q['que']} varían demasiado: solo se vería un cambio mayor de {q['se_habria_visto']:.0%}"}
        return {"estado": "no respaldada", "motivo": f"{q['que']} no cambian, y un cambio de {q['se_habria_visto']:.0%} se habría visto"}
    a, b = q["desde_entre"]
    # una semana de holgura: el efecto puede tardar en notarse
    if q["cambio"] * signo > 0 and a - h["margen"] - 7 <= h["inicio"] <= b + h["margen"] + 7:
        if h["sobre"] == "gente_que_llega":
            return {"estado": "compatible", "motivo": "las entradas cambian en esa fecha; eso no prueba que cambiara la gente que pasa"}
        return {"estado": "respaldada", "motivo": f"{q['que']} cambia {q['cambio']:+.0%} en esa fecha", "desde": q["desde"], "hasta": q["hasta"]}
    return {"estado": "contradicha", "motivo": f"{q['que']} cambia {q['cambio']:+.0%}, pero en otra fecha o sentido", "desde": q["desde"]}
