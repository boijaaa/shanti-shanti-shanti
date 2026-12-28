"""Short stack-sensitive controls. May run in a subprocess with Linux prlimit."""
from pathlib import Path
import subprocess,sys
from bench import bench
def test(exe,d):
    d.mkdir(exist_ok=True)
    for mode in ('become','return','loop'):
        bench(exe,d,('small_'+mode,mode,'wide','masks',1000,256))
    for mode in ('become','return'):
        bench(exe,d,('regular_'+mode,mode,'wide','masks',20000,8192))
if __name__=='__main__':test(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
