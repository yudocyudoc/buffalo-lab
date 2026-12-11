"""PR 5.1 de T0/T1 · reutilización entre procesos de las instantáneas de prueba (P2, P3).

Solo infraestructura de pruebas: no cambia el producto ni las expectativas. Desactivada por defecto; la
batería integral en frío (sin `BUFFALO_INSTANTANEAS`) sigue construyéndolo todo y es la referencia (P3).

Variables de entorno:
- `BUFFALO_INSTANTANEAS`: directorio del almacén (fuera del repositorio). Sin ella no se reutiliza nada.
- `BUFFALO_INSTANTANEAS_MODO`: `escritura` (construye y publica lo que falte) o `lectura` (usa lo publicado;
  si falta, construye en local sin publicar). Por defecto, `lectura`.
- `BUFFALO_INSTANTANEAS_EVENTOS`: archivo donde se anotan, una por línea JSON, las consultas al almacén.

Clave (P2). Vincula, en un hash: el SHA de referencia (HEAD), la familia (clase y nombre de la instantánea),
el código productor (todo `buffalo_lab/` salvo las funciones consumidoras de `CONSUMIDORES`), los esquemas,
el código de construcción de las pruebas, los modelos y fixtures, la huella del expediente histórico
extraído de `0ae4aa6` y el entorno (Python, PySD, NumPy, pandas, xarray).

Invalidación híbrida (P2). Regla conservadora por archivo: cualquier cambio en un archivo de `buffalo_lab/`,
`schema/` o de las pruebas cambia la clave. Excepción explícita: las funciones de `CONSUMIDORES`, que solo
leen el registro ya construido (evaluación de E4/E5, indicadores, resúmenes y las invariantes del contrato
sobre adjudicaciones) y se excluyen de la huella de su archivo. Se revisaron a mano sus llamadas y, además,
al publicar una instantánea se vigila con `sys.monitoring` que ninguna se ejecute durante su construcción;
si alguna se ejecuta, la construcción falla en vez de publicar. Ante duda, una función no va en la lista.

Inmutabilidad. Cada instantánea se publica de forma atómica (directorio temporal y `rename`), con sus
archivos en solo lectura y un manifiesto con la huella de su árbol y de sus datos; la primera vez que un
proceso la usa se comprueba esa huella. Las pruebas trabajan siempre sobre copias aisladas.
"""
from __future__ import annotations

import ast
import contextlib
import fcntl
import hashlib
import inspect
import json
import os
import pickle
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FORMATO = "buffalo-lab/instantanea 1"

# Funciones que solo consumen el registro construido. Revisión manual (PR 5.1): ninguna la llama la
# validación, los contratos de entrada de planes, compromisos, fuentes o corridas, el ejecutor ni la
# compuerta de modelos; solo `adjudicacion.adjudicar`/`calcular` y el contrato sobre elementos de tipo
# adjudicación, que no se registran al construir instantáneas.
CONSUMIDORES = {
    "buffalo_lab/diagnostico.py": (
        "limitaciones", "_etiqueta", "_simulado", "evaluar_vector_escenario", "evaluar_modelo",
        "resumen_realizaciones", "rangos4", "nota_modelo", "indicadores", "estado_e4", "evaluar_e4", "nota_e4",
        "evaluar_e5", "agregado_simulado", "fila_delta",
    ),
    "buffalo_lab/adjudicacion.py": (
        "invariantes_adjudicacion", "_corridas_del_plan_en_vista", "_correspondencia_e4", "_invariantes_e4",
        "evaluar_e1", "uso_global", "evaluar_e2", "cobertura", "momento", "comparar_prediccion", "estado_sellado",
        "evaluar_e3", "_nota_e3", "_evaluacion", "calcular", "_calcular_adecuacion", "_contenido",
        "_id_adjudicacion", "adjudicar",
        # PR 6: E5–E7 y atribución; solo los llaman calcular/adjudicar y el contrato sobre adjudicaciones.
        "_registrar_e3", "_bloque_e4", "_vigente", "_comprobar_entradas_identicas", "_comprobar_perfiles_del_plan",
        "evaluar_e7", "evaluar_condiciones", "_txt_predicado", "evaluar_e6", "_calcular_atribucion", "_invariantes_e5_e7",
    ),
}
# Archivos de las pruebas que intervienen en construir instantáneas (código de construcción y fixtures).
PRUEBAS = ("tests/instantaneas.py", "tests/test_diagnostico.py", "tests/test_adjudicacion.py", "tests/test_historico.py",
           "tests/test_atribucion.py")
