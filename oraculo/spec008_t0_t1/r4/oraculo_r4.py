"""Delta independiente SPEC-008 0.2.3, 9c2cfd5. Python estándar.
No importa producto ni oráculo r3. Datos finitos sintéticos; no es admisión T0.
Los identificadores de casos nunca intervienen en los cálculos.
"""
from collections import defaultdict
from operator import gt, ge, eq, ne

PASS, FAIL, PART, NONE, OUT, CAP, ABST = ('cumple','no_cumple','parcial','no_evaluado','fuera_de_alcance','fuera_de_capacidad','abstencion')
OBS = ('entregados','pendientes_fin')
METRICS = ('entregados_total','pendientes_final','pendientes_maximo')
ARMS = ('referencia','intervencion')
OPS = {'>':gt,'>=':ge,'=':eq,'!=':ne}
EQ = 'contexto_comun.entradas_identicas_entre_brazos'
INIT = 'contexto_comun.estado_inicial_declarado'
PLAN = 'perfiles_del_plan:'


def cells(rows):
    out = {}
    seen = set()
    for row in rows:
        k = (row['brazo'], row['jornada'], row['minuto'])
        if k in seen: raise ValueError(f'fila duplicada: {k}')
        seen.add(k)
        for o in ('pedidos_aceptados', *OBS):
            if row.get(o) is not None: out[(*k,o)] = row[o]
    return out


def key(g):
    arm, day = g.split(':'); return arm, int(day)


def labels(ks): return [list(k) for k in sorted(ks)]


def needed(g, metric, profiles):
    if metric not in METRICS: raise ValueError(f'métrica no soportada: {metric}')
    if g not in profiles: return None
    n=len(profiles[g]); a,d=key(g)
    if n < 1: raise ValueError('horizonte vacío')
    ts=range(n) if metric!='pendientes_final' else [n-1]
    o='entregados' if metric=='entregados_total' else 'pendientes_fin'
    return {(a,d,t,o) for t in ts}


def aggregate_value(v, ks, metric):
    if ks is None or not ks <= v.keys(): return None
    vals=[v[k] for k in sorted(ks)]
    return sum(vals) if metric=='entregados_total' else vals[0] if metric=='pendientes_final' else max(vals)


def aggregate(v, profiles):
    """S1: cada agregado exige solo sus propias celdas."""
    return {g:{m:x for m in METRICS if (x:=aggregate_value(v,needed(g,m,profiles),m)) is not None}
            for g in sorted(profiles)}


def metrics(ag, metric='entregados_total'):
    result={}
    for g,a in ag.items():
        arm,d=key(g)
        ref=ag.get(f'referencia:{d}',{})
        if arm=='intervencion' and metric in a and metric in ref: result[d]=a[metric]-ref[metric]
    return result


def mask_for(p, mask=None, obs=OBS):
    result={(*key(g),t,o) for g,seq in p.items() for t in range(len(seq)) for o in obs}
    if mask is not None:
        result={k for k in result if any(k[0]==m['brazo'] and k[1]==m['jornada'] and m['desde']<=k[2]<=m['hasta'] and k[-1] in m.get('observables',obs) for m in mask)}
    return result


def delta_needed(day, metric, p):
    a=needed(f'referencia:{day}',metric,p); b=needed(f'intervencion:{day}',metric,p)
    return None if a is None or b is None else a|b


def rows_for(p, caps, ini=None):
    """Ley finita de servicio codicioso; no llamada al ejecutor del producto."""
    ini=ini or {}; rows=[]
    for g, seq in sorted(p.items()):
        a,d=key(g); q=ini.get(g,0); c=caps[g] if isinstance(caps,dict) else caps
        if type(c) is not int or c<0 or type(q) is not int or q<0: raise ValueError('capacidad/stock no entero no negativo')
        for t,x in enumerate(seq):
            if type(x) is not int or x<0: raise ValueError('entrada no entera no negativa')
            flow=min(q+x,c); q=q+x-flow
            rows.append(dict(brazo=a,jornada=d,minuto=t,pedidos_aceptados=x,entregados=flow,pendientes_fin=q))
    return rows


