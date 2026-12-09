"""Mutaciones dirigidas al dictamen D1–D4; aisladas en copias temporales.
Incluye 8 mutaciones r2 y 10 reconstrucciones r3; no son las mutaciones exactas de Claude ni las del futuro producto.
"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MUTACIONES=[
 ('D1_autenticar_K06','generar_fixtures.py',"metadata(f6,'sintetico')","metadata(f6,'empirico',sha((ROOT/f6).read_bytes()))",'test_K06'),
 ('D2_flag_demasiado_amplio','oraculo.py','sin_supervivientes_en_busqueda_incompleta=no_survivors','sin_supervivientes_en_busqueda_incompleta=not has and not empty','test_D2_busqueda_incompleta'),
 ('D4_ignorar_perfil','oraculo.py',"if a!=profiles[k][t]:issues.append([k,t,'entrada distinta'])","if False:issues.append([k,t,'entrada distinta'])",'test_D4_entradas_contexto'),
 ('D4_ignorar_igualdad_brazos','oraculo.py','if entradas_identicas:\n','if False:\n','test_D4_entradas_contexto'),
 ('D4_origen_solo_importado','oraculo.py',"elif proc=='importado' and meta.get('canal')=='importador' and meta.get('soporte')=='EVIDENCED' and not fict:origin='empirico'","elif proc=='importado':origin='empirico'",'test_D4_origen'),
 ('D4_temporalidad_E4','oraculo.py',"'prospectivo' if 'E4' not in via and all(","'prospectivo' if all(",'test_D4_temporalidad'),
 ('D4_premisas','oraculo.py'," or cs[v]['premisas_refutadas']",'', 'test_D4_premisa'),
 ('D3_condiciones_antes_vacio','oraculo.py',"    if empty:return r(FAIL,'familia declarada sin realización compatible')\n    via=claim['vias']; cs={c['via']:c for c in conds}\n    if any(v not in cs or not cs[v]['justificacion_valida'] or cs[v]['premisas_refutadas'] or cs[v]['se_cumple'] is not True for v in via):return r(ABST,'condición informativa ausente, inválida, refutada o incumplida')", "    via=claim['vias']; cs={c['via']:c for c in conds}\n    if any(v not in cs or not cs[v]['justificacion_valida'] or cs[v]['premisas_refutadas'] or cs[v]['se_cumple'] is not True for v in via):return r(ABST,'condición informativa ausente, inválida, refutada o incumplida')\n    if empty:return r(FAIL,'familia declarada sin realización compatible')",'test_D3_precedencias'),
 # r3: reconstrucciones propias de las diez clases supervivientes del dictamen r2.
 ('N16_huella_empirica','oraculo.py',"if not external or origin!='empirico'", "if origin!='empirico'",'test_N16_huella_empirica'),
 ('N9_ignorar_recibo','oraculo.py','    if receipt:\n','    if False:\n','test_N9_recibo'),
 ('N15_ignorar_negatividad','oraculo.py','if min(a,d,z)<0:','if False:','test_N15_negatividad'),
 ('N13_dos_rivales','oraculo.py','if len(good)>1:', 'if False:', 'test_N13_rivales_multiples'),
 ('N14_conflicto_vias','oraculo.py','if winner3 and winner4 and winner3!=winner4:', 'if False:', 'test_N14_conflicto'),
 ('N4_testigos_mixtos','oraculo.py',"    if good:return {'estado':FAIL,'testigos_indistinguibles':good}\n    if unresolved:return {'estado':PART,'testigos_no_excluidos':unresolved}","    if unresolved:return {'estado':PART,'testigos_no_excluidos':unresolved}\n    if good:return {'estado':FAIL,'testigos_indistinguibles':good}",'test_N4_testigos_mixtos'),
 ('N8_prediccion_unica','oraculo.py','if len(yes)==1 and len(e3)>1:', 'if len(yes)==1:', 'test_N8_prediccion_unica'),
 ('N11_ignorar_tolerancia','oraculo.py',"if abs(d)>tol.get(k[-1],0):",'if abs(d)>0:','test_N11_tolerancia'),
 ('N2_vacuidad_ejecutadas','oraculo.py','no_survivors=bool(executed) and all(', 'no_survivors=all(', 'test_N2_todo_pendiente'),
 ('N3_certificado_no_universal','oraculo.py',"all(v['estado']=='incompatible' for v in executed) and search_incomplete", "any(v['estado']=='incompatible' for v in executed) and search_incomplete",'test_N3_mixto'),
]
def run():
 resultados=[]
 for mid,file,old,new,test in MUTACIONES:
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)
   for f in ('oraculo.py','pruebas.py','generar_fixtures.py'):shutil.copyfile(ROOT/f,p/f)
   for d in ('fixtures','fuentes'):shutil.copytree(ROOT/d,p/d)
   f=p/file;s=f.read_text(encoding='utf8');assert s.count(old)==1,(mid,s.count(old));f.write_text(s.replace(old,new,1),encoding='utf8')
   if file=='generar_fixtures.py':subprocess.run([sys.executable,'-B','generar_fixtures.py'],cwd=p,check=True,capture_output=True)
   r=subprocess.run([sys.executable,'-B','pruebas.py','Regresiones.'+test],cwd=p,capture_output=True,text=True)
   # No contar errores de importación/ejecución como mutación detectada.
   killed=r.returncode!=0 and 'AssertionError' in r.stderr and 'FAILED (failures=' in r.stderr
   resultados.append({'mutacion':mid,'prueba':test,'detectada':killed,'returncode':r.returncode,'log':r.stderr})
 return resultados
if __name__=='__main__':
 rs=run();print(json.dumps(rs,ensure_ascii=False,indent=2));assert all(x['detectada'] for x in rs)
