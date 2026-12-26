"""Qué conviene con los modelos que siguen en pie, y si vale la pena seguir investigando.

Todo se cuenta en pesos sobre un mismo plazo (`dias_en_juego`): lo que da la acción, los clientes que vuelven o dejan de volver por
la espera (`clientes.py`), el sueldo, las semanas de aprendizaje de alguien nuevo, lo que cuesta observar o probar y lo que se deja
de ganar mientras se investiga. Un cambio se aplica por etapas: hay un día para revisarlo y quitarlo si no resulta.

El arrepentimiento es lo que se dejaría de ganar en ese plazo frente a haber sabido la verdad desde el primer día. Se promedia
dentro de cada rival y se toma el rival peor: ninguno se ignora por ser poco frecuente. No son probabilidades.
"""
import numpy as np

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
Z = 2.5                     # cuatro medidas a la vez: con 2.5 desviaciones, la verdad queda dentro cerca del 95 % de las veces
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


def total(c, acciones, dias, puestas=None):
    """Pesos en los próximos `dias` por acción, dejándola puesta: (modelos, acciones). Cuenta a los clientes que vuelven o dejan de volver.

    `puestas`: {acción: días que ya lleva}. Lo que ya estaba puesto sigue donde iba; lo demás empieza con los clientes de hoy.
    """
    out = []
    for a in acciones:
        ya = (puestas or {}).get(a, 0)
        x = clientes.acumulado(c, a, max(plazo(c.negocio), ya + dias), cuesta(a, c.negocio))
        out.append(x[:, ya + dias] - x[:, ya])
    return np.column_stack(out)


def ruido_diario(c, dias):
    """Desviación del promedio de tickets del día en `dias` días, frente a los registros de antes."""
    y, n = c.base["tickets_dia"], c.negocio
    return np.hypot(n.get("ruido_tickets", RUIDO) * np.sqrt(y / dias + y / n.get("dias_de_registro", 36)), n.get("cambio_de_demanda", 0) * y)


def _sigue(x, corte, ruido):
    """Probabilidad de que lo observado pase el corte (normal, aproximada con la logística)."""
    return 1 / (1 + np.exp(np.clip(-1.702 * (x - corte) / ruido, -50, 50)))


def por_etapas(c, accion, dias, puestas=None):
    """Pesos de aplicar, revisar un día y quitar el cambio si los tickets no crecieron lo suficiente. Devuelve (modelos,) y el plan.

    El día y el corte son los que menos dejan perder en el rival peor. Sin días para revisar, es dejarlo puesto.
    """
    J, costo, ya = total(c, [accion], dias, puestas)[:, 0], cuesta(accion, c.negocio), (puestas or {}).get(accion, 0)
    if accion == "nada" or dias < 2 * VENTANA:
        return J, None
    pesos = clientes.acumulado(c, accion, max(plazo(c.negocio), ya + dias), costo)
    mas, ruido, g = clientes.de_mas(c, accion, max(plazo(c.negocio), ya + dias), costo), ruido_diario(c, VENTANA), grupos(c.rival(), c.vivos)
    paga, mejor_, plan = costo / np.mean(c.negocio["margen_ticket"]), None, None
    for R in range(VENTANA, dias - 11, 12):
        lleva, visto = pesos[:, ya + R] - pesos[:, ya], mas[:, ya + R - VENTANA:ya + R].mean(1)
        for u in UMBRALES if paga else (0.0,):
            p = _sigue(visto, u * paga, ruido)
            V = p * J + (1 - p) * (lleva - deshacer(accion, c.negocio))
            pierde = max((np.maximum(J, 0) - V)[m].mean() for m in g) if g else 0
            if mejor_ is None or pierde < mejor_:
                mejor_, plan = pierde, (V, {"dia": R, "tickets_de_mas_por_dia": round(float(u * paga), 1)})
    return plan


def vale(c, acciones, dias, puestas=None):
    """Pesos de cada acción en todo el plazo, sin descontar un corte futuro no validado: (modelos, acciones)."""
    return total(c, acciones, dias, puestas)


def grupos(r, vivos):
    """Candidatos en pie de cada rival que sigue en pie."""
    return [m for m in ((vivos & (r == k)) for k in RIVALES) if m.sum() > MINIMO_POR_RIVAL * vivos.sum()]


def vetadas(c, acciones, tope):
    """Acciones que empeoran la espera completa más de lo que el dueño acepta en la mitad o más de algún rival."""
    g = grupos(c.rival(), c.vivos)
    return {a for a in acciones if any((c.efecto(a)["espera"] - c.base["espera"] > tope)[m].mean() >= 0.5 for m in g)}


