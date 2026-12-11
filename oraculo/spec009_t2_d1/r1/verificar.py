"""Generate fixed JSON cases and verify manual expectations, then cross-check independently."""
import json
from pathlib import Path
from itertools import combinations, product, permutations
from oraculo import IDS,TABLE,closure,projection,evaluate,menu,acquisition,comparators

HERE=Path(__file__).parent
cases=[]
def row(id,u,s,z,**kw):return dict(id=id,u=u,s=s,z=z,**kw)
def ev(id,rows=(),q=(6,0,2),F=None,E=None,S=None,status=None,pending=()):
    r=evaluate(rows,q,pending=pending)
    assert (r['F'],r['E'],r['S'])==(F,E,S),(id,r)
    if status: assert r['status']==status,(id,r)
    cases.append({'case':id,'kind':'projection','input':{'rows':list(rows),'q':q,'pending':list(pending)},'expected':r})
    return r
ALL=list(IDS); BOTH=[-2,-1,1,2]; SIG=[-1,1]
def ac(id,ids=IDS,q=(6,0,2),actions=None,budget=1,chosen=None,W=None,status=None,cooptimal=None):
    a=acquisition(ids,q,actions,budget)
    assert a['chosen']==chosen,(id,a)
    if status: assert a['status']==status,(id,a)
    if W is not None: assert [e['W'] for e in a['actions']]==W,(id,a)
    if cooptimal is not None: assert a['cooptimal']==cooptimal
    cases.append({'case':id,'kind':'acquisition','input':{'ids':list(ids),'q':q,'actions':menu() if actions is None else actions,'budget':budget},'expected':a,'comparators':comparators(ids,q,actions,budget)})
    return a

ev('T2-01',F=ALL,E=BOTH,S=SIG,status='sign_open')
ev('T2-02',[row(f'b{i}',0,6,4,root=f'root{i}') for i in range(100)],F=ALL,E=BOTH,S=SIG)
ac('T2-03',chosen='u1',W=[2,1,1]);ac('T2-04',budget=3,chosen='u1',W=[2,1,1]);ac('T2-05',budget=0,chosen=None,W=[2,1,1],status='no_informative_feasible_action')
for id,z,F,E,S in [('T2-06',3,['B3','B4'],[-2,-1],[-1]),('T2-07',5,['A0','A1'],[1,2],[1])]:
    ev(id,[row('s',1,6,z)],F=F,E=E,S=S,status='sign_robust');ac(id+'-stop',F,chosen=None,status='question_resolved')
r=ev('T2-08',[row('s',1,6,4)],F=[],E=[],S=[],status='family_incompatible');assert len(r['exclusions'])==4
ac('T2-08-stop',[],chosen=None,status='family_incompatible')
r=ev('T2-09',[row('s1',1,6,3,root='a'),row('s2',1,6,5,root='b')],F=[],E=[],S=[]);assert {x['id'] for x in r['exclusions']['A0']}=={'s1'} and {x['id'] for x in r['exclusions']['B4']}=={'s2'}
ev('T2-10',[row('s',1,1,0)],F=ALL,E=BOTH,S=SIG);ac('T2-10-menu',actions=menu(1),budget=3,chosen=None,W=[2,2,2]);
ev('T2-11',q=(1,0,1),F=ALL,E=[0],S=[0]);ac('T2-11-stop',q=(1,0,1),chosen=None,status='question_resolved')
ev('T2-12',q=(1,0,2),F=ALL,E=[0,1],S=[0,1]);
ev('T2-13',[row('missing',1,6,None),row('valid',1,6,3)],F=['B3','B4'],E=[-2,-1],S=[-1]);
ev('T2-13-only-missing',[row('missing',1,6,None)],F=ALL,E=BOTH,S=SIG)
for z in (-1,7):
    r=ev(f'T2-14-{z}',[row('bad',1,6,z)],F=ALL,E=BOTH,S=SIG);assert r['diagnostics'][0]['reason']=='physical_invalid'
for flag in ('integrity','authorized','pertinent','transport'):
    r=ev('T2-15-'+flag,[row('bad',1,6,5,**{flag:False}),row('valid',1,6,3)],F=['B3','B4'],E=[-2,-1],S=[-1]);assert not r['diagnostics'][0]['used']
