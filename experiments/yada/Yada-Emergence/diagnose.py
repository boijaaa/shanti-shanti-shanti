"""Post-selection diagnostics. All trajectories here are regenerated from policy codes."""
from pathlib import Path
from collections import Counter,defaultdict
from functools import lru_cache
from check import update
import csv,random
D=Path(__file__).resolve().parent/'results'
def read(name):
    with (D/(name+'.csv')).open(newline='') as f:
        yield from csv.DictReader(f)
def write(name,keys,rows):
    with (D/(name+'.csv')).open('w',newline='') as f:
        w=csv.writer(f);w.writerow(keys.split());w.writerows(rows)

def run(rule,ring,policy,steps):
    x=1<<128
    n=1
    p=tuple(map(int,policy))
    a=p[0]
    for t in range(1,steps+1):
        x,m=update(rule,ring,a,x)
        yield t,x,a,m
        a=p[2+3*a+(m>n)-(m<n)]
        n=m

@lru_cache(None)
def constant(r,ring,x,len_):
    out=[]
    for a in range(4):
        y=x;s=0
        for _ in range(len_):
            y,m=update(r,ring,a,y);s+=m
        out.append(s)
    return out

def phases():
    hist=Counter()
    for v in read('selected'):
        if v['world']=='ring' and v['method'] in ('sum','late_only') and int(v['nlate']) and int(v['late']):
            hist[v['method'],v['rule'],v['policy']]+=1
    rows=[]; stats=defaultdict(Counter)
    for (method,rs,code),freq in sorted(hist.items()):
        r=int(rs)
        seq=list(run(r,True,code,768+6+1536))
        vals=stats[method]
        wins=0
        for t in range(768,774):
            x=seq[t-1][1]
            ahead=seq[t:t+1536]
            keep=sum(v[3] for v in ahead)
            fixed=constant(r,True,x,1536)
            wins+=int(keep>max(fixed))
            joint_again=all((u[2],u[3])==(v[2],v[3]) for u,v in zip(ahead,ahead[6:]))
            rows.append([method,r,code,freq,t,seq[t-1][3],keep,*fixed,int(keep>max(fixed)),int(joint_again)])
            vals['repeats']+=freq*joint_again
            vals['cont']+=freq*keep
            vals['best']+=freq*max(fixed)
            vals['win_instances']+=freq*(keep>max(fixed))
        vals['all6']+=freq*(wins==6); vals['any6']+=freq*(wins>0); vals['n']+=freq
    write('phase_tests','method rule policy weight stop_t start_n continued fixed_center fixed_left fixed_right fixed_both continued_wins six_repeats',rows)
    for key,v in stats.items():
        print('phase',key,dict(v),[round(v[x]/(6*1536*v['n']),4) for x in ['cont','best']])

def alternative():
    # Diagnostic only. Reverse direction once. No policy was shown this sequence.
    out=[]
    for r in (94,126,222,254):
        for ring in (False,True):
            for kind in ('one_reversal','scrambled_balanced','left','right','both'):
                actions=[1]*128+[2]*128
                if kind=='scrambled_balanced':random.Random(20261228).shuffle(actions)
                if kind in ('left','right','both'): actions=[dict(left=1,right=2,both=3)[kind]]*256
                actions += [actions[-1]]*768
                x=1<<128;full=0;cum=0;late=True
                for t,a in enumerate(actions,1):
                    x,n=update(r,ring,a,x)
                    if n==257 and not full:full=t
                    if t>=257:late &= n==257
                    if t<=512:cum+=n
                out.append(['ring' if ring else 'line',r,kind,full,cum,int(late)])
    write('aperiodic','world rule schedule first sum512 full',out)

def main():
    by=defaultdict(Counter); pairs=Counter(); cases=defaultdict(Counter)
    examples={}
    for r in read('selected'):
        w,c,g=r['world'],r['condition'],r['method']
        a=int(r['early'])>0;b=int(r['late'])>0; e=int(r['nearly'])>0; n=int(r['nlate'])>0
        lr=r['early_lr']=='1';f=r['full']=='1'
        better=int(r['chosen_sum768'])>int(r['best_sum768'])
        early_win=int(r['chosen_sum32'])>int(r['best_sum32'])
        s=by[w,c,g]
        s.update(dict(n=1,full=f,early=a,late=b,early_lr=lr,lr_full=lr and f,
                  lr_full_beats_fixed32=lr and f and early_win,
                  lr_full_no_fixed32=lr and f and r['any_fixed_full32']=='0',
                  lr_full_layout=lr and f and r['layouts']=='1',
                  lr_full_layout_words=lr and f and r['layouts_words']=='1',
                  early_n=e,late_n=n,late_joint=b and n,late_joint_beats_fixed=b and n and better,
                  always_const_after_full=b and f and r['any_fixed_full768']=='1',
                  late_action_full=b and f,layout_words=r['layouts_words']=='1',
                  full_and_layout_words=f and r['layouts_words']=='1',
                  full_and_no_fixed768=f and r['any_fixed_full768']=='0',
                  gain_over_fixed=int(r['gain_vs_fixed'])>0,
                  both_oscillations=b and n and int(r['late'])==3 and int(r['nlate'])==6))
        if g in ('sum','late_only'):
            cases[w,c,g,int(r["rule"])].update(n=1,lr_full=int(lr and f),joint=int(b and n),full=int(f))
        if w=='ring' and g=='sum' and b and n:
            pairs[c,int(r['rule']),int(r['late']),int(r['nlate'])]+=1
            name='joint_high' if better else 'joint_low'
            examples.setdefault(name,r)
        if g=='sum' and c=='F' and lr and f and not b:
            examples.setdefault(w+'_lr',r)
    keys=list(next(iter(by.values())))
    write('summary','world condition method '+' '.join(keys),([*k,*[v[x] for x in keys]] for k,v in by.items()))
    write('by_rule','world condition method rule n lr_full joint full',([*k,v['n'],v['lr_full'],v['joint'],v['full']] for k,v in sorted(cases.items())))
    for (w,c,m),d in by.items():
        if m=='sum' or (m=='late_only') or (c=='F' and m in ['random','fixed','peak']):
            print(w,c,m,*[d[k] for k in ('full','lr_full','lr_full_no_fixed32','late_n','late_joint','late_joint_beats_fixed','full_and_no_fixed768','layout_words','lr_full_layout_words')])
    print('joint',pairs)
    raw=[]
    for nm,r in examples.items():
        print(nm,r['condition'],r['run'],r['rule'],r['policy'])
        for t,x,a,m in run(int(r['rule']),r['world']=='ring',r['policy'],1024):
            raw.append([nm,r['world'],r['condition'],r['run'],r['rule'],r['policy'],t,a,m])
    write('examples','name world condition run rule policy t action n',raw)
    phases()
    alternative()
if __name__=='__main__':main()
