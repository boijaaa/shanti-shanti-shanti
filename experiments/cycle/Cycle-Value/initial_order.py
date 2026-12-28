"""Trace how each linked run with a robust rank relates to its initial votes."""
from pathlib import Path
from collections import Counter
from itertools import permutations
from independent import check_matrix,COUNTS,KEY,BONDS,EDGES,STARTS,ORDERED,require
import csv,sys

def classify(k):
    def move(a):
        t=[0]*6
        for (i,j),v in zip(BONDS,k):
            t[i]+=v*a[j]
            t[j]+=v*a[i]
        return tuple((v>0)-(v<0) for v in t)

    def run(a,e=6):
        seen=set()
        while a not in seen:
            seen.add(a)
            res=move(a)
            nxt=tuple(v if i!=e else 0 for i,v in enumerate(res))
            if nxt==a:
                return res
            a=nxt
        return None
    for seed in STARTS:
        signs=run(seed)
        if signs not in ORDERED:
            continue
        if all(run(tuple(v if i!=e else 0 for i,v in enumerate(seed)),e)==signs for e in range(6)):
            yield 'same' if seed==signs else ('changed' if seed in ORDERED else 'from_cycle')

def verify(root):
    root=Path(root)
    if (root/'results').is_dir():
        root=root/'results'
    count=Counter()
    matrices=Counter()
    with (root/'fields.csv').open(encoding='utf-8-sig') as ff,(root/'matrices.csv').open(encoding='utf-8-sig') as fm:
        for r,b in zip(csv.DictReader(ff),csv.DictReader(fm),strict=True):
            require(all(r[x]==b[x] for x in KEY),"CSV rows not paired")
            if r['arm']!='linked' or not int(r['robust_rank']):
                continue
            k=[int(b[f'k{i}{j}']) for i,j in BONDS]
            require(check_matrix(k)==tuple(int(r[x]) for x in COUNTS),"Count mismatch")
            groups=list(classify(k))
            require(len(groups)==int(r['robust_rank']),"Robust count mismatch")
            matrices[r['condition']]+=1
            count.update((r['condition'],g) for g in groups)
    print("condition,linked_matrices_with_robust_rank,same,changed,from_cycle")
    for c in "ABCDEF":
        print(c,matrices[c],*(count[c,g] for g in ('same','changed','from_cycle')),sep=',')

if __name__=='__main__':
    verify(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parent)
