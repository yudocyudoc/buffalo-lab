"""Referencia finita SPEC-008 0.2.1. Solo stdlib; no es el registro ni el ejecutor.
Los casos son entradas JSON; ninguna regla depende de su ID ni de nombres de hipótesis.
"""
import csv, hashlib, io, json, operator
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
PASS, FAIL, PART, NONE, OUT, CAP, ABST = ('cumple','no_cumple','parcial','no_evaluado','fuera_de_alcance','fuera_de_capacidad','abstencion')
OBS = ('entregados','pendientes_fin')
ARMS = ('referencia','intervencion')

def sha(b): return hashlib.sha256(b).hexdigest()
def read_rows(b):
    rows = []
    for r in csv.DictReader(io.StringIO(b.decode('utf8'))):
        rows.append(dict(brazo=r.get('brazo','referencia'), jornada=int(r['jornada']), minuto=int(r['minuto']), **{k:int(r[k]) for k in ('pedidos_aceptados',*OBS) if r.get(k) not in (None,'')}))
    return rows

def csv_bytes(rows):
    f=io.StringIO(newline=''); w=csv.DictWriter(f,fieldnames=['brazo','jornada','minuto','pedidos_aceptados',*OBS],lineterminator='\n');w.writeheader();w.writerows(rows);return f.getvalue().encode()

def trayectoria(a,c,q=0):
    if type(c) is not int or c<0 or type(q) is not int or q<0: raise ValueError('capacidad/stock no entero no negativo')
    out=[]
    for x in a:
        if type(x) is not int or x<0: raise ValueError('entrada no entera no negativa')
        d=min(q+x,c); q=q+x-d; out.append((d,q))
    return out

def rows_for(profiles,caps,initial=None):
    initial=initial or {}; result=[]
    for key,a in sorted(profiles.items()):
        arm,day=key.split(':'); c=caps[key] if isinstance(caps,dict) else caps
        for t,(d,q) in enumerate(trayectoria(a,c,initial.get(key,0))):
            result.append(dict(brazo=arm,jornada=int(day),minuto=t,pedidos_aceptados=a[t],entregados=d,pendientes_fin=q))
    return result

def key(r): return (r['brazo'],r['jornada'],r['minuto'])
def labels(ks): return [list(k) for k in sorted(ks)]
def group(rows):
    g=defaultdict(list)
    for r in rows: g[f"{r['brazo']}:{r['jornada']}"] .append(r)
    return {k:sorted(v,key=lambda r:r['minuto']) for k,v in g.items()}

def aggregate(rows,profiles):
    g=group(rows); result={}
    for k,a in sorted(profiles.items()):
        rr=g.get(k,[])
        if [r['minuto'] for r in rr]!=list(range(len(a))) or any(not all(o in r for o in OBS) for r in rr):continue
        result[k]={'entregados_total':sum(r['entregados'] for r in rr),'pendientes_final':rr[-1]['pendientes_fin'],'pendientes_maximo':max(r['pendientes_fin'] for r in rr)}
    return result

def metrics(ag):
    return {int(k.split(':')[1]):ag[k]['entregados_total']-ag['referencia:'+k.split(':')[1]]['entregados_total'] for k in ag if k.startswith('intervencion:') and 'referencia:'+k.split(':')[1] in ag}

