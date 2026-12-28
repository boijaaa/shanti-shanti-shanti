"""Extra check on the previous Relay donor and its first two left descendants.
Only observed bits are available in action(). No external source of target labels.
"""
from pathlib import Path
import csv
from collections import Counter,defaultdict
D=Path(__file__).resolve().parent
def rows(name):
    with (D/name).open() as f:
        yield from csv.DictReader(f)
def bit(r,x):return (r>>x)&1
def action(table,t,s,c,obs,w):
    proposal=bit(t,c)
    own=bit(s,c)
    if obs=='raw': return own
    if obs=='copy': evidence=proposal
    elif obs=='center': evidence=bit(c,1)
    elif obs=='right': evidence=bit(c,0)
    elif obs=='left': evidence=bit(c,2)
    else: raise ValueError(obs)
    flag=bit(c,2)
    z=4*proposal+2*own+(evidence^w)
    return bit(table[w*2+flag],z)
def test(tab,t,s,obs):
    y=[action(tab,t,s,c,obs,w) for c in range(8) for w in range(2)]
    return y==[0,0]+[1]*14
prior={}
new={}
for r in rows('inputs/relay.csv'):
    prior[r['condition'],int(r['run']),int(r['node']).bit_length()]=(int(r['rule']),r['features'])
for r in rows('results/lineage.csv'):
    k=(r['condition'],int(r['run']),int(r['generation']))
    new[k]=int(r['rule']),r['features']
    if k[2]==1:assert new[k]==prior[k]
assert len(prior)==len(new)==73728
tables={}
for r in rows('results/recheck.csv'):
    if r['arm']=='left':
        k=(r['condition'],int(r['run']),int(r['generation']))
        tables[k]=(tuple(int(r[f]) for f in ('t00','t01','t10','t11')),bool(int(r['linked68'])))
out=defaultdict(Counter)
with (D/'results'/'matched_examples.csv').open('w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow('sample condition run teacher1 teacher2 pupil3 new_error'.split())
    for label,models in [('study',new),('relay',prior)]:
        for c in 'ABCDEF':
            for i in range(4096):
                parts=[models[c,i,j] for j in (1,2,3)]
                (a,b,d)=[x[0] for x in parts]
                ok=all(x==(254,'020406080a0c0e10') for x in parts)
                assert b & ~a == d & ~b == 0
                tab2,chain2=tables[c,i,2]
                tab3,chain3=tables[c,i,3]
                for obs in ('raw','copy','center','right','left'):
                    second=a!=254 and test(tab2,a,b,obs)
                    third=b!=254 and test(tab3,b,d,obs)
                    corr=second and third and chain3
                    out[label,c,obs].update(n=1,trained_chain=int(ok),chance2=int(a!=254),chance3=int(b!=254),
                        correct2=int(second and chain2),correct3=int(third and chain3),
                        twice=int(corr),also_new=int(corr and a!=b),twice_without68=int(second and third))
                    if obs=='right' and corr:wr.writerow((label,c,i,a,b,d,int(a!=b)))
with (D/'results'/'matched.csv').open('w',newline='') as f:
    wr=csv.writer(f,lineterminator='\n')
    wr.writerow(['sample','condition','signal',*next(iter(out.values()))])
    for k,v in sorted(out.items()):
        if k[-1]=='right': print(*k,*v.values())
        wr.writerow([*k,*v.values()])
assert [out['relay',c,'right']['trained_chain'] for c in 'ABCDEF']==[0,0,0,0,512,2580]
