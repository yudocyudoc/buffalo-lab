"""Qué conviene con los modelos que siguen en pie, y qué dato podría cambiarlo.

El arrepentimiento de una acción es lo que se dejaría de ganar por día si la verdad fuera un candidato y lo mejor en él
fuera otra cosa. Se promedia dentro de cada rival y se toma el rival peor: ninguno se ignora por ser poco frecuente.
"""
import numpy as np

from .modelos import RIVALES, cuesta

DIAS_EN_JUEGO = 78          # tres meses de seis días: lo que dura equivocarse antes de revisar
ALCANZA = 0.25              # se decide si lo que se puede perder por día baja de esta parte del costo del turno
MINIMO_POR_RIVAL = 0.01     # un rival sigue en pie si conserva al menos esta parte de los candidatos en pie

# error de cada observación, para planear (cuando llega el dato se usa el suyo) más el del modelo frente a eventos discretos
ERROR_FILA, ERROR_MODELO = 0.35, 0.25
SE_VE_IRSE = (0.5, 1.0)     # de los que miran y no entran, cuántos alcanza a notar quien observa


def matriz(c, acciones):
    return np.column_stack([c.valor(a) for a in acciones])


def vetadas(c, acciones, tope):
    """Acciones que empeoran la espera completa más de lo que el dueño acepta en la mitad o más de algún rival."""
    r, out = c.rival(), set()
    for a in acciones:
        peor = c.efecto[a]["espera"] - c.base["espera"] > tope
        if any((peor[m]).mean() >= 0.5 for m in _grupos(r, c.vivos)):
            out.add(a)
    return out


def _grupos(r, vivos):
    total = vivos.sum()
    return [m for m in ((vivos & (r == k)) for k in RIVALES) if m.sum() > max(MINIMO_POR_RIVAL * total, 0)]


def mejor(V, r, vivos, permitidas, tolera):
    """Acción con menor arrepentimiento en el peor rival. V: (candidatos, acciones); la primera es no hacer nada.

    Si no hacer nada cuesta menos de lo que se tolera, gana: cambiar algo tiene que justificarse. Devuelve (índice, arrepentimiento).
    """
    falta = np.where(permitidas, V, -np.inf).max(1, keepdims=True) - V
    g = _grupos(r, vivos)
    if not g:
        return 0, np.inf
    peor = np.max([falta[m].mean(0) for m in g], 0)
    peor = np.where(permitidas, peor, np.inf)
    i = 0 if peor[0] <= tolera else int(peor.argmin())
    return i, float(peor[i])


def _fuentes(c, negocio, dias_prueba=6):
    """Lo que mostraría cada fuente en cada candidato: columnas (valor, tolerancia para comparar)."""
    b, L = c.base, lambda x: np.log(x + 0.5)
    n = 3
    ruido_fila = np.sqrt(ERROR_FILA ** 2 / n + ERROR_MODELO ** 2)
    out = {
        "contar_fila": ([(L(b["formados"]), ruido_fila), (L(b["pendientes"]), ruido_fila)], n * negocio["costo_observar_dia"]),
        "contar_salidas": ([(2 * np.sqrt(b["abandonan"] * n + 0.4), 1.0 + 2 * np.sqrt(b["abandonan"] * n) * ERROR_MODELO / 2),
                            (2 * np.sqrt(0.75 * b["no_entran"] * n + 0.4), 1.0 + 2 * np.sqrt(b["no_entran"] * n) * ERROR_MODELO)],
                           n * negocio["costo_observar_dia"]),
        "cronometrar": ([(np.log(c.p["cobro"]), 0.1), (np.log(c.p["preparacion"]), 0.1)], negocio["costo_observar_dia"]),
    }
    for puesto in ("caja", "barra"):
        e = c.efecto[f"contratar_{puesto}/primeras_semanas"]
        ruido_t = np.sqrt(2 * b["pagan"] / dias_prueba) * 1.2
        out["probar_" + puesto] = ([(e["pagan"] - b["pagan"], ruido_t),
                                    (2 * np.sqrt(e["abandonan"] * dias_prueba + 0.4) - 2 * np.sqrt(b["abandonan"] * dias_prueba + 0.4), 1.5),
                                    (L(e["formados"]) - L(b["formados"]), 0.3), (L(e["pendientes"]) - L(b["pendientes"]), 0.3)],
                                   dias_prueba * (negocio["costo_turno"] + negocio["costo_observar_dia"]))
    return out


def valor_de_los_datos(c, negocio, acciones, permitidas, rng, usadas=(), por_rival=40):
    """Para cada fuente: cuánto quedaría por perder después de verla y con qué resultados cambiaría la decisión."""
    V, r = matriz(c, acciones), c.rival()
    tolera = ALCANZA * negocio["costo_turno"]
    hoy, ahora = mejor(V, r, c.vivos, permitidas, tolera)
    maximo = np.where(permitidas, V, -np.inf).max(1)
    filas = []
    for nombre, (cols, costo) in _fuentes(c, negocio).items():
        if nombre in usadas:
            continue
        queda, elige, ve, propias = [], [], [], []
        for m in _grupos(r, c.vivos):
            j = rng.choice(np.flatnonzero(m), min(por_rival, m.sum()), replace=False)
            pierde = []
            for i in j:
                ok = c.vivos.copy()
                for y, tol in cols:
                    t = np.broadcast_to(tol, y.shape)
                    ok &= np.abs(y - (y[i] + rng.normal(0, 0.6 * t[i]))) <= 2 * t
                a, _ = mejor(V, r, ok, permitidas, tolera) if ok.any() else (hoy, 0)
                pierde.append(maximo[i] - V[i, a])
                elige.append(a)
                ve.append(i)
            queda.append(np.mean(pierde))
            propias.append(np.mean(np.array(pierde) <= tolera))
        elige, ve = np.array(elige), np.array(ve)
        despues = float(np.max(queda))
        filas.append({"fuente": nombre, "costo": round(costo), "queda_por_perder": round(despues, 1),
                      "vale": round((ahora - despues) * DIAS_EN_JUEGO - costo),
                      "cambia_la_decision": round(float((elige != hoy).mean()), 2),
                      "sirve_para": "resolver" if min(propias) >= 0.9 else "reducir" if despues < 0.8 * ahora else "poco",
                      "si_sale": _si_sale(c, nombre, elige, ve, acciones)})
    return sorted(filas, key=lambda f: -f["vale"])


def _si_sale(c, nombre, elige, ve, acciones):
    """Qué resultados típicos llevarían a cada acción."""
    b = c.base
    que = {"contar_fila": (("grupos formados", b["formados"]), ("pedidos pendientes", b["pendientes"])),
           "contar_salidas": (("se van de la fila por día", b["abandonan"]), ("miran y no entran por día", b["no_entran"])),
           "cronometrar": (("minutos por cobro", c.p["cobro"]), ("minutos por pedido", c.p["preparacion"]))}.get(nombre)
    if que is None:
        e = c.efecto[nombre.replace("probar", "contratar") + "/primeras_semanas"]
        que = (("tickets de más en el pico", e["pagan"] - b["pagan"]), ("cambio en los que se van de la fila", e["abandonan"] - b["abandonan"]))
    out = {}
    for a in np.unique(elige):
        i = ve[elige == a]
        if len(i) >= 0.05 * len(ve):
            out[acciones[a]] = {k: [round(float(q), 1) for q in np.percentile(v[i], [25, 75])] for k, v in que}
    return out