ac('T2-16',actions=[dict(x,transport=False) for x in menu()],chosen=None,W=[None,None,None]);ac('T2-16-availability',actions=[dict(x,s=None) for x in menu()],chosen=None,W=[None,None,None])
ac('T2-17-cost',actions=[dict(x,cost=None) for x in menu()],chosen=None,W=[2,1,1]);ac('T2-17-menu',actions=[],chosen=None,W=[])
for perm in permutations(IDS):assert evaluate([row('x',1,6,3)],ids=perm)['F']==['B3','B4']
for perm in permutations([row('b',0,6,4),row('m',1,6,3),row('m2',1,6,3)]):assert evaluate(perm)['E']==[-2,-1]
# Rename oracle output labels through a bijection; product must transport them, not use IDs as semantics.
cases.append({'case':'T2-18','kind':'metamorphic','input':{'permutations':24,'row_permutations':6,'rename':{'A0':'z','A1':'y','B3':'x','B4':'w'}},'expected':{'F_after_z3':['w','x'],'E':[-2,-1],'S':[-1],'chosen':'u1'}})
r=ev('T2-19',F=ALL,E=BOTH,S=SIG);assert r['delta_by_law']=={'A0':2,'A1':1,'B3':-1,'B4':-2}
ev('T2-20',[row('r',1,6,4)],F=None,E=None,S=None,pending=['A0'],status='enumeration_incomplete')
for l,s,u in product(IDS,range(7),range(3)):
    z=closure(l,s,u);assert 0<=z<=s
cases.append({'case':'T2-23','kind':'physical_table','expected':{'entries':84,'table':TABLE}})
a=menu();a.append(dict(a[1],id='same_cost_other_s1'));ac('T2-24',actions=a,chosen='u1',W=[2,1,1,1],cooptimal=['u1','same_cost_other_s1'])
# Extra discriminatory condition: an action with low stock can yield a robust sign on one branch
# but does not guarantee improvement in worst case. Compare mixed menu stocks.
a=menu(1);a[1]['s']=6;ac('EX-mixed-stocks',actions=a,budget=3,chosen='u1',W=[2,1,2])
# Independent arithmetic check of literal table and effect sets on all subsets and target pairs.
capacities={'A0':(2,1,0),'A1':(2,1,1),'B3':(2,3,3),'B4':(2,3,4)}
for l,s,u in product(IDS,range(7),range(3)):
    d=min(s,capacities[l][u]);assert closure(l,s,u)==s-d and d+closure(l,s,u)==s
n=0
for k in range(5):
 for ids in combinations(IDS,k):
  for s,a,b in product(range(7),range(3),range(3)):
   expected=sorted({min(s,capacities[l][a])-min(s,capacities[l][b]) for l in ids})
   assert projection(ids,(s,a,b))['E']==expected;n+=1
# All one-step partitions, subsets and target configurations, independent set-based formula.
m=0
for k in range(1,5):
 for ids in combinations(IDS,k):
  for sq,sm,ref,it in product(range(7),range(7),range(3),range(3)):
   def sign(l):
    v=min(sq,capacities[l][ref])-min(sq,capacities[l][it]);return (v>0)-(v<0)
   expected=[]
   for u in range(3):
    cells=[{sign(l) for l in ids if min(sm,capacities[l][u])==d} for d in range(sm+1)]
    expected.append(max(map(len,cells)))
   result=acquisition(ids,(sq,ref,it),menu(sm),3)
   assert [x['W'] for x in result['actions']]==expected
   scores=[(w,c,u) for u,(w,c) in enumerate(zip(expected,(0,1,3))) if w<len({sign(l) for l in ids})]
   assert result['chosen']==(f'u{min(scores)[2]}' if scores else None);m+=1
payload={'spec':'SPEC-009 0.1.0 @2220e55','status':'pre-product reference; Q1/Q2/Q4/Q5/Q6/Q8 pending ratification','cases':cases,'integration_obligations':['T2-21 idempotency, collision, actual seal integrity','T2-22 reopen and reconstruct','T2-15 real authorization/operator/unit/request checks','T2-16 provenance and premiss states','T2-13 coverage of declared observations','T2-18 actual renamed product inputs','T2-06/07 actual cost and persistence','T2-23 actual product deliveries and closure'],'self_checks':{'literal_table_entries':84,'subset_question_projections':n,'subset_question_measurement_partitions':m,'fixture_records':len(cases)}}
output=HERE/'expectativas.json'
new=json.dumps(payload,indent=2,sort_keys=True,ensure_ascii=False)+'\n'
if output.exists():assert output.read_text()==new,'frozen expectations changed'
else:output.write_text(new)
print(json.dumps(payload['self_checks'],indent=2))
