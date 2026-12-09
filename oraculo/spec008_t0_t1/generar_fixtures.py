"""Construye entradas, sin copiar las respuestas de la matriz normativa."""
import copy, json
from pathlib import Path
from oraculo import ROOT, sha, read_rows, csv_bytes, rows_for, trayectoria

D=ROOT/'fixtures';F=ROOT/'fuentes';D.mkdir(exist_ok=True)
REF,INT='referencia','intervencion'
orig=(F/'E4_experimento.csv').read_bytes(); rows=read_rows(orig); orig_hash=sha(orig)
profiles={f'{arm}:6':[r['pedidos_aceptados'] for r in rows if r['brazo']==arm] for arm in (REF,INT)}
request=json.loads((F/'solicitud.json').read_text()); receipt=json.loads((F/'E4_resultado.json').read_text())
# C4: derivar del dato histórico de entradas, no de la lista esperada.
import csv
hist={}
for r in csv.DictReader((F/'E1_pos.csv').open()):hist.setdefault(int(r['jornada']),[]).append(int(r['pedidos_aceptados']))
attained=sorted({sum(d for d,q in trayectoria(a,3+h))-sum(d for d,q in trayectoria(a,3)) for a in hist.values() for h in (1,2)})
preds={p['hipotesis_id'].split('@')[0].replace('hip-','').upper():{'min':p['min'],'max':p['max'],'valores_alcanzados':[0] if p['mecanismo']=='MAQ' else attained} for p in request['predicciones']}

def cp(x):return copy.deepcopy(x)
def model(mid,vs,rol='rival',alcance='finito_exhaustivo'):
 return {'id':mid,'rol':rol,'alcance':alcance,'vectores':[{'id':str(k),'capacidades':c,'parametros':par} for k,c,par in vs]}
def fam(p,with_tie=True):
 def caps(m,staff):return {k:min(m,staff+(2 if k.startswith(INT+':') else 0)) for k in p}
 a=model('MAQ',[(f'h{h}',caps(3,3+h),{'m':3,'p':3+h}) for h in (1,2)])
 b=model('PER',[(f'h{h}',caps(3+h,3),{'m':3+h,'p':3}) for h in (1,2)])
 w=model('EMPATE',[('igual',caps(3,3),{'m':3,'p':3})],rol='testigo')
 return [a,b,w] if with_tie else [a,b]
def datafile(name,b):
 p=D/f'{name}.csv';p.write_bytes(b);return str(p.relative_to(ROOT))
def synthetic_rows(name,rr):return datafile(name,csv_bytes(rr))
def metadata(file,origin='sintetico',external=None,internal=None):
 b=(ROOT/file).read_bytes();m={'sha_interno':internal or sha(b),'procedencia':'importado' if origin=='empirico' else 'simulado' if origin=='simulado' else 'declarado','canal':'importador' if origin=='empirico' else 'fixture','soporte':'EVIDENCED' if origin=='empirico' else 'SIMULATED' if origin=='simulado' else 'ASSUMED','limitaciones':['ficticio'] if origin=='sintetico' else [],'cierre':[]}
 if external:m['sha_externo']=external
 return m
def cond(via,just=True,group='referencia:6'):
 return {'via':via,'grupo':group,'observable':'pendientes_final' if via=='E3' else 'pendientes_maximo','op':'>','valor':0,'unidad':'pedidos','justificada':just,'justificacion_ref':'L4' if via=='E3' else 'O2/G06','premisas_refutadas':False}
