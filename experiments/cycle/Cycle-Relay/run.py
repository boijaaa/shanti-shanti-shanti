"""Offline reproduction. Python 3.10+ and rustc (edition 2021, std only)."""
import hashlib, os, sys, subprocess as sp, tempfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
Path("results").mkdir(exist_ok=True)
def read(f):
    return Path(f).read_text(encoding="utf-8")
sources = {}
for line in read('sources/SHA256SUMS').splitlines():
    digest, name = line.split()
    path=Path('sources')/name
    if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
        raise ValueError(f'Check file or line endings: {path}')
    sources[path.stem]=read(path)
def invoke(f):
    sp.run([sys.executable, '-B', f],check=True)
invoke('native.py')
with tempfile.TemporaryDirectory() as tmp:
    tmp=Path(tmp)
    # Original implementations remain in their own modules. Adapters in
    # those modules call the private API without touching the source files.
    chunks=['#![allow(dead_code)]']
    for name in ('approval','choice','neo_smith','yada'):
        chunks.extend(['mod '+name+' {',sources[name], read('bridge/'+name+'.rs'), '}'])
    chunks.append(read('relay.rs'))
    source=tmp/'experiment.rs'
    source.write_text('\n'.join(chunks),encoding='utf-8')
    exe=tmp/('experiment.exe' if os.name=='nt' else 'experiment')
    sp.run(['rustc','--edition=2021','-O',str(source),'-o',str(exe)],check=True)
    sp.run([str(exe)],check=True)
invoke('check_choice.py')
invoke('analyze.py')
invoke('facts.py')
invoke('self_control.py')
invoke('verify.py')
