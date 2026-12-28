"""Independent checks of the archived NL-SIE records. No long run required."""
from pathlib import Path
from struct import unpack
from cycle import rules,recurrence
import sys,json,csv
N=5_000_000_000
SIZE=7680
def logs(d,name):
    lines=(d/(name+'.log')).read_text().splitlines()
    def record(k):return next(line.split(',')[1:] for line in lines if line.startswith(k+','))
    last=list(map(int,record('final')[:-1]))
    state=list(map(int,record('state')))
    assert last[1]==state[0]
    data=json.loads((d/(name+'.json')).read_text())
    assert data['exit_code']==0 and data['requested']==last[0]
    assert data['stack_limit_kib']==(8192 if name.startswith('regular') else 256)
    with (d/(name+'.csv')).open() as f:
        visits=[(int(row['circuit']),int(row['input']),int(row['visits'])) for row in csv.DictReader(f)]
    assert [(c,i) for c,i,_ in visits]==[divmod(j,16) for j in range(SIZE)]
    visits=[v for c,i,v in visits]
    assert sum(visits)==sum(last[2:5])==last[0]
    assert [min(visits),max(visits)]==list(map(int,record('visits')))
    assert max(visits)-min(visits)<=8
    marks=[list(map(int,l.split(',')[1:-1])) for l in lines if l.startswith('mark,')]
    assert marks[-1][0]==last[0] and marks[-1][2:]==last[2:]
    assert all(z[0]==sum(z[2:5]) for z in marks)
    assert marks[0][0]==0
    return last,state,visits,marks
def recover(rows,positions):
    # Each full sweep adds S to that cursor. Residual increments are strictly positive.
    sweep=sum(1+SIZE*r[1] for r in rows)
    hits=[0]*SIZE
    used=[]
    for j,end in enumerate(positions):
        start=961*j
        turns,rem=divmod(end-start,sweep)
        count=turns*SIZE
        for x in range(SIZE):
            _,a,_,c,i=rows[x]
            hits[16*c+i]+=turns
        for step in range(SIZE):
            if rem==0:break
            _,a,_,c,i=rows[(start+step)%SIZE]
            rem-=1+SIZE*a
            hits[16*c+i]+=1
            count+=1
            assert rem>=0
        assert rem==0
        used.append(count)
    counts=[0,0,0,0]
    for _,a,y,c,i in rows:
        n=hits[16*c+i]
        counts[a]+=n
        counts[3]+=n*y
    return sum(used),counts,hits,used
def stream(rows,n,wide=True):
    p=[961*j for j in range(8)]
    h=0
    digest=0
    for _ in range(n):
        q,x=divmod(p[h],SIZE)
        step,a,y,c,i=rows[x]
        b=step-4*y-2*a
        ev=(c*16+i)*32+y*16+4*b+a
        digest=(((digest<<7)|(digest>>57))+ev)&((1<<64)-1)
        p[h]=(p[h]+1+SIZE*a)%(SIZE<<36) if wide else (x+1)%SIZE
        h=(h+step+((q>>(3*(x%12)))&7))%8
    return [h]+p,digest
def main(d):
    if not __debug__: raise SystemExit('Enable assertions')
    rows=rules()
    mu,period=recurrence(rows)
    assert (mu,period)==(15,61440)
    assert stream(rows,mu,False)[0]==stream(rows,mu+period,False)[0]
    print('base preperiod/period:',mu,period)
    a=logs(d,'base')
    b=logs(d,'wide')
    c=logs(d,'gates')
    assert b==c
    assert len(b[3])==56 and all(t[1]==0 and t[-1]==0 for t in b[3])
    assert a[0][0]==b[0][0]==N
    assert a[0][-1]==b[0][-1]==0
    assert stream(rows,mu+(N-mu)%period,False)[0]==a[1]
    assert {2**32,N//2,N}<={r[0] for r in b[3]}
    print('wide vs direct gates: same state, counts, 7680 visit counts, and',len(b[3]),'checkpoints')
    bound=6727+15361*N
    assert bound<(SIZE<<36)
    print('max position bound and wrap threshold:',bound,SIZE<<36)
    for name,n in [('half',N//2),('end',N)]:
        state=list(unpack('<B8Q',(d/(name+'.bin')).read_bytes()))
        assert 0<=state[0]<8
        depth,counts,hits,used=recover(rows,state[1:])
        m=next(r for r in b[3] if r[0]==n)
        assert depth==n and counts==m[2:6]
        if n==N:
            assert state==b[1] and hits==b[2]
        print(name,'steps recovered from 8 positions:',depth,'uses per position:',used)
    for prefix,n in [('small',1000),('regular',20000)]:
        correct,code=stream(rows,n)
        for kind in (['return','become','loop'] if n==1000 else ['return','become']):
            last,state,visits,marks=logs(d,prefix+'_'+kind)
            assert state==correct and last[6]==code and recover(rows,state[1:])[2]==visits
            if kind=='return':assert last[-1]>0
            if kind=='become':assert last[-1]==0
    for n in [1,100,1000,1000000]:
        for z,wide in [(a,False),(b,True)]:
            assert next(m[6] for m in z[3] if m[0]==n)==stream(rows,n,wide)[1]
    print('Python reference and short controls passed')
    print('wide action counts, none / first / second:',b[0][2:5])
    print('minimum/maximum visits:',min(b[2]),max(b[2]))
    print('65-byte restart matched all nine fields')
if __name__=='__main__':main(Path(sys.argv[1]) if len(sys.argv)>1 else Path('results'))
