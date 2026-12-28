"""Check this experiment and restore missing CSVs. Never replace local changes."""
import argparse
import gzip
from hashlib import sha256
from pathlib import Path

def main():
    root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Verify without expanding')
    args = parser.parse_args()
    count = 0
    lines = (root/'SHA256SUMS').read_text(encoding='utf-8').splitlines()
    for line in lines:
        digest, name = line.split('  ', 1)
        item = root/name
        if not item.resolve().is_relative_to(root):
            raise SystemExit(f'Unexpected path: {name}')
        data = item.read_bytes()
        if sha256(data).hexdigest()!=digest:
            raise SystemExit(f'Changed file: {item}')
        if not name.endswith('.csv.gz'):
            continue
        target = item.with_suffix('')
        expanded = gzip.decompress(data)
        if target.exists():
            if target.read_bytes()!=expanded:
                raise SystemExit(f'Existing file differs, left intact: {target}')
        elif not args.check:
            with target.open('xb') as f:
                f.write(expanded)
            count += 1
    print(f'Checked {len(lines)} files, restored {count} CSVs.')

if __name__=='__main__':
    main()
