"""La forma en que contesta toda pieza. Si algo falta aquí, el orquestador no acepta la respuesta."""
import hashlib
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .cruces import EXISTE

RAIZ = Path(__file__).resolve().parent.parent
USADA = "usada"
QUIEN = ("dueño", "medir", "probar", "negocio")     # quién tiene un dato que falta: el dueño, una medición, una prueba o un registro que no existe


class Incompleta(Exception):
    """La pieza no dijo algo que está obligada a decir."""


@dataclass
class Respuesta:
    pieza: str
    pudo: bool
    resumen: str                                        # una frase; si no pudo, por qué
    periodo: list                                       # [desde, hasta] de los registros usados
    fuentes: dict                                       # {tabla: "usada" o el motivo de no usarla}, para todas las del inventario
    descuenta: list = field(default_factory=list)       # de qué se separó el resultado: día de la semana, lluvia...
    no_descuenta: list = field(default_factory=list)
    datos: dict = field(default_factory=dict)
    evaluo: dict = field(default_factory=dict)          # {acción: lo que se calculó de ella}
    propone: list = field(default_factory=list)
    desaconseja: list = field(default_factory=list)
    falta: list = field(default_factory=list)           # [{"dato", "quien", "para", "critico", "acciones"}]
    azar: dict = field(default_factory=dict)            # {"semilla", "repeticiones"}
    version: dict = field(default_factory=dict)
    segundos: float = 0.0

    def a_dict(self):
        return asdict(self)


def version(*archivos):
    """Commit y huella del código que contestó. Con cambios sin guardar, el commit solo no basta y se dice."""
    git = lambda *a: subprocess.run(["git", "-C", str(RAIZ), *a], capture_output=True, text=True).stdout.strip()
    h = hashlib.sha256()
    todos = []
    for a in archivos:
        a = RAIZ / a
        todos += sorted(a.rglob("*.py")) if a.is_dir() else [a]
    for a in todos:
        h.update(a.read_bytes())
    return {"commit": git("rev-parse", "HEAD")[:12] or None, "sin_guardar": bool(git("status", "--porcelain", "--", *map(str, archivos))),
            "codigo": h.hexdigest()[:16], "archivos": len(todos)}


def revisa(r, inventario):
    """Lanza Incompleta si la respuesta calla algo. `inventario`: las tablas que existen."""
    mal = []
    callo = [t for t in inventario if not r.fuentes.get(t)]
    if callo:
        mal.append(f"no dice qué hizo con {', '.join(callo)}")
    sobra = [t for t, q in r.fuentes.items() if q == USADA and t not in inventario]
    if sobra:
        mal.append(f"dice que usó {', '.join(sobra)}, que no existe")
    for f in r.falta:
        if f.get("quien") not in QUIEN or not f.get("para") or "critico" not in f:
            mal.append(f"falta incompleta: {f}")
        esta = f.get("dato") if f.get("dato") in inventario else EXISTE.get(f.get("dato"), ("",))[0]
        if esta in inventario:
            mal.append(f"pide «{f['dato']}», que ya está en {esta}")
    for a in [*r.propone, *r.desaconseja]:
        if a not in r.evaluo:
            mal.append(f"opina de «{a}» sin haberla evaluado")
    if r.pudo:
        if not r.periodo or len(r.periodo) != 2:
            mal.append("no dice qué periodo usó")
        if not {"semilla", "repeticiones"} <= set(r.azar):
            mal.append("no dice semilla ni repeticiones")
    if not r.version.get("codigo"):
        mal.append("no dice con qué código contestó")
    if not r.resumen:
        mal.append("no trae resumen")
    if mal:
        raise Incompleta(f"{r.pieza}: " + "; ".join(mal))
    return r
