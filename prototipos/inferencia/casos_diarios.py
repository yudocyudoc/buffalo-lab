"""Casos propios para probar una investigación completa: el negocio de `casos_externos` visto día por día.

Uso: python -m prototipos.inferencia.casos_diarios 100 116 [--recuerdos]
Las fórmulas son distintas a las del motor. Aquí se añaden las fuentes crudas (comandas, cobros, cortes, puerta y
fila, clima) y un encargado que contesta con opciones cerradas y puede equivocarse o recordar algo que no pasó.
"""
import json
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from .casos_externos import generar  # noqa: E402
from .diario import TOPE_CARGA  # noqa: E402

INICIO = "2027-01-04"
# qué pasa de verdad y qué causa le corresponde
TIPOS = {
    "nada": ((), None, set()),
    "registro": (("falla_registro",), None, {"registro"}),
    "menos_gente": (("cambio_entorno",), None, {"demanda"}),
    "tarjeta": ((), None, {"incidente"}),
    "recuerdo_falso": ((), None, set()),
    "espera": (("abandono_en_fila", "desgaste_equipo"), None, {"espera"}),
    "clientes_que_se_van": (("espera_aleja", "desgaste_equipo"), None, {"espera"}),
    "obra": ((), "obra_temporal", {"demanda"}),
}
# dónde cambia de verdad el comportamiento: el punto donde empieza y, después, lo que cambia como consecuencia
CAMBIA = {"registro": ("registrado", {"tickets", "conversion"}), "menos_gente": ("entradas", {"tickets", "comandas", "fila"}),
          "espera": ("conversion", {"tickets", "comandas", "fila"}), "obra": ("entradas", {"tickets", "comandas", "fila"}),
          "clientes_que_se_van": ("entradas", {"tickets", "comandas", "fila"})}
RAZON = {"registrado": ("tickets", "comandas"), "conversion": ("comandas", "entradas"), "tarjeta": ("cobros_tarjeta", "tickets"),
         "efectivo": ("cobros_efectivo", "tickets")}
MARGEN = 0.05  # lo que se admite entre lo informado y los registros crudos: el informe descuenta día de la semana y lluvia


def _fecha(d):
    from datetime import date, timedelta
    return (date.fromisoformat(INICIO) + timedelta(days=int(d))).isoformat()


def fecha_verdadera(semilla, dias=182):
    """La fecha del cambio de entorno: repite los primeros sorteos de `casos_externos.generar`."""
    rng = np.random.default_rng([semilla, 11])
    rng.uniform(90, 260), rng.uniform(2, 6), rng.integers(4, 9)
    rng.uniform(0.08, 0.35), rng.uniform(70, 220), rng.uniform(0.6, 0.78)
    return int(rng.uniform(0.25, 0.65, 3)[0] * dias)


def _recuerdo(rng, tipo, pasa):
    """Algo que empezó y sigue, según el encargado: a veces acierta la fecha, a veces no, a veces calla."""
    q = {"registro": ("registrar", "ventas que no quedan anotadas"), "menos_gente": ("llegar", "gente que pasa"),
         "espera": ("esperar", "la fila")}.get(tipo)
    u = rng.random()
    if q is None or u < 0.25:
        return {}
    d = pasa + (rng.integers(-3, 4) if u < 0.75 else rng.choice([-1, 1]) * rng.integers(35, 50))
    return {q[0]: {"respuesta": "sí", "afecta": q[1], "efecto": "sube" if tipo == "espera" else "baja",
                   "inicio": _fecha(np.clip(d, 0, 181)), "dias": "sigue", "seguridad": "aproximado", "hay_registro": "no lo sé"}}


