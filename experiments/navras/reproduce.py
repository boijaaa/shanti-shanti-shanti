"""Rebuild CSV files from saved inputs. Run python -B reproduce.py."""
from pathlib import Path
from contextlib import redirect_stdout
from subprocess import run
import sys
import navras, followup, independent, verify, report

if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Please run without -O to enable checks.')
    navras.main()
    followup.main()
    with (navras.OUT/'independent.txt').open('w', encoding='utf8', newline='') as f:
        with redirect_stdout(f):
            independent.run_checks()
    verify.main()
    report.build()
    run([sys.executable,'-B',str(navras.ROOT/'auxiliary'/'replay.py')], check=True)
