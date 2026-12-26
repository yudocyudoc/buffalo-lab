"""Los clientes que vuelven o dejan de volver, dentro de la decisión.

La jornada dice qué pasa hoy con cada opción. La biblioteca de piezas (`inferencia/piezas.py`) dice qué pasa con los clientes en las
semanas siguientes. Aquí no se reescribe ninguna pieza: se simula con `piezas.simular` y se le entrega la espera que sale de la jornada.

    opción -> espera del día (jornada) -> espera percibida -> clientes activos (piezas) -> llegadas -> espera del día

- `espera_aleja`: la espera percibida cambia cuánto dura un cliente. Balance: si vuelven más, vuelve parte de la fila.
- `recomendacion`: los clientes activos traen a otros. Refuerzo con límite.

Cuánto pesa cada una no se sabe. Cada modelo lleva su propio valor, sorteado en el rango de la biblioteca: un tercio supone que nadie
cambia sus visitas, otro que la espera aleja y otro que además los clientes se recomiendan. Antes del cambio el negocio está estable.
"""
import numpy as np

from ..inferencia import piezas as pz
from . import jornada as jo

NIVELES = np.array([0.75, 1.0, 1.25, 1.6])          # llegadas frente a las de hoy; más allá se toma el extremo
APRENDIZAJE = 18                                     # días hasta que alguien nuevo rinde como los demás; juicio
HABILES = 6 / 7                                      # la biblioteca cuenta días naturales y aquí se cuentan los de trabajo
PARAMETRO = {q.nombre: q for q in pz.PARAMETROS}
SENSIBLE, TASA = "esp_sensibilidad", "rec_tasa"
USADAS = ("espera_aleja", "recomendacion")


def _sortea(nombre, n, rng):
    """En escala logarítmica: no se sabe ni el orden de magnitud. El cero es otra explicación y se trata aparte."""
    q = PARAMETRO[nombre]
    minimo = q.minimo if q.minimo > 0 else q.maximo / 50
    return np.exp(rng.uniform(np.log(minimo), np.log(q.maximo), n))


def sortear(n, rng):
    """Cómo reaccionan los clientes en cada modelo."""
    de_que_tipo = rng.integers(0, 3, n)              # 0: nadie cambia sus visitas; 1: la espera aleja; 2: además se recomiendan
    r = {k: _sortea(k, n, rng) for k in ("permanencia", SENSIBLE, "esp_retardo", TASA, "rec_mercado", "curva_espera")}
    r[SENSIBLE] = np.where(de_que_tipo > 0, r[SENSIBLE], 0.0)
    r[TASA] = np.where(de_que_tipo > 1, r[TASA], 0.0)
    return r


def _lee(tabla, x):
    """Tabla (modelos, niveles) leída en x: (modelos,) o (modelos, días)."""
    x = np.clip(x, NIVELES[0], NIVELES[-1])
    k = np.clip(np.searchsorted(NIVELES, x, "right") - 1, 0, len(NIVELES) - 2)
    i = np.arange(len(tabla)).reshape((-1,) + (1,) * (np.ndim(x) - 1))
    a, b = tabla[i, k], tabla[i, k + 1]
    return a + (b - a) * (x - NIVELES[k]) / (NIVELES[k + 1] - NIVELES[k])


def curvas(c, accion):
    """Tickets y minutos por ticket en pico y resto del día según cuántos grupos lleguen: {nombre: (modelos, niveles)}."""
    if accion not in c._curva:
        p, filas = {**c.p, "ritmo_nuevo": np.ones(len(c))}, []
        for x in NIVELES:
            filas.append(c.efecto(accion) if x == 1 else c.resume(jo.simular(p, c.llegadas * x, c.personal[accion], c.negocio["lote"], remotos=c.remotos)))
        c._curva[accion] = {k: np.column_stack([f[k] for f in filas]) for k in ("pagan", "tickets_resto", "minutos_pico", "minutos_resto")}
    return c._curva[accion]


def _simula_cohorte(X, g, estable, dias, tab_tk, tab_min, hoy_min, apr_tk, apr_min, otras, nuevo):
    """Evolución de clientes activos y tickets para una franja horaria (pico o resto)."""
    N = len(hoy_min)
    if not otras and np.allclose(tab_min[:, 1], hoy_min, rtol=1e-4) and np.allclose(apr_min, 0.0, atol=1e-4):
        C = np.ones((N, dias))
        tk = tab_tk[:, 1:2] + apr_tk[:, None] * nuevo
        return tk, C, np.ones((N, dias))
    espera = lambda C, d: np.maximum(_lee(tab_min, C) + (apr_min if d < APRENDIZAJE else 0), 0.05) / np.maximum(hoy_min, 0.05)
    # la biblioteca calcula la espera con la carga; aquí la da la jornada, y de la suya queda lo que añadan otras piezas
    s = pz.simular(X, {}, dias, lambda d, x: {"espera": espera(x["C"] / x["C0"], d) / np.maximum(x["C"] / x["C0"], 1e-3) ** g("curva_espera"), "salida": estable})
    C, rinde = s["clientes_activos"], 1.0
    if otras:
        directa = np.column_stack([espera(C[:, d], d) for d in range(dias)])
        rinde = (s["espera"] / directa) ** (-1 / g("curva_espera"))[:, None]
    tk = rinde * _lee(tab_tk, C / rinde) + apr_tk[:, None] * nuevo
    return tk, C, s["espera"]


