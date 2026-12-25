"""Caja y barra: cuánto se espera en cada estación, hoy y si una persona cambia de puesto.

Parte de `scripts/modelo_colas.py` (piloto), que se conserva igual. Cambian cuatro cosas:
- el tiempo de cobro sale solo de cobros sin huecos ociosos (`cobros_sin_ocio`);
- la preparación se calibra con lo que tardó cada bebida según las comandas, no con un margen fijo de 15 %;
- la demanda que viene se acota con lo que el propio negocio varía de una semana a otra, no con un margen elegido para caso-01;
- cada estación se informa por separado, con la cola y no solo la media.

La banda es para el promedio de las cuatro semanas siguientes si nada más cambia.
"""
import heapq
import itertools

import numpy as np
import pandas as pd

BLOQUE = 300                       # segundos entre fotos del sensor
ABRE, MIDE_HASTA, CIERRA = 7, 13, 14
DIAS_QUE_PROYECTA = 24             # cuatro semanas de lunes a sábado
ERROR_DEL_MODELO_EN_BARRA = 0.077   # lo que faltaba al intervalo en 15 cafeterías de depuración (501 a 514 y caso-01): error 8.5 %, declarado 3.7 %
RITMO_EN_OTRO_PUESTO = (0.85, 1.3)  # tiempo de quien cambia de puesto frente a quien ya estaba; juicio: nadie lo ha medido


def _seg(horas):
    return pd.to_timedelta(horas).dt.total_seconds()


