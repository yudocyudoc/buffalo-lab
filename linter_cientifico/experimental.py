"""Contrasta propiedades científicas contra un checkout local de Buffalo-Lab."""

import argparse
from collections import Counter
from dataclasses import dataclass
import importlib
import json
from pathlib import Path
import subprocess
import sys


@dataclass
class Caso:
    regla: str
    origen: str
    nombre: str
    entrada: dict


def censos(llegadas, capacidad):
    saldo = 0
    entregas, cierres = [], []
    for llegada in llegadas:
        disponible = saldo + llegada
        entrega = min(disponible, capacidad)
        saldo = disponible - entrega
        entregas.append(entrega)
        cierres.append(saldo)
    return {"entregados": entregas, "pendientes": cierres}


def borrar(entrada, canal, minuto):
    copia = {clave: valores.copy() for clave, valores in entrada.items()}
    copia[canal][minuto] = None
    return copia


def casos_agregados():
    base = censos([0] * 58 + [7, 0], 3)
    yield Caso("OBS-01", "control", "intervencion_completa", base)
    yield Caso("OBS-01", "historico", "intervencion_sin_cierre_12", borrar(base, "pendientes", 12))
    for capacidad in (1, 3):
        for llegadas in ([2, 0, 3], [0, 5, 1, 0]):
            base = censos(llegadas, capacidad)
            prefijo = f"h{len(llegadas)}_c{capacidad}"
            yield Caso("OBS-01", "control", prefijo, base)
            for canal in base:
                for t in range(len(llegadas)):
                    yield Caso("OBS-01", "generado", f"{prefijo}_{canal}_{t}", borrar(base, canal, t))


def casos_refutacion():
    ref = [0] * 58 + [7, 0]
    base = {"referencia": ref, "intervencion": ref[:-1] + [1]}
    yield Caso("REF-01", "control", "desigualdad_completa", base)
    yield Caso("REF-01", "historico", "hueco_12_desigualdad_59", borrar(base, "intervencion", 12))
    for ref in ([1, 4, 0], [0, 0, 3, 2]):
        h = len(ref)
        iguales = {"referencia": list(ref), "intervencion": list(ref)}
        yield Caso("REF-01", "control", f"h{h}_iguales", iguales)
        for brazo in iguales:
            for hueco in range(h):
                incompleto = borrar(iguales, brazo, hueco)
                prefijo = f"h{h}_{brazo}_hueco{hueco}"
                yield Caso("REF-01", "control", prefijo, incompleto)
                for discrepancia in range(h):
                    if hueco != discrepancia:
                        datos = {clave: valores.copy() for clave, valores in incompleto.items()}
                        datos[brazo][discrepancia] += 1
                        yield Caso("REF-01", "generado", f"{prefijo}_discrepa{discrepancia}", datos)


def agregados_exigibles(entrada):
    """Solo proyecta magnitudes cuyos operandos están presentes. Otras vías de cálculo quedan abiertas."""
    entregas, cierres = entrada["entregados"], entrada["pendientes"]
    esperado = {}
    if None not in entregas:
        esperado["entregados_total"] = sum(entregas)
    if cierres[-1] is not None:
        esperado["pendientes_final"] = cierres[-1]
    if None not in cierres:
        esperado["pendientes_maximo"] = max(cierres)
    return esperado


def igualdad_exigible(entrada):
    pares = list(zip(entrada["referencia"], entrada["intervencion"], strict=True))
    if any(a != b for a, b in pares if a is not None and b is not None):
        return "no_cumple"
    if any(a is None or b is None for a, b in pares):
        return "no_evaluable"
    return "cumple"


def comparar(modulo, caso):
    datos = caso.entrada
    if caso.regla == "OBS-01":
        h = len(datos["entregados"])
        filas = {("intervencion", 6, t): {canal: serie[t] for canal, serie in datos.items()}
                 for t in range(h)}
        esperado = agregados_exigibles(datos)
        grupo = modulo.agregados(filas, h).get(("intervencion", 6), {})
        efectivo = {clave: grupo.get(clave) for clave in esperado}
        coincide = all(not isinstance(efectivo[k], bool) and efectivo[k] == v for k, v in esperado.items())
    elif caso.regla == "REF-01":
        h = len(datos["referencia"])
        filas = {(brazo, 6, t): {"entradas": valor} for brazo, serie in datos.items()
                 for t, valor in enumerate(serie)}
        predicado = {"predicado": "igualdad de entradas", "forma": "comprobacion_sobre_datos",
                     "comprobacion": "contexto_comun.entradas_identicas_entre_brazos"}
        compromiso = {"contexto_comun": {"reloj": {"horizonte": h}}, "aplicabilidad": [predicado]}
        detalle = modulo.evaluar_e7(None, None, compromiso, filas)
        efectivo = detalle["predicados"][0]["resultado"]
        esperado = igualdad_exigible(datos)
        coincide = efectivo == esperado
    else:
        raise ValueError(f"Regla sin adaptador: {caso.regla}")
    return {"regla": caso.regla, "origen": caso.origen, "caso": caso.nombre,
            "entrada": datos, "esperado": esperado, "efectivo": efectivo, "coincide": coincide}


def git(raiz, *args):
    salida = subprocess.run(["git", "--no-optional-locks", "-c", f"safe.directory={raiz.as_posix()}",
                             "-C", str(raiz), *args], check=True, capture_output=True, text=True)
    return salida.stdout.strip()


def ejecutar(raiz):
    fuente = raiz / "buffalo_lab" / "adjudicacion.py"
    if not fuente.is_file():
        raise ValueError("El checkout carece del adaptador de adjudicación T1")
    revision = git(raiz, "rev-parse", "HEAD")
    cambios = git(raiz, "status", "--porcelain")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(raiz))
    modulo = importlib.import_module("buffalo_lab.adjudicacion")
    if Path(modulo.__file__).resolve() != fuente.resolve():
        raise ValueError("El módulo importado no pertenece al checkout seleccionado")
    casos = [*casos_agregados(), *casos_refutacion()]
    return {"revision": revision, "cambios_locales": cambios.splitlines(),
            "nivel": "componente", "resultados": [comparar(modulo, caso) for caso in casos]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producto", required=True, type=Path, help="Raíz del checkout a observar")
    parser.add_argument("--json", action="store_true", help="Emite todas las entradas y respuestas")
    args = parser.parse_args()
    try:
        informe = ejecutar(args.producto.resolve())
    except (ImportError, OSError, ValueError, KeyError, AttributeError, TypeError,
            IndexError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"Comprobación no completada: {error}\n")
    resultados = informe["resultados"]
    if args.json:
        print(json.dumps(informe, ensure_ascii=False, indent=2))
    else:
        print(f"Revisión {informe['revision']}. Nivel de componente. "
              f"Cambios locales: {len(informe['cambios_locales'])}.")
        recuento = Counter((r["regla"], r["origen"], r["coincide"]) for r in resultados)
        for regla, origen in sorted({(r["regla"], r["origen"]) for r in resultados}):
            print(f"{regla} {origen}: {recuento[regla, origen, True]} coinciden, "
                  f"{recuento[regla, origen, False]} difieren.")
        for regla in sorted({r["regla"] for r in resultados}):
            ejemplo = next((r for r in resultados if r["regla"] == regla and not r["coincide"]), None)
            if ejemplo:
                print(f"{regla} {ejemplo['caso']}: esperado {ejemplo['esperado']}, "
                      f"efectivo {ejemplo['efectivo']}.")
    return int(any(not r["coincide"] for r in resultados))


if __name__ == "__main__":
    sys.exit(main())
