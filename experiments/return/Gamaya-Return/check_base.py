"""Check a local copy of the unmodified upstream source and temporary variants."""
import hashlib, os, sys, subprocess, tempfile, re
from pathlib import Path
from shutil import which

here=Path(__file__).resolve().parent
base=Path(sys.argv[1]).resolve()
assert hashlib.sha256(base.read_bytes().replace(b'\r\n',b'\n')).hexdigest()=='85900216b37ce2140c46d8f787e3a9b6b91ab3e7d18651e365148c6f172dce3f'
src=base.read_text(encoding="utf-8")
rustc=which(os.getenv('RUSTC','rustc'))
assert rustc,'rustc required'
exe='run.exe' if os.name=='nt' else 'run'
def build(path,code=None):
    cp=subprocess.run([rustc,'-O',str(path),'-o',exe],capture_output=True,encoding='utf-8',errors='replace')
    if code:
        assert cp.returncode!=0 and f'[{code}]' in cp.stderr,cp.stderr
        print(code,'verified')
    else:assert cp.returncode==0,cp.stderr
def run(*args):
    return subprocess.check_output([str(Path(exe).resolve()),*args],encoding='utf-8')
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    if '--all' in sys.argv:
        build(base)
        output=run('all')
        old=(here/'result'/'original.txt').read_text(encoding='utf-8')
        def norm(x):return re.sub(r'層\([0-9]+秒\)','層(T)',x)
        assert norm(output)==norm(old),output
        print('Original matches, except time')
    for mark in ('E0597','E0382'):
        lines=src.splitlines()
        idx,=[i for i,l in enumerate(lines) if 'error['+mark+']' in l]
        lines[idx]=lines[idx].replace('// ','',1)
        Path('invalid.rs').write_text('\n'.join(lines)+'\n',encoding='utf-8')
        build('invalid.rs',mark)
    # Exercise Asat with a single algebraic rewrite and the original engine.
    extra='''
fn main() {
    let phi=PHI as f32;
    let negative=(-1.0/PHI) as f32;
    let mut d=Delver{depth:0,bottom:10};
    let mut ctx=Context::from_waker(Waker::noop());
    for _ in 0..3 {assert!(Pin::new(&mut d).poll(&mut ctx).is_pending());}
    let depth=d.depth;
    std::thread::sleep(std::time::Duration::from_millis(30));
    assert_eq!(d.depth,depth);
    assert_eq!(gamaya(d),10);
    println!("polls=3, idle=30ms, depth_while_paused={depth}, resumed_to=10");
    let held=gamaya(Mrityu(Some(Box::new(Life{holding:Some("static"),_pulse:Pulse}))));
    assert_eq!(held.holding,Some("static"));
    println!("Some(static string literal): accepted");
    for x in [phi,negative]{
        let probe=(x+1.0_f32)/x;
        let (there,n)=gamaya(Asat{claim:probe,steps:0});
        println!("start={x:?}, U={probe:?}, extra_T={n}, end={there:?}");
        assert_eq!(there,phi);
        assert_eq!(n,if x==phi {1}else{37});
    }
    for start in [phi,negative] {
        for i in -4096i32..=4096 {
            if i==0 {continue;}
            let x=f32::from_bits((start.to_bits() as i64 + i as i64) as u32);
            let (y,_)=gamaya(Asat{claim:x,steps:0});
            assert_eq!(y,phi);
        }
    }
    println!("Original Asat: 16384/16384 perturbed cases to phi");
}
'''
    Path('variants.rs').write_text(src.replace('fn main() {','fn prior_main() {')+extra,encoding='utf-8')
    build('variants.rs')
    print(run(),end='')
