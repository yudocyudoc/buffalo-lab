"""Fixtures sintéticos de la SPEC 0.2.3. Las expectativas viven en pruebas.py,
no aquí. Ley de servicio y entradas declaradas; sin leer resultados de producto.
"""
from copy import deepcopy
from oraculo_r4 import EQ, INIT, PLAN, OBS, rows_for

DAY=6; R='referencia:6'; I='intervencion:6'

def caps(ref,inter): return {R:ref,I:inter}

def model(name,ref,inter,role='rival',domain='finito_exhaustivo',**kw):
    return dict(id=name,rol=role,alcance=domain,vectores=[dict(id='v1',capacidades=caps(ref,inter))],**kw)

def prem(name,decl='asumida',ambito='familia'):
    return dict(premisa=name,declaracion=decl,ambito=ambito)

def predicate(aggregate,op='>',value=0,arm='referencia'):
    return dict(brazo=arm,jornada=DAY,agregado=aggregate,operador=op,valor=value,unidad='pedidos')

def justification(pred,via,metric='entregados_total',premises=(),nature=None):
    return dict(clase='justificacion_matematica',vigente=True,
                predicado={k:pred[k] for k in ('brazo','agregado','operador','valor')},
                premisas_requeridas=[{k:p[k] for k in ('premisa','ambito')} for p in premises],
                caracter=nature or ('necesaria' if via=='E3' else 'suficiente'),
                conclusion=dict(via=via,objeto=metric if via=='E3' else 'trayectorias'))

def lemma_premises(via):
    ps=[prem(EQ,'a_verificar'),prem(INIT,'a_verificar'),prem('mismo estado inicial en ambos brazos'),prem('servicio codicioso')]
    if via=='E3':ps.append(prem('la intervención no reduce capacidad efectiva'))
    else:ps.extend([prem('capacidad constante'),prem('aumento efectivo de capacidad',ambito={'hipotesis':['PER']})])
    return ps

def condition(case,via,pred=None,premises=None,ref=None):
    if premises is None:premises=lemma_premises(via)
    pred=pred or predicate('pendientes_final' if via=='E3' else 'pendientes_maximo')
    ref=ref or 'J'+via
    case['justificaciones'][ref]=justification(pred,via,case['afirmacion']['metrica'],premises)
    case['afirmacion']['condiciones'].append(dict(via=via,predicado=deepcopy(pred),justificacion_ref=ref,premisas=deepcopy(list(premises))))
    return case['afirmacion']['condiciones'][-1]

def box(x):return {'min':x,'max':x,'valores_alcanzados':[x]}

def pulse_rows(load,head=False,extra=0):
    # Observaciones calculadas a mano, separadas del simulador del oráculo.
    # 7 al final: ref (2,5),(2,3); int (3,4),(3,1).
    # 5 al final: ref (2,3),(2,1); int (3,2),(2,0).
    # 6 al inicio: ref (3,3),(3,0); int (4,2),(2,0).
    r,i=([(3,3),(3,0)],[(4,2),(2,0)]) if head else (([(2,5),(2,3)],[(3,4),(3,1+extra)]) if load==7 else ([(2,3),(2,1)],[(3,2),(2,0)]))
    rows=[]
    for arm,seq in [('referencia',r),('intervencion',i)]:
        a=([load,0]+[0]*58) if head else ([0]*58+[load,extra if arm=='intervencion' else 0])
        dq=(seq+[(0,0)]*58) if head else ([(0,0)]*58+seq)
        for t,((d,q),x) in enumerate(zip(dq,a)):
            rows.append(dict(brazo=arm,jornada=6,minuto=t,pedidos_aceptados=x,entregados=d,pendientes_fin=q))
    return rows