def mejor(J, g, permitidas, tolera, actual=0):
    """Acción con menor arrepentimiento en el peor rival. J: (candidatos, acciones); la primera es no hacer nada.

    Si seguir como se opera ahora cuesta menos de lo que se tolera, gana: cambiar algo tiene que justificarse.
    Devuelve (índice, arrepentimiento por acción).
    """
    falta = np.where(permitidas, J, -np.inf).max(1, keepdims=True) - J
    peor = np.where(permitidas, np.max([falta[m].mean(0) for m in g], 0), np.inf)
    return (actual if peor[actual] <= tolera else int(peor.argmin())), peor


def diferencia(c, accion, n_con, n_sin, contados=None, registros=False):
    """Lo que mostraría la acción en cada candidato y su desviación típica: {medida: (diferencia, desviación)}.

    Es la única definición de ruido: con ella se planea la prueba, se fija la proyección y se compara el resultado.
    `contados`: días con y sin el cambio en que alguien contó, si no son los mismos que los de los tickets.
    `registros`: se compara con días de antes, no con días alternos, y la demanda pudo cambiar mientras tanto.
    """
    b, e, out = c.base, c.efecto(accion, True), {}
    dias, ruido, cubre = (n_con, n_sin), c.negocio.get("ruido_tickets", RUIDO), c.negocio.get("cobertura_salidas", 1)
    for k, campo in CAMPO.items():
        x, y = b[campo], e[campo]
        n_con, n_sin = dias if k == "tickets_pico" else contados or dias
        if k == "se_van":
            x, y = x * cubre, y * cubre
        if k == "tickets_pico" and registros:
            y = x + clientes.de_mas_en_pico(c, accion, n_con).mean(1)       # días seguidos: ya puede haber vuelto alguien
        d = y - x
        if k == "tickets_pico":
            s = np.hypot(ruido * np.sqrt(x / n_sin + y / n_con), c.negocio.get("cambio_de_demanda", 0) * x if registros else 0)
        elif k == "se_van":
            s = np.sqrt((x + 0.15) / n_sin + (y + 0.15) / n_con) + ERROR_MODELO * np.abs(d)
        else:
            s = np.sqrt((ERROR_FILA * x) ** 2 / n_sin + (ERROR_FILA * y) ** 2 / n_con + 0.01) + ERROR_MODELO * np.abs(d)
        out[k] = d, s
    return out


def _fuentes(c, negocio, a_probar):
    """Lo que mostraría cada fuente en cada candidato: columnas (valor, desviación), costo en pesos y días de demora."""
    fuentes = negocio.get("fuentes", FUENTES)
    b, L, dia, out = c.base, lambda x: np.log(x + 0.5), negocio["costo_observar_dia"], {}
    ve = np.mean(SE_VE_IRSE)
    error = {"cobro": 0.1, "preparacion": 0.1, **{k: float(np.hypot(0.087, v)) for k, v in negocio.get("error_cronometro", {}).items()}}
    for nombre, q in fuentes.items():
        n = q["dias"]
        fila = np.full(len(c), np.hypot(ERROR_FILA / np.sqrt(n), ERROR_MODELO))
        van, mir = ve * b["abandonan"] * n * negocio.get("cobertura_salidas", 1), ve * b["no_entran"] * n
        cols = {
            "contar_fila": [(L(b["formados"]), fila), (L(b["pendientes_a_la_vista"]), fila)],
            "contar_salidas": [(np.sqrt(v + 0.4), 0.5 + np.sqrt(v) * 0.5 * (ERROR_MODELO + 0.3)) for v in ((van,) if negocio.get("no_mide_desistir") else (van, mir))],
            "cronometrar": [(np.log(c.p[k]), np.full(len(c), error[k])) for k in ("cobro", "preparacion")],
        }
        out[nombre] = [col for base in q["da"] for col in cols[base]], n * q["observadores"] * dia, n, None
    for a in a_probar:
        out["probar:" + a] = ([d for d in diferencia(c, a, DIAS_PRUEBA, DIAS_PRUEBA).values()], 2 * DIAS_PRUEBA * dia, 2 * DIAS_PRUEBA, a)
    return out


RAZON_PREVIA = 3.0          # sensibilidad a los pesos previos entre rivales: cualquiera puede pesar hasta 3x más a priori
PESO_MINIMO_RIVAL = 0.01    # un rival cae si su plausibilidad posterior (con pesos previos iguales) baja de 1 %


