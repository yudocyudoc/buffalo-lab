"""Qué piezas se pueden reconocer y con qué dato, cuando el negocio es exactamente una combinación de ellas.

Uso: python -m prototipos.inferencia.distinguibles salida.jsonl [sorteos]

Es el mejor caso posible: los datos salen de las propias ecuaciones del motor, con error de medición. Lo que aquí no
se distingue no se distinguirá en un negocio real. Una pieza se reconoce si ninguna combinación sin ella, de hasta
dos piezas, sigue en pie; se confunde con las piezas de las combinaciones que quedan. No usa la cuenta ni el cuestionario.

Salvo en las pruebas de PRUEBAS, el precio sube una vez, los turnos se recortan una vez y no hay mantenimiento.
"""
import itertools
import json
import os
import sys
from multiprocessing import Pool

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np  # noqa: E402

from .inferencia import Problema, _ajustar_nivel, _separar, piezas_no_evaluables  # noqa: E402
from .piezas import INDICE, NOMBRES, limites, simular  # noqa: E402

DIAS = 182
# valores claros, dentro de los rangos del motor: si con un efecto grande no se distingue, con uno pequeño tampoco
EFECTO = {
    "cambio_entorno": {"ent_efecto": (0.2, 0.35), "ent_fecha": (55, 110), "ent_retardo": (2, 12)},
    "precio_con_retardo": {"pre_elasticidad": (1.0, 2.0), "pre_retardo": (5, 25)},
    "espera_aleja": {"esp_sensibilidad": (1.5, 4.0), "esp_retardo": (5, 20)},
    "encargado_ajusta": {"enc_respuesta": (0.4, 0.75), "enc_retardo": (5, 25)},
    "recomendacion": {"rec_tasa": (0.015, 0.035), "rec_mercado": (1.5, 3.0)},
    "abandono_en_fila": {"aba_intensidad": (0.15, 0.4)},
    "fatiga": {"fat_efecto": (1.5, 3.5), "fat_retardo": (8, 30)},
    "desgaste_equipo": {"des_tasa": (0.0015, 0.004)},
    "falla_registro": {"reg_perdida": (0.2, 0.4), "reg_inicio": (55, 110), "reg_duracion": (40, 70)},
}
# (error relativo, ¿es un conteo?)
ERROR = {"visitas": (0.01, True), "compras": (0.01, True), "ventas_registradas": (0.01, True), "espera": (0.05, False),
         "personal": (0.02, False), "clientes_activos": (0.03, False)}
DATOS = {
    "tickets": ("ventas_registradas",),
    "+ comandas": ("ventas_registradas", "compras"),
    "+ comandas y entradas": ("ventas_registradas", "compras", "visitas"),
    "+ comandas, entradas y espera": ("ventas_registradas", "compras", "visitas", "espera"),
    "+ también turnos reales": ("ventas_registradas", "compras", "visitas", "espera", "personal"),
    "+ también clientes activos": ("ventas_registradas", "compras", "visitas", "espera", "personal", "clientes_activos"),
}
# Las piezas de la espera no hacen nada si nada altera la carga: por eso se prueban con un recorte de turnos conocido
CASOS = [("cambio_entorno",), ("precio_con_retardo",), ("recomendacion",), ("falla_registro",), ("espera_aleja",),
         ("abandono_en_fila",), ("encargado_ajusta",), ("fatiga",), ("desgaste_equipo",),
         ("desgaste_equipo", "espera_aleja"), ("desgaste_equipo", "abandono_en_fila"), ("fatiga", "abandono_en_fila"),
         ("cambio_entorno", "falla_registro"), ("espera_aleja", "encargado_ajusta")]
# Qué hecho adicional separaría a las que la medición no separa: se repiten sus casos con esa entrada distinta
PRUEBAS = {"el precio sube y luego vuelve": [("cambio_entorno",), ("precio_con_retardo",), ("espera_aleja",)],
           "mantenimiento registrado a mitad": [("fatiga",), ("desgaste_equipo",)]}


def fabricar(caso, semilla, prueba=None):
    rng = np.random.default_rng([semilla, CASOS.index(caso)])
    x = limites(DIAS)[2].copy()
    x[INDICE["V0"]], x[INDICE["Wb"]], x[INDICE["S0"]] = rng.uniform(100, 250), rng.uniform(2, 6), rng.integers(4, 9)
    x[INDICE["frecuencia"]], x[INDICE["permanencia"]] = rng.uniform(0.08, 0.3), rng.uniform(70, 200)
    x[INDICE["curva_espera"]], x[INDICE["compras_por_visita"]] = rng.uniform(1.8, 3.5), rng.uniform(0.5, 0.95)
    for p in caso:
        for k, (a, b) in EFECTO[p].items():
            x[INDICE[k]] = rng.uniform(a, b)
    precio, turnos = np.full(DIAS, 50.0), np.ones(DIAS)
    precio[int(rng.uniform(50, 90)):] *= 1.15
    turnos[int(rng.uniform(50, 90)):] *= 0.8
    if prueba == "el precio sube y luego vuelve":
        precio[int(np.argmax(precio > 50)) + 42:] = 50.0
    ent = {"precio": precio.tolist(), "personal_programado": turnos.tolist()}
    if prueba == "mantenimiento registrado a mitad":
        ent["mantenimiento"] = [125]
    return simular(x, ent, DIAS), ent, rng


def probar(tarea):
    caso, semilla, prueba = tarea
    limpio, ent, rng = fabricar(caso, semilla, prueba)
    obs = {}
    # tickets y comandas son las mismas compras: el azar del conteo se sortea una vez
    vis = rng.poisson(limpio["visitas"][0])
    com = rng.poisson(limpio["compras"][0])
    caja = rng.binomial(com, np.clip(limpio["ventas_registradas"][0] / np.maximum(limpio["compras"][0], 1e-9), 0, 1))
    for k, (e, conteo) in ERROR.items():
        y = {"visitas": vis, "compras": com, "ventas_registradas": caja}.get(k, limpio[k][0]).reshape(-1, 7).mean(1)
        obs[k] = {"valores": (y * (1 + e * rng.standard_normal(len(y)))).tolist(), "error_relativo": e, "conteo": conteo}
    out = []
    for nombre, usa in DATOS.items():
        prob = Problema({"dias": DIAS, "bloque": 7, "entradas": ent, "observables": {k: obs[k] for k in usa}})
        no = piezas_no_evaluables(prob)
        usadas, aj, r = [p for p in NOMBRES if p not in no], {}, np.random.default_rng(semilla)
        for k in range(3):
            aj.update(_ajustar_nivel(prob, list(itertools.combinations(usadas, k)), aj, r, 60, 30))
        comp, _ = _separar(prob, aj)
        mins = [e for e in comp if not any(set(o) < set(e) for o in comp)]
        out.append({"caso": list(caso), "semilla": semilla, "prueba": prueba, "datos": nombre,
                    "verdad_en_pie": any(set(caso) <= set(e) for e in comp),
                    "reconocidas": [p for p in caso if comp and all(p in e for e in comp)], "minimas": [list(e) for e in mins]})
    return out


def main():
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 12
    tareas = [(c, s, None) for s in range(n) for c in CASOS]
    tareas += [(c, s, prueba) for s in range(n) for prueba, casos in PRUEBAS.items() for c in casos]
    with Pool(os.cpu_count()) as p, open(sys.argv[1], "w", encoding="utf-8") as f:
        for filas in p.imap_unordered(probar, tareas):
            for q in filas:
                f.write(json.dumps(q, ensure_ascii=False) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
