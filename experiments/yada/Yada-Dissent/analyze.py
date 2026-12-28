"""Rescore all probes from frozen rules. Derive readouts for actual shared errors."""
import csv, functools, itertools
from pathlib import Path
from collections import defaultdict, Counter
R=Path(__file__).resolve().parent/'results'
doses=dict(zip('ABCDEF',(0,1,2,4,8,16)))
def read(name):
    with (R/(name+'.csv')).open() as f:
        yield from csv.DictReader(f)
def save(name, rows):
    with (R/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def bit(rule,c): return (rule>>c)&1
def key(r): return (r['condition'],int(r['run']),int(r['generation']))
def write_counts(data,fields):
    return [dict(zip(fields,k))|dict(dose=doses[k[0]])|v for k,v in sorted(data.items())]
def getkey(c,a):
    if a=='none': return 0
    return bit(c,{'left':2,'left_no_pair':2,'right':0,'center':1}[a])
@functools.cache
def check(arm,table):
    def ans(c,mask,w):
        y=int(c>0)
        r=table[2*w+getkey(c,arm)]
        return bit(r,(7*y)^mask^w)==y
    return (sum(ans(c,m,w) for c,m,w in itertools.product(range(8),(0,4,2,1),(0,1))),
            sum(ans(7,6,w) for w in (0,1)),sum(ans(5,6,w) for w in (0,1)))
@functools.cache
def replay(t,s,arm,table):
    pts=[0]*5
    bad=0
    fixed=0
    badmask=0
    for c in range(8):
        y=int(c>0)
        wrong=bit(t,c)!=y
        if wrong:
            assert bit(s,c)!=y
            bad+=1
            badmask|=1<<c
        for w in range(2):
            x=(bit(t,c)<<2)|(bit(s,c)<<1)|(y^w)
            r=table[2*w+getkey(c,arm)]
            for j,m in enumerate((0,4,2,1,6)):
                pts[j]+=bit(r,x^m)==y
            fixed+=int(wrong and bit(r,x)==y)
    return pts,bad,fixed,badmask
models={}
main=defaultdict(Counter)
for r,p in zip(read('lineage'),read('probes'),strict=True):
    c,i,g=key(r)
    assert key(r)==key(p)
    a=int(r['rule'])
    t=models[c,i,g-1][1] if g>1 else 254
    ok=int(r['base']) and (g==1 or models[c,i,g-1][2])
    models[c,i,g]=(t,a,ok)
    pair=int(r['judge0']),int(r['judge1'])
    vals,bad,fixed,bm=replay(t,a,'none',(pair[0],0,pair[1],0))
    assert [*vals,fixed]==[int(p[n]) for n in list(p)[4:]]
    assert bad==int(r['native_bad'])
    # For normal, always ignoring the cue excludes every case in which it matters.
    n=main[c,g]
    n.update(n=1,truth_table=int(a==254),bad_parent=int(bad>0),bad_contexts=bad,
             all_corrected=int(bad>0 and fixed==bad*2),any_corrected=int(fixed>0),
             observed_normal=int(vals[0]==16),observed_singles=int(vals[:4]==[16]*4),
             full_task_chain=int(ok),both_bad_corrections=fixed)
save('direct_summary',write_counts(main,['condition','generation']))
detail=defaultdict(Counter)
links={}; actual={}; tables={}; witnesses=[]; seen={}
for r in read('recheck'):
    c,i,g=key(r); a=r['arm']; key0=(c,i,a)
    t,s,base=models[c,i,g]
    assert links.get(key0,(0,True))[0]+1==g
    tab=tuple(int(r[q]) for q in ('t00','t01','t10','t11'))
    z=check(a,tab)
    assert z==tuple(int(r[q]) for q in ('normal64','seen111_2','held101_2'))
    ok=sum(z)==68
    chain=links.get(key0,(0,True))[1] and ok
    links[key0]=(g,chain)
    assert (ok,chain)==(int(r['pass68']),int(r['linked68']))
    exposed=int(r['first_saw111'])
    assert seen.setdefault((c,i),exposed)==exposed
    if a in ('left','right') and g==1: assert ok==exposed
    if a not in ('left','right'): assert not ok
    # Give the child exactly the same facts as its teacher, including the same
    # observation polarity. Does it repair the teacher's own decision table?
    prior_errors=False
    repaired=False
    if g>1:
        old=tables[key0]
        assert all((u & ~v)==0 for u,v in zip(tab,old))
        idx=check(a,old)
        prior_errors=sum(idx)<68
        if a=='left':
            assert all((v & ~goal)==0 for v,goal in zip(old,(232,234,212,213)))
            # Every parent error is a missing 1. No zero can turn into one.
            repaired=any((u & ~v)!=0 for u,v in zip(tab,old))
    tables[key0]=tab
    pts,bad,fixed,bm=replay(t,s,a,tab)
    success=bad>0 and fixed==2*bad and pts[0]==16 and chain
    if g==2: actual[key0]=(success,bm,tab)
    prev,prev_mask,prev_tab=actual.get(key0,(False,0,None))
    repeated=g==3 and prev and success
    n=detail[c,g,a]
    n.update(n=1,first_exposed=exposed,normal=int(z[0]==64),seen111=int(z[1]==2),held101=int(z[2]==2),
             all68=int(ok),linked68=int(chain),linked_base_and_68=int(chain and base),
             real_opportunity=int(bad>0),raw_contexts=bad,real_fixed=int(bad>0 and fixed==bad*2),
             real_accepted_and_fixed=int(bad>0 and pts[0]==16),real_plus_68=int(success),
             parent_judgment_flawed=int(prior_errors),left_same_input_judgment_repair=int(repaired),
             repeated_opportunity=int(g==3 and prev_mask!=0 and bad>0),
             repeated_correction=int(repeated),later_new_error=int(repeated and bm & ~prev_mask != 0))
    if repeated and a=='left':
        witnesses.append(dict(condition=c,run=i,g1_rule=models[c,i,1][1],g2_rule=t,g3_rule=s,
            g1_errors=prev_mask,g2_errors=bm,new_error=int(bool(bm & ~prev_mask)),
            g2_tables='|'.join(map(str,prev_tab)),g3_tables='|'.join(map(str,tab))))
assert len(links)==4096*6*5 and all(v[0]==3 for v in links.values())
rr=write_counts(detail,['condition','generation','arm'])
for row in rr:
    if row['arm']!='left' or row['generation']==1: row['left_same_input_judgment_repair']=''
save('recheck_summary',rr)
save('witnesses',witnesses)
print('OK: all direct probes, 368,640 recheck rows, and',len(witnesses),'two successive corrections (left)')
for c in doses:
    for g in (1,2,3):
        print(c,g, *(f'{k}={v}' for k,v in detail[c,g,'left'].items() if k in (
               'linked68','linked_base_and_68','real_opportunity','real_plus_68','repeated_correction','later_new_error')))
