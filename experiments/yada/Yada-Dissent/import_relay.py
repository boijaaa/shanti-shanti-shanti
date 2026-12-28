"""Optional import. Only the frozen paths used for the matched replay are included."""
import csv,zipfile,sys,io,hashlib
from pathlib import Path
path=Path(__file__).resolve().parent/'inputs'
with zipfile.ZipFile(sys.argv[1]) as z:
    raw=z.read('Yada-Relay/results/models.csv')
    hashval=hashlib.sha256(raw).hexdigest()
    assert hashval in z.read('Yada-Relay/SHA256SUMS').decode()
    print(hashval)
    with (path/'relay.csv').open('w',newline='') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow('condition run node rule features'.split())
        for i,r in enumerate(csv.reader(io.TextIOWrapper(io.BytesIO(raw)))):
            if i and r[2] in ('1','2','4'): w.writerow(r[:5])