def make(id,file,p,typ='atribucion',vias=('E3','E4'),models=None,origin='sintetico',external=None,**kw):
 c={'id':id,'archivo':file,'fuente':metadata(file,origin,external),'perfiles':cp(p),'inicial':{},'modelos':cp(models if models is not None else fam(p)),'predicciones':cp(preds),'afirmacion':{'tipo':typ,'vias':list(vias),'parametros':'compartidos','delta_en_E4':list(vias)==['E3','E4'],'condiciones':[cond(v) for v in vias] if typ=='atribucion' else []},'revision_fuente':10,'revisiones':{'prediccion':8,'compromiso':11,'regla':11},'procedencia_fixture':'fixture sintético para regresión' if origin!='empirico' else 'entrega original del experimento controlado, no dato de una cafetería real'};c['entradas_identicas']=any(k.startswith(INT+':') and REF+':'+k.split(':')[1] in p for k in p); dias=sorted({int(k.split(':')[1]) for k in p if k.startswith(INT+':')}); c['jornada_delta']=dias[0] if len(dias)==1 else None;c.update(kw);return c
cases=[]
def add(c):cases.append(c);return c
def clone(c,id,**kw):d=cp(c);d['id']=id;d.update(kw);return d
original='fuentes/E4_experimento.csv'; altered='fuentes/E4_hipotetico.csv'
rec={f'{REF}:6':receipt['referencia'],f'{INT}:6':receipt['intervencion_resultados']}
g1=add(make('G01',original,profiles,'prediccion_escalar',('E3',),origin='empirico',external=orig_hash,recibo=rec))
g2=add(make('G02',original,profiles,origin='empirico',external=orig_hash,recibo=rec))
add(make('G03',altered,profiles,'prediccion_escalar',('E3',),external=orig_hash,recibo=rec))
g4=add(make('G04',altered,profiles,recibo=rec))
add(make('G04b',altered,profiles,external=orig_hash,recibo=rec))
p1={f'{a}:6':[6]+[0]*59 for a in (REF,INT)};f1=synthetic_rows('C1',rows_for(p1,{f'{REF}:6':3,f'{INT}:6':4}))
g5=make('G05',f1,p1,vias=('E3',),models=fam(p1,False));g5['predicciones']={'MAQ':{'min':0,'max':0,'valores_alcanzados':[0]},'PER':{'min':1,'max':2,'valores_alcanzados':[1,2]}};add(g5)
g6=add(make('G06',f1,p1,vias=('E4',),models=fam(p1,False)));g6b=add(make('G06b',f1,p1,vias=('E4',),models=fam(p1,True)))
# C2: entradas reproducidas literalmente de tests/test_analisis.py, commit c95babee.
p2={f'{REF}:1':[4,6,5,7,3,0,2,8,1,5]*6,f'{REF}:2':[3,5,2,6,4,4,1,7,2,3]*6};f2=synthetic_rows('C2',rows_for(p2,{f'{REF}:1':2,f'{REF}:2':3}))
m2=[model('MAQ',[(c,{k:c for k in p2},{'c':c}) for c in (2,3)]),model('PER',[(c,{k:c for k in p2},{'c':c}) for c in (4,5)])]
g8=make('G08',f2,p2,'adecuacion',('E4',),models=m2);g7=add(clone(g8,'G07',grupos_ejecutados=[f'{REF}:1']));add(g8)
g9=clone(g8,'G09',linaje={'parametro':'parametro@2','fuente':'E2@1','grafo':{'parametro@2':['resumen@1'],'resumen@1':['E2@1']}});add(g9)
p4={f'{a}:6':[4]*60 for a in (REF,INT)};f4=synthetic_rows('C4',rows_for(p4,{f'{REF}:6':3,f'{INT}:6':4}));g10=add(make('G10',f4,p4,'prediccion_escalar',('E3',),perfiles_plan=list(hist.values())));add(make('G10b',f4,p4,vias=('E3',),perfiles_plan=list(hist.values())))
add(clone(g2,'G11'));g11b=clone(g2,'G11_sin_testigo');g11b['modelos']=[m for m in g11b['modelos'] if m['rol']=='rival'];add(g11b)
for q in (0,1,5):
 f=synthetic_rows(f'C6_q{q}',rows_for(profiles,3,{k:q for k in profiles}));add(make('G12_q'+str(q),f,profiles,'adecuacion',('E4',)))
