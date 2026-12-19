"""Socios activos en ventana de 28 días (E04). Uso: python -I scripts/socios_activos.py RUTA/datos/caso-01"""
import sys
from pathlib import Path
import pandas as pd
base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
pos = pd.read_csv(base / "pos.csv", dtype=str); com = pd.read_csv(base / "comandas.csv", dtype=str)
pos["fecha"] = pd.to_datetime(pos.fecha); com["fecha"] = pd.to_datetime(com.fecha)
s = pos.dropna(subset=["socio_id"]).drop_duplicates(["ticket_id"])
huer = com[~com.ticket_id.isin(pos.ticket_id)].drop_duplicates("ticket_id")
def activos(c):
    c = pd.Timestamp(c); a = c - pd.Timedelta(days=27)
    return set(s[(s.fecha >= a) & (s.fecha <= c)].socio_id), int(((huer.fecha >= a) & (huer.fecha <= c)).sum())
prev = None
for c in ["2027-05-09", "2027-06-06", "2027-07-04"]:
    A, h = activos(c)
    extra = f" entradas={len(A - prev)} salidas={len(prev - A)}" if prev is not None else ""
    print(f"{c}: observados={len(A)} folios_sin_POS={h} intervalo={len(A)}-{len(A)+h}{extra}")
    prev = A
print("Tickets con socio por mes (%):")
t = pos.drop_duplicates("ticket_id"); print((t.groupby(t.fecha.dt.to_period("M")).socio_id.apply(lambda x: x.notna().mean()) * 100).round(1).to_string())
