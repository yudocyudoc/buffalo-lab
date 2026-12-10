"""PR 5.1 de T0/T1 · controles de la propia infraestructura de reutilización (no forman parte de la batería).

Uso: python tests/mutaciones/comprobar_infraestructura.py [manifiesto ...]

1. La vigilancia de consumidores salta si una función consumidora se ejecuta, y no salta con una productora.
2. La huella del código no cambia al mutar el cuerpo de una consumidora y sí al mutar una productora, una
   constante de módulo o un archivo de las pruebas.
3. El almacén rechaza una instantánea alterada después de publicarse y unos datos con rutas temporales.
4. Para cada mutación de los manifiestos dados, indica si conserva la clave (reutiliza) o la invalida.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from tests import instantaneas  # noqa: E402


def control(nombre, condicion):
    print(("OK    " if condicion else "FALLO ") + nombre)
    return bool(condicion)


def main(manifiestos) -> int:
    ok = True
    from buffalo_lab import diagnostico

    # 1. vigilancia
    try:
        with instantaneas.vigilar_consumidores():
            try:
                diagnostico.indicadores([])
            except Exception:  # noqa: BLE001 - basta con que empiece a ejecutarse
                pass
        saltó = False
    except instantaneas.ConsumidorEjecutado:
        saltó = True
    ok &= control("la vigilancia salta con una consumidora (diagnostico.indicadores)", saltó)
    try:
        with instantaneas.vigilar_consumidores():
            diagnostico.es_plan_diagnostico({})
        ok &= control("la vigilancia no salta con una productora (diagnostico.es_plan_diagnostico)", True)
    except instantaneas.ConsumidorEjecutado:
        ok &= control("la vigilancia no salta con una productora", False)

    # 2. huella del código
    with tempfile.TemporaryDirectory() as tmp:
        copia = Path(tmp) / "repo"
        shutil.copytree(RAIZ, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", "oraculo", "expedientes"))
        base = instantaneas.huella_codigo(copia)
        d = copia / "buffalo_lab" / "diagnostico.py"
        original = d.read_text(encoding="utf-8")

        def con(texto_viejo, texto_nuevo, ruta=d, texto=None):
            t = (texto or original) if ruta == d else ruta.read_text(encoding="utf-8")
            assert t.count(texto_viejo) == 1, texto_viejo
            previo = ruta.read_text(encoding="utf-8")
            ruta.write_text(t.replace(texto_viejo, texto_nuevo), encoding="utf-8")
            h = instantaneas.huella_codigo(copia)
            ruta.write_text(previo, encoding="utf-8")
            return h

        ok &= control("consumidora mutada (resumen_realizaciones) conserva la huella",
                      con("def resumen_realizaciones(m: dict) -> dict:\n",
                          "def resumen_realizaciones(m: dict) -> dict:\n    pass\n") == base)
        ok &= control("productora mutada (validar_plan_diagnostico) cambia la huella",
                      con("def validar_plan_diagnostico(", "def validar_plan_diagnostico_(") != base)
        ok &= control("constante de módulo mutada (MAX_COMBINACIONES) cambia la huella",
                      con("MAX_COMBINACIONES = 64", "MAX_COMBINACIONES = 65") != base)
        prueba = copia / "tests" / "test_diagnostico.py"
        ok &= control("prueba de construcción mutada cambia la huella",
                      con("class BaseDiag(Base):", "class BaseDiag(Base):  # x", ruta=prueba) != base)

    # 3. almacén
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["BUFFALO_INSTANTANEAS"] = str(Path(tmp) / "almacen")
        os.environ["BUFFALO_INSTANTANEAS_MODO"] = "escritura"

        def construir(destino):
            destino.mkdir(parents=True)
            (destino / "a.json").write_text("{}", encoding="utf-8")
            return {"x": (1, 2)}

        reg, datos = instantaneas.obtener("control", "h", construir, Path(tmp) / "t1")
        ok &= control("publicación y lectura de una instantánea", datos == {"x": (1, 2)} and (reg / "a.json").exists())
        ok &= control("archivos publicados en solo lectura", (reg / "a.json").stat().st_mode & 0o222 == 0)
        instantaneas._VERIFICADAS.clear()
        (reg / "a.json").chmod(0o644)
        (reg / "a.json").write_text('{"alterado": true}', encoding="utf-8")
        try:
            instantaneas.obtener("control", "h", construir, Path(tmp) / "t2")
            ok &= control("instantánea alterada rechazada", False)
        except AssertionError:
            ok &= control("instantánea alterada rechazada", True)
        try:
            instantaneas.obtener("control-ruta", "h", lambda d: (construir(d), {"ruta": str(d)})[1], Path(tmp) / "t3")
            ok &= control("datos con rutas temporales rechazados", False)
        except AssertionError:
            ok &= control("datos con rutas temporales rechazados", True)
        del os.environ["BUFFALO_INSTANTANEAS"], os.environ["BUFFALO_INSTANTANEAS_MODO"]

    # 4. mutaciones que reutilizan (sobre una copia: el repositorio no se toca)
    tmp4 = tempfile.mkdtemp()
    copia = Path(tmp4) / "repo"
    for rel in ("buffalo_lab", "schema", "tests", "scripts"):
        if (RAIZ / rel).exists():
            shutil.copytree(RAIZ / rel, copia / rel, ignore=shutil.ignore_patterns("__pycache__"))
    base = instantaneas.huella_codigo(copia)
    for ruta in manifiestos:
        man = json.loads(Path(ruta).read_text(encoding="utf-8"))
        reutilizan, invalidan, no_aplican = [], [], []
        for mut in man["mutaciones"]:
            p = copia / mut["archivo"]
            texto = p.read_text(encoding="utf-8")
            unica = man["ocurrencias"] == "unica"
            if any(s["original"] is not None and (texto.count(s["original"]) == 0 or unica and texto.count(s["original"]) != 1)
                   for s in mut["sustituciones"]):
                no_aplican.append(mut["nombre"])
                continue
            nuevo = texto
            for s in mut["sustituciones"]:
                nuevo = nuevo + s["sustitucion"] if s["original"] is None else nuevo.replace(s["original"], s["sustitucion"], 1)
            p.write_text(nuevo, encoding="utf-8")
            try:
                (reutilizan if instantaneas.huella_codigo(copia) == base else invalidan).append(mut["nombre"])
            finally:
                p.write_text(texto, encoding="utf-8")
        print(f"{Path(ruta).name}: {len(reutilizan)} conservan la clave, {len(invalidan)} la invalidan, "
              f"{len(no_aplican)} no aplicables {no_aplican}")
        for n in reutilizan:
            print(f"    reutiliza: {n}")
    shutil.rmtree(tmp4, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
