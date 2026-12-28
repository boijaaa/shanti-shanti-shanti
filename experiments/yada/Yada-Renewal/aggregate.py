"""Summarize learned rule frequencies without treating a repeated route as replication."""
from collections import Counter, defaultdict
from pathlib import Path
import csv
def rows(name):
    with Path(f'results/{name}.csv').open(encoding='utf-8') as f:
        yield from csv.DictReader(f)
def write(name,data):
    with Path(f'results/{name}.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(data)
def calc():
    counts=defaultdict(Counter)
    for x in rows("learning"):
        counts[x['condition']][int(x['rule'])]+=1
    weights=[dict(rule=rule,**{c:m[rule] for c,m in counts.items()}) for rule in sorted(set().union(*counts.values()))]
    write('weights',weights)
    rules={}
    modes=[]
    for x in rows('feedback_rules'):
        mode=x.pop('mode')
        if mode not in modes: modes.append(mode)
        rules[mode,int(x['rule']),int(x['horizon'])]={k:int(v) if v else None for k,v in x.items()}
    lag={(int(x['rule']),int(x['max_lag'])):{k:int(v) for k,v in x.items()} for x in rows('lag')}
    results=[]
    for mode in modes:
        for h in [1024,4096]:
            for (c,m),dose in zip(counts.items(),[0,1,2,4,8,16]):
                def add(fn):
                    return sum(n*fn(rules[mode,r,h]) for r,n in m.items())
                results.append(dict(mode=mode,horizon=h,condition=c,dose=dose,runs=sum(m.values()),
                    distinct_rules=len(m),ever=add(lambda x:x['updates']>0),
                    tail_any=add(lambda x:x['tail_updates']>0),
                    tail_every=add(lambda x:x['tail_update_steps']==256),
                    tail_any_link=add(lambda x:x['tail_links']>0),
                    tail_every_link=add(lambda x:x['tail_link_steps']==255),
                    tail_chain=add(lambda x:x['tail_max_chain']==256),
                    tail_full=add(lambda x:x['tail_full_steps']==256),
                    tail_full_and_quiet=add(lambda x:x['tail_full_steps']==256 and not x['tail_updates']),
                    tail_mean_marks='%.6f'%(add(lambda x:x['tail_marks_sum'])/(sum(m.values())*256)),
                    unknown_cycle=add(lambda x:x['period'] is None),
                    confirmed_chain=add(lambda x:x['endless_chain']==1)))
    write('summary',results)
    delays=[]
    for h in range(1,9):
        for (c,m),dose in zip(counts.items(),[0,1,2,4,8,16]):
            stat={k:sum(n*lag[r,h][k] for r,n in m.items()) for k in ('cycle','fresh_cycle','helps_cycle','fresh_helps_cycle')}
            delays.append(dict(condition=c,dose=dose,max_lag=h,runs=sum(m.values()),**stat))
    write('delayed',delays)
    print('       ever     every    chain   lag8    helps    full   original   mean')
    for q in results:
        if q['mode']=='mutual' and q['horizon']==4096:
            c=q['condition']
            old=next(r for r in results if r['condition']==c and r['mode']=='original' and r['horizon']==4096)
            d=next(r for r in delays if r['condition']==c and r['max_lag']==8)
            print(c,*[str(n).rjust(8) for n in (q['ever'],q['tail_every'],q['tail_chain'],d['cycle'],d['helps_cycle'],q['tail_full'],old['tail_full'],q['tail_mean_marks'])])
if __name__=='__main__': calc()
