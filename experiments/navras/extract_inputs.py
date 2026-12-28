from zipfile import ZipFile
from pathlib import Path
from io import TextIOWrapper
import csv
import sys
path=Path(__file__).resolve().parent/'inputs'
source=Path(sys.argv[1])
for pack,table,names,cond in [
('Yada-Experiment','training','run example word old_mask new_mask',lambda row:True),
('Yada-Experiment','runs','condition run rule perfect_marks',lambda r:r['mode']=='varied'),
('Yada-Emergence','selected','condition run rule policy full',lambda r:r['world']=='ring' and r['method']=='sum')]:
 with ZipFile(source/(pack+'.zip')) as z, z.open(pack+'/results/'+table+'.csv') as f, (path/(table+'.csv')).open('w',newline='') as dest:
  rows=csv.DictReader(TextIOWrapper(f));w=csv.DictWriter(dest,names.split(),extrasaction='ignore',lineterminator='\n')
  w.writeheader();w.writerows(r for r in rows if cond(r))
