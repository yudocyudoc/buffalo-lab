"""Expectativas independientes: comprobar resultados, no usar ID para calcularlos."""
import unittest
from copy import deepcopy
from oraculo_r4 import *
from casos import all_cases,base,delete,prem,condition,caps,R,I,DAY

CASES={c['id']:c for c in all_cases()}
RES={k:evaluate(c) for k,c in CASES.items()}

def state(c,e):return RES[c][e]['estado']
def m(c,i):return RES[c]['E4']['modelos'][i]
def co(c,i=0):return RES[c]['condiciones'][i]
def assert_state(test,c,e,s):test.assertEqual(state(c,e),s,(c,e))

class DeltaR4(unittest.TestCase):
    def test_S1_K29a(self):
        x=RES['K29a'];self.assertEqual(x['E2']['estado'],PART);self.assertEqual(x['agregados'][I],{'entregados_total':6,'pendientes_final':1});self.assertEqual(x['deltas'],{6:2});self.assertEqual(x['E6']['favorece'],'PER')
    def test_S1_K29b(self):
        x=RES['K29b-1'];self.assertEqual(x['E6']['estado'],PASS);self.assertEqual(x['E3']['por_rival']['PER']['valor'],2);self.assertIn(['referencia',6,59,'pendientes_fin'],x['condiciones'][0]['lecturas_auxiliares']);self.assertNotIn(['intervencion',6,59,'pendientes_fin'],x['condiciones'][0]['lecturas_auxiliares']);self.assertEqual(x['cobertura']['esperadas'],[])
        y=RES['K29b-2'];self.assertEqual(x['E3'],y['E3']);self.assertEqual(y['E6']['estado'],ABST);self.assertEqual(y['condiciones'][0]['comprobacion'],'no_evaluable')
    def test_S1_K29c(self):
        x=RES['K29c'];self.assertEqual(x['agregados'][I],{'entregados_total':6});self.assertEqual(x['deltas'],{6:2});self.assertEqual(x['E6']['estado'],ABST);self.assertEqual(co('K29c')['justificacion']['pertinencia'],True);self.assertEqual(co('K29c')['comprobacion'],'no_evaluable');assert_state(self,'K29c_ref_control','E6',PASS)
    def test_S1_faltantes_independientes(self):
        c=base('x');delete(c,'intervencion',0,'entregados');x=evaluate(c)
        self.assertNotIn(6,x['deltas']);self.assertEqual(x['agregados'][I],{'pendientes_final':1,'pendientes_maximo':4});self.assertEqual(x['E3']['estado'],NONE)
    def test_S1_agregado_max_final_todos_subconjuntos(self):
        # Exhaustivo sobre seis celdas de tres pasos, 64 máscaras de ausencia.
        p={R:[3,1,0]};v=cells(rows_for(p,2));ks=sorted(k for k in v if k[-1] in OBS)
        for bits in range(1<<len(ks)):
            received={k:x for k,x in v.items() if k not in ks or bits&(1<<ks.index(k))}
            ag=aggregate(received,p)[R];want={}
            if all((R.split(':')[0],6,t,'entregados') in received for t in range(3)):want['entregados_total']=4
            if ('referencia',6,2,'pendientes_fin') in received:want['pendientes_final']=0
            if all(('referencia',6,t,'pendientes_fin') in received for t in range(3)):want['pendientes_maximo']=1
            self.assertEqual(ag,want)
    def test_S2_K30a(self):
        x=RES['K30a']['E6'];self.assertEqual(x['estado'],PASS);self.assertEqual((x['estado'],x['favorece'],x['naturaleza'],x['alcance']),(PASS,'PER','solo_predictiva','preferencia_condicionada'));self.assertIn('no afirma constancia',x['nota'])
    def test_S2_K30b(self):
        x=RES['K30b']['E6'];self.assertEqual(x['estado'],ABST);self.assertIn('no certifica la constancia',x['motivo']);self.assertEqual(x['resultados_por_via']['E3']['favorece'],'PER');self.assertEqual(x['resultados_por_via']['E4']['ajustes']['PER'],['v1'])
    def test_S3_K31(self):
        for c,ex in [('K31a','puntos_explorados'),('K31b','exhaustiva'),('S3_no_resuelta','no_resuelta')]:
            x=RES[c]['E6'];self.assertEqual((x['estado'],x['motivo']),(ABST,'vías en conflicto'));self.assertNotIn('favorece',x);self.assertEqual(x['resultados_por_via']['E3']['favorece'],'MAQ');self.assertEqual(x['resultados_por_via']['E4']['compatible'],'PER');self.assertEqual(x['resultados_por_via']['E4']['exclusion']['MAQ'],ex)
        x=RES['S3_acuerdo_parcial']['E6'];self.assertEqual(x['estado'],PART);self.assertEqual(x['favorece'],'PER')
    def test_S4_K26a_b(self):
        assert_state(self,'K26a','E2',PART);assert_state(self,'K26a','E6',ABST);self.assertEqual(co('K26a')['premisas'][0]['resultado'],'desconocida');self.assertEqual(RES['K26a']['E6']['motivo'],'premisa a verificar sin resultado')
        x=RES['K26b']['E6'];self.assertEqual(x['estado'],PASS);assumed={p['premisa']:p for p in x['condicionada_a']['premisas_asumidas']};self.assertTrue({EQ,'Sensor de demanda calibrado'}<=assumed.keys());self.assertTrue(all(assumed[k]['resultado']=='desconocida' for k in (EQ,'Sensor de demanda calibrado')))
    def test_S4_K26c_d_e(self):
        for c in ('K26c','K26d','K26e','S4_contraejemplo_tardio'):
            assert_state(self,c,'E6',ABST);self.assertEqual(co(c)['premisas'][0]['resultado'],'refutada');self.assertEqual(co(c)['premisas'][0]['contraejemplo'],[6,59,0,1]);self.assertEqual(RES[c]['E6']['motivo'],'premisa refutada')
        self.assertEqual(RES['K26e']['E7']['estado'],OUT)
    def test_S4_K26f(self):
        x=RES['K26f']['E6'];self.assertEqual(x['estado'],PASS);self.assertEqual(x['favorece'],'PER');self.assertEqual(m('K26f','PER')['vectores_compatibles'],['h1'])
        p=next(p for p in x['condicionada_a']['premisas_asumidas'] if p['premisa']=='aumento efectivo de capacidad');self.assertEqual(p['ambito'],{'hipotesis':['PER']});self.assertIn(p,x['condicionada_a']['premisas_por_ambito']['hipotesis']['PER'])
        assert_state(self,'K26f_premisa_PER_refutada','E6',ABST);self.assertEqual(m('K26f_premisa_PER_refutada','PER')['vectores_compatibles'],['h1'])
    def test_S4_vocabulario(self):
        c=base('K26a_prime');c['afirmacion']['condiciones']=[];condition(c,'E3',premises=[prem('Sensor calibrado','a_verificar')]);self.assertRaisesRegex(ValueError,'fuera del vocabulario',evaluate,c)
        self.assertEqual(co('S4_verificada_asumida')['premisas'][0]['resultado'],'verificada');assert_state(self,'S4_verificada_asumida','E6',PASS)
        self.assertEqual(co('S4_perfil_parcial_y_refutado')['premisas'][0]['resultado'],'refutada');assert_state(self,'S4_perfil_parcial_y_refutado','E6',ABST)
        self.assertEqual(co('S4_estado_inicial')['premisas'][0]['resultado'],'verificada');self.assertEqual(co('S4_estado_inicial_desconocido')['premisas'][0]['resultado'],'desconocida')
    def test_S5_K25a_b(self):
        self.assertFalse(co('K25a')['justificacion']['acreditacion_documental']);assert_state(self,'K25a','E6',ABST)
        self.assertFalse(co('K25b')['justificacion']['pertinencia']);assert_state(self,'K25b','E6',ABST)
        assert_state(self,'K25b_control','E6',PASS);j=RES['K25b_control']['E6']['condicionada_a']['condiciones'][0]['justificacion'];self.assertEqual(j['caracter'],'necesaria');self.assertEqual(j['comprobacion_matematica'],'no_realizada')
    def test_S5_K25c_predicado_verdadero(self):
        for c in ('K25c','K25c_G05_predicado_verdadero'):
            self.assertFalse(co(c)['justificacion']['detalle_pertinencia']['predicado']);assert_state(self,c,'E6',ABST);assert_state(self,c,'E3',PASS)
        self.assertTrue(co('K25c_G05_predicado_verdadero')['se_cumple']);self.assertEqual(RES['K25c_G05_predicado_verdadero']['E3']['por_rival']['MAQ']['valor'],0)
        self.assertFalse(co('G05_control')['se_cumple']);assert_state(self,'G05_control','E6',ABST)
    def test_S5_premisas_requeridas(self):
        for c in ('K25_premisa_omitida','K25_ambito_ajeno'):
            self.assertFalse(co(c)['justificacion']['detalle_pertinencia']['premisas']);assert_state(self,c,'E6',ABST)
    def test_S6_K28b(self):
        w=m('K28b','W');v=w['vectores'][0];self.assertEqual(w['modo_delta'],{6:'fuera_de_alcance'});self.assertEqual(v['estado'],'indeterminado');self.assertEqual(v['certificados'],[]);self.assertEqual(v['delta_evaluadas'],[]);self.assertEqual(v['delta_simulado'][6],0)
        assert_state(self,'K28b','E5',PART);self.assertEqual(RES['K28b']['E5']['testigos_no_excluidos'],['W']);self.assertEqual(RES['K28b']['E6']['alcance'],'preferencia_condicionada');self.assertEqual(m('K28b','PER')['estado'],PASS);self.assertTrue(m('K28b','MAQ')['exclusion_exhaustiva'])
    def test_S6_K28c(self):
        w=m('K28c','W');self.assertEqual(w['modo_delta'],{6:'derivada'});self.assertTrue(w['exclusion_exhaustiva']);self.assertEqual(w['vectores'][0]['certificados'],[dict(fila=['delta',6],observado=1,simulado=0,residuo=-1)])
        self.assertEqual(m('K28c_control_tol_delta','W')['vectores'][0]['estado'],'indeterminado')
    def test_S6_directa(self):
        w=m('K28_directa_control','W');self.assertEqual(w['modo_delta'],{6:'directa'});self.assertTrue(w['exclusion_exhaustiva']);self.assertEqual(w['vectores'][0]['evaluadas'],[]);self.assertEqual(w['vectores'][0]['certificados'][0]['fila'],['delta',6]);self.assertEqual(m('K28_directa_igual','W')['vectores'][0]['estado'],'indeterminado')
    def test_S6_K28d_discrepancia_normativa(self):
        w=m('K28d','W');self.assertEqual(w['vectores'][0]['estado'],'indeterminado');self.assertEqual(w['vectores'][0]['delta_pendientes'],[6]);self.assertFalse(w['exclusion_exhaustiva']);self.assertFalse(RES['K28d']['E4']['rival_compatible'])
        # R08: también falta Δ para las rivales. R10.2 precede R10.4.
        # La tabla K28d dice parcial: NO convertir esa expectativa en verdad.
        assert_state(self,'K28d','E5',NONE)
        # Componente aislado: si se entrega una rival compatible independiente,
        # E5 sí es parcial. No se afirma que sea admisible en la jornada K28d.
        self.assertEqual(witnesses([m('K28b','PER'),w])['estado'],PART)
    def test_S6_cobertura_por_celda_y_pendiente(self):
        c=deepcopy(CASES['K28c']);w=c['modelos'][-1]
        v=cells(c['filas']);expected=mask_for(c['perfiles'],c['afirmacion']['mascara']);w['filas']=labels({k for k in expected if k[-1]=='entregados'}-{('intervencion',6,59,'entregados')})
        x=evaluate(c)['E4']['modelos']['W'];self.assertEqual(x['modo_delta'],{6:'fuera_de_alcance'});self.assertEqual(x['vectores'][0]['estado'],'indeterminado')
        c=deepcopy(CASES['K28_directa_control']);c['grupos_ejecutados']=[R];x=evaluate(c)['E4']['modelos']['W'];self.assertEqual(x['vectores'][0]['delta_pendientes'],[6]);self.assertEqual(x['vectores'][0]['estado'],'indeterminado')
    def test_S1_recibo_con_faltante_y_contraejemplo(self):
        c=base('x');delete(c,'intervencion',12,'pendientes_fin');c['recibo']={I:{'entregados_total':5,'pendientes_maximo':4}}
        x=evaluate(c);self.assertEqual(x['E2']['estado'],FAIL);self.assertEqual(x['E3']['estado'],PASS);self.assertEqual(x['E6']['estado'],ABST)
    def test_C1_historico_sha(self):
        import csv,io,hashlib
        f=io.StringIO(newline='');w=csv.DictWriter(f,fieldnames=['brazo','jornada','minuto','pedidos_aceptados',*OBS],lineterminator='\n');w.writeheader();w.writerows(sorted(CASES['K26f']['filas'],key=lambda r:(r['brazo'],r['jornada'],r['minuto'])))
        self.assertEqual(hashlib.sha256(f.getvalue().encode()).hexdigest(),'59c40c4695b4c607a1e58f3be5cf909b3e25d9bc8685a95c15d62a744d933857')
    def test_R04a_precedencia(self):
        c=CASES['R04a_vacio_con_condicion_ausente'];x=evaluate(c);self.assertTrue(x['E4']['dominio_compatible_vacio']);self.assertEqual(x['E6']['estado'],FAIL)
        e1=dict(x['E1'],huella_externa=False);y=evaluate(c,e1=e1);self.assertEqual(y['E6']['estado'],ABST);self.assertTrue(y['E4']['dominio_compatible_vacio'])
        e1=dict(x['E1'],integridad_interna=False);z=evaluate(c,e1=e1);self.assertEqual(z['E6']['estado'],NONE);self.assertNotIn('agregados',z)
        y=evaluate(c,e2={'estado':FAIL});self.assertEqual(y['E6']['estado'],ABST)
    def test_invariancia_etiquetas_orden(self):
        c=deepcopy(CASES['K31a']);c['id']='renombrado';c['modelos'].reverse();c['filas'].reverse();x=evaluate(c);y=RES['K31a'];self.assertEqual(x['E4'],y['E4']);self.assertEqual(x['E6'],y['E6'])

if __name__=='__main__':unittest.main(verbosity=2)
