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


def _simula_cohorte(X, g, estable, dias, tab_tk, tab_min, hoy_min, apr_tk, apr_min, otras, dias_ya=0, estado=None):
    """Evolución diaria de clientes activos y memoria de espera para una franja horaria (pico o resto).

    Reproduce exactamente las ecuaciones de `piezas.simular` permitiendo arrancar desde un estado `(C, we, aj, fa)`
    alcanzado en un tramo previo (continuidad dinámica y arrastre al retirar una intervención).
    """
    N = len(hoy_min)
    C = np.ones(N, float) if estado is None else np.array(estado["C"], float, copy=True)
    we = np.zeros(N, float) if estado is None else np.array(estado["we"], float, copy=True)
    aj = np.zeros(N, float) if estado is None or "aj" not in estado else np.array(estado["aj"], float, copy=True)
    fa = np.zeros(N, float) if estado is None or "fa" not in estado else np.array(estado["fa"], float, copy=True)
    nuevo = (np.arange(dias) + dias_ya) < APRENDIZAJE
    en_equilibrio = estado is None or (np.allclose(C, 1.0, atol=1e-12) and np.allclose(we, 0.0, atol=1e-12)
                                       and np.allclose(aj, 0.0, atol=1e-12) and np.allclose(fa, 0.0, atol=1e-12))
    if not otras and en_equilibrio and np.allclose(tab_min[:, 1], hoy_min, rtol=1e-6) and np.allclose(apr_min, 0.0, atol=1e-6):
        C_arr = np.ones((N, dias), float)
        esp_arr = np.ones((N, dias), float)
        tk = tab_tk[:, 1:2] + apr_tk[:, None] * nuevo
        return tk, C_arr, esp_arr, {"C": C, "we": we, "aj": aj, "fa": fa}

    perm = g("permanencia")
    sens, ret_esp = g(SENSIBLE), g("esp_retardo")
    rec_tasa, rec_merc = g(TASA), g("rec_mercado")
    curva = g("curva_espera")
    enc_resp, enc_ret = g("enc_respuesta"), g("enc_retardo")
    fat_ef, fat_ret = g("fat_efecto"), g("fat_retardo")
    hay_esp = bool(np.any(sens != 0))
    hay_rec = bool(np.any(rec_tasa != 0))
    hay_enc = bool(np.any(enc_resp != 0))
    hoy_seg = np.maximum(hoy_min, 0.05)

    C_arr = np.empty((N, dias), float)
    esp_arr = np.empty((N, dias), float)
    dir_arr = np.empty((N, dias), float) if otras else None
    for t in range(dias):
        d_act = dias_ya + t
        S = np.exp(aj)
        carga = C / S
        ef = 1.0 / (1.0 + fat_ef * fa)
        esp_dir = np.maximum(_lee(tab_min, C) + (apr_min if d_act < APRENDIZAJE else 0.0), 0.05) / hoy_seg
        mult_esp = esp_dir / np.maximum(C, 1e-3) ** curva
        lw = np.clip(curva * np.log(np.maximum(carga / ef, 1e-6)), -4.0, 4.0) + np.log(mult_esp)
        w = np.exp(lw)
        C_arr[:, t] = C
        esp_arr[:, t] = w
        if otras:
            dir_arr[:, t] = esp_dir

        ingreso = 1.0 / perm
        if hay_rec:
            ingreso = ingreso + np.maximum(rec_tasa * C * (1.0 - C / rec_merc), 0.0)
        salida = (C / perm) * estable
        if hay_esp:
            salida = salida * np.exp(np.clip(sens * we, -5.0, 5.0))
        salida = np.minimum(salida, C)
        C = C + ingreso - salida
        we = we + (lw - we) / ret_esp
        if hay_enc:
            objetivo = np.clip(enc_resp * (aj + lw / curva), -1.0, 0.7)
            aj = aj + (objetivo - aj) / enc_ret
        fa = fa + (np.maximum(carga - 1.0, 0.0) - fa) / fat_ret

    rinde = (esp_arr / dir_arr) ** (-1.0 / curva)[:, None] if otras else 1.0
    tk = rinde * _lee(tab_tk, C_arr / rinde) + apr_tk[:, None] * nuevo
    return tk, C_arr, esp_arr, {"C": C, "we": we, "aj": aj, "fa": fa}


