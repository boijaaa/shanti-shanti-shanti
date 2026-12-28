"""Check the distributed files, then restore missing CSVs beside the .gz files."""
import argparse
import gzip
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    available = sorted(f.parent.name for f in ROOT.glob('*/SHA256SUMS'))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", choices=available, help="Default: all folders with manifests")
    parser.add_argument("--check", action="store_true", help="Verify only. Do not expand CSVs.")
    args = parser.parse_args()
    for folder in [args.folder] if args.folder else available:
        d = ROOT / folder
        restored = 0
        chunks = {}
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
            if folder == 'Yada-Relay' and item.name.startswith('models-'):
                chunks[item.name] = expanded
                continue
            target = item.with_suffix('')
            if target.exists():
                if target.read_bytes() != expanded:
                    raise SystemExit(f"Existing CSV differs, left intact: {target}")
            elif not args.check:
                with target.open('xb') as f:
                    f.write(expanded)
                restored += 1
        if folder == 'Yada-Relay':
            expected = [f"models-{j:04}-{j+511:04}.csv.gz" for j in range(0, 4096, 512)]
            if sorted(chunks) != expected:
                raise SystemExit("Incomplete model table")
            output = bytearray()
            header = chunks[expected[0]].split(b'\n', 1)[0] + b'\n'
            output.extend(header)
            for name in expected:
                if not chunks[name].startswith(header):
                    raise SystemExit(f"Unexpected header in {name}")
                output.extend(chunks.pop(name)[len(header):])
            if sha256(output).hexdigest() != '2804245bc5a28fb16d3a9d83d7d2ca2264f38d2181ec1072508ccd5fc779fc57':
                raise SystemExit("Reconstructed model table failed verification")
            target = d / 'results' / 'models.csv'
            if target.exists():
                if target.read_bytes() != output:
                    raise SystemExit(f"Existing CSV differs, left intact: {target}")
            elif not args.check:
                with target.open('xb') as f:
                    f.write(output)
                restored += 1
        print(f"{folder}: checked {len(lines)} files, restored {restored} CSVs.")


if __name__ == '__main__':
    main()
