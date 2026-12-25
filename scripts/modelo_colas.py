"""Modelo de colas del investigador (M5), construido solo con datos/ de SDSC.

Uso: python -I scripts/modelo_colas.py RUTA/datos/caso-01 [SEMILLAS]

Estima desde los registros:
- Llegadas: entradas del sensor por bloque de 5 minutos, perfil medio de lunes a sábado del 21 jun al 4 jul.
- Cobro: intervalos entre emisiones consecutivas de un mismo cajero cuando el sensor marca 2 o más en fila.
- Preparación por artículo: intervalo entre cierres consecutivos de un mismo barista cuando el lote cerrado
  tiene una sola bebida que ya esperaba (emitida antes del cierre anterior). Ver M2 sobre cierres en lote.
- Bebidas por ticket: comandas.
Supuestos acotados (envolvente): escala de llegadas 1.04 a 1.12 (las compras de 7 a 13 h superan en 4 % a
las entradas del sensor, así que el sensor pierde al menos eso; hasta 8 % más por visitas sin compra), escala de
preparación 0.85 a 1.15, ritmo de cobro de una barista que pasa a caja 1.0 a 1.3 veces el de un cajero.
Supuestos fijos: un barista prepara una bebida a la vez; colas FIFO; nadie abandona; demanda exógena
(el modelo no predice compras futuras).
Políticas, de lunes a sábado de 7 a 13 h: habitual (1 caja, 2 barra) y mover una barista a caja (2 caja, 1 barra).
Métricas: para llegadas de 7 a 13 h, minutos hasta pagar, de pago a entrega y total.
"""
import sys, heapq, itertools
from pathlib import Path
import numpy as np, pandas as pd

base = Path(sys.argv[1]); assert base.parts[-2] == "datos"
NSEM = int(sys.argv[2]) if len(sys.argv) > 2 else 20
c = pd.read_csv(base / "comandas.csv", dtype=str); p = pd.read_csv(base / "pos.csv", dtype=str)
s = pd.read_csv(base / "sensor.csv")

