"""Huellas del cambio de mayo por dimensión (M4). Uso: python -I scripts/huellas.py RUTA/datos/caso-01
Ventanas: 12 abr-9 may (antes) y 10 may-6 jun (después), solo POS (sin falla de registro en ese tramo).
Para cada dimensión: cambio por categoría ajustado por día de semana, festivo, lluvia y temperatura,
con intervalo al 95 %; prueba de heterogeneidad; y la mínima diferencia entre categorías que la prueba
detectaría con potencia 0.8 (alfa 0.05). Productos: tickets que contienen el producto, no unidades,
para no tratar como independientes las unidades de un mismo ticket."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
import statsmodels.api as sm, statsmodels.formula.api as smf
from scipy import stats
base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype={"socio_id": str}); pos["fecha"] = pd.to_datetime(pos.fecha)
ctx = pd.read_csv(base / "contexto.csv", parse_dates=["fecha"])
A = ("2027-04-12", "2027-05-09"); B = ("2027-05-10", "2027-06-06")
pos = pos[(pos.fecha >= A[0]) & (pos.fecha <= B[1])].copy()
pos["h"] = pos.hora.str[:2].astype(int)
t = pos.drop_duplicates("ticket_id").copy()
t["dia"] = t.fecha.dt.day_of_week.map(lambda d: "sábado" if d == 5 else "domingo" if d == 6 else "lun-vie")
t["franja"] = pd.cut(t.h, [0, 9, 11, 14, 17, 24], right=False, labels=["07-09", "09-11", "11-14", "14-17", "17-20"]).astype(str)
t["cliente"] = t.socio_id.notna().map({True: "socio", False: "no socio"})
prod = pos[["ticket_id", "fecha", "articulo"]].drop_duplicates()
z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)

def analiza(df, col, nombre=None):
    cats = sorted(df[col].unique())
    g = df.groupby(["fecha", col]).size().unstack(fill_value=0).reindex(columns=cats, fill_value=0).stack().reset_index(name="n")
    g = g.merge(ctx, on="fecha"); g["p"] = (g.fecha >= B[0]).astype(int); g["lluvia"] = np.log1p(g.lluvia_mm)
    g["cat"] = g[col]
    f0 = smf.glm("n ~ C(cat) * C(dia_semana) + festivo + lluvia + temp_max + p", g, family=sm.families.Poisson()).fit()
    f1 = smf.glm("n ~ C(cat) * C(dia_semana) + festivo + lluvia + temp_max + C(cat):p", g, family=sm.families.Poisson()).fit()
    phi = max(1.0, f1.pearson_chi2 / f1.df_resid)
    lr = (f0.deviance - f1.deviance) / phi; gl = f0.df_resid - f1.df_resid
    print(f"\n== {nombre or col}: heterogeneidad LR/φ={lr:.1f}, gl={gl}, p={stats.chi2.sf(lr, gl):.2f}, φ={phi:.2f} ==")
    filas = []
    for c in cats:
        k = [n for n in f1.params.index if n.endswith(":p") and f"[T.{c}]" in n or n == f"C(cat)[{c}]:p"]
        k = k[0]; b = f1.params[k]; se = f1.bse[k] * np.sqrt(phi)
        filas.append((c, (np.exp(b) - 1) * 100, (np.exp(b - 1.96 * se) - 1) * 100, (np.exp(b + 1.96 * se) - 1) * 100, se))
    r = pd.DataFrame(filas, columns=["categoría", "cambio_%", "ic_inf", "ic_sup", "se"]).set_index("categoría")
    # diferencia mínima detectable entre dos categorías típicas (en puntos porcentuales, cerca de -17 %)
    se_par = np.sqrt(2) * np.median(r.se)
    r["n_antes"] = df[df.fecha <= A[1]].groupby(col).size(); r["n_despues"] = df[df.fecha >= B[0]].groupby(col).size()
    print(r.drop(columns="se").round(1).to_string())
    print(f"Diferencia mínima detectable entre dos categorías típicas: ≈ {(np.exp(z*se_par)-1)*100*0.83:.0f} puntos porcentuales")

for c in ["dia", "franja", "cliente", "pago"]: analiza(t, c)
analiza(prod, "articulo", "producto (tickets que lo contienen)")

res = pd.read_csv(base / "resenas.csv", parse_dates=["fecha"])
a = res[(res.fecha >= A[0]) & (res.fecha <= A[1])].estrellas; b = res[(res.fecha >= B[0]) & (res.fecha <= B[1])].estrellas
d = b.mean() - a.mean(); se = np.sqrt(a.var() / len(a) + b.var() / len(b))
print(f"\n== Reseñas: antes {a.mean():.2f} (n={len(a)}), después {b.mean():.2f} (n={len(b)}); diferencia {d:+.2f} [{d-1.96*se:+.2f}, {d+1.96*se:+.2f}] estrellas ==")
print(f"   Número de reseñas: {len(a)} → {len(b)} ({(len(b)/len(a)-1)*100:.0f} %), en línea con la caída de compras")

# Precio: diferencias en diferencias por tickets que contienen bebidas que subieron
P0 = ("2027-03-22", "2027-04-18"); P1 = ("2027-04-19", "2027-05-09")
pp = pd.read_csv(base / "pos.csv"); pp["fecha"] = pd.to_datetime(pp.fecha)
pp["grupo"] = pp.articulo.isin(["capuchino", "latte", "latte_avena"]).map({True: "subió", False: "resto"})
q = pp[["ticket_id", "fecha", "grupo"]].drop_duplicates()
q0 = q[(q.fecha >= P0[0]) & (q.fecha <= P0[1])].groupby("grupo").size() / 28
q1 = q[(q.fecha >= P1[0]) & (q.fecha <= P1[1])].groupby("grupo").size() / 21
n0 = q[(q.fecha >= P0[0]) & (q.fecha <= P0[1])].groupby("grupo").size(); n1 = q[(q.fecha >= P1[0]) & (q.fecha <= P1[1])].groupby("grupo").size()
did = np.log(q1["subió"] / q0["subió"]) - np.log(q1["resto"] / q0["resto"])
se = np.sqrt((1 / n0 + 1 / n1).sum())
print(f"\n== Precio 19 abr, diferencias en diferencias (tickets/día): subió {q0['subió']:.1f}→{q1['subió']:.1f}, resto {q0['resto']:.1f}→{q1['resto']:.1f}")
print(f"   Efecto diferencial {(np.exp(did)-1)*100:+.1f}% [{(np.exp(did-1.96*se)-1)*100:+.1f}, {(np.exp(did+1.96*se)-1)*100:+.1f}] (sin ajuste por clima; supone que el precio actúa sobre la elección de producto)")
