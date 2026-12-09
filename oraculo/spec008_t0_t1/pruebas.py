"""Aserciones normativas explícitas y propiedades derivadas, separadas del oráculo.
Ejecutar: python -B pruebas.py. No usa los resultados guardados como expectativas.
"""
import copy, hashlib, itertools, json, unittest
from oraculo import ROOT, evaluate, trayectoria, sha, lineage, mask_for, compare_model, PASS,FAIL,PART,NONE,OUT,CAP,ABST
C={c['id']:c for c in json.loads((ROOT/'fixtures/casos.json').read_text())}
R={k:evaluate(v) for k,v in C.items()}

def state(c,e):return R[c][e]['estado']
def m(c,name):return R[c]['E4']['modelos'][name]
def win(c):return R[c]['E6'].get('favorece')
def scope(c):return R[c]['E6'].get('alcance')
def empty(c):return R[c]['E4'].get('dominio_compatible_vacio')
class Regresiones(unittest.TestCase):
 def test_G01(self):
  r=R['G01'];self.assertEqual([state('G01',e) for e in ('E1','E2','E3','E4','E5','E6')],[PASS,PASS,PASS,OUT,OUT,OUT]);self.assertEqual(r['E3']['por_rival']['MAQ']['estado'],PASS);self.assertEqual(r['E3']['por_rival']['PER']['estado'],FAIL);self.assertEqual(r['cobertura']['filas_fuera_de_alcance'],120);self.assertEqual(r['momentos']['prediccion'],'prospectivo');self.assertEqual(r['E1']['uso_autorizado'],'empirico_autenticado')
 def test_G02(self):
  self.assertEqual(m('G02','MAQ')['vectores_compatibles'],['h1','h2']);self.assertEqual(m('G02','PER')['estado'],FAIL);self.assertEqual([v['filas_distintas'] for v in m('G02','PER')['vectores']],[57,57]);self.assertEqual(m('G02','EMPATE')['estado'],PASS);self.assertEqual(state('G02','E5'),FAIL);self.assertEqual(win('G02'),'MAQ');self.assertEqual(scope('G02'),'preferencia_condicionada');self.assertFalse(empty('G02'));self.assertEqual([x['valor_observado'] for x in R['G02']['condiciones']],[83,84]);self.assertEqual(R['G02']['momentos']['diagnostico'],'retrospectivo')
 def test_G03(self):
  self.assertEqual(state('G03','E1'),FAIL);self.assertEqual(state('G03','E2'),PASS);self.assertEqual(R['G03']['agregados'],R['G01']['agregados']);self.assertEqual(R['G03']['E3']['por_rival'],R['G01']['E3']['por_rival']);self.assertEqual(R['G03']['E1']['uso_autorizado'],'diagnostico_matematico')
 def test_G04(self):
  self.assertEqual(state('G04','E1'),PASS);self.assertTrue(empty('G04'));self.assertEqual(state('G04','E6'),FAIL);self.assertEqual(R['G04']['E1']['origen'],'sintetico');self.assertEqual(R['G04']['E1']['uso_autorizado'],'diagnostico_matematico');self.assertEqual([v['filas_distintas'] for v in m('G04','MAQ')['vectores']],[2,2]);self.assertEqual([v['filas_distintas'] for v in m('G04','PER')['vectores']],[57,57]);self.assertEqual(m('G04','EMPATE')['vectores'][0]['filas_distintas'],2);self.assertEqual(R['G04']['E3']['por_rival']['MAQ']['estado'],PASS)
 def test_G04b(self):
  self.assertTrue(empty('G04b'));self.assertEqual(state('G04b','E1'),FAIL);self.assertEqual(state('G04b','E6'),ABST);self.assertEqual(R['G04b']['E6']['motivo'],'dato no autenticado')
 def test_G05(self):
  self.assertEqual(set(x['entregados_total'] for x in R['G05']['agregados'].values()),{6});self.assertEqual(set(x['pendientes_final'] for x in R['G05']['agregados'].values()),{0});self.assertEqual(R['G05']['E3']['por_rival']['MAQ']['estado'],PASS);self.assertEqual(R['G05']['E3']['por_rival']['PER']['estado'],FAIL);self.assertFalse(R['G05']['condiciones'][0]['se_cumple']);self.assertEqual(state('G05','E6'),ABST)
 def test_G06(self):
  self.assertEqual(R['G06']['agregados']['referencia:6']['pendientes_maximo'],3);self.assertEqual(R['G06']['agregados']['intervencion:6']['pendientes_maximo'],2);self.assertEqual(m('G06','PER')['vectores_compatibles'],['h1']);self.assertEqual(m('G06','MAQ')['estado'],FAIL);self.assertEqual(state('G06','E5'),CAP);self.assertEqual(win('G06'),'PER')
 def test_G06b(self):
  self.assertTrue(m('G06b','EMPATE')['exclusion_exhaustiva']);self.assertEqual(state('G06b','E5'),PASS);self.assertEqual(scope('G06b'),'identificada_frente_a_testigos')
 def test_G07(self):
  self.assertEqual(state('G07','E4'),PART);self.assertFalse(empty('G07'));self.assertEqual(m('G07','MAQ')['estado'],PART);self.assertFalse(m('G07','MAQ')['cobertura_filas']['completa'])
 def test_G08(self):
  self.assertTrue(empty('G08'));actual={v['id']:[v['desviacion_por_jornada'][str(i)] for i in (1,2)] for model in R['G08']['E4']['modelos'].values() for v in model['vectores']};self.assertEqual(actual,{'2':[0,60],'3':[60,0],'4':[119,42],'5':[126,42]})
 def test_G09(self):self.assertEqual(R['G09']['linaje']['rutas'],[['parametro@2','resumen@1','E2@1']]);self.assertEqual(R['G09']['linaje']['tipos'],['indirecto'])
 def test_G10(self):
  p=C['G10']['predicciones']['PER'];self.assertEqual(p['valores_alcanzados'],[50,51,76,77,84,89]);r=R['G10']['E3']['por_rival']['PER'];self.assertEqual(r['valor'],60);self.assertTrue(r['en_envolvente']);self.assertFalse(r['en_valores_alcanzados']);self.assertEqual(state('G10','E4'),OUT);self.assertTrue(R['G10']['E7']['perfil_fuera_del_plan']);self.assertNotIn('realizacion_compatible',R['G10']['E4'])
 def test_G10b(self):self.assertEqual(scope('G10b'),'preferencia_condicionada');self.assertEqual(R['G10b']['E6']['naturaleza'],'solo_predictiva');self.assertFalse(R['G10b']['E6']['condicionada_a']['en_valores_alcanzados']);self.assertEqual(state('G10b','E4'),OUT)
 def test_G11(self):self.assertEqual(state('G11','E5'),FAIL);self.assertEqual(R['G11']['E5']['testigos_indistinguibles'],['EMPATE']);self.assertEqual(state('G11_sin_testigo','E5'),CAP)
 def test_G12(self):
  for q,exp in [(0,83),(1,84),(5,88)]:
   c='G12_q'+str(q);self.assertEqual(state(c,'E2'),PASS if q==0 else FAIL);self.assertEqual(R[c]['agregados']['referencia:6']['entregados_total'],180);self.assertEqual(R[c]['agregados']['referencia:6']['pendientes_final'],exp)
 def test_K01(self):self.assertTrue(empty('K01'));self.assertEqual(m('K01','MAQ')['vectores_compatibles'],[])
 def test_K02(self):self.assertEqual(m('K02','MAQ')['vectores_compatibles'],['2,3']);self.assertEqual(state('K02_atribucion','E6'),ABST)
 def test_K03(self):self.assertEqual(state('K03','E4'),NONE)
 def test_K04(self):self.assertEqual(R['K04']['cobertura']['filas_fuera_de_alcance'],120);self.assertEqual(R['K04']['E3'],R['G01']['E3'])
 def test_K05(self):
  self.assertEqual(win('K05'),'PER');self.assertEqual(m('K05','PER')['vectores_compatibles'],m('G02','MAQ')['vectores_compatibles']);self.assertEqual(m('K05','MAQ')['vectores'],m('G02','PER')['vectores']);self.assertEqual(R['K05']['E5'],R['G02']['E5'])
 def test_K06(self):
  for c in ('K06','K06_hash_original'):
   for e in ('E2','E3','E4','E5'):
    a=copy.deepcopy(R[c][e]);b=copy.deepcopy(R['G02'][e]);a.pop('uso_autorizado');b.pop('uso_autorizado');self.assertEqual(a,b)
   self.assertEqual(R[c]['E1']['origen'],'sintetico');self.assertEqual(R[c]['E1']['uso_autorizado'],'diagnostico_matematico')
  self.assertIsNone(R['K06']['E1']['huella_externa']);self.assertNotIn('sha_externo',C['K06']['fuente']);self.assertEqual(state('K06','E1'),PASS);self.assertEqual(state('K06','E6'),PASS);self.assertEqual(win('K06'),'MAQ');self.assertEqual(scope('K06'),'preferencia_condicionada');self.assertEqual(state('K06_hash_original','E1'),FAIL);self.assertEqual(state('K06_hash_original','E6'),ABST)
 def test_K07(self):self.assertEqual(R['K07']['momentos']['prediccion'],'retrospectivo')
 def test_K08(self):self.assertEqual(m('K08','PER')['estado'],PART);self.assertEqual(state('K08','E6'),PART);self.assertFalse(m('K08','PER')['exclusion_exhaustiva'])
 def test_K09(self):self.assertIn('SPEC008-OPERACION',R['K09']['operaciones']);self.assertFalse(empty('K09'));self.assertEqual(m('K09','PER')['pendientes'],['h2']);self.assertEqual(m('K09','EMPATE')['pendientes'],['igual'])
 def test_K10(self):self.assertEqual(m('K10','PER')['estado'],FAIL);self.assertFalse(m('K10','PER')['exclusion_exhaustiva']);self.assertTrue(R['K10']['E4']['sin_supervivientes_en_busqueda_incompleta']);self.assertFalse(empty('K10'))
 def test_K11(self):self.assertEqual(R['K11']['momentos']['prediccion'],'prospectivo');self.assertEqual(R['K11']['momentos']['atribucion'],'retrospectivo')
 def test_K12(self):
  self.assertEqual(state('K12','E1'),FAIL);self.assertEqual(state('K12','E6'),ABST)
  for e in ('E2','E3','E4','E5'):
   a=copy.deepcopy(R['K12'][e]);b=copy.deepcopy(R['G02'][e]);a.pop('uso_autorizado');b.pop('uso_autorizado');self.assertEqual(a,b)
 def test_K13(self):self.assertEqual(m('K13','MAQ')['estado'],PASS);self.assertTrue(m('K13','MAQ')['cobertura_filas']['completa']);self.assertEqual(R['K13']['cobertura']['filas_fuera_de_alcance'],90)
 def test_K14(self):self.assertEqual(state('K14','E6'),ABST);self.assertFalse(R['K14']['condiciones'][1]['justificacion_valida'])
 def test_K15(self):
  self.assertTrue(empty('K15'))
  for v in R['K15']['E4']['modelos'].values():self.assertEqual(v['estado'],FAIL);self.assertFalse(v['cobertura_filas']['completa']);self.assertTrue(all(x['certificados'] for x in v['vectores']))
 def test_K16(self):
  self.assertFalse(R['K16']['E4']['rival_compatible']);self.assertTrue(R['K16']['E4']['realizacion_compatible']);self.assertFalse(empty('K16'));self.assertEqual(state('K16','E6'),FAIL);self.assertEqual(state('K16','E5'),NONE);self.assertIsNone(win('K16'))
 def test_K17(self):self.assertEqual(m('K17','PER')['estado'],FAIL);self.assertFalse(m('K17','PER')['exclusion_exhaustiva']);self.assertEqual(state('K17','E6'),PART);self.assertEqual(scope('K17'),'relativa_a_puntos_explorados')
 def test_K18(self):self.assertEqual(m('K18','MAQ')['estado'],PASS);self.assertFalse(m('K18','MAQ')['enumeracion_completa']);self.assertEqual(m('K18','MAQ')['vectores_compatibles'],['h1']);self.assertEqual(state('K18','E6'),PASS)
 def test_K19(self):
  self.assertEqual(R['K19a']['E1']['sha_actual'],R['K19b']['E1']['sha_actual']);self.assertEqual(R['K19a']['E1']['uso_autorizado'],'empirico_sin_huella_externa');self.assertEqual(R['K19b']['E1']['uso_autorizado'],'diagnostico_matematico');self.assertEqual(R['K19a']['E3']['por_rival'],R['K19b']['E3']['por_rival'])
 def test_K20(self):self.assertEqual(state('K20','E1'),FAIL);self.assertFalse(R['K20']['E1']['integridad_interna']);self.assertEqual([state('K20','E'+str(i)) for i in range(2,8)],[NONE]*6);self.assertNotIn('agregados',R['K20']);self.assertIn('SPEC008-OPERACION',R['K20']['operaciones'])
 def test_K21(self):
  for c in ('K21a','K21b','K21c'):self.assertEqual(state(c,'E5'),PART);self.assertEqual(R[c]['E5']['testigos_no_excluidos'],['EMPATE']);self.assertEqual(scope(c),'preferencia_condicionada');self.assertEqual(state(c,'E6'),PASS)
 def test_adversariales(self):
  self.assertFalse(empty('A01'));self.assertEqual(state('A01','E4'),PART);self.assertEqual(state('A02','E6'),PART);self.assertTrue(empty('A03'));self.assertEqual(state('A03','E6'),ABST);self.assertEqual(state('A04','E6'),ABST);self.assertEqual(state('A05','E6'),ABST);self.assertEqual(state('A06','E5'),PART);self.assertEqual(scope('A06'),'preferencia_condicionada');self.assertFalse(empty('A07'));self.assertEqual(m('A07','PER')['estado'],FAIL)
 def test_D2_busqueda_incompleta(self):
  for c in ('G07','A01','K03','A07','A13_indeterminado'):
   self.assertFalse(R[c]['E4']['sin_supervivientes_en_busqueda_incompleta'],c);self.assertFalse(empty(c),c)
  for c in ('K10','A13_pendiente'):
   self.assertTrue(R[c]['E4']['sin_supervivientes_en_busqueda_incompleta'],c);self.assertFalse(empty(c),c)
 def test_D3_precedencias(self):
  for c in ('A12_ausente','A12_falsa','K15'):
   self.assertTrue(empty(c));self.assertEqual(state(c,'E6'),FAIL);self.assertEqual(R[c]['E6']['motivo'],'familia declarada sin realización compatible')
  self.assertEqual(R['A12_ausente']['condiciones'],[]);self.assertFalse(R['A12_falsa']['condiciones'][0]['se_cumple']);self.assertEqual(state('K15','E3'),NONE)
  for c in ('A03','A04','G04b'):self.assertTrue(empty(c));self.assertEqual(state(c,'E6'),ABST)
  self.assertEqual(m('A07','MAQ')['estado'],NONE);self.assertEqual(m('A07','PER')['estado'],FAIL)
 def test_D4_entradas_contexto(self):
  self.assertEqual(state('A08','E2'),FAIL);self.assertEqual(state('A08','E6'),ABST);self.assertIn([6,0,'entradas distintas entre brazos'],R['A08']['E2']['fallos']);self.assertEqual(state('A08_contexto_libre','E2'),PASS)
  self.assertEqual(state('A08_perfil_incorrecto','E2'),FAIL);self.assertTrue(any(x[-1]=='entrada distinta' for x in R['A08_perfil_incorrecto']['E2']['fallos']))
 def test_D4_origen(self):
  for suffix in ('canal','soporte','ficticio','ficticio_heredado','simulado_heredado'):
   c='A09_'+suffix;self.assertEqual(state(c,'E1'),PASS);self.assertEqual(R[c]['E1']['origen'],'simulado' if suffix=='simulado_heredado' else 'sintetico');self.assertEqual(R[c]['E1']['uso_autorizado'],'diagnostico_matematico');self.assertEqual(R[c]['E3']['por_rival'],R['K19a']['E3']['por_rival'])
 def test_D4_temporalidad(self):
  for c in ('A10_E3','A10_E4'):
   self.assertEqual([R[c]['momentos'][k] for k in ('prediccion','compromiso','regla')],['prospectivo']*3);self.assertEqual(state(c,'E6'),PASS)
  self.assertEqual(R['A10_E4']['momentos']['atribucion'],'retrospectivo');self.assertEqual(R['A10_E3']['momentos']['atribucion'],'prospectivo')
 def test_D4_premisa(self):
  self.assertEqual(state('A11','E2'),PASS);self.assertTrue(R['A11']['condiciones'][1]['premisas_refutadas']);self.assertTrue(R['A11']['condiciones'][1]['se_cumple']);self.assertEqual(state('A11','E6'),ABST)
 def test_N16_huella_empirica(self):
  c='K12_empirico';r=R[c];self.assertEqual(r['E1']['origen'],'empirico');self.assertTrue(r['E1']['integridad_interna']);self.assertFalse(r['E1']['huella_externa']);self.assertEqual(state(c,'E1'),FAIL);self.assertEqual(r['E1']['uso_autorizado'],'diagnostico_matematico');self.assertEqual(state(c,'E6'),ABST);self.assertEqual(r['E6']['motivo'],'dato no autenticado');self.assertEqual(r['E6']['uso_autorizado'],'diagnostico_matematico');self.assertEqual(state(c,'E2'),PASS)
 def test_N9_recibo(self):
  c='A15_recibo';self.assertEqual(state(c,'E1'),PASS);self.assertEqual(state(c,'E2'),FAIL);self.assertEqual(R[c]['E2']['fallos'],[['referencia:6','recibo no coincide']]);self.assertEqual(state(c,'E6'),ABST)
 def test_N15_negatividad(self):
  c='A16_negatividad';self.assertEqual(state(c,'E2'),FAIL);self.assertEqual(R[c]['E2']['fallos'],[['referencia:6',0,'negatividad']]);self.assertEqual(state(c,'E6'),ABST)
 def test_N13_rivales_multiples(self):
  c='A17_dos_rivales';self.assertEqual(m(c,'rival_a')['estado'],PASS);self.assertEqual(m(c,'rival_b')['estado'],PASS);self.assertEqual(state(c,'E6'),ABST);self.assertIsNone(win(c))
 def test_N14_conflicto(self):
  c='A18_conflicto_vias';self.assertEqual(R[c]['E3']['por_rival']['MAQ']['estado'],PASS);self.assertEqual(R[c]['E3']['por_rival']['PER']['estado'],FAIL);self.assertEqual(m(c,'PER')['estado'],PASS);self.assertTrue(m(c,'MAQ')['exclusion_exhaustiva']);self.assertTrue(all(x['se_cumple'] for x in R[c]['condiciones']));self.assertEqual(state(c,'E6'),ABST);self.assertIsNone(win(c))
 def test_N4_testigos_mixtos(self):
  c='A19_testigos_mixtos';self.assertEqual(m(c,'EMPATE')['estado'],PASS);self.assertEqual(m(c,'testigo_pendiente')['pendientes'],['v']);self.assertEqual(state(c,'E5'),FAIL);self.assertEqual(R[c]['E5']['testigos_indistinguibles'],['EMPATE']);self.assertEqual(scope(c),'preferencia_condicionada')
 def test_N8_prediccion_unica(self):
  c='A20_prediccion_unica';self.assertEqual(state(c,'E3'),PASS);self.assertEqual(state(c,'E6'),ABST);self.assertIsNone(win(c))
 def test_N11_tolerancia(self):
  c='A21_tolerancia';self.assertEqual(m(c,'MAQ')['estado'],PASS);self.assertEqual(m(c,'MAQ')['vectores_compatibles'],['h1','h2']);self.assertTrue(all(not v['certificados'] for v in m(c,'MAQ')['vectores']));self.assertEqual(m('G06','MAQ')['estado'],FAIL)
 def test_N2_todo_pendiente(self):
  c='A22_todo_pendiente';self.assertFalse(empty(c));self.assertFalse(R[c]['E4']['sin_supervivientes_en_busqueda_incompleta']);self.assertEqual(m(c,'A')['pendientes'],['v'])
 def test_N3_mixto(self):
  c='A23_certificado_indeterminado';self.assertFalse(empty(c));self.assertFalse(R[c]['E4']['sin_supervivientes_en_busqueda_incompleta']);self.assertEqual({v['id']:v['estado'] for v in m(c,'A')['vectores']},{'c2':'incompatible','c3':'indeterminado','c4':'pendiente'})
 def test_leyes_finitas(self):
  # No se trata de la misma fórmula de selección; comprobación exhaustiva acotada
  # de las identidades y condiciones de G05/G06, incluyendo q0 no nulo.
  n=0
  for length in range(1,5):
   for a in itertools.product(range(5),repeat=length):
    for q0,c,inc in itertools.product(range(4),range(1,5),range(1,3)):
     x=trayectoria(a,c,q0);y=trayectoria(a,c+inc,q0);n+=1
     self.assertTrue(all(v[1]<=u[1] for u,v in zip(x,y)))
     self.assertEqual(sum(v[0]-u[0] for u,v in zip(x,y)),x[-1][1]-y[-1][1])
     self.assertEqual(x!=y,any(q>0 for d,q in x))
     self.assertEqual(sum(v[0]-u[0] for u,v in zip(x,y))>0,x[-1][1]>0)
  self.assertEqual(n,24960)
 def test_propiedades_transversales(self):
  for c,r in R.items():
   if 'modelos' in r['E4']:
    models=list(r['E4']['modelos'].values());self.assertEqual(empty(c),bool(models) and all(x['exclusion_exhaustiva'] for x in models));self.assertFalse(empty(c) and r['E4']['realizacion_compatible'])
    for x in models:
     if x['estado']==PASS:self.assertTrue(any(v['estado']=='compatible' and v['cobertura_completa'] for v in x['vectores']))
     if x['exclusion_exhaustiva']:self.assertTrue(all(v['certificados'] for v in x['vectores']));self.assertEqual(x['alcance_dominio'],'finito_exhaustivo')
   if r['E1']['origen']!='empirico':self.assertNotIn(r['E1']['uso_autorizado'],('empirico_autenticado','empirico_sin_huella_externa'))
   if scope(c)=='identificada_frente_a_testigos':self.assertEqual(state(c,'E5'),PASS)
  self.assertEqual(len(R),76)
 def test_fuentes_y_determinismo(self):
  sources={'E2_flujo.csv':'75f64e2d223c3df96a6c8d8bfed8c715d894a118','E1_pos.csv':'95eab2ed177fc2c20dc83581d1785ecb050f6718','E4_experimento.csv':'6ac0b5ed7f2f1bf1db772de60a89fcce3dbaac50','E4_resultado.json':'4f49f038fbe7e5880ace926866a53ed3dc3ef85c','solicitud.json':'b39dfec2e2df890879e7f8f1761dfae57775b87f'}
  for f,h in sources.items():
   b=(ROOT/'fuentes'/f).read_bytes();self.assertEqual(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest(),h)
  self.assertEqual(sha((ROOT/'fuentes/solicitud.json').read_bytes()),json.loads((ROOT/'fuentes/E4_resultado.json').read_text())['prediccion_sha256']);self.assertEqual(evaluate(C['G02']),R['G02'])
if __name__=='__main__':unittest.main(verbosity=2)
