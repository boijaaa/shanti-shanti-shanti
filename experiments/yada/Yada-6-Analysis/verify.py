"""Run after analyse.py. Independently replay the edited response tables."""
import csv,sys,itertools,importlib.util
from pathlib import Path
from functools import lru_cache
root=Path(sys.argv[1])
spec=importlib.util.spec_from_file_location("original_check",root/"Yada-Emergence"/"check.py")
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
def replay(rule,code,seeds):
    p=list(map(int,code)); x=sum(1<<j for j in seeds)
    a=p[0]; n=x.bit_count()
    for t in range(1,1025):
        x,m=module.update(rule,False,a,x)
        b=p[2+3*a+(m>n)-(m<n)]
        yield t,m,a,b
        n=m;a=b
@lru_cache(None)
def score(rule,code,seeds,deadline):
    score=0;ok=True
    for t,n,a,b in replay(rule,code,seeds):
        if t<=512:score+=n
        if t>=deadline and n!=257:
            ok=False
            if t>=512: break
    return score,int(ok)
def policy(r):
    p=list(r["policy"])
    mode=r["variant"]
    for a in (1,2):
        if mode=='reverse' or mode==('left_only','right_only')[a-1]:p[2+3*a]=str(3-a)
        if mode=='repeat':p[2+3*a]=str(a)
    return ''.join(p)
with open("results/layout_replay.csv") as h:
    data=list(csv.DictReader(h))
assert len(data)==4096*5
for r in data:
    c=policy(r); rule=int(r['rule'])
    assert score(rule,c,(128,),257)==(int(r['score512']),int(r['central']))
    for col,seeds in zip(('from32','from224','pair','triple'),((32,),(224,),(61,195),(0,70,201))):
        assert score(rule,c,seeds,513)[1]==int(r[col])
    if r['other254'] and r['variant']=='reverse' and int(r['other254'])<254:
        failed=[j for j in range(257) if not score(rule,c,(j,),513)[1]]
        assert failed==[0,1,255,256]
print('20,480 policy evaluations checked independently at five starting layouts.')
with open("results/example3.csv",'w',newline='') as h:
    w=csv.writer(h,lineterminator='\n')
    w.writerow('start variant step n action next'.split())
    for r in data:
        if r['run']=='3' and r['variant'] in ['observed','reverse','repeat']:
            for i in (128,32,224):
                for event in replay(int(r['rule']),policy(r),(i,)):
                    w.writerow([i,r['variant'],*event])
