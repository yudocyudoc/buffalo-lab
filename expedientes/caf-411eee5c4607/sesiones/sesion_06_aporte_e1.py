"""Sesión 6 · Equivalencia 6/20, aporte informativo de E1 (SPEC-006 R03) y necesidad de información.

Autorización explícita del investigador (22:25): registrar las evaluaciones de aporte de E1 mediante SPEC-006 R03
y formular y registrar la necesidad de información adicional derivada de ellas. La necesidad la formula la función
LLM; su confirmación corresponde al investigador y no se registra aquí.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, LLM, abrir  # noqa: E402
from buffalo_lab import analisis  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import resultados_de  # noqa: E402

OBSERVABLES = ("Entregados ref", "Entregados int", "Pendientes ref", "Pendientes int",
               "Delta entregados total", "Delta pendientes final", "Delta pendientes maximo")


def main():
    reg = abrir(bateria.ejecutar())
    plan_ref = f"plan-e1@{reg.historial('plan-e1')[-1]['version']}"
    datos = analisis.datos_de_plan(reg.vista(), None or __import__("buffalo_lab.ejecutor", fromlist=["Almacen"]).Almacen(reg.directorio),
                                   reg.elemento(plan_ref))
    corridas = analisis.corridas_del_plan(reg, plan_ref)

    # 1. Equivalencia de trayectorias con capacidad 6 y 20.
    def clave(e, cap):
        params = dict(e["parametros"])
        nombre = next(n for n in params if n.startswith("Capacidad "))
        if params[nombre] != cap:
            return None
        params.pop(nombre)
        return (e["tipo"], e["modelo_ref"], json.dumps(params, sort_keys=True), json.dumps(e["series"], sort_keys=True), e["intervencion"])
    seis = {clave(e, 6): e for e in datos["escenarios"] if clave(e, 6)}
    veinte = {clave(e, 20): e for e in datos["escenarios"] if clave(e, 20)}
    pares, distintos, faltan = 0, [], []
    for k, e6 in seis.items():
        e20 = veinte.get(k)
        if e20 is None or e6["id"] not in corridas or e20["id"] not in corridas:
            faltan.append(k)
            continue
        s6, s20 = resultados_de(reg, corridas[e6["id"]])["salidas"], resultados_de(reg, corridas[e20["id"]])["salidas"]
        pares += 1
        if any(s6[o] != s20[o] for o in OBSERVABLES):
            distintos.append((e6["id"], e20["id"]))
    equivalencia = {"pares_comparados": pares, "pares_distintos": distintos, "pares_sin_corridas": len(faltan),
                    "variables_comparadas": list(OBSERVABLES)}
    print("Equivalencia 6/20:", json.dumps(equivalencia, ensure_ascii=False))

    # 2. Aporte informativo de E1 (SPEC-006 R03).
    if not reg.historial(analisis._id_seguro("eval", "plan-e1", "fuente-e1-pos", "hip-maq")):
        r = analisis.aporte(reg, plan_ref, "fuente-e1-pos@1")
        recibo = r["recibo"]
        print("Aporte de E1:", r["distinguen"], recibo["resultado"] if recibo else None, recibo["diagnosticos"] if recibo else None)
        evals = [e["ref"] for e in recibo["elementos"]] if recibo else []
    else:
        evals = [f"{x['id']}@{x['version']}" for x in reg.vigentes("evaluacion_hipotesis")
                 if "fuente-e1-pos@1" in x["contenido"].get("base_refs", [])]
    for ref in evals:
        c = reg.elemento(ref)["contenido"]
        print(f"  {ref}: {c['hipotesis_ref']} {c['estado']} discriminante={c['discriminante']} | {c['nota']}")

    # 3. Necesidad de información (formulada por la función LLM; pendiente de confirmación del investigador).
    if not reg.historial("dec-necesidad-e2"):
        necesidad = {"id": "dec-necesidad-e2", "tipo": "decision", "motivo": "Necesidad de información derivada de las evaluaciones de E1",
                     "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": sorted(evals)},
                                   "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                     "contenido": {"clase": "avance",
                                   "enunciado": ("Faltan observaciones del flujo de servicio (pedidos entregados por minuto) y de la cola "
                                                 "(pedidos pendientes al cierre de cada minuto) en las mismas jornadas de E1."),
                                   "justificacion": ("Las evaluaciones de E1 por SPEC-006 R03 son «insuficiente» para MAQ y para PER: su único "
                                                     "observable de conteo, pedidos_aceptados, corresponde a la entrada que reciben por igual "
                                                     "ambos modelos, de modo que ningún escenario del plan puede contrastarse con E1. Sin "
                                                     "observaciones del servicio o de la cola no se puede acotar la capacidad limitante ni "
                                                     "comparar las hipótesis con lo observado. El contrato ofrece esas observaciones en E2 "
                                                     "(entregados y pendientes_fin). Esta necesidad no presupone que E2 baste para distinguir "
                                                     "las hipótesis; eso lo establecerá el contraste."),
                                   "afecta_refs": ["hip-maq@2", "hip-per@2"]}}
        recibo = reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-06-necesidad", [necesidad])
        print("Necesidad:", recibo["resultado"], [e["ref"] for e in recibo["elementos"]], recibo["diagnosticos"])
    (CASO / "sesiones" / "sesion_06_resultado.json").write_text(
        json.dumps({"equivalencia_6_20": equivalencia, "evaluaciones_e1": evals, "revision": reg.revision}, ensure_ascii=False, indent=1),
        encoding="utf-8")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
