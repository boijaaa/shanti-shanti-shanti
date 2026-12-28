"""Free phase test of Yada-Emergence's selected actions (Python >=3.10).
Run with no arguments using the bundled unique-policy frequencies.
Optional argument: path to Yada-Emergence/results/selected.csv, to rebuild the input.
The two action labels are interchangeable. A sequence with any other number
of action labels cannot equal this two-level wave in the tested windows.
"""
import csv
import math
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'spontaneous_input.csv'
PHI = (1+math.sqrt(5))/2
HALF = math.acos(0.8**PHI)/math.pi
WINDOWS = [(33,128),(769,1024)]
N=257
MASK=(1<<N)-1
if not __debug__:
    raise ValueError("Use Python without -O.")

def write(path,fields,rows):
    with path.open("w",encoding="utf8",newline="") as out:
        w=csv.writer(out,lineterminator="\n")
        w.writerow(fields.split())
        w.writerows(rows)

def import_policies(source):
    freq = Counter()
    totals = set()
    with source.open(encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f):
            if r["method"]!="sum":
                continue
            w,c=r["world"],r["condition"]
            key=w,c,int(r['run'])
            assert key not in totals
            totals.add(key)
            freq[w,c,int(r["rule"]),r["policy"],int(r["sum512"]),int(r["peak512"])]+=1
    assert len(totals)==2*6*4096
    write(DATA,"world condition rule policy sum512 peak512 count",
          ((*k,freq[k]) for k in sorted(freq)))

@lru_cache(maxsize=131072)
def update(rule,ring,action,cells):
    left=right=0
    if action&1:
        left=((cells<<1)&MASK)|((cells>>256) if ring else 0)
    if action&2:
        right=(cells>>1)|(((cells&1)<<256) if ring else 0)
    parts=[MASK]
    for bitset in (left,cells,right):
        parts=[p & q for p in parts for q in (MASK^bitset,bitset)]
    x=sum(p for j,p in enumerate(parts) if (rule>>j)&1)
    return x,x.bit_count()

@lru_cache(None)
def generate(rule,world,policy):
    assert world in ('ring','line') and rule&1==0 and len(policy)==13
    p=tuple(map(int,policy))
    cells,n,a=1<<128,1,p[0]
    acts=bytearray()
    sums=[]
    seen={}
    while len(acts)<1024:
        key=cells,a
        if key in seen:
            i=seen[key]
            left=1024-len(acts)
            times=left//(len(acts)-i)+1
            acts.extend((acts[i:]*times)[:left])
            sums.extend((sums[i:]*times)[:left])
            break
        seen[key]=len(acts)
        acts.append(a)
        cells,m=update(rule,world=='ring',a,cells)
        sums.append(m)
        a=p[2+3*a+(m>n)-(m<n)]
        n=m
    return bytes(acts),sum(sums[:512]),max([1]+sums[:512])

def possible(first,last):
    # For each t, high iff distance(theta+t/phi, integers) < HALF.
    # Only the two values (-t/phi +/- HALF) mod 1 can cause changes.
    cuts=sorted(((-t/PHI+d*HALF)%1,t) for t in range(first,last+1) for d in (-1,1))
    following=cuts[1:]+[(cuts[0][0]+1,cuts[0][1])]
    gap=min(y-x for (x,_),(y,_) in zip(cuts,following))
    assert gap>1e-9
    def code(theta):
        return sum(1<<(t-first) for t in range(first,last+1)
                   if abs(math.cos(math.pi*(theta+t/PHI)))**(1/PHI)>0.8)
    codes=[code((x+y)/2) for (x,_),(y,_) in zip(cuts,following)]
    for j,(_,t) in enumerate(cuts):
        # Exactly one bit changes. At equality >0.8 is false, hence the
        # boundary value equals one of the adjacent open-interval words.
        assert codes[j]^codes[j-1]==1<<(t-first)
    assert all(0<i.bit_count()<last-first+1 for i in codes)
    both=set(codes)
    both.update(((1<<(last-first+1))-1)^v for v in codes)
    return tuple(sorted(both)),gap,len(set(codes))
    
def main():
    if len(sys.argv)>1:
        import_policies(Path(sys.argv[1]))
    templates={win:possible(*win) for win in WINDOWS}
    for win,(codes,gap,cnt) in templates.items():
        print("window",win,"phase words",cnt,"both orientations",len(codes),"smallest phase gap",gap)
    @lru_cache(None)
    def score(sequence,win):
        labels=set(sequence)
        if len(labels)!=2:
            return None
        bit=max(labels)
        value=sum(1<<i for i,a in enumerate(sequence) if a==bit)
        return min((value^v).bit_count() for v in templates[win][0])
    hist=defaultdict(Counter)
    with DATA.open(newline='',encoding='utf8') as f:
        for row in csv.DictReader(f):
            w,c=row['world'],row['condition']
            seq,avg,peak=generate(int(row['rule']),w,row['policy'])
            assert avg==int(row['sum512']) and peak==int(row['peak512'])
            for win in WINDOWS:
                a,b=win
                hist[w,c,a,b][score(seq[a-1:b],win)]+=int(row['count'])
    summary=[]
    assert len(hist)==24
    for key,counts in sorted(hist.items()):
        num=sum(counts.values())
        assert num==4096
        eligible=num-counts[None]
        closest=min((i for i in counts if i is not None),default='')
        a,b=key[2:]
        table,gap,n=templates[a,b]
        summary.append((*key,num,eligible,counts[0],closest,n,len(table),gap))
        print(*key,"two actions",eligible,"match",counts[0],"closest",closest)
    write(ROOT/'spontaneous_summary.csv',
          "world condition first last total two_actions exact best_hamming_if_pair phase_words with_inversion min_phase_gap",summary)
    print("distinct trajectories",generate.cache_info().currsize)

if __name__=="__main__":
    main()
