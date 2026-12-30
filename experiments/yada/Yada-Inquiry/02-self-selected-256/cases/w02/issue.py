"""Issue the next task only after saving a digest of the preceding submission."""
from pathlib import Path
import hashlib,json,sys,time
p=Path(__file__).resolve().parent
i=int(sys.argv[1])
assert i in (1,2,3,4)
if i>1:
    prev=json.loads((p/f'log{i-1}.json').read_text())
    b=(p/f'{i-1}.json').read_bytes()
    json.loads(b)
    digest=hashlib.sha256(b).hexdigest()
else: digest=None
txt=(p/f'{i}.txt').read_bytes() if i<4 else '受付完了'.encode()
with (p/f'log{i}.json').open('x') as f:
    json.dump(dict(stage=i,time_ns=time.time_ns(),previous_sha256=digest,issued_sha256=hashlib.sha256(txt).hexdigest()),f)
print(txt.decode())