def check_physical(v,p,ini,receipt=None,require_equal=False):
    """Control E2 independiente. Un faltante no es un valor discrepante.
    No exige la ley de capacidad. Compara recibos por agregado disponible.
    """
    issues=[]; complete=True
    for a,d,t,o in sorted(v):
        g=f'{a}:{d}'
        if g not in p or not 0<=t<len(p[g]): issues.append([a,d,t,o,'fuera de horizonte']); continue
        if v[a,d,t,o]<0: issues.append([a,d,t,o,'negatividad'])
    for g, seq in sorted(p.items()):
        a,d=key(g); q=ini.get(g,0)
        for t,x in enumerate(seq):
            arr,flow,z=(v.get((a,d,t,o)) for o in ('pedidos_aceptados',*OBS))
            if arr is not None and arr!=x: issues.append([a,d,t,'entrada distinta del contexto'])
            if None in (arr,flow,z): complete=False
            if None not in (q,arr,flow,z) and (flow>q+arr or z!=q+arr-flow): issues.append([a,d,t,'balance/estado inicial'])
            q=z
    if require_equal:
        res=check_premise(EQ,v,p,ini,{})
        if res['resultado']=='refutada':issues.append(['entradas distintas entre brazos',res['contraejemplo']])
        if res['resultado']=='desconocida':complete=False
    ag=aggregate(v,p)
    for g, expected in (receipt or {}).items():
        for m,x in expected.items():
            if m not in ag.get(g,{}):complete=False
            elif ag[g][m]!=x:issues.append([g,m,'recibo no coincide'])
    return dict(estado=FAIL if issues else PASS if complete else PART if v else NONE,fallos=issues,cobertura_completa=complete)


def check_premise(pid,v,p,ini,plans):
    """S4: escanear toda evidencia autorizada; un contraejemplo prevalece."""
    read=set(); bad=[]; missing=False
    if pid==EQ:
        days=sorted({key(g)[1] for g in p})
        if not days: missing=True
        for d in days:
            left=p.get(f'referencia:{d}');right=p.get(f'intervencion:{d}')
            if left is None or right is None:missing=True
            for t in range(max(len(left or []),len(right or []))):
                ks=[(a,d,t,'pedidos_aceptados') for a in ARMS];read.update(ks)
                x,y=(v.get(k) for k in ks)
                if x is None or y is None:missing=True
                elif x!=y:bad.append([d,t,x,y])
    elif pid==INIT:
        if not p:missing=True
        for g in sorted(p):
            a,d=key(g); ks=[(a,d,0,o) for o in ('pedidos_aceptados',*OBS)];read.update(ks)
            arr,flow,z=(v.get(k) for k in ks)
            if None in (arr,flow,z) or g not in ini:missing=True
            elif z+flow-arr!=ini[g]:bad.append([g,z+flow-arr,ini[g]])
    elif pid.startswith(PLAN):
        candidates=plans.get(pid[len(PLAN):])
        if candidates is None or not p:missing=True
        for g,seq in sorted(p.items()):
            ks=[(*key(g),t,'pedidos_aceptados') for t in range(len(seq))];read.update(ks)
            xs=[v.get(k) for k in ks]
            if None in xs or candidates is None:missing=True
            else:
                permitted=candidates.get(g,[]) if isinstance(candidates,dict) else candidates
                if xs not in permitted:bad.append([g,xs])
    else: return {'resultado':'desconocida','motivo':'fuera del vocabulario','lecturas':[]}
    return dict(resultado='refutada' if bad else 'desconocida' if missing else 'verificada',
                motivo='contraejemplo' if bad else 'no_evaluable' if missing else 'completa',
                contraejemplo=bad[0] if bad else None, lecturas=labels(read),faltantes=labels(read-v.keys()))


def scope(p):
    a=p.get('ambito','familia')
    if a=='familia':return ('familia',)
    if isinstance(a,dict) and set(a)=={'hipotesis'} and a['hipotesis']:
        return ('hipotesis',*sorted(set(a['hipotesis'])))
    raise ValueError('ámbito no representable')


def premise_identity(p): return (p['premisa'],scope(p))


def resolve_premise(p,v,profiles,ini,plans):
    ident=p['premisa'];decl=p['declaracion'];scope(p)
    known=ident in (EQ,INIT) or ident.startswith(PLAN)
    if decl not in ('asumida','a_verificar'):raise ValueError('declaración inválida')
    if not known and decl=='a_verificar':raise ValueError('frontera T0: fuera del vocabulario solo asumida')
    result=check_premise(ident,v,profiles,ini,plans)
    # resultado de la evidencia y declaración son ejes separados.
    return {**p,**result,'estado_epistemico':'asumida' if decl=='asumida' and result['resultado']=='desconocida' else result['resultado']}