def check_phys(rows,profiles,initial,receipt=None,entradas_identicas=False):
    issues=[]; complete=True; g=group(rows)
    for k,rr in g.items():
        if k not in profiles: issues.append([k,'grupo inesperado']);continue
        q=initial.get(k,0); last=-1
        for r in rr:
            t=r['minuto']; a=r.get('pedidos_aceptados');d=r.get('entregados');z=r.get('pendientes_fin')
            if t<0 or t>=len(profiles[k]) or t<=last:issues.append([k,t,'tiempo invalido o duplicado']);continue
            if a!=profiles[k][t]:issues.append([k,t,'entrada distinta'])
            if None in (a,d,z):complete=False;q=None;last=t;continue
            if min(a,d,z)<0:issues.append([k,t,'negatividad'])
            if t!=last+1:q=None;complete=False
            if q is not None and (d>q+a or z!=q+a-d):issues.append([k,t,'balance/estado inicial'])
            q=z;last=t
        if len(rr)!=len(profiles[k]):complete=False
    if set(g)!=set(profiles):complete=False
    if entradas_identicas:
        # La concordancia con el perfil propio no sustituye el contexto común entre brazos.
        for day in sorted({r['jornada'] for r in rows}):
            left={r['minuto']:r.get('pedidos_aceptados') for r in g.get(f'referencia:{day}',[])}
            right={r['minuto']:r.get('pedidos_aceptados') for r in g.get(f'intervencion:{day}',[])}
            for t in sorted(left.keys() & right.keys()):
                if left[t] is not None and right[t] is not None and left[t]!=right[t]:issues.append([day,t,'entradas distintas entre brazos'])
    ag=aggregate(rows,profiles)
    if receipt:
        for k,v in receipt.items():
            if k in ag and ag[k]!=v:issues.append([k,'recibo no coincide'])
            elif k not in ag:complete=False
    return {'estado':FAIL if issues else PASS if complete else PART if rows else NONE,'fallos':issues,'cobertura_completa':complete}

def source(b,meta):
    actual=sha(b); internal=actual==meta['sha_interno']; ext=meta.get('sha_externo'); external=ext is None or actual==ext
    proc=meta.get('procedencia'); closure=meta.get('cierre',[]); fict='ficticio' in meta.get('limitaciones',[]) or any('ficticio' in x.get('limitaciones',[]) for x in closure)
    if proc=='simulado' or any(x.get('procedencia')=='simulado' for x in closure):origin='simulado'
    elif proc=='importado' and meta.get('canal')=='importador' and meta.get('soporte')=='EVIDENCED' and not fict:origin='empirico'
    else:origin='sintetico'
    use=None if not internal else 'diagnostico_matematico' if not external or origin!='empirico' else 'empirico_autenticado' if ext else 'empirico_sin_huella_externa'
    return dict(estado=PASS if internal and external else FAIL,sha_actual=actual,integridad_interna=internal,huella_externa=None if ext is None else external,origen=origin,uso_autorizado=use)

def mask_for(profiles,mask=None,obs=OBS):
    k=set((arm,int(day),t,o) for g,a in profiles.items() for arm,day in [g.split(':')] for t in range(len(a)) for o in obs)
    if mask is not None:k={x for x in k if any(x[0]==m['brazo'] and x[1]==m['jornada'] and m['desde']<=x[2]<=m['hasta'] for m in mask)}
    return k

def values(rows):return {(*key(r),o):r[o] for r in rows for o in OBS if o in r}

def vector_compare(v,observed,expected,profiles,initial,delta_obs,include_delta,allowed=None,tol=None):
    if v.get('ejecucion','ejecutada')!='ejecutada':return dict(id=v['id'],estado=v['ejecucion'],certificados=[],evaluadas=[])
    p={k:a for k,a in profiles.items() if allowed is None or k in allowed}
    sim=rows_for(p,v['capacidades'],initial);pred=values(sim); delta_pred=metrics(aggregate(sim,p));comparables=expected & observed.keys() & pred.keys();tol=tol or {}; residuals=[]
    for k in sorted(comparables):
        d=pred[k]-observed[k]
        if abs(d)>tol.get(k[-1],0):residuals.append(dict(fila=list(k),observado=observed[k],simulado=pred[k],residuo=d))
    delta_complete=True
    if include_delta:
        for day in sorted({int(k.split(':')[1]) for k in profiles if k.startswith('intervencion:')}):
            if day not in delta_obs or day not in delta_pred:delta_complete=False;continue
            d=delta_pred[day]-delta_obs[day]
            if abs(d)>tol.get('delta',0):residuals.append(dict(fila=['delta',day],observado=delta_obs[day],simulado=delta_pred[day],residuo=d))
    complete=comparables==expected and delta_complete
    status='incompatible' if residuals else 'compatible' if complete and (expected or include_delta) else 'indeterminado'
    per_day=defaultdict(int)
    for k in comparables:per_day[str(k[1])]=max(per_day[str(k[1])],abs(pred[k]-observed[k]))
    return dict(id=v['id'],estado=status,certificados=residuals,evaluadas=labels(comparables),cobertura_completa=complete,delta_simulado=delta_pred,desviacion_por_jornada=dict(per_day),filas_distintas=len({tuple(r['fila'][:3]) for r in residuals if len(r['fila'])==4}))

