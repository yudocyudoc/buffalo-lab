"""Banco de pruebas: sortea negocios en SDSC, corre Buffalo por HTTP y compara con lo que de verdad habría pasado.

    python -m prototipos.contratacion.sdsc.banco ruta\\a\\sdsc 1000 1040 salida.jsonl [reaccion.py]

Buffalo solo ve lo que da el servidor. El banco usa además el simulador de SDSC para el margen que declara el dueño y su evaluador para la
verdad; nada de eso llega a Buffalo. Lo que se varía al sortear es lo que distingue a
una cafetería de otra: demanda, lentitud de caja y de barra, pedidos por app, salario y margen. Con `reaccion.py` varía también cuánto
reaccionan los clientes a la espera, incluida la mitad de los casos en que casi no reaccionan. Nada se elige por su resultado.
Semillas pares para ajustar, impares para medir.
"""
import copy
import importlib.util
import json
import os
import random
import sys
import tempfile
import threading
from datetime import date, timedelta
from multiprocessing import Pool
from pathlib import Path

import numpy as np

from .correr import correr

CORTE = "2027-02-28"                 # ocho semanas de historia desde el inicio de los casos públicos
REPETICIONES = 8
CLAVE = "clave-local-de-desarrollo-sin-valor-0000"
FACTORES = (0.0, 0.25, 1.0, 1.5)     # de la reacción a la espera; 1 es SDSC sin tocar


def _dispersa(rng, a, b):
    return float(np.exp(rng.uniform(np.log(a), np.log(b))))


def negocio(semilla, ruta, **fijo):
    """Configuración completa de un negocio. `fijo` impone valores en vez de sortearlos."""
    rng = np.random.default_rng([2027, semilla])
    q = {"demanda": _dispersa(rng, 0.9, 2.6), "caja": _dispersa(rng, 0.8, 1.6), "barra": _dispersa(rng, 0.9, 1.8), "app": float(rng.choice([0, rng.uniform(0.1, 0.35)])),
         "salario": float(rng.uniform(55, 85)), "margen": float(rng.uniform(-0.1, 0.1)), "factor": float(rng.choice(FACTORES)), **fijo}
    c = json.loads((Path(ruta) / "casos" / "barrio-pagos.json").read_text(encoding="utf-8"))
    c.update(id=f"banco-{semilla}", semilla=int(rng.integers(1, 2 ** 31)), fin=CORTE, interfaz_personal=2, ensayo="contratacion_v2")
    c["local"].update(demanda=c["local"]["demanda"] * q["demanda"], demora_caja=c["local"]["demora_caja"] * q["caja"], salario_hora=round(q["salario"], 2), delivery=q["app"])
    for t in c["turnos"]:
        if t["puesto"] == "barra":
            t["ritmo"] = t["ritmo"] * q["barra"]            # es un multiplicador del tiempo
    c["negocio_declarado"] = {"pregunta": "Creo que estoy perdiendo ventas en las horas pico. ¿Me conviene contratar a otra persona?", "horas_minimas_turno": 4, "dias_en_juego": 78,
                              "inicio_pico": 8, "fin_pico": 11, "costo_turno": round(4 * q["salario"], 2), "costo_observar_dia": 150, "espera_extra_aceptable": 2}
    c["opciones_ensayo"] = [{"accion": "contratar", "puesto": p, "inicio": 8, "fin": f} for f in (12, 14) for p in ("caja", "barra")] + [
        {"accion": "reasignar", "codigo": "T2", "puesto": "caja", "inicio": 8, "fin": 10}, {"accion": "mover_turno", "codigo": "T2", "puesto": "barra", "inicio": 12, "fin": 18}]
    return c, q


def _margen(c, q, simular):
    """Lo que el dueño cree que le deja un ticket: lo que de verdad le deja en su historia, con hasta 10 % de error y un intervalo."""
    r, tickets = simular(c), {}
    for v in r["visitas"]:
        if v["ticket"]:
            tickets[v["dia"]] = tickets.get(v["dia"], 0) + 1
    x, y = zip(*[(tickets.get(g["fecha"], 0), float(g["margen"])) for g in r["gestion"] if date.fromisoformat(g["fecha"]).weekday() < 6])
    m = float(np.polyfit(x, y, 1)[0]) * (1 + q["margen"])
    return [round(0.85 * m, 1), round(1.15 * m, 1)], float(np.mean(x))


