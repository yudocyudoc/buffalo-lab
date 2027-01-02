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
Q_RETORNO = 9
PESOS_Q = np.array([1.0 / 3.0] + [1.0 / 12.0] * 8, float)
CLAVES_RETORNO = ("permanencia", SENSIBLE, "esp_retardo", TASA, "rec_mercado", "curva_espera")


def _sortea(nombre, n, rng):
    """En escala logarítmica: no se sabe ni el orden de magnitud. El cero es otra explicación y se trata aparte."""
    q = PARAMETRO[nombre]
    minimo = q.minimo if q.minimo > 0 else q.maximo / 50
    return np.exp(rng.uniform(np.log(minimo), np.log(q.maximo), n))


def _cuantil_log(nombre, u):
    q = PARAMETRO[nombre]
    minimo = q.minimo if q.minimo > 0 else q.maximo / 50
    return np.exp(np.log(minimo) + np.asarray(u, float) * (np.log(q.maximo) - np.log(minimo)))


def cuadratura_retorno(Q=Q_RETORNO):
    """Cuadratura estratificada determinista de Q=9 nodos para el retorno de clientes.

    - q=0 (peso 1/3): sin retorno (esp_sensibilidad=0, rec_tasa=0).
    - q=1..4 (peso 1/12 c/u): cuantiles estratificados {0.125, 0.375, 0.625, 0.875} en hipercubo latino
      ortogonal determinista sobre (esp_sensibilidad, esp_retardo, permanencia, curva_espera), con rec_tasa=0.
    - q=5..8 (peso 1/12 c/u): igual añadiendo (rec_tasa, rec_mercado).
    """
    if Q != 9:
        raise ValueError("cuadratura_retorno solo soporta Q=9")
    u4 = np.array([0.125, 0.375, 0.625, 0.875], float)
    nodos = {k: np.full(9, float(PARAMETRO[k].neutro), float) for k in CLAVES_RETORNO}
    nodos[SENSIBLE][0] = 0.0
    nodos[TASA][:5] = 0.0
    # Permutaciones ortogonales fijas sobre los 4 estratos
    p_sens = [0, 1, 2, 3]
    p_ret = [2, 0, 3, 1]
    p_perm = [1, 3, 0, 2]
    p_curv = [3, 2, 1, 0]
    p_tasa = [1, 2, 3, 0]
    p_merc = [3, 0, 1, 2]
    for sl in (slice(1, 5), slice(5, 9)):
        nodos[SENSIBLE][sl] = _cuantil_log(SENSIBLE, u4[p_sens])
        nodos["esp_retardo"][sl] = _cuantil_log("esp_retardo", u4[p_ret])
        nodos["permanencia"][sl] = _cuantil_log("permanencia", u4[p_perm])
        nodos["curva_espera"][sl] = _cuantil_log("curva_espera", u4[p_curv])
    nodos[TASA][5:9] = _cuantil_log(TASA, u4[p_tasa])
    nodos["rec_mercado"][5:9] = _cuantil_log("rec_mercado", u4[p_merc])
    return nodos, PESOS_Q.copy()


