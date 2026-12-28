"""Python 3.11+, standard library. Run after replay.rs, passing the extracted experiments/yada directory."""
import csv,sys
from pathlib import Path
from collections import Counter,defaultdict
from math import prod,perm
R=Path(sys.argv[1])
out=Path('results')
names=['Yada-Experiment','Yada-Oscillation','Yada-Emergence','Yada-Phi','GAM-Phase','Gamaya-GAM-Yada']
def csvread(p):
    with p.open(encoding='utf-8',newline='') as h: yield from csv.DictReader(h)
def rows(i,name):return csvread(R/names[i-1]/'results'/(name+'.csv'))
def save(name,headers,values):
    with (out/(name+'.csv')).open('w',newline='',encoding='utf-8') as h:
        w=csv.writer(h,lineterminator='\n');w.writerow(headers.split());w.writerows(values)
def key(r):return r['condition'],int(r['run'])
checks={}
for r in rows(1,'runs'):
    if r['mode']=='varied':checks[key(r)]=(int(r['rule']),int(r['words_ok']),int(r['perfect_origin']))
assert len(checks)==24576
training=defaultdict(list)
for r in rows(1,'training'):training[int(r['run'])].append((int(r['word']),int(r['old_mask'])))
joined=defaultdict(dict)
def seen_triple(x):
    return any(all(x>>(j%13)&1 for j in range(i,i+3)) for i in range(13))
def unique(words):
    n=len(words)
    columns=[sum(((v>>i)&1)<<j for j,v in enumerate(words)) for i in range(8)]
    return len({0,*[min(z,(1<<n)-1-z) for z in columns]})==9
unique_count=Counter()
for i,v in training.items():
    assert len(v)==16 and len(set(w for w,m in v))==16
    for k in range(17):unique_count[k]+=unique([w for w,m in v[:k]])
    joined[i]['seen111']=int(any(seen_triple(x) for w,x in v))
    joined[i]['base_ok']=checks['F',i][2]
    assert joined[i]['base_ok']==joined[i]['seen111']
# Exact count over ordered samples of distinct bytes. Subtract sequences with equal rows.
st=[1];u=[];curve=[]
for k in range(17):
    possible=prod(2**k-2*i for i in range(1,9)) if k else 0
    u.append(possible-sum(t*f for t,f in zip(st,u)))
    curve.append([k,unique_count[k],u[k]/perm(256,k)])
    st=[a+j*b for j,(a,b) in enumerate(zip([0]+st,st+[0]))]
save('identified','examples observed_unique_4096 theoretical_rate',curve)
for r in rows(1,'matched'):
    if r['arm']=='with111':
        i=int(r['run']); assert int(r['rule_after'])==checks['F',i][0]|128
        assert int(r['strict_origin'])==1
for r in rows(2,'osc_runs'):
    c,i=key(r);rule,words,base=checks[c,i]
    assert (rule,int(words==240))==(int(r['rule']),int(r['word_identity_on_240']))
    if c=='F':
        bits=int(r['strict_bits']);assert bits&1==base and bits&(1<<2)
        joined[i]['cut128_ok']=int(bool(bits&(1<<8)))
        assert joined[i]['cut128_ok']==base
for r in rows(4,'fits'):
    rule,words,_=checks[key(r)]
    assert (rule,int(words==240))==(int(r['rule']),int(r['words']))
assert all(int(r['exact'])==0 for r in csvread(R/names[3]/'spontaneous_summary.csv'))
epi=Counter()
for r in rows(3,'selected'):
    if r['method']!='sum':continue
    c,i=key(r); rule,words,_=checks[c,i]
    assert (int(r['rule']),int(r['words']))==(rule,int(words==240))
    if r['world']=='ring' and r['late']=='3' and r['nlate']=='6':
        assert rule==54;epi[i]+=1
    if r['world']=='line' and c=='F':
        joined[i].update(early_lr=int(r['early_lr']),central=int(r['full']),fixed32=int(r['any_fixed_full32']),fixed768=int(r['any_fixed_full768']),late_lr=int(r['late_lr']))
assert len(epi)==524 and sum(epi.values())==813
v=defaultdict(dict)
for r in csvread(out/'layout_replay.csv'):
    v[int(r['run'])][r['variant']]=r
