"""Build a temporary version running the new f32 rule in upstream Asat through gamaya.
No upstream file is changed. Use --all for the exhaustive scan.
"""
from pathlib import Path
import hashlib, os, subprocess, sys, tempfile
from shutil import which
root=Path(__file__).resolve().parent
source=Path(sys.argv[1]).resolve().read_text(encoding='utf-8')
assert hashlib.sha256(source.encode()).hexdigest()=='85900216b37ce2140c46d8f787e3a9b6b91ab3e7d18651e365148c6f172dce3f'
guard=(root/'src'/'guard.rs').read_text(encoding='utf-8').split('use std::thread;')[1].split('fn main(){')[0]
start=source.index("impl Speech for f32")
end=source.index("impl Speech for f64")
variant=source[:start]+guard+'''
impl Speech for f32 {
    fn retell(self) -> f32 { advance(self) }
}
'''+source[end:source.index("fn main() {")]+'''
fn main() {
    for start in [PHI as f32,(-1.0/PHI) as f32,0.0,-7.3]{
        let (x,n)=gamaya(Asat{claim:start,steps:0});
        println!("start={start:?} end={x:?} changes={n}");
        assert_eq!(x,PHI as f32);
    }
    if env::args().any(|s|s=="all") {every_lie();}
}
'''
rustc=which(os.getenv("RUSTC","rustc"))
assert rustc, 'rustc required'
with tempfile.TemporaryDirectory() as tmp:
    rs=Path(tmp)/'integrated.rs'
    exe=Path(tmp)/('integrated.exe' if os.name=='nt' else 'integrated')
    rs.write_text(variant,encoding='utf-8')
    subprocess.run([rustc,'-O','-A','dead_code','-A','unused_imports',str(rs),'-o',str(exe)],check=True)
    out=subprocess.check_output([str(exe)]+(['all'] if '--all' in sys.argv else []),encoding='utf-8')
    if '--all' in sys.argv:
        assert '真実に着いた   4278190081個' in out and '着かなかった   0個' in out
    print(out,end='')
