"""Qué conviene con los modelos que siguen en pie, y si vale la pena seguir investigando.

Todo se cuenta en pesos sobre un mismo plazo (`dias_en_juego`): lo que da la acción, los clientes que vuelven o dejan de volver por
la espera (`clientes.py`), el sueldo, las semanas de aprendizaje de alguien nuevo, lo que cuesta observar o probar y lo que se deja
de ganar mientras se investiga. Un cambio se aplica por etapas: hay un día para revisarlo y quitarlo si no resulta.

El arrepentimiento es lo que se dejaría de ganar en ese plazo frente a haber sabido la verdad desde el primer día. Se promedia
dentro de cada rival y se toma el rival peor: ninguno se ignora por ser poco frecuente. No son probabilidades.
"""
import numpy as np
from scipy.stats import t as student_t

from . import clientes
from .clientes import APRENDIZAJE
from .modelos import RIVALES, cuesta

DIAS_EN_JUEGO = 78          # tres meses de seis días; el dueño puede fijar otro plazo
VENTANA = 24                # al revisar un cambio puesto se miran los tickets de los últimos 24 días
UMBRALES = (0.0, 0.25, 0.5, 0.75, 1.0)      # dónde cortar al revisar, como parte de los tickets que pagan el cambio
ALCANZA = 0.25              # cambiar algo tiene que dejar, en algún rival, más de esta parte del turno por día
MINIMO_POR_RIVAL = 0.01     # un rival sigue en pie si conserva al menos esta parte de los candidatos en pie
DIAS_PRUEBA = 6             # de cada tipo, con y sin
DIAS_SEGUIMIENTO = 24       # si se aplica sin prueba, cuántos días de tickets se comparan con lo proyectado
DEMORA = {"cronometrar": 1, "contar_fila": 3, "contar_salidas": 3}

ERROR_FILA, ERROR_MODELO = 0.35, 0.25      # entre días, al contar la fila; del modelo frente a eventos discretos
SE_VE_IRSE = (0.5, 1.0)     # de los que se van, cuántos alcanza a notar quien observa
Z = 2.5                     # referencia histórica para compatibilidad
NU_VEROSIM = 10.0           # grados de libertad del núcleo t-Student (colas robustas sin inflar cuantiles extremos)
KAPPA_CAL = 1.0             # calibración empírica de la compuerta sin_modelo (<= 1.5% falsos positivos)
EPS_DUENO = 0.10            # canal suave para la entrevista al dueño
SIGMA_AJUSTE_POS = 0.04     # desviación del ajuste histórico de tickets por cuarto de hora
MEDIDAS = ("tickets_pico", "se_van", "formados", "pendientes")
CAMPO = dict(zip(MEDIDAS, ("pagan", "abandonan", "formados", "pendientes_a_la_vista")))
RUIDO = 1.25                # lo que varían los tickets de un día a otro, en veces la raíz de su media
# qué se puede medir: qué enseña cada fuente, cuántos días tarda y cuántas personas observan
FUENTES = {k: {"da": [k], "dias": DEMORA[k], "observadores": 1} for k in ("contar_fila", "contar_salidas", "cronometrar")}

BETA_RIESGO = 0.20          # presupuesto de pérdida esperada frente a no actuar: L_max = 0.20 * c_turno * H_0
EPS_CIERRE_TURNOS = 1.5     # umbral mínimo de materialidad: epsilon_cierre = 1.5 * c_turno
TOPE_ETAPA_TURNOS = 16.0    # tope duro de desembolso de etapa independiente de W_t: 16 * c_turno
DIAS_ETAPA = 12             # duración estándar de una etapa reversible
CONTEOS_ETAPA = (0, 3, 6)   # días contados en etapa continua
S_EXT_ETAPA = 64            # sorteos externos CRN para valoración de etapas reversibles
S_EXT_OBS = 48              # sorteos externos CRN para VOI de observaciones en 2 pasos
S_INT_OBS = 16              # sorteos internos CRN para triaje a etapa en VOI de 2 pasos
BASES_EXCLUYENTES = frozenset(("contar_3", "medir_3", "medir_6"))


def plazo(negocio):
    return negocio.get("dias_en_juego", DIAS_EN_JUEGO)


def limite_perdida(negocio):
    """Único parámetro de riesgo del sistema: constante en toda la sesión (usa H_0 = plazo(negocio))."""
    if negocio.get("perdida_maxima_aceptable") is not None:
        return float(negocio["perdida_maxima_aceptable"])
    return float(BETA_RIESGO * negocio["costo_turno"] * plazo(negocio))


def epsilon_cierre(negocio):
    """Umbral mínimo de materialidad para no cambiar por ruido numérico."""
    return float(EPS_CIERRE_TURNOS * negocio["costo_turno"])


def deshacer(accion, negocio):
    """Pesos de terminar una contratación ya hecha. Cambiar de puesto o de turno se deshace sin pagar."""
    return negocio.get("costo_deshacer", 0) if accion.startswith("contratar") else 0


def umbral_sin_modelo(k_obs, nu=NU_VEROSIM, kappa=KAPPA_CAL):
    """Umbral calibrado Z_adm(K_obs) = F_{t_nu}^{-1}(1 - 0.01 / (2 * K_obs)) * kappa."""
    k = max(int(k_obs), 1)
    return float(student_t.ppf(1.0 - 0.01 / (2.0 * k), nu) * kappa)


def log_verosimilitud_t(g_obs, mu, sigma, nu=NU_VEROSIM):
    """Log-verosimilitud t-Student (nu=10) vectorizada. Devuelve (ll, |z|)."""
    s = np.maximum(np.asarray(sigma, float), 1e-6)
    z = (np.asarray(g_obs, float) - np.asarray(mu, float)) / s
    ll = -0.5 * (nu + 1.0) * np.log1p((z * z) / nu) - np.log(s)
    return ll, np.abs(z)


def _salidas_anscombe(rate, dias, cubre=1.0):
    """Media y desviación en raíz de Anscombe para conteos de salidas con visibilidad gamma ~ U(0.5, 1.0)."""
    lam = np.maximum(np.asarray(rate, float) * dias * cubre, 0.0)
    mu = np.sqrt(0.75 * lam + 0.375)
    var_factor = (0.5 ** 2 / 12.0 + (ERROR_MODELO ** 2) * (0.75 ** 2)) / 0.75
    sigma = 0.5 * np.sqrt(1.0 + lam * var_factor)
    return mu, sigma


