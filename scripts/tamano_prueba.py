"""Tamaño de una prueba por pares de franjas (M6). Uso: python -I scripts/tamano_prueba.py RUTA/datos/caso-01
Revisión 2: la primera versión usaba diferencias entre semanas consecutivas que compartían mañanas
(no independientes). Ahora la variación entre días se estima con los residuos de un modelo de las compras
de 7 a 13 h (4 ene a 6 jun, lunes a sábado) con día de semana, festivo, lluvia, temperatura y el cambio de mayo;
la diferencia dentro de un par de días distintos tiene varianza 2σ² si los residuos son independientes
(se reporta su autocorrelación). Para la espera no hay instrumento válido en los registros (M2):
se usa la variación entre días que produce el modelo de colas del investigador como valor de planificación."""
import sys
from pathlib import Path
import numpy as np, pandas as pd, statsmodels.api as sm
from scipy import stats
base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype=str); com = pd.read_csv(base / "comandas.csv", dtype=str)
ctx = pd.read_csv(base / "contexto.csv", parse_dates=["fecha"]).set_index("fecha")
f = pd.concat([pos[["ticket_id", "fecha", "hora"]], com.rename(columns={"hora_emision": "hora"})[["ticket_id", "fecha", "hora"]]]).sort_values("hora").drop_duplicates("ticket_id")
f["fecha"] = pd.to_datetime(f.fecha); f["h"] = f.hora.str[:2].astype(int)
y = f[(f.h >= 7) & (f.h < 13)].groupby("fecha").size()
D = ctx.join(y.rename("n")).fillna({"n": 0}); D = D[(D.index <= "2027-06-06") & (D.index.day_of_week < 6)]
X = pd.get_dummies(D.dia_semana, drop_first=True, dtype=float)
X["festivo"] = D.festivo; X["lluvia"] = np.log1p(D.lluvia_mm); X["temp"] = D.temp_max
X["mayo"] = (D.index >= "2027-05-10").astype(float); X = sm.add_constant(X)
fit = sm.OLS(np.log(D.n), X).fit()
r = fit.resid; s = r.std(ddof=X.shape[1])
print(f"Días: {len(D)}; DE residual de log(compras 7-13 h): {s:.3f}; autocorrelación lag1={r.autocorr(1):.2f}, lag6={r.autocorr(6):.2f}")
z = stats.norm.ppf(0.975) + stats.norm.ppf(0.8)
for ef in (0.05, 0.10, 0.15):
    n = (z * np.sqrt(2) * s / np.log(1 + ef)) ** 2
    print(f"Compras: efecto {ef:.0%} → pares ≈ {int(np.ceil(n))}")
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.argv = [sys.argv[0], str(base)]
import modelo_colas as M
tot = [M.simula(np.random.default_rng(5000 + i), "habitual", 1.08, 1.0, 1.0).sum(axis=1).mean() for i in range(200)]
sd = np.std(tot, ddof=1)
print(f"Espera total diaria según el modelo (habitual): media {np.mean(tot):.2f} min, DE entre días {sd:.2f} min")
for ef in (0.25, 0.5, 1.0):
    n = (z * np.sqrt(2) * sd / ef) ** 2
    print(f"Espera total: diferencia de {ef} min → pares ≈ {int(np.ceil(n))} (planificación; recalcular con la medición real)")