def sortear(n, rng):
    """Cómo reaccionan los clientes en cada modelo (auxiliar para pruebas o sorteos sueltos)."""
    de_que_tipo = rng.integers(0, 3, n)              # 0: nadie cambia sus visitas; 1: la espera aleja; 2: además se recomiendan
    r = {k: _sortea(k, n, rng) for k in CLAVES_RETORNO}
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
    inv_perm = 1.0 / perm
    est_inv_perm = estable * inv_perm
    sens, inv_ret_esp = g(SENSIBLE), 1.0 / g("esp_retardo")
    rec_tasa, inv_rec_merc = g(TASA), 1.0 / g("rec_mercado")
    curva = g("curva_espera")
    enc_resp, inv_enc_ret = g("enc_respuesta"), 1.0 / g("enc_retardo")
    fat_ef, inv_fat_ret = g("fat_efecto"), 1.0 / g("fat_retardo")
    hay_esp = bool(np.any(sens != 0))
    hay_rec = bool(np.any(rec_tasa != 0))
    hay_enc = bool(np.any(enc_resp != 0))
    hay_otras = bool(otras)
    log_hoy = np.log(np.maximum(hoy_min, 0.05))
    hoy_seg = np.maximum(hoy_min, 0.05)

    # Precalcular pendientes de interpolación lineal sobre NIVELES=[0.75, 1.0, 1.25, 1.6]
    n0, n1, n2, n3 = float(NIVELES[0]), float(NIVELES[1]), float(NIVELES[2]), float(NIVELES[3])
    m0, m1, m2, m3 = tab_min[:, 0], tab_min[:, 1], tab_min[:, 2], tab_min[:, 3]
    s0 = (m1 - m0) / (n1 - n0)
    s1 = (m2 - m1) / (n2 - n1)
    s2 = (m3 - m2) / (n3 - n2)
    tiene_apr = bool(np.any(apr_min != 0.0))

    C_arr = np.empty((N, dias), float)
    esp_arr = np.empty((N, dias), float)
    dir_arr = np.empty((N, dias), float) if hay_otras else None
    for t in range(dias):
        d_act = dias_ya + t
        xc = np.clip(C, n0, n3)
        min_c = np.where(xc < n1, m0 + s0 * (xc - n0), np.where(xc < n2, m1 + s1 * (xc - n1), m2 + s2 * (xc - n2)))
        if tiene_apr and d_act < APRENDIZAJE:
            min_c = min_c + apr_min
        if hay_otras:
            S = np.exp(aj)
            carga = C / S
            ef = 1.0 / (1.0 + fat_ef * fa)
            esp_dir = np.maximum(min_c, 0.05) / hoy_seg
            log_mult = np.log(esp_dir) - curva * np.log(np.maximum(C, 1e-3))
            lw = np.clip(curva * np.log(np.maximum(carga / ef, 1e-6)), -4.0, 4.0) + log_mult
            dir_arr[:, t] = esp_dir
        else:
            carga = C
            log_c3 = np.log(np.maximum(C, 1e-3))
            cl_c = curva * log_c3
            lw = np.clip(cl_c, -4.0, 4.0) - cl_c + np.log(np.maximum(min_c, 0.05)) - log_hoy
        C_arr[:, t] = C
        esp_arr[:, t] = np.exp(lw)

        ingreso = inv_perm
        if hay_rec:
            ingreso = ingreso + np.maximum(rec_tasa * C * (1.0 - C * inv_rec_merc), 0.0)
        salida = C * est_inv_perm
        if hay_esp:
            salida = salida * np.exp(np.clip(sens * we, -5.0, 5.0))
        salida = np.minimum(salida, C)
        C = C + ingreso - salida
        we = we + (lw - we) * inv_ret_esp
        if hay_enc:
            objetivo = np.clip(enc_resp * (aj + lw / curva), -1.0, 0.7)
            aj = aj + (objetivo - aj) * inv_enc_ret
        fa = fa + (np.maximum(carga - 1.0, 0.0) - fa) * inv_fat_ret

    rinde = (esp_arr / dir_arr) ** (-1.0 / curva)[:, None] if hay_otras else 1.0
    tk = rinde * _lee(tab_tk, C_arr / rinde) + apr_tk[:, None] * nuevo
    return tk, C_arr, esp_arr, {"C": C, "we": we, "aj": aj, "fa": fa}


def _reaccion_plana(c, reaccion):
    """Expande la reacción de clientes a forma plana y devuelve `(dict_reac, Q)` donde `Q=None` si es 1D explícita."""
    M = len(c)
    if reaccion is not None:
        base_r = {k: np.full(M, float(PARAMETRO[k].neutro), float) for k in CLAVES_RETORNO}
        if getattr(c, "_usa_reaccion_fija", False):
            base_r.update(c.reaccion)
        base_r.update({k: np.asarray(v, float) for k, v in reaccion.items()})
        return base_r, None
    Q = len(c.pesos_q)
    if getattr(c, "_usa_reaccion_fija", False):
        r1 = c.reaccion
        return {k: np.repeat(np.asarray(r1[k], float), Q) for k in CLAVES_RETORNO}, Q
    nodos = c.cuadratura
    return {k: np.tile(np.asarray(nodos[k], float), M) for k in CLAVES_RETORNO}, Q