def evaluar_canal(c, canal):
    """Evalúa un canal único sobre `c` devolviendo `(ll_mq, lista_z_continuos)` sin doble conteo de línea base.

    `ll_mq`: array de forma `(M_op, Q)`.
    `lista_z_continuos`: lista de `(nombre_legible, z_abs_mq)` para la compuerta `sin_modelo`.
    """
    tipo, datos = canal
    M, Q = len(c), len(c.pesos_q)
    ll = np.zeros((M, Q), float)
    zs = []

    def _suma_op(nombre, g_obs, mu_op, sig_op):
        nonlocal ll
        l1, z1 = log_verosimilitud_t(g_obs, mu_op, sig_op)
        ll = ll + l1[:, None]
        zs.append((nombre, np.broadcast_to(z1[:, None], (M, Q))))

    def _suma_mq(nombre, g_obs, mu_mq, sig_mq):
        nonlocal ll
        l2, z2 = log_verosimilitud_t(g_obs, mu_mq, sig_mq)
        ll = ll + l2
        zs.append((nombre, z2))

    if tipo == "pos_base":
        _suma_op("los tickets de cada cuarto de hora", 0.0, c.base["ajuste"], np.full(M, SIGMA_AJUSTE_POS))
        if datos.get("con_entradas") and "personas_pico" in c.p:
            medio = np.log(0.85 * 1.4) / 2.0
            sig = np.log(1.4 / 0.85) / 4.0
            _suma_op("la gente que entra", medio, np.log(np.maximum(c.p["personas_pico"], 1e-6)), np.full(M, sig))
    elif tipo == "cronometrar":
        error = {"cobro": 0.05, "preparacion": 0.05, **c.negocio.get("error_cronometro", {})}
        for k, (val, se_rel) in datos.items():
            sig = float(np.hypot(se_rel, error[k]))
            _suma_op("cronometrar 40 cobros y 40 preparaciones", np.log(max(val, 1e-6)), np.log(np.maximum(c.p[k], 1e-6)), np.full(M, sig))
    elif tipo == "contar_fila":
        acc = datos.get("accion")
        pred = c.base if acc is None else c.efecto(acc, datos.get("novato", False))
        n = max(int(datos["dias"]), 1)
        nombre = datos.get("nombre", "contar cada 5 minutos, tres picos, los grupos formados y los pedidos pendientes")
        for k in ("formados", "pendientes"):
            if k in datos:
                val, s_emp = datos[k]
                sig = float(np.hypot(max(s_emp, ERROR_FILA) / np.sqrt(n), ERROR_MODELO))
                _suma_op(nombre, np.log(max(val, 0.0) + 0.5), np.log(np.maximum(pred[CAMPO[k]], 0.0) + 0.5), np.full(M, sig))
    elif tipo == "contar_salidas":
        acc = datos.get("accion")
        pred = c.base if acc is None else c.efecto(acc, datos.get("novato", False))
        n = max(int(datos["dias"]), 1)
        cubre = {"se_van": c.negocio.get("cobertura_salidas", 1.0), "miran": 1.0}
        nombre = datos.get("nombre", "contar en tres picos los grupos que dejan la fila y los que miran desde la puerta y siguen de largo")
        for k, campo in (("se_van", "abandonan"), ("miran", "no_entran")):
            if datos.get(k) is not None:
                v = max(float(datos[k]), 0.0)
                mu, sig = _salidas_anscombe(pred[campo], n, cubre[k])
                _suma_op(nombre, np.sqrt(v + 0.375), mu, sig)
    elif tipo == "pregunta_dueno":
        si = bool(datos["cabe"])
        tope = max(c.negocio["personal"]["barra"])
        l_disc = np.where((c.p["puestos_barra"] > tope) == si, np.log(1.0 - EPS_DUENO), np.log(EPS_DUENO))
        ll = ll + l_disc[:, None]
    elif tipo == "etapa_tickets":
        acc, R, n_sin = datos["accion"], max(int(datos["R"]), 1), max(int(datos["n_sin"]), 1)
        y0, y1, delta_y = float(datos["y0"]), float(datos["y1"]), float(datos["delta_y"])
        ruido = float(c.negocio.get("ruido_tickets", RUIDO))
        deriva = float(c.negocio.get("cambio_de_demanda", 0.0))
        mu_mq = clientes.de_mas_en_pico(c, acc, R).mean(axis=-1)
        if mu_mq.ndim == 1:
            mu_mq = np.broadcast_to(mu_mq[:, None], (M, Q))
        sig = float(np.hypot(ruido * np.sqrt(max(y1, 1.0) / R + max(y0, 1.0) / n_sin), deriva * max(y0, 1.0)))
        _suma_mq("lo que pasó al aplicarlo", delta_y, mu_mq, np.full((M, Q), sig))
    elif tipo == "prueba_alternada":
        acc, n_con, n_sin = datos["accion"], max(int(datos["n_con"]), 1), max(int(datos["n_sin"]), 1)
        dif = diferencia(c, acc, n_con, n_sin, contados=None, registros=False)
        for k in datos["medidas"]:
            if k in datos["visto"]:
                d_op, s_op = dif[k]
                _suma_op("lo que pasó al aplicarlo", float(datos["visto"][k]), d_op, s_op)
    elif tipo == "evidencia_distancia":
        # Compatibilidad para pruebas unitarias que inyectan Evidencia directa
        dist = np.asarray(datos["fn"](c), float)
        z_arr = np.abs(dist) * 4.0
        l1 = -0.5 * (NU_VEROSIM + 1.0) * np.log1p((z_arr * z_arr) / NU_VEROSIM)
        ll = ll + l1[:, None]
        zs.append((datos["nombre"], np.broadcast_to(z_arr[:, None], (M, Q))))
    else:
        raise ValueError(f"Tipo de canal desconocido: {tipo}")
    return ll, zs


def evaluar_canales(c, canales):
    """Evalúa todos los canales acumulados sobre `c`.

    Devuelve `(ll_total_mq, z_max_mq, z_por_canal, k_continuos)`.
    """
    M, Q = len(c), len(c.pesos_q)
    ll_tot = np.zeros((M, Q), float)
    z_por_canal = []
    for canal in canales:
        ll_c, zs_c = evaluar_canal(c, canal)
        ll_tot += ll_c
        z_por_canal.extend(zs_c)
    if z_por_canal:
        z_max = np.max([z for _, z in z_por_canal], axis=0)
    else:
        z_max = np.zeros((M, Q), float)
    return ll_tot, z_max, z_por_canal, len(z_por_canal)


def total(c, acciones, dias, puestas=None, estado_inicial=None):
    """Pesos en los próximos `dias` por acción, dejándola puesta: `(M_op, Q, A)`.

    `puestas`: {acción: días que ya lleva}. Si se pasa `estado_inicial`, integra desde ese estado.
    """
    out = []
    for a in acciones:
        ya = (puestas or {}).get(a, 0)
        if estado_inicial is not None:
            x = clientes.acumulado(c, a, dias, cuesta(a, c.negocio), estado_inicial=estado_inicial, dias_ya_trabajados=ya)
            out.append(x[..., dias])
        else:
            x = clientes.acumulado(c, a, max(plazo(c.negocio), ya + dias), cuesta(a, c.negocio))
            out.append(x[..., ya + dias] - x[..., ya])
    return np.stack(out, axis=-1)


def ruido_diario(c, dias):
    """Desviación del promedio de tickets del día en `dias` días, frente a los registros de antes."""
    y, n = c.base["tickets_dia"], c.negocio
    return np.hypot(n.get("ruido_tickets", RUIDO) * np.sqrt(y / dias + y / n.get("dias_de_registro", 36)), n.get("cambio_de_demanda", 0) * y)


def _sigue(x, corte, ruido):
    """Probabilidad de que lo observado pase el corte (normal, aproximada con la logística)."""
    return 1 / (1 + np.exp(np.clip(-1.702 * (x - corte) / ruido, -50, 50)))


def _aplana_mq(arr, Q=None):
    """Aplana tensores `(M_op, Q, ...)` a `(M_op * Q, ...)` para integradores/reglas planas."""
    arr = np.asarray(arr, float)
    if arr.ndim == 3:
        return arr.reshape(-1, arr.shape[-1])
    if arr.ndim == 2 and Q is not None:
        return arr.reshape(-1)
    return arr


def por_etapas(c, accion, dias, puestas=None):
    """Pesos de aplicar, revisar un día y quitar el cambio si los tickets no crecieron lo suficiente. Devuelve (modelos, Q) y el plan."""
    J_mq = total(c, [accion], dias, puestas)[..., 0]
    costo, ya = cuesta(accion, c.negocio), (puestas or {}).get(accion, 0)
    if accion == "nada" or dias < 2 * VENTANA:
        return J_mq, None
    Q = len(c.pesos_q)
    pesos = clientes.acumulado(c, accion, max(plazo(c.negocio), ya + dias), costo)
    mas = clientes.de_mas(c, accion, max(plazo(c.negocio), ya + dias), costo)
    ruido = ruido_diario(c, VENTANA)[:, None] if J_mq.ndim == 2 else ruido_diario(c, VENTANA)
    W = c.pesos()
    W_use = W if J_mq.ndim == 2 else W.sum(axis=1)
    r = c.rival()
    g = grupos(r, c.vivos, W.sum(1))
    paga, mejor_, plan = costo / np.mean(c.negocio["margen_ticket"]), None, None
    for R in range(VENTANA, dias - 11, 12):
        lleva = pesos[..., ya + R] - pesos[..., ya]
        visto = mas[..., ya + R - VENTANA:ya + R].mean(-1)
        for u in UMBRALES if paga else (0.0,):
            p = _sigue(visto, u * paga, ruido)
            V = p * J_mq + (1 - p) * (lleva - deshacer(accion, c.negocio))
            if g:
                pierde = max(float((W_use[m] * np.maximum(J_mq[m], 0) - W_use[m] * V[m]).sum() / max(W_use[m].sum(), 1e-12)) for m in g)
            else:
                pierde = 0.0
            if mejor_ is None or pierde < mejor_:
                mejor_, plan = pierde, (V, {"dia": R, "tickets_de_mas_por_dia": round(float(u * paga), 1)})
    return plan


def vale(c, acciones, dias, puestas=None, estado_inicial=None):
    """Pesos de cada acción en todo el plazo: `(M_op, Q, A)`."""
    return total(c, acciones, dias, puestas, estado_inicial=estado_inicial)


def grupos(r, vivos, w_op=None):
    """Candidatos en pie de cada rival que sigue en pie (por masa posterior si se pasa `w_op`, o por conteo)."""
    if w_op is not None and float(np.sum(w_op[vivos])) > 0:
        tot = float(np.sum(w_op[vivos]))
        return [m for m in ((vivos & (r == k)) for k in RIVALES) if m.any() and float(w_op[m].sum()) > MINIMO_POR_RIVAL * tot]
    return [m for m in ((vivos & (r == k)) for k in RIVALES) if m.sum() > MINIMO_POR_RIVAL * vivos.sum()]


