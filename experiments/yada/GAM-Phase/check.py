"""Independent check using scalar complex sums on exported input positions."""
import cmath,csv,math
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent/'results'
def rows(name):
    with (D/(name+'.csv')).open() as f:yield from csv.DictReader(f)
P=(1+math.sqrt(5))/2
def waves(middle,high,mode):
    grid=[]
    for t in range(560):
        z=tuple(cmath.exp(2j*math.pi*(t*freq/32+j/P)) for j,freq in enumerate((1,middle,high)))
        weight=1
        if mode=='time':weight=.2+abs(math.cos(math.pi*(t+1)/P))**(1/P)
        if mode=='three':weight=1+.8*sum(s.real for s in z)/3
        grid.append([s*weight for s in z])
    return grid
def value(x,offset,grid):
    if grid is None:
        m=sum(x)/len(x)
        return sum((p-m)**3 for p in x)/len(x)
    z=[sum(grid[p+offset][j] for p in x) for j in range(3)]
    b=z[0]*z[1]*z[2].conjugate()
    return b/abs(b)
def audit():
    assert __debug__
    expected={(r['condition'],r['test']):float(r['accuracy']) for r in rows('summary') if r['label']=='F'}
    changed={(r['id'],int(r['example'])): (int(r['remove']),int(r['insert'])) for r in rows('perturbation')}
    patterns=list(rows('patterns'))
    for setting in rows('conditions'):
        key=setting['name']
        if key not in ['phi','sum_150','geo_150','phi_three','phi_time','third_moment']:continue
        g=None if key=='third_moment' else waves(float(setting['middle']),float(setting['highest']),setting['mode'])
        q=Counter()
        for row in patterns:
            x,train,test=([int(z) for z in row[n].split()] for n in ['dense_positions','train_starts','test_starts'])
            assert max(train)<min(test)
            def paired(xs):return xs,[47-p for p in xs]
            centers=[sum(value(xx,t,g) for t in train)/len(train) for xx in paired(x)]
            for i,t in enumerate(test):
                rem,ins=changed[row['id'],i]; y=x.copy();y[y.index(rem)]=ins
                for kind,s in [('shift',x),('swap',y)]:
                    for b,a in enumerate(paired(s)):
                        f=value(a,t,g)
                        d=abs(f-centers[1-b])**2-abs(f-centers[b])**2
                        q[kind]+=.5 if abs(d)<1e-10 else int(d>0)
        for kind in ('shift','swap'):assert q[kind]/16384==expected[key,kind],(key,kind,q[kind]/16384,expected[key,kind])
        print('verified',key)
if __name__=='__main__':audit()
