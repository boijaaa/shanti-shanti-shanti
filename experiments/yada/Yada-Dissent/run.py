"""Build from the unchanged, pinned yada.rs. No cargo packages or network."""
from pathlib import Path
import hashlib, subprocess, tempfile, os, sys
root=Path(__file__).resolve().parent
os.chdir(root)
if not (root/'inputs'/'relay.csv').exists():
    subprocess.run([sys.executable, '-B', root.parent/'restore.py', root.name], check=True)
source=Path("yada.rs").read_bytes()
assert hashlib.sha256(source).hexdigest()=="e03842ac8da94da2807bc920d33f79995a2e4f19b43a42dedd9c3d5ac8fd0053"
needle=b'fn main() {'
assert source.count(needle)==1
with tempfile.TemporaryDirectory(dir=root) as t:
    tmp=Path(t)
    (tmp/'test.rs').write_bytes(source.replace(needle,b'mod dissent;\nfn main() {\n    if std::env::args().nth(1).as_deref()==Some("dissent") { return dissent::run(); }'))
    (tmp/'dissent.rs').write_bytes(Path('dissent.rs').read_bytes())
    (tmp/'recheck.rs').write_bytes(Path('recheck.rs').read_bytes())
    exe=tmp/('run.exe' if os.name=='nt' else 'run')
    subprocess.run(['rustc','--edition=2021','-O',tmp/'test.rs','-o',exe],check=True)
    subprocess.run([exe,'dissent'],check=True)
subprocess.run([sys.executable,'-B','check.py'],check=True)
if Path('analyze.py').is_file():
    subprocess.run([sys.executable,'-B','analyze.py'],check=True)
subprocess.run([sys.executable,"-B","matched.py"],check=True)
subprocess.run([sys.executable,"-B","verify_extra.py"],check=True)
subprocess.run([sys.executable,"-B","probe/probe.py"],check=True)