def sortear(semilla, dias=182, recuerdos=False, alterar=None):
    """`alterar(semilla, series)` cambia el negocio antes de fabricar las fuentes: lo usa `medir_limite.py`."""
    rng = np.random.default_rng([semilla, 11])
    tipo = list(TIPOS)[semilla % len(TIPOS)]
    piezas, ajeno, familias = TIPOS[tipo]
    s = generar(rng, piezas, ajeno, dias, np.full(dias, 50.0), np.ones(dias))
    s = alterar(semilla, s) if alterar else s
    ent, com, caja, w = (s[k].copy() for k in ("visitas", "compras", "ventas_registradas", "espera"))
    lluvia = np.where(rng.random(dias) < np.linspace(0.02, 0.4, dias), rng.gamma(1.5, 6, dias), 0).round(1)
    moja = np.exp(-0.015 * np.minimum(lluvia, 30))
    ent, com2 = rng.binomial(ent.astype(int), moja), rng.binomial(com.astype(int), moja)
    caja = np.where(com > 0, rng.binomial(com2, np.clip(caja / np.maximum(com, 1), 0, 1)), 0)
    com = com2
    tramos, incidente = {}, None
    if tipo in ("tarjeta", "recuerdo_falso"):
        a, n = int(rng.integers(30, 150)), int(rng.integers(2, 7))
        if tipo == "tarjeta":
            incidente = (a, a + n - 1)
            queda = 1 - rng.uniform(0.1, 0.3)
            com[a:a + n] = rng.binomial(com[a:a + n], queda)
            caja = np.minimum(caja, com)
        tramos["pagar"] = {"respuesta": "sí", "afecta": "tarjetas", "efecto": "baja", "inicio": _fecha(a + rng.integers(-2, 3)),
                           "dias": int(max(n + rng.integers(-1, 2), 1)), "seguridad": "aproximado", "hay_registro": "no lo sé"}
    parte = rng.uniform(0.35, 0.7)
    tarj = rng.binomial(caja, parte)
    if incidente:
        tarj[incidente[0]:incidente[1] + 1] = 0
    precio = rng.uniform(60, 120)
    # la fila de cada tramo sigue a la espera y a la gente que llega, sin usar la fórmula del motor
    fila, tramo = np.zeros((dias, TOPE_CARGA + 1)), np.zeros((dias, TOPE_CARGA + 1))
    hora = rng.dirichlet(np.full(146, 3.0))
    for d in range(dias):
        e = rng.multinomial(ent[d], hora)
        carga = np.minimum(e + np.r_[0, e[:-1]], TOPE_CARGA).astype(int)
        q = rng.poisson(w[d] / 5 * (e + np.r_[0, e[:-1]]) / 2)
        np.add.at(fila[d], carga, q)
        np.add.at(tramo[d], carga, 1)
    sobra = np.where(com > caja, (com - caja) * precio * (1 - parte), 0) if rng.random() < 0.7 else np.zeros(dias)
    fuentes = {
        "comandas": {"comandas": com.astype(float).tolist()},
        "desglose_cobros": {"cobros_tarjeta": tarj.astype(float).tolist(), "cobros_efectivo": (caja - tarj).astype(float).tolist()},
        "sensor_entrada": {"entradas": ent.astype(float).tolist(), "fila": fila.sum(1).tolist(), "fila_por_carga": fila.tolist(),
                           "tramos_por_carga": tramo.tolist()},
        "cortes_caja": {"diferencia_caja": (sobra + rng.choice([0, 0, 0, 20, -20], dias)).tolist()},
        "contexto": {"festivo": [0.0] * dias, "lluvia": lluvia.tolist()}}
    if recuerdos:
        antes, desp = (com, caja) if tipo == "registro" else (ent, ent)
        pasa = int(np.argmax((antes > 0) & (desp < antes * 0.9))) if tipo == "registro" else fecha_verdadera(semilla, dias)
        tramos.update(_recuerdo(np.random.default_rng([semilla, 13]), tipo, pasa))
    ventas = {"tickets": caja.astype(float).tolist(), "importe": (caja * precio * rng.normal(1, 0.03, dias)).tolist()}
    return ventas, fuentes, tramos, {"tipo": tipo, "familias": familias, "incidente": incidente}


def _crudo(s, c, datos):
    """La variación que hay en los registros sin tratar, en el periodo que dice el informe."""
    num, den = RAZON.get(s, (s, None))
    if s == "conversion" and "comandas" not in datos:
        num = "tickets"
    dia = lambda f: (np.datetime64(f) - np.datetime64(INICIO)).astype(int)
    x = np.array(datos[num], float)
    y = np.array(datos[den], float) if den else np.ones(len(x))
    m = np.zeros(len(x), bool)
    m[dia(c["desde"]):(len(x) if c["hasta"] is None else dia(c["hasta"]) + 1)] = True
    return x[m].sum() / y[m].sum() / (x[~m].sum() / y[~m].sum()) - 1