def _extrae_estado(estado_inicial, sufijo, Q):
    if estado_inicial is None:
        return None
    out = {}
    for k in ("C", "we", "aj", "fa"):
        clave = f"{k}_{sufijo}"
        if clave in estado_inicial:
            v = np.asarray(estado_inicial[clave], float)
            out[k] = v.reshape(-1) if Q is not None else v
    return out or None


_CLAVES_SIM = ("permanencia", SENSIBLE, "esp_retardo", TASA, "rec_mercado", "curva_espera",
               "enc_respuesta", "enc_retardo", "fat_efecto", "fat_retardo")


def trayectoria(c, accion, dias, reaccion=None, encendidas=None, estado_inicial=None, dias_ya_trabajados=0):
    """Día por día con la opción puesta: tickets, tickets del pico, clientes activos, espera y estado final.

    Si `reaccion` es None, opera sobre el producto `(M_op, Q)` con la cuadratura estratificada `Q=9` (devolviendo tensores
    `(M_op, Q, dias)` y `estado_final` `(M_op, Q)`). Si se pasa `reaccion` explícita 1D `(M_op,)`, devuelve `(M_op, dias)`.
    """
    M = len(c)
    r, Q = _reaccion_plana(c, reaccion)
    N = M * Q if Q is not None else M
    otras_raw = encendidas or {}
    otras = {k: (np.repeat(np.asarray(v, float), Q) if Q is not None and np.ndim(v) == 1 and len(v) == M else np.asarray(v, float))
             for k, v in otras_raw.items()}
    params = {}
    for k in _CLAVES_SIM:
        v = otras[k] if k in otras else (r[k] if k in r else np.full(N, float(PARAMETRO[k].neutro), float))
        u = PARAMETRO[k].unidad
        params[k] = v * HABILES if u == "días" else v / HABILES if u == "1/día" else v
    g = params.__getitem__
    t, base = curvas(c, accion), curvas(c, "nada")
    empieza, ya = (c.efecto(accion, True), c.efecto(accion)) if accion.startswith("contratar") else (c.base, c.base)
    aprende = {k: empieza[k] - ya[k] for k in t}
    rep = (lambda arr: np.repeat(arr, Q, axis=0)) if Q is not None else (lambda arr: arr)
    estable = 1 + g(TASA) * (1 - 1 / g("rec_mercado")) * g("permanencia")

    est_p = _extrae_estado(estado_inicial, "p", Q)
    tk_p, C_p, esp_p, fin_p = _simula_cohorte(None, g, estable, dias, rep(t["pagan"]), rep(t["minutos_pico"]),
                                              rep(base["minutos_pico"][:, 1]), rep(aprende["pagan"]),
                                              rep(aprende["minutos_pico"]), otras, dias_ya_trabajados, est_p)
    forma_t = (M, Q, dias) if Q is not None else (M, dias)
    forma_s = (M, Q) if Q is not None else (M,)
    estado_final = {f"{k}_p": v.reshape(forma_s) for k, v in fin_p.items()}
    if (~c.pico).any():
        est_r = _extrae_estado(estado_inicial, "r", Q)
        tk_r, C_r, esp_r, fin_r = _simula_cohorte(None, g, estable, dias, rep(t["tickets_resto"]), rep(t["minutos_resto"]),
                                                  rep(base["minutos_resto"][:, 1]), rep(aprende["tickets_resto"]),
                                                  rep(aprende["minutos_resto"]), otras, dias_ya_trabajados, est_r)
        estado_final.update({f"{k}_r": v.reshape(forma_s) for k, v in fin_r.items()})
        wp = rep(c.base["pagan"] / np.maximum(c.base["tickets_dia"], 1e-6))[:, None]
        return {"tickets_dia": (tk_p + tk_r).reshape(forma_t), "pagan": tk_p.reshape(forma_t),
                "clientes": (wp * C_p + (1 - wp) * C_r).reshape(forma_t),
                "espera": (wp * esp_p + (1 - wp) * esp_r).reshape(forma_t), "estado_final": estado_final}
    return {"tickets_dia": tk_p.reshape(forma_t), "pagan": tk_p.reshape(forma_t),
            "clientes": C_p.reshape(forma_t), "espera": esp_p.reshape(forma_t), "estado_final": estado_final}


