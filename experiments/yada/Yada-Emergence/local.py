"""Exploratory follow-up. Start from a constant and edit one decision per update.
No candidate is rewarded for rhythm. Python 3.10+ with no dependencies."""
from collections import Counter
from functools import cache
from diagnose import read,write,run
from check import trajectory

@cache
def evaluate(rule,wall,p):
    ring=wall=='ring'
    values=[n for _,_,_,n in run(rule,ring,p,512)]
    return sum(values),max(1,max(values)),sum(values[256:])

def neighbors(p):
    for i in range(13):
        for alt in '0123':
            if alt!=p[i]:yield p[:i]+alt+p[i+1:]

def study():
    counts=Counter()
    for row in read('selected'):
        if row['world']=='ring' and row['method']=='sum':
            counts[row['condition'],int(row['rule'])]+=1
    rules=sorted({r for _,r in counts})
    rows=[]; report=[]; table=[]; impacts=[]
    for rule in rules:
        for wall in ('ring','line'):
            for j,goal in enumerate(('sum','peak','late_only')):
                p='3'*13
                for step in range(100):
                    scores=evaluate(rule,wall,p)
                    score,peak,early,late,ne,nl,full=trajectory(rule,wall,p)
                    assert (score,peak)==scores[:2]
                    options=list(neighbors(p))
                    opt=max(options,key=lambda q:evaluate(rule,wall,q)[j])
                    best=evaluate(rule,wall,opt)[j]
                    ties=sum(evaluate(rule,wall,q)[j]==best for q in options)
                    improve=best>scores[j]
                    rows.append([wall,rule,goal,step,p,*scores,early,late,ne,nl,full,ties,opt if improve else 'stop'])
                    if step==0:
                        for test in options:
                            idx=next(i for i,s in enumerate(test) if s!='3')
                            impacts.append([wall,rule,goal,idx,test,evaluate(rule,wall,test)[j],int(improve and test==opt)])
                    if not improve:break
                    p=opt
                else:raise RuntimeError("Unexpectedly long search")
                report.append((wall,rule,goal,step,p,early,late,ne,nl,full,*scores))
                if wall=='ring' and rule==54:
                    print(wall,rule,goal,step,p,early,late,ne,nl,full,scores)
    for wall in ('ring','line'):
        for goal in ('sum','peak','late_only'):
            for c in 'ABCDEF':
                a=Counter()
                for w,r,g,k,p,e,l,ne,nl,full,*scores in report:
                    if (w,g)!=(wall,goal):continue
                    ct=counts[c,r]
                    a.update(dict(n=ct,changed=ct*(k>0),full=ct*full,
                                  action_cycle=ct*(l>0),count_cycle=ct*(nl>0),
                                  both=ct*(l>0 and nl>0),a3_n6=ct*(l==3 and nl==6)))
                assert a['n']==4096
                table.append([wall,goal,c,*a.values()])
    write('local_steps','world rule goal step policy sum512 peak512 late256 early late nearly nlate full tied_best_neighbors next',rows)
    write('local_first_neighbors','world rule goal index policy score chosen',impacts)
    write('local_summary','world goal condition n changed full action_cycle count_cycle both a3_n6',table)
    traces=[]
    found=[r for r in rows if r[0]=='ring' and r[1]==54 and r[2]=='sum']
    for row in found:
        step,p=row[3],row[4]
        for t,x,a,n in run(54,True,p,1024):
            traces.append([step,p,t,a,n])
    write('local_traces','step policy t action n',traces)
if __name__=='__main__': study()