def condition(c,claim,v,profiles,ini,plans,justifications,mask):
    """S1/S4/S5: pertinencia por identidad, lecturas auxiliares y estado por premisa."""
    pred=c['predicado'];g=f"{pred['brazo']}:{pred['jornada']}"; metric=pred['agregado']
    ks=needed(g,metric,profiles); value=aggregate_value(v,ks,metric)
    ok=None if value is None else OPS[pred['operador']](value,pred['valor'])
    j=justifications.get(c.get('justificacion_ref'),{})
    doc=bool(j.get('vigente') and j.get('clase')=='justificacion_matematica')
    # Norma: el patrón registrado cubre brazo/agregado/operador/valor, no la jornada.
    # Si la justificación también restringe jornada/unidad, se respetan esos campos.
    allowed=j.get('predicado',{}); required_keys={'brazo','agregado','operador','valor'}
    pred_ok=required_keys<=allowed.keys() and all(k in pred and pred[k]==x for k,x in allowed.items())
    target={'via':c['via'],'objeto':claim.get('metrica','entregados_total') if c['via']=='E3' else 'trayectorias'}
    declared=c.get('premisas',[]); ids={premise_identity(p) for p in declared}
    if len(ids)!=len(declared):raise ValueError('premisa duplicada en condición')
    all_required={premise_identity(p) for p in j.get('premisas_requeridas',[])}<=ids
    pertinent=bool(pred_ok and all_required and j.get('conclusion')==target and j.get('caracter') in ('necesaria','suficiente'))
    prem=[resolve_premise(p,v,profiles,ini,plans) for p in declared]
    reads=set(ks or set()) | {tuple(k) for pr in prem for k in pr['lecturas']}
    return dict(via=c['via'],predicado=pred,valor_observado=value,se_cumple=ok,
                comprobacion='no_evaluable' if ok is None else 'se_cumple' if ok else 'no_se_cumple',
                justificacion={'ref':c.get('justificacion_ref'),'acreditacion_documental':doc,'pertinencia':pertinent,
                               'comprobacion_matematica':'no_realizada','caracter':j.get('caracter'),
                               'detalle_pertinencia':{'predicado':pred_ok,'premisas':all_required,'conclusion':j.get('conclusion')==target}},
                premisas=prem,lecturas_auxiliares=labels(reads-mask),faltantes_auxiliares=labels((reads-mask)-v.keys()))


def vector_compare(vector,obs,expected,p,ini,delta_obs,delta_days,metric,tol,allowed=None,strict=False):
    """S6: delta_days se decide por modelo, no por unión de máscaras."""
    status=vector.get('ejecucion','ejecutada')
    if status!='ejecutada':return dict(id=vector['id'],estado=status,certificados=[],evaluadas=[],delta_evaluadas=[],delta_pendientes=sorted(delta_days))
    pp={g:a for g,a in p.items() if allowed is None or g in allowed}
    sim=cells(rows_for(pp,vector['capacidades'],ini));dp=metrics(aggregate(sim,pp),metric)
    compared=expected&obs.keys()&sim.keys();res=[];delta_evaluated=[];delta_pending=[]
    for k in sorted(compared):
        diff=sim[k]-obs[k]
        if abs(diff)>tol.get(k[-1],0):res.append(dict(fila=list(k),observado=obs[k],simulado=sim[k],residuo=diff))
    for day in sorted(delta_days):
        if day not in delta_obs or day not in dp:delta_pending.append(day);continue
        delta_evaluated.append(day);diff=dp[day]-delta_obs[day]
        if abs(diff)>tol.get('delta_'+metric,tol.get('delta',0)):res.append(dict(fila=['delta',day],observado=delta_obs[day],simulado=dp[day],residuo=diff))
    complete=compared==expected and not delta_pending and not strict
    state='incompatible' if res else 'compatible' if complete and (expected or delta_days) else 'indeterminado'
    dev=defaultdict(int)
    for k in compared:dev[str(k[1])]=max(dev[str(k[1])],abs(sim[k]-obs[k]))
    return dict(id=vector['id'],estado=state,certificados=res,evaluadas=labels(compared),cobertura_completa=complete,
                delta_simulado=dp,delta_evaluadas=delta_evaluated,delta_pendientes=delta_pending,
                desviacion_por_jornada=dict(dev),filas_distintas=len({tuple(r['fila'][:3]) for r in res if len(r['fila'])==4}))


