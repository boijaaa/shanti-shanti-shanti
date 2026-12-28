"""Compile the original NL-SIE grammar into three masks per circuit."""
import numpy as np
import json,struct
from pathlib import Path
from itertools import product
from upstream import structural_memory as sm
from upstream import verify_circuit_choices as v
def run():
    rows=v.scan()
    assert len(rows)==480 and len(set((t,m) for t,_,m in rows))==408
    table=bytearray()
    # Python and Rust bit numbering: bit 0 is input 0. Last operator changes fastest.
    def pack(xs):return sum(int(b)<<i for i,b in enumerate(xs))
    for idx,(p,q,ops) in enumerate(product(v.PAIR_0,v.PAIR_1,product((0,1),repeat=3))):
        spec=(p,q,ops)
        rules=[sm.Rule(0,j,*ab,op) for j,(ab,op) in enumerate(zip((p,q,(4,5)),ops))]
        assert tuple(rules)==sm.expand(0,sm.signature(rules))
        pred=tuple(int(x) for x in sm.infer(dict(enumerate(rules))))
        y,can,valid=rows[idx]
        assert y==pred
        masks=[pack(y)]
        for j in (0,1):
            diff=[v.evaluate(spec,x,j)!=y[x] for x in range(16)]
            assert diff==[j in z for z in valid]
            masks.append(pack(diff))
        table.extend(struct.pack('<HHH',*masks))
    assert len(table)==2880
    return bytes(table)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Assertions required')
    Path('circuit.bin').write_bytes(run())
    print('NL-SIE: 480 circuits x 16 inputs, normal + two internal gate checks. 2880 bytes.')
