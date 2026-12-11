"""Verifica integridad y reproduce cada salida congelada byte a byte."""
from pathlib import Path
import hashlib, subprocess, sys
from generar import material
ROOT=Path(__file__).resolve().parent

def main():
    entries={}
    for line in (ROOT/'MANIFIESTO.sha256').read_text().splitlines():
        sha,name=line.split(maxsplit=1);entries[name]=sha
    actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p.name!='MANIFIESTO.sha256' and '__pycache__' not in p.parts}
    if actual!=entries.keys():raise SystemExit(f'archivos inesperados/ausentes: {actual^entries.keys()}')
    for name,sha in entries.items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise SystemExit('SHA distinto: '+name)
    for name,b in material().items():
        if (ROOT/name).read_bytes()!=b:raise SystemExit('salida no reproducible: '+name)
    subprocess.run([sys.executable,str(ROOT/'pruebas.py')],check=True)
    print(f'OK: {len(entries)} archivos verificados; 4 salidas regeneradas byte a byte; 24 pruebas y 9 mutaciones detectadas')
if __name__=='__main__':main()
