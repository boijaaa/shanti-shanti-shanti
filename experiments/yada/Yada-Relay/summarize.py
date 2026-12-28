"""Aggregate binary trees without counting sibling branches as independent trials."""
from pathlib import Path
import csv,sys,hashlib
from collections import defaultdict,Counter
def rows(name):
    with open(name+'.csv',encoding='utf-8',newline='') as f:yield from csv.DictReader(f)
def save(name,lines):
    with open('results/'+name+'.csv','w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(lines[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(lines)
DOSES=dict(zip('ABCDEF',[0,1,2,4,8,16]))
CRITERIA=('complete','spread','identity','equivalent','single')
NAMES=('varied','trace','one_word','finished','shuffled','compact5','frozen','replay','perfect','thin','remix','remix_replay')
def summarize():
    assert __debug__
    check=Counter()
    for x in rows('results/sources'):
        check[int(x['rule']),x['condition']]+=1
    for x in rows('native/native_weights'):
        for c in DOSES:assert check[int(x['rule']),c]==int(x[c])
    if len(sys.argv)>1:
        prev=Path(sys.argv[1])
        with prev.open(encoding='utf-8') as f:
            assert [{k:r[k] for k in ('condition','dose','run','seed_word','rule','features')} for r in csv.DictReader(f)]==list(rows('results/sources'))
        print('All 24576 source models match the previous experiment.')
    native=Counter()
    for x in rows('results/isolated'):
        for k in ('equipped','erased_sender','blank_target','no_mark'):
            native[x['condition'],k]+=int(x[k])==8
    for x in rows('native/native_summary'):
        for col,k in zip(('relay8','erased_sender8','blank_target8','no_mark8'),('equipped','erased_sender','blank_target','no_mark')):
            assert int(x[col])==native[x['condition'],k]
    # Generation masks use within-level numbering. A 1 marks an unbroken ancestry.
    doubled=[]
    for z in range(256):
        doubled.append(sum(3<<(2*j) for j in range(8) if (z>>j)&1))
    n=Counter()
    group=defaultdict(lambda:[[0]*8 for i in range(5)])
    hist=Counter()
    seen=set()
    for r in rows('results/trees'):
        mode,c=r['arm'],r['condition']
        key=mode,c,r['run']
        assert mode in NAMES and c in DOSES and key not in seen
        seen.add(key)
        n[mode,c]+=1
        assert int(r['complete'],16)==int(r['spread'],16)&int(r['identity'],16)
        if mode=='varied': orig=r
        if mode=='remix': auto=r
        if mode=='remix_replay':
            assert (int(r['complete'],16)&7)==(int(auto['complete'],16)&7)
            assert (int(r['complete'],16)>>3)==0
        if mode=='replay':
            assert (int(r['complete'],16)&7)==(int(orig['complete'],16)&7)
            assert (int(r['complete'],16)>>3)==0
        if mode=='compact5':assert int(r['equivalent'],16)==2**31-1
        if mode=='perfect':assert int(r['complete'],16)&1
        if mode=='one_word':assert r['spread']==orig['spread']
        for metric in CRITERIA:
            mask=int(r[metric],16)
            g=group[mode,c,metric]
            prev=0
            for depth,level in enumerate(g):
                size=1<<depth
                span=(1<<size)-1
                raw=(mask>>(size-1))&span
                cont=raw & (doubled[prev] if depth else 1)
                pop=cont.bit_count()
                level[0]+=cont&1
                level[1]+=bool(cont)
                level[2]+=cont==span
                level[3]+=pop
                level[4]+=raw.bit_count()
                if depth:
                    level[5]+=cont&3==3
                    level[6]+=bool(cont&3)
                    both=(cont&(cont>>1)&0x5555).bit_count()
                    level[7]+=both
                if metric=='complete' and depth==4:hist[mode,c,pop]+=1
                prev=cont
    summary=[]
    for mode in NAMES:
        for c in DOSES:
            assert n[mode,c]==4096
            for metric in CRITERIA:
                for depth,q in enumerate(group[mode,c,metric]):
                    fixed,any_path,entire,nodes,raw,both,either,splits=q
                    denom=group[mode,c,metric][depth-1][3] if depth else 0
                    summary.append(dict(arm=mode,condition=c,dose=DOSES[c],metric=metric,generation=depth,
                        fixed=fixed,any_path=any_path,entire=entire,nodes=nodes,raw_nodes=raw,
                        both_fixed_parent=both,either_fixed_parent=either,splits=splits,previous_nodes=denom,
                        mean_offspring=round(nodes/denom,7) if denom else ''))
    save('summary',summary)
    save('histogram',[dict(arm=m,condition=c,capable_g4=i,trees=hist[m,c,i]) for m in NAMES for c in DOSES for i in range(17)])
    assert all(sum(hist[m,c,j] for j in range(17))==4096 for m in NAMES for c in DOSES)
    print('arm  condition   fixed count from source through G4   any G4   all 31    G4 nodes')
    for mode in NAMES:
        for c in ('ABCDEF' if mode in ('varied','perfect','compact5') else 'EF'):
            z=group[mode,c,'complete']
            print(mode,c,[q[0] for q in z],z[-1][1:4])
if __name__=='__main__': summarize()