def trayectoria(c, accion, dias, reaccion=None, encendidas=None, estado_inicial=None, dias_ya_trabajados=0):
    """Día por día con la opción puesta: tickets, tickets del pico, clientes activos, espera y estado final.

    Separa dos cohortes horarias (pico y resto del día) para no diluir la mejora de espera del pico en las horas valle.
    `estado_inicial`: None (equilibrio C=1, we=0) o dict {"C_p", "we_p", "C_r", "we_r", ...} de un tramo previo.
    `dias_ya_trabajados`: días acumulados en `accion` para la rampa de `APRENDIZAJE`.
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
    est_p = None if estado_inicial is None else {k: estado_inicial[f"{k}_p"] for k in ("C", "we", "aj", "fa") if f"{k}_p" in estado_inicial}
    tk_p, C_p, esp_p, fin_p = _simula_cohorte(X, g, estable, dias, t["pagan"], t["minutos_pico"], base["minutos_pico"][:, 1],
                                              aprende["pagan"], aprende["minutos_pico"], otras, dias_ya_trabajados, est_p)
    estado_final = {f"{k}_p": v for k, v in fin_p.items()}
    if (~c.pico).any():
        est_r = None if estado_inicial is None else {k: estado_inicial[f"{k}_r"] for k in ("C", "we", "aj", "fa") if f"{k}_r" in estado_inicial}
        tk_r, C_r, esp_r, fin_r = _simula_cohorte(X, g, estable, dias, t["tickets_resto"], t["minutos_resto"], base["minutos_resto"][:, 1],
                                                  aprende["tickets_resto"], aprende["minutos_resto"], otras, dias_ya_trabajados, est_r)
        estado_final.update({f"{k}_r": v for k, v in fin_r.items()})
        wp = (c.base["pagan"] / np.maximum(c.base["tickets_dia"], 1e-6))[:, None]
        return {"tickets_dia": tk_p + tk_r, "pagan": tk_p, "clientes": wp * C_p + (1 - wp) * C_r,
                "espera": wp * esp_p + (1 - wp) * esp_r, "estado_final": estado_final}
    return {"tickets_dia": tk_p, "pagan": tk_p, "clientes": C_p, "espera": esp_p, "estado_final": estado_final}


def flujo_dos_tramos(c, a1, d1, a2, d2, costo1, costo2, reaccion=None):
    """Encadena un tramo 1 de `d1` días en `a1` con un tramo 2 de `d2` días en `a2` desde el estado final alcanzado.

    Captura el arrastre de clientes al retirar (`a2 == "nada"`) y la continuidad del aprendizaje si `a2 == a1`.
    Devuelve `(pesos_tramo1, pesos_tramo2)` frente a operar en equilibrio con `"nada"`.
    """
    base_tk = c.base["tickets_dia"][:, None]
    margen = c.margen[:, None]
    q1 = trayectoria(c, a1, d1, reaccion=reaccion)
    pesos1 = np.sum((q1["tickets_dia"] - base_tk) * margen - costo1, axis=1)
    if d2 <= 0:
        return pesos1, np.zeros(len(c), float)
    q2 = trayectoria(c, a2, d2, reaccion=reaccion, estado_inicial=q1["estado_final"], dias_ya_trabajados=d1 if a2 == a1 else 0)
    pesos2 = np.sum((q2["tickets_dia"] - base_tk) * margen - costo2, axis=1)
    return pesos1, pesos2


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