def compare_model(model,obs,expected,p,ini,delta_obs,claim_delta_days,metric,tol,allowed=None):
    local=expected
    modes={};days=set();direct=set(model.get('delta_directa',[]))
    if model['rol']=='testigo':
        if 'observables' in model: local={k for k in expected if k[-1] in model['observables']}
        if 'filas' in model:local=local&{tuple(k) for k in model['filas']}
        if model.get('solo_delta'):local=set();direct=set(claim_delta_days)
        if not direct<=claim_delta_days:raise ValueError('delta directa fuera del compromiso (frontera T0)')
    for d in sorted(claim_delta_days):
        required=delta_needed(d,metric,p)
        mode='directa' if d in direct else 'derivada' if required is not None and required<=local else 'fuera_de_alcance'
        modes[d]=mode
        if mode!='fuera_de_alcance':days.add(d)
    if model['rol']=='rival' and days!=claim_delta_days:raise ValueError('máscara insuficiente para Δ (frontera T0)')
    strict=local!=expected or days!=claim_delta_days
    vectors=[vector_compare(x,obs,local,p,ini,delta_obs,days,metric,tol,allowed,strict) for x in model['vectores']]
    def ids(s):return [x['id'] for x in vectors if x['estado']==s]
    good,bad,pending,failed,unknown=[ids(x) for x in ('compatible','incompatible','pendiente','fallida','indeterminado')]
    all_bad=bool(vectors) and len(bad)==len(vectors);domain=model['alcance'];ev={tuple(k) for x in vectors for k in x['evaluadas']}
    absent=any(not any(k[-1]==o for k in local&obs.keys()) for o in {k[-1] for k in local})
    state=PASS if good else FAIL if all_bad else NONE if absent or not (good or bad or unknown) else PART
    return dict(id=model['id'],rol=model['rol'],estado=state,alcance_dominio=domain,vectores_compatibles=good,
                enumeracion_completa=not(pending or failed or unknown) and domain=='finito_exhaustivo',
                exclusion_exhaustiva=all_bad and domain=='finito_exhaustivo',exclusion_puntos=all_bad,
                pendientes=pending,fallidas=failed,indeterminadas=unknown,modo_delta=modes,proyeccion_estricta=strict,
                cobertura_realizaciones=dict(esperadas=len(vectors),ejecutadas=len(vectors)-len(pending)-len(failed),fallidas=len(failed),pendientes=len(pending)),
                cobertura_filas=dict(esperadas=labels(local),recibidas=labels(local&obs.keys()),evaluadas=labels(ev),completa=ev==local),vectores=vectors)


def witnesses(models):
    rivals=[m for m in models if m['rol']=='rival']; w=[m for m in models if m['rol']=='testigo']
    if not w:return {'estado':CAP}
    if not any(m['estado']==PASS for m in rivals):return {'estado':NONE,'motivo':'ninguna rival compatible'}
    good=[m['id'] for m in w if m['estado']==PASS];unresolved=[m['id'] for m in w if not m['exclusion_exhaustiva'] and m['estado']!=PASS]
    if good:return {'estado':FAIL,'testigos_indistinguibles':good}
    if unresolved:return {'estado':PART,'testigos_no_excluidos':unresolved}
    return {'estado':PASS,'alcance':'identificada_frente_a_testigos'}


def prediction(d,pred):
    return {k:dict(estado=NONE) if d is None else dict(estado=PASS if x['min']<=d<=x['max'] else FAIL,
            en_envolvente=x['min']<=d<=x['max'],en_valores_alcanzados=d in x['valores_alcanzados'],valor=d)
            for k,x in sorted(pred.items())}


