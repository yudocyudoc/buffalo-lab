"""Fechado de cambios de nivel en recuentos diarios (SDSC caso-01).

Uso: python -I scripts/fechado_cambios.py RUTA_A_SDSC/datos/caso-01
Requiere pandas y statsmodels. Solo lee datos/.
Especificación fijada antes de correr (ver M3): muestra de selección 4 ene a 6 jun 2027;
covariables día de semana, festivo, log(1+lluvia), temperatura, escalón de precios del 19 abr
y cambio de plantilla del 8 mar; formas: sin cambio, tendencia, escalón, rampa con inicio y
duración propios (7, 14, 28, 56 días); inicio buscado del 1 feb al 23 may.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype=str); com = pd.read_csv(base / "comandas.csv", dtype=str)
sen = pd.read_csv(base / "sensor.csv"); ctx = pd.read_csv(base / "contexto.csv")
fol = pd.concat([pos[["ticket_id", "fecha"]], com[["ticket_id", "fecha"]]]).drop_duplicates("ticket_id")
y_union = fol.groupby("fecha").size(); y_pos = pos.drop_duplicates("ticket_id").groupby("fecha").size()
y_sen = sen.groupby("fecha").entradas.sum()
D = ctx.set_index("fecha").copy()
D["union"] = y_union; D["pos"] = y_pos; D["sensor"] = y_sen
D = D.fillna({"union": 0, "pos": 0, "sensor": 0}); D.index = pd.to_datetime(D.index)
D["t"] = np.arange(len(D))
X0 = pd.get_dummies(D.dia_semana, drop_first=True, dtype=float)
X0["festivo"] = D.festivo; X0["lluvia"] = np.log1p(D.lluvia_mm); X0["temp"] = D.temp_max
X0["precio_19abr"] = (D.index >= "2027-04-19").astype(float)
X0["plantilla_8mar"] = (D.index >= "2027-03-08").astype(float)
X0 = sm.add_constant(X0)

def ajusta(y, X):
    return sm.GLM(y, X, family=sm.families.Poisson()).fit()

def busca(col, fin="2027-06-06"):
    m = D.index <= fin; y = D.loc[m, col]; X = X0.loc[m]
    res = {}
    f0 = ajusta(y, X); res["sin cambio"] = (f0.deviance, None, None, f0)
    Xt = X.copy(); Xt["tend"] = D.loc[m, "t"]; ft = ajusta(y, Xt); res["tendencia"] = (ft.deviance, None, None, ft)
    candidatos = pd.date_range("2027-02-01", "2027-05-23")
    perfil = {}
    for forma, L in [("escalón", 1), ("rampa 7", 7), ("rampa 14", 14), ("rampa 28", 28), ("rampa 56", 56)]:
        mejor = None
        for tau in candidatos:
            dd = (D.loc[m].index - tau).days
            Xs = X.copy(); Xs["cambio"] = np.clip((dd + 1) / L, 0, 1) if L > 1 else (dd >= 0).astype(float)
            f = ajusta(y, Xs)
            if forma == "escalón": perfil[tau] = f.deviance
            if mejor is None or f.deviance < mejor[0]: mejor = (f.deviance, tau, L, f)
        res[forma] = mejor
    return res, perfil, y

for col in ["union", "sensor"]:
    res, perfil, y = busca(col)
    print(f"\n== Serie: {col} (4 ene a 6 jun, n={len(y)}) ==")
    for k, (dev, tau, L, f) in res.items():
        efecto = (np.exp(f.params["cambio"]) - 1) * 100 if "cambio" in f.params else np.nan
        disp = f.pearson_chi2 / f.df_resid
        print(f"{k:10s} devianza={dev:7.1f} inicio={tau.date() if tau is not None else '-'} "
              f"efecto={efecto:6.1f}% dispersión={disp:.2f}")
    fe = res["escalón"][3]; phi = fe.pearson_chi2 / fe.df_resid
    p = pd.Series(perfil); dmin = p.min()
    ok = p[p <= dmin + 3.84 * phi]
    print(f"Fechas de escalón con devianza dentro de 3.84·φ del mínimo: {ok.index.min().date()} a {ok.index.max().date()} ({len(ok)} días)")
    r = fe.resid_pearson
    print("Autocorrelación de residuos: lag1={:.2f} lag7={:.2f}".format(r.autocorr(1), r.autocorr(7)))
    if col == "union":
        # contraste retrospectivo 7-20 jun con el escalón elegido y covariables observadas
        tau = res["escalón"][1]; m2 = (D.index >= "2027-06-07") & (D.index <= "2027-06-20")
        Xp = X0.loc[m2].copy(); Xp["cambio"] = 1.0
        pred = fe.predict(Xp).sum()
        print(f"Retrospectivo 7-20 jun: esperado {pred:.0f}; unión {D.loc[m2,'union'].sum():.0f}; POS {D.loc[m2,'pos'].sum():.0f}")
        # perfil semanal del escalón para el documento
        print("Perfil de devianza del escalón (cada 7 días):")
        print(p.iloc[::7].round(1).to_string())

# --- Incertidumbre de la fecha: se repite TODA la selección en réplicas paramétricas ---
res, perfil, y = busca("union")
fe = res["escalón"][3]
print("\nCoeficiente del escalón de precios (19 abr), modelo con escalón:",
      f"{(np.exp(fe.params['precio_19abr'])-1)*100:.1f}% "
      f"[{(np.exp(fe.conf_int().loc['precio_19abr',0])-1)*100:.1f}, {(np.exp(fe.conf_int().loc['precio_19abr',1])-1)*100:.1f}]")
rng = np.random.default_rng(20271217)
m = D.index <= "2027-06-06"; X = X0.loc[m]; mu = fe.fittedvalues
taus, efs, gana = [], [], []
cand = pd.date_range("2027-04-01", "2027-05-23")
for b in range(int(sys.argv[2]) if len(sys.argv) > 2 else 200):
    yb = pd.Series(rng.poisson(mu), index=mu.index)
    best = {}
    for forma, L in [("escalón", 1), ("rampa 14", 14)]:
        mejor = None
        for tau in cand:
            dd = (D.loc[m].index - tau).days
            Xs = X.copy(); Xs["cambio"] = np.clip((dd + 1) / L, 0, 1) if L > 1 else (dd >= 0).astype(float)
            f = ajusta(yb, Xs)
            if mejor is None or f.deviance < mejor[0]: mejor = (f.deviance, tau, f)
        best[forma] = mejor
    taus.append(best["escalón"][1]); efs.append((np.exp(best["escalón"][2].params["cambio"]) - 1) * 100)
    gana.append(best["escalón"][0] < best["rampa 14"][0])
t = pd.Series(taus)
print(f"Réplicas: {len(t)}. Fecha del escalón, percentiles 5-50-95: "
      f"{t.quantile(.05).date()} / {t.quantile(.5).date()} / {t.quantile(.95).date()}")
print(f"Efecto, percentiles 5-50-95: {np.percentile(efs,5):.1f} / {np.percentile(efs,50):.1f} / {np.percentile(efs,95):.1f} %")
print(f"Réplicas generadas CON escalón en que el escalón gana a la rampa de 14 días: {np.mean(gana)*100:.0f}%")
