"""Reconstrucción de compras desde POS, comandas y sensor de SDSC (caso-01).

Uso: python -I scripts/reconstruccion_registros.py RUTA_A_SDSC/datos/caso-01
Solo lee datos/ (lo que la cafetería registró). Nunca lee verdad/ ni casos/.
"""
import sys
from pathlib import Path
import pandas as pd

base = Path(sys.argv[1])
assert base.parts[-2] == "datos", "Solo se admite la carpeta datos/ de SDSC"
pos = pd.read_csv(base / "pos.csv", dtype=str)
com = pd.read_csv(base / "comandas.csv", dtype=str)
sen = pd.read_csv(base / "sensor.csv")
for t in (pos, com, sen):
    t["fecha"] = pd.to_datetime(t["fecha"])

print("== Diccionario de eventos ==")
print(f"POS: {len(pos)} líneas, {pos.ticket_id.nunique()} folios distintos")
print(f"Comandas: {len(com)} bebidas, {com.ticket_id.nunique()} folios distintos")
fechas_pos = pos.groupby("ticket_id").fecha.nunique()
fechas_com = com.groupby("ticket_id").fecha.nunique()
print("Folios POS con más de una fecha:", int((fechas_pos > 1).sum()))
print("Folios de comanda con más de una fecha:", int((fechas_com > 1).sum()))
ambos = pos.groupby("ticket_id").fecha.min().to_frame("f_pos").join(
    com.groupby("ticket_id").fecha.min().to_frame("f_com"), how="inner")
print("Folios en ambas fuentes con fecha distinta:", int((ambos.f_pos != ambos.f_com).sum()))
print("Artículos en POS:", sorted(pos.articulo.unique()))
print("Artículos en comandas:", sorted(com.articulo.unique()))

tp = pos.groupby("ticket_id").fecha.min()
tc = com.groupby("ticket_id").fecha.min()
fecha = pd.concat([tp, tc]).groupby(level=0).min()
bebidas = set(com.articulo.unique())
tp_beb = set(pos[pos.articulo.isin(bebidas)].ticket_id)

def ventana(a, b):
    a, b = pd.Timestamp(a), pd.Timestamp(b)
    P = set(tp[(tp >= a) & (tp <= b)].index)
    C = set(tc[(tc >= a) & (tc <= b)].index)
    U = P | C
    e = int(sen[(sen.fecha >= a) & (sen.fecha <= b)].entradas.sum())
    # captura-recaptura solo sobre la población que ambas listas pueden ver: tickets con bebida
    Pb = P & tp_beb
    m = len(Pb & C)
    chap = (len(Pb) + 1) * (len(C) + 1) / (m + 1) - 1
    return dict(desde=a.date(), hasta=b.date(), pos=len(P), solo_comandas=len(C - P),
                union=len(U), entradas=e, pos_con_bebida=len(Pb), comandas=len(C),
                ambas=m, chapman_bebida=round(chap, 1), solo_pos_sin_bebida=len(P - tp_beb))

print("\n== E01: ventanas de 14 días ==")
w = pd.DataFrame([ventana(*x) for x in [("2027-04-05", "2027-04-18"), ("2027-05-24", "2027-06-06"),
                                         ("2027-06-07", "2027-06-20"), ("2027-06-21", "2027-07-04")]])
print(w.to_string(index=False))

print("\n== E02: ventanas de 28 días ==")
w2 = pd.DataFrame([ventana(*x) for x in [("2027-05-04", "2027-05-31"), ("2027-06-01", "2027-06-28")]])
print(w2.to_string(index=False))
d_pos = w2.pos[0] - w2.pos[1]
d_uni = w2.union[0] - w2.union[1]
print(f"Diferencia POS: {d_pos}; diferencia unión: {d_uni}; atribuible a cobertura: {d_pos - d_uni}")

print("\n== Folios solo en comandas por día (junio) ==")
solo = pd.Series(sorted(set(tc.index) - set(tp.index)))
sd = tc[solo].value_counts().sort_index()
print(sd[sd.index >= "2027-05-25"].to_string())

print("\n== Controles de integridad adicionales ==")
num = sorted(int(x[1:]) for x in set(pos.ticket_id) | set(com.ticket_id))
print(f"Secuencia de folios: {num[0]} a {num[-1]}, {len(num)} distintos, huecos: {num[-1] - num[0] + 1 - len(num)}")
print(f"Folios solo en POS: {len(set(pos.ticket_id) - set(com.ticket_id))}; "
      f"de ellos sin bebida: {len(set(pos.ticket_id) - set(com.ticket_id) - tp_beb)}")
print(f"Folios solo en comandas: {len(set(com.ticket_id) - set(pos.ticket_id))}")
cerr = com.dropna(subset=["hora_cierre"])
print(f"Comandas sin cierre: {len(com) - len(cerr)}; cierres que comparten segundo y barista con otro: "
      f"{cerr.duplicated(['fecha', 'hora_cierre', 'barista_id'], keep=False).mean() * 100:.1f} %")
orf = com[~com.ticket_id.isin(pos.ticket_id)]
print("Huérfanos por barista:", orf.barista_id.value_counts().to_dict())
print("Huérfanos por hora:", orf.hora_emision.str[:2].value_counts().sort_index().to_dict())

print("\n== Sensibilidad: validez de las comandas huérfanas del 7 al 20 jun ==")
ref = int(w.union[1]); P = int(w.pos[2]); H = int(w.solo_comandas[2])
for q in (0, .25, .5, .75, 1):
    est = P + q * H
    print(f"{q:>4.0%} válidas: {est:,.0f} compras ({(est / ref - 1) * 100:+.1f} % frente a {ref:,})")
print(f"Validez necesaria para igualar el periodo anterior: {(ref - P) / H * 100:.1f} %")
