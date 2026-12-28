"""Run exactly the submitted executable and compare to the audited engine."""
from pathlib import Path
from verify import logs
import subprocess,time,json,sys
def check(path, out, reference):
    fields=list(map(int,path.read_text().split()))
    end,state,_,_=logs(reference,'wide')
    assert len(fields)==12 and sum(fields[:3])==5_000_000_000
    assert fields==end[2:5]+state
    info=json.loads(out.read_text())
    assert info['exit_code']==0 and info['stack_limit_kib']==256
    print(path.name,'matched all 3 counts and 9 final state fields')
def run(exe,dest,reference):
    dest.mkdir(exist_ok=True)
    txt=dest/(exe.stem+'.txt')
    meta=dest/(exe.stem+'.json')
    t=time.perf_counter()
    p=subprocess.run(['prlimit','--stack=262144:262144','--core=0:0','--',str(exe)],capture_output=True,check=True,text=True)
    elapsed=time.perf_counter()-t
    txt.write_text(p.stdout)
    meta.write_text(json.dumps(dict(wall_seconds=round(elapsed,6),exit_code=p.returncode,stack_limit_kib=256),indent=2)+'\n')
    print(txt.read_text(),meta.read_text(),flush=True)
    check(txt,meta,reference)
if __name__=='__main__':
    if not __debug__:raise SystemExit('Enable assertions')
    if sys.argv[1]=='check':
        ref=Path(sys.argv[2])
        for key in ['agent_free','agent_rec']:
            check(ref/(key+'.txt'),ref/(key+'.json'),ref)
    else:
        run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),Path(sys.argv[3]))
