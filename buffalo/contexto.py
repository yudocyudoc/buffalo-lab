"""Lo que una pieza puede ver: las tablas guardadas, el inventario, lo que dijo el dueño y lo que ya contestaron las demás."""
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from .respuesta import USADA


@dataclass
class Contexto:
    datos: Path
    inventario: dict
    dueno: dict = field(default_factory=dict)
    previas: dict = field(default_factory=dict)          # {pieza: Respuesta}
    limites: dict = field(default_factory=dict)          # repeticiones que se permiten
    abiertas: set = field(default_factory=set)           # tablas que la pieza abrió de verdad

    def tabla(self, nombre):
        if nombre not in self.inventario:
            raise KeyError(nombre)
        self.abiertas.add(nombre)
        texto = {c: str for c in ("ticket_id", "comanda_id", "socio_id", "persona_id", "barista_id", "cajero_id", "hora", "hora_emision", "hora_cierre", "entrada", "salida", "articulo")}
        return pd.read_csv(self.datos / f"{nombre}.csv", dtype=texto)

    def que_hizo(self, motivos):
        """{tabla: usada o motivo} para todo el inventario. Lo usado sale de lo que se abrió, no de lo que la pieza diga."""
        return {t: USADA if t in self.abiertas else motivos.get(t, "") for t in self.inventario}

    def periodo(self):
        return [min(q["desde"] for q in self.inventario.values()), max(q["hasta"] for q in self.inventario.values())]


def pregunta(dato, para, critico=False, acciones=(), quien="dueño"):
    return {"dato": dato, "quien": quien, "para": para, "critico": critico, "acciones": acciones if acciones == "todas" else list(acciones)}
