"""Linux measurements. Full run: python -B bench.py ./layers results-dir"""
from pathlib import Path
import os,resource,sys,json,subprocess,time
from concurrent.futures import ThreadPoolExecutor
def bench(exe,dest,task):
    label,mode,variant,logic,n,stack=task
    out=dest/(label+'.log')
    visit=dest/(label+'.csv')
    start=time.perf_counter()
    # prlimit applies to the child process alone.
    cmd=['prlimit','--stack='+str(stack*1024)+':'+str(stack*1024),'--core=0:0','--',str(exe),mode,variant,logic,str(n),str(visit)]
    with out.open('wb') as stream:
        child=subprocess.Popen(cmd,stdout=stream,stderr=subprocess.STDOUT)
        _,status,used=os.wait4(child.pid,0)
        child.returncode=os.waitstatus_to_exitcode(status)
    data=dict(label=label,mode=mode,variant=variant,logic=logic,requested=n,
              stack_limit_kib=stack,exit_code=child.returncode,wall_seconds=round(time.perf_counter()-start,6),
              cpu_seconds=round(used.ru_utime+used.ru_stime,6),peak_rss_kib=used.ru_maxrss)
    (dest/(label+'.json')).write_text(json.dumps(data,indent=2)+'\n')
    print(data,flush=True)
    assert child.returncode==0, data
    assert f'final,{n},' in out.read_text()
    return data
def run(exe,dest,n):
    dest.mkdir(exist_ok=True)
    tasks=[('base','become','base','masks',n,256),('wide','become','wide','masks',n,256),
           ('gates','become','wide','gates',n,256)]
    with ThreadPoolExecutor(max_workers=3) as pool:
        list(pool.map(lambda t:bench(exe,dest,t),tasks))
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 5_000_000_000)
