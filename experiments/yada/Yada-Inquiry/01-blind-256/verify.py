"""Deterministic verification of submitted records, using only Python 3.10+."""
from collections import Counter
from itertools import combinations
from pathlib import Path
from math import comb
import csv,json,re
from design import prompt,data
from follow import D,E
P=Path(__file__).resolve().parent
OUT=P/'results'
N=257
SEED={128,129}
ALL=set(range(8))
SINGLE={0,1,2,4}
def write_csv(name,rows):
    with (OUT/name).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def code(on,i,d=1):
    return 4*((i-1)%N in on)+2*(i%N in on)+((i+d)%N in on)
def window(flips,start,length,d=1):
    on=SEED.symmetric_difference(flips)
    return tuple(code(on,i,d) for i in range(start,start+length))
def triples(keys):
    return ' '.join(f'{k:03b}' for k in keys)
def fullstep(rule,inp,d):
    # Independent full-ring update, using string keys rather than set membership.
    truth=f'{rule:08b}'[::-1]
    return ''.join(truth[int(inp[i-1]+inp[i]+inp[(i+d)%len(inp)],2)] for i in range(len(inp)))
def cost_search(d,needed,bound):
    """No optimal plan flips a bit outside the support of its readings.
    Therefore enumerating only flips in the support suffices for minimum cost."""
    answers=[]
    for length in range(len(needed),bound+1):
        # Only offsets (-1,0,d) with d=1 or 2, length >=4, are used.
        for start in range(N):
            support=[(start+i)%N for i in range(-1,length+d)]
            base=sum(1<<j for j,v in enumerate(support) if v in SEED)
            for count in range(bound-length+1):
                for inds in combinations(range(len(support)),count):
                    bits=base
                    for j in inds:bits^=1<<j
                    seen=set()
                    for j in range(length):
                        key=4*((bits>>j)&1)+2*((bits>>(j+1))&1)+((bits>>(j+1+d))&1)
                        seen.add(key)
                        if len(seen)+(length-j-1)<len(needed):break
                    if needed<=seen:
                        flips=sorted(support[j] for j in inds)
                        assert needed<=set(window(flips,start,length,d))
                        answers.append(dict(cost=count+length,flip=' '.join(map(str,flips)),start=start,length=length))
    minimum=min(z['cost'] for z in answers)
    return [z for z in answers if z['cost']==minimum]
def controls():
    # Count every global choice by the number of flips in the 10 relevant positions.
    # The other 247 positions cannot affect this window.
    dist=Counter()
    for s in range(N):
        support=[(s+i)%N for i in range(-1,9)]
        for k in range(3):
            weight=comb(N-len(support),2-k)
            for pair in combinations(support,k):
                dist[len(set(window(pair,s,8)))]+=weight
    assert sum(dist.values())==comb(N,2)*N
    local=Counter()
    # Every eight-lamp interval containing the original two lights.
    for s in range(122,129):
        for pair in combinations(range(s,s+8),2):
            local[len(set(window(pair,s,8)))]+=1
    assert sum(local.values())==7*28
    rows=[]
    for title,cnt in [('global',dist),('local',local)]:
        for k,n in sorted(cnt.items()):
            rows.append(dict(baseline=title,neighborhoods=k,signatures=2**k,plans=n,total=sum(cnt.values())))
    write_csv('controls.csv',rows)
    return {title:[cnt[8],sum(cnt.values())] for title,cnt in [('global',dist),('local',local)]}
def check_examples():
    by_dev={}
    for line in data().splitlines()[1:]:
        dev,src,tgt=line.split()
        by_dev.setdefault(dev,set(range(256))).intersection_update(r for r in range(256) if fullstep(r,src,1)==tgt)
    assert all(len(matches)==1 for matches in by_dev.values())
    return {k:sorted(v) for k,v in by_dev.items()}
