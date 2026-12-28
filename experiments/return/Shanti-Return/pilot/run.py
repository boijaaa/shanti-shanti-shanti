"""Offline experiment. Python >=3.10, standard library only."""
from collections import Counter, defaultdict
from pathlib import Path
from itertools import combinations
from math import cos, pi, sqrt, comb, fsum
from random import Random
import csv, gzip, io

HERE=Path(__file__).resolve().parent
SEED=20261228
HINT=sum(1<<q for q in (3,12,19,28))
LO=(1<<16)-1
FULL=(1<<32)-1
CONDS="ABCDE"
def write(path,head,rows):
    with (HERE/path).open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(head.split())
        w.writerows(rows)

def circuits():
    """Enumerate Aion-Kairos v0.6's grammar in circuit ID order via 16-bit truth tables."""
    inp=[sum(((i>>(3-b))&1)<<i for i in range(16)) for b in range(4)]
    def gate(data,pair,use_or):
        a,b=(data[k] for k in pair)
        return (a|b) if use_or else (a&b)
    for pair in combinations(range(4),2):
        for inner in combinations(range(5),2):
            for code in range(8):
                g=gate(inp,pair,code&4)
                def result(a,flip2):
                    b=gate(inp+[a],inner,code&2)^flip2
                    return gate([a,b],(0,1),code&1)
                y=result(g,0)
                can=(result(g^LO,0)^y)|(result(g,LO)^y)
                yield y | (can<<16)

def masks():
    yield "clean",[0]
    for k in (1,2):
        yield f"flip{k}",[sum(1<<i for i in locs) for locs in combinations(range(32),k)]
    for k in (4,8,12,16):
        rng=Random(SEED+k)
        ms=set()
        while len(ms)<256:
            ms.add(sum(1<<i for i in rng.sample(range(32),k)))
        yield f"flip{k}",sorted(ms)
    # Phase normalized to turns of |cos|. Descend until the eighth peak.
    phi=(1+sqrt(5))/2
    series=[]
    for i in range(256):
        phase=(i+0.5)/256
        mask=0
        for t in range(32):
            if abs(cos(pi*(phase+(t+1)/phi)))**(1/phi)>0.8:
                mask|=1<<t
                if mask.bit_count()==8:break
        assert mask.bit_count()==8 and 14<=mask.bit_length()<=18
        series.append(mask)
    yield "wave8",series
    rng=Random(SEED+999)
    yield "reset",[rng.getrandbits(32) for _ in range(256)]

def packet(log,cond):
    if cond=='A': return sum(a<<q for q,a in log)
    if cond=='B': return sum(a<<q for q,a in log if (1<<q)&HINT)
    return None

def nearest(x,pool):
    # Return the first and last minimizers, count, and minimum distance.
    d=33
    for y in pool:
        e=(x^y).bit_count()
        if e<d:
            lo=hi=y
            n=1
            d=e
        elif e==d:
            n+=1
            hi=y
    return lo,hi,n,d

class Machine:
    def __init__(self,types):
        self.joint=types
        self.left=tuple(sorted({v&LO for v in types}))
        self.right=tuple(sorted({v>>16 for v in types}))
        assert (len(types),len(self.left),len(self.right))==(264,68,109)
        self.groups={}
        for p in {v&HINT for v in types}:
            self.groups[p]=tuple(v for v in types if v&HINT==p)
        self.split={}
        for p in [None,*self.groups]:
            self.split[p]=(tuple(v for v in self.left if p is None or v&HINT==p&LO),
                           tuple(v for v in self.right if p is None or v&(HINT>>16)==p>>16))
    def channels(self,c,p):
        # Only the permitted sets are passed into the update. D has no joint table.
        if c=='A':return ((p,),)
        if c=='B':return (self.groups[p],)
        if c=='C':return (self.joint,)
        return self.split[p]

def update(x,channels):
    """No original state, target ID, location of damage or score."""
    if len(channels)==1:
        return nearest(x,channels[0])
    a,b=nearest(x&LO,channels[0]),nearest(x>>16,channels[1])
    return (a[0]|b[0]<<16,a[1]|b[1]<<16,a[2]*b[2],a[3]+b[3])

