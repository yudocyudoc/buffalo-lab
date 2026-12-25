"""Cuatro datos que el motor pide como si no existieran y que ya están en las tablas, con otro nombre.

Solo describen: comparan antes y después de la fecha del cambio. Ninguno prueba una causa.
"""
import numpy as np
import pandas as pd

# cómo lo pide el motor -> (tabla donde ya está, columna)
EXISTE = {
    "la lluvia de cada día": ("contexto", "lluvia_mm"),
    "las fechas y montos de los cambios de precio": ("precios", "precio"),
    "quién cobra y en qué caja, venta por venta": ("pos", "cajero_id"),
    "los clientes que regresan": ("pos", "socio_id"),
    "el tiempo entre pedir y recibir": ("comandas", "hora_cierre"),
}
VENTANA = 56
SORTEOS = 1000


def _antes_y_despues(desde, fin):
    d = pd.Timestamp(desde)
    f = lambda x: x.strftime("%Y-%m-%d")
    largo = min(VENTANA, (pd.Timestamp(fin) - d).days + 1) // 7 * 7                   # semanas completas y el mismo largo en los dos lados
    return (f(d - pd.Timedelta(days=largo)), f(d - pd.Timedelta(days=1))), (desde, f(d + pd.Timedelta(days=largo - 1)))


def _entre(t, a):
    return t[(t.fecha >= a[0]) & (t.fecha <= a[1])]


def precios(ctx, desde):
    p = ctx.tabla("precios").pivot_table(index="fecha", columns="articulo", values="precio").ffill()
    out = []
    for a, b in zip(p.index, p.index[1:]):
        q = (p.loc[b] / p.loc[a] - 1)
        q = q[q.abs() > 1e-9]
        out.append({"fecha": b, "articulos": sorted(q.index), "cambio": round(float(q.mean()), 3), "dias_antes_de_la_baja": (pd.Timestamp(desde) - pd.Timestamp(b)).days})
    if not out:
        return {"dice": "No hubo ningún cambio de precio.", "cambios": []}
    x = min(out, key=lambda q: abs(q["dias_antes_de_la_baja"]))
    n = x["dias_antes_de_la_baja"]
    cuando = f"{n} días antes de que cambiaran las compras" if n > 0 else f"{-n} días después de que cambiaran las compras" if n < 0 else "el mismo día en que cambiaron las compras"
    return {"dice": f"El cambio de precio más cercano fue el {x['fecha']} ({x['cambio']:+.0%} en {', '.join(a.replace('_', ' ') for a in x['articulos'])}), {cuando}.", "cambios": out}


def quien_cobraba(ctx, tramo):
    """De las compras sin registrar, qué parte le tocó a cada quien estaba en caja a esa hora."""
    c, pos, t = ctx.tabla("comandas"), ctx.tabla("pos"), ctx.tabla("turnos")
    a = (tramo["desde"], tramo["hasta"])
    c = _entre(c, a).drop_duplicates("ticket_id")
    seg = lambda h: pd.to_timedelta(h).dt.total_seconds()
    c = c.assign(s=seg(c.hora_emision), falta=~c.ticket_id.isin(pos.ticket_id))
    t = _entre(t, a)
    t = t[t.puesto == "caja"].assign(a=lambda x: seg(x.entrada + ":00"), z=lambda x: seg(x.salida + ":00"))
    m = c.merge(t[["fecha", "persona_id", "a", "z"]], on="fecha")
    m = m[(m.s >= m.a) & (m.s < m.z)]
    m = m[~m.duplicated("ticket_id", keep=False)]                                       # con dos en caja a la vez no se sabe quién fue
    q = m.groupby("persona_id").falta.agg(["sum", "size"])
    q = {k: {"sin_registrar": int(r["sum"]), "de": int(r["size"]), "parte": round(float(r["sum"] / r["size"]), 3)} for k, r in q.iterrows() if r["size"] >= 30}
    if len(q) < 2:
        return {"dice": "No se puede comparar entre cajeros: casi todo lo cobró una sola persona.", "por_cajero": q}
    x = np.array([[v["sin_registrar"], v["de"] - v["sin_registrar"]] for v in q.values()], float)
    esp = x.sum(1, keepdims=True) * x.sum(0) / x.sum()
    chi, rng = ((x - esp) ** 2 / esp).sum(), np.random.default_rng(0)
    p, n = x[:, 0].sum() / x.sum(), x.sum(1).astype(int)
    k = rng.binomial(n, p, (4000, len(n)))
    e = n * k.sum(1, keepdims=True) / n.sum()
    with np.errstate(divide="ignore", invalid="ignore"):
        azar = np.nansum((k - e) ** 2 / e + (k - e) ** 2 / (n - e), 1)
    valor = float((azar >= chi).mean())
    partes = ", ".join(f"{k}: {v['parte']:.0%} de {v['de']}" for k, v in q.items())
    dice = f"Entre quienes cobraban, faltó registrar {partes}. " + ("Es parecido en todos: apunta más a una falla general que a una persona, sin probarlo." if valor > .05 else "No es igual en todos; vale la pena revisar los cortes de caja por turno.")
    return {"dice": dice, "por_cajero": q, "valor_p": round(valor, 3)}