def vetadas(c, acciones, tope):
    """Acciones que empeoran la espera completa más de lo que el dueño acepta en >= 50 % de la masa posterior o de algún rival vivo."""
    w_op = c.pesos_op()
    r = c.rival()
    g = [m for m in ((c.vivos & (r == k)) for k in RIVALES) if m.any() and float(w_op[m].sum()) >= 0.05]
    if not g:
        g = grupos(r, c.vivos, w_op)
    out = set()
    for a in acciones:
        if a == "nada":
            continue
        empeora = (c.efecto(a)["espera"] - c.base["espera"]) > tope
        if float(w_op[empeora].sum()) >= 0.50 or any(float(w_op[m & empeora].sum()) / max(float(w_op[m].sum()), 1e-12) >= 0.50 for m in g):
            out.add(a)
    return out


def mejor(J, g, permitidas, tolera, actual=0):
    """Acción con menor arrepentimiento en el peor rival. J: (candidatos, acciones) o (M_op, Q, acciones)."""
    if J.ndim == 3:
        Q = J.shape[1]
        J = J.reshape(-1, J.shape[-1])
        g = [np.repeat(m, Q) for m in g]
    falta = np.where(permitidas, J, -np.inf).max(1, keepdims=True) - J
    peor = np.where(permitidas, np.max([falta[m].mean(0) for m in g], 0), np.inf)
    return (actual if peor[actual] <= tolera else int(peor.argmin())), peor


def diferencia(c, accion, n_con, n_sin, contados=None, registros=False):
    """Lo que mostraría la acción en cada candidato y su desviación típica: {medida: (diferencia, desviación)}.

    Es la única definición de ruido para ensayos alternados y bandas proyectadas.
    """
    b, e, out = c.base, c.efecto(accion, True), {}
    dias, ruido, cubre = (n_con, n_sin), c.negocio.get("ruido_tickets", RUIDO), c.negocio.get("cobertura_salidas", 1)
    for k, campo in CAMPO.items():
        x, y = b[campo], e[campo]
        n_c, n_s = dias if k == "tickets_pico" else contados or dias
        if k == "se_van":
            x, y = x * cubre, y * cubre
        if k == "tickets_pico" and registros:
            dm = clientes.de_mas_en_pico(c, accion, n_c).mean(-1)
            # Promedio ponderado por pesos_q sobre Q para bandas 1D operativas
            dm_op = dm @ c.pesos_q if dm.ndim == 2 else dm
            y = x + dm_op
        d = y - x
        if k == "tickets_pico":
            s = np.hypot(ruido * np.sqrt(x / n_s + y / n_c), c.negocio.get("cambio_de_demanda", 0) * x if registros else 0)
        elif k == "se_van":
            s = np.sqrt((x + 0.15) / n_s + (y + 0.15) / n_c) + ERROR_MODELO * np.abs(d)
        else:
            s = np.sqrt((ERROR_FILA * x) ** 2 / n_s + (ERROR_FILA * y) ** 2 / n_c + 0.01) + ERROR_MODELO * np.abs(d)
        out[k] = d, s
    return out


def _fuentes(c, negocio, a_probar):
    """Lo que mostraría cada fuente en cada candidato: columnas (valor, desviación), costo en pesos y días de demora."""
    fuentes = negocio.get("fuentes", FUENTES)
    b, L, dia, out = c.base, lambda x: np.log(x + 0.5), negocio["costo_observar_dia"], {}
    error = {"cobro": 0.1, "preparacion": 0.1, **{k: float(np.hypot(0.087, v)) for k, v in negocio.get("error_cronometro", {}).items()}}
    for nombre, q in fuentes.items():
        n = q["dias"]
        fila = np.full(len(c), np.hypot(ERROR_FILA / np.sqrt(n), ERROR_MODELO))
        cubre = negocio.get("cobertura_salidas", 1.0)
        mu_van, sig_van = _salidas_anscombe(b["abandonan"], n, cubre)
        mu_mir, sig_mir = _salidas_anscombe(b["no_entran"], n, 1.0)
        cols = {
            "contar_fila": [(L(b["formados"]), fila), (L(b["pendientes_a_la_vista"]), fila)],
            "contar_salidas": [(mu_van, sig_van)] if negocio.get("no_mide_desistir") else [(mu_van, sig_van), (mu_mir, sig_mir)],
            "cronometrar": [(np.log(c.p[k]), np.full(len(c), error[k])) for k in ("cobro", "preparacion")],
        }
        out[nombre] = [col for base in q["da"] for col in cols[base]], n * q["observadores"] * dia, n, None
    for a in a_probar:
        out["probar:" + a] = ([d for d in diferencia(c, a, DIAS_PRUEBA, DIAS_PRUEBA).values()], 2 * DIAS_PRUEBA * dia, 2 * DIAS_PRUEBA, a)
    return out


RAZON_PREVIA = 3.0          # sensibilidad a los pesos previos entre rivales (se reemplaza por D<=L_max en Fase 2)
PESO_MINIMO_RIVAL = 0.01    # un rival cae si su plausibilidad posterior baja de 1 %


def _log_prior(g, n):
    """Peso previo igual por rival activo, uniforme dentro de cada rival."""
    out = np.full(n, -np.inf)
    for m in g:
        out[m] = -np.log(len(g) * m.sum())
    return out


def log_peso_actual(c, g=None):
    """Log-pesos actuales de forma `(M_op, Q)` (siempre finitos para vivos, nunca None)."""
    lw = np.where((c.distancia <= 1)[:, None], c.log_peso, -np.inf)
    return lw


def _log_verosimilitud(cols, y_obs):
    """Log-verosimilitud t-Student (nu=10) de observar `y_obs` bajo cada candidato."""
    ll = np.zeros(len(cols[0][0]))
    for (d, s), yk in zip(cols, y_obs):
        l1, _ = log_verosimilitud_t(yk, d, s)
        ll += l1
    return ll


def pesos_rivales(g, log_w):
    """Devuelve `(log_W, pi_unif, bf)` por grupo en `g`, usando `log_w` (1D o 2D `(M_op, Q)`)."""
    log_W = []
    for m in g:
        lm = log_w[m]
        ok = np.isfinite(lm)
        if not ok.any():
            log_W.append(-np.inf)
        else:
            mx = float(lm[ok].max())
            log_W.append(mx + float(np.log(np.exp(lm[ok] - mx).sum())))
    log_W = np.array(log_W, float)
    mx = float(np.max(log_W)) if len(log_W) and np.isfinite(log_W).any() else 0.0
    bf = np.exp(log_W - mx) if np.isfinite(mx) else np.zeros_like(log_W)
    s = float(bf.sum())
    pi_unif = bf / s if s > 0 else np.full(len(g), 1.0 / max(len(g), 1))
    return log_W, pi_unif, bf


def _logsumexp_q(log_w):
    """Marginaliza log_w `(M_op, Q)` sobre `Q` devolviendo `(M_op,)`."""
    if log_w.ndim == 1:
        return log_w
    ok = np.isfinite(log_w)
    out = np.full(log_w.shape[0], -np.inf)
    hay = ok.any(axis=1)
    if hay.any():
        lm = log_w[hay]
        mx = np.where(np.isfinite(lm), lm, -np.inf).max(axis=1, keepdims=True)
        out[hay] = mx[:, 0] + np.log(np.where(np.isfinite(lm), np.exp(np.where(np.isfinite(lm), lm - mx, -np.inf)), 0.0).sum(axis=1))
    return out


