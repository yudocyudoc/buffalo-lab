"""Sesión 5 · Registro del plan de exploración y ejecución de sus 700 corridas.

Autorización explícita del investigador (7 de diciembre de 2026, 22:25): «Autorizado registrar el plan de
exploración presentado en el commit 4e87c91 y ejecutar sus 700 corridas.» El plan lo formuló la función LLM y
se registra con su canal; sus corridas las registra motor/pysd.
"""
import json
import resource
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, DIRECTORIO, LLM, abrir  # noqa: E402
from buffalo_lab import analisis  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import Almacen, Ejecutor  # noqa: E402

NOTA = (" Las capacidades positivas y enteras y el intervalo [1, 20] siguen siendo supuestos de modelado; la reducción a "
        "1–6 y 20 es una equivalencia de comportamiento condicionada a los perfiles de E1, aceptada por el investigador.")


def tamano(d):
    return sum(f.stat().st_size for f in Path(d).rglob("*") if f.is_file())


def main():
    t0 = time.time()
    certificado = bateria.ejecutar()
    print("Batería:", certificado["resultado"], flush=True)
    reg = abrir(certificado)
    datos = json.loads((CASO / "propuestas" / "plan_e1.json").read_text(encoding="utf-8"))
    borrador = json.loads((CASO / "propuestas" / "plan_e1_decision.json").read_text(encoding="utf-8"))
    if not reg.historial("plan-e1"):
        sha = Almacen(reg.directorio).guardar(json.dumps(datos, sort_keys=True).encode())
        plan = {"id": "plan-e1", "tipo": "decision", "motivo": "Plan de exploración formulado por la función LLM y revisado por el investigador",
                "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": sorted(borrador["derivado_de"])},
                              "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                "contenido": {"clase": "avance", "enunciado": borrador["enunciado"], "justificacion": borrador["justificacion"] + NOTA,
                              "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}}}
        recibo = reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-05-plan", [plan])
        print("Plan:", recibo["resultado"], [e["ref"] for e in recibo["elementos"]], recibo["diagnosticos"], flush=True)
        if recibo["resultado"] != "registrado":
            sys.exit(1)
    plan_ref = f"plan-e1@{reg.historial('plan-e1')[-1]['version']}"
    disco0 = tamano(DIRECTORIO)
    ejecutor = Ejecutor(reg, certificado=certificado)
    escenarios = datos["escenarios"]
    fallos, hechas = {}, set(analisis.corridas_del_plan(reg, plan_ref))
    t_corr = time.time()
    for i in range(0, len(escenarios), 50):
        lote = {e["id"] for e in escenarios[i:i + 50]} - hechas
        fallos.update(analisis.correr_plan(reg, ejecutor, plan_ref, solo=lote))
        hechas = set(analisis.corridas_del_plan(reg, plan_ref))
        print(f"  {len(hechas)}/{len(escenarios)} corridas registradas; {len(fallos)} rechazadas; "
              f"{time.time() - t_corr:.0f} s", flush=True)
    uso = resource.getrusage(resource.RUSAGE_SELF)
    informe = {"plan_ref": plan_ref, "escenarios": len(escenarios), "registradas": len(hechas), "rechazadas": len(fallos),
               "diagnosticos": {k: v for k, v in fallos.items()}, "duracion_corridas_s": round(time.time() - t_corr, 1),
               "duracion_total_s": round(time.time() - t0, 1), "cpu_usuario_s": round(uso.ru_utime, 1),
               "cpu_sistema_s": round(uso.ru_stime, 1), "memoria_maxima_mb": round(uso.ru_maxrss / 1024, 1),
               "disco_expediente_antes_mb": round(disco0 / 1e6, 2), "disco_expediente_despues_mb": round(tamano(DIRECTORIO) / 1e6, 2),
               "revision": reg.revision}
    (CASO / "sesiones" / "sesion_05_resultado.json").write_text(json.dumps(informe, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(informe, ensure_ascii=False, indent=1), flush=True)


if __name__ == "__main__":
    main()
