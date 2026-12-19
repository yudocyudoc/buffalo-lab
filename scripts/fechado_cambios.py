"""Fechado de cambios de nivel en recuentos diarios (SDSC caso-01), con incertidumbre del procedimiento completo.

Uso: python -I scripts/fechado_cambios.py RUTA_A_SDSC/datos/caso-01 [REPLICAS] [PROCESOS]
Requiere pandas, numpy, statsmodels. Solo lee datos/.

Especificación (ver M3, sección 2):
- Muestra de selección: 4 ene a 6 jun 2027. Respuesta: unión de folios de POS y comandas.
- Covariables: día de semana, festivo, log(1+lluvia), temperatura, escalón de precios 19 abr, plantilla 8 mar.
- Formas: sin cambio, tendencia, escalón, rampas de 7, 14, 28 y 56 días. Cada forma busca su inicio
  del 1 feb al 23 may. Elección entre formas: devianza + 2k, con k = 0, 1, 2 y 3 parámetros añadidos
  (sin cambio, tendencia, escalón con su fecha, rampa con fecha y duración).
- Réplicas: se repite TODO el procedimiento (todas las formas, toda la ventana, misma regla de elección)
  sobre series generadas desde tres modelos ajustados: escalón, rampa de 14 días y rampa de 56 días.
  Se reporta la forma elegida, su fecha de inicio y su fecha media (inicio + duración/2).
"""
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import pandas as pd
import statsmodels.api as sm

BASE = Path(sys.argv[1]); assert BASE.parts[-2] == "datos", "Solo se admite la carpeta datos/ de SDSC"
FORMAS = [("escalón", 1), ("rampa 7", 7), ("rampa 14", 14), ("rampa 28", 28), ("rampa 56", 56)]
CAND = pd.date_range("2027-02-01", "2027-05-23")
FIN = "2027-06-06"


def cargar():
    pos = pd.read_csv(BASE / "pos.csv", dtype=str); com = pd.read_csv(BASE / "comandas.csv", dtype=str)
    sen = pd.read_csv(BASE / "sensor.csv"); ctx = pd.read_csv(BASE / "contexto.csv")
    fol = pd.concat([pos[["ticket_id", "fecha"]], com[["ticket_id", "fecha"]]]).drop_duplicates("ticket_id")
    D = ctx.set_index("fecha").copy()
    D["union"] = fol.groupby("fecha").size(); D["pos"] = pos.drop_duplicates("ticket_id").groupby("fecha").size()
    D["sensor"] = sen.groupby("fecha").entradas.sum()
    D = D.fillna({"union": 0, "pos": 0, "sensor": 0}); D.index = pd.to_datetime(D.index)
    D["t"] = np.arange(len(D))
    X0 = pd.get_dummies(D.dia_semana, drop_first=True, dtype=float)
    X0["festivo"] = D.festivo; X0["lluvia"] = np.log1p(D.lluvia_mm); X0["temp"] = D.temp_max
    X0["precio_19abr"] = (D.index >= "2027-04-19").astype(float)
    X0["plantilla_8mar"] = (D.index >= "2027-03-08").astype(float)
    return D, sm.add_constant(X0)


D, X0 = cargar()
M = D.index <= FIN
XM = X0.loc[M]
DIAS = D.loc[M].index


def regresor(tau, L):
    dd = (DIAS - tau).days
    return np.clip((dd + 1) / L, 0, 1) if L > 1 else (dd >= 0).astype(float)


def ajusta(y, X):
    return sm.GLM(y, X, family=sm.families.Poisson()).fit()


def procedimiento(y, guardar_perfil=False):
    """Todas las formas, toda la ventana; devuelve la mejor de cada forma y la elegida."""
    res = {}
    f = ajusta(y, XM); res["sin cambio"] = dict(dev=f.deviance, k=0, tau=None, L=None, fit=f)
    Xt = XM.copy(); Xt["tend"] = D.loc[M, "t"].values; f = ajusta(y, Xt)
    res["tendencia"] = dict(dev=f.deviance, k=1, tau=None, L=None, fit=f)
    perfil = {}
    for forma, L in FORMAS:
        mejor = None
        for tau in CAND:
            Xs = XM.copy(); Xs["cambio"] = regresor(tau, L)
            if np.linalg.matrix_rank(Xs.values) < Xs.shape[1]:
                continue  # el cambio coincide con una covariable: no identificable por separado
            f = ajusta(y, Xs)
            if guardar_perfil and forma == "escalón": perfil[tau] = f.deviance
            if mejor is None or f.deviance < mejor["dev"]:
                mejor = dict(dev=f.deviance, k=2 if L == 1 else 3, tau=tau, L=L, fit=f)
        res[forma] = mejor
    elegida = min(res, key=lambda k: res[k]["dev"] + 2 * res[k]["k"])
    return res, elegida, perfil