def riesgo_posterior(J, g, log_w, permitidas, tolera, actual=0, K=RAZON_PREVIA, falta_pre=None):
    """Acción con menor arrepentimiento posterior robusto sobre el conjunto credal Pi_K (soporta 2D y 3D `(M_op, Q, A)`)."""
    if falta_pre is not None:
        falta = falta_pre
        if log_w.ndim == 2:
            log_w = _logsumexp_q(log_w)
    else:
        if J.ndim == 3:
            M_op, Q, A = J.shape
            J = J.reshape(M_op * Q, A)
            if log_w.ndim == 2:
                log_w = log_w.reshape(M_op * Q)
            else:
                log_w = np.repeat(log_w, Q)
            g = [np.repeat(m, Q) for m in g]
        elif log_w.ndim == 2:
            log_w = _logsumexp_q(log_w)
        falta = np.where(permitidas, J, -np.inf).max(1, keepdims=True) - J
    log_W, _, bf = pesos_rivales(g, log_w)
    activos = [k for k in range(len(g)) if np.isfinite(log_W[k])]
    if not activos:
        return mejor(J, g, permitidas, tolera, actual)
    reg = []
    for k in activos:
        m = g[k]
        lm = log_w[m]
        ok = np.isfinite(lm)
        ex = np.exp(lm[ok] - lm[ok].max())
        wm = ex / ex.sum()
        reg.append(wm @ falta[m][ok])
    reg = np.array(reg)
    wb = bf[activos]
    M, A = reg.shape
    if np.isinf(K):
        peor = np.where(permitidas, reg.max(0), np.inf)
    elif K <= 1.0:
        p = wb / wb.sum()
        peor = np.where(permitidas, p @ reg, np.inf)
    else:
        peor = np.full(A, np.inf)
        for a in range(A):
            if not permitidas[a]:
                continue
            r = reg[:, a]
            orden = np.argsort(-r)
            mejor_r = -np.inf
            for s in range(M + 1):
                mult = np.ones(M)
                if s > 0:
                    mult[orden[:s]] = K
                wm = wb * mult
                v = float((wm @ r) / wm.sum())
                if v > mejor_r:
                    mejor_r = v
            peor[a] = mejor_r
    return (actual if peor[actual] <= tolera else int(peor.argmin())), peor


def _elige_bayes(log_w, J, permitidas):
    """Acción permitida con mayor pago esperado bajo `log_w` (soporta 2D y 3D `(M_op, Q, A)`)."""
    if J.ndim == 3:
        M_op, Q, A = J.shape
        J = J.reshape(M_op * Q, A)
        log_w = log_w.reshape(M_op * Q) if log_w.ndim == 2 else np.repeat(log_w, Q)
    elif log_w.ndim == 2:
        log_w = _logsumexp_q(log_w)
    ok = np.isfinite(log_w)
    if not ok.any():
        return 0
    lw = log_w[ok] - log_w[ok].max()
    w = np.exp(lw)
    w /= w.sum()
    return int(np.where(permitidas, w @ J[ok], -np.inf).argmax())


def _sortea_en_rival(m, log_w, por_rival, rng):
    """Sortea índices operativos del rival `m` según sus pesos posteriores `log_w`."""
    lw_op = _logsumexp_q(log_w)
    idx = np.flatnonzero(m)
    lm = lw_op[idx]
    ok = np.isfinite(lm)
    if not ok.any():
        return rng.choice(idx, min(por_rival, len(idx)), replace=False)
    idx, lm = idx[ok], lm[ok]
    ex = np.exp(lm - lm.max())
    p = ex / ex.sum()
    n = min(por_rival, len(idx))
    if np.allclose(p, p[0]):
        return rng.choice(idx, n, replace=False)
    return rng.choice(idx, n, replace=True, p=p)


def _espera_q(J_mq, log_w_mq):
    """Marginaliza `J` `(M_op, Q, ...)` sobre `Q` usando los pesos condicionales `W(q | m)`."""
    ok = np.isfinite(log_w_mq)
    mx = np.where(ok, log_w_mq, -np.inf).max(axis=1, keepdims=True)
    mx_safe = np.where(np.isfinite(mx), mx, 0.0)
    w = np.where(ok, np.exp(np.where(ok, log_w_mq - mx_safe, -np.inf)), 0.0)
    s = w.sum(axis=1, keepdims=True)
    wq = np.where(s > 0, w / np.where(s > 0, s, 1.0), 1.0 / J_mq.shape[1])
    if J_mq.ndim == 2 and log_w_mq.ndim == 2 and J_mq.shape == log_w_mq.shape:
        return (J_mq * wq).sum(axis=1)
    if J_mq.ndim == 3:
        return (J_mq * wq[:, :, None]).sum(axis=1)
    return J_mq


class _Camino:
    """Lo que daría aplicar una acción, seguirla con los tickets y corregir si no resulta, durante los días que queden."""

    def __init__(self, c, acciones, permitidas, turno, dias_registro, contados=None):
        self.c, self.acciones, self.permitidas, self.turno, self.n_sin = c, acciones, permitidas, turno, dias_registro
        self.contados, self.medidas = contados, MEDIDAS if contados else ("tickets_pico",)
        self.r, self._hecho = c.rival(), {}

    def elige(self, log_w, J, dias=0, actual=0):
        return _elige_bayes(log_w, J, self.permitidas)

    def elige_firme(self, log_w, J, g, dias, actual=0):
        """Acción que el ejecutor realmente aplicaría: solo cambia si es firme bajo `riesgo_posterior`."""
        tolera = ALCANZA * self.turno * dias
        a, peor = riesgo_posterior(J, g, log_w, self.permitidas, tolera, actual, K=RAZON_PREVIA)
        return a if a == actual or peor[a] <= tolera else actual

    def _solo(self, a, dias):
        if (a, dias) not in self._hecho:
            self._hecho[a, dias] = total(self.c, [self.acciones[a]], dias)[..., 0]
        return self._hecho[a, dias]

    def _tablas(self, a, dias, seguir):
        if (a, dias, seguir) not in self._hecho:
            c, accion, s = self.c, self.acciones[a], min(DIAS_SEGUIMIENTO, dias, seguir)
            J = vale(c, self.acciones, dias - s, {accion: s})
            J[..., np.arange(len(self.acciones)) != a] -= deshacer(accion, c.negocio)
            J_op = _espera_q(J, log_peso_actual(c)) if J.ndim == 3 else J
            primeros = total(c, [accion], s)[..., 0]
            dif = diferencia(c, accion, s, self.n_sin, self.contados, True)
            self._hecho[a, dias, seguir] = primeros, J, J_op, dias - s, [dif[k] for k in self.medidas]
        return self._hecho[a, dias, seguir]

    def pesos(self, i, a, log_w, dias, azar, seguir=DIAS_SEGUIMIENTO, q_idx=None):
        """Si la verdad fuera el candidato `(i, q_idx)` y se empezara por la acción a."""
        if a == 0:
            return 0.0
        if seguir <= 0:
            val = self._solo(a, dias)
            return float(val[i, q_idx] if val.ndim == 2 else val[i])
        primeros, J, J_op, quedan, ve = self._tablas(a, dias, seguir)
        p_i = float(primeros[i, q_idx] if primeros.ndim == 2 else primeros[i])
        if not quedan:
            return p_i
        azar = np.atleast_1d(azar)
        y_obs = [d[i] + e * s[i] for (d, s), e in zip(ve, azar)]
        ll_op = _log_verosimilitud(ve, y_obs)
        lw_op = _logsumexp_q(log_w) if log_w.ndim == 2 else log_w
        a_next = self.elige(lw_op + ll_op, J_op, quedan, a)
        j_val = float(J[i, q_idx, a_next] if J.ndim == 3 else J[i, a_next])
        return p_i + j_val


def evalua_terminal(J, W, actual=0, costo_deshacer=0.0):
    """Ganancia esperada G(a; W) y daño esperado D(a; W) frente al statu quo seguro 'nada' (índice 0).

    Si `actual != 0`, retirarse a 'nada' o cambiar de acción paga `costo_deshacer`, mientras conservar `actual`
    lo evita. Así retirar una etapa reversible a 'nada' siempre tiene D('nada') = 0 y nunca queda bloqueado.
    """
    J = np.asarray(J, float)
    W = np.asarray(W, float)
    if J.ndim == 3:
        M, Q, A = J.shape
        J2 = J.reshape(M * Q, A)
        W2 = W.reshape(M * Q) if W.ndim == 2 else np.repeat(W, Q)
    else:
        J2 = J
        W2 = W.sum(axis=1) if W.ndim == 2 else W
    sw = float(W2.sum())
    w = W2 / sw if sw > 0 else np.full(len(W2), 1.0 / max(len(W2), 1))
    if costo_deshacer and actual != 0:
        cambia = np.arange(J2.shape[1]) != actual
        J_net = J2 - np.where(cambia, float(costo_deshacer), 0.0)[None, :]
    else:
        J_net = J2
    dJ = J_net - J_net[:, 0:1]
    G = w @ dJ
    D = w @ np.maximum(0.0, -dJ)
    return G, D


