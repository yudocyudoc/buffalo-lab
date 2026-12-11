"""Comparación histórica en el checkout real. Solo lecturas de r3.
No se utiliza la salida r3 para construir expectativas de los nuevos casos.
No modifica fixtures antiguos; las adaptaciones se hacen en memoria y se declaran.
"""
import argparse, copy, hashlib, importlib.util, json, sys
from pathlib import Path
import oraculo_r4 as r4

ROOT=Path(__file__).resolve().parent
PIN={'oraculo.py':'fc6bbeeb359f6444d045fc14dece8a2f48868a168ee60f8c8e08d6718600da01',
     'fixtures/casos.json':'8026a2527f687e3dcfb766d57aa50638c44c94268a859ade8d929de30dd288b7',
     'resultados/salidas.json':'4bb5fc550a5be220cd30874eb9e15be08c0a29d764938de526d9a445d81c9649'}

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def normalized(x):return json.loads(json.dumps(x,ensure_ascii=False,sort_keys=True))

def load(root):
    for path,sha in PIN.items():
        if digest(root/path)!=sha:raise RuntimeError('r3 no coincide con edición congelada: '+path)
    checked=0
    for line in (root/'MANIFIESTO.sha256').read_text().splitlines():
        sha,name=line.split(maxsplit=1);path=root/name.strip()
        if digest(path)!=sha:raise RuntimeError('manifest r3 no coincide: '+name)
        checked+=1
    spec=importlib.util.spec_from_file_location('r3_historico',root/'oraculo.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod,checked

def adapt(c,rows):
    """Envoltorio histórico: no convierte booleanos en demostraciones.
    Las justificaciones sintéticas conservan exclusivamente el gate documental
    de las entradas r3; no acreditan los enunciados originales.
    """
    x=copy.deepcopy(c);x['filas']=rows;x['justificaciones']={};claim=x['afirmacion'];claim.setdefault('metrica','entregados_total');notes=[];refuted=[]
    original=claim.get('condiciones',[]);claim['condiciones']=[]
    for i,z in enumerate(original):
        arm,day=z['grupo'].split(':');pred=dict(brazo=arm,jornada=int(day),agregado=z['observable'],operador=z['op'],valor=z['valor'],unidad=z.get('unidad','pedidos'))
        j=f'fixture_r3_{i}';x['justificaciones'][j]=dict(clase='justificacion_matematica' if z.get('justificada',False) else 'otra',vigente=True,predicado={k:pred[k] for k in ('brazo','agregado','operador','valor')},premisas_requeridas=[],caracter='necesaria' if z['via']=='E3' else 'suficiente',conclusion=dict(via=z['via'],objeto=claim['metrica'] if z['via']=='E3' else 'trayectorias'))
        claim['condiciones'].append(dict(via=z['via'],predicado=pred,justificacion_ref=j,premisas=[]))
        if z.get('premisas_refutadas'):refuted.append(i)
    if original:notes.append('justificaciones sintéticas de compatibilidad; no se infieren premisas ni pruebas de los booleanos r3')
    if refuted:notes.append('resultado de premisa refutada abstracto de r3; se transporta como entrada de componente, no como dato observado')
    if 'perfiles_plan' in x:
        x['planes']={'historico':x['perfiles_plan']};x['aplicabilidad']=[r4.PLAN+'historico']
    direct=any(m.get('solo_delta') for m in x.get('modelos',[]))
    if direct and not claim.get('delta_en_E4',False):
        notes.append('frontera R01a: el testigo solo_delta histórico carece de Δ global explícita; se evalúa adaptación con Δ comprometida, no la entrada original')
        claim['delta_en_E4']=True
    if claim.get('tipo')=='atribucion' and 'E3' in claim['vias']:
        rivals={m['id'] for m in x.get('modelos',[]) if m['rol']=='rival'}
        if rivals and set(x.get('predicciones',{}))!=rivals:notes.append('frontera R11b: T0 rechaza comparación sin predicción designada por rival')
    return x,notes,refuted

def summary(z):
    result={f'E{i}':z[f'E{i}']['estado'] for i in range(1,8)}
    result['E3_por_rival']={k:{f:v.get(f) for f in ('estado','en_envolvente','en_valores_alcanzados','valor')} for k,v in z['E3'].get('por_rival',{}).items()}
    for f in ('dominio_compatible_vacio','rival_compatible','realizacion_compatible','sin_supervivientes_en_busqueda_incompleta'):
        if f in z['E4']:result[f]=z['E4'][f]
    result['modelos']={k:{'estado':m['estado'],'compatibles':m['vectores_compatibles'],'exclusion_exhaustiva':m['exclusion_exhaustiva'],'exclusion_puntos':m['exclusion_puntos'],'vectores':{v['id']:v['estado'] for v in m['vectores']}} for k,m in z['E4'].get('modelos',{}).items()}
    for f in ('testigos_indistinguibles','testigos_no_excluidos'):
        if f in z['E5']:result[f]=z['E5'][f]
    for f in ('favorece','alcance','naturaleza'):
        if f in z['E6']:result['E6_'+f]=z['E6'][f]
    return result

def compare(root):
    r3,n=load(root);cases=json.loads((root/'fixtures/casos.json').read_text());frozen=json.loads((root/'resultados/salidas.json').read_text());reports=[]
    for c in cases:
        old=r3.evaluate(c)
        if normalized(old)!=frozen[c['id']]:raise RuntimeError('r3 no reproduce su salida congelada: '+c['id'])
        if old['E1']['integridad_interna']:
            rows=r3.read_rows((root/c['archivo']).read_bytes());x,notes,refuted=adapt(c,rows)
        else:x,notes,refuted=adapt(c,[])
        new=r4.evaluate(x,e1=copy.deepcopy(old['E1']),e2=copy.deepcopy(old['E2']))
        # A11 y cualquier fixture abstracto equivalente: no inventar la fuente
        # de una refutación antigua cuyo booleano era parte de la entrada.
        if refuted and old['E1']['integridad_interna']:
            for i in refuted:
                new['condiciones'][i]['premisas'].append(dict(premisa='refutacion_abstracta_fixture_r3',ambito='familia',declaracion='a_verificar',resultado='refutada',estado_epistemico='refutada',motivo='entrada histórica, no evidencia nueva'))
            new['E6']=r4.attribution(new['E1'],new['E2'],new['E3'].get('por_rival',{}),list(new['E4'].get('modelos',{}).values()),new['E5'],new['condiciones'],x['afirmacion'],new['E4'].get('dominio_compatible_vacio',False))
            new['E6']['uso_autorizado']=new['E1']['uso_autorizado']
        a,b=summary(old),summary(new);differences={k:{'r3':a.get(k),'r4':b.get(k)} for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}
        additions={g:{m:val for m,val in metrics.items() if m not in old.get('agregados',{}).get(g,{})} for g,metrics in new.get('agregados',{}).items()};additions={g:v for g,v in additions.items() if v}
        changed_existing={g:{m:{'r3':old['agregados'][g][m],'r4':new.get('agregados',{}).get(g,{}).get(m)} for m in metrics if metrics[m]!=new.get('agregados',{}).get(g,{}).get(m)} for g,metrics in old.get('agregados',{}).items()};changed_existing={g:v for g,v in changed_existing.items() if v}
        # E2 se conserva en el replay principal para aislar S1–S6. Mostrar
        # cualquier diferencia de la comprobación física independiente aparte.
        physical=None
        if old['E1']['integridad_interna']:
            e2_new=r4.check_physical(r4.cells(rows),c['perfiles'],c.get('inicial',{}),c.get('recibo'),c.get('entradas_identicas',False))
            if e2_new['estado']!=old['E2']['estado']:physical={'r3':old['E2'],'r4':e2_new}
        reports.append(dict(id=c['id'],diferencias=differences,agregados_recuperados=additions,agregados_existentes_cambiados=changed_existing,contraste_E2=physical,adaptaciones=notes))
    return dict(archivos_r3_verificados=n,casos=len(cases),r3_reproducido=True,casos_con_diferencias=[r['id'] for r in reports if r['diferencias'] or r['agregados_existentes_cambiados']],casos_con_diferencia_E2=[r['id'] for r in reports if r['contraste_E2']],casos_frontera=[r['id'] for r in reports if any(s.startswith('frontera') for s in r['adaptaciones'])],detalle=reports)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--r3-root',type=Path,default=ROOT.parent);ap.add_argument('--salida',type=Path);args=ap.parse_args()
    result=compare(args.r3_root.resolve());out=json.dumps(result,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
    if args.salida:args.salida.write_text(out,encoding='utf8')
    else:print(out,end='')
    # No aprobar automáticamente cambios históricos de estado.
    sys.exit(1 if result['casos_con_diferencias'] or result['casos_con_diferencia_E2'] else 0)
