"""Un día por eventos discretos: grupos que llegan, hacen fila, pagan y esperan sus pedidos, uno por uno.

Sirve para dos cosas: comprobar el modelo de stocks y flujos, y hacer de negocio sintético en las pruebas.
La investigación nunca lee este archivo ni sus parámetros.
"""
import heapq
import math
from collections import deque

import numpy as np

BLOQUE = 15

BASE = {"forma_paciencia": 2.0, "cv_cobro": 0.5, "cv_preparacion": 0.5, "error_al_mirar": 0.0, "ritmo_nuevo": 1.0,
        "se_asoman": 0.0, "lote_maximo": 1, "falla_cobro": 0.0}


def _lognormal(rng, media, cv):
    s2 = math.log(1 + cv * cv)
    return media * math.exp(rng.normal(-s2 / 2, math.sqrt(s2)))


def dia(m, llegan, personal, rng, cierre_extra=60):
    """Simula un día. m: parámetros del mundo; llegan: grupos/min por bloque; personal: como en `jornada.simular`.

    m["remotos"]: pedidos por minuto y bloque que entran directo a la barra, con m["pedidos_remotos"]; sin fila, caja ni puerta.
    m["lote_maximo"]: pedidos del mismo grupo que una persona prepara juntos. m["falla_cobro"]: parte de los cobros que no se completa; ese grupo se va.
    m["pedidos"]: probabilidades de 1, 2, 3... pedidos por grupo. m["paciencia"]: escala de la Weibull, en minutos.
    """
    m = {**BASE, **m}
    B, fin = len(llegan), len(llegan) * BLOQUE
    nada = np.zeros(B)
    turno = {k: np.asarray(personal.get(k, nada)) for k in ("caja", "barra", "caja_nuevo", "barra_nuevo")}
    hoy = lambda k, t: turno[k][min(int(t // BLOQUE), B - 1)]
    ev, n = [], 0

    def pon(t, tipo, dato=None):
        nonlocal n
        n += 1
        heapq.heappush(ev, (t, n, tipo, dato))

    techo = max(llegan)
    t = 0.0
    while techo > 0:
        t += rng.exponential(1 / techo)
        if t >= fin:
            break
        if rng.random() < llegan[int(t // BLOQUE)] / techo:
            pon(t, "llega")
    for t in range(0, fin, 5):
        pon(t + 2.5, "mira")
    for t in range(0, fin, BLOQUE):
        pon(t, "turno")
    if m.get("remotos") is not None:
        por_remoto = np.cumsum(m["pedidos_remotos"])
        for j, r in enumerate(m["remotos"]):
            for t in np.sort(rng.uniform(j * BLOQUE, (j + 1) * BLOQUE, rng.poisson(r * BLOQUE))):
                pon(float(t), "remoto", 1 + int(np.searchsorted(por_remoto, rng.random())))
    fila, barra = deque(), deque()
    ocupa = {"caja": 0, "caja_nuevo": 0, "barra": 0, "barra_nuevo": 0}
    grupos = []
    muestras = []
    probs = np.cumsum(m["pedidos"])

    def atiende(t):
        for quien, ritmo in (("caja", 1.0), ("caja_nuevo", m["ritmo_nuevo"])):
            while fila and ocupa[quien] < hoy(quien, t):
                g = fila.popleft()
                if g["estado"] != "fila":
                    continue
                g["estado"], g["atendido"] = "caja", t
                ocupa[quien] += 1
                pon(t + _lognormal(rng, m["cobro"], m["cv_cobro"]) / ritmo, "cobrado", (g, quien))
        for quien, ritmo in (("barra", 1.0), ("barra_nuevo", m["ritmo_nuevo"])):
            while barra and ocupa[quien] < hoy(quien, t) and ocupa["barra"] + ocupa["barra_nuevo"] < m["puestos_barra"]:
                g, juntos = barra.popleft(), 1
                while juntos < m["lote_maximo"] and barra and barra[0] is g:
                    barra.popleft()
                    juntos += 1
                ocupa[quien] += 1
                acaba = t + _lognormal(rng, m["preparacion"] * juntos ** 0.75, m["cv_preparacion"]) / ritmo
                g.setdefault("preparaciones", []).append((t, acaba, juntos))
                pon(acaba, "listo", (g, quien, juntos))

    while ev:
        t, _, tipo, dato = heapq.heappop(ev)
        if t > fin + cierre_extra:
            break
        formados = sum(g["estado"] == "fila" for g in fila) if tipo in ("llega", "mira") else 0
        pendientes = len(barra) + ocupa["barra"] + ocupa["barra_nuevo"]
        if tipo == "llega":
            c = max(hoy("caja", t) + hoy("caja_nuevo", t) * m["ritmo_nuevo"], 1e-6)
            b = max(min(hoy("barra", t) + hoy("barra_nuevo", t) * m["ritmo_nuevo"], m["puestos_barra"]), 1e-6)
            pico = m.get("personas_pico", 1.0) if m.get("pico", nada)[int(t // BLOQUE)] else 1.0
            media = m["personas_grupo"] * pico
            g = {"t": t, "personas": 1 + rng.poisson(max(media - 1, 0)), "pedidos": 1 + int(np.searchsorted(probs, rng.random())),
                 "paciencia": m["paciencia"] * rng.weibull(m["forma_paciencia"]), "estado": "fila"}
            grupos.append(g)
            if rng.random() < m["miran"]:
                se_ve = formados * m["cobro"] / c + pendientes * m["preparacion"] / b
                if se_ve * math.exp(rng.normal(0, m["error_al_mirar"])) > g["paciencia"]:
                    g["estado"] = "no_entra"
                    g["se_asoma"] = rng.random() < m["se_asoman"]
            else:
                pon(t + g["paciencia"], "harto", g)
            if g["estado"] == "fila":
                fila.append(g)
        elif tipo == "remoto":
            grupos.append({"t": t, "remoto": True, "pedidos": dato, "faltan": dato, "pago": t, "estado": "espera"})
            barra.extend([grupos[-1]] * dato)
        elif tipo == "harto" and dato["estado"] == "fila":
            dato["estado"], dato["se_fue"] = "abandona", t
        elif tipo == "cobrado":
            g, quien = dato
            ocupa[quien] -= 1
            if m["falla_cobro"] and rng.random() < m["falla_cobro"]:
                g["estado"], g["cobro_fallido"] = "sin_pagar", t
            else:
                g["estado"], g["pago"], g["faltan"] = "espera", t, g["pedidos"]
                barra.extend([g] * g["pedidos"])
        elif tipo == "listo":
            g, quien, juntos = dato
            ocupa[quien] -= 1
            g["faltan"] -= juntos
            if not g["faltan"]:
                g["estado"], g["entregado"] = "listo", t
        elif tipo == "mira" and t < fin:
            muestras.append((t, formados, pendientes))
        if tipo not in ("mira", "harto"):
            atiende(t)
    return grupos, muestras


def resumen(grupos, muestras, B):
    """Por bloque: las mismas cantidades que `jornada.simular`, para comparar."""
    out = {k: np.zeros(B) for k in ("llegan", "no_entran", "abandonan", "pagan", "formados", "pendientes")}

    def suma(k, t):
        if t < B * BLOQUE:
            out[k][int(t // BLOQUE)] += 1
    for g in grupos:
        if g.get("remoto"):
            continue
        suma("llegan", g["t"])
        if g["estado"] == "no_entra":
            suma("no_entran", g["t"])
        if g["estado"] == "abandona":
            suma("abandonan", g["se_fue"])
        if "pago" in g:
            suma("pagan", g["pago"])
    for t, f, q in muestras:
        out["formados"][int(t // BLOQUE)] += f * 5 / BLOQUE
        out["pendientes"][int(t // BLOQUE)] += q * 5 / BLOQUE
    return out