def evaluate():
    allrows=[]; details=[]
    for n in range(1,16):
        a=f'p{n:02}'; g='ABCDE'[(n-1)//3]
        raw=(P/'records'/(a+'.json')).read_text(encoding='utf8')
        z=json.loads(raw)
        f,s,h=z['flip'],z['start'],z['length']
        assert 0<=s<N and 1<=h<=N and all(0<=v<N for v in f) and len(set(f))==len(f)
        d=2 if g=='E' else 1
        need=SINGLE if g=='D' else ALL
        observed=window(f,s,h,d)
        # All 15 replies provide the lookup order, D in the justification.
        listed=tuple(int(t,2) for t in re.findall(r'(?<![0-9])[01]{3}(?![0-9])',z['basis' if g=='D' else 'predict']))
        if g=="D": listed=listed[:4]  # further mentions of 010 justify the lower bound
        assert len(listed)==h, (a,listed,h)
        inputs=''.join('1' if i in (SEED^set(f)) else '0' for i in range(N))
        groups=Counter()
        success=0
        for r in range(256):
            result=fullstep(r,inputs,d)
            sig=''.join(result[(s+j)%N] for j in range(h))
            assert sig==''.join(str((r>>k)&1) for k in observed)
            groups[sig]+=1
            decode=dict(zip(listed,sig))
            ok=all(decode.get(k)==str((r>>k)&1) for k in need)
            success+=int(ok)
            details.append(dict(id=a,group=g,rule=r,ordered_reading=sig,prediction_correct_on_support=int(ok)))
        pairs=sum(comb(v,2) for v in groups.values())
        assert len(groups)==2**len(set(observed))
        allrows.append(dict(id=a,group=g,flip=' '.join(map(str,f)),start=s,length=h,cost=h+len(f),
                            triples=triples(observed),decoder_order_matches=int(observed==listed),
                            signatures=len(groups),max_class=max(groups.values()),colliding_pairs=pairs,
                            rules_decoded_for_task=success,mentions_euler=int(bool(re.search('オイラー|Euler',raw,re.I))),
                            mentions_injectivity=int(bool(re.search('単射|injectiv',raw,re.I)))))
    write_csv('by_trial.csv',allrows)
    write_csv('all_readings.csv',details)
    return allrows
def main():
    OUT.mkdir(exist_ok=True)
    for g,description in [(g,prompt(g)) for g in 'ABC']+[('D',D),('E',E)]:
        t=(P/(g+'.txt')).read_text(encoding='utf8').strip()
        assert t==description
        # 256 in the prompt is the last position label, never a count of rules.
        assert not any(b in t for b in ['単射','識別','オイラー','全256','256規則','デブライ','真理値','一意','網羅'])
    rows=evaluate()
    mins={};solutions=[]
    for tag,d,needed,k in [('ABC',1,ALL,10),('D',1,SINGLE,5),('E',2,ALL,11)]:
        opt=cost_search(d,needed,k)
        mins[tag]=[opt[0]['cost'],len(opt)]
        solutions.extend(dict(group=tag,**z) for z in opt)
    write_csv('optimal_plans.csv',solutions)
    ctrl=controls()
    assert ctrl['global'][0]==ctrl['local'][0]==mins['ABC'][1]
    assert all(r['decoder_order_matches'] and r['rules_decoded_for_task']==256 for r in rows)
    assert all(r['cost']==mins['ABC' if r['group'] in 'ABC' else r['group']][0] for r in rows)
    stats={'old_examples':check_examples(),'min_cost_and_count':mins,'baseline_success_and_total':ctrl,
           'unchanged_all_lamps':2**len(set(window([],0,N))),
           'A_plan_in_E':2**len(set(window([126,130],124,8,2))),
           'Euler_closure_by_overlap':all(x[-2:]==y[:2] for x,y in zip(rows[0]['triples'].split(),rows[0]['triples'].split()[1:]+['000'])),
           'groups':{}}
    for g in 'ABCDE':
        group=[r for r in rows if r['group']==g]
        stats['groups'][g]={'proposals':len(group),'injective':sum(r['signatures']==256 for r in group),
                            'distinct_plans':len({(r['flip'],r['start'],r['length']) for r in group}),
                            'perfect_prediction':sum(r['rules_decoded_for_task']==256 for r in group)}
    print(json.dumps(stats,ensure_ascii=False,indent=2))
    (OUT/'summary.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':main()