def compare_model(model,observed,expected,profiles,initial,delta_obs,include_delta,allowed,tol):
    # Testigo limitado: solo permite comparar lo declarado; no puede acreditar compatibilidad total.
    limited=model.get('solo_delta',False); local_expected=set() if limited else expected
    vectors=[vector_compare(v,observed,local_expected,profiles,initial,delta_obs,include_delta or limited,allowed,tol) for v in model['vectores']]
    if limited and expected:
        for v in vectors:
            if v['estado']=='compatible':v['estado']='indeterminado';v['cobertura_completa']=False
    good=[v['id'] for v in vectors if v['estado']=='compatible'];bad=[v['id'] for v in vectors if v['estado']=='incompatible']; pending=[v['id'] for v in vectors if v['estado']=='pendiente']; failed=[v['id'] for v in vectors if v['estado']=='fallida'];unknown=[v['id'] for v in vectors if v['estado']=='indeterminado'];domain=model['alcance'];all_bad=bool(vectors) and len(bad)==len(vectors)
    complete=not pending and not failed;excluded=all_bad and domain=='finito_exhaustivo';evaluated={tuple(k) for v in vectors for k in v.get('evaluadas',[])}
    # Ausencia total de un observable comprometido: no_evaluado, salvo certificado suficiente
    absent=any(not any(k[-1]==o for k in expected & observed.keys()) for o in {k[-1] for k in expected})
    status=PASS if good else FAIL if all_bad else NONE if absent or not any(v['estado'] in ('compatible','incompatible','indeterminado') for v in vectors) else PART
    return dict(id=model['id'],rol=model['rol'],estado=status,alcance_dominio=domain,vectores_compatibles=good,enumeracion_completa=complete and domain=='finito_exhaustivo' and not unknown,exclusion_exhaustiva=excluded,exclusion_puntos=all_bad,pendientes=pending,fallidas=failed,indeterminadas=unknown,cobertura_realizaciones=dict(esperadas=len(vectors),ejecutadas=len(vectors)-len(pending)-len(failed),fallidas=len(failed),pendientes=len(pending)),cobertura_filas=dict(esperadas=labels(expected),recibidas=labels(expected & observed.keys()),evaluadas=labels(evaluated),completa=evaluated==expected),vectores=vectors)

def witnesses(models):
    rivals=[m for m in models if m['rol']=='rival']; w=[m for m in models if m['rol']=='testigo']
    if not w:return {'estado':CAP}
    if not any(m['estado']==PASS for m in rivals):return {'estado':NONE,'motivo':'ninguna rival compatible'}
    good=[m['id'] for m in w if m['estado']==PASS]; unresolved=[m['id'] for m in w if not m['exclusion_exhaustiva'] and m['estado']!=PASS]
    if good:return {'estado':FAIL,'testigos_indistinguibles':good}
    if unresolved:return {'estado':PART,'testigos_no_excluidos':unresolved}
    return {'estado':PASS,'alcance':'identificada_frente_a_testigos'}

def prediction(d,pred):
    if d is None:return {k:{'estado':NONE} for k in sorted(pred)}
    return {k:dict(estado=PASS if p['min']<=d<=p['max'] else FAIL,en_envolvente=p['min']<=d<=p['max'],en_valores_alcanzados=d in p['valores_alcanzados'],valor=d) for k,p in sorted(pred.items())}

OPS={'>':operator.gt,'>=':operator.ge,'=':operator.eq,'!=':operator.ne}
def condition(c,ag):
    val=ag.get(c['grupo'],{}).get(c['observable']);ok=None if val is None else OPS[c['op']](val,c['valor'])
    return dict(via=c['via'],observable=c['observable'],valor_observado=val,se_cumple=ok,justificacion_valida=c.get('justificada',False),premisas_refutadas=c.get('premisas_refutadas',False))

