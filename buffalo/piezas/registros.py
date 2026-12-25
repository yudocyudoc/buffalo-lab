"""Reconstruir qué compras hubo y fechar cuándo cambió su nivel.

Es el procedimiento de `scripts/reconstruccion_registros.py` y `scripts/fechado_cambios.py`, que se conservan igual, sin las fechas de
caso-01 escritas a mano: los tramos sin registrar, los cambios de precio y los de personal se leen de las tablas.
"""
import numpy as np
import pandas as pd

from ..contexto import pregunta
from ..respuesta import Respuesta, version

ARCHIVOS = ("buffalo/piezas/registros.py",)
FORMAS = [("escalón", 1), ("rampa 7", 7), ("rampa 14", 14), ("rampa 28", 28), ("rampa 56", 56)]
ORILLA = 14                     # días al principio y al final donde no se busca un cambio
SEMILLA = 20271217


def reconstruye(ctx):
    pos, com = ctx.tabla("pos"), ctx.tabla("comandas")
    f = pd.concat([pos[["ticket_id", "fecha"]], com[["ticket_id", "fecha"]]]).drop_duplicates("ticket_id")
    dias = pd.date_range(f.fecha.min(), f.fecha.max()).strftime("%Y-%m-%d")
    D = pd.DataFrame(index=dias)
    D["compras"] = f.groupby("fecha").size()
    D["en_caja"] = pos.drop_duplicates("ticket_id").groupby("fecha").size()
    con_comanda = com.drop_duplicates("ticket_id")
    D["con_comanda"] = con_comanda.groupby("fecha").size()
    D["sin_registrar"] = con_comanda[~con_comanda.ticket_id.isin(pos.ticket_id)].groupby("fecha").size()
    D = D.fillna(0)
    # tramo sin registrar: días seguidos en que falta más de 3 % y el conjunto no puede ser descuido normal
    normal = max(float((D.sin_registrar / D.con_comanda.clip(lower=1)).median()), .003)
    malo = (D.sin_registrar / D.con_comanda.clip(lower=1)) > .03
    tramos, ini = [], None
    grupo = (malo.rolling(3, center=True, min_periods=1).sum() >= 2) | malo
    for d, x in [*grupo.items(), (None, False)]:
        if x and ini is None:
            ini = d
        elif not x and ini is not None:
            q = D.loc[ini:fin]
            if q.sin_registrar.sum() > normal * q.con_comanda.sum() + 5 * np.sqrt(normal * q.con_comanda.sum() + 1):
                tramos.append({"desde": ini, "hasta": fin, "sin_registrar": int(q.sin_registrar.sum()), "parte": round(float(q.sin_registrar.sum() / q.con_comanda.sum()), 3)})
            ini = None
        fin = d
    return D, tramos


def _covariables(ctx, D):
    """Matriz con día de la semana, festivo, clima, precios y personal. Devuelve también qué entró."""
    f = pd.to_datetime(D.index)
    X, entro = {"uno": np.ones(len(D))}, ["día de la semana"]
    for k in range(1, 7):
        X[f"dia_{k}"] = (f.dayofweek == k).astype(float)
    if "contexto" in ctx.inventario:
        c = ctx.tabla("contexto").set_index("fecha").reindex(D.index)
        X["festivo"], X["lluvia"], X["temp"] = c.festivo.fillna(0).astype(float), np.log1p(c.lluvia_mm.fillna(0)), c.temp_max.interpolate(limit_direction="both") / 10
        entro += ["festivos", "lluvia", "temperatura"]
    escalones = []
    if "precios" in ctx.inventario:
        p = ctx.tabla("precios")
        escalones += [("precio", d) for d in sorted(p.fecha.unique())[1:]]
    if "turnos" in ctx.inventario:
        t = ctx.tabla("turnos")
        t = t[(t.persona_id != "suplente") & (pd.to_datetime(t.fecha).dt.dayofweek < 6)]
        q = t.groupby(["persona_id", "puesto"]).fecha.agg(["min", "max"])
        a = t.fecha.min()
        lejos = lambda x, y: abs((pd.Timestamp(x) - pd.Timestamp(y)).days) > 10
        escalones += [("personal", d) for d in sorted({r["min"] for _, r in q.iterrows() if lejos(r["min"], a)})]
    for que, d in escalones:
        x = (D.index >= d).astype(float)
        if ORILLA <= x.sum() <= len(D) - ORILLA:
            X[f"{que}_{d}"] = x
            entro.append(f"cambio de {que} del {d}")
    return np.column_stack(list(X.values())), entro


def _poisson(y, X, mu=None, vueltas=8):
    """Regresión de Poisson. Devuelve (desvianza, coeficientes, media)."""
    mu = y + .5 if mu is None else mu
    for _ in range(vueltas):
        z, w = np.log(mu) + (y - mu) / mu, np.sqrt(mu)
        b = np.linalg.lstsq(X * w[:, None], z * w, rcond=None)[0]
        nuevo = np.exp(np.clip(X @ b, -20, 20))
        if np.abs(nuevo - mu).max() < 1e-6 * mu.max():
            mu = nuevo
            break
        mu = nuevo
    r = np.where(y > 0, y * np.log(np.where(y > 0, y, 1) / mu), 0) - (y - mu)
    return 2 * r.sum(), b, mu


