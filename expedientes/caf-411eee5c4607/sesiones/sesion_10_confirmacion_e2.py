"""Sesión 10 · Confirmación de las propuestas derivadas de E2 en orden de dependencias.

Autorización explícita del investigador (7 de diciembre de 2026, 23:20): «Autorizado confirmar los cinco elementos
propuestos en la revisión 748, siguiendo el orden de sus dependencias», con actualización de referencias a las
versiones confirmadas. Las actualizaciones las propone la función LLM (autora original) y las confirma la persona.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import abrir  # noqa: E402
from sesion_03_confirmacion_paso2 import confirmar, nueva_version, vigente  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402


def main():
    reg = abrir(bateria.ejecutar())
    # 1. Análisis complementario.
    analisis = confirmar(reg, "analisis-compatibilidad-e2")
    # 2. Supuestos calibrados: referencia al análisis confirmado y confirmación.
    sup = {}
    for eid in ("sup-maq-capacidad-maquina", "sup-per-capacidad-personal"):
        el, ref = vigente(reg, eid)
        if analisis not in el["atributos"]["procedencia"]["derivado_de"] and reg.admision(ref) != "admitido":
            def cambiar(n):
                n["motivo"] = "Cita la versión confirmada del análisis complementario"
                n["atributos"]["procedencia"]["derivado_de"] = sorted(
                    analisis if r.startswith("analisis-compatibilidad-e2@") else r for r in n["atributos"]["procedencia"]["derivado_de"])
            nueva_version(reg, eid, cambiar, f"sesion-10-version-{eid}")
        sup[eid] = confirmar(reg, eid)
    # 3. Modelos: referencias a los supuestos confirmados, compuertas de nuevo y confirmación.
    for mid, propio in (("mod-maq", "sup-maq-capacidad-maquina"), ("mod-per", "sup-per-capacidad-personal")):
        el, ref = vigente(reg, mid)
        if sup[propio] not in el["contenido"]["supuesto_refs"] and reg.admision(ref) != "admitido":
            def cambiar(n, propio=propio):
                n["motivo"] = "Cita el supuesto calibrado confirmado; ecuaciones sin cambios"
                n["contenido"]["supuesto_refs"] = [sup[propio] if x.startswith(propio + "@") else x for x in n["contenido"]["supuesto_refs"]]
            nueva_version(reg, mid, cambiar, f"sesion-10-version-{mid}")
        confirmar(reg, mid)
    for ref in [f"{e}@{reg.historial(e)[-1]['version']}" for e in ("analisis-compatibilidad-e2", "sup-maq-capacidad-maquina",
                                                                  "sup-per-capacidad-personal", "mod-maq", "mod-per")]:
        el = reg.elemento(ref)
        v = {x["verificador"]: x["resultado"] for x in el["admision"]["verificaciones"]}
        lims = sorted({l["limitacion"] for l in reg.limitaciones(ref)["limitaciones"]})
        print(f"{ref}: {reg.admision(ref)} | autor de la v1: {reg.historial(ref.split('@')[0])[0]['autor']['clase']} | {v} | limitaciones {lims}")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