def attribution(e1,e2,e3,models,e5,conds,claim,empty):
    def r(s,why,**kw):return dict(estado=s,motivo=why,**kw)
    if e1['huella_externa'] is False:return r(ABST,'dato no autenticado')
    if e2['estado']==FAIL:return r(ABST,'coherencia física/contexto')
    if empty:return r(FAIL,'familia declarada sin realización compatible')
    via=claim['vias']; cs={c['via']:c for c in conds}
    if any(v not in cs or not cs[v]['justificacion_valida'] or cs[v]['premisas_refutadas'] or cs[v]['se_cumple'] is not True for v in via):return r(ABST,'condición informativa ausente, inválida, refutada o incumplida')
    if claim.get('parametros')=='libres_por_jornada':return r(ABST,'parámetros no compartidos')
    winner3=None;winner4=None;partial=[]
    if 'E3' in via:
        yes=[k for k,v in e3.items() if v['estado']==PASS]
        if any(v['estado']==NONE for v in e3.values()):return r(NONE,'predicción sin observación completa')
        if len(yes)==1 and len(e3)>1:winner3=yes[0]
        else:return r(ABST,'sin separación predictiva')
    if 'E4' in via:
        rivals=[m for m in models if m['rol']=='rival'];good=[m['id'] for m in rivals if m['estado']==PASS]
        if len(good)>1:return r(ABST,'rivales compatibles múltiples')
        if not good:
            if rivals and all(m['exclusion_exhaustiva'] for m in rivals):return r(FAIL,'ninguna rival compatible')
            return r(PART,'rivales no resueltas')
        winner4=good[0];partial=[m['id'] for m in rivals if m['id']!=winner4 and not m['exclusion_exhaustiva']]
        if partial:return r(PART,'exclusión de rivales incompleta',alcance='relativa_a_puntos_explorados',favorece=winner4,rivales_no_excluidas=partial)
    if winner3 and winner4 and winner3!=winner4:return r(ABST,'vías en conflicto')
    if not (winner3 or winner4):return r(ABST,'sin separación')
    win=winner4 or winner3
    return r(PASS,'separación condicionada',favorece=win,alcance='identificada_frente_a_testigos' if winner4 and e5['estado']==PASS else 'preferencia_condicionada',naturaleza='estructural_condicionada' if winner4 else 'solo_predictiva',condicionada_a={'vias':via,'en_valores_alcanzados':e3.get(win,{}).get('en_valores_alcanzados')})

def lineage(graph,start,target):
    paths=[]
    def visit(n,path):
        if n in path: return
        now=path+[n]
        if n==target:paths.append(now);return
        for nxt in sorted(graph.get(n,[])):visit(nxt,now)
    visit(start,[]);return sorted(paths)