def _log_prior(g, n):
    """Peso previo igual por rival activo (sin probabilidades subjetivas entre rivales), uniforme dentro de cada rival."""
    out = np.full(n, -np.inf)
    for m in g:
        out[m] = -np.log(len(g) * m.sum())
    return out


def log_peso_actual(c, g):
    """Log-pesos actuales de cada candidato vivo (acumulados si ya hubo evidencia experimental, o previo igual por rival)."""
    if getattr(c, "log_peso", None) is not None:
        return np.where(c.vivos, c.log_peso, -np.inf)
    return _log_prior(g, len(c))


def _log_verosimilitud(cols, y_obs):
    """Log-verosimilitud gaussiana exacta de observar `y_obs` bajo cada candidato."""
    ll = np.zeros(len(cols[0][0]))
    for (d, s), yk in zip(cols, y_obs):
        s_segura = np.maximum(s, 1e-6)
        ll += -0.5 * ((yk - d) / s_segura) ** 2 - np.log(s_segura)
    return ll


def pesos_rivales(g, log_w):
    """Devuelve `(log_W, pi_unif, bf)` por grupo en `g`, usando los pesos posteriores `log_w`."""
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


def riesgo_posterior(J, g, log_w, permitidas, tolera, actual=0, K=RAZON_PREVIA):
    """Acción con menor arrepentimiento posterior robusto sobre el conjunto credal Pi_K (razón previa entre rivales <= K).

    Con `K = 1` coincide con el arrepentimiento esperado bayesiano bajo pesos previos iguales por rival.
    Con `K > 1` acota el peor arrepentimiento si cualquier subconjunto de rivales pesara hasta `K` veces más a priori.
    Con `K = inf` coincide con minimax puro entre los rivales con masa finita.
    Devuelve `(índice, arrepentimiento_por_acción)`.
    """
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
    """Acción permitida con menor arrepentimiento esperado (equivale a mayor pago esperado) bajo `log_w`."""
    ok = np.isfinite(log_w)
    if not ok.any():
        return 0
    lw = log_w[ok] - log_w[ok].max()
    w = np.exp(lw)
    w /= w.sum()
    return int(np.where(permitidas, w @ J[ok], -np.inf).argmax())


def _sortea_en_rival(m, log_w, por_rival, rng):
    """Sortea candidatos del rival `m` según sus pesos posteriores `log_w` (uniforme si todos pesan igual)."""
    idx = np.flatnonzero(m)
    lm = log_w[idx]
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


class _Camino:
    """Lo que daría aplicar una acción, seguirla con los tickets y corregir si no resulta, durante los días que queden.

    Actuar ya no es irrevocable: los tickets de los primeros días también enseñan, y no cuestan nada.
    `contados`: si además alguien cuenta el pico, días con el cambio y días que ya se contaron sin él.
    Usa actualización bayesiana por verosimilitud gaussiana exacta sobre un peso previo igual por rival activo, para que
    añadir evidencia nunca degrade de forma espuria la decisión simulada (valor bruto de la información no negativo).
    """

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
            self._hecho[a, dias] = total(self.c, [self.acciones[a]], dias)[:, 0]
        return self._hecho[a, dias]

    def _tablas(self, a, dias, seguir):
        if (a, dias, seguir) not in self._hecho:
            c, accion, s = self.c, self.acciones[a], min(DIAS_SEGUIMIENTO, dias, seguir)
            J = vale(c, self.acciones, dias - s, {accion: s})
            J[:, np.arange(len(self.acciones)) != a] -= deshacer(accion, c.negocio)
            primeros = total(c, [accion], s)[:, 0]
            dif = diferencia(c, accion, s, self.n_sin, self.contados, True)
            self._hecho[a, dias, seguir] = primeros, J, dias - s, [dif[k] for k in self.medidas]
        return self._hecho[a, dias, seguir]

    def pesos(self, i, a, log_w, dias, azar, seguir=DIAS_SEGUIMIENTO):
        """Si la verdad fuera el candidato i y se empezara por la acción a. `seguir`: días en que todavía se puede observar."""
        if a == 0:
            return 0.0
        if seguir <= 0:
            return self._solo(a, dias)[i]
        primeros, J, quedan, ve = self._tablas(a, dias, seguir)
        if not quedan:
            return primeros[i]
        azar = np.atleast_1d(azar)
        y_obs = [d[i] + e * s[i] for (d, s), e in zip(ve, azar)]
        post = log_w + _log_verosimilitud(ve, y_obs)
        return primeros[i] + J[i, self.elige(post, J, quedan, a)]


