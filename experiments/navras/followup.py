"""Exploratory interventions: isolate the last internal change and local rule 111."""
import csv
from collections import Counter
from navras import OUT,DOSES,CENTER,MASK,END,step,measure,ring,dump,sweeps

def run_gate(net,h,r,mode):
    # Eligibility is a function only of the present state and fixed update.
    # It never depends on elapsed time, the target point, or the trace log.
    g=sweeps(net)
    x=0
    first=-1
    held=True
    for t in range(1,END+1):
        z=g[h]
        final=(z==g[z])
        act=bool((h^z)&1) and (final if mode=='only_last' else not final)
        x=ring(x,r) | (CENTER if act else 0)
        h=z
        if first<0 and x:first=t
        if t>=257 and x!=MASK:held=False
    return first,int(held)

def main():
    with (OUT/'runs.csv').open(encoding='utf8') as f:
        raw=list(csv.DictReader(f))
    rows=[]; totals=[]; pair=[]
    for label in DOSES:
        total=Counter()
        for row in raw:
            if row['condition']!=label or int(row['raw_first'])<=1:continue
            net,h,r,run,t0,end,held=map(lambda key:int(row[key]),('net','raw','rule','run','raw_first','sweeps2','raw_late_full'))
            a=run_gate(net,h,r,'only_last')
            b=run_gate(net,h,r,'except_last')
            assert t0==min(t for t in (a[0],b[0]) if t>0)
            assert (b[0]<0)==(t0==end)
            patch0=measure(net,r&127,h)
            patch1=measure(net,r|128,h)
            assert patch0['first']==patch1['first']==t0
            assert (patch1 if r&128 else patch0)['late_full']==held
            total.update(dict(n=1,at_last=int(t0==end),at_last_held=int(t0==end and held),
                           only_last_start=int(a[0]>0),only_last_hold=a[1],veto_last_start=int(b[0]>0),
                           veto_last_hold=b[1],held111off=patch0['late_full'],held111on=patch1['late_full']))
            rows.append(dict(condition=label,run=run,rule=r,onset=t0,internal_settled_at=end,
                            held=held,only_last_first=a[0],only_last_held=a[1],
                            veto_last_first=b[0],veto_last_held=b[1],
                            held111off=patch0['late_full'],held111on=patch1['late_full']))
            if label=='F' and run in {259,1923}:
                tr=[]
                measure(net,r,h,trace=tr)
                for t,z,pulse,m,x in tr:
                    pair.append(dict(run=run,net=net,rule=r,t=t,internal=f'{z:08b}',pulse=pulse,marks=m))
        totals.append(dict(condition=label,**{k:total[k] for k in 'n at_last at_last_held only_last_start only_last_hold veto_last_start veto_last_hold held111off held111on'.split()}))
    assert len(pair)==2*(END+1)
    dump('followup_runs',rows)
    dump('followup',totals)
    dump('pair',pair)
    for row in totals:print(row)
if __name__=='__main__':main()
