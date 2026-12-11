"""PR 6 de T0/T1 · procedencia de un trabajo de Actions, ligada al SHA exacto del código ejecutado.

Uso: python tests/ci/procedencia.py <salida.json> [inicio|fin]
"""
import importlib.metadata as md
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    ruta = Path(sys.argv[1])
    fase = sys.argv[2] if len(sys.argv) > 2 else "inicio"
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    if fase == "inicio":
        head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        datos = {
            "sha": os.environ.get("GITHUB_SHA"), "head_checkout": head, "ref": os.environ.get("GITHUB_REF"),
            "evento": os.environ.get("GITHUB_EVENT_NAME"), "run_id": os.environ.get("GITHUB_RUN_ID"),
            "intento": os.environ.get("GITHUB_RUN_ATTEMPT"), "trabajo": os.environ.get("GITHUB_JOB"),
            "fragmento": os.environ.get("BUFFALO_FRAGMENTO"), "ejecutor": os.environ.get("RUNNER_NAME"),
            "sistema": platform.platform(), "cpus": os.cpu_count(), "python": platform.python_version(),
            "paquetes": sorted(f"{d.metadata['Name']}=={d.version}" for d in md.distributions()),
            "inicio_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        if datos["sha"] and datos["head_checkout"] != datos["sha"]:
            # En pull_request GITHUB_SHA es el merge de prueba; se registran ambos sin ocultar la diferencia.
            datos["nota"] = "GITHUB_SHA (merge de prueba de pull_request) distinto del HEAD extraído"
    else:
        datos["fin_utc"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
