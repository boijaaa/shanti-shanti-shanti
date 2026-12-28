"""Check the archived run with two Python implementations. No third-party packages."""
import csv
from collections import Counter
from pathlib import Path
import hashlib,sys
from aggregate import rows
from verify_loop import simulate, RULES
from inspect_case import run,step,choose

def as_int(r):return {k:int(v) if v is not None and v.lstrip('-').isdigit() else v for k,v in r.items()}
m={(r['mode'],int(r['rule']),int(r['horizon'])):as_int(r) for r in rows('feedback_rules')}
l={(int(r['rule']),int(r['max_lag'])):as_int(r) for r in rows('lag')}
assert len(m)==220 and len(l)==88 and __debug__
for rule in RULES:
    for h in (1024,4096):
        q=m['mutual',rule,h]
        got=simulate(rule,h)
        expected=[q[k] for k in ('tail_update_steps','tail_updates','tail_full_steps','tail_marks_sum','tail_link_steps','tail_links','tail_max_chain')]
        assert list(got[3:])==expected,(rule,h,got,expected)
        assert list(got[1:3])==[m['mutual',rule,4096][k] for k in ('cycle_start','period')]
        assert m['blank',rule,h]['updates']==m['blank',rule,h]['end_marks']==0
        for mode in ('original','no_action','no_return','no_collision','resolve_after768'):
            assert m[mode,rule,h]['tail_max_chain']<256
        assert m['no_collision',rule,h]['tail_updates']==0
        assert m['resolve_after768',rule,4096]['tail_updates']==0
    assert l[rule,1]['cycle']==m['mutual',rule,4096]['endless_chain']
    assert l[rule,8]['fresh_beneficial_actors']==0
    assert l[rule,8]['helps_cycle']==int(rule==122)
    assert l[rule,8]['cycle']==int(rule in (22,90,122,218))
    assert l[rule,8]['fresh_helps_cycle']==0
print('PASS 11 rules, both windows, full-state periods, counterfactual counts and longest chains.')
data=list(rows('learning'))
assert len(data)==24576
ids={(r['condition'],r['run']):r for r in data}
assert len(ids)==24576
w=Counter((r['condition'],r['rule']) for r in data)
for r in rows('weights'):
    for c in 'ABCDEF':assert w[c,r['rule']]==int(r[c])
for q in rows('summary'):
    if q['mode']=='mutual' and q['horizon']=='4096':
        c=q['condition']
        assert int(q['tail_chain'])==w[c,'22']
        assert int(q['tail_every'])==sum(w[c,str(r)] for r in [22,90,122,218])
        assert int(q['tail_full'])==sum(w[c,str(r)] for r in [94,126,222,250,254])
for q in rows('delayed'):
    if q['max_lag']=='8':assert int(q['helps_cycle'])==w[q['condition'],'122']
assert all(v['retained']=='1' for v in data if v['condition']!='A')
if len(sys.argv)>1:
    orig=Path(sys.argv[1])
    assert hashlib.sha256(orig.read_bytes()).hexdigest()=='1757fbc41cf268283a7b3bb8ac41efe870c22b212b0ef88ee6f40e7f1e029965'
    with orig.open() as f:
        base={(r['condition'],r['run']):r for r in csv.DictReader(f) if r['mode']=='varied'}
    assert base.keys()==ids.keys()
    for key,x in ids.items():
        assert all(x[k]==base[key][k] for k in ('rule','seed_word','features','dose'))
    print('PASS all 24,576 models equal original varied training, including payload features.')
samples=list(rows('examples'))
for i,r in enumerate(list(run(22,127,769))+list(run(122,1,267))):
    assert list(samples[i].values())==list(map(str,r))
    if r[4]=='keep' and r[0]==122 and r[2]==4:assert r[7]==3
    if r[4] in ('cancel','cancel_marks') and r[0]==122 and r[2]==4:assert r[7]==0
for q in map(as_int,rows('pulse')):
    if q['rule']==22:
        if q['kind'] in ('cancel_first','cancel_last','resolve_once'):
            assert q['last_update']==q['intervention_at']+1 and q['tail_update_steps']==0
        else:assert q['tail_update_steps']==256
print('PASS two examples and single-step interventions.')
# Recompute the full period and all 1..4 step causal edges for rule 122, independent scalar code.
ru=122
x=[int(j==128) for j in range(257)]
p=[3]*257
for _ in range(266):x,p=step(ru,x,p,choose(ru,x,p))
states=[]
for _ in range(4):
    d=choose(ru,x,p)
    states.append((x,p,d))
    x,p=step(ru,x,p,d)
assert (x,p)==states[0][:2]
observed=set()
for ph,(x,p,d) in enumerate(states):
    y,a=step(ru,x,p,d)
    for i,mask in enumerate(d):
        if not mask:continue
        hold=d[:]
        hold[i]=0
        z,b=step(ru,x,p,hold)
        gain=sum(y)-sum(z)
        zz,bb=z[:],a[:]
        for h in range(1,5):
            next_ph=(ph+h)%4
            k=choose(ru,z,b)
            kk=choose(ru,zz,bb)
            for j,dest in enumerate(states[next_ph][2]):
                if dest and not k[j] and not kk[j]:
                    fresh=int(states[next_ph-1][2][j]==0)
                    observed.add((ru,ph,i,gain,h,next_ph,j,fresh,dest,0,0))
            z,b=step(ru,z,b,k)
            zz,bb=step(ru,zz,bb,kk)
assert observed=={tuple(map(int,r.values())) for r in rows('rule122')}
assert sum(1 for r in observed if r[3]>0 and r[4]==4 and r[2]==r[6])==246
print('PASS all',len(observed),'edges of rule 122 for lags 1 through 4.')
