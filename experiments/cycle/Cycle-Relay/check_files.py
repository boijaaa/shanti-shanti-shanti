"""Check distributed files and any local expansions, without writing CSVs."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    script = Path(__file__).resolve().with_name("restore.py")
    subprocess.run([sys.executable, "-B", str(script), "--check"], check=True)
