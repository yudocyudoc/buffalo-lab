"""Batería de conformidad temporal de PySD con la semántica pública del contrato (SPEC-003 R01).

Usa solo datos fabricados para desarrollo. Devuelve un certificado; una batería que no se pudo
ejecutar no se considera aprobada.
"""
from __future__ import annotations

import hashlib
import random
import tempfile
import shutil
import warnings
from pathlib import Path

from .semantica import metricas, simular_brazo

DIRECTORIO = Path(__file__).resolve().parent
MODELO = DIRECTORIO / "cola_pareada.mdl"
MINUTOS = 60
TOLERANCIA = 1e-9


def hash_bateria() -> str:
    h = hashlib.sha256()
    for nombre in ("bateria.py", "semantica.py", "cola_pareada.mdl"):
        h.update((DIRECTORIO / nombre).read_bytes())
    return h.hexdigest()


def casos():
    """(nombre, aceptados, capacidad de máquina, capacidad de personal, incrementos, serie de máquina)."""
    rnd = random.Random(20261207)
    ceros = [0] * MINUTOS
    salida = [
        ("sin llegadas", ceros, 3, 4, 2, 0, None),
        ("sin saturacion", [1] * MINUTOS, 5, 6, 2, 0, None),
        ("saturado desde el inicio", [6] * MINUTOS, 3, 4, 0, 2, None),
        ("rafaga y vaciado", [9] * 10 + [0] * 50, 4, 5, 2, 0, None),
        ("llegada en el ultimo minuto", [0] * 59 + [7], 3, 3, 2, 2, None),
        ("capacidades iguales", [5] * 30 + [1] * 30, 3, 3, 2, 0, None),
        ("capacidad fraccionaria", [3] * MINUTOS, 2.5, 4, 0, 1.5, None),
        ("servicio del mismo minuto", [2] + [0] * 59, 5, 5, 0, 0, None),
    ]
    for n in range(8):
        aceptados = [rnd.choice([0, 1, 2, 3, 4, 5, 6, 8]) for _ in range(MINUTOS)]
        salida.append((f"aleatorio {n}", aceptados, rnd.randint(1, 6), rnd.randint(1, 6),
                       rnd.choice([0, 2]), rnd.choice([0, 2]), None))
    rnd = random.Random(7)
    aceptados = [rnd.randint(0, 6) for _ in range(MINUTOS)]
    salida.append(("capacidad variable por minuto", aceptados, 0, 4, 2, 0,
                   [rnd.randint(1, 5) for _ in range(MINUTOS)]))
    return salida


def _correr(modelo, pd, aceptados, cap_m, cap_p, inc_m, inc_p, serie_m):
    params = {"Aceptados": pd.Series(list(aceptados) + [0], index=range(MINUTOS + 1), dtype=float),
              "Capacidad maquina": cap_m, "Capacidad personal": cap_p,
              "Incremento maquina": inc_m, "Incremento personal": inc_p}
    if serie_m is not None:
        params["Capacidad maquina"] = pd.Series(list(serie_m) + [serie_m[-1]], index=range(MINUTOS + 1), dtype=float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        return modelo.run(params=params, return_timestamps=list(range(MINUTOS + 1)))


def _comparar(nombre, salida, aceptados, cap_ref, cap_int, fallas):
    esperado = {}
    for brazo, cap in (("ref", cap_ref), ("int", cap_int)):
        entregados, cierre = simular_brazo(aceptados, cap)
        esperado[brazo] = metricas(entregados, cierre)
        for t in range(MINUTOS):
            pares = ((f"Entregados {brazo}", t, entregados[t]), (f"Pendientes cierre {brazo}", t, cierre[t]),
                     (f"Pendientes {brazo}", t + 1, cierre[t]))
            for variable, tiempo, valor in pares:
                if abs(salida.loc[tiempo, variable] - valor) > TOLERANCIA:
                    fallas.append(f"{nombre}: {variable} en t={tiempo} vale {salida.loc[tiempo, variable]}, se esperaba {valor}")
        for variable, clave in ((f"Entregados acumulados {brazo}", "entregados_total"),
                                (f"Pendientes {brazo}", "pendientes_final"),
                                (f"Maximo pendientes {brazo}", "pendientes_maximo")):
            if abs(salida.loc[MINUTOS, variable] - esperado[brazo][clave]) > TOLERANCIA:
                fallas.append(f"{nombre}: {variable} en t=60")
    for variable, clave in (("Delta entregados total", "entregados_total"),
                            ("Delta pendientes final", "pendientes_final"),
                            ("Delta pendientes maximo", "pendientes_maximo")):
        if abs(salida.loc[MINUTOS, variable] - (esperado["int"][clave] - esperado["ref"][clave])) > TOLERANCIA:
            fallas.append(f"{nombre}: {variable}")


def ejecutar(modelo_path: Path = MODELO) -> dict:
    """Ejecuta la batería y devuelve el certificado. `resultado` es 'pasa', 'falla' o 'no_ejecutada'."""
    certificado = {"bateria_sha256": hash_bateria(), "pysd_version": None, "resultado": "no_ejecutada",
                   "casos": 0, "fallas": []}
    try:
        import pandas as pd
        import pysd
    except ImportError as exc:
        certificado["fallas"].append(f"PySD no se pudo importar: {exc}")
        return certificado
    certificado["pysd_version"] = pysd.__version__
    tmp = Path(tempfile.mkdtemp(prefix="conformidad-"))
    try:
        copia = tmp / "cola_pareada.mdl"
        shutil.copyfile(modelo_path, copia)
        modelo = pysd.read_vensim(str(copia))
        fallas = []
        lista = casos()
        for nombre, aceptados, cap_m, cap_p, inc_m, inc_p, serie_m in lista:
            salida = _correr(modelo, pd, aceptados, cap_m, cap_p, inc_m, inc_p, serie_m)
            base_m = serie_m if serie_m is not None else [cap_m] * MINUTOS
            cap_ref = [min(c, cap_p) for c in base_m]
            cap_int = [min(c + inc_m, cap_p + inc_p) for c in base_m]
            _comparar(nombre, salida, aceptados, cap_ref, cap_int, fallas)
        repetida = _correr(modelo, pd, [3] * MINUTOS, 2, 4, 0, 2, None)
        if not repetida.equals(_correr(modelo, pd, [3] * MINUTOS, 2, 4, 0, 2, None)):
            fallas.append("dos corridas iguales dieron resultados distintos")
    except Exception as exc:  # noqa: BLE001 - cualquier error impide acreditar la conformidad
        certificado["fallas"].append(f"La batería no pudo completarse: {exc}")
        return certificado
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    certificado.update(resultado="falla" if fallas else "pasa", casos=len(lista), fallas=fallas[:20])
    return certificado
