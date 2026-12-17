import hashlib
import json
import subprocess
import sys
from pathlib import Path


def verificar(raiz):
    ref = json.loads(Path(__file__).with_name("fuente.json").read_text())
    rev = subprocess.check_output(["git", "-C", str(raiz), "rev-parse", "HEAD"], text=True).strip()
    if rev != ref["commit"]:
        raise ValueError(f"Revisión no admitida: {rev}")
    for ruta, esperado in ref["git_blob"].items():
        data = (raiz / ruta).read_bytes()
        blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
        if blob != esperado:
            raise ValueError(f"Contenido distinto: {ruta}")
        print(ruta, blob, "sha256", hashlib.sha256(data).hexdigest())
    return rev


if __name__ == "__main__":
    rev = verificar(Path(sys.argv[1]))
    Path("resultados.md").write_text("Fuente verificada " + rev + "\n")
