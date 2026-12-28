"""Cold restart at 2.5 billion. Handoff is the serialized h and 8 positions."""
from pathlib import Path
import subprocess,sys,time
def run(exe,out,half=2_500_000_000):
    out.mkdir(exist_ok=True)
    with (out/'relay.log').open('w') as log:
        for src,name in [('new','half.bin'),(str(out/'half.bin'),'end.bin')]:
            t=time.monotonic()
            p=subprocess.run(['prlimit','--stack=262144:262144','--core=0:0','--',str(exe),src,str(half),str(out/name)],capture_output=True,check=True,text=True)
            assert (out/name).stat().st_size==65
            line=f'{name} {time.monotonic()-t:.6f}s {p.stdout.strip()}'
            print(line,file=log,flush=True)
            print(line,flush=True)
if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]),int(sys.argv[3]) if len(sys.argv)>3 else 2_500_000_000)
