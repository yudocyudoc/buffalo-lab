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
# qué pasa de verdad y qué familia de conclusión le corresponde
TIPOS = {
    "nada": ((), None, set()),
    "registro": (("falla_registro",), None, {"registro"}),
    "menos_gente": (("cambio_entorno",), None, {"entradas"}),
    "tarjeta": ((), None, {"incidente"}),
    "recuerdo_falso": ((), None, set()),
    "espera": (("abandono_en_fila", "desgaste_equipo"), None, {"espera"}),
    "clientes_que_se_van": (("espera_aleja", "desgaste_equipo"), None, {"espera"}),
    "obra": ((), "obra_temporal", {"entradas"}),
}
# lo que también es cierto en cada caso, aunque no sea toda la explicación
TAMBIEN = {"menos_gente": {"demanda"}, "obra": {"demanda"}, "clientes_que_se_van": {"entradas"}}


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


def sortear(semilla, dias=182, recuerdos=False):
    rng = np.random.default_rng([semilla, 11])
    tipo = list(TIPOS)[semilla % len(TIPOS)]
    piezas, ajeno, familias = TIPOS[tipo]
    s = generar(rng, piezas, ajeno, dias, np.full(dias, 50.0), np.ones(dias))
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


def probar(semilla, recuerdos=False):
    from .investigar import Caso, investigar
    ventas, fuentes, tramos, verdad = sortear(semilla, recuerdos=recuerdos)
    r = investigar(Caso(str(semilla), INICIO, ventas), lambda p: tramos if p["tipo"] == "tramos" else None, fuentes.get)
    firmes, posibles = ({c["familia"] for c in r["conclusiones"] if c["certeza"] == q} for q in ("firme", "posible"))
    cierto = verdad["familias"] | TAMBIEN.get(verdad["tipo"], set())
    falsas = firmes - cierto
    # sin nada que encontrar, acierta quien dice que no hay señal, no quien se queda sin distinguir
    acierta = not falsas and verdad["familias"] <= firmes and (bool(firmes) or r["estado"] == "sin señal")
    cr = r["cuenta_rapida"]
    return {"semilla": semilla, **{k: sorted(v) if isinstance(v, set) else v for k, v in verdad.items()}, "estado": r["estado"],
            "firmes": sorted(firmes), "posibles": sorted(posibles), "falsas": sorted(falsas),
            "posibles_falsas": sorted(posibles - cierto), "acierta": acierta,
            "en_parte": bool(firmes) and not acierta and not falsas,
            "cuenta": [[c["que"], c["cambio"], c["desde"], c["hasta"]] for c in cr["cambios"]], "cuenta_empieza_en": cr["donde_empieza"],
            "puntos": r["puntos_gastados"], "preguntas": r["preguntas"], "fuentes": r["fuentes"], "sospecha": r["sospecha"],
            "en_pie": r["explicaciones_en_pie"][:4], "por_que_no": [c.get("por_que_no_es_firme") for c in r["conclusiones"]],
            "fechas": [(c["familia"], c.get("desde"), c.get("hasta")) for c in r["conclusiones"]],
            "recuerdos": [(q["desde"], q["estado"]) for q in r["lo_que_recuerda_el_encargado"]], "raros": len(r["dias_raros_sin_explicar"])}


def main():
    from functools import partial
    a, b = map(int, sys.argv[1:3])
    with Pool(os.cpu_count()) as p:
        todos = []
        for r in p.imap_unordered(partial(probar, recuerdos="--recuerdos" in sys.argv), range(a, b)):
            todos.append(r)
            print(json.dumps(r, ensure_ascii=False), flush=True)
    falsas, bien = sum(bool(r["falsas"]) for r in todos), sum(r["acierta"] for r in todos)
    print(json.dumps({"casos": len(todos), "aciertan": bien, "afirman_algo_falso": falsas,
                      "aciertan_solo_en_parte": sum(r["en_parte"] for r in todos),
                      "se_abstienen": sum(not (r["acierta"] or r["falsas"] or r["en_parte"]) for r in todos)}))


if __name__ == "__main__":
    main()
