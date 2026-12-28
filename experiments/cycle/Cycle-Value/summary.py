from pathlib import Path
from collections import Counter,defaultdict
import csv
D=Path(__file__).resolve().parent/'results'
def save(name,rows):
    with (D/(name+'.csv')).open('w',newline='',encoding='ascii') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def summary():
    totals=defaultdict(Counter)
    with (D/'fields.csv').open() as f:
        it=csv.DictReader(f)
        for r in it:
            t=totals[r['condition'],int(r['dose']),r['arm']]
            t.update({key:int(r[key]) for key in it.fieldnames[4:]})
            t.update(series=1,starts=64,any_rank=int(int(r['rank'])>0),any_robust_rank=int(int(r['robust_rank'])>0),
                 any_robust_top=int(int(r['robust_top'])>0),any_strong_top=int(int(r['top_and_repaired'])>0))
    rows=[]
    for (c,k,arm),a in totals.items():
        row=dict(condition=c,dose=k,arm=arm,**a)
        row.update(cyclic=a['starts']-a['fixed'],flat_static=a['series'],static_rank=0,
                null_rank=a['decided']*3/8,null_top=a['top_slots']/8,
                null_robust_rank=a['same_six']*3/8,null_robust_top=a['same_top_slots']/8)
        rows.append(row)
    save('summary',rows)
    for row in rows:
        print(' '.join(str(row[x]) for x in ('condition','arm','fixed','decided','rank','created_rank','top','robust_rank','robust_top','null_robust_rank','null_robust_top','rank_and_repaired','top_and_repaired','any_robust_rank','any_robust_top')))
if __name__=='__main__':summary()
def extra():
    totals=defaultdict(Counter)
    with (D/'additional.csv').open() as f:
        it=csv.DictReader(f)
        for r in it:
            t=totals[r['condition'],int(r['dose']),r['arm']]
            t.update({key:int(r[key]) for key in it.fieldnames[4:]})
            t.update(possible=int(int(r['possible_orders'])>0),any_single=int(int(r['single_rank'])>0),
                     any_strong=int(int(r['from_unranked_both'])>0))
    rows=[dict(condition=c,dose=k,arm=arm,**t) for (c,k,arm),t in totals.items()]
    for r in rows:
        for name in ('single_decided','single_same_five','single_same_repair','single_same_both'):
            r['null_'+name]=r[name]*3/8
    save('extra',rows)
if __name__=='__main__':extra()
def residual():
    totals=defaultdict(Counter)
    with (D/'residual_runs.csv').open() as f:
        for r in csv.DictReader(f):
            t=totals[r['condition'],int(r['dose']),r['arm'],r['training']]
            t.update(series=1,silent=int(int(r['n_active'])==0),fixed=int(r['fixed']),
                     decided=int('.' not in r['end'] and '*' not in r['end']),
                     rank=int(bool(r['order'])),top=int(r['top']!='-'))
            for k in ('top_last','omit','omit_top','repaired','both','consistent'):
                t[k]+=int(r[k])
    save('residual',[dict(condition=c,dose=k,arm=arm,training=training,**t) for (c,k,arm,training),t in totals.items()])
if __name__=='__main__':residual()