def procedimiento(y, X, dias):
    n = np.arange(len(y))
    d0, _, mu0 = _poisson(y, X)
    res = {"sin cambio": {"dev": d0, "k": 0, "mu": mu0}}
    d, _, mu = _poisson(y, np.column_stack([X, n / len(n)]), mu0)
    res["tendencia"] = {"dev": d, "k": 1, "mu": mu}
    for forma, L in FORMAS:
        for i in range(ORILLA, len(y) - ORILLA):
            x = np.clip((n - i + 1) / L, 0, 1)
            Z = np.column_stack([X, x])
            if L == 1 and any(np.array_equal(x, X[:, j]) for j in range(X.shape[1])):
                continue                                  # coincide con un cambio de precio o de personal: no se separan
            d, b, mu = _poisson(y, Z, mu0, 4)
            if forma not in res or d < res[forma]["dev"]:
                res[forma] = {"dev": d, "k": 2 if L == 1 else 3, "mu": mu, "i": i, "L": L, "efecto": float(np.exp(b[-1]) - 1)}
    return res, min(res, key=lambda k: res[k]["dev"] + 2 * res[k]["k"])


def fecha(ctx, D, replicas):
    X, entro = _covariables(ctx, D)
    y = D.compras.values.astype(float)
    res, forma = procedimiento(y, X, D.index)
    q = res[forma]
    out = {"forma": forma, "descuenta": entro, "dispersion": round(float(((y - q["mu"]) ** 2 / q["mu"]).sum() / (len(y) - X.shape[1] - 1)), 2)}
    if "i" not in q:
        return out
    out.update(desde=D.index[q["i"]], completo_desde=D.index[min(q["i"] + q["L"] - 1, len(D) - 1)], efecto=round(q["efecto"], 3))
    phi, ini, ef = max(out["dispersion"], 1), [], []
    for r in range(replicas):
        rng = np.random.default_rng([SEMILLA, r])
        mu = q["mu"]
        y2 = rng.poisson(mu if phi < 1.02 else rng.gamma(mu / (phi - 1), phi - 1)).astype(float)
        a, f2 = procedimiento(y2, X, D.index)
        if "i" in a[f2]:
            ini.append(a[f2]["i"] + (a[f2]["L"] - 1) / 2)
            ef.append(a[f2]["efecto"])
    out["replicas_con_cambio"] = round(len(ini) / replicas, 2)
    if len(ini) > replicas / 2:
        a, z = np.percentile(ini, [2.5, 97.5])
        out.update(fecha_entre=[D.index[int(a)], D.index[int(np.ceil(z))]], efecto_entre=[round(float(v), 3) for v in np.percentile(ef, [2.5, 97.5])])
    return out


def responde(ctx):
    rep = ctx.limites.get("replicas_fecha", 60)
    if not {"pos", "comandas"} <= set(ctx.inventario):
        return Respuesta("registros", False, "hacen falta las ventas y las comandas para saber qué compras hubo", ctx.periodo(), ctx.que_hizo({t: "no alcanza sin ventas y comandas" for t in ctx.inventario}),
                         falta=[pregunta("ventas y comandas", "saber si bajaron las compras o su registro", True, "todas", "negocio")], version=version(*ARCHIVOS))
    D, tramos = reconstruye(ctx)
    c = fecha(ctx, D, rep)
    if "desde" in c:
        quizas = "" if "efecto_entre" in c else " (en las repeticiones no siempre aparece)"
        que = f"Las compras cambiaron {c['efecto']:+.1%} desde el {c['desde']}{quizas}"
    else:
        que = "No se ve un cambio de nivel en las compras" + ("; hay una tendencia" if c["forma"] == "tendencia" else "")
    if tramos:
        que += "; " + ", ".join(f"del {t['desde']} al {t['hasta']} hubo {t['sin_registrar']} compras sin registrar en caja" for t in tramos)
    falta = [] if "contexto" in ctx.inventario else [pregunta("lluvia y festivos", "separar el clima del cambio; sin ellos el tamaño puede estar mal", False, (), "negocio")]
    if tramos:
        falta.append(pregunta("cortes_caja", "saber si en ese tramo faltó registrar o faltó dinero"))
    return Respuesta("registros", True, que + ".", [D.index[0], D.index[-1]],
                     ctx.que_hizo({"sensor": "aquí no hace falta: caja y comandas ya cuentan las compras", "inventario": "no dice cuántas compras hubo", "resenas": "son muy pocas para fechar un cambio"}),
                     descuenta=c["descuenta"], no_descuenta=[] if "contexto" in ctx.inventario else ["lluvia", "festivos"],
                     datos={"cambio": c, "sin_registrar": tramos}, falta=falta, azar={"semilla": SEMILLA, "repeticiones": rep}, version=version(*ARCHIVOS))