def main():
    raw=list(circuits())
    ts=tuple(sorted(set(raw)))
    valid=set(ts)
    assert len(raw)==480
    engine=Machine(ts)
    write("circuits.csv","circuit_id type_id output_lsb0 intervention_lsb0",
          [(i,ts.index(y),f'{y&LO:016b}'[::-1],f'{y>>16:016b}'[::-1]) for i,y in enumerate(raw)])
    batches=dict(masks())
    write("stimuli.csv","test index mask_or_reset_hex",[(test,i,f'{m:08x}') for test,ms in batches.items() for i,m in enumerate(ms)])
    detail=[]; summary=[]; paired=[]; examples=[]
    # A complete paired endpoint file. The data file can be rebuilt from circuits and stimuli.
    with (HERE/"endpoints.csv.gz").open("wb") as fh, gzip.GzipFile(filename="",fileobj=fh,mode="wb",mtime=0,compresslevel=5) as gz, io.TextIOWrapper(gz,encoding='ascii',newline='') as stream:
        w=csv.writer(stream,lineterminator="\n")
        w.writerow("test type_id stimulus post A B C D E".split())
        for test,arr in batches.items():
            total={c:Counter() for c in CONDS}
            pair={(a,b):Counter() for a,b in [('C','D'),('B','C'),('E','D'),('B','E'),('C','E')]}
            bystim=defaultdict(set)
            for i,y in enumerate(ts):
                log=[(q,(y>>q)&1) for q in range(32)]
                before=sum(r<<q for q,r in log)
                assert before==y
                saved={c:packet(log,c) for c in CONDS}
                assert all(saved[c] is None for c in 'CDE')
                saved['E']=sum(((y>>q)&1)<<q for q in (3,12,19,28)) # separate external source
                chan={c:engine.channels(c,saved[c]) for c in CONDS}
                assert all(update(before,chan[c])[0]==before for c in CONDS)
                stat={c:Counter() for c in CONDS}
                fixed=set()
                for j,m in enumerate(arr):
                    x=m if test=='reset' else before^m
                    out={}
                    for c in CONDS:
                        lo,hi,n,d=update(x,chan[c])
                        if (c,lo) not in fixed:
                            assert update(lo,chan[c])==(lo,lo,1,0)
                            fixed.add((c,lo))
                        out[c]=lo
                        if test=='reset' and c in 'CD':
                            bystim[c,j].add(lo)
                        z=stat[c]
                        z["same"]+=int(lo==y)
                        z["other"]+=int(lo in valid and lo!=y)
                        z["invalid"]+=int(lo not in valid)
                        z["reverse"]+=int(hi==y)
                        z["unique"]+=int(n==1 and lo==y)
                        z["ties"]+=int(n>1)
                        z["uniform"]+=(1/n if (x^y).bit_count()==d else 0)
                        z["changes"]+=d
                        z["stable"]+=int(x==lo)
                        z["eligible"]+=int((x^y).bit_count()==d)
                    w.writerow([test,i,j,f'{x:08x}',*[f'{o:08x}' for o in out.values()]])
                    for (a,b),freq in pair.items():freq[(out[a]==y,out[b]==y)]+=1
                    if test=="flip2":
                        kind=('C_only' if out['C']==y and out['D']!=y else 'D_only' if out['C']!=y and out['D']==y else 'both_wrong' if out['D']!=y and out['C']!=y else 'both_right')
                        if not any(k[0]==kind for k in examples):
                            examples.append([kind,i,j,f'{y:08x}',f'{m:08x}',f'{x:08x}',*[f'{o:08x}' for o in out.values()]])
                for c,z in stat.items():
                    assert z['same']+z['other']+z['invalid']==len(arr)
                    detail.append([test,i,c,len(arr),*[z[t] for t in fields]])
                    total[c].update(z)
            if test=='reset':
                assert all(len(s)==1 for s in bystim.values())
                assert total['C']['same']==len(arr)
                assert total['D']['same']==sum(next(iter(bystim['D',j])) in valid for j in range(len(arr)))
            count=len(ts)*len(arr)
            assert total['A']['same']==count
            if test=='clean':assert all(z['same']==count for z in total.values())
            for c,z in total.items():
                summary.append([test,c,count,*[z[t] for t in fields],z['same']/count])
            for (a,b),s in pair.items():
                paired.append([test,a,b,count,s[1,1],s[1,0],s[0,1],s[0,0],(s[1,0]-s[0,1])/count])
            print(test,count,[(c,round(total[c]['same']/count*100,3)) for c in CONDS],flush=True)
    write("summary.csv","test condition cases "+" ".join(fields)+" return_rate",summary)
    write("per_type.csv","test type_id condition cases "+" ".join(fields),detail)
    write("paired.csv","test left right cases both left_only right_only neither difference",paired)
    write("examples.csv","kind type_id stimulus original mask post A B C D E",examples)
    print("All terminal states are fixed under a second update.")
fields="same other invalid reverse unique ties uniform changes stable eligible".split()
if __name__=="__main__":main()
