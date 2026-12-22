"""Escala diaria: series por día, hipótesis con fecha y ritmo de atención a igual afluencia.

Una hipótesis con fecha puede venir de una persona, de un modelo de lenguaje o de los propios datos. Aquí no
se interpreta texto: se recibe ya estructurada y se contrasta con una fuente distinta de la que la originó.

{"id": "h1", "origen": "entrevista", "sobre": "pago_con_tarjeta", "efecto": "baja",
 "inicio": 78, "dias": 3, "margen": 2, "texto": "Hubo un problema de conexión unos tres días"}

`inicio` es el día desde el comienzo de los datos y `margen` cuánto puede equivocarse la fecha. Si `dias` es
null, el cambio sigue y lo contrasta `cuenta.contrastar_permanente`.
"""
import csv
from datetime import date

import numpy as np

# Qué serie decide cada tipo de hipótesis, qué fuentes la traen y qué otras series también se moverían.
CONTRASTES = {
    "pago_con_tarjeta": {"decide": ("cobros_tarjeta",), "fuentes": ("desglose_cobros", "terminal"), "acompanan": ("tickets",)},
    "pago_en_efectivo": {"decide": ("cobros_efectivo",), "fuentes": ("desglose_cobros",), "acompanan": ("tickets",)},
    "registro_en_caja": {"decide": ("sin_registrar",), "fuentes": ("comandas",), "acompanan": ("tickets",)},
    "gente_que_llega": {"decide": (), "fuentes": (), "acompanan": ("entradas", "tickets")},
    "gente_que_entra": {"decide": ("entradas",), "fuentes": ("sensor_entrada",), "acompanan": ("tickets", "comandas")},
    "espera": {"decide": ("fila",), "fuentes": ("sensor_entrada",), "acompanan": ("tickets",)},
    "ventas": {"decide": ("comandas", "entradas"), "fuentes": ("comandas", "sensor_entrada"), "acompanan": ("tickets",)},
}
FUENTE_DE = {"tickets": "ventas", "importe": "ventas", "comandas": "comandas", "sin_registrar": "comandas",
             "cobros_tarjeta": "desglose_cobros", "cobros_efectivo": "desglose_cobros", "entradas": "sensor_entrada",
             "fila": "sensor_entrada", "diferencia_caja": "cortes_caja"}
TOPE_CARGA = 10


def leer(ruta, dias, inicio):
    """Convierte un CSV crudo en series diarias. Reconoce la fuente por sus columnas."""
    with open(ruta, encoding="utf-8-sig", newline="") as f:
        filas = list(csv.DictReader(f))
    if not filas:
        raise ValueError(f"{ruta}: sin filas")
    col, d0 = set(filas[0]), date.fromisoformat(inicio)
    dia = [(date.fromisoformat(r["fecha"]) - d0).days for r in filas]
    dentro = [(d, r) for d, r in zip(dia, filas) if 0 <= d < dias]

    def valores(c):
        out = [None] * dias
        for d, r in dentro:
            out[d] = float(r[c]) if r[c] != "" else None
        return out

    def folios(cumple=lambda r: True):
        vistos = [set() for _ in range(dias)]
        for d, r in dentro:
            if cumple(r):
                vistos[d].add(r["ticket_id"])
        return [float(len(v)) for v in vistos]
    if {"tickets", "importe"} <= col:
        return "ventas", {"tickets": valores("tickets"), "importe": valores("importe")}
    if {"hora_emision", "articulo", "ticket_id"} <= col:
        return "comandas", {"comandas": folios()}
    if {"medio", "evento", "ticket_id"} <= col:
        cobro = [r["evento"] == "cobro" for _, r in dentro]
        if not any(cobro):
            raise ValueError(f"{ruta}: no hay cobros")
        return "desglose_cobros", {
            "cobros_tarjeta": folios(lambda r: r["evento"] == "cobro" and r["medio"] != "efectivo"),
            "cobros_efectivo": folios(lambda r: r["evento"] == "cobro" and r["medio"] == "efectivo")}
    if {"esperado", "contado", "diferencia"} <= col:
        return "cortes_caja", {"diferencia_caja": valores("diferencia")}
    if {"festivo", "lluvia_mm"} <= col:
        return "contexto", {"festivo": valores("festivo"), "lluvia": valores("lluvia_mm")}
    if {"entradas", "personas_en_fila"} <= col:
        ent, fila, n = np.zeros(dias), np.zeros((dias, TOPE_CARGA + 1)), np.zeros((dias, TOPE_CARGA + 1))
        antes = (None, 0.0)
        for d, r in dentro:
            e = float(r["entradas"] or 0)
            carga = int(min(e + (antes[1] if antes[0] == d else 0), TOPE_CARGA))
            ent[d] += e
            fila[d, carga] += float(r["personas_en_fila"] or 0)
            n[d, carga] += 1
            antes = (d, e)
        return "sensor_entrada", {"entradas": ent.tolist(), "fila": fila.sum(1).tolist(), "fila_por_carga": fila.tolist(), "tramos_por_carga": n.tolist()}
    raise ValueError(f"{ruta}: no reconozco la fuente por sus columnas {sorted(col)}")


