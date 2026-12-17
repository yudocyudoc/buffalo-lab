"""Tamaño de una prueba por pares de turnos (M6). Uso: python -I scripts/tamano_prueba.py RUTA/datos/caso-01
Unidad: franja de 7 a 13 h de un día de lunes a sábado. Par: mismo día de la semana en semanas consecutivas.
Tramo estable: 10 may a 6 jun 2027 (después del cambio de mayo, antes de la falla de registro)."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats
base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype=str); com = pd.read_csv(base / "comandas.csv", dtype=str)
f = pd.concat([pos[["ticket_id", "fecha", "hora"]], com.rename(columns={"hora_emision": "hora"})[["ticket_id", "fecha", "hora"]]]).drop_duplicates("ticket_id")
f["fecha"] = pd.to_datetime(f.fecha); f["h"] = f.hora.str[:2].astype(int)
m = f[(f.h >= 7) & (f.h < 13) & (f.fecha >= "2027-05-10") & (f.fecha <= "2027-06-06") & (f.fecha.dt.day_of_week < 6)]
y = np.log(m.groupby("fecha").size())
d = pd.Series(y.values, index=y.index)
dif = (d - d.shift(freq="7D")).dropna()
sd = dif.std(ddof=1)
print(f"Franjas: {len(d)}; pares disponibles: {len(dif)}; DE de la diferencia en log: {sd:.3f}")
for efecto in [0.05, 0.10, 0.15]:
    delta = np.log(1 + efecto)
    n = ((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * sd / delta) ** 2
    print(f"Efecto {efecto:.0%}: pares necesarios ≈ {int(np.ceil(n))} (alfa 0.05 bilateral, potencia 0.8)")
# comandas: tiempo emisión-cierre por franja, como métrica de barra
com["fecha"] = pd.to_datetime(com.fecha)
t = (pd.to_timedelta(com.hora_cierre) - pd.to_timedelta(com.hora_emision)).dt.total_seconds() / 60
com["min"] = t; com["h"] = com.hora_emision.str[:2].astype(int)
c = com[(com.h >= 7) & (com.h < 13) & (com.fecha >= "2027-05-10") & (com.fecha <= "2027-06-06") & (com.fecha.dt.day_of_week < 6)]
md = c.groupby("fecha")["min"].mean()
dm = (md - md.shift(freq="7D")).dropna()
print(f"Emisión a cierre de comanda, 7-13 h: media {md.mean():.2f} min; DE diferencia entre pares {dm.std(ddof=1):.3f} min")
for efecto in [0.25, 0.5, 1.0]:
    n = ((stats.norm.ppf(0.975) + stats.norm.ppf(0.8)) * dm.std(ddof=1) / efecto) ** 2
    print(f"Reducción de {efecto} min: pares necesarios ≈ {int(np.ceil(n))}")
