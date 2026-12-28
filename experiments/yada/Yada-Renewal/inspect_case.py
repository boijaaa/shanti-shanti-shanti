"""Independent scalar reconstruction of counterfactual forks for rules 22 and 122."""
import csv
N=257
def step(rule,m,p,action):
    mask=[a^b for a,b in zip(p,action)]
    def get(j):
        k=4*(m[j-1] and (mask[j-1]>>1))+m[j]*2+(m[(j+1)%N] & mask[(j+1)%N])
        return (rule>>k)&1
    return [get(j) for j in range(N)],mask

def choose(rule,m,p):
    base=step(rule,m,p,[0]*N)[0]
    changes=[0]*N
    for i in range(N):
        if not m[i]: continue
        left=i-1
        right=(i+1)%N
        for j,bit in [(left,1),(right,2)]:
            if base[j]:continue
            p[i]^=bit
            k=4*(m[j-1] and (p[j-1]>>1))+m[j]*2+(m[j+1] & p[j+1]) if j<N-1 else 4*(m[j-1] and (p[j-1]>>1))+m[j]*2+(m[0]&p[0])
            if (rule>>k)&1: changes[i]|=bit
            p[i]^=bit
    return changes

def run(rule,actor,start):
    m=[int(i==128) for i in range(N)]
    p=[3]*N
    for t in range(1,start):
        m,p=step(rule,m,p,choose(rule,m,p))
    for name in ('keep','cancel','cancel_marks','hold_all'):
        x=m[:]
        y=p[:]
        for h in range(13):
            d=choose(rule,x,y)
            chosen=d[:]
            if h==0:
                if name in ('cancel','cancel_marks'): chosen[actor]=0
                if name=='hold_all': chosen=[0]*N
            z,w=step(rule,x,y,chosen)
            if h==0 and name=='cancel_marks': w[actor]=y[actor]^d[actor]
            yield [rule,start+h,h,actor,name,sum(x),y[actor],d[actor],chosen[actor],z[actor-1],z[actor+1],sum(z),sum(int(a>0) for a in d)]
            x,y=z,w
if __name__=='__main__':
    cases=[]
    for a in [(22,127,769),(122,1,267)]:
        cases.extend(run(*a))
    with open('results/examples.csv','w',newline='') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow('rule,t,lag,site,fork,marks_before,policy_before,need,applied,left_after,right_after,marks_after,deciding_sites'.split(','))
        w.writerows(cases)
