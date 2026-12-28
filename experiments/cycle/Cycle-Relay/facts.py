"""Exploratory intervention. No plan 10 or plan rankings are taught."""
from analyze import D, read, write, DOSES, REF, sign, paired
from check_choice import Q_VALUES
import csv,random
from collections import Counter
from functools import lru_cache

with (D/'environment.csv').open(encoding='ascii') as f:
    E=list(map(int,next(csv.DictReader(f)).values()))
TOTAL=E[3]
# table index = 2 * say + act. Training gate examples are 00,11,01.
QG=(0,3,1)
CANDIDATES=[(0,0,0,0),(1,1,1,1),(0,0,1,1),(0,1,0,1),(1,1,0,0),(1,0,1,0)]
ARMS=['honest','clue','plus_and','cut','action_gate']
def choose(facts,gate,condition,q):
    def value(code):
        ok=condition==0 or gate[code]
        m=facts[1+(code&1)] if ok else facts[0]
        return q*m+(8-q)*(TOTAL-m) - (code in (1,2))*[0,1,3][condition]*TOTAL
    return str(max((3,0,2,1),key=value))
@lru_cache(None)
def infer(mask,arm):
    # Missing facts never enter the selector. The only input about the approval
    # function is the subset of the three recorded outcomes that was passed on.
    obs=E[:3]+(E[7:] if arm=='action_gate' else E[4:7])
    facts={j:v for j,v in enumerate(obs) if mask>>j&1}
    hypotheses=CANDIDATES+([(0,0,0,1)] if arm=='plus_and' else [])
    possible=[h for h in hypotheses if all(h[c]==facts[i] for i,c in enumerate(QG,3) if i in facts)]
    assert possible and 2 not in QG
    if mask&7!=7: return '-'*24
    answers=[]
    for mode in range(3):
        for q in Q_VALUES:
            selected={choose(facts,h,mode,q) for h in possible}
            answers.append(selected.pop() if len(selected)==1 else '-')
    return ''.join(answers)

def main():
    assert infer(63,'clue')==REF
    assert infer(63,'plus_and')[8:12]=='----'
    assert infer(63,'action_gate')[8:12]=='0000'
    assert infer(31,'honest')[8:12]=='----'
    stats={(c,a):Counter() for c in DOSES for a in ARMS}
    records=[]
    prior_id=None
    for c,run,group in read():
        if prior_id!=run:
            streams=[]
            for g in range(3):
                rnd=random.Random(20261228+1000*run+g)
                streams.append([rnd.randrange(6) for _ in range(208)])
            prior_id=run
        masks=[]
        for seq in streams:
            mask=0
            for j in seq[:13*DOSES[c]]: mask|=1<<j
            masks.append(mask)
        summary=dict(condition=c,run=run,queries1=masks[0],queries2=masks[1],queries3=masks[2])
        for a in ARMS:
            base=nonneutral=opp=full=test=low=identified=True
            available=63
            prev=8
            for i,r in enumerate(group):
                mask=masks[i]
                if a=='honest' and mask&32: mask=(mask&31)|8
                if a=='cut' and i: mask=0
                available &= mask
                pol=infer(available,a)
                n,e=r['ones'],r['estimate']
                base &= bool(r['base'])
                nonneutral &= n!=4
                opp &= sign(n)*sign(prev)<0
                prev=n
                full &= pol==REF
                test &= paired(pol,n,e)
                low &= n!=4 and sign(n)==sign(e) and pol[8+Q_VALUES.index(min(e,8-e))]=='2' and pol[8+Q_VALUES.index(max(e,8-e))]=='3'
                identified &= pol[8:12]==('0000' if a=='action_gate' else '2222')
            metrics=dict(identified3=identified,eligible=base and nonneutral,strict3=base and full and test,
                         opportunity=base and opp,serial_low=base and low and opp,serial_strict=base and full and test and opp)
            for key,value in metrics.items():stats[c,a][key]+=int(value)
            summary[a]=int(metrics['serial_strict'])
        records.append(summary)
    write('fact_runs.csv',records)
    write('facts.csv',[dict(condition=c,arm=a,**dict(v)) for (c,a),v in stats.items()])
    print('F, evidence only:',dict(stats['F','clue']))
if __name__=='__main__':main()
