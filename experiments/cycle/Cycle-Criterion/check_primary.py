"""Independent replay for criterion.rs. Run python -B check_primary.py after reach.py."""
from collections import Counter, defaultdict
from functools import lru_cache
import csv
from reach import SCORE, GROWS, LOGS, N, STEPS, draws, lessons, OUT

METHODS = ('fixed', 'tie_last', 'replay', 'tie', 'reverse', 'priority')
DOSES = dict(zip('ABCDEF',(0,1,2,4,8,16)))


def records(stem):
    with (OUT / (stem+'.csv')).open(newline='') as f:
        reader=csv.reader(f)
        next(reader)
        yield from reader


def context_map(rule):
    # Separate scalar reconstruction of all contexts visible in the first 32 ticks.
    line=[0]*257
    line[128]=1
    actual={}
    for _ in range(32):
        triples=[4*line[i-1]+2*line[i]+line[(i+1)%257] for i in range(257)]
        line=[(rule>>k)&1 for k in triples]
        actual.update(zip(triples,line))
    inferred={}
    for q in set(range(8))-actual.keys():
        others=[val for i,val in actual.items() if i.bit_count()==q.bit_count()]
        if len(others)>=2 and len(set(others))==1:
            inferred[q]=others[0]
    return actual,inferred


def pack(m):
    return sum(1<<k for k in m),sum(v<<k for k,v in m.items())


HIST=[context_map(k) for k in range(256)]


@lru_cache(maxsize=8192)
def options(a,v,source):
    if source=='flip8':
        return tuple(a^(1<<k) for k in range(8))
    return tuple(sum(1<<k for k in range(8) if v[k]+p[k]>0) for p in LOGS[a])


@lru_cache(maxsize=32768)
def step(a,opts,method,memory):
    valid=[q for q in (a,)+opts if q%2==0]
    best=max(valid,key=SCORE.__getitem__)
    top=[q for q in valid if SCORE[q]==SCORE[best]]
    bank=dict(memory)
    if method not in ('fixed','tie_last'):
        subset=top if method in ('tie','reverse') else valid
        learned=HIST[a][0 if method=='replay' else 1]
        for k,y in learned.items():
            if len({(q>>k)&1 for q in subset})==2:
                bank.setdefault(k,y^(method=='reverse'))
    if method=='tie_last':
        chosen=top[-1]
    else:
        def rank(q):
            errors=sum(((q>>k)&1)!=y for k,y in bank.items())
            return (errors,-SCORE[q]) if method in ('priority','replay') else (-SCORE[q],errors)
        chosen=min(valid,key=rank)
    return best,chosen,tuple(sorted(bank.items()))


def simulate(a,v,source,method,length=STEPS):
    first=(0,)*6
    changed=lower=ties=dropped=0
    mem=()
    for t in range(1,length+1):
        best,b,new=step(a,options(a,v,source),method,mem)
        # Identical state will repeat the entire decision, including a veto.
        reps=length+1-t if (b,new)==(a,mem) else 1
        if b!=best:
            if not changed:
                first=(t,a,best,b,*pack(dict(new)))
            changed+=reps
            lower+=(SCORE[b]<SCORE[best])*reps
            ties+=(SCORE[b]==SCORE[best])*reps
        dropped+=(SCORE[b]<SCORE[a])*reps
        a,mem=b,new
        if reps>1:break
    return (a,*pack(dict(mem)),changed,lower,ties,dropped,*first)


def check():
    if not __debug__:
        raise RuntimeError('Python assertions must be enabled')
    rs=list(records('rules'))
    assert len(rs)==256
    for i,row in enumerate(rs):
        real,inferred=HIST[i]
        assert tuple(map(int,row))==(i,SCORE[i],GROWS[i],*pack(real),*pack(inferred)),i
    assert HIST[222]==HIST[254] and HIST[222][1]=={5:1}
    log,paths,tests,late=map(records,('lessons','reach_detail','trials','late'))
    totals=defaultdict(lambda:[0]*15)
    subset=Counter()
    nlate=0
    overlap=Counter()
    for c,d in DOSES.items():
        rng=draws()
        for i in range(N):
            key=[c,str(d),str(i)]
            v=lessons(d,rng)
            a=sum(1<<k for k,x in enumerate(v) if x>0)
            assert next(log)==key+list(map(str,(a,*v))),key
            path=next(paths)
            assert path[:4]==key+[str(a)],key
            fixed=int(path[4])
            trial={}
            for source in ('shift','flip8'):
                for m in METHODS:
                    expect=simulate(a,v,source,m)
                    row=next(tests)
                    assert row[:5]==key+[source,m] and tuple(map(int,row[5:]))==(a,*expect),(key,row,expect)
                    final,known,_,changed,lower,ties,drop=expect[:7]
                    trial[source,m]=final
                    base=trial[source,'fixed']
                    exact=final==254
                    full=GROWS[final]
                    stats=(1,known!=0,changed>0,ties>0,lower>0,drop>0,full,
                           exact,final==222,not(final&32),exact and base!=254,
                           not exact and base==254,full and not GROWS[base],
                           not full and GROWS[base],SCORE[final])
                    acc=totals[c,str(d),source,m]
                    for k,val in enumerate(stats): acc[k]+=val
            assert trial['shift','fixed']==fixed
            if fixed==222:
                nlate+=1
                candidate_rows=['|'.join(map(str,options(222,v,s))) for s in ('shift','flip8')]
                picks=[simulate(222,v,s,m,1)[0] for s in ('shift','flip8') for m in ('fixed','tie','reverse')]
                assert next(late)==key+[str(a)]+candidate_rows+list(map(str,picks)),key
                assert picks[3:]==[222,254,222]
            if c=='F':
                b=trial['shift','tie']
                last=trial['shift','tie_last']
                p=trial['shift','priority']
                overlap[b==254 and fixed!=254,last==254 and fixed!=254]+=1
                if a==126 and fixed==222:
                    assert (b==254)==(int(path[-1])==1)==(v[4]>32)
                    subset[b,p,last]+=1
    assert all(next(x,None) is None for x in (log,paths,tests,late))
    assert len(totals)==72
    for row in records('summary'):
        assert totals.pop(tuple(row[:4]))==list(map(int,row[4:])),row
    assert not totals
    assert nlate==875
    assert overlap=={(True,True):38,(False,False):4058}
    assert subset[(254,254,254)]==38 and sum(subset.values())==127
    assert sum(n for (b,p,last),n in subset.items() if b==last==222 and not GROWS[p])==89
    print('OK: all 256 rule histories, 24,576 lesson sets, 294,912 trials, 72 summaries,',nlate,'late cases')
    print('F shift improvements vs fixed (tie, tie_last):',dict(overlap))
    print('F 126->222 subset, terminal (tie, priority, tie_last):',dict(subset))


if __name__=='__main__':
    check()