DIRECTORIOS = ("buffalo_lab", "schema", "tests/fixtures")


def _sha(datos: bytes) -> str:
    return hashlib.sha256(datos).hexdigest()


def _archivos(raiz: Path, rel: str):
    base = raiz / rel
    for p in sorted(base.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and p.suffix != ".pyc":
            yield p.relative_to(raiz).as_posix(), p


def sin_consumidores(fuente: str, nombres) -> str:
    """El archivo sin el cuerpo de las funciones de nivel superior listadas (sus decoradores se conservan).
    Si una función listada no existe, se deja constancia en la huella: el archivo cambió de forma."""
    arbol = ast.parse(fuente)
    lineas = fuente.splitlines(keepends=True)
    tramos, vistos = [], set()
    for nodo in arbol.body:
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef)) and nodo.name in nombres:
            tramos.append((nodo.lineno - 1, nodo.end_lineno, nodo.name))
            vistos.add(nodo.name)
    for ini, fin, nombre in sorted(tramos, reverse=True):
        lineas[ini:fin] = [f"<consumidor {nombre}>\n"]
    faltan = sorted(set(nombres) - vistos)
    return "".join(lineas) + (f"\n<consumidores ausentes {faltan}>\n" if faltan else "")


def huella_codigo(raiz: Path = RAIZ) -> dict:
    """Huella por archivo del código productor, los esquemas, las pruebas de construcción y los fixtures."""
    partes = {}
    for rel in DIRECTORIOS:
        for nombre, p in _archivos(raiz, rel):
            datos = p.read_bytes()
            if nombre in CONSUMIDORES:
                datos = sin_consumidores(datos.decode("utf-8"), CONSUMIDORES[nombre]).encode("utf-8")
            partes[nombre] = _sha(datos)
    for nombre in PRUEBAS:
        partes[nombre] = _sha((raiz / nombre).read_bytes())
    return partes


def _entorno() -> dict:
    versiones = {"python": platform.python_version()}
    for modulo in ("pysd", "numpy", "pandas", "xarray"):
        try:
            versiones[modulo] = __import__(modulo).__version__
        except ImportError:  # pragma: no cover
            versiones[modulo] = None
    return versiones


def _head(raiz: Path) -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=raiz, capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "sin-git"


_HUELLA_PROCESO = None


def huella_proceso() -> dict:
    global _HUELLA_PROCESO
    if _HUELLA_PROCESO is None:
        _HUELLA_PROCESO = {"formato": FORMATO, "head": _head(RAIZ), "codigo": huella_codigo(RAIZ), "entorno": _entorno()}
    return _HUELLA_PROCESO


def clave(familia: str, huella_historico: str) -> str:
    return _sha(json.dumps({**huella_proceso(), "familia": familia, "historico": huella_historico},
                           sort_keys=True).encode())


