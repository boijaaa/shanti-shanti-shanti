"""Verify a fresh, offline replay without changing the archived submissions."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TASKS = {
    '01-blind-256': (['verify.py','report.py'], 'Blind-256.html'),
    '02-self-selected-256': (['assess.py','recheck.py','report.py'],'Self-Selected-256.html'),
    '03-use-and-identifiability': (['compare.py'],'comparison.csv'),
}

def check():
    if not __debug__:
        raise SystemExit('Run without -O or PYTHONOPTIMIZE.')
    for line in (ROOT/'SHA256SUMS').read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ',1)
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest:
            raise ValueError('Changed file: '+name)
    with TemporaryDirectory() as scratch:
        temp = Path(scratch)
        count = 0
        for name,(scripts,output) in TASKS.items():
            wd = temp/name
            shutil.copytree(ROOT/name,wd,ignore=shutil.ignore_patterns('__pycache__'))
            expected=[wd/output]+sorted((wd/'results').glob('*'))
            for item in expected:
                item.unlink()
            for script in scripts:
                subprocess.run([sys.executable,'-B',script],cwd=wd,check=True,stdout=subprocess.PIPE)
            for item in expected:
                if item.read_bytes()!=(ROOT/item.relative_to(temp)).read_bytes():
                    raise ValueError('Replay differs: '+str(item.relative_to(temp)))
            count+=len(expected)
            print(name,'OK')
        print(count,'outputs reproduced.')
if __name__=='__main__':
    check()
