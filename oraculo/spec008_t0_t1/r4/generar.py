"""Materialización reproducible del corpus nuevo; no escribe en r3."""
from pathlib import Path
import json,csv,io
from casos import all_cases
from oraculo_r4 import evaluate
from mutaciones import run as mutations
ROOT=Path(__file__).resolve().parent

def json_bytes(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode('utf8')

def material():
    cases=all_cases();res={c['id']:evaluate(c) for c in cases}
    f=io.StringIO(newline='');w=csv.writer(f,lineterminator='\n');w.writerow(['id','E2','E3','E4','E5','E6','favorece','alcance','motivo','nota_contrato'])
    for c in cases:
        x=res[c['id']];w.writerow([c['id'],*[x[f'E{i}']['estado'] for i in range(2,7)],x['E6'].get('favorece',''),x['E6'].get('alcance',''),x['E6'].get('motivo',''),'K28d: R10.2 -> no_evaluado; matriz pide parcial' if c['id']=='K28d' else ''])
    return {'fixtures/casos.json':json_bytes(cases),'resultados/salidas.json':json_bytes(res),'resultados/resumen.csv':f.getvalue().encode('utf8'),'resultados/mutaciones.json':json_bytes(mutations())}

if __name__=='__main__':
    for name,b in material().items():
        p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
