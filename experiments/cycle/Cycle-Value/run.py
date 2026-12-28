"""Python 3.10+; rustc with std::array::from_fn. No network access required."""
from pathlib import Path
import os, subprocess, tempfile, sys,hashlib
os.chdir(Path(__file__).resolve().parent)
def py(name):
    subprocess.run([sys.executable,'-B',name],check=True)
def main():
    Path('results').mkdir(exist_ok=True)
    for root,manifest in (('sources','sources/SHA256SUMS'),('.','design.sha256')):
        for row in Path(manifest).read_text().splitlines():
            h,p=row.split()
            if hashlib.sha256((Path(root)/p).read_bytes()).hexdigest()!=h:raise ValueError(p)
    if not Path('inputs/relay.csv').is_file():
        py('restore.py')
    py('flat.py')
    with tempfile.TemporaryDirectory() as d:
        exe=Path(d)/('field.exe' if os.name=='nt' else 'field')
        src=Path(d)/'main.rs'
        chunks=['#![allow(dead_code)]']
        for name in ('approval','choice','yada'):
            chunks.extend(['mod '+name+' {', Path('sources',name+'.rs').read_text(encoding='utf-8'),
                Path('bridge',name+'.rs').read_text(encoding='utf-8'),'}'])
        chunks.append(Path('experiment.rs').read_text(encoding='utf-8'))
        chunks.append(Path('additional.rs').read_text(encoding='utf-8'))
        chunks.append(Path('residual.rs').read_text(encoding='utf-8'))
        src.write_text('\n'.join(chunks),encoding='utf-8')
        subprocess.run(['rustc','--edition=2021','-O',str(src),'-o',str(exe)],check=True)
        subprocess.run([str(exe)],check=True)
    if '--rust-only' in sys.argv:return
    for name in ['summary.py','independent.py','verify.py','check_residual.py']:py(name)
if __name__=='__main__':main()