def attribution(e1,e2,e3,models,e5,conds,claim,empty):
    """S2–S5. Conserva R04a y distingue comparación parcial de separación."""
    def r(s,why,**kw):return dict(estado=s,motivo=why,**kw)
    if e1.get('integridad_interna') is False:return r(NONE,'integridad interna')
    if e1.get('huella_externa') is False:return r(ABST,'dato no autenticado')
    if e2['estado']==FAIL:return r(ABST,'coherencia física/contexto')
    if empty:return r(FAIL,'familia declarada sin realización compatible')
    via=claim['vias'];cs={c['via']:c for c in conds};rivals=[m for m in models if m['rol']=='rival']
    yes=[k for k,v in e3.items() if v['estado']==PASS]
    w3=yes[0] if len(e3)>1 and len(yes)==1 and all(v['estado'] in (PASS,FAIL) for v in e3.values()) else None
    good=[m['id'] for m in rivals if m['estado']==PASS];w4=good[0] if len(good)==1 else None
    exclusion={m['id']:'exhaustiva' if m['exclusion_exhaustiva'] else 'puntos_explorados' if m['exclusion_puntos'] else 'no_resuelta' for m in rivals if m['id']!=w4}
    per={}
    if 'E3' in via:per['E3']={'favorece':w3,'por_rival':e3}
    if 'E4' in via:per['E4']={'compatible':w4,'compatibles':good,'exclusion':exclusion,'ajustes':{m['id']:m['vectores_compatibles'] for m in rivals}}
    details={'resultados_por_via':per}
    if any(v not in cs for v in via):return r(ABST,'condición informativa ausente',**details)
    if any(not(cs[v]['justificacion']['acreditacion_documental'] and cs[v]['justificacion']['pertinencia']) for v in via):return r(ABST,'justificación documental inválida o impertinente',**details)
    if any(cs[v]['se_cumple'] is not True for v in via):return r(ABST,'condición informativa incumplida o no evaluable',**details)
    # Cada premisa declarada en una condición de la vía es dependencia de esa
    # comparación, aun si su ámbito es una sola hipótesis. No cambia E4 ni excluye.
    prem=[{**p,'via':v} for v in via for p in cs[v]['premisas']]
    if any(p['resultado']=='refutada' for p in prem):return r(ABST,'premisa refutada',premisas_bloqueantes=[p for p in prem if p['resultado']=='refutada'],**details)
    if any(p['resultado']=='desconocida' and p['declaracion']=='a_verificar' for p in prem):return r(ABST,'premisa a verificar sin resultado',premisas_bloqueantes=[p for p in prem if p['resultado']=='desconocida' and p['declaracion']=='a_verificar'],**details)
    if claim.get('parametros')=='libres_por_jornada' and 'E4' in via:return r(ABST,'la vía E4 con parámetros libres por jornada no certifica la constancia',**details)
    if 'E3' in via:
        if any(v['estado']==NONE for v in e3.values()):return r(NONE,'predicción sin observación completa',**details)
        if w3 is None:return r(ABST,'sin separación predictiva',**details)
    if 'E4' in via:
        if len(good)>1:return r(ABST,'rivales compatibles múltiples',**details)
        if not good:
            if rivals and all(m['exclusion_exhaustiva'] for m in rivals):return r(FAIL,'ninguna rival compatible',**details)
            return r(PART,'rivales no resueltas',**details)
        if w3 and w3!=w4:return r(ABST,'vías en conflicto',**details)
        partial=[k for k,v in exclusion.items() if v!='exhaustiva']
        if partial:return r(PART,'exclusión de rivales incompleta',alcance='relativa_a_puntos_explorados',favorece=w4,rivales_no_excluidas=partial,**details)
    if not (w3 or w4):return r(ABST,'sin separación',**details)
    win=w4 or w3
    scoped={'familia':[],'hipotesis':{}}
    for p in prem:
        a=scope(p)
        if a==('familia',):scoped['familia'].append(p)
        else:
            for h in a[1:]:scoped['hipotesis'].setdefault(h,[]).append(p)
    return r(PASS,'separación condicionada',favorece=win,
             alcance='identificada_frente_a_testigos' if w4 and e5['estado']==PASS else 'preferencia_condicionada',
             naturaleza='estructural_condicionada' if w4 else 'solo_predictiva',
             condicionada_a={'vias':via,'familia':sorted(set(e3)|{m['id'] for m in rivals}),
                             'condiciones':[cs[v] for v in via],'premisas_por_ambito':scoped,
                             'premisas_verificadas':[p for p in prem if p['resultado']=='verificada'],
                             'premisas_asumidas':[p for p in prem if p['estado_epistemico']=='asumida'],
                             'en_valores_alcanzados':e3.get(win,{}).get('en_valores_alcanzados')},
             nota='no afirma constancia paramétrica ni atribución estructural' if not w4 else 'relativa a la familia y condiciones declaradas',**details)


