"""Compare Rust with independent scalar phase and 257-bit ring computations."""
from collections import Counter,defaultdict
import sys,csv,math
from pathlib import Path
from check_spontaneous import update
D=Path(__file__).resolve().parent/'results'
if not __debug__: raise SystemExit('Please run without -O')
def read(name):
    with (D/(name+'.csv')).open() as f: yield from csv.DictReader(f)
def write(name,fields,rows):
    with (D/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f); w.writerow(fields.split());w.writerows(rows)
p=(1+math.sqrt(5))/2
threshold=math.acos(.8**p)/math.pi
fits={(r['condition'],int(r['run'])):(int(r['rule']),int(r['words'])) for r in read('fits')}
if len(sys.argv)>1:
    with open(sys.argv[1]) as source:
        original={(r['condition'],int(r['run'])):(int(r['rule']),int(r['words'])) for r in csv.DictReader(source)
                  if r['method']=='sum' and r['world']=='ring'}
    assert fits==original
    print('Previous fits matched:',len(fits))
assert len(fits)==24576
cnt=Counter((c,r) for (c,i),(r,w) in fits.items()); words=Counter((c,r) for (c,i),(r,w) in fits.items() if w)
plans={(r['mode'],int(r['phase'])):r['bits'] for r in read('plans')}
for j in range(256):
    u=(j+.5)/256
    bits=''.join('1' if abs(math.remainder(u+t/p,1))<threshold else '0' for t in range(1,1025))
    assert bits==plans['golden',j]
    for k in range(0,1024,256):
        assert bits[k:k+256].count('1')==plans['shuffled',j][k:k+256].count('1')
print('All threshold bits and block shuffles verified.')
def step(x):
    return 1+1/x
x=1.0;rows=[]
for t in range(1,65):
    x=step(x);rows.append([t,x,1/x,abs(p-x)])
write("convergence","t x advance abs_error",rows)
print('First stable value', next(t for t,x,_,_ in rows if x==step(x)))
case_counts=Counter()
examples=[];hist=defaultdict(list)
for row in read('cases'):
    mode,m,w,j,r=row['mode'],row['map'],row['world'],int(row['phase']),int(row['rule'])
    for key in ('full257','full513','layouts'):
        case_counts[mode,m,w,r,key]+=int(row[key])
    if w=='line' and m=='lr' and r in (94,126,222,254):
        hist[mode,r].append(int(row['first']))
    if mode=='golden' and m=='lr' or j in (0,127):
        x=1<<128;ns=[]
        for b in plans[mode,j]:
            a=(1 if b=='1' else 2) if m=='lr' else (3 if b=='1' else 0)
            x,n=update(r,w=='ring',a,x);ns.append(n)
        assert int(row['sum512'])==sum(ns[:512])
        assert int(row['first'])==(ns.index(257)+1 if 257 in ns else 0)
        assert int(row['full257'])==int(min(ns[256:])==257)
        assert int(row['full513'])==int(min(ns[512:])==257)
        if w=='ring' and mode=='golden' and r in (54,126,254) and j==0:
            examples.append([m,r,sum(ns[:512])/512,sum(ns[768:])/256])
for name in ('golden','gamaya','alternating','shuffled','sqrt2','ratio','reversed'):
    a=hist[name,254];assert all(hist[name,r]==a for r in (94,126,222))
    print(name,min(a),max(a),sum(a)/256)
print('Sample trajectories:',examples)
write('F_arrivals','mode phase first_line',([mode,j,s] for (mode,r),a in hist.items() if r==254 for j,s in enumerate(a)))
rules=sorted({r for r,w in fits.values()})
for row in read('summary'):
    key=(row['mode'],row['map'],row['world'])
    c=row['condition']
    for col in ('full257','full513','layouts_words'):
        weights=words if col=='layouts_words' else cnt
        field='layouts' if col=='layouts_words' else col
        assert int(row[col])==sum(weights[c,r]*case_counts[*key,r,field] for r in rules)
# Compare the two one-sided truth tables with OR, XOR or neighbor copying.
classes=[]
for r in rules:
    fn=lambda l,c,b:(r>>(4*l+2*c+b))&1
    a=[fn(u,v,0) for u in (0,1) for v in (0,1)]
    assert a==[fn(0,v,u) for u in (0,1) for v in (0,1)]
    op={(0,0,0,0):'zero',(0,1,1,0):'XOR',(0,1,1,1):'OR',(0,0,1,1):'neighbor'}[tuple(a)]
    classes.append((r,op))
write('classes','rule map',classes)
print(classes)
scores=defaultdict(list)
for r in read('scan'):
    scores[r['map'],r['world'],r['condition']].append((int(r['index']),float(r['alpha']),int(r['score'])))
details=[]
for key,v in scores.items():
    assert len(v)==514 and v[-1][0]==1025
    q=v[-1][2];best=max(x[2] for x in v[:-1])
    if key[:2]==('lr','ring'):assert all(x[2]==q for x in v)
    denom=16*512*4096
    details.append([*key,q/denom,best/denom,sum(x[2]>q for x in v[:-1]),sum(x[2]==q for x in v[:-1]),sum(x[2]==best for x in v[:-1])])
write('rank','map world condition phi_mean best_mean higher_than_phi equal_to_phi best_count',details)
print('All summaries and primary trajectories passed.')