def calificar(cambios, conclusiones, causas, tipo, familias, datos):
    """Tres notas que no se suman: describir lo observado, reconocer un cambio e identificar la causa."""
    origen, consecuencias = CAMBIA.get(tipo, (None, set()))
    visibles = [c for c in cambios if c["serie"] != "fila"]  # la fila a igual afluencia no tiene un equivalente crudo
    bien = [abs(_crudo(c["serie"], c, datos) - c["cambio"]) <= MARGEN for c in visibles]
    firmes = {c["serie"] for c in cambios if c["certeza"] == "firme"}
    if firmes - {origen} - consecuencias:
        cambio = "falso"
    elif origen is None:
        cambio = "calla bien"
    else:
        pide = {c["serie"] for c in cambios if "semanas_que_harian_falta" in c}
        cambio = "detectado" if origen in firmes else "pide más historia" if origen in pide else "no detectado"
    si, quiza = ({c["familia"] for c in conclusiones if c["certeza"] == q} for q in ("firme", "posible"))
    if causas:
        quiza |= {"demanda"} | ({"espera"} if any("por la espera" in c for c in causas) else set())
    if si - familias:
        causa = "falsa"
    elif not familias:
        causa = "calla bien" if not quiza else "solo posibles, y no hay ninguna"
    elif familias <= si:
        causa = "identificada"
    else:
        causa = "entre las posibles" if familias & quiza else "no la nombra"
    return {"descripcion": [int(sum(bien)), len(bien)], "cambio": cambio, "causa": causa}


def probar(semilla, recuerdos=False, alterar=None, verdad=None):
    from .investigar import Caso, investigar
    ventas, fuentes, tramos, sorteada = sortear(semilla, recuerdos=recuerdos, alterar=alterar)
    verdad = verdad or sorteada
    caso = Caso(str(semilla), INICIO, ventas)
    r = investigar(caso, lambda p: tramos if p["tipo"] == "tramos" else None, fuentes.get)
    nota = calificar(r["cambios_de_comportamiento"], r["conclusiones"], r["causas_posibles_de_que_entre_menos_gente"], verdad["tipo"],
                     verdad["familias"], caso.series)
    if nota["causa"] == "no la nombra" and verdad["familias"] & set((r["lo_que_mas_se_acerca"] or {}).get("familias", ())):
        nota["causa"] = "nada encaja; la da como lo más cercano"
    return {"semilla": semilla, **{k: sorted(v) if isinstance(v, set) else v for k, v in verdad.items()}, "estado": r["estado"], **nota,
            "observado": r["observado"], "cambios": [[c["serie"], c["certeza"], c["cambio"], c["desde"], c["hasta"]]
                                                     for c in r["cambios_de_comportamiento"]],
            "causas": [[c["familia"], c["certeza"], c.get("desde"), c.get("por_que_no_es_firme")] for c in r["conclusiones"]],
            "que_medir": [q["dato"] for q in r["que_medir"]], "puntos": r["puntos_gastados"], "preguntas": r["preguntas"],
            "fuentes": r["fuentes"], "sospecha": r["sospecha"], "en_pie": r["explicaciones_en_pie"][:4],
            "recuerdos": [(q["desde"], q["estado"]) for q in r["lo_que_recuerda_el_encargado"]], "raros": len(r["dias_raros_sin_explicar"])}


def resumen(todos):
    """No incluye elegir evidencia ni recomendar intervenciones: todavía no hay con qué calificarlas."""
    from collections import Counter
    return {"casos": len(todos), "descripcion": {"variaciones_informadas": sum(r["descripcion"][1] for r in todos),
                                                 "coinciden_con_los_registros": sum(r["descripcion"][0] for r in todos)},
            **{k: dict(Counter(r[k] for r in todos).most_common()) for k in ("cambio", "causa")}}


def main():
    from functools import partial
    a, b = map(int, sys.argv[1:3])
    with Pool(os.cpu_count()) as p:
        todos = []
        for r in p.imap_unordered(partial(probar, recuerdos="--recuerdos" in sys.argv), range(a, b)):
            todos.append(r)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    print(json.dumps(resumen(todos), ensure_ascii=False))


if __name__ == "__main__":
    main()
