"""Independent checks for the no-new-questions controls. No packages needed."""
import csv
from functools import lru_cache
from collections import Counter
from summarize import rows,DOSES
M=(1<<64)-1
R=(1<<13)-1
def randoms(x):
    while True:
        x=(x+0x9e3779b97f4a7c15)&M
        z=x
        z=(z^(z>>30))*0xbf58476d1ce4e5b9&M
        z=(z^(z>>27))*0x94d049bb133111eb&M
        yield z^(z>>31)
def permutation(g):
    p=list(range(2,18))
    for n in range(16,1,-1):
        x=next(g)
        while x<((1<<64)%n):x=next(g)
        j=x%n
        p[n-1],p[j]=p[j],p[n-1]
    return p
def ambiguous_ok(run,node,checks):
    g=randoms(((0x79a56d7b77c419ef+(32*run+node)*0x165667b1)&M)^0xa5298699a7ba74ab)
    for i,group in enumerate(checks):
        p=permutation(g)
        if group and next(q for q in p if q in group)!=2*i+2:return False
    return True
@lru_cache(maxsize=None)
def neighborhoods(m):
    return sum(1<<i for i in {4*(m>>(j-1 if j else 12)&1)+2*(m>>j&1)+(m>>((j+1)%13)&1) for j in range(13)})
def spread(a):
    return (a|(a<<1)|(a>>1)|(a>>12)|(a<<12))&R
@lru_cache(maxsize=100000)
def series(word,mask,side,k):
    # Reconstruct a competent donor's trials using integers as bit vectors.
    rng=randoms((mask<<9)|(word<<1)|side)
    cols=[0]*8
    obs=0
    for t in range(k):
        v=next(rng) if t else 0
        symbol=word^(v&255)
        old=mask^((v>>8)&R)
        obs|=neighborhoods(old)
        for i in range(8):cols[i]|=((symbol>>i)&1)<<t
    if (obs&254)!=254:return None
    limit=(1<<k)-1
    if any(v in (0,limit) for v in cols):return None
    ties=[]
    for i,v in enumerate(cols):
        candidates=[2+2*j+int(w!=v) for j,w in enumerate(cols) if w==v or w==(limit^v)]
        ties.append(candidates if len(candidates)>1 else [])
    return symbol,spread(old),ties if any(ties) else None

def restore(c,run,seed):
    pool={1:(seed,64)}
    k=DOSES[c]
    for node in range(2,32):
        if node//2 not in pool:continue
        res=series(*pool[node//2],node%2,k)
        if res is None:continue
        x,m,t=res
        if t is None or ambiguous_ok(run,node,t):
            pool[node]=(x,m)
    return sum(1<<(i-1) for i in pool)
def ancestors(mask):
    result=mask&1
    for i in range(2,32):
        if result&(1<<(i//2-1)):result|=mask&(1<<(i-1))
    return result
def main():
    assert __debug__
    sources={(r['condition'],int(r['run'])):(int(r['seed_word']),int(r['rule']),r['features']) for r in rows('results/sources')}
    counts=Counter()
    for r in rows('results/trees'):
        c,n,arm=r['condition'],int(r['run']),r['arm']
        if arm not in ('trace','thin','remix','remix_replay'):continue
        seed,rule,feat=sources[c,n]
        complete=int(r['complete'],16)
        if arm=='remix' and rule==254 and feat=='020406080a0c0e10':
            check=restore(c,n,seed)
            assert check==ancestors(complete),(c,n,check,ancestors(complete))
            counts[c]+=1
        if arm=='remix_replay':assert not (complete>>3)
        if arm in ('trace','thin'):
            assert not (complete>>1)
            chain=ancestors(int(r['single'],16))
            if rule not in (222,254): assert chain==0
            elif DOSES[c]<2:assert chain==1
            elif arm=='thin':assert chain==(1<<31)-1
            else:assert chain==7
    assert sum(counts.values())==5571
    print('Verified every competent-source remix tree, every thinning and continued trace, and replay controls.',dict(counts))
if __name__=='__main__':main()
