"""GAM phase-relation probe. Python 3.10+, NumPy. No audio, no network."""
from pathlib import Path
import csv, math, os
for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:
    os.environ[key]='1'
import numpy as np
OUT=Path(__file__).resolve().parent/'results'
OUT.mkdir(exist_ok=True)
P=(1+math.sqrt(5))/2
SEED=20261228
N,L,K=256,48,12
TRAIN,TEST=16,32
CONFIGS={
 'phi':(P,P*P,'flat'),
 'phi_zero_phase':(P,P*P,'zero_phase'),
 'phi_time':(P,P*P,'time'),
 'phi_three':(P,P*P,'three'),
 'phi_magnitude':(P,P*P,'magnitude'),
 'geo_150':(1.5,2.25,'flat'),
 'sum_150':(1.5,2.5,'flat'),
 'sum_sqrt2':(math.sqrt(2),1+math.sqrt(2),'flat'),
 'geo_165':(1.65,1.65**2,'flat'),
 'third_moment':(0.,0.,'moment'),
}
def dump(name,fields,lines):
    with (OUT/(name+'.csv')).open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(fields.split());w.writerows(lines)

def sample():
    rng=np.random.default_rng(SEED)
    base=np.empty((N,K),int)
    start=np.empty((N,TRAIN+TEST),int)
    jitter=np.empty((N,TEST,K),int)
    for i in range(N):
        x=np.sort(rng.choice(L,K,replace=False));base[i]=x
        start[i,:TRAIN]=rng.choice(256,TRAIN,replace=False)
        start[i,TRAIN:]=256+rng.choice(256,TEST,replace=False)
        blank=np.setdiff1d(np.arange(L),x)
        jitter[i]=x
        jitter[i,np.arange(TEST),rng.integers(K,size=TEST)]=rng.choice(blank,TEST)
    clean=np.broadcast_to(base[:,None,:],(N,TRAIN+TEST,K))
    data=np.concatenate((clean,jitter),axis=1)
    offsets=np.concatenate((start,start[:,TRAIN:]),axis=1)
    u=np.stack((data,L-1-data),axis=2)+offsets[:,:,None,None]
    assert u.shape==(N,80,2,K)
    assert np.all(np.diff(np.sort(u),axis=-1)>0)
    dump('patterns','id dense_positions train_starts test_starts',(
        (i,' '.join(map(str,b)),' '.join(map(str,s[:TRAIN])),' '.join(map(str,s[TRAIN:])))
        for i,(b,s) in enumerate(zip(base,start))))
    dump('perturbation','id example remove insert',(
        (i,j,x[k],y[k]) for i,x in enumerate(base) for j,y in enumerate(jitter[i])
        for k in np.flatnonzero(x!=y)))
    return u

def features(u,r,q,mode):
    if mode=='moment':
        # Equivalent to maintaining the first three raw moments and a fixed count.
        centered=u-u.mean(axis=-1,keepdims=True)
        return (centered**3).mean(axis=-1,keepdims=True)
    t=np.arange(512+L)[:,None]
    phase=np.arange(3)/P if mode!='zero_phase' else np.zeros(3)
    carrier=np.exp(2j*np.pi*(t*np.array([1,r,q])/32+phase))
    weights=np.ones(len(t))
    if mode=='time':weights=.2+np.abs(np.cos(np.pi*(t[:,0]+1)/P))**(1/P)
    if mode=='three':weights=1+.8*carrier.real.mean(axis=1)
    z=(weights[:,None]*carrier)[u].sum(axis=-2)/weights[u].sum(axis=-1)[...,None]
    if mode=='magnitude':
        return np.round(abs(z),10)
    b=z[...,0]*z[...,1]*z[...,2].conj()
    b=b/np.maximum(np.abs(b),1e-12)
    return np.stack([b.real,b.imag],axis=-1)

def evaluate(f,k):
    if k==0:return np.full((N,TEST*2,2),.5)
    centers=f[:,:k].mean(axis=1)
    dist=((f[:,TRAIN:,:,None,:]-centers[:,None,None,:,:])**2).sum(axis=-1)
    margin=(dist[...,1]-dist[...,0])*np.array([1.,-1.])
    return np.where(np.abs(margin)<1e-10,.5,margin>0).astype(float)

def run():
    data=sample()
    summary=[];raw=[];paired=[];scores={}
    for key,args in CONFIGS.items():
        f=features(data,*args)
        for label,k in zip('ABCDEF',[0,1,2,4,8,16]):
            sc=evaluate(f,k)
            for i,test in enumerate(('shift','swap')):
                a=sc[:,i*TEST:(i+1)*TEST,:].mean(axis=(1,2))
                scores[key,label,test]=a
                summary.append([key,label,k,test,N,N*2*TEST,a.mean(),a.std(ddof=1)/N**.5])
                raw.extend((key,label,test,j,v) for j,v in enumerate(a))
    rng=np.random.default_rng(SEED+1)
    indices=rng.integers(N,size=(5000,N))
    for key in CONFIGS:
        for test in ('shift','swap'):
            diff=scores['phi','F',test]-scores[key,'F',test]
            lo,hi=np.quantile(diff[indices].mean(axis=1),[.025,.975])
            paired.append([key,test,diff.mean(),lo,hi])
            print(f'{key:18s} {test} {scores[key,"F",test].mean():.6f} diff {diff.mean():+.6f} [{lo:.6f}, {hi:.6f}]')
    dump('summary','condition label examples_per_direction test patterns tests accuracy se_over_patterns',summary)
    dump('by_pattern','condition label test pattern accuracy',raw)
    dump('paired','reference test phi_minus_reference lo95 hi95',paired)
    dump('conditions','name middle highest mode',([key,*v] for key,v in CONFIGS.items()))
    assert np.all(scores['phi','F','swap']==scores['phi_zero_phase','F','swap'])
    assert np.all(scores['phi_magnitude','F','shift']==.5)
if __name__=='__main__':run()
