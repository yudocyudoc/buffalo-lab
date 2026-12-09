"""Comprobar paquete y reproducción byte a byte; no escribe archivos."""
from pathlib import Path
import hashlib,json
from oraculo import ROOT,evaluate
listed=set()
for line in (ROOT/'MANIFIESTO.sha256').read_text().splitlines():
 h,name=line.split('  ',1); p=ROOT/name
 assert p.resolve().is_relative_to(ROOT),name
 assert p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest()==h,name
 assert name not in listed,name
 listed.add(name)
actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p.name!='MANIFIESTO.sha256' and '__pycache__' not in p.parts}
assert listed==actual,(listed-actual,actual-listed)
cases=json.loads((ROOT/'fixtures/casos.json').read_text());result={c['id']:evaluate(c) for c in cases}
b=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
assert b==(ROOT/'resultados/salidas.json').read_bytes(),'salidas no reproducidas byte a byte'
print(f'OK: {len(listed)} archivos verificados; {len(cases)} entradas reproducidas byte a byte.')