assert len(v)==4096
for i,d in v.items():
    q=joined[i]; o=d['observed']; p=o['policy']
    assert q['central']==int(o['central'])
    q.update(rule=checks['F',i][0],words_ok=checks['F',i][1],earlier_36=epi[i],cohort=o['cohort'],policy=p,all4=int(o['all4']),after4=int(d['reverse']['all4']))
    if q['cohort']=='alternating':
        assert not q['seen111'] and q['early_lr'] and q['central'] and not q['fixed32'] and q['fixed768']
        assert (p[5]=='2' and p[8]=='1')==bool(q['all4'])==bool(q['late_lr'])
        assert o['score512']==d['repeat']['score512']==d['reverse']['score512']
keys='rule seen111 base_ok cut128_ok earlier_36 early_lr central fixed32 fixed768 late_lr cohort policy words_ok all4 after4'
save('joined','run '+keys,([i]+[joined[i][k] for k in keys.split()] for i in sorted(joined)))
tab=[]
for g in ('all','seen','alternating','other','late'):
    for op in ('observed','left_only','right_only','reverse','repeat'):
        sl=[d[op] for d in v.values() if g=='all' or d[op]['cohort']==g]
        def tally(*cols):return sum(prod(int(r[c]) for c in cols) for r in sl)
        changed=sum(r['score512']!=v[int(r['run'])]['observed']['score512'] for r in sl)
        extra=['']*4
        if g=='alternating' and op in ('observed','reverse'):
            extra=[sum(int(r['other254'])+int(r['from32'])+int(r['from224'])+int(r['central']) for r in sl),
                   sum(r['other254']=='254' and r['from32']=='1' and r['from224']=='1' and r['central']=='1' for r in sl),
                   tally('two64'),sum(r['two64']=='64' for r in sl)]
        tab.append([g,op,len(sl),changed,*[tally(k) for k in ['central','from32','from224','pair','triple','all4']],
                    tally('all4','words'),tally('central','all4','words'),*extra])
save('policy_effects','cohort variant n changed_score512 central from32 from224 pair triple all4 all4_words central_all4_words single_ok_pairs single_ok_series extra_pairs_ok extra_pairs_all_series',tab)
# Identify the bottleneck for Yada in the integrated test (ring).
C='ABCDEF'
back={}
for r in rows(6,'learned'):
    c,i=key(r);rule,words,_=checks[c,i]
    assert (int(r['rule']),int(r['even_saved'])+int(r['odd_saved']))==(rule,words)
    back[c,i]=(int((rule&95)==94),words)
stages=[];prev=[(0,0)]*4096
for c,k in zip(C,[0,1,2,4,8,16]):
    b=[back[c,i] for i in range(4096)]
    same=sum(m*n*(y-x) for (m,x),(n,y) in zip(prev,b))
    new=sum((n-m)*y for (m,x),(n,y) in zip(prev,b))
    assert all(n>=m for (m,x),(n,y) in zip(prev,b))
    stages.append([c,k,sum(m for m,x in b),unique_count[k],sum(x==240 for m,x in b),
                  sum(m*(x==240) for m,x in b),sum(m*x for m,x in b),same,new])
    prev=b
save('stages','condition dose marks unique all240 marks_all240 correct_of_983040 copy_gain_existing new_marks_contribution',stages)
# The same GAM input tables and direction scores were used across studies.
for f in ('patterns.csv','perturbation.csv'):
    assert (R/names[4]/'results'/f).read_bytes()==(R/names[5]/'inputs'/f).read_bytes()
scores={(r['clock'],r['test'],r['condition']):float(r['accuracy']) for r in rows(6,'gam')}
for r in rows(5,'alignment'):
    if r['attention']=='three':
        ck={'absolute':'external','first_dense':'dense','start':'start'}[r['clock']]
        assert abs(float(r['accuracy'])-scores[ck,r['test'],r['label']])<1e-10
for r in rows(5,'summary'):
    if r['condition']=='phi':
        assert abs(float(r['accuracy'])-scores['flat',r['test'],r['label']])<1e-10
flow=[]
for r in rows(6,'summary'):
    if r['world']!='ring':continue
    c=r['condition'];clock=r['clock'];test=r['test']
    a=scores[clock,test,c];correct=float(r['payload_full']);wrong=float(r['wrong_propagated'])
    base=stages[C.index(c)][6]/(4096*240)
    implied=correct/(correct+wrong) if correct+wrong else ''
    flow.append([clock,test,c,a,base,correct,wrong,implied,(correct-a*base)*100])
save('flow','clock test condition direction copy_when_correct correct wrong conditional_correct product_gap_points',flow)
print('Unique earlier 3/6 series',len(epi),'with F 111 missing',sum(not joined[i]['seen111'] for i in epi))
print('Largest ring departure from product (percentage points)',max(abs(z[-1]) for z in flow))
print('Cohorts',Counter(q['cohort'] for q in joined.values()))
