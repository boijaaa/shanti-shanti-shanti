"""Recount the output file, check the primary result with a second method, and
measure a separate delayed-criterion diagnostic. Standard library, Python 3.10+.
"""
from collections import Counter,defaultdict
import csv,gzip
from itertools import combinations, product
from pathlib import Path
from functools import lru_cache
from operator import and_,or_
from math import comb

here=Path(__file__).resolve().parent
def read(name):
    with (here/name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))
def save(name,header,rows):
    with (here/name).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(header.split());w.writerows(rows)

# Independent scalar enumeration with internal gate interventions.
def truth():
    for i,j in combinations(range(4),2):
        for u,v in combinations(range(5),2):
            for one,two,last in product((and_,or_),repeat=3):
                value=0
                for bit,x in enumerate(product((0,1),repeat=4)):
                    def answer(flip):
                        mid=one(x[i],x[j])^int(flip==1)
                        ext=(*x,mid)
                        return last(mid,two(ext[u],ext[v])^int(flip==2))
                    a,b,c=map(answer,range(3))
                    if a:value+=1<<bit
                    if a!=b or a!=c:value+=1<<(bit+16)
                yield value

r=read('circuits.csv')
values=list(truth())
types=sorted(set(values))
assert len(r)==480 and len(types)==264
for ix,row in enumerate(r):
    assert (int(row['circuit_id'])==ix and
            values[ix]==types[int(row['type_id'])]==
            int((row['output_lsb0']+row['intervention_lsb0'])[::-1],2))
left=sorted(set(x%65536 for x in types));right=sorted(set(x//65536 for x in types))
assert len(left)==68 and len(right)==109
minimum=Counter(min((x^y).bit_count() for y in types if y!=x) for x in types)
assert minimum=={4:264}
valid=set(types)
hint=sum(2**i for i in (3,12,19,28))
masks={}
for s in read('stimuli.csv'):
    masks[s['test'],int(s['index'])]=int(s['mask_or_reset_hex'],16)
ms=[m for (t,_),m in masks.items() if t=='flip2']
assert set(ms)=={(1<<i)|(1<<j) for i,j in combinations(range(32),2)} and len(ms)==496
# For two flips all compatible originals are at distance 2, none are closer.
origins=defaultdict(list)
for y in types:
    for m in ms:origins[y^m].append(y)
assert len(origins)==121726
print('Circuit count, unique states, min separation:',len(values),len(types),minimum)
print('Distinct observed patterns (upper bound on exact recoveries without private history):',len(origins))
print('Multiplicity histogram:',sorted(Counter(map(len,origins.values())).items()))
save('ambiguity.csv','possible_originals distinct_observations cases',
     [(n,k,n*k) for n,k in sorted(Counter(map(len,origins.values())).items())])
# Independent per-half solver, with or without external observations.
@lru_cache(None)
def part(x,h,top):
    hs=(hint>>16) if top else hint&65535
    cand=(t for t in (right if top else left) if h is None or (t&hs)==h)
    return min(cand,key=lambda t:((x^t).bit_count(),t))
@lru_cache(None)
def late(x):
    return min(types,key=lambda t:((x^t).bit_count(),t))

counts=defaultdict(Counter);diag=Counter();jumps=Counter();witness={}
n=0;seen=set()
by_d=defaultdict(Counter)
with gzip.open(here/'endpoints.csv.gz','rt',encoding='ascii') as f:
    it=csv.reader(f); assert next(it)==['test','type_id','stimulus','post',*'ABCDE']
    for t,i,j,*hexvals in it:
        n+=1
        y=types[int(i)];m=masks[t,int(j)]
        case=(t,int(i),int(j))
        assert case not in seen
        seen.add(case)
        x,a,b,c,d,e=[int(v,16) for v in hexvals]
        assert x==(m if t=='reset' else y^m)
        assert a==y and b in valid and c in valid and not ((b^y)&hint) and not ((e^y)&hint)
        for name,out in zip('ABCDE',(a,b,c,d,e)):
            counts[t,name]['same' if out==y else 'other' if out in valid else 'invalid']+=1
        if t!='flip2':continue
        assert c==origins[x][0]
        assert b==next(r for r in origins[x] if (r&hint)==(y&hint))
        for w,ans in ((False,d),(True,e)):
            p,q=(None,None) if not w else ((y&hint)%65536,(y&hint)//65536)
            assert ans==part(x%65536,p,False)+65536*part(x//65536,q,True)
        # An exploratory extra step. Restore just the joint criterion after D stops.
        by_d[d][y]+=1
        z=late(d)
        assert not (d==y and z!=y)
        diag[c==y,d==y,z==y]+=1
        cat='same' if d==y else 'other' if d in valid else 'invalid'
        jumps[cat,z==y]+=1
        if cat=='invalid':
            witness.setdefault(z==y,[int(i),int(j),*[f'{v:08x}' for v in (y,x,c,d,z)]])
assert len(seen)==len(types)*len(masks)
for s in read('summary.csv'):
    ctr=counts.pop((s['test'],s['condition']))
    assert sum(ctr.values())==int(s['cases'])
    assert all(ctr[v]==int(s[v]) for v in ('same','other','invalid'))
assert not counts
print('Verified all endpoints by category and the primary endpoints exactly:',n)
print('C, D, D→C exact:',diag)
print('D outcome, D→C exact:',jumps)
save('delayed.csv','C_exact D_exact D_then_C_exact cases',
    [(*map(int,v),diag[v]) for v in product((0,1),repeat=3)])
save('delayed_examples.csv','recovered type_id stimulus original post C D D_then_C',
    [(int(flag),*v) for flag,v in witness.items()])

# Finite experimental bound. Under a uniform type/mask pair, a function
# seeing only D's output can match at most its modal original per output.
ceiling=sum(max(v.values()) for v in by_d.values())
print("Maximum exact matches before vs after D (finite uniform support):",len(origins),ceiling)
assert sum(k for (first,mid,end),k in diag.items() if end)<=ceiling<=len(origins)
save("information.csv","observation distinct_values max_correct cases",
    [("post",len(origins),len(origins),264*496),("after_D",len(by_d),ceiling,264*496)])
