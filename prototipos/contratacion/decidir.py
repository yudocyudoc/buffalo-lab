"""Qué conviene con los modelos que siguen en pie, y si vale la pena seguir investigando.

Todo se cuenta en pesos sobre un mismo plazo (`dias_en_juego`): lo que da la acción, el sueldo, las semanas de aprendizaje de
alguien nuevo, lo que cuesta observar o probar y lo que se deja de ganar mientras se investiga.

El arrepentimiento es lo que se dejaría de ganar en ese plazo frente a haber sabido la verdad desde el primer día. Se promedia
dentro de cada rival y se toma el rival peor: ninguno se ignora por ser poco frecuente. No son probabilidades.
"""
import numpy as np

from .modelos import RIVALES

DIAS_EN_JUEGO = 78          # tres meses de seis días; el dueño puede fijar otro plazo
APRENDIZAJE = 18            # días hasta que alguien nuevo rinde como los demás; juicio
ALCANZA = 0.25              # cambiar algo tiene que dejar, en algún rival, más de esta parte del turno por día
MINIMO_POR_RIVAL = 0.01     # un rival sigue en pie si conserva al menos esta parte de los candidatos en pie
DIAS_PRUEBA = 6             # de cada tipo, con y sin
DIAS_SEGUIMIENTO = 24       # si se aplica sin prueba, cuántos días de tickets se comparan con lo proyectado
DEMORA = {"cronometrar": 1, "contar_fila": 3, "contar_salidas": 3}

ERROR_FILA, ERROR_MODELO = 0.35, 0.25      # entre días, al contar la fila; del modelo frente a eventos discretos
SE_VE_IRSE = (0.5, 1.0)     # de los que se van, cuántos alcanza a notar quien observa
Z = 2.5                     # cuatro medidas a la vez: con 2.5 desviaciones, la verdad queda dentro cerca del 95 % de las veces
MEDIDAS = ("tickets_pico", "se_van", "formados", "pendientes")
CAMPO = dict(zip(MEDIDAS, ("pagan", "abandonan", "formados", "pendientes")))


def plazo(negocio):
    return negocio.get("dias_en_juego", DIAS_EN_JUEGO)


def deshacer(accion, negocio):
    """Pesos de terminar una contratación ya hecha. Cambiar de puesto o de turno se deshace sin pagar."""
    return negocio.get("costo_deshacer", 0) if accion.startswith("contratar") else 0


def total(c, acciones, dias):
    """Pesos en el plazo por acción: (candidatos, acciones)."""
    novato = min(APRENDIZAJE, dias)
    return np.column_stack([c.valor(a) * (dias - novato) + c.valor(a, True) * novato if a.startswith("contratar") else c.valor(a) * dias
                            for a in acciones])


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


def diferencia(c, accion, n_con, n_sin):
    """Lo que mostraría la acción en cada candidato y su desviación típica: {medida: (diferencia, desviación)}.

    Es la única definición de ruido: con ella se planea la prueba, se fija la proyección y se compara el resultado.
    """
    b, e, out = c.base, c.efecto(accion, True), {}
    for k, campo in CAMPO.items():
        x, y = b[campo], e[campo]
        d = y - x
        if k == "tickets_pico":
            s = 1.25 * np.sqrt(x / n_sin + y / n_con)
        elif k == "se_van":
            s = np.sqrt((x + 0.15) / n_sin + (y + 0.15) / n_con) + ERROR_MODELO * np.abs(d)
        else:
            s = np.sqrt((ERROR_FILA * x) ** 2 / n_sin + (ERROR_FILA * y) ** 2 / n_con + 0.01) + ERROR_MODELO * np.abs(d)
        out[k] = d, s
    return out


def _fuentes(c, negocio, a_probar):
    """Lo que mostraría cada fuente en cada candidato: columnas (valor, desviación), costo en pesos y días de demora."""
    b, L, dia = c.base, lambda x: np.log(x + 0.5), negocio["costo_observar_dia"]
    n, fila = 3, np.full(len(c), np.hypot(ERROR_FILA / np.sqrt(3), ERROR_MODELO))
    ve = np.mean(SE_VE_IRSE)
    van, mir = ve * b["abandonan"] * n, ve * b["no_entran"] * n
    out = {
        "contar_fila": [(L(b["formados"]), fila), (L(b["pendientes"]), fila)],
        "contar_salidas": [(np.sqrt(v + 0.4), 0.5 + np.sqrt(v) * 0.5 * (ERROR_MODELO + 0.3)) for v in (van, mir)],
        "cronometrar": [(np.log(c.p[k]), np.full(len(c), 0.1)) for k in ("cobro", "preparacion")],
    }
    out = {k: (cols, DEMORA[k] * dia, DEMORA[k], None) for k, cols in out.items()}
    for a in a_probar:
        out["probar:" + a] = ([d for d in diferencia(c, a, DIAS_PRUEBA, DIAS_PRUEBA).values()], 2 * DIAS_PRUEBA * dia, 2 * DIAS_PRUEBA, a)
    return out


