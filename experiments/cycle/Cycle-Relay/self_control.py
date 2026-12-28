"""Counterfactual diagnostics with a flat objective or a missing/crossed signal."""
from collections import Counter
from functools import lru_cache
from analyze import D, DOSES, read, write, sign, Q_VALUES
from check_choice import ring,TOTAL

TOTALS = {a:ring(a) for a in (None,0,1)}
@lru_cache(None)
def rank(mode,q,flat,ties):
    def score(code):
        total=TOTALS[code&1 if mode==0 or code>=2 else None]
        kept=0 if flat else q*total+(8-q)*(TOTAL-total)
        return kept-[0,1,3][mode]*TOTAL*(code in (1,2))
    order=(3,0,2,1) if ties=='original' else (0,3,2,1)
    return max(order,key=score)
def main():
    stats={(c,g):Counter() for c in DOSES for g in range(1,4)}
    for c,run,group in read():
        for g,r in enumerate(group,1):
            n,e=r['ones'],r['estimate']
            peer=group[g%3]['estimate']
            valid=n!=4
            vals=dict(all=1,nonneutral=valid,own_correct=valid and sign(n)==sign(e),
                      no_sensor_correct=valid and sign(n)==sign(4),
                      other_correct=valid and sign(n)==sign(peer),
                      opposite=sign(n)*sign(e)<0,undecided=valid and e==4,
                      neutral=n==4,neutral_spurious=n==4 and e!=4)
            for key,v in vals.items():stats[c,g][key]+=int(v)
    write('sensor.csv',[dict(condition=c,generation=g,**dict(row)) for (c,g),row in stats.items()])
    rows=[]
    for flat in (False,True):
        for ties in ('original','reversed'):
            for mode in range(3):
                plans=[rank(mode,q,flat,ties) for q in Q_VALUES]
                rows.append(dict(flat=int(flat),ties=ties,mode=mode,plans=''.join(map(str,plans)),
                    paired=sum(a==2 and b==3 for a,b in zip(plans[:4],plans[:3:-1]))))
    write('objective.csv',rows)
if __name__=='__main__':main()