def delta(J, W, permitidas, l_max, eps_cierre=0.0, actual=0, costo_deshacer=0.0):
    """Regla terminal única (§2.1): argmax_{a in A_ok} G(a; W), con D(a; W) <= l_max y G(a; W) >= umbral."""
    G, D = evalua_terminal(J, W, actual=actual, costo_deshacer=costo_deshacer)
    perm = np.asarray(permitidas, bool)
    umbral = np.full(len(G), float(eps_cierre))
    umbral[0] = 0.0
    if actual != 0:
        umbral[actual] = 0.0
    ok = perm & (D <= l_max) & (G >= umbral)
    ok[0] = True
    a_star = int(np.where(ok, G, -np.inf).argmax())
    return a_star, G, D


def _delta_batch(dJ_flat, neg_dJ_flat, W_batch, permitidas, l_max, eps_cierre, actual=0):
    """Evaluación vectorizada de `delta` sobre un lote de `S` creencias `W_batch` `(S, K)`."""
    G = W_batch @ dJ_flat
    D = W_batch @ neg_dJ_flat
    perm = np.asarray(permitidas, bool)
    umbral = np.full(dJ_flat.shape[1], float(eps_cierre))
    umbral[0] = 0.0
    if actual != 0:
        umbral[actual] = 0.0
    ok = perm[None, :] & (D <= l_max) & (G >= umbral[None, :])
    ok[:, 0] = True
    a_star = np.where(ok, G, -np.inf).argmax(axis=1)
    return a_star, G, D


def ganancia_max_rival(c, J, W, permitidas, actual=0, costo_deshacer=0.0, masa_min=0.05):
    """G_max^+ = max_{a != 0, perm[a]} max_{r : pi(r) >= masa_min} E_W[Delta J(m, q, a) | r]."""
    r = c.rival()
    w_op = W.sum(axis=1) if W.ndim == 2 else W
    perm = np.asarray(permitidas, bool)
    cands = [a for a in range(J.shape[-1]) if a != 0 and perm[a]]
    if not cands:
        return 0.0
    mejor_g = 0.0
    hay_rival = False
    for rv in RIVALES:
        m = c.vivos & (r == rv)
        if not m.any():
            continue
        pi_r = float(w_op[m].sum())
        if pi_r < masa_min:
            continue
        hay_rival = True
        Gr, _ = evalua_terminal(J[m], W[m], actual=actual, costo_deshacer=costo_deshacer)
        mejor_g = max(mejor_g, float(np.max(Gr[cands])))
    if not hay_rival:
        G_all, _ = evalua_terminal(J, W, actual=actual, costo_deshacer=costo_deshacer)
        mejor_g = max(0.0, float(np.max(G_all[cands])))
    return mejor_g


def _log_t_batch(y_obs, mu, sigma, nu=NU_VEROSIM):
    """Log-verosimilitud t-Student (nu=10) en lote: `y_obs` `(S, 1)`, `mu`/`sigma` `(1, K)` -> `(S, K)`."""
    s = np.maximum(sigma, 1e-6)
    z = (y_obs - mu) / s
    return -0.5 * (nu + 1.0) * np.log1p((z * z) / nu) - np.log(s)


def _normaliza_batch(lw_batch):
    """Normaliza filas de log-pesos `(S, K)` a pesos `(S, K)` que suman 1 sin producir NaN."""
    ok = np.isfinite(lw_batch)
    mx = np.where(ok, lw_batch, -np.inf).max(axis=1, keepdims=True)
    mx_safe = np.where(np.isfinite(mx), mx, 0.0)
    w = np.where(ok, np.exp(np.where(ok, lw_batch - mx_safe, -np.inf)), 0.0)
    s = w.sum(axis=1, keepdims=True)
    return np.where(s > 0, w / np.where(s > 0, s, 1.0), 1.0 / max(lw_batch.shape[1], 1))


def _dJ_y_neg(J_mq, actual, costo_deshacer):
    """Precalcula `(dJ_flat, neg_dJ_flat)` de forma `(K, A)` frente al statu quo seguro 'nada' (índice 0)."""
    M, Q, A = J_mq.shape
    J2 = J_mq.reshape(M * Q, A)
    if costo_deshacer and actual != 0:
        cambia = np.arange(A) != actual
        J_net = J2 - np.where(cambia, float(costo_deshacer), 0.0)[None, :]
    else:
        J_net = J2
    dJ = J_net - J_net[:, 0:1]
    return dJ, np.maximum(0.0, -dJ)


def _canales_etapa_continua(c, negocio, accion_e, R, n_c, dias_registro, q1):
    """Canales de observación simulados en una etapa continua `(a, R, n_c)` sin doble conteo de línea base."""
    M, Q = len(c), len(c.pesos_q)
    base_p = c.base["pagan"][:, None, None]
    mu_tk = (q1["pagan"] - base_p).mean(axis=-1)
    if mu_tk.ndim == 1:
        mu_tk = np.broadcast_to(mu_tk[:, None], (M, Q))
    y0 = np.maximum(c.base["pagan"], 1.0)[:, None]
    y1 = np.maximum(y0 + mu_tk, 1.0)
    ruido = float(negocio.get("ruido_tickets", RUIDO))
    deriva = float(negocio.get("cambio_de_demanda", 0.0))
    sig_tk = np.hypot(ruido * np.sqrt(y1 / max(R, 1) + y0 / max(dias_registro, 1)), deriva * y0)
    canales_mq = [(mu_tk.reshape(-1), sig_tk.reshape(-1))]
    canales_op = []
    if n_c > 0:
        ef = c.efecto(accion_e, True)
        sig_f = np.full(M, np.hypot(ERROR_FILA / np.sqrt(n_c), ERROR_MODELO))
        canales_op.append((np.log(np.maximum(ef["formados"], 0.0) + 0.5), sig_f))
        canales_op.append((np.log(np.maximum(ef["pendientes_a_la_vista"], 0.0) + 0.5), sig_f))
        mu_sv, sig_sv = _salidas_anscombe(ef["abandonan"], n_c, negocio.get("cobertura_salidas", 1.0))
        canales_op.append((mu_sv, sig_sv))
        if not negocio.get("no_mide_desistir"):
            mu_mr, sig_mr = _salidas_anscombe(ef["no_entran"], n_c, 1.0)
            canales_op.append((mu_mr, sig_mr))
    return canales_mq, canales_op


def _simula_ll_etapa(canales_mq, canales_op, idx_s, m_s, M, Q, rng, act_m=None):
    """Simula observaciones `Y_e` desde `(idx_s, m_s)` con ruido t_10 y devuelve `ll_batch` `(S, M_act*Q)`."""
    S = len(idx_s)
    if act_m is None:
        K = M * Q
        ll = np.zeros((S, K), float)
        for mu_k, sig_k in canales_mq:
            y = mu_k[idx_s] + sig_k[idx_s] * rng.standard_t(NU_VEROSIM, size=S)
            ll += _log_t_batch(y[:, None], mu_k[None, :], sig_k[None, :])
        if canales_op:
            ll_op = np.zeros((S, M), float)
            for mu_m, sig_m in canales_op:
                y = mu_m[m_s] + sig_m[m_s] * rng.standard_t(NU_VEROSIM, size=S)
                ll_op += _log_t_batch(y[:, None], mu_m[None, :], sig_m[None, :])
            ll += np.repeat(ll_op, Q, axis=1)
        return ll
    # Soporte activo de partículas operativas (exacto hasta 1e-7, 5-10x más rápido tras observaciones)
    n_act = len(act_m)
    K_act = n_act * Q
    ll = np.zeros((S, K_act), float)
    for mu_k, sig_k in canales_mq:
        y = mu_k[idx_s] + sig_k[idx_s] * rng.standard_t(NU_VEROSIM, size=S)
        mu_sub = mu_k.reshape(M, Q)[act_m].reshape(K_act)
        sig_sub = sig_k.reshape(M, Q)[act_m].reshape(K_act)
        ll += _log_t_batch(y[:, None], mu_sub[None, :], sig_sub[None, :])
    if canales_op:
        ll_op = np.zeros((S, n_act), float)
        for mu_m, sig_m in canales_op:
            y = mu_m[m_s] + sig_m[m_s] * rng.standard_t(NU_VEROSIM, size=S)
            ll_op += _log_t_batch(y[:, None], mu_m[act_m][None, :], sig_m[act_m][None, :])
        ll += np.repeat(ll_op, Q, axis=1)
    return ll