add(clone(g8,'K01'))
# K02: por jornada, dominio cartesiano declarado de capacidades 2 y 3.
from itertools import product
mfree=[model('MAQ',[(f'{a},{b}',{f'{REF}:1':a,f'{REF}:2':b},{'c_dia1':a,'c_dia2':b}) for a,b in product((2,3),repeat=2)]),m2[1]]
k2=make('K02',f2,p2,'adecuacion',('E4',),models=mfree);k2['afirmacion']['parametros']='libres_por_jornada';add(k2)
# Variante atribución: condiciones sobre jornada 2, no se permite mecanismo constante.
k2b=clone(k2,'K02_atribucion');k2b['afirmacion'].update(tipo='atribucion',condiciones=[cond('E4',group='referencia:2')]);add(k2b)
f3=synthetic_rows('K03',[{k:v for k,v in r.items() if k!='pendientes_fin'} for r in rows]);k3=make('K03',f3,profiles,'adecuacion',('E4',));k3['afirmacion']['observables']=['pendientes_fin'];add(k3)
add(clone(g1,'K04'))
k5=clone(g2,'K05');rename={'MAQ':'PER','PER':'MAQ','EMPATE':'EMPATE'}
for m in k5['modelos']:m['id']=rename[m['id']]
k5['predicciones']={rename[k]:v for k,v in k5['predicciones'].items()};add(k5)
# K06: reserialización sintética, nunca una nueva autenticación del custodio.
f6=synthetic_rows('K06_orden',list(reversed(rows)));k6=clone(g2,'K06',archivo=f6,fuente=metadata(f6,'sintetico'));add(k6)
add(clone(g2,'K06_hash_original',archivo=f6,fuente=metadata(f6,'sintetico',orig_hash)))
k7=clone(g1,'K07');k7['revisiones']={'prediccion':11,'compromiso':11,'regla':11};add(k7)
def execution(c,mid,vid,state):
 for m in c['modelos']:
  if m['id']==mid:
   for v in m['vectores']:
    if v['id']==vid:v['ejecucion']=state
 return c
