"""Check the distributed files, then restore missing CSVs beside the .gz files."""
import argparse
import gzip
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    available = sorted(f.parent.name for f in ROOT.glob('*/SHA256SUMS'))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", choices=available, help="Default: all six experiments")
    parser.add_argument("--check", action="store_true", help="Verify only. Do not expand CSVs.")
    args = parser.parse_args()
    for folder in [args.folder] if args.folder else available:
        d = ROOT / folder
        restored = 0
        lines = (d / 'SHA256SUMS').read_text(encoding='utf-8').splitlines()
        for line in lines:
            digest, name = line.split('  ', 1)
            item = d / name
            if not item.resolve().is_relative_to(d.resolve()):
                raise SystemExit(f"Unexpected path: {name}")
            data = item.read_bytes()
            if sha256(data).hexdigest() != digest:
                raise SystemExit(f"Changed file: {item}")
            if not name.endswith('.csv.gz'):
                continue
            expanded = gzip.decompress(data)
            target = item.with_suffix('')
            if target.exists():
                if target.read_bytes() != expanded:
                    raise SystemExit(f"Existing CSV differs, left intact: {target}")
            elif not args.check:
                with target.open('xb') as f:
                    f.write(expanded)
                restored += 1
        print(f"{folder}: checked {len(lines)} files, restored {restored} CSVs.")


if __name__ == '__main__':
    main()