def trayectoria(c, accion, dias, reaccion=None, encendidas=None):
    """Día por día con la opción puesta: tickets, tickets del pico, clientes activos y espera frente a la de hoy, (modelos, días).

    Separa dos cohortes horarias (pico y resto del día) para no diluir la mejora de espera del pico en las horas valle.
    `reaccion`: valores que sustituyen a los de cada modelo. `encendidas`: parámetros de otras piezas de la biblioteca.
    """
    N, r, otras = len(c), {**c.reaccion, **(reaccion or {})}, encendidas or {}
    X = np.tile(np.array([q.neutro for q in pz.PARAMETROS], float), (N, 1))
    pon = lambda k, v: X.__setitem__((slice(None), pz.INDICE[k]), v)
    for k in ("V0", "frecuencia"):
        pon(k, 1.0)
    for k, v in {**r, **otras}.items():
        pon(k, v * HABILES if PARAMETRO[k].unidad == "días" else v / HABILES if PARAMETRO[k].unidad == "1/día" else v)
    g = lambda k: X[:, pz.INDICE[k]]
    t, base = curvas(c, accion), curvas(c, "nada")
    empieza, ya = (c.efecto(accion, True), c.efecto(accion)) if accion.startswith("contratar") else (c.base, c.base)
    aprende = {k: empieza[k] - ya[k] for k in t}
    # los registros muestran un negocio estable: lo que entra por recomendación ya salía por otro lado
    estable = 1 + g(TASA) * (1 - 1 / g("rec_mercado")) * g("permanencia")
    nuevo = np.arange(dias) < APRENDIZAJE
    tk_p, C_p, esp_p = _simula_cohorte(X, g, estable, dias, t["pagan"], t["minutos_pico"], base["minutos_pico"][:, 1], aprende["pagan"], aprende["minutos_pico"], otras, nuevo)
    if (~c.pico).any():
        tk_r, C_r, esp_r = _simula_cohorte(X, g, estable, dias, t["tickets_resto"], t["minutos_resto"], base["minutos_resto"][:, 1], aprende["tickets_resto"], aprende["minutos_resto"], otras, nuevo)
        wp = (c.base["pagan"] / np.maximum(c.base["tickets_dia"], 1e-6))[:, None]
        return {"tickets_dia": tk_p + tk_r, "pagan": tk_p, "clientes": wp * C_p + (1 - wp) * C_r, "espera": wp * esp_p + (1 - wp) * esp_r}
    return {"tickets_dia": tk_p, "pagan": tk_p, "clientes": C_p, "espera": esp_p}


def acumulado(c, accion, dias, costo, reaccion=None, encendidas=None):
    """Pesos frente a no hacer nada, acumulados al cabo de 0, 1, 2... días: (modelos, días + 1)."""
    guarda = reaccion is None and not encendidas
    if guarda and accion in c._pesos and c._pesos[accion].shape[1] > dias:
        return c._pesos[accion]
    q = trayectoria(c, accion, dias, reaccion, encendidas)
    con = q["tickets_dia"]
    sin = trayectoria(c, "nada", dias, reaccion, encendidas)["tickets_dia"] if encendidas else c.base["tickets_dia"][:, None]
    out = np.column_stack([np.zeros(len(c)), np.cumsum((con - sin) * c.margen[:, None] - costo, 1)])
    if guarda:
        c._pesos[accion], c._de_mas[accion], c._en_pico[accion] = out, con - sin, q["pagan"] - c.base["pagan"][:, None]
    return out


def de_mas(c, accion, dias, costo):
    """Tickets de más por día frente a no hacer nada: (modelos, días)."""
    acumulado(c, accion, dias, costo)
    return c._de_mas[accion]


def de_mas_en_pico(c, accion, dias):
    """Lo mismo, solo en el pico, para los primeros `dias` con la opción puesta."""
    if accion not in c._en_pico or c._en_pico[accion].shape[1] < dias:
        return trayectoria(c, accion, dias)["pagan"] - c.base["pagan"][:, None]
    return c._en_pico[accion][:, :dias]