def evaluate(case, *, e1=None, e2=None):
    """Entradas semánticas ya admitidas. E1 puede venir del r3 en replay.
    E2 opcional para aislar el delta de reglas no cambiadas; nuevos fixtures lo calculan.
    """
    e1=e1 or {'estado':PASS,'integridad_interna':True,'huella_externa':None,'origen':'sintetico','uso_autorizado':'diagnostico_matematico'}
    out={'id':case['id'],'E1':e1,'operaciones':[]}
    if not e1['integridad_interna']:
        out.update({f'E{i}':{'estado':NONE,'motivo':'integridad interna'} for i in range(2,8)});out['operaciones']=['SPEC008-OPERACION'];return out
    v=cells(case['filas']);p=case['perfiles'];ini=case.get('inicial',{});claim=case['afirmacion'];via=claim['vias'];metric=claim.get('metrica','entregados_total')
    physical=e2 if e2 is not None else check_physical(v,p,ini,case.get('recibo'),case.get('entradas_identicas',False))
    ex=mask_for(p,claim.get('mascara'),claim.get('observables',OBS));e4_mask=ex if 'E4' in via else set()
    ag=aggregate(v,p);authorized=aggregate({k:x for k,x in v.items() if k in ex},p);deltas=metrics(authorized,metric)
    out.update(E2=physical,agregados=ag,agregados_comprometidos=authorized,deltas=deltas)
    day=case.get('jornada_delta'); d=deltas.get(day)
    e3=prediction(d,case.get('predicciones',{})) if 'E3' in via else {}
    out['E3']={'estado':OUT} if 'E3' not in via else {'por_rival':e3,'estado':NONE if d is None else PASS if any(x['estado']==PASS for x in e3.values()) else FAIL}
    days=set()
    if 'E4' in via and claim.get('delta_en_E4',False):
        for day0 in sorted({k[1] for k in e4_mask}):
            arms={k[0] for k in e4_mask if k[1]==day0}
            if arms!=set(ARMS):continue
            req=delta_needed(day0,metric,p)
            if req is None or not req<=e4_mask:raise ValueError('máscara insuficiente para Δ (frontera T0)')
            days.add(day0)
    models=[compare_model(m,v,e4_mask,p,ini,deltas,days,metric,claim.get('tolerancia',{}),case.get('grupos_ejecutados')) for m in sorted(case.get('modelos',[]),key=lambda m:m['id'])] if 'E4' in via else []
    empty=bool(models) and all(m['exclusion_exhaustiva'] for m in models)
    has=any(m['estado']==PASS for m in models);has_r=any(m['estado']==PASS and m['rol']=='rival' for m in models)
    executed=[x for m in models for x in m['vectores'] if x['estado'] not in ('pendiente','fallida')]
    incomplete=any(m['pendientes'] or m['fallidas'] or m['alcance_dominio']=='muestra' for m in models)
    no_survivors=bool(executed) and all(x['estado']=='incompatible' for x in executed) and incomplete and not has
    out['E4']={'estado':OUT} if 'E4' not in via else dict(estado=FAIL if empty else PASS if has else NONE if all(m['estado']==NONE for m in models) else PART,modelos={m['id']:m for m in models},dominio_compatible_vacio=empty,rival_compatible=has_r,realizacion_compatible=has,sin_supervivientes_en_busqueda_incompleta=no_survivors,estado_es_auxiliar=True)
    e5=witnesses(models) if 'E4' in via and claim.get('tipo')=='atribucion' else {'estado':OUT};out['E5']=e5
    conds=[condition(c,claim,v,p,ini,case.get('planes',{}),case.get('justificaciones',{}),ex) for c in claim.get('condiciones',[])]
    out['condiciones']=conds
    out['E6']=attribution(e1,physical,e3,models,e5,conds,claim,empty) if claim['tipo']=='atribucion' else {'estado':OUT}
    # E7 explícita no sustituye la evaluación automática de premisas de R11a.
    checks={pid:check_premise(pid,v,p,ini,case.get('planes',{})) for pid in case.get('aplicabilidad',[])}
    if checks:
        ss={x['resultado'] for x in checks.values()};out['E7']={'estado':FAIL if 'refutada' in ss else PART if 'desconocida' in ss else PASS,'predicados':checks}
    else:out['E7']={'estado':OUT}
    primitive={k for k in v if k[-1] in OBS};out['cobertura']={'esperadas':labels(e4_mask),'recibidas':labels(e4_mask&primitive),'fuera_de_alcance':labels(primitive-e4_mask),'filas_fuera_de_alcance':len({k[:3] for k in primitive-e4_mask})}
    if case.get('presupuesto_agotado') or any(m['fallidas'] for m in models):out['operaciones'].append('SPEC008-OPERACION')
    for i in range(2,8):out[f'E{i}']['uso_autorizado']=e1.get('uso_autorizado')
    return out
