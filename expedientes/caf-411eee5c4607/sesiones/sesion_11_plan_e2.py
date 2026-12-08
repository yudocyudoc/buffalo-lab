"""Sesión 11 · plan-e2: registro, 100 corridas, contraste de E2 (dentro de la muestra), envolventes y tabla.

Autorización explícita del investigador (7 de diciembre de 2026, 23:28): «Autorizado registrar plan-e2 conforme al
borrador del commit cb5ef2d y ejecutar sus 100 corridas.» No se registran predicciones experimentales definitivas,
no se genera solicitud.json y no se solicita E4.
"""
import json
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, DIRECTORIO, LLM, abrir  # noqa: E402
from sesion_05_plan import tamano  # noqa: E402
from buffalo_lab import analisis  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import Almacen, Ejecutor  # noqa: E402


def main():
    t0 = time.time()
    certificado = bateria.ejecutar()
    print("Batería:", certificado["resultado"], flush=True)
    reg = abrir(certificado)
    datos = json.loads((CASO / "propuestas" / "plan_e2.json").read_text(encoding="utf-8"))
    borrador = json.loads((CASO / "propuestas" / "plan_e2_decision.json").read_text(encoding="utf-8"))
    if not reg.historial("plan-e2"):
        sha = Almacen(reg.directorio).guardar(json.dumps(datos, sort_keys=True).encode())
        plan = {"id": "plan-e2", "tipo": "decision", "motivo": "Plan condicionado a E2, formulado por la función LLM y revisado por el investigador",
                "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": sorted(borrador["derivado_de"])},
                              "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                "contenido": {"clase": "avance", "enunciado": borrador["enunciado"], "justificacion": borrador["justificacion"],
                              "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}}}
        recibo = reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-11-plan", [plan])
        print("Plan:", recibo["resultado"], [e["ref"] for e in recibo["elementos"]], recibo["diagnosticos"], flush=True)
        if recibo["resultado"] != "registrado":
            sys.exit(1)
    plan_ref = f"plan-e2@{reg.historial('plan-e2')[-1]['version']}"
    disco0, t_corr = tamano(DIRECTORIO), time.time()
    fallos = analisis.correr_plan(reg, Ejecutor(reg, certificado=certificado), plan_ref)
    hechas = analisis.corridas_del_plan(reg, plan_ref)
    dur = time.time() - t_corr
    print(f"Corridas: {len(hechas)}/{len(datos['escenarios'])}; rechazadas {len(fallos)}; {dur:.0f} s", flush=True)

    # Contraste de E2: reproducción dentro de la muestra (los supuestos de capacidad derivan de E2).
    contraste = analisis.contrastar(reg, plan_ref, "fuente-e2-flujo@1", fallos)
    print("Contraste:", contraste["resultado"], contraste["diagnosticos"], flush=True)
    evals = {}
    for e in contraste["elementos"]:
        c = reg.elemento(e["ref"])["contenido"]
        evals[c["hipotesis_ref"]] = {"ref": e["ref"], "estado": c["estado"], "discriminante": c["discriminante"], "nota": c["nota"]}
        print(f"  {e['ref']}: {c['hipotesis_ref']} {c['estado']} discriminante={c['discriminante']}\n    nota: {c['nota']}", flush=True)

    # Envolventes (SPEC-006 R06) y tabla (R08).
    env = analisis.envolventes(reg, plan_ref)
    print("Envolventes:", env["recibo"]["resultado"] if env["recibo"] else None, "| omitidas:", env["omitidas"], flush=True)
    filas = analisis.tabla(reg, plan_ref)
    uso = resource.getrusage(resource.RUSAGE_SELF)
    salida = {"plan_ref": plan_ref, "escenarios": len(datos["escenarios"]), "registradas": len(hechas), "rechazadas": len(fallos),
              "diagnosticos": fallos, "duracion_corridas_s": round(dur, 1), "duracion_total_s": round(time.time() - t0, 1),
              "cpu_usuario_s": round(uso.ru_utime, 1), "memoria_maxima_mb": round(uso.ru_maxrss / 1024, 1),
              "disco_antes_mb": round(disco0 / 1e6, 2), "disco_despues_mb": round(tamano(DIRECTORIO) / 1e6, 2),
              "contraste_e2": evals, "envolventes_registradas": [e["ref"] for e in env["recibo"]["elementos"]] if env["recibo"] else [],
              "omitidas": env["omitidas"], "tabla": filas, "revision": reg.revision}
    (CASO / "sesiones" / "sesion_11_resultado.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in salida.items() if k not in ("tabla", "contraste_e2", "envolventes_registradas")}, ensure_ascii=False, indent=1), flush=True)
    for f in filas:
        print(f"  {f['intervencion']} (costo {f['costo']}) {f['metrica']}: " +
              "; ".join(f"{h} [{e['minimo']:g}, {e['maximo']:g}]" for h, e in sorted(f["envolventes"].items())) +
              f" | separadas={f['separadas']}", flush=True)


if __name__ == "__main__":
    main()
