"""Sesión 9 · Registro de las propuestas derivadas de E2 como formulaciones de la función LLM.

Autorización explícita del investigador (7 de diciembre de 2026, 23:01): «Autorizado registrar las propuestas de
revisión derivadas de E2 como formulaciones de la función LLM.» No se confirma nada ni se registra plan-e2:
sus referencias se actualizarán después de las confirmaciones (precisión 3).
"""
import copy
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, LLM, abrir  # noqa: E402
from sesion_02b_paso2 import informar  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import Almacen  # noqa: E402

EVALS = ["eval-plan-e1-fuente-e2-flujo-hip-maq@1", "eval-plan-e1-fuente-e2-flujo-hip-per@1"]


def main():
    reg = abrir(bateria.ejecutar())
    almacen = Almacen(reg.directorio)

    # 1. Análisis complementario como artefacto derivado (precisiones 1 y 2).
    if not reg.historial("analisis-compatibilidad-e2"):
        res = json.loads((CASO / "sesiones" / "sesion_08_resultado.json").read_text(encoding="utf-8"))
        res["naturaleza"] = ("Análisis complementario de la función LLM, calculado con el criterio de SPEC-006 R04 (desviación máxima "
                             "con flujo en t y estado en t+1, tolerancia 0) sobre las corridas de plan-e1@1; no es una salida nativa "
                             "de SPEC-006 R04 (limitación L1).")
        res["procedimiento"] = "expedientes/caf-411eee5c4607/sesiones/sesion_08_e2.py"
        res["reduccion"] = {"combinaciones": "28 → 4 (85,7 %)",
                            "bits_combinaciones_enumeradas": round(math.log2(28 / 4), 3),
                            "bits_descontando_equivalencia_6_20": round(math.log2(24 / 4), 3),
                            "nota": ("Logaritmo del número de combinaciones enumeradas; al descontar la equivalencia de comportamiento "
                                     "entre capacidad 6 y 20 quedan 24 comportamientos distintos. No es una entropía probabilística.")}
        contenido = json.dumps(res, ensure_ascii=False, sort_keys=True, indent=1).encode("utf-8")
        sha = almacen.guardar(contenido)
        fuente = {"id": "analisis-compatibilidad-e2", "tipo": "fuente", "motivo": "Análisis complementario del contraste de E2",
                  "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": sorted(["fuente-e2-flujo@1", "plan-e1@1"] + EVALS)},
                                "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                  "contenido": {"clase": "registro", "titulo": "Combinaciones compatibles con E2 (análisis complementario)",
                                "cobertura": ("Análisis complementario derivado del expediente; no es una salida nativa de SPEC-006 R04 "
                                              "ni una entrega del custodio."),
                                "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}}}
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-09-analisis", [fuente]), "Análisis complementario")

    # 2. Supuestos calibrados dentro de la muestra.
    borr = json.loads((CASO / "propuestas" / "paso_e2_supuestos.json").read_text(encoding="utf-8"))
    nuevos = {}
    for s in borr:
        actual = reg.historial(s["id"])[-1]
        if actual["version"] == 3:
            s = copy.deepcopy(s)
            s["atributos"]["procedencia"]["derivado_de"] = sorted(set(s["atributos"]["procedencia"]["derivado_de"]) | {"analisis-compatibilidad-e2@1"})
            informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, f"sesion-09-{s['id']}", [s]), f"Supuesto calibrado {s['id']}")
        actual = reg.historial(s["id"])[-1]
        nuevos[s["id"]] = f"{s['id']}@{actual['version']}"

    # 3. Modelos v4: mismas ecuaciones, citan el supuesto calibrado.
    for mid, propio in (("mod-maq", "sup-maq-capacidad-maquina"), ("mod-per", "sup-per-capacidad-personal")):
        a = reg.historial(mid)[-1]
        if a["version"] != 3:
            continue
        n = {k: copy.deepcopy(a[k]) for k in ("id", "tipo", "motivo", "atributos", "contenido")}
        n["motivo"] = "Cita el supuesto de capacidad calibrado dentro de la muestra con E2; ecuaciones sin cambios"
        n["contenido"]["supuesto_refs"] = [nuevos[propio] if x.startswith(propio + "@") else x for x in n["contenido"]["supuesto_refs"]]
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, f"sesion-09-{mid}", [n]), f"Modelo {mid}")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
