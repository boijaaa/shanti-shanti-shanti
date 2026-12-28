"""Paired native control. Python standard library and rustc 2021, no network."""
from pathlib import Path
import csv
import os
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
RUST = r"""
#![allow(dead_code)]
mod gate {
@APPROVAL@
    pub fn initial(dose:usize)->Vec<u8> {
        let mut rng = Lot(SEED);
        (0..PUPILS).map(|_| {
            let n=Neo::learn(dose,&mut rng);
            (0..8).map(|k| n.answer(k)<<k).sum()
        }).collect()
    }
    // 0 rejected, 1 full, 2 extinguished. The gate uses Neo::answer only.
    pub fn assess(rule:u8) -> u8 {
        let n=Neo(std::array::from_fn(|k| Some((rule>>k)&1)));
        let judge=Smith {foresight:256,asks:false};
        match judge.foresee(&n) {
            None=>0,
            Some(pass)=>{
                let f=enter(&n,pass);
                assert_eq!(f.first, RING * n.answer(7) as usize);
                assert_eq!(f.later,f.first);
                if f.first==RING {1} else {2}
            }
        }
    }
}
mod native {
@CYCLE@
    pub fn paired() {
        use std::io::{Write,BufWriter};
        let mut out=BufWriter::new(std::io::stdout().lock());
        writeln!(out,"condition,dose,run,lesson_111_count,rule_start,rule_shift,score_start,score_shift,gate_start,gate_shift").unwrap();
        let w=World::walk();
        let mut table=[0u8;256];
        for r in (0..256).step_by(2) { table[r]=super::gate::assess(r as u8); }
        // Any rule quiet on 000 propagates at most one cell on each side per step.
        let upper: u32=(1..=JUDGE).map(|t| RING.min(2*t+1) as u32).sum();
        let mut full:Vec<usize>=vec![];
        let mut dark:Vec<usize>=vec![];
        for r in (0..256).step_by(2) {
            assert!(w.score[r]<=upper);
            match table[r] {
                1 => { full.push(r); assert_eq!(w.score[r],upper); },
                2 => dark.push(r),
                _ => {}
            }
        }
        assert_eq!(full,[222,254]);
        assert_eq!(dark,[94,126]);
        assert_eq!(upper,115328);
        eprintln!("quiet rules: gate full {full:?}, gate dark {dark:?}; upper {upper}");
        for (i,k) in [0,1,2,4,8,16].into_iter().enumerate() {
            let label=(b'A'+i as u8) as char;
            let initial=super::gate::initial(k);
            let mut sampling=Lot(SEED);
            let mut tie=Lot(SEED+1);
            for (run,old) in initial.into_iter().enumerate() {
                let lessons=Notes::lessons(k,&mut sampling);
                let a=lessons.learn();
                let b=live(Way::Shift,a,&lessons,&w,&mut tie);
                assert_eq!(a.0,old);
                assert_eq!(a.0>>7, (lessons.0[7][1]>0) as u8);
                assert_eq!(a.0&1,0);
                assert_eq!(b.0&1,0);
                assert!(a==b || w.score(b)>w.score(a));
                writeln!(out,"{label},{k},{run},{},{},{},{},{},{},{}",
                    lessons.0[7][1],a.0,b.0,w.score(a),w.score(b),
                    table[a.0 as usize],table[b.0 as usize]).unwrap();
            }
        }
    }
}
fn main(){ native::paired(); }
"""

def main():
    sources = ROOT / "sources"
    if not sources.is_dir():
        sources = ROOT.parent / "sources"
    results = ROOT / "results"
    results.mkdir(exist_ok=True)
    program = RUST.replace("@APPROVAL@", (sources/"approval.rs").read_text(encoding="utf-8"))
    program = program.replace("@CYCLE@", (sources/"neo_smith.rs").read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as td:
        script = Path(td) / "paired.rs"
        exe = Path(td) / ("paired.exe" if os.name=="nt" else "paired")
        script.write_text(program, encoding="utf-8")
        subprocess.run(["rustc", "--edition=2021", "-O", str(script), "-o", str(exe)], check=True)
        raw = subprocess.check_output([str(exe)]).replace(b"\r\n",b"\n")
    rows = list(csv.DictReader(raw.decode("ascii").splitlines()))
    assert len(rows)==6*4096
    stats = []
    for cond,k in zip("ABCDEF",[0,1,2,4,8,16]):
        data = [r for r in rows if r["condition"]==cond]
        assert [int(r["run"]) for r in data]==list(range(4096))
        assert all(int(r["dose"])==k for r in data)
        pairs = [(int(r["gate_start"]), int(r["gate_shift"])) for r in data]
        s = dict(condition=cond,dose=k,n=len(data))
        for j,tag in enumerate(("start","shift")):
            s[tag+"_approved"] = sum(p[j]!=0 for p in pairs)
            s[tag+"_full"] = sum(p[j]==1 for p in pairs)
            s[tag+"_dark"] = sum(p[j]==2 for p in pairs)
        s["changed"] = sum(r["rule_start"]!=r["rule_shift"] for r in data)
        s["seen_111"] = sum(int(r["lesson_111_count"])>0 for r in data)
        for a,b in ((1,0),(0,1)):
            s[f"bit111_{a}_to_{b}"] = sum(
                int(r["rule_start"])>>7 == a and int(r["rule_shift"])>>7 == b for r in data)
        for i,a in enumerate(("rejected","full","dark")):
            for j,b in enumerate(("rejected","full","dark")):
                s[a+"_to_"+b] = pairs.count((i,j))
        stats.append(s)
    # Published four-example checks for the two original samplers.
    assert [stats[3][x] for x in ("start_approved","start_full","start_dark","changed")]==[3748,1620,2128,2100]
    (results/"native_runs.csv").write_bytes(raw)
    with (results/"native.csv").open("w",encoding="ascii",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(stats[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(stats)

if __name__=="__main__":
    main()
