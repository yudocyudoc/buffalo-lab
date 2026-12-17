"""Huellas del cambio de mayo por dimensión (M4). Uso: python -I scripts/huellas.py RUTA/datos/caso-01
Compara 12 abr-9 may (antes) con 10 may-6 jun (después): 4 semanas completas a cada lado,
ambas posteriores a la subida de precios del 19 abr salvo la primera semana. Solo POS (sin falla en ese tramo)."""
import sys
from pathlib import Path
import pandas as pd
base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype={"socio_id": str}); pos["fecha"] = pd.to_datetime(pos.fecha)
pos["h"] = pos.hora.str[:2].astype(int)
A = ("2027-04-12", "2027-05-09"); B = ("2027-05-10", "2027-06-06")
def per(df, a): return df[(df.fecha >= a[0]) & (df.fecha <= a[1])]
t = pos.drop_duplicates("ticket_id").copy()
t["dia"] = t.fecha.dt.dayofweek.map(lambda d: "sábado" if d == 5 else "domingo" if d == 6 else "lun-vie")
t["franja"] = pd.cut(t.h, [0, 9, 11, 14, 17, 24], right=False, labels=["7-9", "9-11", "11-14", "14-17", "17-20"])
t["cliente"] = t.socio_id.notna().map({True: "socio", False: "no socio"})
def tabla(col, df=t):
    a = per(df, A).groupby(col, observed=True).size(); b = per(df, B).groupby(col, observed=True).size()
    r = pd.DataFrame({"antes": a, "después": b}); r["cambio_%"] = ((r["después"] / r["antes"] - 1) * 100).round(1)
    return r
for c in ["dia", "franja", "cliente", "pago"]:
    print(f"\n== Tickets por {c} =="); print(tabla(c).to_string())
print("\n== Unidades por artículo =="); 
u = pos.groupby(["fecha", "articulo"]).cantidad.sum().reset_index()
a = per(u, A).groupby("articulo").cantidad.sum(); b = per(u, B).groupby("articulo").cantidad.sum()
r = pd.DataFrame({"antes": a, "después": b}); r["cambio_%"] = ((r["después"] / r["antes"] - 1) * 100).round(1); print(r.to_string())
print("\n== Lun-vie por franja ==")
print(tabla("franja", t[t.dia == "lun-vie"]).to_string())
res = pd.read_csv(base / "resenas.csv", parse_dates=["fecha"])
print("\n== Reseñas ==")
for n, p in [("antes", A), ("después", B)]:
    x = per(res, p).estrellas; print(n, len(x), round(x.mean(), 2))
inv = pd.read_csv(base / "inventario.csv", parse_dates=["fecha"])
print("\n== Inventario: tipos y conteos mínimos ==")
print(inv.tipo.value_counts().to_dict())
c = inv[inv.tipo == "conteo"]
for n, p in [("antes", A), ("después", B)]:
    print(n, per(c, p).groupby("insumo").cantidad.min().to_dict())

# --- ¿Las diferencias entre categorías exceden el ruido? Prueba de razón de verosimilitud ---
import statsmodels.formula.api as smf
from scipy import stats
def heterogeneidad(df, col, a=A, b=B, nombre=None):
    d = pd.concat([per(df, a).assign(p="antes"), per(df, b).assign(p="despues")])
    g = d.groupby(["p", col], observed=True).size().reset_index(name="n")
    m0 = smf.glm(f"n ~ p + C({col})", g, family=__import__("statsmodels.api").api.families.Poisson()).fit()
    m1 = smf.glm(f"n ~ p * C({col})", g, family=__import__("statsmodels.api").api.families.Poisson()).fit()
    lr = m0.deviance - m1.deviance; gl = m0.df_resid - m1.df_resid
    print(f"{nombre or col}: LR={lr:.1f}, gl={gl}, p={stats.chi2.sf(lr, gl):.3f}")
print("\n== Heterogeneidad del cambio de mayo ==")
for c in ["dia", "franja", "cliente", "pago"]: heterogeneidad(t, c)
lin = pos.loc[pos.index.repeat(pos.cantidad)].copy()
heterogeneidad(lin, "articulo", nombre="articulo (unidades)")
print("\n== Diferencias en diferencias del precio (19 abr): leche subió vs resto ==")
lin["grupo"] = lin.articulo.isin(["capuchino", "latte", "latte_avena"]).map({True: "subio", False: "resto"})
P0 = ("2027-03-22", "2027-04-18"); P1 = ("2027-04-19", "2027-05-09")
a = per(lin, P0).groupby("grupo").size() / 28; b = per(lin, P1).groupby("grupo").size() / 21
print(pd.DataFrame({"diario_antes": a.round(1), "diario_despues": b.round(1), "cambio_%": ((b / a - 1) * 100).round(1)}).to_string())
heterogeneidad(lin, "grupo", a=P0, b=P1, nombre="precio: grupo (días desiguales; solo la interacción importa)")
