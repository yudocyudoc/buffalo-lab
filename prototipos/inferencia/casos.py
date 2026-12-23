"""Casos de desarrollo: sortea estructura, contexto, observables y ruido, y guarda la respuesta aparte.

Son casos propios para ensayar la herramienta. No son los mundos de la prueba ni se parecen a ellos a
propósito: los mecanismos ajenos a la biblioteca se eligieron desde la teoría.
"""
import itertools

import numpy as np

from .piezas import INDICE, INTENSIDAD_DE, NOMBRES, PARAMETROS, PARAMETROS_DE, limites, simular

AJENOS = ("ciclo_de_demanda", "evento_con_rebote", "colapso_por_umbral", "cambio_en_el_servicio")


def _ajeno(nombre, rng, dias):
    f = rng.uniform(0.25, 0.6) * dias
    if nombre == "ciclo_de_demanda":
        periodo, a = rng.uniform(35, 80), rng.uniform(0.12, 0.25)
        return lambda t, x: {"visitas": 1 + a * np.sin(2 * np.pi * t / periodo)}
    if nombre == "evento_con_rebote":
        a, d = rng.uniform(0.25, 0.5), rng.uniform(14, 28)
        return lambda t, x: {"visitas": 1 + a * (f <= t < f + d) - 0.6 * a * (f + d <= t < f + 2 * d)}
    if nombre == "colapso_por_umbral":
        a = rng.uniform(6, 12)
        return lambda t, x: {"salida": a if f <= t < f + 30 else 1.0}
    a = rng.uniform(1.6, 2.5)
    return lambda t, x: {"espera": a if t >= f else 1.0}


def sortear(semilla, ajeno=False, dias=182, bloque=7):
    rng = np.random.default_rng(semilla)
    lo, hi, neutro = limites(dias)
    escala = {"V0": rng.uniform(60, 250), "Wb": rng.uniform(2, 6), "S0": rng.uniform(3, 8)}
    ent = {"precio": np.full(dias, 50.0), "personal_programado": np.full(dias, 1.0)}
    ent["precio"][int(rng.uniform(0.15, 0.5) * dias):] *= rng.uniform(1.08, 1.25)
    ent["personal_programado"][int(rng.uniform(0.2, 0.6) * dias):] *= rng.choice([0.7, 0.8, 1.2])
    obs = ["ventas_registradas"] + [o for o in ("visitas", "compras", "espera", "personal", "clientes_activos")
                                    if rng.random() < 0.55]

    def bloques(s):
        return s.reshape(-1, bloque).mean(1)
    for _ in range(200):
        x = neutro.copy()
        for n in ("frecuencia", "permanencia", "curva_espera"):
            i = INDICE[n]
            x[i] = rng.uniform(lo[i] + 0.15 * (hi[i] - lo[i]), hi[i] - 0.3 * (hi[i] - lo[i]))
        for n, v in escala.items():
            x[INDICE[n]] = v
        piezas = tuple(sorted(rng.choice(len(NOMBRES), rng.integers(0, 3) if ajeno else rng.integers(0, 4),
                                         replace=False)))
        piezas = tuple(NOMBRES[i] for i in piezas)
        for p in piezas:
            for i in PARAMETROS_DE[p]:
                x[i] = rng.uniform(lo[i] + 0.25 * (hi[i] - lo[i]), hi[i] - 0.15 * (hi[i] - lo[i]))
        fuera = str(rng.choice(AJENOS)) if ajeno else None
        s = simular(x, ent, dias, _ajeno(fuera, rng, dias) if fuera else None)
        v = s["visitas"][0]
        if v.min() > 0.15 * v[0] and v.max() < 3 * v[0] and s["espera"].max() < 15 * escala["Wb"]:
            break
    error = {"espera": 0.06, "personal": 0.03, "clientes_activos": 0.04}
    observables = {}
    for k in obs:
        y = bloques(s[k][0])
        conteo = k in ("visitas", "compras", "ventas_registradas")
        rel = error.get(k, 0.02)
        var = (rel * y) ** 2 + (y / bloque if conteo else 0)
        observables[k] = {"valores": [round(float(q), 4) for q in y + rng.standard_normal(len(y)) * np.sqrt(var)],
                          "error_relativo": rel, "conteo": conteo}
    datos = {"dias": dias, "bloque": bloque, "entradas": {k: v.tolist() for k, v in ent.items()},
             "observables": observables}
    verdad = {"semilla": int(semilla), "piezas": list(piezas), "ajeno": fuera,
              "parametros": {PARAMETROS[i].nombre: float(x[i]) for i in range(len(x))}}
    return datos, verdad, {k: bloques(s[k][0]) for k in s}
