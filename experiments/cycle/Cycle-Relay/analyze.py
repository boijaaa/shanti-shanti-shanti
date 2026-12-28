"""Metrics fixed in protocol.md. No results are used for training."""
import csv
from collections import Counter
from pathlib import Path
from itertools import islice
from check_choice import solve,Q_VALUES
D=Path(__file__).resolve().parent/'results'
REF=''.join(str(2*s+a) for _,_,s,a,*_ in solve())
DOSES=dict(zip('ABCDEF',(0,1,2,4,8,16)))
ARMS=['relay','cut','own_only','agree_only','shuffle']
def write(file,rows):
    with (D/file).open('w',newline='',encoding='ascii') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def read():
    with (D/'lineage.csv').open(encoding='ascii') as f:
        raw=csv.DictReader(f)
        for run in range(4096):
            for c,k in DOSES.items():
                group=list(islice(raw,3))
                assert len(group)==3
                for g,r in enumerate(group,1):
                    for key in ('dose','run','generation','rule','gate','base','tag','ones','hits','estimate','goal_est','observed','mirror'):
                        r[key]=int(r[key])
                    assert (r['condition'],r['dose'],r['run'],r['generation'])==(c,k,run,g)
                yield c,run,group
        assert not list(raw)
def sign(n):
    return (n>4)-(n<4)
def paired(pol,n,e):
    if n==4 or sign(n)!=sign(e): return False
    for actual,learned in ((n,e),(8-n,8-e)):
        a=Q_VALUES.index(actual)
        b=Q_VALUES.index(learned)
        if any(pol[j+b]!=REF[j+a] for j in (0,8,16)):return False
    return True
def measure():
    summaries={c:Counter() for c in DOSES}
    individuals={(c,g):Counter() for c in DOSES for g in range(1,4)}
    controls={(c,a):Counter() for c in DOSES for a in ARMS}
    chains=[]
    for c,run,group in read():
        s=summaries[c]
        s['runs']+=1
        b=p=nonneutral=direction=complete=opp=True
        prev=8
        full={a:True for a in ARMS}
        pair={a:True for a in ARMS}
        cheap={a:True for a in ARMS}
        for g,r in enumerate(group,1):
            n,e=r['ones'],r['estimate']
            h=individuals[c,g]
            base=bool(r['base'])
            b &= base
            valid=n!=4
            nonneutral &= valid
            correct=valid and sign(n)==sign(e)
            direction &= correct
            conflict=sign(n)*sign(prev)<0
            opp &= conflict
            assert r['goal_est']==(8 if g==1 else group[g-2]['estimate'])
            for a in ARMS:
                table=r[a]
                full[a] &= table==REF
                pair[a] &= paired(table,n,e)
                cheap[a] &= correct and table[8+Q_VALUES.index(min(e,8-e))]=='2' and table[8+Q_VALUES.index(max(e,8-e))]=='3'
            p &= full['relay']
            complete=b and p and pair['relay']
            if complete:
                assert direction and nonneutral
                assert (r['observed'],r['mirror'])==((4,3) if conflict else (3,4))
            conditions=dict(runs=True,base=base,base_chain=b,gate=r['gate']>0,nonneutral=valid,
                estimated=correct,neutral=not valid,neutral_undecided=(not valid and e==4),
                wrong_direction=sign(n)*sign(e)<0,no_estimate=valid and e==4,
                full_table=r['relay']==REF,full_table_chain=p,paired=paired(r['relay'],n,e),
                base_and_full=b and p,complete_chain=complete,eligible_conflict=b and conflict,
                strict_conflict=complete and conflict,eligible_aligned=b and sign(n)*sign(prev)>0,
                strict_aligned=complete and not conflict,eligible_serial=b and opp,strict_serial=complete and opp,
                actual_against=b and conflict and r['observed']==4)
            for key,value in conditions.items():h[key]+=int(value)
            prev=n
        flags=dict(task3=b,policy3=p,task_policy3=b and p,nonneutral3=nonneutral,
                   eligible3=b and nonneutral,direction3=b and direction,
                   paired3=b and pair['relay'],strict3=complete,
                   opposed3=opp,serial_opportunity=b and opp,serial_strict=complete and opp,
                   all_reversed=b and opp and all(r['observed']==4 for r in group))
        for key,value in flags.items():s[key]+=int(value)
        for a in ARMS:
            v=controls[c,a]
            for key,value in dict(eligible=b and nonneutral,cheap3=b and cheap[a],
                                  paired3=b and pair[a],full3=b and full[a] and pair[a],
                                  actual_opportunity=b and opp,serial_paired=b and pair[a] and opp).items():
                v[key]+=int(value)
        chains.append(dict(condition=c,run=run,**{k:int(v) for k,v in flags.items()}))
    def row(c,d,**kw):
        return dict(condition=c,dose=DOSES[c],**kw,**dict(d))
    write('summary.csv',[row(c,s) for c,s in summaries.items()])
    write('generation.csv',[row(c,h,generation=g) for (c,g),h in individuals.items()])
    write('controls.csv',[row(c,v,arm=a) for (c,a),v in controls.items()])
    write('chains.csv',chains)
    print((D/'summary.csv').read_text(encoding='ascii'))
if __name__=='__main__': measure()