def _construye_etapas_menu(c, negocio, acciones, permitidas, H, dias_registro, puestas, estado_inicial, actual,
                           puede_contar=True, puede_probar=True, conteos=CONTEOS_ETAPA, incluir_alt=True,
                           cache_cont=None, J_rem_alt=None, H_max=None):
    """Construye el menú de etapas reversibles `E(B)` filtradas por tope duro `L_peor_etapa <= 16 * c_turno`."""
    M, Q = len(c), len(c.pesos_q)
    R = DIAS_ETAPA
    if H <= R:
        return []
    H_ref = max(H, H_max or H)
    turno = float(negocio["costo_turno"])
    tope_duro = TOPE_ETAPA_TURNOS * turno
    dia_obs = float(negocio["costo_observar_dia"])
    c_des_act = float(deshacer(acciones[actual], negocio))
    base_tk = c.base["tickets_dia"][:, None, None]
    margen = c.margen[:, None, None]
    J_R_act = np.zeros((M, Q), float) if (actual == 0 and estado_inicial is None) else total(c, [acciones[actual]], R, puestas, estado_inicial=estado_inicial)[..., 0]
    if cache_cont is None:
        cache_cont = {}
    if incluir_alt and puede_probar and J_rem_alt is None:
        J_rem_alt = vale(c, acciones, H - R, puestas, estado_inicial=estado_inicial)
    menu = []
    for idx_a in range(1, len(acciones)):
        if not permitidas[idx_a]:
            continue
        acc = acciones[idx_a]
        c_des_e = float(deshacer(acc, negocio))
        # 1. Etapas continuas: simular trayectorias acumuladas UNA vez hasta H_ref - R y cortar en H - R
        if acc not in cache_cont:
            dias_ya_1 = (puestas or {}).get(acc, 0)
            q1 = clientes.trayectoria(c, acc, R, estado_inicial=estado_inicial, dias_ya_trabajados=dias_ya_1)
            J_R = np.sum((q1["tickets_dia"] - base_tk) * margen - cuesta(acc, negocio), axis=-1)
            if J_R.ndim == 1:
                J_R = np.broadcast_to(J_R[:, None], (M, Q))
            x_R = q1["estado_final"]
            d_rem_max = H_ref - R
            cum_list = []
            for a2 in acciones:
                if a2 == acc and estado_inicial is None:
                    # Por semigrupo exacto, continuar con acc reutiliza el acumulado ya cacheado en c._pesos[acc]
                    ac = clientes.acumulado(c, acc, max(plazo(negocio), dias_ya_1 + R + d_rem_max), cuesta(acc, negocio))
                    c2 = ac[..., dias_ya_1 + R:dias_ya_1 + R + d_rem_max + 1] - ac[..., dias_ya_1 + R:dias_ya_1 + R + 1]
                else:
                    ya2 = (dias_ya_1 + R) if a2 == acc else 0
                    c2 = clientes.acumulado(c, a2, d_rem_max, cuesta(a2, negocio), estado_inicial=x_R, dias_ya_trabajados=ya2)
                if c2.ndim == 2:
                    c2 = np.broadcast_to(c2[:, None, :], (M, Q, d_rem_max + 1))
                cum_list.append(c2)
            cache_cont[acc] = (q1, J_R, np.stack(cum_list, axis=-1))
        q1, J_R, cum_rem = cache_cont[acc]
        J_rem = cum_rem[:, :, H - R, :]
        dJ_rem, neg_dJ_rem = _dJ_y_neg(J_rem, idx_a, c_des_e)
        for nc in conteos:
            if nc > 0 and not puede_contar:
                continue
            c_obs = nc * dia_obs
            peor = float(np.max(-(J_R - J_R_act) + c_obs + c_des_e))
            if peor > tope_duro:
                continue
            ch_mq, ch_op = _canales_etapa_continua(c, negocio, acc, R, nc, dias_registro, q1)
            menu.append({
                "fuente": f"etapa:{acc}:{nc}", "tipo": "etapa", "accion": acc, "alternar": False,
                "contar": nc, "dias": R, "c_obs": c_obs, "costo_visible": c_obs,
                "J_R_flat": J_R.reshape(-1), "J_rem_flat": J_rem.reshape(M * Q, len(acciones)),
                "dJ_rem": dJ_rem, "neg_dJ_rem": neg_dJ_rem,
                "a_puesto_idx": idx_a, "c_des_post": c_des_e, "c_des_init": c_des_act if idx_a != actual else 0.0,
                "ch_mq": ch_mq, "ch_op": ch_op,
            })
        # 2. Prueba alternada (6+6 días, n_c=12)
        if incluir_alt and puede_probar and puede_contar:
            R_alt = 2 * DIAS_PRUEBA
            if H > R_alt:
                c_obs_alt = R_alt * dia_obs
                J_R_alt = np.broadcast_to((DIAS_PRUEBA * c.valor(acc, True))[:, None], (M, Q))
                peor_alt = float(np.max(-J_R_alt + c_obs_alt + c_des_e))
                if peor_alt <= tope_duro:
                    dif = diferencia(c, acc, DIAS_PRUEBA, DIAS_PRUEBA, contados=None, registros=False)
                    dJ_alt, neg_dJ_alt = _dJ_y_neg(J_rem_alt, actual, c_des_act)
                    menu.append({
                        "fuente": f"probar:{acc}", "tipo": "probar", "accion": acc, "alternar": True,
                        "contar": R_alt, "dias": R_alt, "c_obs": c_obs_alt,
                        "costo_visible": c_obs_alt + (DIAS_PRUEBA * cuesta(acc, negocio) if acc.startswith("contratar") else 0.0),
                        "J_R_flat": J_R_alt.reshape(-1), "J_rem_flat": J_rem_alt.reshape(M * Q, len(acciones)),
                        "dJ_rem": dJ_alt, "neg_dJ_rem": neg_dJ_alt,
                        "a_puesto_idx": actual, "c_des_post": c_des_act, "c_des_init": 0.0,
                        "ch_mq": [], "ch_op": [dif[k] for k in MEDIDAS],
                    })
    return menu


def _evalua_etapa_crn(etapa, lw_flat, J_H_act_flat, Pi_cerrar_s, idx_s, m_s, M, Q, permitidas, l_max, eps, V_cerrar, rng):
    """Evalúa una etapa reversible `e` por CRN sobre `(idx_s, m_s)` devolviendo `V_etapa`, `vale`, `D_camp`, `admisible`, `a2`."""
    ll = _simula_ll_etapa(etapa["ch_mq"], etapa["ch_op"], idx_s, m_s, M, Q, rng)
    W_post = _normaliza_batch(lw_flat[None, :] + ll)
    a2, _, _ = _delta_batch(etapa["dJ_rem"], etapa["neg_dJ_rem"], W_post, permitidas, l_max, eps, actual=etapa["a_puesto_idx"])
    des_post = np.where(a2 != etapa["a_puesto_idx"], etapa["c_des_post"], 0.0)
    Pi_s = (etapa["J_R_flat"][idx_s] - etapa["c_obs"] - etapa["c_des_init"]
            + etapa["J_rem_flat"][idx_s, a2] - des_post - J_H_act_flat[idx_s])
    D_camp = float(np.mean(np.maximum(0.0, -Pi_s)))
    vale_crn = float(np.mean(Pi_s - Pi_cerrar_s))
    return {"V": V_cerrar + vale_crn, "vale": vale_crn, "D_camp": D_camp, "admisible": D_camp <= l_max, "a2": a2}


def _evalua_etapa_en_creencia(etapa, lw_row, W_row, J_H1_act_flat, M, Q, permitidas, l_max, eps, rng, S_int=S_INT_OBS):
    """Estima `(V_pred, admisible)` de lanzar `etapa` bajo una creencia post-observación `(lw_row, W_row)`."""
    K = M * Q
    cdf = np.cumsum(W_row)
    cdf[-1] = 1.0
    u = (np.arange(S_int) + rng.random(S_int)) / S_int
    idx_int = np.minimum(np.searchsorted(cdf, u), K - 1)
    m_int = idx_int // Q
    # Restringir cálculo de log-verosimilitud al soporte activo de partículas operativas (w_op > 1e-6)
    w_op_row = W_row.reshape(M, Q).sum(axis=1)
    act_m = np.flatnonzero(w_op_row > 1e-6)
    if len(act_m) == 0 or len(act_m) >= int(0.8 * M):
        ll = _simula_ll_etapa(etapa["ch_mq"], etapa["ch_op"], idx_int, m_int, M, Q, rng)
        W_post = _normaliza_batch(lw_row[None, :] + ll)
        a2, _, _ = _delta_batch(etapa["dJ_rem"], etapa["neg_dJ_rem"], W_post, permitidas, l_max, eps, actual=etapa["a_puesto_idx"])
    else:
        A = etapa["dJ_rem"].shape[1]
        ll = _simula_ll_etapa(etapa["ch_mq"], etapa["ch_op"], idx_int, m_int, M, Q, rng, act_m=act_m)
        lw_sub = lw_row.reshape(M, Q)[act_m].reshape(-1)
        W_post = _normaliza_batch(lw_sub[None, :] + ll)
        dJ_sub = etapa["dJ_rem"].reshape(M, Q, A)[act_m].reshape(-1, A)
        neg_sub = etapa["neg_dJ_rem"].reshape(M, Q, A)[act_m].reshape(-1, A)
        a2, _, _ = _delta_batch(dJ_sub, neg_sub, W_post, permitidas, l_max, eps, actual=etapa["a_puesto_idx"])
    des_post = np.where(a2 != etapa["a_puesto_idx"], etapa["c_des_post"], 0.0)
    Pi_int = (etapa["J_R_flat"][idx_int] - etapa["c_obs"] - etapa["c_des_init"]
              + etapa["J_rem_flat"][idx_int, a2] - des_post - J_H1_act_flat[idx_int])
    D_pred = float(np.mean(np.maximum(0.0, -Pi_int)))
    return float(np.mean(Pi_int)), D_pred <= l_max


