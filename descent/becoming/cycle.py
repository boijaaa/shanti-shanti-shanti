"""Test recurrence of the decision state only. Counters never feed decisions."""
from pathlib import Path
from struct import iter_unpack

def rules():
    table=list(iter_unpack('<HHH',Path('circuit.bin').read_bytes()))
    rows=[]
    for x in range(7680):
        c=x%480
        i=(x+x//480)%16
        y,b1,b2=[(w>>i)&1 for w in table[c]]
        a=1 if b1 else 2 if b2 else 0
        rows.append((4*y+b1+2*b2+2*a,a,y,c,i))
    assert len({(v[3],v[4]) for v in rows})==7680
    return rows
def recurrence(rows,cap=2000000):
    p=[961*j for j in range(8)]
    h=0
    def step():
        nonlocal h
        x=p[h]
        p[h]=(x+1)%7680
        h=(h+rows[x][0])%8
    # Cycle detection with doubling intervals. No shortcuts in the Rust measurements.
    ref=(tuple(p),h)
    power=1
    lam=0
    for count in range(1,cap+1):
        step()
        lam+=1
        if ref==(tuple(p),h):break
        if power==lam:
            ref=(tuple(p),h)
            power*=2
            lam=0
    else:return None
    p=[961*j for j in range(8)]
    h=0
    q=p.copy()
    k=0
    for _ in range(lam):step()
    mu=0
    while p!=q or h!=k:
        step()
        x=q[k]
        q[k]=(x+1)%7680
        k=(k+rows[x][0])%8
        mu+=1
    return mu,lam
if __name__=='__main__':print(recurrence(rules()))
