"""PR 5.1 de T0/T1 · medición desglosada de las pruebas (P5), sin tocar el producto.

Se activa con `BUFFALO_MEDICION=<archivo.json>`; sin esa variable no se instala nada. Envuelve, desde las
pruebas y solo durante la sesión de pytest, los puntos de entrada donde se gasta el tiempo:

- `pysd`: `pysd.read_vensim` y `Model.run` (traducción y simulación);
- `validacion`: `registro.validar` (validación estructural del documento completo);
- `contratos`: `Registro._contratos_entrada` (compuertas y contratos de entrada, sin lo anidado);
- `persistencia`: `Registro._escribir` (bitácora en disco);
- `apertura`: `Registro.abrir`;
- `adjudicacion`: `adjudicacion.adjudicar` (cálculo de la adjudicación, sin su registro anidado);
- `copia`: `shutil.copytree` (copias del expediente y de las instantáneas);
- `almacen`: consulta, verificación y publicación de instantáneas reutilizables.

El tiempo es exclusivo: lo que se mide dentro de otra categoría se descuenta de ella, de modo que nada se
cuenta dos veces. `resto` es el tiempo de pared de cada clase menos todas las categorías.
"""
from __future__ import annotations

import contextlib
import functools
import json
import os
import time
from collections import defaultdict

CATEGORIAS = ("pysd", "validacion", "contratos", "persistencia", "apertura", "adjudicacion", "copia", "almacen")


class Medidor:
    def __init__(self):
        self.pila = []
        self.ambito = "(sesión)"
        self.totales = defaultdict(lambda: defaultdict(float))
        self.llamadas = defaultdict(lambda: defaultdict(int))
        self.pared = defaultdict(float)

    @contextlib.contextmanager
    def medir(self, categoria):
        marco = [categoria, time.perf_counter(), 0.0]
        self.pila.append(marco)
        try:
            yield
        finally:
            self.pila.pop()
            transcurrido = time.perf_counter() - marco[1]
            self.totales[self.ambito][categoria] += transcurrido - marco[2]
            self.llamadas[self.ambito][categoria] += 1
            if self.pila:
                self.pila[-1][2] += transcurrido

    def envolver(self, funcion, categoria):
        @functools.wraps(funcion)
        def envoltura(*a, **k):
            with self.medir(categoria):
                return funcion(*a, **k)
        envoltura.__medicion_original__ = funcion
        return envoltura

    def informe(self) -> dict:
        clases = {}
        for ambito in sorted(set(self.pared) | set(self.totales)):
            cats = {c: round(self.totales[ambito].get(c, 0.0), 3) for c in CATEGORIAS}
            pared = round(self.pared.get(ambito, 0.0), 3)
            clases[ambito] = {"pared_s": pared, "categorias_s": cats, "resto_s": round(pared - sum(cats.values()), 3),
                              "llamadas": dict(self.llamadas[ambito])}
        total = {c: round(sum(v["categorias_s"][c] for v in clases.values()), 3) for c in CATEGORIAS}
        return {"formato": "buffalo-lab/medicion 1", "clases": clases, "total_categorias_s": total,
                "total_pared_s": round(sum(v["pared_s"] for v in clases.values()), 3)}


MEDIDOR: Medidor | None = None
_PARCHES = []


def medir(categoria):
    """Contexto de medición para los ayudantes de prueba; no hace nada si la medición no está activa."""
    return MEDIDOR.medir(categoria) if MEDIDOR is not None else contextlib.nullcontext()


def _parchear(objeto, atributo, categoria):
    original = getattr(objeto, atributo)
    if isinstance(original, classmethod):  # pragma: no cover
        raise TypeError(atributo)
    _PARCHES.append((objeto, atributo, objeto.__dict__.get(atributo, original)))
    envuelto = MEDIDOR.envolver(original, categoria)
    if isinstance(objeto.__dict__.get(atributo), classmethod):
        envuelto = classmethod(MEDIDOR.envolver(objeto.__dict__[atributo].__func__, categoria))
    setattr(objeto, atributo, envuelto)


def activar() -> bool:
    global MEDIDOR
    if not os.environ.get("BUFFALO_MEDICION") or MEDIDOR is not None:
        return False
    MEDIDOR = Medidor()
    import shutil
    from buffalo_lab import adjudicacion, registro
    _parchear(shutil, "copytree", "copia")
    _parchear(registro, "validar", "validacion")
    _parchear(registro.Registro, "_contratos_entrada", "contratos")
    _parchear(registro.Registro, "_escribir", "persistencia")
    _parchear(registro.Registro, "abrir", "apertura")
    _parchear(adjudicacion, "adjudicar", "adjudicacion")
    try:
        import pysd
        from pysd.py_backend.model import Model
        _parchear(pysd, "read_vensim", "pysd")
        _parchear(Model, "run", "pysd")
    except ImportError:  # pragma: no cover
        pass
    return True


def desactivar() -> None:
    global MEDIDOR
    if MEDIDOR is None:
        return
    for objeto, atributo, original in reversed(_PARCHES):
        setattr(objeto, atributo, original)
    _PARCHES.clear()
    ruta = os.environ["BUFFALO_MEDICION"]
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(MEDIDOR.informe(), f, ensure_ascii=False, indent=1)
    MEDIDOR = None
