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


def plazo(negocio):
    return negocio.get("dias_en_juego", DIAS_EN_JUEGO)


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


def valor_de_contar(c, H, accion, acciones, permitidas, rng, dias_registro, contados, seguir, por_rival=40):
    """Pesos que ahorra que alguien cuente el pico los primeros días después de aplicar un cambio, ya descontado su costo."""
    solo, con = (_Camino(c, acciones, permitidas, c.negocio["costo_turno"], dias_registro, q) for q in (None, contados))
    a, dif, ideal_m = acciones.index(accion), [], []
    w_op = c.pesos_op()
    g = grupos(solo.r, c.vivos, w_op)
    log_p0 = log_peso_actual(c, g)
    _, pi_unif, _ = pesos_rivales(g, log_p0)
    J_H = vale(c, acciones, H)
    ideal = np.where(permitidas, J_H, -np.inf).max(-1)
    Q = len(c.pesos_q)
    for m in g:
        i = _sortea_en_rival(m, log_p0, por_rival, rng)
        qs = rng.choice(Q, size=len(i), p=c.pesos_q)
        azar = rng.normal(size=(len(i), len(con.medidas)))
        dif.append([np.mean([k.pesos(j, a, log_p0, H, e, seguir, q_idx=q) for j, q, e in zip(i, qs, azar)]) for k in (solo, con)])
        ideal_m.append(float(np.mean([ideal[j, q] for j, q in zip(i, qs)])))
    falta = np.array(ideal_m)[:, None] - np.array(dif)
    ahorro_max = float(falta[:, 0].max() - falta[:, 1].max())
    ahorro_esp = float(pi_unif @ (falta[:, 0] - falta[:, 1]))
    return min(ahorro_max, ahorro_esp) - contados[0] * c.negocio["costo_observar_dia"]


def valor_de_investigar(c, negocio, H, acciones, permitidas, rng, usadas=(), dias_registro=36, por_rival=40, limites=None):
    """Actuar ya frente a investigar primero con cada fuente, en pesos de los H días que quedan."""
    dias_obs, avances = (limites["dias"], limites["avances"]) if limites else (10 ** 6, 10 ** 6)
    turno = negocio["costo_turno"]
    camino = _Camino(c, acciones, permitidas, turno, dias_registro)
    w_op = c.pesos_op()
    g, J = grupos(camino.r, c.vivos, w_op), vale(c, acciones, H)
    log_p0 = log_peso_actual(c, g)
    _, pi_unif, _ = pesos_rivales(g, log_p0)
    hoy, ideal = camino.elige_firme(log_p0, J, g, H), np.where(permitidas, J, -np.inf).max(-1)
    puede_probar = limites is None or "probar" in limites["fuentes"]
    a_probar = [i for i in range(1, len(acciones)) if permitidas[i]] if puede_probar else []
    Q = len(c.pesos_q)
    ve = [_sortea_en_rival(m, log_p0, por_rival, rng) for m in g]
    ve_q = [rng.choice(Q, size=len(i), p=c.pesos_q) for i in ve]
    azar = [rng.normal(size=len(i)) for i in ve]
    ya = np.array([np.mean([ideal[i, q] - camino.pesos(i, hoy, log_p0, H, e, dias_obs if avances else 0, q_idx=q)
                            for i, q, e in zip(iv, qv, ev)]) for iv, qv, ev in zip(ve, ve_q, azar)])
    filas, semilla_obs = [], int(rng.integers(2 ** 31))
    lw0_op = _logsumexp_q(log_p0)
    for nombre, (cols, costo, demora, prueba) in _fuentes(c, negocio, [acciones[i] for i in a_probar]).items():
        if nombre in usadas or demora >= H or demora > dias_obs or not avances:
            continue
        if limites and (nombre not in limites["fuentes"] and not prueba or prueba and "probar" not in limites["fuentes"]):
            continue
        rng_obs = np.random.default_rng(semilla_obs)
        luego_dias = dias_obs - demora if avances > 1 else 0
        Jd = vale(c, acciones, H - demora)
        falta_op = _espera_q(np.where(permitidas, Jd, -np.inf).max(-1, keepdims=True) - Jd, log_p0)
        tol_d = ALCANZA * turno * (H - demora)
        durante = DIAS_PRUEBA * c.valor(prueba, True) if prueba else np.zeros(len(c))
        luego, elige = [], []
        for iv, qv, ev in zip(ve, ve_q, azar):
            pierde = []
            for i, q, e in zip(iv, qv, ev):
                y_obs = [y[i] + rng_obs.normal(0, s[i]) for y, s in cols]
                ll_op = _log_verosimilitud(cols, y_obs)
                lw_op = lw0_op + ll_op
                a_cand, peor_cand = riesgo_posterior(Jd, g, lw_op, permitidas, tol_d, 0, K=RAZON_PREVIA, falta_pre=falta_op)
                a = a_cand if a_cand == 0 or peor_cand[a_cand] <= tol_d else 0
                elige.append(a)
                log_w = log_p0 + (ll_op[:, None] if log_p0.ndim == 2 else ll_op)
                pierde.append(ideal[i, q] - (durante[i] - costo + camino.pesos(i, a, log_w, H - demora, e, luego_dias, q_idx=q)))
            luego.append(np.mean(pierde))
        luego = np.array(luego)
        elige = np.array(elige)
        ahorra_esp = float(pi_unif @ (ya - luego))
        filas.append({"fuente": nombre, "costo": round(costo + (DIAS_PRUEBA * cuesta(prueba, negocio) if prueba and prueba.startswith("contratar") else 0)),
                      "dias": demora, "podria_perder_si_actua_ya": round(float(max(ya))), "podria_perder_si_investiga": round(float(max(luego))),
                      "ahorra_en_promedio": round(ahorra_esp),
                      "vale": round(float(min(float(max(ya) - max(luego)), ahorra_esp))),
                      "cambia_la_decision": round(float((elige != hoy).mean()), 2),
                      "si_sale": _si_sale(c, negocio, nombre, prueba, elige, np.concatenate(ve), acciones)})
    return sorted(filas, key=lambda f: -f["vale"])


def que_sigue(filas):
    """La observación que más valga; si ninguna paga lo que cuesta, la prueba que lo haga. None: dejar de investigar.

    Observar va antes porque no toca la operación, tarda poco y lo que enseñe puede volver innecesaria la prueba.
    """
    pagan = [f for f in filas if f["vale"] > 0]
    return next((f for f in pagan if not f["fuente"].startswith("probar:")), pagan[0] if pagan else None)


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
