"""Un solo comando:

    python -m buffalo --sdsc RUTA_DE_SDSC --caso caso-01 --salida carpeta [--dueno dueno.json]

Con `--url` usa una API que ya está corriendo. Si se interrumpe, el mismo comando sigue donde iba.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from . import informe
from .fuentes import API
from .orquestador import investiga


def main():
    p = argparse.ArgumentParser(prog="python -m buffalo", description="Investiga un negocio de principio a fin.")
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument("--sdsc", type=Path, help="carpeta de SDSC; enciende su API mientras dura la corrida")
    g.add_argument("--url")
    p.add_argument("--puerto", type=int, default=8765)
    p.add_argument("--caso", required=True)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--dueno", type=Path, help="JSON con lo que contestó el dueño")
    a = p.parse_args()
    dueno, api, url = json.loads(a.dueno.read_text(encoding="utf-8")) if a.dueno else {}, None, a.url
    if a.sdsc:
        url = f"http://127.0.0.1:{a.puerto}"
        api = subprocess.Popen([sys.executable, "-m", "sdsc.api", str(a.puerto)], cwd=a.sdsc, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for _ in range(120):
            try:
                urllib.request.urlopen(url + "/casos", timeout=60)
                break
            except OSError:
                if api and api.poll() is not None:
                    sys.exit(f"La API de SDSC no encendió: {api.stderr.read().decode()[-500:]}")
                time.sleep(.5)
        else:
            sys.exit("La API no contesta.")
        r = investiga(API(url, a.caso), a.salida, dueno)
    finally:
        if api:
            api.terminate()
            api.wait()
    (a.salida / "resultado.html").write_text(informe.pagina(r), encoding="utf-8")
    print()
    for x in r["acciones"]:
        print(f"{x['accion']}: {informe.ESTADO[x['estado']][0].lower()} ({x['motivo']})")
    print(f"Resultado {r['huella']} en {a.salida}")


if __name__ == "__main__":
    main()