def base(name,load=7,vias=('E3',),delta=False,head=False):
    a=([load]+[0]*59) if head else ([0]*58+[load,0])
    p={R:list(a),I:list(a)};initial={R:0,I:0};
    ref,inter=(3,4) if head else (2,3)
    # Matemática: predicciones intencionalmente sintéticas para diagnóstico.
    pred={'MAQ':box(0),'PER':box(2 if load==7 else 1)}
    if head:pred={'MAQ':box(0),'PER':{'min':1,'max':2,'valores_alcanzados':[1,2]}}
    c=dict(id=name,perfiles=p,inicial=initial,filas=pulse_rows(load,head),
           jornada_delta=DAY,entradas_identicas=True,predicciones=pred,
           modelos=[model('MAQ',ref,ref),model('PER',ref,inter)],justificaciones={},
           afirmacion=dict(tipo='atribucion',vias=list(vias),metrica='entregados_total',
                           parametros='compartidos',delta_en_E4=delta,condiciones=[]))
    if head:
        # Dominios de G05/G06 recuperados de la entrada r3.
        for m in c['modelos']:
            m['vectores']=[dict(id='h1',capacidades=caps(3,3 if m['id']=='MAQ' else 4)),dict(id='h2',capacidades=caps(3,3 if m['id']=='MAQ' else 5))]
    for via in vias:condition(c,via)
    return c

def delete(c,arm,t,observable):
    next(r for r in c['filas'] if r['brazo']==arm and r['minuto']==t).pop(observable,None)

def mismatch(c):
    # Actualizar perfil declarado para no introducir un fallo E2 ajeno a la premisa.
    c['entradas_identicas']=False;c['perfiles'][I][59]=1
    c['filas']=pulse_rows(7,extra=1)

def set_prem(c,decl='a_verificar',extra=(),name=EQ):
    c['afirmacion']['condiciones']=[];c['justificaciones']={}
    condition(c,'E3',premises=[prem(name,decl),*extra,*[p for p in lemma_premises('E3') if p['premisa']!=name]])
    return c

