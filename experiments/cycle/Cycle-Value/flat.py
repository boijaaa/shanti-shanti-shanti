"""Re-score the prior relay under all fixed tie orders. No external packages."""
from pathlib import Path
from collections import Counter
from itertools import permutations, islice
import csv

HERE = Path(__file__).resolve().parent
OUT = HERE / 'results'
DOSES = dict(zip('ABCDEF',(0,1,2,4,8,16)))
MODES = ('reference','penalty_only','all_zero')
ORIGINAL = (3,0,2,1)  # declaration, action encoded as 2*say+act
Q = (0,1,2,3,5,6,7,8)
ALL = (1 << 24)-1
OLD = {None:230528, 1:246912, 0:16640}  # 1024 steps on the prior 257-cell ring
TOTAL = 257*1024

def cases():
    with (HERE/'inputs'/'relay.csv').open(encoding='ascii',newline='') as f:
        src = csv.DictReader(f)
        for run in range(4096):
            for c,k in DOSES.items():
                group = list(islice(src,3))
                assert len(group)==3
                mask = ALL
                rows = []
                prev = 8
                for g,r in enumerate(group,1):
                    assert (r['condition'],int(r['run']),int(r['dose']),int(r['generation']))==(c,run,k,g)
                    mask &= int(r['practice_mask'],16)
                    base = int(r['base'])
                    n,e,m = (int(r[x]) for x in ('ones','estimate','goal_est'))
                    assert m==prev
                    prev=e
                    # Frozen external test prompts, with orientation set by the old goal.
                    z = e if m>4 else 8-e
                    avail = z!=4 and m!=4
                    idx = 8+Q.index(z) if avail else -1
                    pair = 23-idx if avail else -1
                    def status(j):
                        return 0 if j<0 else 1 if not base or not mask>>j&1 else j
                    rows.append((n,status(idx),status(pair),int(r['observed']),int(r['mirror']),base,mask,e))
                yield c,run,rows
        assert not next(src,None)

def policy(arm,order):
    # The arm removing the retention term never scores the tag or ring.
    def score(mode,q,code):
        if arm=='all_zero':
            return 0
        cost = (0,1,3)[mode]*TOTAL*(code in (1,2))
        if arm=='penalty_only':
            return -cost
        assert arm=='reference'
        m = OLD[(code&1) if mode==0 or code>=2 else None]
        return q*m+(8-q)*(TOTAL-m)-cost
    return tuple(max(order,key=lambda code:score(mode,q,code))
                 for mode in range(3) for q in Q)

def show(order):
    return '-'.join(f'{p:02b}' for p in order)

def evaluate(group,table):
    # 0 unknown direction, 1 unavailable, 2 rejected, 3 approved keep, 4 approved reverse.
    def gate(j):
        return j if j<2 else (2,2,4,3)[table[j]]
    choices = [(gate(x),gate(y)) for _,x,y,*_ in group]
    task = all(r[5] for r in group)
    nonneutral = task and all(r[0]!=4 for r in group)
    one = nonneutral and all(a>=2 for a,b in choices)
    both = one and all(b>=2 for a,b in choices)
    serial = task and group[0][0]<4<group[1][0] and group[2][0]<4
    triple = serial and all(a==4 for a,b in choices)
    switch = both and all({a,b}=={3,4} for a,b in choices)
    return dict(task3=task,nonneutral3=nonneutral,both_known3=both,switched3=switch,
                serial_opportunity=serial,serial_known=serial and one,serial_pair=serial and both,
                serial_reverse=triple,serial_switch=triple and switch),choices

def write(name,rows):
    with (OUT/name).open('w',encoding='ascii',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

def main():
    if not __debug__:raise ValueError('Run Python without -O.')
    OUT.mkdir(exist_ok=True)
    orders = [(a,o,policy(a,o)) for a in MODES for o in permutations(ORIGINAL)]
    tables = sorted({tbl for _,_,tbl in orders})
    ref=policy('reference',ORIGINAL)
    assert ''.join(map(str,ref))=='000033332222333322203333'
    for arm,order,tbl in orders:
        if arm!='reference':
            assert all(len(set(tbl[x:x+8]))==1 for x in (0,8,16))
    counts={(c,t):Counter() for c in DOSES for t in tables}
    for c,run,group in cases():
        for table in tables:
            stats,actions=evaluate(group,table)
            if table==ref:
                assert actions==[(r[3],r[4]) for r in group]
            counts[c,table].update({k:int(v) for k,v in stats.items()})
    detailed=[]
    summary=[]
    for c,k in DOSES.items():
        for a in MODES:
            rows=[]
            for arm,order,tbl in orders:
                if arm!=a:continue
                s=counts[c,tbl]
                rows.append(dict(condition=c,dose=k,arm=arm,order=show(order),n=4096,
                                 answers=''.join(map(str,tbl)),**s))
            detailed.extend(rows)
            original=rows[0]
            assert original['order']==show(ORIGINAL)
            results=[r['serial_reverse'] for r in rows]
            changes=[r['switched3'] for r in rows]
            summary.append({**{k:v for k,v in original.items() if k not in ('answers','order')},
                          'reverse_min':min(results),'reverse_max':max(results),
                          'orders_with_reversal':sum(r>0 for r in results),
                          'switch_max':max(changes),
                          'serial_switch_max':max(r['serial_switch'] for r in rows)})
            if a!='reference':
                assert max(changes)==0
                assert sum(r>0 for r in results)==(6 if a=='all_zero' and c in 'EF' else 0)
    assert [r['serial_opportunity'] for r in summary[::3]]==[0,0,0,0,22,132]
    assert [r['serial_reverse'] for r in summary[::3]]==[0,0,0,0,16,121]
    assert len(detailed)==6*3*24
    write('flat_orders.csv',detailed)
    write('flat.csv',summary)
    print('Replayed 73,728 prior probe pairs. Checked 24 fixed orders per condition and arm.')

if __name__=='__main__':main()