def valor_de_contar(c, H, accion, acciones, permitidas, rng, dias_registro, contados, seguir, por_rival=40):
    """Pesos que ahorra que alguien cuente el pico los primeros días después de aplicar un cambio, ya descontado su costo."""
    solo, con = (_Camino(c, acciones, permitidas, c.negocio["costo_turno"], dias_registro, q) for q in (None, contados))
    a, dif, ideal_m = acciones.index(accion), [], []
    g = grupos(solo.r, c.vivos)
    log_p0 = log_peso_actual(c, g)
    _, pi_unif, _ = pesos_rivales(g, log_p0)
    ideal = np.where(permitidas, vale(c, acciones, H), -np.inf).max(1)
    for m in g:
        i = _sortea_en_rival(m, log_p0, por_rival, rng)
        azar = rng.normal(size=(len(i), len(con.medidas)))
        dif.append([np.mean([k.pesos(j, a, log_p0, H, e, seguir) for j, e in zip(i, azar)]) for k in (solo, con)])
        ideal_m.append(float(ideal[i].mean()))
    falta = np.array(ideal_m)[:, None] - np.array(dif)
    ahorro_max = float(falta[:, 0].max() - falta[:, 1].max())
    ahorro_esp = float(pi_unif @ (falta[:, 0] - falta[:, 1]))
    return min(ahorro_max, ahorro_esp) - contados[0] * c.negocio["costo_observar_dia"]


def valor_de_investigar(c, negocio, H, acciones, permitidas, rng, usadas=(), dias_registro=36, por_rival=40, limites=None):
    """Actuar ya frente a investigar primero con cada fuente, en pesos de los H días que quedan.

    `vale` es el menor de dos ahorros, ya descontados la fuente, la demora y los días de prueba: en el rival peor y en el
    promedio ponderado por la plausibilidad actual de los rivales. Con el primero solo, se pagarían pruebas que casi siempre
    cuestan más de lo que evitan.
    `limites`: {"dias", "avances", "fuentes"} que quedan para observar o aplicar, si el negocio los pone.
    """
    dias_obs, avances = (limites["dias"], limites["avances"]) if limites else (10 ** 6, 10 ** 6)
    turno = negocio["costo_turno"]
    camino = _Camino(c, acciones, permitidas, turno, dias_registro)
    g, J = grupos(camino.r, c.vivos), vale(c, acciones, H)
    log_p0 = log_peso_actual(c, g)
    _, pi_unif, _ = pesos_rivales(g, log_p0)
    hoy, ideal = camino.elige_firme(log_p0, J, g, H), np.where(permitidas, J, -np.inf).max(1)
    puede_probar = limites is None or "probar" in limites["fuentes"]
    a_probar = [i for i in range(1, len(acciones)) if permitidas[i]] if puede_probar else []
    # las mismas verdades posibles, y el mismo azar al seguir, para todas las fuentes
    ve = [_sortea_en_rival(m, log_p0, por_rival, rng) for m in g]
    azar = [rng.normal(size=len(i)) for i in ve]
    ya = np.array([np.mean([ideal[i] - camino.pesos(i, hoy, log_p0, H, e, dias_obs if avances else 0) for i, e in zip(*q)]) for q in zip(ve, azar)])
    filas, semilla_obs = [], int(rng.integers(2 ** 31))
    for nombre, (cols, costo, demora, prueba) in _fuentes(c, negocio, [acciones[i] for i in a_probar]).items():
        if nombre in usadas or demora >= H or demora > dias_obs or not avances:
            continue
        if limites and (nombre not in limites["fuentes"] and not prueba or prueba and "probar" not in limites["fuentes"]):
            continue
        rng_obs = np.random.default_rng(semilla_obs)
        luego_dias = dias_obs - demora if avances > 1 else 0
        Jd = vale(c, acciones, H - demora)
        durante = DIAS_PRUEBA * c.valor(prueba, True) if prueba else np.zeros(len(c))
        luego, elige = [], []
        for q in zip(ve, azar):
            pierde = []
            for i, e in zip(*q):
                y_obs = [y[i] + rng_obs.normal(0, s[i]) for y, s in cols]
                log_w = log_p0 + _log_verosimilitud(cols, y_obs)
                a = camino.elige_firme(log_w, Jd, g, H - demora)
                elige.append(a)
                pierde.append(ideal[i] - (durante[i] - costo + camino.pesos(i, a, log_w, H - demora, e, luego_dias)))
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