def _sortea_estados_crn(W_flat, S, rng):
    """Sortea `S` índices de estado `(m_s, q_s)` con muestreo sistemático estratificado desde `W_flat`."""
    cdf = np.cumsum(W_flat)
    cdf[-1] = 1.0
    u = (np.arange(S) + rng.random()) / S
    idx = np.minimum(np.searchsorted(cdf, u), len(W_flat) - 1)
    return idx


def _observacion_bloqueada(nombre, usadas, fuentes_dict):
    """Exclusión mutua de observaciones de línea base (§2.2.1): evita repetir canales base ya medidos."""
    if nombre in usadas:
        return True
    if nombre in BASES_EXCLUYENTES and any(u in BASES_EXCLUYENTES for u in usadas):
        return True
    bases_usadas = {b for u in usadas if u in fuentes_dict for b in fuentes_dict[u]["da"]}
    if bases_usadas and set(fuentes_dict[nombre]["da"]).issubset(bases_usadas):
        return True
    return False


def valor_de_contar(c, H, accion, acciones, permitidas, rng, dias_registro, contados, seguir, por_rival=40,
                    puestas=None, estado_inicial=None, actual=0):
    """Pesos netos esperados que agrega contar el pico durante `contados[0]` días al iniciar `accion`, ya descontado su costo."""
    M, Q = len(c), len(c.pesos_q)
    n_c = int(contados[0])
    R = min(int(seguir), max(H - 1, 1))
    if R <= 0 or H <= R or n_c <= 0:
        return -n_c * float(c.negocio["costo_observar_dia"])
    W = c.pesos()
    W_flat = W.reshape(-1)
    lw_flat = log_peso_actual(c).reshape(-1)
    l_max = limite_perdida(c.negocio)
    eps = epsilon_cierre(c.negocio)
    J_H = vale(c, acciones, H, puestas, estado_inicial=estado_inicial)
    J_H_act_flat = J_H[..., actual].reshape(-1)
    idx_s = _sortea_estados_crn(W_flat, S_EXT_ETAPA, rng)
    m_s = idx_s // Q
    # Comparar exactamente etapa_cont(accion, R, n_c) vs etapa_cont(accion, R, 0) por CRN
    c_des_e = float(deshacer(accion, c.negocio))
    idx_a = acciones.index(accion)
    dias_ya_1 = (puestas or {}).get(accion, 0)
    base_tk = c.base["tickets_dia"][:, None, None]
    margen = c.margen[:, None, None]
    q1 = clientes.trayectoria(c, accion, R, estado_inicial=estado_inicial, dias_ya_trabajados=dias_ya_1)
    J_R = np.sum((q1["tickets_dia"] - base_tk) * margen - cuesta(accion, c.negocio), axis=-1)
    if J_R.ndim == 1:
        J_R = np.broadcast_to(J_R[:, None], (M, Q))
    x_R = q1["estado_final"]
    J_rem_list = []
    for a2 in acciones:
        q2 = clientes.trayectoria(c, a2, H - R, estado_inicial=x_R, dias_ya_trabajados=(dias_ya_1 + R) if a2 == accion else 0)
        p2 = np.sum((q2["tickets_dia"] - base_tk) * margen - cuesta(a2, c.negocio), axis=-1)
        if p2.ndim == 1:
            p2 = np.broadcast_to(p2[:, None], (M, Q))
        J_rem_list.append(p2)
    J_rem = np.stack(J_rem_list, axis=-1)
    dJ_rem, neg_dJ_rem = _dJ_y_neg(J_rem, idx_a, c_des_e)
    seed_crn = int(rng.integers(2 ** 31))
    vals = []
    for nc_try in (0, n_c):
        ch_mq, ch_op = _canales_etapa_continua(c, c.negocio, accion, R, nc_try, dias_registro, q1)
        et = {
            "c_obs": nc_try * float(c.negocio["costo_observar_dia"]),
            "J_R_flat": J_R.reshape(-1), "J_rem_flat": J_rem.reshape(M * Q, len(acciones)),
            "dJ_rem": dJ_rem, "neg_dJ_rem": neg_dJ_rem,
            "a_puesto_idx": idx_a, "c_des_post": c_des_e, "c_des_init": 0.0,
            "ch_mq": ch_mq, "ch_op": ch_op,
        }
        res = _evalua_etapa_crn(et, lw_flat, J_H_act_flat, np.zeros(len(idx_s)), idx_s, m_s, M, Q,
                                permitidas, l_max, eps, 0.0, np.random.default_rng(seed_crn))
        vals.append(res["V"])
    return float(vals[1] - vals[0])


