"""Experimento en el mundo SDSC: equivale a la prueba en campo, no al modelo del investigador (M5).
Uso: python -I scripts/experimento_mundo.py RUTA_A_SDSC [SEMILLAS]
Corre el caso-01 hasta el 1 ago 2027 con y sin el cambio de plantilla (E03 de barra a caja, 7 a 13 h,
desde el 5 jul), con semillas emparejadas. Mide, como lo haría una observación en campo, el tiempo hasta pagar
y de pago a entrega de quienes llegan de 7 a 13 h de lunes a sábado y compran, del 5 jul al 1 ago.
Este script lee la configuración y la verdad del mundo: hace de prueba en campo y no forma parte del análisis del investigador."""
import sys, json, copy
from pathlib import Path
import numpy as np, pandas as pd
raiz = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(raiz))
from sdsc.registros import generar
nsem = int(sys.argv[2]) if len(sys.argv) > 2 else 5
cfg0 = json.loads((raiz / "casos" / "caso-01.json").read_text(encoding="utf-8")); cfg0["fin"] = "2027-08-01"
e03 = [t for t in cfg0["turnos"] if t["persona"] == "E03"][0]
cambio = {"tipo": "plantilla", "desde": "2027-07-05", "quitar": ["E03"],
          "agregar": [{"persona": "E03", "puesto": "caja", "inicio": e03["inicio"], "fin": e03["fin"], "ritmo": e03["ritmo"]}]}
def mide(R):
    v = pd.DataFrame(R["visitas"]); v["f"] = pd.to_datetime(v.dia)
    v = v[(v.f >= "2027-07-05") & (v.f <= "2027-08-01")]
    m = v[(v.f.dt.day_of_week < 6) & (v.llega >= 7 * 3600) & (v.llega < 13 * 3600) & (v.resultado == "compro")]
    pagar = (m.paga - m.llega) / 60; ent = (m.entrega - m.paga) / 60
    return pagar.mean(), ent.mean(), (pagar + ent).mean(), int((v.resultado == "compro").sum()), int((v.resultado != "compro").sum())
filas = []
for k in range(nsem):
    for pol in ("habitual", "barista a caja"):
        cfg = copy.deepcopy(cfg0); cfg["semilla"] = cfg0["semilla"] + k
        if pol != "habitual": cfg["cambios"] = cfg["cambios"] + [cambio]
        filas.append((k, pol, *mide(generar(cfg)[1])))
df = pd.DataFrame(filas, columns=["semilla", "politica", "hasta_pagar", "pago_entrega", "total", "compras_28d", "visitas_sin_compra"])
print(df.round(2).to_string(index=False))
print(df.groupby("politica").mean(numeric_only=True).drop(columns="semilla").round(2).to_string())
d = df.pivot(index="semilla", columns="politica", values="total"); dd = d["barista a caja"] - d["habitual"]
print(f"Diferencia en total por semilla: {dd.round(2).tolist()}; media {dd.mean():.2f}")