# --- Llegadas ---
s["f"] = pd.to_datetime(s.fecha)
s2 = s[(s.f >= "2027-06-21") & (s.f <= "2027-07-04") & (s.f.dt.day_of_week < 6)]
s2 = s2.assign(b=(pd.to_timedelta(s2.hora + ":00").dt.total_seconds() // 300).astype(int))
perfil = s2.groupby("b").entradas.mean()  # llegadas medias por bloque de 5 min
perfil = perfil[(perfil.index >= 84) & (perfil.index < 168)]  # 7:00 a 14:00

# --- Cobro ---
e = c.groupby("ticket_id").agg(fecha=("fecha", "first"), em=("hora_emision", "min"))
e["sec"] = pd.to_timedelta(e.em).dt.total_seconds()
e["caj"] = p.drop_duplicates("ticket_id").set_index("ticket_id").cajero_id
e = e.dropna(subset=["caj"]).sort_values(["fecha", "caj", "sec"])
e["gap"] = e.groupby(["fecha", "caj"]).sec.diff(); e["b"] = e.sec // 300
sf = s.assign(b=pd.to_timedelta(s.hora + ":00").dt.total_seconds() // 300)
e = e.merge(sf[["fecha", "b", "personas_en_fila"]], on=["fecha", "b"], how="left")
e = e[(e.fecha >= "2027-05-10") & (e.fecha <= "2027-07-04")]
COBRO = e[(e.personas_en_fila >= 2) & (e.gap < 600)].gap.dropna().values

# --- Preparación por artículo ---
k = c.dropna(subset=["hora_cierre"]); k = k[(k.fecha >= "2027-05-10") & (k.fecha <= "2027-07-04")].copy()
k["em"] = pd.to_timedelta(k.hora_emision).dt.total_seconds(); k["ci"] = pd.to_timedelta(k.hora_cierre).dt.total_seconds()
prep = []
for _, g in k.groupby(["fecha", "barista_id"]):
    lot = g.groupby("ci").agg(n=("em", "size"), em=("em", "max"), art=("articulo", "first")).sort_index()
    t = lot.index.values
    for i in range(1, len(lot)):
        if lot.n.iloc[i] == 1 and lot.em.iloc[i] < t[i - 1]:
            prep.append((lot.art.iloc[i], t[i] - t[i - 1]))
prep = pd.DataFrame(prep, columns=["art", "s"])
PREP = {a: g.s.values for a, g in prep.groupby("art")}
TODAS = prep.s.values
arts = c[(c.fecha >= "2027-05-10")].articulo.value_counts(normalize=True)
nbeb = c.groupby("ticket_id").size().value_counts(normalize=True).sort_index()


def simula(rng, politica, esc_lleg, esc_prep, ritmo_nueva):
    """Un día de 7:00 a 14:00. Devuelve métricas de las llegadas de 7 a 13 h."""
    lleg = []
    for b, lam in perfil.items():
        n = rng.poisson(lam * esc_lleg)
        lleg += list(b * 300 + rng.uniform(0, 300, n))
    lleg.sort()
    # servidores: (puesto, ritmo, inicio, fin)
    if politica == "habitual":
        caja = [(1.0, 7, 14)]; barra = [(1.0, 7, 13), (1.0, 7, 14)]
    else:
        caja = [(1.0, 7, 14), (ritmo_nueva, 7, 13)]; barra = [(1.0, 7, 14)]
    libres_caja = [i for i in range(len(caja))]; libres_barra = [i for i in range(len(barra))]
    cola_caja, cola_barra = [], []
    ev = []; cnt = itertools.count()
    for i, t in enumerate(lleg):
        heapq.heappush(ev, (t, next(cnt), "llega", i))
    for i, (_, a, f) in enumerate(caja):
        heapq.heappush(ev, (f * 3600, next(cnt), "fin_caja", i))
    for i, (_, a, f) in enumerate(barra):
        heapq.heappush(ev, (f * 3600, next(cnt), "fin_barra", i))
    paga, pend, entrega = {}, {}, {}
    activos_caja = set(range(len(caja))); activos_barra = set(range(len(barra)))

    def libre(lista, activos):
        for j in sorted(lista):
            if j in activos:
                lista.remove(j); return j
        return None

    def atiende_caja(t):
        while cola_caja:
            j = libre(libres_caja, activos_caja)
            if j is None: return
            i = cola_caja.pop(0)
            d = rng.choice(COBRO) * caja[j][0]
            heapq.heappush(ev, (t + d, next(cnt), "pagado", (i, j)))

    def atiende_barra(t):
        while cola_barra:
            j = libre(libres_barra, activos_barra)
            if j is None: return
            i, a = cola_barra.pop(0)
            m = PREP.get(a, TODAS)
            d = rng.choice(m if len(m) >= 10 else TODAS) * esc_prep * barra[j][0]
            heapq.heappush(ev, (t + d, next(cnt), "lista", (i, j)))

    while ev:
        t, _, q, x = heapq.heappop(ev)
        if q == "llega":
            cola_caja.append(x); atiende_caja(t)
        elif q == "pagado":
            i, j = x; paga[i] = t
            if j in activos_caja: libres_caja.append(j)
            n = rng.choice(nbeb.index.values, p=nbeb.values)
            pend[i] = n
            for a in rng.choice(arts.index.values, size=n, p=arts.values):
                cola_barra.append((i, a))
            atiende_caja(t); atiende_barra(t)
        elif q == "lista":
            i, j = x; pend[i] -= 1
            if pend[i] == 0: entrega[i] = t
            if j in activos_barra: libres_barra.append(j)
            atiende_barra(t)
        elif q == "fin_caja":
            activos_caja.discard(x)
            if x in libres_caja: libres_caja.remove(x)
            if not activos_caja:  # sin cajeros: el turno siguiente (fuera del modelo) atiende al instante
                activos_caja.add(0); libres_caja.append(0)
        elif q == "fin_barra":
            activos_barra.discard(x)
            if x in libres_barra: libres_barra.remove(x)
            if not activos_barra:
                activos_barra.add(0); libres_barra.append(0)
    filas = [(paga[i] - t0, entrega[i] - paga[i]) for i, t0 in enumerate(lleg) if t0 < 13 * 3600 and i in entrega]
    return np.array(filas) / 60


def main():
    print(f"Llegadas medias 7-13 h por día (sensor, lun-sáb 21 jun-4 jul): {perfil[perfil.index < 156].sum():.1f}")
    print(f"Cobro: n={len(COBRO)}, mediana {np.median(COBRO):.0f} s; preparación: n={len(TODAS)}, mediana {np.median(TODAS):.0f} s")
    print("Preparación mediana por artículo (s):", {a: int(np.median(v)) for a, v in PREP.items()})
    rejilla = [(l, pr, r) for l in (1.04, 1.12) for pr in (0.85, 1.0, 1.15) for r in (1.0, 1.3)]
    filas = []
    for (l, pr, r) in rejilla:
        for sem in range(NSEM):
            res = {}
            for pol in ("habitual", "barista a caja"):
                rng = np.random.default_rng(1000 + sem)  # semillas emparejadas entre políticas
                m = simula(rng, pol, l, pr, r)
                res[pol] = (m[:, 0].mean(), m[:, 1].mean(), (m[:, 0] + m[:, 1]).mean())
            filas.append((l, pr, r, sem, *res["habitual"], *res["barista a caja"]))
    df = pd.DataFrame(filas, columns=["lleg", "prep", "ritmo", "sem", "h_pagar", "h_entrega", "h_total",
                                      "b_pagar", "b_entrega", "b_total"])
    g = df.groupby(["lleg", "prep", "ritmo"]).mean().drop(columns="sem")
    g["delta_total"] = g.b_total - g.h_total
    print("\nMedias por escenario (min):")
    print(g.round(2).to_string())
    print("\nENVOLVENTE sobre escenarios (mín a máx de las medias por escenario):")
    for col, nom in [("h_pagar", "Habitual, hasta pagar"), ("h_entrega", "Habitual, pago a entrega"), ("h_total", "Habitual, total"),
                     ("b_pagar", "Barista a caja, hasta pagar"), ("b_entrega", "Barista a caja, pago a entrega"),
                     ("b_total", "Barista a caja, total"), ("delta_total", "Diferencia en total")]:
        print(f"  {nom}: {g[col].min():.2f} a {g[col].max():.2f}")


if __name__ == "__main__":
    main()
