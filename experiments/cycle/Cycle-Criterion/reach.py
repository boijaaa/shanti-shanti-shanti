"""Independent exhaustive reachability check for the original shift candidates.

No labels or scores are used to prune the search (except in the explicit
nondecreasing and strict comparison graphs). Retaining the parent is implicit:
any path completed early can stay put for the remaining generations. Notes from
the lessons never change. The current rule therefore specifies the entire state
of this graph for a given pupil. Positive shifts precede negative shifts.
"""
from collections import deque
from functools import lru_cache
from pathlib import Path
import csv

RING, STEPS, N = 257, 20, 4096
MASK, ALL = (1<<64)-1, (1<<RING)-1
CUTS = (1,2,3,4,-1,-2,-3,-4)
OUT = Path(__file__).resolve().parent / 'results'


def draws():
    state = 20261228
    while True:
        state = (state + 0x9E3779B97F4A7C15) & MASK
        z = state
        z = ((z ^ (z>>30))*0xBF58476D1CE4E5B9) & MASK
        z = ((z ^ (z>>27))*0x94D049BB133111EB) & MASK
        yield z ^ (z>>31)


def lessons(n,rng):
    votes = [0]*8
    for _ in range(n):
        nlit = 1 + next(rng)%5
        row = [int(i<nlit) for i in range(13)]
        for i in range(12,0,-1):
            j = next(rng)%(i+1)
            row[i],row[j] = row[j],row[i]
        for i in range(13):
            k = 4*row[i-1]+2*row[i]+row[(i+1)%13]
            votes[k] += 1 if k else -1
    return tuple(votes)


def rotate(row, delta):
    d = delta%RING
    return ((row>>d)|(row<<(RING-d))) & ALL


def walk(rule):
    row = 1<<(RING//2)
    score = 0
    grows = rule%2==0
    logs = [[0]*8 for _ in CUTS]
    for t in range(1,513):
        left,right = rotate(row,-1),rotate(row,1)
        contexts = (ALL,)
        for col in (left,row,right):
            contexts = tuple(x for m in contexts for x in (m&~col,m&col))
        row = sum(m for i,m in enumerate(contexts) if (rule>>i)&1)
        marks = row.bit_count()
        score += marks
        if t<=256:
            grows &= marks==min(1+2*t,RING)
        if t<=32:
            for delta,log in zip(CUTS,logs):
                shifted = rotate(row,delta)
                for i,m in enumerate(contexts):
                    log[i] += 2*(m&shifted).bit_count()-m.bit_count()
    return score if rule%2==0 else 0,grows,logs


SCORE,GROWS,LOGS = zip(*(walk(r) for r in range(256)))
assert [i for i,b in enumerate(GROWS) if b] == [222,254]
assert SCORE[222]==SCORE[254]==115328


def trial(v):
    start = sum((a>0)<<i for i,a in enumerate(v))

    @lru_cache(None)
    def edges(r):
        return tuple(sum((x+y>0)<<i for i,(x,y) in enumerate(zip(v,p))) for p in LOGS[r])

    def search(r,order=0):
        depth={r:0}
        queue=deque([r])
        while queue:
            a=queue.popleft()
            if depth[a]>=STEPS:
                continue
            for b in edges(a):
                if b in depth or (order and SCORE[b]<SCORE[a]) or (order==2 and SCORE[b]==SCORE[a]):
                    continue
                depth[b]=depth[a]+1
                queue.append(b)
        return depth

    final = start
    step = 0
    for _ in range(STEPS):
        r = max((final,)+edges(final),key=SCORE.__getitem__)
        if r==final: break
        final=r
        step+=1
    all_paths = search(start)
    assert final in all_paths
    dist=all_paths.get(254,-1)
    if final==254:
        monotone=strict=1
    elif dist<0:
        monotone=strict=0
    else:
        monotone=int(254 in search(start,1))
        strict=int(monotone and 254 in search(start,2))
    from222=search(222) if final==222 else {}
    later=from222.get(254,-1)
    if start==126 and final==222:
        # Verify the empirical bottleneck in the 127 F cases, including
        # saturation: the last new state is found strictly before the limit.
        assert max(all_paths.values())<STEPS and max(from222.values())<STEPS
        assert max((126,)+edges(126),key=SCORE.__getitem__)==62 and step==2
        assert LOGS[222][0]==[-7072,32,1,31,-32,0,31,961]
        assert v[1]==v[4] and v[5]>0
        assert (dist,later)==((3,1) if v[4]>32 else (-1,-1))
        assert (edges(222)[0]==254)==(edges(222)[4]==254)==(v[4]>32)
    return start,final,step,len(all_paths),dist,monotone,strict,later


def main():
    OUT.mkdir(exist_ok=True)
    with (OUT/'reach.csv').open('w',newline='') as sf, (OUT/'reach_detail.csv').open('w',newline='') as df:
        s=csv.writer(sf,lineterminator='\n')
        d=csv.writer(df,lineterminator='\n')
        s.writerow(('condition','dose','n','initial_full','shift_full','initial254','shift254',
                    'reachable254','nondecreasing254','strict254','initial222','initial222_to254',
                    'greedy126_to222','subset_from126_to254','subset_from222_to254','max_states'))
        d.writerow(('condition','dose','run','initial','shift','last_change','states',
                    'shortest254','nondecreasing254','strict254','from_final222_steps254'))
        for c,n,g0,g1 in zip('ABCDEF',(0,1,2,4,8,16),(0,360,877,1620,2563,3498),(0,360,877,1620,2563,3652)):
            rng=draws()
            totals=[0]*13
            cached=lru_cache(None)(trial)
            for i in range(N):
                a,b,step,size,dist,mono,strict,later=cached(lessons(n,rng))
                d.writerow((c,n,i,a,b,step,size,dist,mono,strict,later))
                subset=a==126 and b==222
                values=(GROWS[a],GROWS[b],a==254,b==254,dist>=0,mono,strict,a==222,
                        a==222 and dist>=0,subset,subset and dist>=0,subset and later>=0)
                for j,x in enumerate(values):
                    totals[j]+=x
                totals[-1]=max(totals[-1],size)
            assert totals[:2]==[g0,g1]
            if c=='F': assert totals[9]==127
            print(c,n,N,*totals,flush=True)
            s.writerow((c,n,N,*totals))


if __name__=='__main__':
    main()