def valor_de_investigar(c, negocio, H, acciones, permitidas, rng, usadas=(), dias_registro=36, por_rival=40,
                        limites=None, puestas=None, estado_inicial=None, puesto="nada", incluir_etapas=True,
                        s_ext_etapa=S_EXT_ETAPA, s_ext_obs=S_EXT_OBS, s_int_obs=S_INT_OBS):
    """Valoración acoplada de observaciones (VOI en 2 pasos con triaje) y etapas reversibles frente a cerrar hoy."""
    dias_obs, avances = (limites["dias"], limites["avances"]) if limites else (10 ** 6, 10 ** 6)
    puntos = limites.get("puntos") if limites else None
    M, Q = len(c), len(c.pesos_q)
    K = M * Q
    actual = acciones.index(puesto) if puesto in acciones else 0
    l_max = limite_perdida(negocio)
    eps = epsilon_cierre(negocio)
    c_des_act = float(deshacer(acciones[actual], negocio))

    W = c.pesos()
    W_flat = W.reshape(-1)
    lw_flat = log_peso_actual(c).reshape(-1)
    J_H = vale(c, acciones, H, puestas, estado_inicial=estado_inicial)
    dJ_H_flat, neg_dJ_H_flat = _dJ_y_neg(J_H, actual, c_des_act)
    J_H_act_flat = J_H[..., actual].reshape(-1)
    a_cerrar, G_cerrar, D_cerrar = delta(J_H, W, permitidas, l_max, eps, actual=actual, costo_deshacer=c_des_act)
    V_cerrar = float(G_cerrar[a_cerrar])
    puede_contar = limites is None or "contar" in limites["fuentes"]
    puede_probar = limites is None or "probar" in limites["fuentes"]

    filas = []
    cache_cont = {}
    semilla_base = int(rng.integers(2 ** 31))

    # 1. Etapas reversibles E(B_t): continuas (R=12, n_c in {0, 3, 6}) y prueba alternada (6+6)
    if incluir_etapas and avances >= 1 and dias_obs >= DIAS_ETAPA and H > DIAS_ETAPA:
        idx_e = _sortea_estados_crn(W_flat, s_ext_etapa, np.random.default_rng(semilla_base + 1))
        m_e = idx_e // Q
        Pi_cerrar_e = dJ_H_flat[idx_e, a_cerrar]
        etapas_now = _construye_etapas_menu(
            c, negocio, acciones, permitidas, H, dias_registro, puestas, estado_inicial, actual,
            puede_contar=puede_contar, puede_probar=puede_probar, conteos=CONTEOS_ETAPA,
            incluir_alt=True, cache_cont=cache_cont, H_max=H,
        )
        for et in etapas_now:
            if et["fuente"] in usadas:
                continue
            res = _evalua_etapa_crn(et, lw_flat, J_H_act_flat, Pi_cerrar_e, idx_e, m_e, M, Q,
                                    permitidas, l_max, eps, V_cerrar, np.random.default_rng(semilla_base + 101))
            filas.append({
                "fuente": et["fuente"], "tipo": et["tipo"], "accion": et["accion"],
                "alternar": et["alternar"], "contar": et["contar"],
                "costo": round(et["costo_visible"]), "dias": et["dias"],
                "V": round(res["V"]), "V_cerrar": round(V_cerrar), "D_camp": round(res["D_camp"]),
                "admisible": bool(res["admisible"]),
                "vale": round(res["vale"]),
                "cambia_la_decision": round(float((res["a2"] != a_cerrar).mean()), 2),
                "si_sale": _si_sale(c, negocio, et["fuente"], et["accion"], res["a2"], m_e, acciones),
            })

    # 2. Observaciones O(B_t): VOI en 2 pasos con triaje a cerrar vs mejor etapa admisible en E(B_t - b_o)
    fuentes_dict = negocio.get("fuentes", FUENTES)
    obs_cols = _fuentes(c, negocio, [])
    idx_o = _sortea_estados_crn(W_flat, s_ext_obs, np.random.default_rng(semilla_base + 2))
    m_o = idx_o // Q
    Pi_cerrar_o = dJ_H_flat[idx_o, a_cerrar]
    cache_H1 = {}

    for nombre, (cols, costo, demora, _) in obs_cols.items():
        if _observacion_bloqueada(nombre, usadas, fuentes_dict) or demora >= H or demora > dias_obs or avances < 1:
            continue
        if limites and nombre not in limites["fuentes"]:
            continue
        rng_o = np.random.default_rng(semilla_base + 202)
        H1 = H - demora
        # Simular Y_o para los S_ext estados externos
        ll_op = np.zeros((s_ext_obs, M), float)
        for mu_m, sig_m in cols:
            y = mu_m[m_o] + sig_m[m_o] * rng_o.standard_t(NU_VEROSIM, size=s_ext_obs)
            ll_op += _log_t_batch(y[:, None], mu_m[None, :], sig_m[None, :])
        lw_post = lw_flat[None, :] + np.repeat(ll_op, Q, axis=1)
        W_post = _normaliza_batch(lw_post)

        # Opción 0 en t + d_o: cerrar con delta(W_{t+d_o}, H1)
        if H1 not in cache_H1:
            J_H1 = vale(c, acciones, H1, puestas, estado_inicial=estado_inicial)
            dJ_H1, neg_dJ_H1 = _dJ_y_neg(J_H1, actual, c_des_act)
            cache_H1[H1] = (J_H1, dJ_H1, neg_dJ_H1, J_H1[..., actual].reshape(-1))
        J_H1, dJ_H1, neg_dJ_H1, J_H1_act_flat = cache_H1[H1]
        a1_close, G1_close, _ = _delta_batch(dJ_H1, neg_dJ_H1, W_post, permitidas, l_max, eps, actual=actual)
        V1_close_pred = G1_close[np.arange(s_ext_obs), a1_close]
        J_d0_act = np.zeros(K, float) if (actual == 0 and estado_inicial is None) else total(c, [acciones[actual]], demora, puestas, estado_inicial=estado_inicial)[..., 0].reshape(-1)
        Pi_real = (J_d0_act[idx_o] - costo + J_H1.reshape(K, len(acciones))[idx_o, a1_close]
                   - np.where(a1_close != actual, c_des_act, 0.0) - J_H_act_flat[idx_o])
        elige_vis = a1_close.copy()

        # Triaje de 2do paso: ¿en t + d_o conviene lanzar alguna etapa continua e in E(B_t - b_o)?
        dias_rem = dias_obs - demora
        av_rem = avances - 1
        pts_o = fuentes_dict[nombre].get("puntos", 0)
        pts_rem = None if puntos is None else (puntos - pts_o)
        puede_cont_1 = (limites is None) or ("contar" in limites["fuentes"] and (pts_rem is None or pts_rem >= 3))
        if incluir_etapas and av_rem >= 1 and dias_rem >= DIAS_ETAPA and H1 > DIAS_ETAPA:
            nc_triage = (6,) if puede_cont_1 else (0,)
            etapas_1 = _construye_etapas_menu(
                c, negocio, acciones, permitidas, H1, dias_registro, puestas, estado_inicial, actual,
                puede_contar=puede_cont_1, puede_probar=False, conteos=nc_triage,
                incluir_alt=False, cache_cont=cache_cont, H_max=H,
            )
            if etapas_1:
                pos_upside = np.maximum(0.0, dJ_H1)
                max_up_s = W_post @ pos_upside
                for s in range(s_ext_obs):
                    mejor_V = float(V1_close_pred[s])
                    mejor_et = None
                    # Evaluar primero la acción con mayor potencial bajo W_post[s]
                    cands_s = [et for et in etapas_1 if float(max_up_s[s, acciones.index(et["accion"])]) - et["c_obs"] > mejor_V + eps]
                    cands_s.sort(key=lambda et: -float(max_up_s[s, acciones.index(et["accion"])]))
                    for et in cands_s[:2]:
                        V_et, ok_et = _evalua_etapa_en_creencia(
                            et, lw_post[s], W_post[s], J_H1_act_flat, M, Q, permitidas, l_max, eps,
                            np.random.default_rng(semilla_base + 3000 + s), S_int=s_int_obs,
                        )
                        if ok_et and V_et > mejor_V:
                            mejor_V = V_et
                            mejor_et = et
                    if mejor_et is not None:
                        ll_real = _simula_ll_etapa(mejor_et["ch_mq"], mejor_et["ch_op"],
                                                   idx_o[s:s + 1], m_o[s:s + 1], M, Q,
                                                   np.random.default_rng(semilla_base + 9000 + s))
                        W_post2 = _normaliza_batch(lw_post[s:s + 1] + ll_real)
                        a2_real, _, _ = _delta_batch(mejor_et["dJ_rem"], mejor_et["neg_dJ_rem"], W_post2,
                                                     permitidas, l_max, eps, actual=mejor_et["a_puesto_idx"])
                        a2_i = int(a2_real[0])
                        des_p = mejor_et["c_des_post"] if a2_i != mejor_et["a_puesto_idx"] else 0.0
                        Pi_real[s] = (J_d0_act[idx_o[s]] - costo
                                      + mejor_et["J_R_flat"][idx_o[s]] - mejor_et["c_obs"] - mejor_et["c_des_init"]
                                      + mejor_et["J_rem_flat"][idx_o[s], a2_i] - des_p - J_H_act_flat[idx_o[s]])
                        elige_vis[s] = a2_i

        vale_crn = float(np.mean(Pi_real - Pi_cerrar_o))
        filas.append({
            "fuente": nombre, "tipo": "observar", "costo": round(costo), "dias": demora,
            "V": round(V_cerrar + vale_crn), "V_cerrar": round(V_cerrar), "admisible": True,
            "vale": round(vale_crn),
            "cambia_la_decision": round(float((elige_vis != a_cerrar).mean()), 2),
            "si_sale": _si_sale(c, negocio, nombre, None, elige_vis, m_o, acciones),
        })

    return sorted(filas, key=lambda f: -f["vale"])


def que_sigue(filas):
    """Regla de avance / parada (§2.2.3): elige f* in O U E admisible de mayor V(f) - V_cerrar > 0.

    Mantiene compatibilidad con pruebas unitarias legadas que pasan filas sin la clave `tipo`.
    """
    pagan = [f for f in filas if f["vale"] > 0 and f.get("admisible", True)]
    if not pagan:
        return None
    if any("tipo" in f for f in pagan):
        return max(pagan, key=lambda f: f["vale"])
    return next((f for f in pagan if not f["fuente"].startswith("probar:")), pagan[0])


def _si_sale(c, negocio, nombre, prueba, elige, ve, acciones):
    """Qué resultados típicos llevarían a cada acción."""
    b = c.base
    cada = {"contar_fila": (("grupos formados", b["formados"]), ("pedidos pendientes", b["pendientes_a_la_vista"])),
            "contar_salidas": (("se van de la fila por pico", b["abandonan"]), ("miran y no entran por pico", b["no_entran"])),
            "cronometrar": (("minutos por cobro", c.p["cobro"]), ("minutos por pedido", c.p["preparacion"]))}
    if not prueba:
        que = tuple(x for base in negocio.get("fuentes", FUENTES)[nombre]["da"] for x in cada[base])
    else:
        e = c.efecto(prueba, True)
        que = tuple((t, e[k] - b[k]) for t, k in (("tickets de más en el pico", "pagan"), ("cambio en pedidos pendientes", "pendientes_a_la_vista")))
    out = {}
    for a in np.unique(elige):
        i = ve[elige == a]
        if len(i) >= 0.05 * len(ve):
            out[acciones[a]] = {k: [round(float(q), 1) for q in np.percentile(v[i], [25, 75])] for k, v in que}
    return out
