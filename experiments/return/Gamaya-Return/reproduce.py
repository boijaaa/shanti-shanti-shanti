"""Regenerate the supplemental Rust/CSV outputs, without changing the input files."""
from pathlib import Path
from shutil import which
import os, subprocess as sp, sys, tempfile, csv
from io import StringIO

root=Path(__file__).resolve().parent
rustc=which(os.environ.get('RUSTC','rustc'))
assert rustc, "Install rustc or set RUSTC"
full="--all" in sys.argv
def match(text,rel):
    ref=(root/rel).read_text(encoding="utf-8")
    assert list(csv.reader(StringIO(text)))==list(csv.reader(StringIO(ref))),rel
    print('verified',rel,flush=True)
with tempfile.TemporaryDirectory() as td:
    cwd=Path(td)
    (cwd/'result').mkdir()
    for program in ['probe','alt','guard']:
        exe=cwd/(program+('.exe' if os.name=='nt' else ''))
        sp.run([rustc,'--edition=2021','-O',str(root/'src'/(program+'.rs')),'-o',str(exe)],check=True)
        if not full and program!='probe':continue
        out=sp.check_output([str(exe),'all'],encoding='utf-8',cwd=td)
        if program=='probe':
            match(out,'result/summary.csv')
            for part in ('neighbors','pulses','trace','noise'):
                match((cwd/'result'/(part+'.csv')).read_text(encoding="utf-8"),'result/'+part+'.csv')
        else:match(out,'result/'+program+'.csv')
    (cwd/'lamps.py').write_bytes((root/'lamps'/'lamps.py').read_bytes())
    sp.run([sys.executable,'-B',str(cwd/'lamps.py')],cwd=td,stdout=sp.DEVNULL,check=True)
    match((cwd/'lamps.csv').read_text(encoding='utf-8'),'lamps/lamps.csv')
    if not full:print('Quick checks complete. Add --all for the two exhaustive scans.')