def regresan(ctx, desde, fin):
    """Con las tarjetas de socio: si vienen menos personas o las mismas vienen menos veces."""
    pos = ctx.tabla("pos").dropna(subset=["socio_id"]).drop_duplicates("ticket_id")
    a, b = _antes_y_despues(desde, fin)
    n = pd.concat([_entre(pos, x).groupby("socio_id").size() for x in (a, b)], axis=1, keys=["antes", "despues"]).fillna(0).values
    if len(n) < 50:
        return {"dice": "Hay muy pocos socios para saber si los clientes regresan menos."}

    def mide(m):
        s, v = (m > 0).sum(0), m.sum(0)
        return np.array([s[1] / s[0] - 1, (v[1] / s[1]) / (v[0] / s[0]) - 1, v[1] / v[0] - 1])
    x, rng = mide(n), np.random.default_rng(0)
    r = np.percentile([mide(n[rng.integers(0, len(n), len(n))]) for _ in range(SORTEOS)], [2.5, 97.5], 0)
    q = [f"{x[i]:+.0%} (entre {r[0, i]:+.0%} y {r[1, i]:+.0%})" for i in range(3)]
    return {"dice": f"Entre los socios, {q[0]} de personas que vinieron al menos una vez y {q[1]} de visitas por persona. Solo habla de quienes usan tarjeta.", "socios": int(len(n)),
            "personas": [round(float(v), 3) for v in (x[0], *r[:, 0])], "visitas_por_persona": [round(float(v), 3) for v in (x[1], *r[:, 1])], "antes": a, "despues": b}


def tiempo_de_entrega(ctx, desde, fin):
    from .piezas.caja_y_barra import sola
    c = ctx.tabla("comandas")
    c, seg = c[sola(c)], lambda h: pd.to_timedelta(h).dt.total_seconds()
    c = c.assign(m=(seg(c.hora_cierre) - seg(c.hora_emision)) / 60)
    dias = [_entre(c, x).groupby("fecha").m.mean().values for x in _antes_y_despues(desde, fin)]
    if min(map(len, dias)) < 10:
        return {"dice": "Hay pocas comandas para comparar cuánto se tarda la barra."}
    rng = np.random.default_rng(0)
    m = [d[rng.integers(0, len(d), (SORTEOS, len(d)))].mean(1) for d in dias]
    d, (lo, hi) = dias[1].mean() - dias[0].mean(), np.percentile(m[1] - m[0], [2.5, 97.5])
    dice = f"De pedir a recibir pasaron {dias[0].mean():.1f} min antes y {dias[1].mean():.1f} después ({d:+.1f}, entre {lo:+.1f} y {hi:+.1f})."
    if hi < 0:
        dice += " Con menos gente era de esperar que bajara."
    return {"dice": dice, "cambio_min": [round(float(v), 2) for v in (d, lo, hi)]}


def todos(ctx, desde, fin, tramos):
    """{cómo lo pide el motor: resultado} de lo que ya existe."""
    out, hay = {}, ctx.inventario
    if desde:
        if "precios" in hay:
            out["las fechas y montos de los cambios de precio"] = precios(ctx, desde)
        if "pos" in hay:
            out["los clientes que regresan"] = regresan(ctx, desde, fin)
        if "comandas" in hay:
            out["el tiempo entre pedir y recibir"] = tiempo_de_entrega(ctx, desde, fin)
    if tramos and {"pos", "comandas", "turnos"} <= set(hay):
        out["quién cobra y en qué caja, venta por venta"] = quien_cobraba(ctx, max(tramos, key=lambda t: t["sin_registrar"]))
    return out