def huella_arbol(directorio: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(directorio.rglob("*")):
        if p.is_file():
            h.update(p.relative_to(directorio).as_posix().encode() + b"\0" + _sha(p.read_bytes()).encode() + b"\n")
    return h.hexdigest()


def copiar(origen: Path, destino: Path) -> None:
    """Copia aislada y escribible (los archivos del almacén están en solo lectura)."""
    shutil.copytree(origen, destino, copy_function=shutil.copyfile)


# ---------------------------------------------------------------- vigilancia de consumidores

class ConsumidorEjecutado(AssertionError):
    pass


@contextlib.contextmanager
def vigilar_consumidores():
    """Falla si alguna función de CONSUMIDORES se ejecuta dentro del bloque (sys.monitoring, Python ≥ 3.12)."""
    import importlib
    mon = getattr(sys, "monitoring", None)
    if mon is None:  # pragma: no cover
        raise RuntimeError("la reutilización de instantáneas exige sys.monitoring (Python 3.12 o posterior)")
    herramienta = next(i for i in range(6) if mon.get_tool(i) is None)
    ejecutadas = []
    codigos = {}
    for archivo, nombres in CONSUMIDORES.items():
        modulo = importlib.import_module(archivo[:-3].replace("/", "."))
        for n in nombres:
            # inspect.unwrap: la medición (P5) puede haber envuelto la función con functools.wraps
            codigos[inspect.unwrap(getattr(modulo, n)).__code__] = f"{modulo.__name__}.{n}"
    mon.use_tool_id(herramienta, "instantaneas-pr51")
    try:
        mon.register_callback(herramienta, mon.events.PY_START, lambda code, _off: ejecutadas.append(codigos.get(code)))
        for code in codigos:
            mon.set_local_events(herramienta, code, mon.events.PY_START)
        yield ejecutadas
    finally:
        for code in codigos:
            mon.set_local_events(herramienta, code, 0)
        mon.register_callback(herramienta, mon.events.PY_START, None)
        mon.free_tool_id(herramienta)
    if ejecutadas:
        raise ConsumidorEjecutado("funciones consumidoras ejecutadas al construir una instantánea publicable: "
                                  + ", ".join(sorted(set(filter(None, ejecutadas)))))


# ---------------------------------------------------------------- almacén

def activo() -> bool:
    return bool(os.environ.get("BUFFALO_INSTANTANEAS"))


def _evento(**datos) -> None:
    ruta = os.environ.get("BUFFALO_INSTANTANEAS_EVENTOS")
    if ruta:
        with open(ruta, "a", encoding="utf-8") as f:
            f.write(json.dumps(datos, ensure_ascii=False) + "\n")


_VERIFICADAS: dict[str, tuple[Path, object]] = {}


def _cargar(final: Path, k: str):
    if k in _VERIFICADAS:
        return _VERIFICADAS[k]
    man = json.loads((final / "manifiesto.json").read_text(encoding="utf-8"))
    datos_bytes = (final / "datos.pickle").read_bytes()
    if man.get("formato") != FORMATO or man.get("clave") != k:
        raise AssertionError(f"instantánea {final}: manifiesto de otra clave o formato")
    if _sha(datos_bytes) != man["sha_datos"] or huella_arbol(final / "registro") != man["huella_registro"]:
        raise AssertionError(f"instantánea {final}: su contenido no coincide con el manifiesto (inmutabilidad)")
    _VERIFICADAS[k] = (final / "registro", pickle.loads(datos_bytes))
    return _VERIFICADAS[k]


def obtener(familia: str, huella_historico: str, construir, tmp: Path):
    """Devuelve (directorio de registro inmutable, datos) de la familia, o None si el almacén no está activo.
    `construir(destino) -> datos` construye la instantánea en `destino`."""
    raiz = os.environ.get("BUFFALO_INSTANTANEAS")
    if not raiz:
        return None
    escritura = os.environ.get("BUFFALO_INSTANTANEAS_MODO", "lectura") == "escritura"
    raiz = Path(raiz)
    k = clave(familia, huella_historico)
    final = raiz / k
    t0 = time.perf_counter()
    if (final / "manifiesto.json").exists():
        r = _cargar(final, k)
        _evento(familia=familia, clave=k[:16], resultado="acierto", segundos=round(time.perf_counter() - t0, 3))
        return r
    if not escritura:
        _evento(familia=familia, clave=k[:16], resultado="fallo_lectura")
        return None  # se construye en local, sin publicar
    raiz.mkdir(parents=True, exist_ok=True)
    with open(raiz / f"{k}.lock", "w") as cerrojo:
        fcntl.flock(cerrojo, fcntl.LOCK_EX)
        if (final / "manifiesto.json").exists():  # otro proceso la publicó mientras esperábamos
            r = _cargar(final, k)
            _evento(familia=familia, clave=k[:16], resultado="acierto_tras_espera",
                    segundos=round(time.perf_counter() - t0, 3))
            return r
        trabajo = raiz / f".{k}.{os.getpid()}"
        shutil.rmtree(trabajo, ignore_errors=True)
        destino = Path(tmp) / f"pub-{k[:16]}"
        shutil.rmtree(destino, ignore_errors=True)  # restos de una construcción anterior fallida
        with vigilar_consumidores():
            datos = construir(destino)
        datos_bytes = pickle.dumps(datos, protocol=4)
        if str(Path(tmp)).encode() in datos_bytes:
            raise AssertionError(f"los datos de la instantánea {familia} contienen rutas temporales: no es reutilizable")
        trabajo.mkdir()
        shutil.copytree(destino, trabajo / "registro")
        (trabajo / "datos.pickle").write_bytes(datos_bytes)
        (trabajo / "manifiesto.json").write_text(json.dumps({
            "formato": FORMATO, "clave": k, "familia": familia, "huella_registro": huella_arbol(trabajo / "registro"),
            "sha_datos": _sha(datos_bytes), "huella": {**huella_proceso(), "historico": huella_historico}},
            ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
        for p in trabajo.rglob("*"):
            if p.is_file():
                p.chmod(0o444)
        os.rename(trabajo, final)  # publicación atómica
        _evento(familia=familia, clave=k[:16], resultado="publicada", segundos=round(time.perf_counter() - t0, 3))
        return _cargar(final, k)