class _Camino:
    """Lo que daría aplicar una acción, seguirla con los tickets y corregir si no resulta, durante los días que queden.

    Actuar ya no es irrevocable: los tickets de los primeros días también enseñan, y no cuestan nada.
    """

    def __init__(self, c, acciones, permitidas, turno, dias_registro):
        self.c, self.acciones, self.permitidas, self.turno, self.n_sin = c, acciones, permitidas, turno, dias_registro
        self.r, self._hecho = c.rival(), {}

    def elige(self, ok, J, dias, actual=0):
        return mejor(J, grupos(self.r, ok), self.permitidas, ALCANZA * self.turno * dias, actual)[0]

    def _tablas(self, a, dias):
        if (a, dias) not in self._hecho:
            c, accion, s = self.c, self.acciones[a], min(DIAS_SEGUIMIENTO, dias)
            J = total(c, self.acciones, dias - s)
            novato = min(APRENDIZAJE, s) if accion.startswith("contratar") else 0
            if novato == APRENDIZAJE:
                J[:, a] = c.valor(accion) * (dias - s)                       # ya aprendió
            J[:, np.arange(len(self.acciones)) != a] -= deshacer(accion, c.negocio)
            primeros = c.valor(accion, True) * novato + c.valor(accion) * (s - novato)
            self._hecho[a, dias] = primeros, J, dias - s, diferencia(c, accion, s, self.n_sin)["tickets_pico"]
        return self._hecho[a, dias]

    def pesos(self, i, a, ok, dias, azar):
        """Si la verdad fuera el candidato i y se empezara por la acción a."""
        if a == 0:
            return 0.0
        primeros, J, quedan, (d, s) = self._tablas(a, dias)
        ok = ok & (np.abs(d - (d[i] + azar * s[i])) <= Z * s)
        despues = self.elige(ok, J, quedan, a) if quedan and ok.any() else a
        return primeros[i] + J[i, despues]


def valor_de_investigar(c, negocio, H, acciones, permitidas, rng, usadas=(), dias_registro=36, por_rival=40):
    """Actuar ya frente a investigar primero con cada fuente, en pesos de los H días que quedan.

    `vale` es el menor de dos ahorros, ya descontados la fuente, la demora y los días de prueba: en el rival peor y en el
    promedio de los rivales. Con el primero solo, se pagarían pruebas que casi siempre cuestan más de lo que evitan.
    """
    turno = negocio["costo_turno"]
    camino = _Camino(c, acciones, permitidas, turno, dias_registro)
    g, J = grupos(camino.r, c.vivos), total(c, acciones, H)
    hoy, ideal = camino.elige(c.vivos, J, H), np.where(permitidas, J, -np.inf).max(1)
    a_probar = {hoy} | {int(np.where(permitidas, J[m].mean(0), -np.inf).argmax()) for m in g}
    # las mismas verdades posibles, y el mismo azar al seguir, para todas las fuentes
    ve = [rng.choice(np.flatnonzero(m), min(por_rival, m.sum()), replace=False) for m in g]
    azar = [rng.normal(size=len(i)) for i in ve]
    ya = [np.mean([ideal[i] - camino.pesos(i, hoy, c.vivos, H, e) for i, e in zip(*q)]) for q in zip(ve, azar)]
    filas = []
    for nombre, (cols, costo, demora, prueba) in _fuentes(c, negocio, [acciones[i] for i in sorted(a_probar) if i]).items():
        if nombre in usadas or demora >= H:
            continue
        Jd = total(c, acciones, H - demora)
        durante = DIAS_PRUEBA * c.valor(prueba, True) if prueba else np.zeros(len(c))
        luego, elige = [], []
        for q in zip(ve, azar):
            pierde = []
            for i, e in zip(*q):
                ok = c.vivos.copy()
                for y, s in cols:
                    ok &= np.abs(y - (y[i] + rng.normal(0, s[i]))) <= Z * s
                a = camino.elige(ok, Jd, H - demora) if ok.any() else hoy
                elige.append(a)
                pierde.append(ideal[i] - (durante[i] - costo + camino.pesos(i, a, ok if ok.any() else c.vivos, H - demora, e)))
            luego.append(np.mean(pierde))
        elige = np.array(elige)
        filas.append({"fuente": nombre, "costo": round(costo + (DIAS_PRUEBA * turno if prueba and prueba.startswith("contratar") else 0)),
                      "dias": demora, "podria_perder_si_actua_ya": round(float(max(ya))), "podria_perder_si_investiga": round(float(max(luego))),
                      "ahorra_en_promedio": round(float(np.mean(ya) - np.mean(luego))),
                      "vale": round(float(min(max(ya) - max(luego), np.mean(ya) - np.mean(luego)))),
                      "cambia_la_decision": round(float((elige != hoy).mean()), 2),
                      "si_sale": _si_sale(c, nombre, prueba, elige, np.concatenate(ve), acciones)})
    return sorted(filas, key=lambda f: -f["vale"])


def que_sigue(filas):
    """La observación que más valga; si ninguna paga lo que cuesta, la prueba que lo haga. None: dejar de investigar.

    Observar va antes porque no toca la operación, tarda poco y lo que enseñe puede volver innecesaria la prueba.
    """
    pagan = [f for f in filas if f["vale"] > 0]
    return next((f for f in pagan if not f["fuente"].startswith("probar:")), pagan[0] if pagan else None)


def _si_sale(c, nombre, prueba, elige, ve, acciones):
    """Qué resultados típicos llevarían a cada acción."""
    b = c.base
    que = {"contar_fila": (("grupos formados", b["formados"]), ("pedidos pendientes", b["pendientes"])),
           "contar_salidas": (("se van de la fila por pico", b["abandonan"]), ("miran y no entran por pico", b["no_entran"])),
           "cronometrar": (("minutos por cobro", c.p["cobro"]), ("minutos por pedido", c.p["preparacion"]))}.get(nombre)
    if prueba:
        e = c.efecto(prueba, True)
        que = tuple((t, e[k] - b[k]) for t, k in (("tickets de más en el pico", "pagan"), ("cambio en pedidos pendientes", "pendientes")))
    out = {}
    for a in np.unique(elige):
        i = ve[elige == a]
        if len(i) >= 0.05 * len(ve):
            out[acciones[a]] = {k: [round(float(q), 1) for q in np.percentile(v[i], [25, 75])] for k, v in que}
    return out
