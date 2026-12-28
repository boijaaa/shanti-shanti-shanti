"""Compile the pinned source and its experiment in one temporary Rust file."""
from pathlib import Path
import os, subprocess, hashlib, sys, tempfile
os.chdir(Path(__file__).resolve().parent)
Path('results').mkdir(exist_ok=True)
p=Path('neo_smith.rs').read_bytes()
assert hashlib.sha1(b'blob '+str(len(p)).encode()+b'\0'+p).hexdigest()=='2ab3a35b6ff13f903226d415c6306de74bb175c2'
assert p.count(b'fn main() {')==1
with tempfile.TemporaryDirectory(dir=Path.cwd()) as directory:
    tmp=Path(directory)
    exe=tmp/('exp.exe' if os.name=='nt' else 'exp')
    src=tmp/'exp.rs'
    src.write_bytes(p.replace(b'fn main() {',b'fn old_main() {')+b'\n'+Path('criterion.rs').read_bytes())
    (tmp/'self_judge.rs').write_bytes(Path('self_judge.rs').read_bytes())
    subprocess.run(['rustc','-Awarnings','--edition=2021','-O',src,'-o',exe],check=True)
    subprocess.run([exe],check=True)
if '--rust-only' not in sys.argv:
    for name in ['reach.py','verify.py','transitions.py']:
        subprocess.run([sys.executable,'-B',name],check=True)
