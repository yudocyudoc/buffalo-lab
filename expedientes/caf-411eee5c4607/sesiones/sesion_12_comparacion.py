"""Sesión 12 · Comparación de intervenciones y métricas sobre las corridas registradas de plan-e2 (solo lectura).

No registra nada en el expediente: deriva separación, amplitud, sensibilidad a la holgura y a los perfiles y costo
de las envolventes y corridas ya registradas por SPEC-006.
"""
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, DIRECTORIO  # noqa: E402
from buffalo_lab import analisis  # noqa: E402
from buffalo_lab.contrato import MENU  # noqa: E402
from buffalo_lab.ejecutor import Almacen, resultados_de  # noqa: E402
from buffalo_lab.registro import Registro  # noqa: E402

METRICAS = {"entregados_total": "Delta entregados total", "pendientes_final": "Delta pendientes final",
            "pendientes_maximo": "Delta pendientes maximo"}


def main():
    reg = Registro.abrir(DIRECTORIO)
    plan_ref = f"plan-e2@{reg.historial('plan-e2')[-1]['version']}"
    datos = analisis.datos_de_plan(reg.vista(), Almacen(reg.directorio), reg.elemento(plan_ref))
    corr = analisis.corridas_del_plan(reg, plan_ref)
    filas = {(f["intervencion"], f["metrica"]): f for f in analisis.tabla(reg, plan_ref)}
    hip_de = {m: c["hipotesis_ref"] for m, c in datos["modelos"].items()}
    valores = {}  # (intervencion, metrica, hipotesis) -> [(holgura, jornada, delta)]
    espejo = []
    for e in datos["escenarios"]:
        if e["tipo"] != "prediccion":
            continue
        s = resultados_de(reg, corr[e["id"]])["salidas"]
        h = next(v for k, v in e["parametros"].items() if k.startswith("Holgura"))
        j = e["series"]["Aceptados"]["jornada"]
        for met, var in METRICAS.items():
            valores.setdefault((e["intervencion"], met, hip_de[e["modelo_ref"]]), []).append((h, j, s[var][-1]))
        espejo.append(s["Delta entregados total"][-1] + s["Delta pendientes final"][-1])
    print("Δentregados_total + Δpendientes_final en las 80 corridas de predicción:", sorted(set(espejo)))
    resumen = []
    for (cod, met), f in sorted(filas.items(), key=lambda kv: (list(MENU).index(kv[0][0]), list(METRICAS).index(kv[0][1]))):
        hips = sorted(f["envolventes"])
        envs = {h: (f["envolventes"][h]["minimo"], f["envolventes"][h]["maximo"]) for h in hips}
        a, b = envs[hips[0]], envs[hips[1]]
        brecha = max(b[0] - a[1], a[0] - b[1])  # > 0 si están separadas
        por_h = {h: {hol: (min(d for hh, _, d in valores[(cod, met, h)] if hh == hol), max(d for hh, _, d in valores[(cod, met, h)] if hh == hol))
                     for hol in (1, 2)} for h in hips}
        por_j = {h: max(max(d for hh, _, d in valores[(cod, met, h)] if hh == hol) - min(d for hh, _, d in valores[(cod, met, h)] if hh == hol)
                        for hol in (1, 2)) for h in hips}
        fila = {"intervencion": cod, "metrica": met, "costo": f["costo"], "separadas": f["separadas"], "brecha": brecha,
                "envolventes": envs, "amplitud": {h: envs[h][1] - envs[h][0] for h in hips},
                "por_holgura": por_h, "amplitud_por_perfiles_con_holgura_fija": por_j}
        resumen.append(fila)
        print(f"{cod} (costo {f['costo']}) {met}: " + "; ".join(f"{h} {envs[h]} amplitud {fila['amplitud'][h]:g}" for h in hips)
              + f" | separadas {f['separadas']} brecha {brecha:g}")
        for h in hips:
            print(f"     {h}: holgura 1 {por_h[h][1]}, holgura 2 {por_h[h][2]}; amplitud por perfiles con holgura fija ≤ {por_j[h]:g}")
    (CASO / "sesiones" / "sesion_12_comparacion.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
