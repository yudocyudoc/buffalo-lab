"""¿Es compatible la subida de precios del 19 abr con un efecto retardado? (M3, M4)
Uso: python -I scripts/retardo_precio.py RUTA/datos/caso-01. Solo lee datos/.
Compara, para la unión de folios y para los tickets con socio, modelos con:
 A) escalón de mayo (fecha libre) y precio inmediato;
 B) precio con retardo: rampa que empieza el 19 abr y dura L días (L = 7..56), sin escalón de mayo;
 C) ambos: rampa de precio con retardo más escalón de mayo.
"""
import sys
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm
base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype=str); com = pd.read_csv(base / "comandas.csv", dtype=str)
ctx = pd.read_csv(base / "contexto.csv")
fol = pd.concat([pos[["ticket_id", "fecha"]], com[["ticket_id", "fecha"]]]).drop_duplicates("ticket_id")
t = pos.drop_duplicates("ticket_id")
D = ctx.set_index("fecha").copy()
D["union"] = fol.groupby("fecha").size(); D["socio"] = t[t.socio_id.notna()].groupby("fecha").size()
D = D.fillna(0); D.index = pd.to_datetime(D.index); D = D[D.index <= "2027-06-06"]
X0 = pd.get_dummies(D.dia_semana, drop_first=True, dtype=float)
X0["festivo"] = D.festivo; X0["lluvia"] = np.log1p(D.lluvia_mm); X0["temp"] = D.temp_max
X0["plantilla_8mar"] = (D.index >= "2027-03-08").astype(float); X0 = sm.add_constant(X0)
dd = lambda tau: (D.index - pd.Timestamp(tau)).days
def rampa(tau, L): return np.clip((dd(tau) + 1) / L, 0, 1)
def fit(y, extra):
    X = X0.copy()
    for k, v in extra.items(): X[k] = v
    return sm.GLM(y, X, family=sm.families.Poisson()).fit()
pct = lambda f, k: f"{(np.exp(f.params[k])-1)*100:.1f}% [{(np.exp(f.conf_int().loc[k,0])-1)*100:.1f}, {(np.exp(f.conf_int().loc[k,1])-1)*100:.1f}]"
for col in ["union", "socio"]:
    y = D[col]; print(f"\n== {col} ==")
    # A
    best = min(((fit(y, {"precio": rampa("2027-04-19", 1), "mayo": (dd(tau) >= 0).astype(float)}), tau)
                for tau in pd.date_range("2027-04-26", "2027-05-23")), key=lambda x: x[0].deviance)
    fA, tA = best
    print(f"A precio inmediato + escalón mayo ({tA.date()}): dev={fA.deviance:.1f}; precio {pct(fA,'precio')}; mayo {pct(fA,'mayo')}")
    for L in [7, 14, 21, 28, 42, 56]:
        fB = fit(y, {"precio": rampa("2027-04-19", L)})
        fC = fit(y, {"precio": rampa("2027-04-19", L), "mayo": (dd(tA) >= 0).astype(float)})
        print(f"L={L:2d}  B solo precio retardado: dev={fB.deviance:.1f}, precio {pct(fB,'precio')}  |  "
              f"C precio retardado + mayo: dev={fC.deviance:.1f}, precio {pct(fC,'precio')}, mayo {pct(fC,'mayo')}")