def flujo_dos_tramos(c, a1, d1, a2, d2, costo1, costo2, reaccion=None, estado_inicial=None, dias_ya_1=0):
    """Encadena un tramo 1 de `d1` días en `a1` con un tramo 2 de `d2` días en `a2` desde el estado final alcanzado.

    Captura el arrastre de clientes al retirar (`a2 == "nada"`) y la continuidad del aprendizaje si `a2 == a1`.
    Devuelve `(pesos_tramo1, pesos_tramo2)` de forma `(M_op, Q)` (o `(M_op,)` si se pasa `reaccion` 1D).
    """
    q1 = trayectoria(c, a1, d1, reaccion=reaccion, estado_inicial=estado_inicial, dias_ya_trabajados=dias_ya_1)
    es_mq = q1["tickets_dia"].ndim == 3
    base_tk = c.base["tickets_dia"][:, None, None] if es_mq else c.base["tickets_dia"][:, None]
    margen = c.margen[:, None, None] if es_mq else c.margen[:, None]
    pesos1 = np.sum((q1["tickets_dia"] - base_tk) * margen - costo1, axis=-1)
    if d2 <= 0:
        return pesos1, np.zeros_like(pesos1)
    q2 = trayectoria(c, a2, d2, reaccion=reaccion, estado_inicial=q1["estado_final"],
                     dias_ya_trabajados=(dias_ya_1 + d1) if a2 == a1 else 0)
    pesos2 = np.sum((q2["tickets_dia"] - base_tk) * margen - costo2, axis=-1)
    return pesos1, pesos2


def acumulado(c, accion, dias, costo, reaccion=None, encendidas=None, estado_inicial=None, dias_ya_trabajados=0):
    """Pesos frente a no hacer nada, acumulados al cabo de 0, 1, 2... días: `(M_op, Q, dias+1)` o `(M_op, dias+1)`."""
    guarda = reaccion is None and not encendidas and estado_inicial is None and dias_ya_trabajados == 0
    if guarda and accion in c._pesos and c._pesos[accion].shape[-1] > dias:
        return c._pesos[accion]
    if estado_inicial is not None or dias_ya_trabajados:
        q = trayectoria(c, accion, dias, reaccion, encendidas, estado_inicial=estado_inicial, dias_ya_trabajados=dias_ya_trabajados)
    else:
        q = trayectoria(c, accion, dias, reaccion, encendidas)
    con = q["tickets_dia"]
    es_mq = con.ndim == 3
    if encendidas:
        sin = (trayectoria(c, "nada", dias, reaccion, encendidas, estado_inicial=estado_inicial)
               if estado_inicial is not None else trayectoria(c, "nada", dias, reaccion, encendidas))["tickets_dia"]
    else:
        sin = c.base["tickets_dia"][:, None, None] if es_mq else c.base["tickets_dia"][:, None]
    margen = c.margen[:, None, None] if es_mq else c.margen[:, None]
    cero = np.zeros(con.shape[:-1] + (1,), float)
    out = np.concatenate([cero, np.cumsum((con - sin) * margen - costo, axis=-1)], axis=-1)
    if guarda:
        base_p = c.base["pagan"][:, None, None] if es_mq else c.base["pagan"][:, None]
        c._pesos[accion], c._de_mas[accion], c._en_pico[accion] = out, con - sin, q["pagan"] - base_p
    return out


def de_mas(c, accion, dias, costo):
    """Tickets de más por día frente a no hacer nada: `(M_op, Q, dias)`."""
    acumulado(c, accion, dias, costo)
    return c._de_mas[accion]


def de_mas_en_pico(c, accion, dias):
    """Lo mismo, solo en el pico, para los primeros `dias` con la opción puesta: `(M_op, Q, dias)`."""
    if accion not in c._en_pico or c._en_pico[accion].shape[-1] < dias:
        q = trayectoria(c, accion, dias)["pagan"]
        base_p = c.base["pagan"][:, None, None] if q.ndim == 3 else c.base["pagan"][:, None]
        return q - base_p
    return c._en_pico[accion][..., :dias]
