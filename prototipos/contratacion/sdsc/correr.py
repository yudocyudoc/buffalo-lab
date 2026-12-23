"""Corre una estrategia en una sesión y deja la entrega. Una sesión nueva por estrategia.

    $env:SDSC_CLAVE = "la clave"
    python -m prototipos.contratacion.sdsc.correr http://127.0.0.1:8765 carpeta buffalo     # o regla, o mantener

Escribe cada proyección, con su huella, antes de avanzar. Si se interrumpe, la misma orden sigue donde iba. No abre nada que no
sea esa dirección y no usa ningún modelo de lenguaje.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

from .. import informe
from ..investigar import Investigacion, _limpio, huella
from . import regla
from .adaptador import NegocioSDSC
from .sesion import PerfilIncorrecto, Sesion

ESTRATEGIAS = ("buffalo", "regla", "mantener")


def _guarda(carpeta, nombre, dato):
    (carpeta / nombre).write_text(json.dumps(dato, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _buffalo(caso, carpeta, fija):
    x, k = Investigacion(caso, 0), 1
    x.empezar()
    x.buscar_evidencia()
    x.proyectar()
    while True:
        (carpeta / f"informe_{k}.md").write_text(informe.escribe(x.diario, x.proyeccion, bool(x.plan)), encoding="utf-8")
        if not x.plan:
            break
        fija(x.proyeccion, huella(x.proyeccion))
        x.avanzar()
        k += 1
    d, q = x.decision, next((p for p in reversed(x.diario) if p["paso"] == "quienes_miran"), None)
    hacer = {**informe.HACER, **x.diario[0]["opciones"]}
    # de qué depende la conclusión viaja con ella, no solo en el informe
    revisadas = [{k: v for k, v in p.items() if k != "que_es"} for p in d.get("piezas", [])]
    return d["conclusion"], d["accion"] if d["conclusion"] == "cambiar" else None, x.diario, {
        "depende_de": d.get("depende_de", []), "piezas_revisadas": revisadas, **{k: d[k] for k in ("haria_falta", "lo_distinguiria", "etapas") if d.get(k)},
        "alcanza_para_decidir": d["alcanza_para_decidir"], "explicaciones_en_pie": x.en_pie(), "dejar_puesto_mientras_se_revisa": caso.publicadas.get(d.get("dejar_puesto")),
        "pesos_de_observar": sum(g["pesos"] for g in x.gastos), "evidencia": _evidencia(x.diario),
        "sensibilidad_miran": q and {"en_palabras": "\n".join(informe.quienes_miran(q, hacer)), **{k: v for k, v in q.items() if k != "paso"}}}


def _evidencia(diario):
    """Qué se pidió y para qué sirvió, tomado del diario."""
    out = [{"pedido": "registros de venta", "sirvio": "llegadas que exige cada modelo y comparación por día de la semana"}]
    for d in diario:
        if d["paso"] == "pregunta_al_dueno":
            out.append({"pedido": d["pregunta"], "visto": d["respuesta"], "sirvio": d.get("sirvio", "no se usó: el dueño no lo sabe"), "es": "dicho por el dueño, sin comprobar"})
        elif d["paso"] == "dato_recibido":
            out.append({"pedido": d["que"], "visto": d["visto"], "sirvio": d["sirvio"]})
        elif d["paso"] == "dato_no_disponible":
            out.append({"pedido": d["fuente"], "sirvio": "no se usó: no llegó"})
        elif d["paso"] == "comparacion":
            out.append({"pedido": ("prueba alterna de " if d["era_prueba"] else "aplicar y seguir ") + d["accion"], "visto": d["observado"], "sirvio": {k: q["queda"] for k, q in d["por_rival"].items()}})
    return out


def _regla(caso, carpeta, fija):
    c, a, pasos = regla.investigar(caso, lambda p: fija(p, huella(p)))
    dias = regla.DIAS_CONTAR + (regla.DIAS_APLICAR if any(p["paso"] == "aplicar" and "dias" in p for p in pasos) else 0)
    return c, a, pasos, {"pesos_de_observar": dias * caso.negocio["costo_observar_dia"], "evidencia": pasos,
                         "sensibilidad_miran": "La regla no lo analiza: decide con la fila, los pedidos pendientes y los tickets, y no supone nada sobre quienes no entraron."}


def correr(url, clave, carpeta, estrategia, clase=NegocioSDSC):
    """Devuelve la entrega, que también queda en `entrega.json`."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    caso, proyecciones = clase(Sesion(url, clave, carpeta)), []
    inicio = caso.estado

    def fija(p, marca):
        """La proyección se guarda antes de avanzar, y su huella viaja en la predicción que recibe el servidor."""
        p = _limpio(p)
        nombre = f"proyeccion_{len(proyecciones) + 1}.json"
        if (carpeta / nombre).exists() and json.loads((carpeta / nombre).read_text(encoding="utf-8"))["huella"] != marca:
            raise SystemExit(f"{nombre} ya existe y no coincide con lo que da ahora la investigación. No se avanza.")
        proyecciones.append({"huella": marca, **p})
        _guarda(carpeta, nombre, proyecciones[-1])
        caso.prediccion = f"{nombre}, huella {marca}"
    if caso.faltan:
        conclusion, accion, diario, mas = "falta_evidencia", None, [{"paso": "faltan_datos_del_dueno", "campos": caso.faltan}], {
            "sensibilidad_miran": {"insumos_que_faltan": caso.faltan, "condicion": "una opción conviene si los tickets de más por día, vengan de donde vengan, dejan más margen que su costo"}}
    elif estrategia == "mantener":
        conclusion, accion, diario, mas = "conviene_mantener", None, [], {}
    else:
        conclusion, accion, diario, mas = (_buffalo if estrategia == "buffalo" else _regla)(caso, carpeta, fija)
    e = caso.estado
    entrega = _limpio({
        "estrategia": estrategia, "conclusion": conclusion, "opcion": accion and caso.publicadas[accion], "miran": "desconocido",
        "miran_nota": "No se midió cuántos miran la fila y siguen de largo. No se tomó como cero ni se atribuyó toda la pérdida a los que abandonan.",
        "corte_inicial": inicio["hasta"], "corte_final": e["hasta"], "proyecciones": proyecciones, **mas,
        "gastado": {"puntos": inicio["saldo"] - e["saldo"], "dias_naturales": inicio["dias_restantes"] - e["dias_restantes"], "avances": inicio["cupo"] - e["cupo"]},
        "datos_que_faltan": caso.negocio.get("sin_dato", []), "supuestos_y_avisos": caso.avisos, "version": _version(), "diario": diario})
    _guarda(carpeta, "entrega.json", entrega)
    return entrega


def _version():
    """El commit con que se corrió, para saber que es el congelado."""
    try:
        g = lambda *a: subprocess.run(["git", *a], cwd=Path(__file__).parent, capture_output=True, text=True, check=True).stdout.strip()
        return g("rev-parse", "HEAD") + (" con cambios sin guardar" if g("status", "--porcelain", "--", "..") else "")
    except (OSError, subprocess.CalledProcessError):
        return "desconocida"


def main():
    if len(sys.argv) != 4 or sys.argv[3] not in ESTRATEGIAS or not os.environ.get("SDSC_CLAVE"):
        raise SystemExit(__doc__)
    try:
        e = correr(sys.argv[1], os.environ["SDSC_CLAVE"], sys.argv[2], sys.argv[3])
    except PerfilIncorrecto as error:
        raise SystemExit(f"No se sigue. {error}") from None
    print(e["conclusion"], json.dumps(e["opcion"], ensure_ascii=False), "|", json.dumps(e["gastado"], ensure_ascii=False))


if __name__ == "__main__":
    main()