def cobros_sin_ocio(comandas, pos, sensor, desde=None, hasta=None, solo_manana=False):
    """Duración de los cobros hechos uno detrás de otro, en segundos. `solo_manana`: de lunes a sábado de 7 a 13, con quienes cobran a esa hora.

    La foto del sensor dice cuántas personas hay en fila. El primer cobro después de la foto ya estaba en curso y se descarta.
    Los L-1 siguientes son de gente que ya esperaba: el cajero no tuvo descanso entre ellos. Se usa L-1 y no L porque la foto
    puede contar a quien está pagando. Con dos cajeros trabajando a la vez no se sabe quién atendió a la fila, y no se usa.
    """
    e = comandas.groupby("ticket_id").agg(fecha=("fecha", "first"), em=("hora_emision", "min"))
    e["s"] = _seg(e.em)
    t = pos.drop_duplicates("ticket_id").set_index("ticket_id")
    e["caj"] = t.cajero_id
    sin = t[~t.index.isin(e.index)]                       # tickets sin bebida: no dejan comanda, pero ocuparon la caja
    otros = {f: np.sort(_seg(g.hora + ":00").values) for f, g in sin.groupby("fecha")}
    e = e.dropna(subset=["caj"])
    fotos = sensor[sensor.personas_en_fila >= 2].copy()
    fotos["s"] = _seg(fotos.hora + ":00")
    if desde:
        fotos = fotos[fotos.fecha >= desde]
    if hasta:
        fotos = fotos[fotos.fecha <= hasta]
    if solo_manana:
        fotos = fotos[(fotos.s < MIDE_HASTA * 3600) & (pd.to_datetime(fotos.fecha).dt.dayofweek < 6)]
    out, usados = [], set()
    por_dia = {f: g.sort_values("s") for f, g in e.groupby("fecha")}
    for f, g in fotos.groupby("fecha"):
        if f not in por_dia:
            continue
        s, caj, o = por_dia[f].s.values, por_dia[f].caj.values, otros.get(f, np.array([]))
        for t, n in zip(g.s.values, g.personas_en_fila.values):
            i = int(np.searchsorted(s, t, "right"))
            for k in range(i + 1, min(i + n, len(s))):
                if len(set(caj[i:k + 1])) > 1 or s[k] - s[k - 1] > 2 * BLOQUE:
                    break
                if ((o >= s[k - 1] // 60 * 60) & (o <= s[k])).any():
                    break                                 # entre los dos hubo un cobro sin comanda: el hueco contiene dos
                if (f, k) not in usados:
                    usados.add((f, k))
                    out.append(s[k] - s[k - 1])
    return np.array(out, float)


def sola(comandas):
    """Comandas que sí dicen a qué hora salió una bebida: cerradas sin otra en el mismo segundo y de tickets de una sola bebida.

    De un par, a veces se cierra una y la otra se olvida: la primera parece una bebida sola que tardó el tiempo de dos.
    """
    una = comandas.groupby("ticket_id").ticket_id.transform("size") == 1
    aparte = comandas.groupby(["fecha", "barista_id", "hora_cierre"]).ticket_id.transform("size") == 1
    return comandas.hora_cierre.notna() & una & aparte


def preparaciones(comandas, desde, hasta):
    """Tiempo por bebida: cierres seguidos de un mismo barista cuando la bebida, que iba sola, ya esperaba."""
    k = comandas.assign(sola=sola(comandas)).dropna(subset=["hora_cierre"])
    k = k[(k.fecha >= desde) & (k.fecha <= hasta)].copy()
    k["em"], k["ci"] = _seg(k.hora_emision), _seg(k.hora_cierre)
    out = []
    for (_, quien), g in k.groupby(["fecha", "barista_id"]):
        lote = g.groupby("ci").agg(sola=("sola", "all"), em=("em", "max"), art=("articulo", "first")).sort_index()
        t = lote.index.values
        for i in range(1, len(lote)):
            if lote.sola.iloc[i] and lote.em.iloc[i] < t[i - 1]:
                out.append((lote.art.iloc[i], t[i] - t[i - 1], quien))
    return pd.DataFrame(out, columns=["art", "s", "quien"])


def dos_iguales(comandas, prep, todas, desde, hasta):
    """Cuánto tarda un par de bebidas iguales del mismo ticket frente a una sola. En los registros se cierran en el mismo segundo."""
    k = comandas.dropna(subset=["hora_cierre"])
    k = k[(k.fecha >= desde) & (k.fecha <= hasta)].copy()
    k["em"], k["ci"] = _seg(k.hora_emision), _seg(k.hora_cierre)
    pares, solas = [], []
    for _, g in k.groupby(["fecha", "barista_id"]):
        lote = g.groupby("ci").agg(n=("em", "size"), em=("em", "max"), art=("articulo", "first"), arts=("articulo", "nunique"), tk=("ticket_id", "nunique")).sort_index()
        t = lote.index.values
        for i in range(1, len(lote)):
            q = lote.iloc[i]
            if q.n == 2 and q.arts == 1 and q.tk == 1 and q.em < t[i - 1]:
                m = prep.get(q.art, todas)
                pares.append(t[i] - t[i - 1])
                solas.append((m if len(m) >= 10 else todas).mean())
    return (float(np.sum(pares) / np.sum(solas)), len(pares)) if len(pares) >= 15 else (2.0, len(pares))


class Modelo:
    def __init__(self, tablas, desde, hasta):
        """tablas: comandas, pos, sensor y turnos. `desde` y `hasta` marcan el nivel de demanda que se usa."""
        c, p, s, t = (tablas[k] for k in ("comandas", "pos", "sensor", "turnos"))
        self.periodo = (desde, hasta)
        dia = pd.to_datetime(s.fecha).dt.dayofweek
        reciente = (pd.Timestamp(hasta) - pd.Timedelta(days=13)).strftime("%Y-%m-%d")
        h = s[(s.fecha >= reciente) & (s.fecha <= hasta) & (dia < 6)]
        def perfil(h):
            x = h.groupby((_seg(h.hora + ":00") // BLOQUE).astype(int)).entradas.mean()
            return x[(x.index >= ABRE * 12) & (x.index < CIERRA * 12)]
        self.perfil, perfil_del_nivel = perfil(h), perfil(s[(s.fecha >= desde) & (s.fecha <= hasta) & (dia < 6)])
        self.demanda = self._demanda(s, p, desde, hasta)
        self.cobro = cobros_sin_ocio(c, p, s, hasta=hasta, solo_manana=True)
        if len(self.cobro) < 30:
            raise ValueError(f"solo hay {len(self.cobro)} cobros sin huecos; hacen falta 30")
        self.error_cobro = float(self.cobro.std(ddof=1) / np.sqrt(len(self.cobro)) / self.cobro.mean())
        q = preparaciones(c, desde, hasta)
        # cuánto tarda cada barista frente al promedio de las mismas bebidas, y su error
        rel = q.s / q.groupby("art").s.transform("mean")
        self.ritmo_barra = {k: (float(g.mean()), float(g.std(ddof=1) / np.sqrt(len(g)))) for k, g in rel.groupby(q.quien) if len(g) >= 30}
        self.prep, self.todas = {a: g.s.values for a, g in q.groupby("art")}, q.s.values
        # si no hay pares suficientes se supone que no se gana nada por hacerlas juntas
        self.par, self.pares_vistos = dos_iguales(c, self.prep, self.todas, (pd.Timestamp(desde) - pd.Timedelta(days=56)).strftime("%Y-%m-%d"), hasta)
        u = c[(c.fecha >= desde) & (c.fecha <= hasta)]
        self.arts = u.articulo.value_counts(normalize=True)
        g = u.groupby("ticket_id").articulo
        self.por_ticket = g.size().value_counts(normalize=True).sort_index()
        dos = g.size() == 2
        self.iguales = float((g.nunique()[dos] == 1).mean()) if dos.any() else 0.0        # de los tickets de dos bebidas, cuántos llevan la misma
        # personas programadas por puesto, de lunes a sábado: (entra, sale) más frecuente de cada una
        t = t[(t.fecha >= reciente) & (t.fecha <= hasta) & (pd.to_datetime(t.fecha).dt.dayofweek < 6)]
        hora = lambda x: int(round(_seg(pd.Series([x + ":00"])).iloc[0] / 3600))
        dias = t.fecha.nunique()
        self.turnos = {"caja": [], "barra": []}
        for (quien, puesto), g in t[t.persona_id != "suplente"].groupby(["persona_id", "puesto"]):
            a, z = hora(g.entrada.mode()[0]), hora(g.salida.mode()[0])
            if a < MIDE_HASTA and len(g) >= dias / 2:
                self.turnos[puesto].append((a, min(z, CIERRA), quien))
        for k, v in self.turnos.items():
            if not v:
                raise ValueError(f"no hay turnos de {k} antes de las {MIDE_HASTA}")
            v.sort(key=lambda x: x[1])
        self._calibra_barra(c, desde, hasta, perfil_del_nivel)

    def _demanda(self, s, p, desde, hasta):
        """Logaritmo del factor sobre lo que contó el sensor las dos últimas semanas, su error y sus grados de libertad."""
        def semanas(t, valor):
            x = t[(t.fecha >= desde) & (t.fecha <= hasta) & (t.hora >= f"{ABRE:02d}:00") & (t.hora < f"{MIDE_HASTA:02d}:00") & (pd.to_datetime(t.fecha).dt.dayofweek < 6)]
            d = valor(x)
            return d.groupby(pd.to_datetime(d.index).to_period("W")).mean()
        ent = semanas(s, lambda x: x.groupby("fecha").entradas.sum())
        tk = semanas(p, lambda x: x.groupby("fecha").ticket_id.nunique())
        # el sensor no ve a todos: si la caja cobró a más gente de la que entró, faltan entradas. Las semanas con folios perdidos pesan menos
        self.sensor_corto = max(1.0, float((tk / ent).median()))
        if len(ent) < 4:
            raise ValueError("hacen falta cuatro semanas para saber cuánto varía la demanda")
        r = float(np.log(ent).std(ddof=1)) * np.sqrt(1 / 2 + 1 / 4)        # de dos semanas a las cuatro siguientes
        return float(np.log(self.sensor_corto)), r, len(ent) - 1

    def _calibra_barra(self, c, desde, hasta, perfil):
        """Busca el factor de preparación con el que el modelo reproduce lo que tardaron las bebidas, de emitida a cerrada."""
        k = c[sola(c) & (c.fecha >= desde) & (c.fecha <= hasta) & (pd.to_datetime(c.fecha).dt.dayofweek < 6)].copy()
        k["em"], k["ci"] = _seg(k.hora_emision), _seg(k.hora_cierre)
        k = k[(k.em >= ABRE * 3600) & (k.em < MIDE_HASTA * 3600)]
        x = (k.ci - k.em) / 60
        dias = x.groupby(k.fecha).mean()
        if len(x) < 100 or len(dias) < 6:
            raise ValueError("hay pocas comandas cerradas una por una para calibrar la barra")
        medio, error = float(x.mean()), float(dias.std(ddof=1) / np.sqrt(len(dias)))
        self.barra_registrada = medio, error
        reciente, self.perfil = self.perfil, perfil          # se calibra con la demanda de los mismos días que las comandas
        prueba = np.array([.7, .85, 1.0, 1.15, 1.3, 1.5])
        sale = [np.mean(np.concatenate([self.dia(np.random.default_rng(5000 + j), "igual que hoy", self.sensor_corto, f, 1.0, 1.0, bebidas=True) for j in range(40)])) for f in prueba]
        self.perfil = reciente
        if not sale[0] <= medio <= sale[-1]:
            raise ValueError(f"la barra tarda {medio:.2f} min según las comandas y el modelo solo llega de {sale[0]:.2f} a {sale[-1]:.2f}")
        abajo, self.escala_prep, arriba = np.interp([medio - error, medio, medio + error], sale, prueba)
        self.error_prep = float((arriba - abajo) / 2)

    def plantilla(self, politica, ritmo, de_cada_quien):
        """(tiempo relativo, entra, sale) de cada quien. En barra, el que muestran sus comandas; se mueve a quien sale más temprano."""
        caja, barra = [(1.0, a, z) for a, z, _ in self.turnos["caja"]], [(de_cada_quien.get(q, 1.0), a, z) for a, z, q in self.turnos["barra"]]
        if politica == "una persona de barra a caja":
            if len(barra) < 2:
                raise ValueError("solo hay una persona en barra")
            _, a, z = barra.pop(0)
            caja.append((ritmo, a, z))
        return caja, barra

    def dia(self, rng, politica, llegadas, prep, ritmo, cobro, de_cada_quien=None, bebidas=False):
        """Un día: minutos hasta pagar y de pago a entrega, de quienes llegan de 7 a 13 h."""
        lleg = sorted(t for b, lam in self.perfil.items() for t in b * BLOQUE + rng.uniform(0, BLOQUE, rng.poisson(lam * llegadas)))
        puestos = dict(zip(("caja", "barra"), self.plantilla(politica, ritmo, de_cada_quien or {k: v for k, (v, _) in self.ritmo_barra.items()})))
        ev, cnt = [], itertools.count()
        mete = lambda t, q, x: heapq.heappush(ev, (t, next(cnt), q, x))
        libres, activos, cola = {k: [] for k in puestos}, {k: set() for k in puestos}, {"caja": [], "barra": []}
        for k, v in puestos.items():
            for i, (_, a, z) in enumerate(v):
                mete(a * 3600, "entra", (k, i))
                mete(z * 3600, "sale", (k, i))
        for i, t in enumerate(lleg):
            mete(t, "llega", i)
        paga, pend, entrega, pide_uno, tarda = {}, {}, {}, {}, []
        nombres, pesos = self.arts.index.values, self.arts.values
        ntk, ptk = self.por_ticket.index.values, self.por_ticket.values

        def atiende(k, t):
            while cola[k] and libres[k]:
                j = min(libres[k])
                libres[k].remove(j)
                x = cola[k].pop(0)
                if k == "caja":
                    mete(t + rng.choice(self.cobro) * cobro * puestos[k][j][0], "pagado", (x, j))
                else:
                    lote = [x[0]]
                    if cola[k] and cola[k][0][1] == x[1]:            # dos iguales seguidas se preparan juntas
                        lote.append(cola[k].pop(0)[0])
                    m = self.prep.get(x[1], self.todas)
                    dura = rng.choice(m if len(m) >= 10 else self.todas) * (self.par if len(lote) == 2 else 1)
                    mete(t + dura * prep * puestos[k][j][0], "lista", (lote, j))
        while ev:
            t, _, q, x = heapq.heappop(ev)
            if q == "llega":
                cola["caja"].append(x)
            elif q == "entra":
                activos[x[0]].add(x[1])
                libres[x[0]].append(x[1])
            elif q == "sale":
                k, j = x
                activos[k].discard(j)
                if j in libres[k]:
                    libres[k].remove(j)
                if not activos[k]:               # el turno siguiente queda fuera del modelo: alguien sigue atendiendo
                    activos[k].add(j)
                    libres[k].append(j)
            elif q == "pagado":
                i, j = x
                paga[i], pend[i] = t, int(rng.choice(ntk, p=ptk))
                if j in activos["caja"]:
                    libres["caja"].append(j)
                pide_uno[i] = pend[i] == 1
                pide = rng.choice(nombres, size=pend[i], p=pesos)
                if pend[i] == 2 and rng.random() < self.iguales:
                    pide[1] = pide[0]
                cola["barra"] += [(i, a) for a in pide]
            elif q == "lista":
                lote, j = x
                for i in lote:
                    pend[i] -= 1
                    if paga[i] < MIDE_HASTA * 3600 and len(lote) == 1 and pide_uno[i]:        # las mismas que se toman de las comandas
                        tarda.append((t - paga[i]) / 60)
                    if not pend[i]:
                        entrega[i] = t
                if j in activos["barra"]:
                    libres["barra"].append(j)
            for k in ("caja", "barra"):
                atiende(k, t)
        if bebidas:
            return np.array(tarda)
        return np.array([(paga[i] - t0, entrega[i] - paga[i]) for i, t0 in enumerate(lleg) if t0 < MIDE_HASTA * 3600 and i in entrega]).reshape(-1, 2) / 60

    def sorteo(self, rng):
        """Un juego de valores compatible con los registros: demanda, preparación, ritmo de quien cambia de puesto, cobro, ritmo de cada barista y error del modelo."""
        medio, r, libres = self.demanda
        return (np.exp(medio + r * rng.standard_t(libres)), max(self.escala_prep + self.error_prep * rng.normal(), .3), rng.uniform(*RITMO_EN_OTRO_PUESTO),
                1 + self.error_cobro * rng.normal(), {k: max(v + e * rng.normal(), .3) for k, (v, e) in self.ritmo_barra.items()}, np.exp(ERROR_DEL_MODELO_EN_BARRA * rng.normal()))

    def _mide(self, politica, sorteos, limite, semilla):
        filas = []
        for k in range(sorteos):
            *e, error = self.sorteo(np.random.default_rng([semilla, k]))
            m = np.vstack([self.dia(np.random.default_rng([semilla, k, d]), politica, *e) for d in range(DIAS_QUE_PROYECTA)])
            m[:, 1] *= error
            t = m.sum(1)
            f = {"caja": m[:, 0].mean(), "barra": m[:, 1].mean(), "total": t.mean(), "caja_9_de_10": np.quantile(m[:, 0], .9),
                 "barra_9_de_10": np.quantile(m[:, 1], .9), "total_9_de_10": np.quantile(t, .9)}
            if limite is not None:
                f["sobre_el_limite"] = (t > limite).mean()
            filas.append(f)
        return pd.DataFrame(filas)

    def corre(self, politica="igual que hoy", sorteos=200, limite=None, semilla=1000):
        """Intervalo de 95 % del promedio de las cuatro semanas siguientes, por estación. `limite` en minutos: lo pone el dueño.

        Cada sorteo toma unos valores compatibles con los registros y simula 24 días con ellos. Con otra política devuelve además
        `diferencia`: lo que cambia la espera total con los mismos valores y las mismas llegadas. Comparar dos intervalos sueltos
        esconde diferencias claras, porque los dos se mueven juntos.
        """
        clave = lambda p: (p, sorteos, limite, semilla)
        self._hecho = getattr(self, "_hecho", {})
        for p in {"igual que hoy", politica}:
            if clave(p) not in self._hecho:
                self._hecho[clave(p)] = self._mide(p, sorteos, limite, semilla)
        d = self._hecho[clave(politica)]
        if politica != "igual que hoy":
            d = d.assign(diferencia=d.total - self._hecho[clave("igual que hoy")].total)
        return {k: tuple(round(float(v), 3) for v in np.percentile(d[k], [2.5, 50, 97.5])) for k in d}


def veredicto(q):
    """empeora, mejora o no_alcanza, según la diferencia con las mismas llegadas."""
    a, _, z = q["diferencia"]
    return "empeora" if a > 0 else "mejora" if z < 0 else "no_alcanza"


ARCHIVOS = ("buffalo/piezas/caja_y_barra.py",)
MOVER = "una persona de barra a caja"


def responde(ctx):
    """La pieza con la forma común. Evalúa el personal de hoy y una sola acción, y solo en espera: no sabe de pesos."""
    from ..contexto import pregunta
    from ..respuesta import Respuesta, version
    hacen = ("comandas", "pos", "sensor", "turnos")
    motivos = {"contexto": "el modelo no separa la espera por clima", "precios": "no cambia cuánto tarda la fila", "inventario": "no mide tiempos", "resenas": "no dicen a qué hora fue la espera"}
    v = version(*ARCHIVOS)
    if faltan := [t for t in hacen if t not in ctx.inventario]:
        return Respuesta("caja_y_barra", False, f"no puede: falta {', '.join(faltan)}", ctx.periodo(), ctx.que_hizo({t: motivos.get(t, "no alcanza sin " + ", ".join(faltan)) for t in ctx.inventario}),
                         falta=[pregunta(t, "saber cuánto se espera", True, [MOVER], "negocio") for t in faltan], version=v)
    T = {t: ctx.tabla(t) for t in hacen}
    fin = max(t.fecha.max() for t in T.values())
    cambio = ctx.previas["registros"].datos.get("cambio", {}) if "registros" in ctx.previas else {}
    ocho = (pd.Timestamp(fin) - pd.Timedelta(days=55)).strftime("%Y-%m-%d")
    desde = max(ocho, cambio.get("completo_desde", ocho))
    limite, n = ctx.dueno.get("espera_maxima_min"), ctx.limites.get("sorteos_espera", 200)
    try:
        m = Modelo(T, desde, fin)
        hoy = m.corre(sorteos=n, limite=limite)
    except ValueError as e:
        return Respuesta("caja_y_barra", False, f"no puede: {e}", [desde, fin], ctx.que_hizo(motivos), version=v)
    evaluo, falta = {}, []
    try:
        q = m.corre(MOVER, sorteos=n, limite=limite)
        evaluo[MOVER] = {"espera": q}
        evaluo[MOVER]["calculo_sin_validar"] = veredicto(q)
        # Este cálculo no pasó sus exámenes (ver criterios/01): los registros no tienen días con ese personal. No aconseja ni desaconseja.
        falta.append(pregunta("cuánto se espera con una sola persona en barra", "comprobarlo unos días: el cálculo de este cambio falló su examen", True, [MOVER], "probar"))
    except ValueError as e:
        falta.append(pregunta(f"otra forma de cubrir la caja ({e})", "evaluar el cambio de puesto", True, [MOVER], "medir"))
    if limite is None:
        falta.append(pregunta("espera_maxima_min", "decir qué parte de los clientes espera demasiado"))
    total = hoy["total"]
    dice = f"Hoy se esperan {total[1]:.1f} min de 7 a 13 h (entre {total[0]:.1f} y {total[2]:.1f}): {hoy['caja'][1]:.1f} para pagar y {hoy['barra'][1]:.1f} para recibir. Uno de cada diez espera más de {hoy['total_9_de_10'][1]:.1f} min"
    return Respuesta("caja_y_barra", True, dice + ".", [desde, fin], ctx.que_hizo(motivos), descuenta=["hora del día", "semanas con más y menos gente"],
                     no_descuenta=["lluvia", "clientes que se van o dejan de volver por la espera"],
                     datos={"hoy": hoy, "cobro_medio_s": round(float(m.cobro.mean()), 1), "cobros_usados": len(m.cobro), "barra_segun_comandas_min": round(m.barra_registrada[0], 2),
                            "ritmo_de_cada_barista": {k: round(v, 2) for k, (v, _) in m.ritmo_barra.items()}, "se_movio_a": m.turnos["barra"][0][2]},
                     evaluo=evaluo, falta=falta, azar={"semilla": 1000, "repeticiones": n}, version=v)
