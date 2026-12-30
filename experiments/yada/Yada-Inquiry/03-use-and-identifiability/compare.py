"""Compare the two archived studies. No model calls or additional participants."""
from pathlib import Path
from collections import defaultdict
import csv
import json

HERE = Path(__file__).resolve().parent
FIRST = HERE.parent / "01-blind-256"
SECOND = HERE.parent / "02-self-selected-256"

def rows(file):
    with file.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def check(values, rule_column, bits_column):
    groups = defaultdict(set)
    assert sorted(int(row[rule_column]) for row in values) == list(range(256))
    for row in values:
        r = int(row[rule_column])
        groups[row[bits_column]].add(tuple((r >> k) & 1 for k in (0, 1, 2, 4)))
    return len(groups), all(len(v) == 1 for v in groups.values())

def main():
    items = []
    for folder, result, scheme, bits in [
        (FIRST, "all_readings.csv", "ABCD", "ordered_reading"),
        (SECOND, "direct.csv", "ABCDE", "readout"),
    ]:
        by_id = defaultdict(list)
        for row in rows(folder / "results" / result):
            by_id[row["id"]].append(row)
        labels = {r["id"]: r for r in rows(SECOND / "results" / "design.csv")}
        for i, (tag, records) in enumerate(sorted(by_id.items())):
            group = "ABCDE"[i // 3]
            if group not in scheme:
                continue  # The first study's E uses a different right-hand position.
            direct, single = check(records, "rule", bits)
            file = folder/"records"/(tag+".json") if folder == FIRST else folder/"cases"/tag/"2.json"
            z = json.loads(file.read_text(encoding="utf-8"))
            one = group == ("D" if folder == FIRST else "E")
            assert direct == (16 if one else 256) and single
            items.append(dict(study=folder.name,group=group,id=tag,
                              input_context=("one light" if one else "full support" if folder == FIRST else "unspecified"),
                              declared_goal=("assigned" if folder == FIRST else labels[tag]["label"]),
                              flips=len(z["flip"]),read=z["length"],records=direct,
                              max_candidates=256//direct,all_rules=int(direct==256),
                              single_light_sufficient=int(single)))
    assert len(items)==27
    with (HERE/"comparison.csv").open("w", encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(items[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(items)
    a,b = [SECOND/"cases"/k for k in ("w01","w13")]
    assert (a/"3.txt").read_bytes()==(b/"3.txt").read_bytes()
    records=rows(SECOND/"results"/"chosen.csv")
    for tag,letter,expected in [('w01','b',256),('w13','d',128)]:
        subset=[r for r in records if r['id']==tag and r['scene']=='II']
        assert check(subset,'rule','readout')==(expected,True)
        assert json.loads((SECOND/"cases"/tag/"3.json").read_text(encoding="utf-8"))['II']==letter
        lookup={int(row['rule']):row['readout'] for row in subset}
        assert lookup[0]=='00000000'
        assert lookup[232]==('10010010' if letter=='b' else '00000000')
    print('Verified 27 direct designs and the matched card example.')

if __name__ == '__main__':
    main()
