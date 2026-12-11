"""Controles negativos de la referencia r4, no mutaciones del producto.
Cada cambio se aplica en una copia temporal y se ejecutan las pruebas.
"""
from pathlib import Path
import tempfile, shutil, subprocess, sys, json, re
ROOT=Path(__file__).resolve().parent
MUTANTS=[
 ('S1_grupo_completo',"if ks is None or not ks <= v.keys(): return None", "if ks is None or not ks <= v.keys(): return None\n    if metric=='entregados_total' and not {(*k[:3],'pendientes_fin') for k in ks}<=v.keys():return None"),
 ('S2_libres_siempre',"if claim.get('parametros')=='libres_por_jornada' and 'E4' in via:","if claim.get('parametros')=='libres_por_jornada':"),
 ('S3_parcial_antes_conflicto',"        if w3 and w3!=w4:return r(ABST,'vías en conflicto',**details)\n        partial=[k for k,v in exclusion.items() if v!='exhaustiva']\n        if partial:return r(PART,'exclusión de rivales incompleta',alcance='relativa_a_puntos_explorados',favorece=w4,rivales_no_excluidas=partial,**details)","        partial=[k for k,v in exclusion.items() if v!='exhaustiva']\n        if partial:return r(PART,'exclusión de rivales incompleta',alcance='relativa_a_puntos_explorados',favorece=w4,rivales_no_excluidas=partial,**details)\n        if w3 and w3!=w4:return r(ABST,'vías en conflicto',**details)"),
 ('S4_asumir_inmuniza',"result=check_premise(ident,v,profiles,ini,plans)","result=check_premise(ident,v,profiles,ini,plans) if decl=='a_verificar' else {'resultado':'desconocida','motivo':'asumida','lecturas':[]}"),
 ('S4_faltante_vence_refutacion',"resultado='refutada' if bad else 'desconocida' if missing else 'verificada'", "resultado='desconocida' if missing else 'refutada' if bad else 'verificada'"),
 ('S5_ignorar_operador_umbral',"all(k in pred and pred[k]==x for k,x in allowed.items())", "all(k in pred and pred[k]==x for k,x in allowed.items() if k not in ('operador','valor'))"),
 ('S5_omitir_premisas_requeridas',"all_required={premise_identity(p) for p in j.get('premisas_requeridas',[])}<=ids", "all_required=True"),
 ('S6_usar_mascara_global_testigo',"required<=local else 'fuera_de_alcance'", "required<=expected else 'fuera_de_alcance'"),
 ('S6_omitir_delta_derivada',"if mode!='fuera_de_alcance':days.add(d)","if mode!='fuera_de_alcance' and (model['rol']=='rival' or mode=='directa'):days.add(d)"),
]

def run():
    results=[]; src=(ROOT/'oraculo_r4.py').read_text()
    baseline=subprocess.run([sys.executable,str(ROOT/'pruebas.py')],capture_output=True,text=True,timeout=60)
    if baseline.returncode:raise RuntimeError('baseline inválida: '+baseline.stderr)
    for name,old,new in MUTANTS:
        if src.count(old)!=1:raise RuntimeError('mutación no aplicable: '+name)
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)
            for f in ('casos.py','pruebas.py'):shutil.copy2(ROOT/f,d/f)
            (d/'oraculo_r4.py').write_text(src.replace(old,new,1),encoding='utf-8')
            p=subprocess.run([sys.executable,str(d/'pruebas.py')],capture_output=True,text=True,timeout=60)
            failed=re.findall(r'^FAIL: (test_\w+)',p.stderr,re.M);errors=re.findall(r'^ERROR: (test_\w+)',p.stderr,re.M)
            state='detectada' if p.returncode and failed else 'error_ejecucion' if p.returncode else 'sobrevive'
            results.append(dict(id=name,estado=state,fallos_asercion=failed,errores_prueba=errors))
    return results
if __name__=='__main__':
    x=run();print(json.dumps(x,ensure_ascii=False,indent=2,sort_keys=True));sys.exit(not all(m['estado']=='detectada' for m in x))
