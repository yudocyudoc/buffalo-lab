"""Sesión 8 · E2: importación, contraste de reproducción sobre plan-e1@1 y combinaciones compatibles.

Autorización explícita del investigador (7 de diciembre de 2026, 22:55): «Autorizada su importación conforme a
SPEC-005» y «Ejecutar el contraste de reproducción sobre plan-e1@1, utilizando las corridas ya registradas».
SHA-256 declarado por el custodio: 828915a5ff652c312dbd5bd76dc6b422d92507a057de6bfec1b03f7859eebd1f.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, PUBLICO, abrir  # noqa: E402
from buffalo_lab import analisis, mundo  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import Almacen  # noqa: E402

DECLARADO = "828915a5ff652c312dbd5bd76dc6b422d92507a057de6bfec1b03f7859eebd1f"
PLAN = "plan-e1@1"
FUENTE = "fuente-e2-flujo@1"


def main():
    contenido = (CASO / "entregas" / "E2_flujo.csv").read_bytes()
    calculado = hashlib.sha256(contenido).hexdigest()
    print("SHA-256 calculado:", calculado, "| coincide:", calculado == DECLARADO)
    if calculado != DECLARADO:
        sys.exit("El hash no coincide; no se importa")
    reg = abrir(bateria.ejecutar())
    if not reg.historial("fuente-e2-flujo"):
        imp = mundo.Importador(reg, json.loads((PUBLICO / "E0_compromiso.json").read_bytes()))
        try:
            recibo = imp.importar_e2(contenido, {"entregados": "fen-pedidos-entregados@2", "pendientes_fin": "fen-pendientes-cierre@2"})
        except mundo.ErrorDeEntrega as exc:
            print("Entrega rechazada:", exc.diagnosticos)
            raise
        print("Importación de E2:", recibo["resultado"])
        for e in recibo["elementos"]:
            el = reg.elemento(e["ref"])
            print(f"  {e['ref']}: {e['admision']}", {v["verificador"]: v["resultado"] for v in el["admision"]["verificaciones"]})

    # Contraste de reproducción (SPEC-006 R04) con las corridas ya registradas.
    if not reg.historial(analisis._id_seguro("eval", "plan-e1", "fuente-e2-flujo", "hip-maq")):
        recibo = analisis.contrastar(reg, PLAN, FUENTE)
        print("Contraste:", recibo["resultado"], recibo["diagnosticos"])
    evals = {}
    for x in reg.vigentes("evaluacion_hipotesis"):
        if FUENTE in x["contenido"].get("base_refs", []):
            c = x["contenido"]
            evals[c["hipotesis_ref"]] = {"ref": f"{x['id']}@{x['version']}", "estado": c["estado"], "discriminante": c["discriminante"],
                                         "nota": c["nota"]}
            print(f"  {x['id']}@{x['version']}: {c['hipotesis_ref']} {c['estado']} discriminante={c['discriminante']}")
            print(f"    nota: {c['nota']}")

    # Conjunto completo de combinaciones exploradas, con el mismo criterio que R04 para ambas rivales.
    vista, almacen = reg.vista(), Almacen(reg.directorio)
    datos = analisis.datos_de_plan(vista, almacen, reg.elemento(PLAN))
    distinguen, _ = analisis.observables_que_distinguen(vista, datos, FUENTE)
    corridas = analisis.corridas_del_plan(reg, PLAN)
    contrastada = vista.por_clave[FUENTE]
    grupos = {}
    for e in datos["escenarios"]:
        if e["tipo"] != "reproduccion":
            continue
        cfg = datos["modelos"][e["modelo_ref"]]
        base = tuple(sorted((n, e["parametros"][n]) for n in cfg["parametros"]))
        grupos.setdefault((e["modelo_ref"], cfg["hipotesis_ref"], base), []).append(e)
    tabla = []
    for (modelo, hip, base), escenarios in sorted(grupos.items(), key=lambda kv: json.dumps(kv[0])):
        variables = {obs: pm[modelo] for obs, pm in distinguen.items()}
        por_jornada = {}
        for e in escenarios:
            j = e["series"]["Aceptados"]["jornada"]
            por_jornada[j] = analisis._desviacion(reg, almacen, vista, corridas[e["id"]], variables, contrastada, j)
        desv = max(por_jornada.values())
        tabla.append({"modelo": modelo, "hipotesis": hip, "parametros": dict(base), "desviacion_maxima": desv,
                      "desviacion_por_jornada": por_jornada, "reproduce": desv <= datos["tolerancia"] + analisis.TOLERANCIA_NUMERICA})
    (CASO / "sesiones" / "sesion_08_resultado.json").write_text(
        json.dumps({"evaluaciones": evals, "observables_comparados": sorted(distinguen), "combinaciones": tabla, "revision": reg.revision},
                   ensure_ascii=False, indent=1), encoding="utf-8")
    print("Observables comparados:", sorted(distinguen))
    for f in tabla:
        print(f"  {f['hipotesis']} {f['parametros']}: desviación máxima {f['desviacion_maxima']:g} -> {'REPRODUCE' if f['reproduce'] else 'no'}")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
