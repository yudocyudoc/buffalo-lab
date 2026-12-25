"""Corre el mismo modelo del día en OpenModelica y en jornada.py y compara cada cuarto de hora.

    python -m prototipos.contratacion.modelica.comparar ruta/a/omc salida.json

Comprueba las cuentas: ecuaciones, tabla de ocupación y paso de integración. No comprueba que el modelo se parezca a un
negocio; para eso está comprobar.py, que lo compara con una simulación grupo por grupo.
"""
import csv
import json
import subprocess
import sys
import tempfile
from multiprocessing.pool import ThreadPool
from pathlib import Path

import numpy as np

from .. import casos, comprobar, modelos
from .. import jornada as jo

B = 32
AQUI = Path(__file__).parent
FLUJOS = {"no_entran": "T_no_entran", "abandonan": "T_abandonan", "pagan": "T_pagan", "entregan": "T_entregan"}
NIVELES = {"formados": "T_formados", "pendientes": "T_pendientes"}
LIBRES = ("cobro", "preparacion", "puestos_barra", "paciencia", "miran", "azar")


def situaciones(al_azar=60):
    """Las 8 de comprobar.py y otras al azar: parámetros en todo su rango, con llegadas y personal de negocios sintéticos."""
    out = {}
    for nombre, (cambia, caja, barra) in comprobar.SITUACIONES.items():
        m = {**comprobar.NORMAL, **cambia}
        q, k = np.array(m["pedidos"]), np.arange(1, 4)
        p = {a: float(m.get(a, 1.0)) for a in LIBRES}
        out[nombre] = ({**p, "pedidos_grupo": float((q * k).sum())}, comprobar.LLEGAN, {"caja": np.full(B, caja), "barra": np.full(B, barra)},
                       float((q * k * k).sum() / (q * k).sum()))
    rng = np.random.default_rng(41)
    for i in range(al_azar):
        n, v = casos.sortear_mundo(int(rng.integers(10**6)))
        acciones = modelos.acciones(n)
        accion = list(acciones)[rng.integers(len(acciones))]
        p = {}
        for a in LIBRES:
            q = jo.PARAMETROS[a]
            p[a] = float(np.exp(rng.uniform(np.log(q.minimo), np.log(q.maximo))) if q.log else rng.uniform(q.minimo, q.maximo))
        p["puestos_barra"], p["pedidos_grupo"] = float(rng.integers(1, 4)), float(rng.uniform(1.1, 1.8))
        per = acciones[accion]
        # aquí una persona nueva rinde como las demás: el aprendizaje no está en el modelo de Modelica
        junta = {k: np.array(per[k], float) + np.array(per.get(k + "_nuevo", np.zeros(B)), float) for k in ("caja", "barra")}
        out[f"al azar {i + 1}: {accion}"] = (p, np.array(v["llegan"]), junta, float(rng.uniform(1.3, 2.0)))
    return out


def en_modelica(programa, carpeta, i, p, llegan, personal, lote):
    pone = {**p, "lote": lote, **{f"{k}[{j + 1}]": float(x[j]) for k, x in (("llegan", llegan), ("caja", personal["caja"]), ("barra", personal["barra"])) for j in range(B)}}
    lista, sale = carpeta / f"{i}.txt", carpeta / f"{i}.csv"
    lista.write_text("".join(f"{k}={v!r}\n" for k, v in pone.items()))
    r = subprocess.run([str(programa), f"-overrideFile={lista}", f"-r={sale}"], cwd=carpeta, capture_output=True, text=True)
    if r.returncode or not sale.exists():
        return None
    filas = list(csv.DictReader(sale.open()))
    t = np.array([float(f["time"]) for f in filas])
    if t[-1] < 15 * B - 1e-6:
        return None
    # en los cambios de cuarto de hora hay dos renglones: los acumulados valen lo mismo en ambos
    lee = lambda k: np.diff(np.interp(np.arange(B + 1) * 15.0, t, [float(f[k]) for f in filas]))
    return {**{k: lee(v) for k, v in FLUJOS.items()}, **{k: lee(v) / 15 for k, v in NIVELES.items()}}


def main(omc, salida=None):
    S = situaciones()
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "arma.mos").write_text(f'loadFile("{AQUI / "Jornada.mo"}"); getErrorString();\n'
                                    'buildModel(Jornada, startTime=0, stopTime=480, numberOfIntervals=32, tolerance=1e-9, method="dassl", outputFormat="csv"); getErrorString();\n')
        r = subprocess.run([omc, "arma.mos"], cwd=d, capture_output=True, text=True)
        programa = d / ("Jornada.exe" if (d / "Jornada.exe").exists() else "Jornada")
        if not programa.exists():
            raise SystemExit("OpenModelica no pudo construir el modelo:\n" + r.stdout + r.stderr)
        with ThreadPool(4) as pool:
            M = dict(zip(S, pool.starmap(en_modelica, [(programa, d, i, *s) for i, s in enumerate(S.values())])))
    out, fallan = {}, [k for k, v in M.items() if v is None]
    for nombre, (p, llegan, personal, lote) in S.items():
        if M[nombre] is None:
            continue
        s = jo.simular({k: np.array([v]) for k, v in p.items()}, llegan, personal, lote)
        fila = {}
        for k in (*FLUJOS, *NIVELES):
            a, b = s[k][0], M[nombre][k]
            junta = np.sum if k in FLUJOS else np.mean
            fila[k] = {"python": round(float(junta(a)), 3), "modelica": round(float(junta(b)), 3), "mayor_diferencia_en_un_cuarto_de_hora": round(float(np.abs(a - b).max()), 3)}
        out[nombre] = fila
    peor = {k: max(((v[k]["mayor_diferencia_en_un_cuarto_de_hora"], n) for n, v in out.items())) for k in (*FLUJOS, *NIVELES)}
    dia = {k: max(((round(abs(v[k]["python"] - v[k]["modelica"]), 3), n) for n, v in out.items())) for k in (*FLUJOS, *NIVELES)}
    resumen = {"situaciones": len(out), "no_corrieron_en_modelica": fallan, "mayor_diferencia_en_un_cuarto_de_hora": peor, "mayor_diferencia_en_el_dia": dia}
    print(json.dumps(resumen, ensure_ascii=False, indent=1))
    if salida:
        version = subprocess.run([omc, "--version"], capture_output=True, text=True).stdout.strip()
        Path(salida).write_text(json.dumps({"openmodelica": version, "resumen": resumen, "detalle": out}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(*sys.argv[1:3])