def efecto_del_clima(series, fuera=()):
    """Factor diario que explica la lluvia, medido en la demanda. None si no hay dato o no se nota."""
    s = next((k for k in ("comandas", "entradas", "tickets") if k in series), None)
    if s is None or "lluvia" not in series:
        return None
    y, ll = _num(series[s]), np.nan_to_num(_num(series["lluvia"])).clip(0, 30) / 10
    ok = np.isfinite(y) & (y > 0)
    ok[list(fuera)] = False
    if (ll[ok] > 0.5).sum() < 5:
        return None
    n = len(y)
    t = np.arange(n)
    # niveles por tramos de cuatro semanas: la lluvia no puede llevarse un cambio de nivel
    X = np.column_stack([*((t % 7 == d) * 1.0 for d in range(7)), *((t // 28 == b) * 1.0 for b in range(1, n // 28 + 1)), ll])
    X = X[:, np.abs(X[ok]).sum(0) > 0]
    w = np.sqrt(y[ok])
    A, b = X[ok] * w[:, None], np.log(y[ok]) * w
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    s2 = ((b - A @ c) ** 2).sum() / max(ok.sum() - A.shape[1], 1)
    e = float(np.sqrt(s2 * np.linalg.pinv(A.T @ A)[-1, -1]))
    return {"por_10_mm": float(np.exp(c[-1]) - 1), "z": float(c[-1] / e), "factor": np.exp(c[-1] * ll)} if abs(c[-1] / e) > 3 else None


def a_observables(series, fuera=()):
    """Observables del motor con bloque de un día, sin el patrón de la semana ni los días atípicos."""
    usar = [(o, s) for o, s in (("visitas", "entradas"), ("compras", "comandas"), ("ventas_registradas", "tickets")) if s in series]
    if not usar:
        return {}
    Y = {s: _num(series[s]) for _, s in usar}
    pat = patron_semanal(np.mean([y / np.nanmean(y) for y in Y.values()], 0), fuera)
    clima = efecto_del_clima(series, fuera)
    if clima:
        pat = pat * clima["factor"]
    out = {}
    for o, s in usar:
        z = Y[s] / pat
        z[list(fuera)] = np.nan
        out[o] = {"valores": [None if not np.isfinite(v) else float(v) for v in z], "conteo": True,
                  "varianza_conteo": (np.maximum(np.nan_to_num(z, nan=1.0), 1.0) / pat).tolist(),
                  "unidad": "personas" if o == "visitas" else "tickets"}
    return out


def por_semanas(observables, bloque=7):
    """Agrupa los observables de un día. Una semana con pocos días válidos queda vacía."""
    out = {}
    for k, o in observables.items():
        y, v = _num(o["valores"]), np.array(o["varianza_conteo"], float)
        n = len(y) - len(y) % bloque
        y, v = y[:n].reshape(-1, bloque), v[:n].reshape(-1, bloque)
        ok = np.isfinite(y)
        m = ok.sum(1)
        bien = m > bloque // 2
        med = np.where(bien, np.where(ok, y, 0).sum(1) / np.maximum(m, 1), np.nan)
        out[k] = {**o, "valores": [None if not b else float(q) for b, q in zip(bien, med)],
                  "varianza_conteo": (np.where(ok, v, 0).sum(1) / np.maximum(m, 1) ** 2).tolist()}
    return out


def _num(serie):
    return np.array([np.nan if v is None else v for v in serie], float)


def patron_semanal(y, fuera=()):
    """Factor de cada día de la semana, robusto a cambios de nivel: compara cada día con su media de 7."""
    z = y.copy()
    z[list(fuera)] = np.nan
    n = len(z)
    razon = np.full(n, np.nan)
    for t in range(3, n - 3):
        v = z[t - 3:t + 4]
        if np.isfinite(v).all() and v.mean() > 0:
            razon[t] = z[t] / v.mean()
    f = np.array([np.nanmedian(razon[d::7]) if np.isfinite(razon[d::7]).any() else 1.0 for d in range(7)])
    f = np.maximum(f, 0.05)
    return np.resize(f / f.mean(), n)


def patron_de(nombre, series, fuera=()):
    """Lo esperado para cada día, salvo el nivel. Un medio de pago se compara con los tickets de ese mismo
    día: si llueve y viene menos gente, también hay menos tarjetas, y eso no es un problema de cobro."""
    if nombre in ("cobros_tarjeta", "cobros_efectivo") and "tickets" in series:
        t = np.nan_to_num(_num(series["tickets"]))
        return np.maximum(t / t.mean(), 0.05)
    return patron_semanal(_num(series[nombre]), fuera)


def dias_atipicos(series, tope=0.1):
    """Días sueltos muy por debajo o por encima, a la vez en todas las series de demanda: festivos, cierres.
    De dos días como mucho; algo más largo ya es un incidente y se contrasta como tal."""
    marcas = []
    for y in series:
        e = _num(y)
        nivel = patron_semanal(e) * _nivel_local(e, patron_semanal(e))
        z = (e - nivel) / np.sqrt(np.maximum(nivel, 1) * _dispersion(e, nivel))
        marcas.append(np.where(np.isfinite(z), z, 0))
    if not marcas:
        return []
    m = np.min(np.abs(marcas), 0) * (np.abs(np.sum(np.sign(marcas), 0)) == len(marcas))
    malos = [int(t) for t in np.flatnonzero(m > 3.5)]
    grupos, actual = [], []
    for t in malos:
        if actual and t - actual[-1] > 1:
            grupos.append(actual)
            actual = []
        actual.append(t)
    grupos += [actual] if actual else []
    cortos = sorted((g for g in grupos if len(g) <= 2), key=lambda g: -max(m[t] for t in g))
    return sorted(t for g in cortos for t in g)[: int(tope * len(m))]


def _nivel_local(y, patron, ancho=14, hueco=()):
    """Nivel sin patrón semanal alrededor de cada día, sin usar los días de `hueco`."""
    z = y / patron
    z = z.copy()
    z[list(hueco)] = np.nan
    n = len(z)
    out = np.empty(n)
    for t in range(n):
        v = z[max(t - ancho, 0):t + ancho + 1]
        out[t] = np.nanmedian(v) if np.isfinite(v).any() else np.nanmedian(z)
    return out


def _dispersion(y, mu):
    ok = np.isfinite(y) & (mu > 0)
    r = (y[ok] - mu[ok]) / np.sqrt(mu[ok])
    return max((1.4826 * np.median(np.abs(r - np.median(r)))) ** 2, 0.5)


def _ventana(y, patron, fuera, a, b):
    """Cambio en [a, b) frente a las tres semanas de cada lado. Devuelve esperado, observado y z."""
    usar = np.isfinite(y)
    usar[list(fuera)] = False
    v = np.arange(a, b)
    lados = [np.arange(max(a - 21, 0), a), np.arange(b, min(b + 21, len(y)))]
    niveles = [(y[s[usar[s]]].sum() / patron[s[usar[s]]].sum(), usar[s].sum()) for s in lados if usar[s].sum() >= 5]
    v = v[usar[v]]
    if not niveles or not len(v):
        return None
    nivel = sum(q * n for q, n in niveles) / sum(n for _, n in niveles)
    esp, obs = nivel * patron[v].sum(), y[v].sum()
    base = np.concatenate([s[usar[s]] for s in lados])
    fi = _dispersion(y[base], np.maximum(nivel * patron[base], 1e-9)) if len(base) >= 8 else 1.0
    # el nivel de referencia también se estima
    sd = np.sqrt(fi * esp * (1 + patron[v].sum() / max(patron[base].sum(), 1e-9)))
    return {"esperado": float(esp), "observado": float(obs), "error": float(sd), "z": float((obs - esp) / max(sd, 1e-9)),
            "dias_usados": [int(t) for t in v]}


def _busca(y, patron, fuera, inicios, largos):
    mejor = None
    for a in inicios:
        for n in largos:
            if a < 0 or a + n > len(y):
                continue
            w = _ventana(y, patron, fuera, a, a + n)
            if w and (mejor is None or abs(w["z"]) > abs(mejor["z"])):
                mejor = {**w, "desde": int(a), "hasta": int(a + n - 1)}
    return mejor


def _extender(y, patron, fuera, w, tope):
    """Alarga la ventana a días festivos contiguos que siguen igual de afectados (no cuentan para medir)."""
    a, b = w["desde"], w["hasta"]
    nivel = w["observado"] / max(w["esperado"], 1e-9)
    mu = _nivel_local(y, patron, hueco=range(a, b + 1)) * patron
    while b + 1 < len(y) and b + 1 - a < tope and (b + 1) in fuera and y[b + 1] <= (nivel + 0.15) * mu[b + 1]:
        b += 1
    while a > 0 and b + 1 - a < tope and (a - 1) in fuera and y[a - 1] <= (nivel + 0.15) * mu[a - 1]:
        a -= 1
    return a, b


def contrastar(h, series, fuera=()):
    """Contrasta una hipótesis con fecha con series que no vienen de su mismo origen."""
    c = CONTRASTES.get(h["sobre"])
    if c is None:
        return {"id": h.get("id"), "estado": "no contrastable", "motivo": f"no sé qué dato movería «{h['sobre']}»"}
    signo = {"baja": -1, "sube": 1}[h["efecto"]]
    if h["sobre"] == "registro_en_caja":
        signo = 1  # lo que se mira es cuánto queda sin registrar
    decide = [s for s in c["decide"] if s in series and FUENTE_DE[s] != h.get("origen")]
    base = {"id": h.get("id"), "origen": h.get("origen"), "sobre": h["sobre"], "texto": h.get("texto")}
    if h.get("dias") is None:
        raise ValueError("un cambio que sigue no tiene ventana: usa cuenta.contrastar_permanente")
    margen, dur = int(h.get("margen", 3)), int(h["dias"])
    inicios = range(int(h["inicio"]) - margen - dur // 2, int(h["inicio"]) + margen + 1)
    largos = range(1, dur + 3)
    out = {**base, "series": {}}
    for s in list(decide) + [s for s in c["acompanan"] if s in series and FUENTE_DE[s] != h.get("origen")]:
        y = _num(series[s])
        pat = patron_de(s, series, fuera)
        propios = set(fuera) if s in ("tickets", "comandas", "entradas") else set()
        w = _busca(y, pat, propios, inicios, largos)
        if w is None:
            continue
        # la misma búsqueda en fechas donde nadie dijo que pasara algo
        lejos = [t for t in range(0, len(y) - max(largos), 3) if abs(t - h["inicio"]) > 14 + dur]
        otros = [q["z"] for t in lejos if (q := _busca(y, pat, propios, range(t, t + len(inicios)), largos))]
        peor = max((signo * z for z in otros), default=0.0)
        w["cambio"] = round(w["observado"] / max(w["esperado"], 1e-9) - 1, 3)
        w["mas_fuerte_que_en_otras_fechas"] = bool(signo * w["z"] > max(peor, 3))
        w["papel"] = "decide" if s in decide else "acompaña"
        out["series"][s] = w
    dec = [out["series"][s] for s in decide if s in out["series"]]
    ganan = [w for w in dec if w["mas_fuerte_que_en_otras_fechas"]]
    if not dec:
        out.update(estado="sin contrastar", fuentes=[f for f in c["fuentes"]],
                   motivo="falta una fuente distinta que muestre el efecto directo" if c["fuentes"] else
                   "ninguna fuente guarda el historial de esto")
    elif ganan:
        w = max(ganan, key=lambda q: abs(q["z"]))
        s = next(k for k, q in out["series"].items() if q is w)
        y = _num(series[s])
        a, b = _extender(y, patron_de(s, series, fuera), set(fuera), w, dur + 3)
        out.update(estado="respaldada", desde=a, hasta=b, serie=s, motivo=f"{s} cambia {w['cambio']:+.0%} en esas fechas y "
                   "en ninguna otra cambia tanto")
        out["efecto_en_ventas"] = perdida(series, fuera, a, b)
    elif all(w["error"] < 0.15 * w["esperado"] for w in dec):
        out.update(estado="no respaldada", motivo="la serie que debería cambiar no lo hace, y el cambio se habría visto")
    else:
        out.update(estado="indecisa", motivo="el dato es demasiado ruidoso para esas fechas")
    return out


def perdida(series, fuera, a, b):
    """Tickets de menos en [a, b], sin los días atípicos, que no tienen con qué compararse."""
    y = _num(series["tickets"]) if "tickets" in series else None
    if y is None:
        return None
    w = _ventana(y, patron_semanal(y, fuera), set(fuera), a, b + 1)
    return None if w is None else {"tickets_de_menos": round(w["esperado"] - w["observado"]), "error": round(w["error"]),
                                   "dias_medidos": w["dias_usados"],
                                   "sin_medir": [t for t in range(a, b + 1) if t not in w["dias_usados"]]}


def incidentes(series, fuera=(), umbral=5.0, largo=14):
    """Tramos cortos, de ida y vuelta, que se salen de lo normal en una sola fuente o en varias. Nacen como
    hipótesis de los datos: hay que contrastarlas con otra fuente."""
    out = []
    for s in ("cobros_tarjeta", "tickets", "comandas", "entradas"):
        if s not in series:
            continue
        y = _num(series[s])
        pat, vistos = patron_de(s, series, fuera), set()
        propios = set(fuera) if s != "cobros_tarjeta" else set()
        for _ in range(3):
            w = _busca(y, pat, propios | vistos, range(7, len(y) - 7), range(1, largo + 1))
            if w is None or abs(w["z"]) < umbral or not _vuelve(y, pat, propios, w):
                break
            out.append({"serie": s, "desde": w["desde"], "hasta": w["hasta"], "z": round(w["z"], 1),
                        "cambio": round(w["observado"] / max(w["esperado"], 1e-9) - 1, 3)})
            vistos |= set(range(w["desde"] - 2, w["hasta"] + 3))
    return out


def _vuelve(y, pat, fuera, w):
    """¿El nivel de antes y el de después se parecen? Si no, es un cambio permanente."""
    z = y / pat
    z[list(fuera)] = np.nan
    a, b = z[max(w["desde"] - 21, 0):w["desde"]], z[w["hasta"] + 1:w["hasta"] + 22]
    if np.isfinite(a).sum() < 5 or np.isfinite(b).sum() < 5:
        return False
    cambio = abs(w["observado"] / max(w["esperado"], 1e-9) - 1)
    return abs(np.log(np.nanmean(b) / np.nanmean(a))) < cambio / 3


def fecha_de_cambio(series, fuera=()):
    """Día que mejor parte en dos la demanda. Solo sirve para comparar antes y después, no prueba un cambio."""
    s = next((k for k in ("entradas", "comandas", "tickets") if k in series), None)
    if s is None:
        return None
    y = _num(series[s])
    z = y / patron_semanal(y, fuera)
    z[list(fuera)] = np.nan
    n, mejor = len(z), None
    for t in range(14, n - 14):
        a, b = z[:t][np.isfinite(z[:t])], z[t:][np.isfinite(z[t:])]
        g = len(a) * len(b) / (len(a) + len(b)) * (a.mean() - b.mean()) ** 2
        if mejor is None or g > mejor[0]:
            mejor = (g, t)
    return mejor and mejor[1]


def atencion(series, desde, repeticiones=300, semilla=0, hasta=None):
    """Fila desde `desde` (y hasta `hasta`, si terminó) frente al resto, a igual afluencia, y cada cuánto hay alguien esperando."""
    if "fila_por_carga" not in series:
        return None
    F, N = np.array(series["fila_por_carga"], float), np.array(series["tramos_por_carga"], float)
    desp = np.arange(desde, len(F) if hasta is None else hasta + 1)
    antes = np.setdiff1d(np.arange(len(F)), desp)
    if len(antes) < 14 or len(desp) < 14:
        return None

    def razon(i, j):
        a, b, na, nb = F[j].sum(0), F[i].sum(0), N[j].sum(0), N[i].sum(0)
        n = np.maximum(na + nb, 1)
        return (a * nb / n).sum() / max((b * na / n).sum(), 1e-9)
    rng = np.random.default_rng(semilla)
    r = [razon(rng.choice(antes, len(antes)), rng.choice(desp, len(desp))) for _ in range(repeticiones)]
    lo, hi = np.percentile(r, [0.5, 99.5])
    return {"desde": int(desde), "hasta": hasta, "razon": round(float(razon(antes, desp)), 3), "min": round(float(lo), 3), "max": round(float(hi), 3),
            "personas_en_fila_antes": round(float(F[antes].sum() / N[antes].sum()), 3)}


def cambio_en(serie, desde):
    """Media antes y después de una fecha, con su error. Para comprobar una consecuencia esperada."""
    y = _num(serie)
    a, b = y[:desde][np.isfinite(y[:desde])], y[desde:][np.isfinite(y[desde:])]
    if len(a) < 7 or len(b) < 7:
        return None
    e = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return {"antes": float(a.mean()), "despues": float(b.mean()), "z": float((b.mean() - a.mean()) / max(e, 1e-9)),
            "total_despues": float(b.sum()), "dias_por_encima": int((b > np.quantile(a, 0.98)).sum()), "dias": len(b)}