def all_cases():
    C=[]
    def add(c):C.append(c);return c
    def clone(c,name):x=deepcopy(c);x['id']=name;return add(x)
    c=add(base('K25a'));c['justificaciones']['JE3']['clase']='compromiso'
    c=add(base('K25b'));c['justificaciones']['JE3']=justification(predicate('pendientes_maximo'),'E4')
    add(base('K25b_control'))
    c=add(base('K25c'));c['afirmacion']['condiciones'][0]['predicado']['operador']='='
    c=add(base('K25c_G05_predicado_verdadero',6,head=True));c['afirmacion']['condiciones'][0]['predicado']['operador']='='
    # Sin coincidencia de predicado, aun cuando sea verdadero y la única
    # envolvente compatible sea MAQ. Control con la justificación original.
    add(base('G05_control',6,head=True))
    c=add(base('K25_premisa_omitida'));c['afirmacion']['condiciones'][0]['premisas']=[p for p in c['afirmacion']['condiciones'][0]['premisas'] if p['premisa']!=EQ]
    c=add(base('K25_ambito_ajeno'));c['afirmacion']['condiciones']=[];c['justificaciones']={}
    condition(c,'E3',premises=[prem('P',ambito={'hipotesis':['MAQ']})]);c['justificaciones']['JE3']['premisas_requeridas']=[dict(premisa='P',ambito={'hipotesis':['PER']})]
    c=add(set_prem(base('K26a')));c['entradas_identicas']=False;delete(c,'intervencion',12,'pedidos_aceptados')
    c=clone(c,'K26b');set_prem(c,'asumida',[prem('Sensor de demanda calibrado')])
    c=add(set_prem(base('K26c')));mismatch(c);c['aplicabilidad']=[EQ]
    c=clone(c,'K26d');set_prem(c,'asumida')
    c=clone(c,'K26e');c.pop('aplicabilidad')
    c=add(base('K26f',6,('E4',),head=True));c['afirmacion']['condiciones']=[];c['justificaciones']={}
    condition(c,'E4')
    c=clone(c,'K26f_premisa_PER_refutada');c['entradas_identicas']=False
    c['afirmacion']['condiciones'][0]['premisas'].append(prem(PLAN+'p','asumida',{'hipotesis':['PER']}));c['planes']={'p':[[0]*60]}
    # Refutar premisa de PER no cambia sus certificados de E4 ni su ajuste.
    c=add(set_prem(base('S4_contraejemplo_tardio')));mismatch(c);delete(c,'intervencion',12,'pedidos_aceptados')
    c=add(set_prem(base('S4_verificada_asumida'),'asumida'))
    c=add(set_prem(base('S4_perfil_parcial_y_refutado'),'a_verificar',name=PLAN+'p'));c['planes']={'p':[[0]*60]};delete(c,'intervencion',12,'pedidos_aceptados')
    c=add(set_prem(base('S4_estado_inicial'),'a_verificar',name=INIT))
    c=clone(c,'S4_estado_inicial_desconocido');delete(c,'intervencion',0,'pendientes_fin')
    # S6: máscara global con flujos de ambos brazos y stocks solo de referencia.
    c=add(base('K28b',5,('E4',),True));c['afirmacion']['mascara']=[dict(brazo='referencia',jornada=6,desde=0,hasta=59,observables=list(OBS)),dict(brazo='intervencion',jornada=6,desde=0,hasta=59,observables=['entregados'])];c['modelos'].append(model('W',2,2,'testigo',observables=['pendientes_fin']))
    c=clone(c,'K28c');c['afirmacion']['tolerancia']={'entregados':1,'delta':0};c['modelos'][-1]['observables']=['entregados']
    c=clone(c,'K28c_control_tol_delta');c['afirmacion']['tolerancia']['delta']=1
    c=clone(C[-2],'K28_directa_control');c['modelos'][-1]['observables']=[];c['modelos'][-1]['delta_directa']=[DAY]
    c=clone(c,'K28d');delete(c,'intervencion',59,'entregados')
    c=clone(C[-2],'K28_directa_igual');c['modelos'][-1]['vectores'][0]['capacidades']=caps(2,3)
    c=add(base('K29a'));delete(c,'intervencion',12,'pendientes_fin')
    c=clone(c,'K29b-1');c['afirmacion']['observables']=['entregados']
    c=clone(c,'K29b-2');delete(c,'referencia',59,'pendientes_fin')
    c=add(base('K29c'));delete(c,'intervencion',59,'pendientes_fin');c['afirmacion']['condiciones']=[];c['justificaciones']={}
    # Justificación sintética tipada para probar la indisponibilidad del dato,
    # no una prueba de que ese predicado sea científicamente informativo.
    condition(c,'E3',predicate('pendientes_final',arm='intervencion'))
    c=clone(c,'K29c_ref_control');c['afirmacion']['condiciones']=[];c['justificaciones']={};condition(c,'E3')
    c=add(base('K30a'));c['afirmacion']['parametros']='libres_por_jornada'
    c=add(base('K30b',7,('E3','E4'),True));c['afirmacion']['parametros']='libres_por_jornada'
    c=add(base('K31a',5,('E3','E4'),True));c['predicciones']={'MAQ':box(1),'PER':box(0)};c['modelos'][0]['alcance']='muestra'
    c=clone(c,'K31b');c['modelos'][0]['alcance']='finito_exhaustivo'
    c=clone(c,'S3_no_resuelta');c['modelos'][0]['vectores'].append(dict(id='pendiente',ejecucion='pendiente',capacidades=caps(2,3)))
    c=clone(c,'S3_acuerdo_parcial');c['predicciones']={'MAQ':box(0),'PER':box(1)}
    # R04a, independencia de los gates.
    c=add(base('R04a_vacio_con_condicion_ausente',5,('E3','E4'),True));c['modelos'][1]['vectores'][0]['capacidades']=caps(2,2);c['afirmacion']['condiciones']=[]
    return C
