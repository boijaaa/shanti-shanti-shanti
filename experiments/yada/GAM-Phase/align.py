"""Exploratory timing control. Only the clock used for attention weights changes."""
from gam import P,N,TRAIN,TEST,OUT,dump,evaluate,sample,np
import csv
def align(u,clocks,mode):
    a=np.arange(512+48)[:,None]
    phase=np.arange(3)/P
    phi=np.array([1.,P,P**2])
    h=np.exp(2j*np.pi*(a*phi/32+phase))
    t=u-clocks
    if mode=='time':
        g=.2+abs(np.cos(np.pi*(t+1)/P))**(1/P)
    else:
        g=1+.8*h[t].real.mean(axis=-1)
    z=(h[u]*g[...,None]).sum(axis=-2)/g.sum(axis=-1)[...,None]
    prod=z[...,0]*z[...,1]*z[...,2].conj()
    prod/=np.maximum(np.abs(prod),1e-12)
    return np.stack((prod.real,prod.imag),axis=-1)
def main():
    u=sample()
    with (OUT/'patterns.csv').open() as f:
        starts=np.array([np.fromstring(r['train_starts']+' '+r['test_starts']+' '+r['test_starts'],dtype=int,sep=' ') for r in csv.DictReader(f)])
    clocks={'absolute':0,'start':starts[:,:,None,None],'first_dense':u.min(axis=-1,keepdims=True)}
    rows=[]
    with (OUT/'summary.csv').open() as f:
        target={(r['condition'],r['label'],r['test']):float(r['accuracy']) for r in csv.DictReader(f)}
    for mode in ('time','three'):
        for ref,clock in clocks.items():
            f=align(u,clock,mode)
            for label,k in zip('ABCDEF',(0,1,2,4,8,16)):
                scores=evaluate(f,k)
                for i,kind in enumerate(('shift','swap')):
                    acc=scores[:,i*TEST:(i+1)*TEST,:].mean(axis=(1,2))
                    if ref=='absolute':assert acc.mean()==target['phi_'+mode,label,kind]
                    rows.append((mode,ref,label,kind,acc.mean(),acc.std(ddof=1)/N**.5))
                    if label=='F': print(*rows[-1])
    dump('alignment','attention clock label test accuracy se',rows)
if __name__=='__main__':main()