def una_replica(args):
    semilla, mu = args
    rng = np.random.default_rng(semilla)
    y = pd.Series(rng.poisson(mu), index=mu.index)
    res, eleg, _ = procedimiento(y)
    r = res[eleg]
    efecto = (np.exp(r["fit"].params["cambio"]) - 1) * 100 if "cambio" in r["fit"].params else np.nan
    media = r["tau"] + pd.Timedelta(days=(r["L"] - 1) / 2) if r["tau"] is not None else None
    return eleg, r["tau"], media, efecto


def informe_serie(col):
    y = D.loc[M, col]
    res, eleg, perfil = procedimiento(y, guardar_perfil=True)
    print(f"\n== Serie: {col} (4 ene a 6 jun, n={len(y)}) ==")
    for k, r in res.items():
        ef = (np.exp(r["fit"].params["cambio"]) - 1) * 100 if "cambio" in r["fit"].params else np.nan
        disp = r["fit"].pearson_chi2 / r["fit"].df_resid
        ini = r["tau"].date() if r["tau"] is not None else "-"
        print(f"{k:10s} devianza={r['dev']:7.1f} criterio={r['dev'] + 2 * r['k']:7.1f} inicio={ini} "
              f"efecto={ef:6.1f}% dispersión={disp:.2f}")
    print(f"Forma elegida por el criterio: {eleg}")
    r = res["escalón"]["fit"].resid_pearson
    print("Autocorrelación de residuos del escalón: lag1={:.2f} lag7={:.2f}".format(r.autocorr(1), r.autocorr(7)))
    return res, eleg


def main():
    nrep = int(sys.argv[2]) if len(sys.argv) > 2 else 200
    nproc = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    res, _ = informe_serie("union")
    informe_serie("sensor")
    fe = res["escalón"]["fit"]
    ci = fe.conf_int().loc["precio_19abr"]
    print(f"\nEscalón de precios (19 abr) en el modelo con escalón de mayo: {(np.exp(fe.params['precio_19abr'])-1)*100:.1f}% "
          f"[{(np.exp(ci[0])-1)*100:.1f}, {(np.exp(ci[1])-1)*100:.1f}] (supone efecto inmediato y sin retardo)")
    m2 = (D.index >= "2027-06-07") & (D.index <= "2027-06-20")
    Xp = X0.loc[m2].copy(); Xp["cambio"] = 1.0
    print(f"Retrospectivo 7-20 jun con el escalón: esperado {fe.predict(Xp).sum():.0f}; "
          f"unión {D.loc[m2,'union'].sum():.0f}; POS {D.loc[m2,'pos'].sum():.0f}")

    for j, gen in enumerate(["escalón", "rampa 14", "rampa 56"]):
        mu = res[gen]["fit"].fittedvalues
        args = [(20271217 + i + 100000 * j, mu) for i in range(nrep)]
        with ProcessPoolExecutor(nproc) as ex:
            out = list(ex.map(una_replica, args))
        df = pd.DataFrame(out, columns=["forma", "inicio", "media", "efecto"])
        print(f"\n== Réplicas generadas desde: {gen} (inicio verdadero {res[gen]['tau'].date()}), n={nrep} ==")
        print("Forma elegida (%):", (df.forma.value_counts(normalize=True) * 100).round(1).to_dict())
        con = df.dropna(subset=["media"])
        q = lambda s, p: pd.Series(s).quantile(p).date()
        print(f"Fecha de inicio de la forma elegida, p5/p50/p95: {q(con.inicio,.05)} / {q(con.inicio,.5)} / {q(con.inicio,.95)}")
        print(f"Fecha media del cambio, p5/p50/p95: {q(con.media,.05)} / {q(con.media,.5)} / {q(con.media,.95)}")
        print(f"Efecto, p5/p50/p95: {np.nanpercentile(df.efecto,5):.1f} / {np.nanpercentile(df.efecto,50):.1f} / "
              f"{np.nanpercentile(df.efecto,95):.1f} %")


if __name__ == "__main__":
    main()
