"""Corre casos escritos en archivos, sin pasos manuales.

    python -m prototipos.nivel0.correr carpeta-con-casos respuestas.json

Cada caso es un .json (ver ejemplos/fuga.json). Los números van como enteros, decimales o "3/8". Los pasos se dan en orden:

    {"medir": "entrada", "valor": 3}                          se le entrega una medición
    {"aplicar": "bajar desagüe", "lecturas": [[12, 78]]}      se aplica una acción y se le entregan las lecturas
    {"investigar": {"agua": 74, "entrada": 3, "desagüe": 3}}  pide lo que quiera; solo recibe lo que pide
    {"probar": {"devolver": [[18, 70]]}}                      propone un experimento; si está en la tabla, se aplica

Tras cada paso se anota lo que responde. Un campo que empiece con "_" no se lee: el programa no debe recibir la verdad.
"""
from fractions import Fraction
import json
from pathlib import Path
import sys

from .cierre import afirmaciones, cierre, recomendacion
from .nucleo import Accion, Investigacion, Objetivo, Sistema
from .relato import contar

SIN_INTERVENCION = ("cambio_registrado", "cambio_fisico", "efecto_directo", "efecto_total", "nivel_sin_intervenir", "objetivo_cumplido")


def numero(x):
    return Fraction(str(x)) if isinstance(x, (int, float, str)) and not isinstance(x, bool) else x


def legible(x):
    """Lo mismo, en algo que cabe en un .json."""
    if isinstance(x, Fraction):
        return x.numerator if x.denominator == 1 else str(x)
    if isinstance(x, (set, frozenset)):
        return sorted(map(legible, x))
    if isinstance(x, (list, tuple)):
        return [legible(y) for y in x]
    if isinstance(x, dict):
        return {k if isinstance(k, str) else " + ".join(sorted(k)) or "nada": legible(v) for k, v in x.items()}
    return x


def abrir(caso):
    acciones = {a: Accion(numero(d["costo"]), {f: numero(v) for f, v in d.get("cambia", {}).items()},
                          {f: numero(v) for f, v in d.get("fija", {}).items()}) for a, d in caso["acciones"].items()}
    sistema = Sistema(caso["acumulacion"], caso["entradas"], caso["salidas"], {q: numero(c) for q, c in caso["costos"].items()},
                      acciones, numero(caso.get("capacidad")))
    o = caso["objetivo"]
    return (Investigacion(sistema, [(numero(t), numero(v)) for t, v in caso["lecturas"]]),
            Objetivo(*(numero(o.get(c)) for c in ("cambio_min", "cambio_max", "horizonte", "tope"))))


def responder(i, objetivo):
    d, intervino = i.decidir(objetivo), len(i.tramos) > 1
    cual = i.segun_fuera(i.coincidencias(), objetivo, d)
    r = {"valores": {q: i.vale(q) for q in ["balance", *i.sistema.flujos, i.sistema.acumulacion]},
         "explicaciones": i.explicaciones(), "en_palabras": [contar(i, e) for e in i.explicaciones()],
         "mejor_accion_si_fuera_cierta": [d.segun[e] for e in i.explicaciones()], "ninguna_pieza_alcanza": bool(i.sin_pieza()), "piezas": i.piezas(),
         # Se prefieren las de menos fallas. Estas cuentan otros hechos con una más: aquí se dice si la acción aguantaría.
         "con_una_falla_mas": [{"supuestos": a, "en_palabras": contar(i, a), **({"la_accion_cumpliria": d.si_hay_otra_falla[a]} if d.acciones else {})}
                               for a in i.alternativas()],
         # Cuentan los mismos hechos por pura casualidad, y piden dos fallas más o más: se declaran y no se dejan en pie.
         "coincidencias": [{"supuestos": e, "en_palabras": contar(i, e), "fallas_mas": n, "efecto_total": i._efecto_en(e, len(i.tramos) - 1, True),
                            "nivel_sin_intervenir": i.nivel_sin(e), "mejor_accion_si_fuera_cierta": cual[e][0],
                            **({"la_accion_cumpliria": cual[e][1]} if d.acciones else {})} for e, n in i.coincidencias().items()],
         "acciones": d.acciones, "costo": d.costo, "medir_antes_de_actuar": d.medir,
         "la_accion_depende_de": {a: i.de_que_depende(a, objetivo) for a in d.acciones},
         "medir_para_saber_que_cambio": i.que_medir(causa=True), "medir_para_saber_si_lo_provoco": i.que_medir(origen=True),
         "probar": i.que_probar()}
    if intervino:
        r.update(zip(SIN_INTERVENCION, (i.cambio_registrado(), i.cambio_fisico(), i.efecto(), i.efecto(total=True), i.sin_intervenir(), i.se_cumplio(objetivo))))
        r["medir_para_saber_cuanto_hizo"] = i.que_medir(efecto=True)
        r["efecto_de_cada_intervencion"] = [{"accion": next(n for n, a in i.sistema.acciones.items() if a is accion), "directo": i.efecto(tramo=k),
                                             "total": i.efecto(total=True, tramo=k)} for k, (_, accion) in enumerate(i.tramos[1:], 2)]
    return r


def correr(caso):
    caso = {k: v for k, v in caso.items() if not k.startswith("_")}
    i, objetivo = abrir(caso)

    def aplicar(accion, lecturas):
        i.aplicar(accion)
        for t, v in lecturas:
            i.leer(numero(t), numero(v))

    salida = [{"paso": "inicio", **responder(i, objetivo)}]
    for paso in caso.get("pasos", ()):
        hecho = {"paso": next(iter(paso))}
        if "medir" in paso:
            i.medir(paso["medir"], numero(paso["valor"]))
        elif "aplicar" in paso:
            aplicar(paso["aplicar"], paso["lecturas"])
        elif "investigar" in paso:
            hecho["pidio"] = []
            while (pedir := i.siguiente(causa=True)) in paso["investigar"] and len(hecho["pidio"]) < 12:
                hecho["pidio"].append(pedir)
                i.medir(pedir, numero(paso["investigar"][pedir]))
            hecho["gasto"] = sum(i.sistema.costos[q] for q in hecho["pidio"])
        elif "probar" in paso:
            propuestas = sorted(i.que_probar(), key=lambda a: i.sistema.acciones[a].costo)
            hecho["probo"] = next((a for a in propuestas if a in paso["probar"]), None)
            if hecho["probo"]:
                aplicar(hecho["probo"], paso["probar"][hecho["probo"]])
        else:
            raise ValueError(f"Paso desconocido: {paso}")
        salida.append({**hecho, **responder(i, objetivo)})
    salida[-1].update(cierre=cierre(i, objetivo), afirmaciones=afirmaciones(i, objetivo), recomendacion=recomendacion(i, objetivo))
    return legible(salida)


def principal(carpeta, destino):
    respuestas = {}
    for archivo in sorted(Path(carpeta).glob("*.json")):
        try:
            respuestas[archivo.stem] = correr(json.loads(archivo.read_text(encoding="utf-8")))
        except Exception as error:                      # un caso mal escrito, o que el núcleo no sabe tratar, también es un resultado
            respuestas[archivo.stem] = {"error": f"{type(error).__name__}: {error}"}
        print(archivo.stem, "error" if "error" in respuestas[archivo.stem] else "listo")
    Path(destino).write_text(json.dumps(respuestas, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    principal(*sys.argv[1:3])
