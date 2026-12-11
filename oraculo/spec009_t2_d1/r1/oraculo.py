"""Referencia independiente GPT-Web para SPEC-009 0.1.0, T2/D1.
Solo matemática finita y política; admisión documental y registro son externos.
Python >= 3.10; sin imports de Buffalo-Lab ni del oráculo Astra.
"""
from itertools import product
from fractions import Fraction

# Tabla de cierres escrita por inspección, stock inicial 0..6;
# columnas u=0,1,2. No se emplea la ecuación del producto.
TABLE = {
 'A0': ((0,0,0),(0,0,1),(0,1,2),(1,2,3),(2,3,4),(3,4,5),(4,5,6)),
 'A1': ((0,0,0),(0,0,0),(0,1,1),(1,2,2),(2,3,3),(3,4,4),(4,5,5)),
 'B3': ((0,0,0),(0,0,0),(0,0,0),(1,0,0),(2,1,1),(3,2,2),(4,3,3)),
 'B4': ((0,0,0),(0,0,0),(0,0,0),(1,0,0),(2,1,0),(3,2,1),(4,3,2)),
}
IDS = tuple(TABLE)

def _stock(s):
    if type(s) is not int or not 0 <= s <= 6:
        raise ValueError('stock fuera del dominio tabulado 0..6')

def _level(u):
    if type(u) is not int or u not in (0,1,2):
        raise ValueError('nivel no admitido')

def closure(l, s, u):
    _stock(s); _level(u)
    return TABLE[l][s][u]

def projection(ids, q=(6,0,2)):
    s, ref, intervention = q
    _stock(s); _level(ref); _level(intervention)
    ids = sorted(set(ids))
    by_law = {l: closure(l,s,intervention)-closure(l,s,ref) for l in ids}
    e = sorted(set(by_law.values()))
    signs = sorted({(v>0)-(v<0) for v in e})
    return {'F':ids,'E':e,'S':signs,'delta_by_law':by_law,
            'effect_witnesses':{str(v):[l for l in ids if by_law[l]==v] for v in e},
            'sign_witnesses':{str(v):[l for l in ids if (by_law[l]>0)-(by_law[l]<0)==v] for v in signs},
            'status':'family_incompatible' if not ids else 'sign_robust' if len(signs)==1 else 'sign_open'}

def evaluate(rows=(), q=(6,0,2), ids=IDS, pending=()):
    """Rows are normalized abstract fixtures: admitted with default-positive fixture flags, overridden explicitly.
    Pending laws are not evaluated; authorized contradiction elsewhere is not guessed.
    This is not an authority, hash, source or transport verification service.
    """
    ids = sorted(set(ids)); pending=set(pending)
    if not pending <= set(ids): raise ValueError('unknown pending law')
    usable=[]; diagnostics=[]
    for r in rows:
        why=None
        if not r.get('integrity',True): why='integrity'
        elif not r.get('authorized',True) or not r.get('pertinent',True): why='authorization_or_pertinence'
        elif r.get('z') is None: why='missing'
        else:
            _stock(r['s']); _level(r['u'])
            if type(r['z']) is not int or not 0<=r['z']<=r['s']: why='physical_invalid'
            elif not r.get('transport',True): why='transport'
        if why is None: usable.append(r)
        diagnostics.append({'id':r['id'],'used':why is None,'reason':why})
    witnesses={}; survive=[]
    for l in ids:
        if l in pending: continue
        contradictions=[{'id':r['id'],'predicted':closure(l,r['s'],r['u']), 'observed':r['z'], 'residual':closure(l,r['s'],r['u'])-r['z']} for r in usable if closure(l,r['s'],r['u'])!=r['z']]
        if contradictions: witnesses[l]=contradictions
        else: survive.append(l)
    p=projection(survive,q)
    if pending:
        p={'F':None,'E':None,'S':None,'status':'enumeration_incomplete', 'evaluated_survivors':p,'pending':sorted(pending)}
    return {**p,'exclusions':witnesses,'diagnostics':diagnostics}

def menu(s=6):
    return [{'id':f'u{u}','u':u,'s':s,'cost':c,'feasible':True,'transport':True} for u,c in enumerate((0,1,3))]

def acquisition(ids, q=(6,0,2), actions=None, budget=1):
    ids=sorted(set(ids)); p=projection(ids,q); actions=menu() if actions is None else actions
    if type(budget) is not int or budget<0: raise ValueError('invalid budget')
    entries=[]; eligible=[]
    for a in actions:
        if not a.get('id'): raise ValueError('action identity required')
        reasons=[]; cells={}; w=None
        s=a.get('s'); u=a.get('u'); cost=a.get('cost')
        if s is None: reasons.append('availability_unknown')
        if not a.get('feasible',False): reasons.append('not_feasible')
        if not a.get('transport',False): reasons.append('transport')
        if cost is None: reasons.append('cost_unknown')
        elif type(cost) is not int or cost<0: raise ValueError('invalid cost')
        elif cost>budget: reasons.append('budget')
        if s is not None and ids and a.get('transport',False):
            _stock(s); _level(u)
            for y in sorted({closure(l,s,u) for l in ids}):
                subset=[l for l in ids if closure(l,s,u)==y]
                cells[str(y)]=projection(subset,q)
            w=max(len(c['S']) for c in cells.values())
        benefit=w is not None and w<len(p['S'])
        e={'id':a['id'],'cost':cost,'s':s,'u':u,'W':w,'cells':cells,'reasons':reasons,'strict_benefit':benefit}
        entries.append(e)
        if not reasons and benefit: eligible.append(e)
    if len({e['id'] for e in entries})!=len(entries): raise ValueError('duplicate action id')
    if not ids: status='family_incompatible'; best=[]
    elif len(p['S'])==1: status='question_resolved'; best=[]
    elif not eligible: status='no_informative_feasible_action'; best=[]
    else:
        status='acquire'; key=min((e['W'],e['cost']) for e in eligible)
        best=[e['id'] for e in eligible if (e['W'],e['cost'])==key]
    return {'status':status,'chosen':best[0] if best else None,'cooptimal':best,'actions':entries,'budget':budget}

def comparators(ids,q=(6,0,2),actions=None,budget=1):
    """One-step action references. No outcome revealed to a chooser."""
    a=acquisition(ids,q,actions,budget); feasible=[e for e in a['actions'] if not e['reasons']]
    basal=next((e for e in feasible if e['u']==0),None)
    expensive=max(feasible,key=lambda e:e['cost'],default=None)
    if not ids or len(projection(ids,q)['S'])==1: basal=expensive=None
    def describe(e):
        return None if e is None else {'id':e['id'],'W':e['W'],'cost':e['cost'],'cells':e['cells']}
    return {'no_acquire':{'W':len(projection(ids,q)['S']),'cost':0},'always_basal':describe(basal),'most_expensive_feasible':describe(expensive),'minimax':describe(next((e for e in a['actions'] if e['id']==a['chosen']),None))}