k8=add(execution(clone(g2,'K08'),'PER','h2','pendiente'))
k9=execution(clone(g2,'K09',presupuesto_agotado=True),'PER','h2','pendiente');execution(k9,'EMPATE','igual','pendiente');add(k9)
k10=clone(g8,'K10');k10['modelos']=[cp(m2[1])];k10['modelos'][0]['alcance']='muestra';add(k10)
add(clone(g2,'K11'))
f12=datafile('K12_crlf',orig.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'));add(clone(g2,'K12',archivo=f12,fuente=metadata(f12,'sintetico',orig_hash)))
k13=make('K13',original,profiles,'adecuacion',('E4',),origin='empirico',external=orig_hash);k13['afirmacion']['mascara']=[{'brazo':INT,'jornada':6,'desde':0,'hasta':29}];add(k13)
k14=clone(g2,'K14');k14['afirmacion']['condiciones'][1]['justificada']=False;add(k14)
mut=read_rows((F/'E4_hipotetico.csv').read_bytes());f15=synthetic_rows('K15',[r for r in mut if r['brazo']!=INT or r['minuto']<30]);add(make('K15',f15,profiles))
# K16: rivals c=2,4 fail the original c=3; testigo c=3 survives. Synthetic provenance explicitly.
m16=[model('rival_a',[('c2',2,{'c':2})]),model('rival_b',[('c4',4,{'c':4})]),model('testigo_c',[('c3',3,{'c':3})],'testigo')];add(make('K16',original,profiles,vias=('E4',),models=m16))
k17=clone(g2,'K17');next(m for m in k17['modelos'] if m['id']=='PER')['alcance']='muestra';add(k17)
add(execution(clone(g2,'K18'),'MAQ','h2','pendiente'))
add(make('K19a',original,profiles,'prediccion_escalar',('E3',),origin='empirico'));add(make('K19b',original,profiles,'prediccion_escalar',('E3',)))
k20=clone(g1,'K20',archivo=altered);add(k20)
add(execution(clone(g6b,'K21a'),'EMPATE','igual','pendiente'))
k21b=clone(g6b,'K21b');next(m for m in k21b['modelos'] if m['id']=='EMPATE')['alcance']='muestra';add(k21b)
k21c=clone(g6b,'K21c');next(m for m in k21c['modelos'] if m['id']=='EMPATE')['solo_delta']=True;add(k21c)
# Adversariales: cobertura de filas insuficiente sin residuo; candidato operativo fallido;
# fuente física incompatible+dominio vacío; conflicto de huella externa; empate de predicciones.
fadv=synthetic_rows('A01_filas_incompletas',[r for r in rows if r['minuto']<20]);a1=make('A01',fadv,profiles,'adecuacion',('E4',));a1['modelos']=[model('A',[('c3',3,{'c':3})])];add(a1)
add(execution(clone(g2,'A02'),'PER','h2','fallida'))
physical=cp(mut);physical[0]['pendientes_fin']+=1;fp=synthetic_rows('A03_incoherente',physical);add(make('A03',fp,profiles));add(make('A04',fp,profiles,external=orig_hash))
a5=clone(g10,'A05');a5['afirmacion'].update(tipo='atribucion',condiciones=[cond('E3')]);a5['predicciones']['MAQ']={'min':0,'max':100,'valores_alcanzados':[0,100]};add(a5)
# No usar vacuidad en dominio finito vacío ni en afirmación sin observables: controles de contrato pendientes.
# Caso adicional: testigo sin ejecutar y rival compatible; el valor de E6 sigue condicionado.
add(execution(clone(g6b,'A06'),'EMPATE','igual','fallida'))
add(make('A07',f3,profiles,'adecuacion',('E4',)))
# Controles añadidos tras el dictamen independiente de Claude.
# D4: cada brazo conserva el balance físico y coincide con su propio perfil, pero no con el otro brazo.
p8=cp(p1);p8[f'{INT}:6']=[7]+[0]*59
f8=synthetic_rows('A08_entradas_distintas',rows_for(p8,{f'{REF}:6':3,f'{INT}:6':4}))
a8=make('A08',f8,p8,vias=('E4',),models=fam(p8,False));add(a8)
add(clone(a8,'A08_contexto_libre',entradas_identicas=False))
# Mutación del perfil declarado, distinta de la discrepancia entre brazos.
a8b=clone(g6,'A08_perfil_incorrecto');a8b['perfiles'][f'{REF}:6'][0]+=1;add(a8b)
for suffix,change in [('canal',{'canal':'fixture'}),('soporte',{'soporte':'ASSUMED'}),('ficticio',{'limitaciones':['ficticio']}),('ficticio_heredado',{'cierre':[{'limitaciones':['ficticio']}]}),('simulado_heredado',{'cierre':[{'procedencia':'simulado'}]})]:
 c=make('A09_'+suffix,original,profiles,'prediccion_escalar',('E3',),origin='empirico');c['fuente'].update(change);add(c)
# Diagnóstico E4 necesariamente posterior aunque todos los documentos precedan la fuente.
add(clone(g2,'A10_E4',revisiones={'prediccion':7,'compromiso':8,'regla':9}))
add(clone(g10,'A10_E3',afirmacion={'tipo':'atribucion','vias':['E3'],'parametros':'compartidos','condiciones':[cond('E3')]},revisiones={'prediccion':7,'compromiso':8,'regla':9}))
a11=clone(g2,'A11');a11['afirmacion']['condiciones'][1]['premisas_refutadas']=True;add(a11)
# D3: el certificado de familia vacía no depende de la capacidad de discriminar rivales.
a12=clone(g4,'A12_ausente');a12['afirmacion']['condiciones']=[];add(a12)
a12b=clone(g4,'A12_falsa');a12b['afirmacion']['condiciones'][0]['valor']=100;add(a12b)
# D2: búsqueda incompleta real, con certificados de lo ejecutado, frente a falta de observaciones.
a13=clone(g8,'A13_pendiente');a13['modelos']=[cp(m2[1])];execution(a13,'PER','5','pendiente');add(a13)
a13b=clone(a1,'A13_indeterminado');a13b['modelos'][0]['vectores'].append({'id':'c4','capacidades':4,'parametros':{'c':4},'ejecucion':'pendiente'});add(a13b)
# r3: casos del segundo dictamen. Metadatos de prueba, no nueva entrega del custodio.
# C1 del dictamen r2 (N16): simula bytes CRLF recibidos por el canal importador.
# La huella interna corresponde al fixture; la externa sigue siendo la referencia original.
a14=clone(g2,'K12_empirico',archivo=f12,fuente=metadata(f12,'empirico',orig_hash),procedencia_fixture='simulación del canal importador; no entrega histórica ni nueva certificación');add(a14)
# N9: recibo discrepante con CSV intacto.
a15=clone(g2,'A15_recibo',procedencia_fixture='entrega original con recibo deliberadamente alterado como control sintético de R06');a15['recibo'][f'{REF}:6']['entregados_total']+=1;add(a15)
# N15: balance válido, pero entrega negativa. Sin imponer capacidad a E2.
neg=rows_for(p1,{f'{REF}:6':3,f'{INT}:6':4});rr=[r for r in neg if r['brazo']==REF];rr[0].update(entregados=-1,pendientes_fin=7);rr[1].update(entregados=7,pendientes_fin=0)
fneg=synthetic_rows('A16_negatividad',neg);add(make('A16_negatividad',fneg,p1,vias=('E4',),models=fam(p1,False)))
# N13: dos rivales observacionalmente compatibles. Sin distinción estructural.
a17=clone(g2,'A17_dos_rivales');a17['afirmacion'].update(vias=['E4'],delta_en_E4=False,condiciones=[cond('E4')]);a17['modelos']=[model('rival_a',[('v',3,{'m':3,'p':4})]),model('rival_b',[('v',3,{'m':3,'p':5})])];add(a17)
# N14: predicciones sintéticas deliberadamente conflictivas con la adecuación.
a18=make('A18_conflicto_vias',f4,p4,models=fam(p4,False));a18['predicciones']={'MAQ':{'min':60,'max':60,'valores_alcanzados':[60]},'PER':{'min':1,'max':2,'valores_alcanzados':[1,2]}};add(a18)
# N4: un testigo indistinguible basta para refutar identificación aun con otro pendiente.
a19=clone(g2,'A19_testigos_mixtos');a19['modelos'].append(model('testigo_pendiente',[('v',3,{'c':3})],rol='testigo'));execution(a19,'testigo_pendiente','v','pendiente');add(a19)
# N8: una predicción aislada no es separación comparativa.
a20=clone(g10,'A20_prediccion_unica');a20['afirmacion'].update(tipo='atribucion',condiciones=[cond('E3')]);a20['predicciones']={'PER':cp(preds['PER'])};add(a20)
# N11: tolerancia declarada, no aplicada a la coherencia física.
a21=clone(g6,'A21_tolerancia');a21['afirmacion'].update(tipo='adecuacion',condiciones=[],tolerancia={'entregados':1,'pendientes_fin':1});a21['modelos']=[cp(g6['modelos'][0])];add(a21)
# N2/N3: bordes de la convención conservadora D2.
a22=clone(g2,'A22_todo_pendiente');a22['modelos']=[model('A',[('v',3,{'c':3})])];execution(a22,'A','v','pendiente');add(a22)
a23=clone(a13b,'A23_certificado_indeterminado');a23['modelos'][0]['vectores'].append({'id':'c2','capacidades':2,'parametros':{'c':2}});add(a23)
# A11 solo prueba la propagación de una premisa refutada, no su derivación de E2/E7.
a11['nota_fixture']='Premisa refutada inyectada para probar propagación R11.4; no ejemplo de derivación válida desde E2/E7.'
# Todas las fuentes se materializan para poder congelar los fixtures sin depender del generador.
(D/'casos.json').write_text(json.dumps(cases,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf8')
print('entradas',len(cases),'valores alcanzados',attained)