def evaluate(case):
    b=(ROOT/case['archivo']).read_bytes();e1=source(b,case['fuente']);out={'id':case['id'],'E1':e1,'operaciones':[]}
    if not e1['integridad_interna']:
        out.update({f'E{i}':{'estado':NONE,'motivo':'integridad interna'} for i in range(2,8)});out['operaciones']=['SPEC008-OPERACION'];return out
    rows=read_rows(b);p=case['perfiles'];ini=case.get('inicial',{});claim=case['afirmacion'];via=claim['vias'];ag=aggregate(rows,p);deltas=metrics(ag);d=deltas.get(case.get('jornada_delta'));e2=check_phys(rows,p,ini,case.get('recibo'),case.get('entradas_identicas',False));out.update(E2=e2,agregados=ag,deltas=deltas)
    e3=prediction(d,case.get('predicciones',{})) if 'E3' in via else {};out['E3']={'estado':OUT} if 'E3' not in via else {'por_rival':e3,'estado':NONE if d is None else PASS if any(x['estado']==PASS for x in e3.values()) else FAIL}
    ex=mask_for(p,claim.get('mascara'),claim.get('observables',OBS)) if 'E4' in via else set();obs=values(rows);models=[]
    if 'E4' in via:
        models=[compare_model(m,obs,ex,p,ini,deltas,claim.get('delta_en_E4',False),case.get('grupos_ejecutados'),claim.get('tolerancia')) for m in sorted(case['modelos'],key=lambda m:m['id'])]
    # No confundir «no se encontró» con «se excluyó»; R09 requiere certificados de todos.
    empty=bool(models) and all(m['exclusion_exhaustiva'] for m in models)
    has=any(m['estado']==PASS for m in models);has_r=any(m['estado']==PASS and m['rol']=='rival' for m in models)
    # R09: cobertura de filas insuficiente no implica búsqueda de realizaciones incompleta.
    search_incomplete=any(m['pendientes'] or m['fallidas'] or m['alcance_dominio']=='muestra' for m in models)
    executed=[v for m in models for v in m['vectores'] if v['estado'] not in ('pendiente','fallida')]
    # Convención conservadora: sin supervivientes solo si se examinó al menos un vector
    # y cada vector ejecutado tiene certificado de refutación. No equivale a vacío.
    no_survivors=bool(executed) and all(v['estado']=='incompatible' for v in executed) and search_incomplete and not has
    out['E4']={'estado':OUT} if 'E4' not in via else dict(estado=FAIL if empty else PASS if has else NONE if all(m['estado']==NONE for m in models) else PART,modelos={m['id']:m for m in models},dominio_compatible_vacio=empty,rival_compatible=has_r,realizacion_compatible=has,sin_supervivientes_en_busqueda_incompleta=no_survivors,estado_es_auxiliar=True)
    # E5 relativo a la afirmación completa, no al subconjunto que el testigo haya elegido.
    e5=witnesses(models) if 'E4' in via and claim.get('tipo')=='atribucion' else {'estado':OUT};out['E5']=e5
    conds=[condition(c,ag) for c in claim.get('condiciones',[])];out['condiciones']=conds
    out['E6']=attribution(e1,e2,e3,models,e5,conds,claim,empty) if claim['tipo']=='atribucion' else {'estado':OUT}
    # E7 únicamente controles declarados, sin inferir transporte.
    if 'perfiles_plan' in case:
        plan=case['perfiles_plan'];within=all(a in plan for a in p.values());out['E7']={'estado':PASS if within else FAIL,'perfil_fuera_del_plan':not within}
    else:out['E7']={'estado':OUT}
    out['cobertura']={'esperadas':labels(ex),'recibidas':labels(ex & obs.keys()),'fuera_de_alcance':labels(obs.keys()-ex),'filas_fuera_de_alcance':len({k[:3] for k in obs.keys()-ex})}
    for field,rev in case.get('revisiones',{}).items():out.setdefault('momentos',{})[field]='prospectivo' if rev<case['revision_fuente'] else 'retrospectivo'
    if 'E4' in via:out.setdefault('momentos',{})['diagnostico']='retrospectivo'
    if claim['tipo']=='atribucion':out.setdefault('momentos',{})['atribucion']='prospectivo' if 'E4' not in via and all(out.get('momentos',{}).get(k)=='prospectivo' for k in ('prediccion','compromiso','regla')) else 'retrospectivo'
    if case.get('presupuesto_agotado') or any(m['fallidas'] for m in models):out['operaciones'].append('SPEC008-OPERACION')
    if case.get('linaje'):
        l=case['linaje'];routes=lineage(l['grafo'],l['parametro'],l['fuente']);out['linaje']={'rutas':routes,'advertencia':'posible reutilización dentro de la muestra' if routes else None,'tipos':['directo' if len(r)==2 else 'indirecto' for r in routes]}
    for i in range(2,8):out[f'E{i}']['uso_autorizado']=e1['uso_autorizado']
    return out

def main():
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('--salida',type=Path,default=None);args=ap.parse_args()
    cases=json.loads((ROOT/'fixtures/casos.json').read_text());res={c['id']:evaluate(c) for c in cases}
    text=json.dumps(res,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
    if args.salida:args.salida.write_text(text,encoding='utf8')
    else:print(text,end='')
if __name__=='__main__':main()