def _prepara(ruta, reaccion, factor):
    os.chdir(ruta)
    if ruta not in sys.path:
        sys.path.insert(0, ruta)
    if reaccion:
        if "reaccion" not in sys.modules:                     # se aplica sobre SDSC sin tocar: se carga una sola vez
            s = importlib.util.spec_from_file_location("reaccion", reaccion)
            sys.modules["reaccion"] = importlib.util.module_from_spec(s)
            s.loader.exec_module(sys.modules["reaccion"])
        sys.modules["reaccion"].aplicar(factor)
    elif factor != 1:
        raise SystemExit("Para variar la reacción de los clientes hace falta reaccion.py.")


def sesion(c, estrategia, carpeta, semilla):
    """Corre una estrategia contra un servidor propio y devuelve la entrega."""
    from sdsc.evaluar_personal import calendario
    from sdsc.prueba import Sesion, servidor
    r = random.Random(semilla * 7 + 1)
    c = {**copy.deepcopy(c), "futuro_comun": dict(zip(calendario(c), [r.getrandbits(63) for _ in range(28)]))}
    with tempfile.TemporaryDirectory() as d:
        s = Sesion(c, str(Path(d) / "sesion.db"))
        h = servidor(s, CLAVE, 0)
        threading.Thread(target=h.serve_forever, daemon=True).start()
        try:
            return correr(f"http://127.0.0.1:{h.server_address[1]}", CLAVE, carpeta, estrategia)
        finally:
            h.shutdown()
            h.server_close()
            s.db.close()


def verdad(c, semilla, repeticiones=REPETICIONES, opciones=None):
    """Pesos de 91 días y espera de cada opción frente a mantener, con los mismos azares: {índice: {...}}."""
    from sdsc.evaluar_personal import DIAS, corrida
    r = random.Random(semilla * 7 + 2)
    azar = [[r.getrandbits(63) for _ in range(DIAS)] for _ in range(repeticiones)]
    filas = {i: [corrida((c, a, i, [])) for a in azar] for i in (opciones or range(len(c["opciones_ensayo"]) + 1))}
    out = {}
    for i, f in filas.items():
        d = np.array([[a[k] - b[k] for k in ("margen", "margen28", "espera")] for a, b in zip(f, filas[0])])
        e = d.std(0, ddof=1) / np.sqrt(len(d)) if i else np.zeros(3)
        out[i] = {"pesos": round(d[:, 0].mean()), "error": round(float(e[0])), "pesos_28": round(d[:, 1].mean()), "espera": round(float(d[:, 2].mean()), 2)}
    out[0]["espera_hoy"] = round(float(np.mean([x["espera"] for x in filas[0]])), 2)
    return out


def uno(semilla, ruta, reaccion=None, carpeta=None, estrategias=("buffalo", "regla"), con_verdad=True, opciones=None, **fijo):
    c, q = negocio(semilla, ruta, **fijo)
    aqui = Path.cwd()
    carpeta = Path(carpeta).resolve() if carpeta else None
    _prepara(str(Path(ruta).resolve()), reaccion and str(Path(reaccion).resolve()), q["factor"])
    try:
        from sdsc.evaluar_personal import validar
        from sdsc.mundo import simular
        c["negocio_declarado"]["margen_ticket"], tickets = _margen(c, q, simular)
        validar(c)
        fila = {"semilla": semilla, "sorteo": {k: round(v, 3) if isinstance(v, float) else v for k, v in q.items()}, "tickets_por_dia": round(tickets, 1), "margen_ticket": c["negocio_declarado"]["margen_ticket"],
                "costo_turno": c["negocio_declarado"]["costo_turno"], "opciones": [None, *c["opciones_ensayo"]]}
        for e in estrategias:
            with tempfile.TemporaryDirectory() as d:
                x = sesion(c, e, (carpeta or Path(d)) / f"{semilla}-{e}", semilla)
            fila[e] = {"conclusion": x["conclusion"], "opcion": x["opcion"] and c["opciones_ensayo"].index(x["opcion"]) + 1, "depende_de": x.get("depende_de"), "conviene_si": x.get("convendria_si_depende"),
                       "gastado": x["gastado"], "evidencia": {v["pedido"]: v.get("visto") for v in x.get("evidencia", []) if isinstance(v, dict) and "pedido" in v}, "etapas": x.get("etapas"), "lo_distinguiria": x.get("lo_distinguiria")}
        if con_verdad:
            fila["verdad"] = verdad(c, semilla, opciones=opciones)
        return fila
    finally:
        os.chdir(aqui)


def main():
    ruta, a, b, salida = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), Path(sys.argv[4])
    reaccion = sys.argv[5] if len(sys.argv) > 5 else None
    with Pool(4) as p, salida.open("a", encoding="utf-8") as f:
        for r in [p.apply_async(uno, (s, ruta, reaccion)) for s in range(a, b)]:
            f.write(json.dumps(r.get(), ensure_ascii=False) + "\n")
            f.flush()


if __name__ == "__main__":
    main()
