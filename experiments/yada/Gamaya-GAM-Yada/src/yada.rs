//! yada.rs — learn from short local examples, switch the examples off, then test.
//! rustc --edition=2021 -O yada.rs -o yada && ./yada
//! No external crates, data, network or feedback during a rollout.

use std::fs::{self, File};
use std::io::{BufWriter, Write};

const N: usize = 257;
const K: usize = 13;
const STEPS: usize = 256;
const RUNS: usize = 4096;
const BASE: u64 = 20261228;
const DOSES: [usize; 6] = [0, 1, 2, 4, 8, 16];
const MODE: [&str; 4] = ["varied", "repeat", "shuffled", "shift"];

type Out = BufWriter<File>;

fn file(name: &str, header: &str) -> Out {
    let mut f =
        BufWriter::new(File::create(format!("results/{name}.csv")).unwrap());
    writeln!(f, "{header}").unwrap();
    f
}

struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }

    fn uniform(&mut self, n: usize) -> usize {
        let n = n as u64;
        let cut = n.wrapping_neg() % n;
        loop {
            let a = self.next();
            if a >= cut {
                return (a % n) as usize;
            }
        }
    }

    fn shuffle<T>(&mut self, x: &mut [T]) {
        for i in (1..x.len()).rev() { x.swap(i, self.uniform(i + 1)) }
    }
}

fn window<const S: usize>(old: &[u8; S], j: usize) -> u8 {
    (old[(j + S - 1) % S] << 2) | (old[j] << 1) | old[(j + 1) % S]
}

fn mark(rule: u8, context: u8) -> u8 { (rule >> context) & 1 }

type History = [u16; STEPS + 1];

struct Trajectory {
    count: History,
    zero: bool,
    peak: u16,
    death: usize,
    perfect: bool,
    rises: usize,
}

fn simulate(rule: u8, seed: u8) -> History {
    let mut old = [0; N];
    old[N / 2] = seed;
    let mut next = [0; N];
    let mut counts = [0; STEPS + 1];
    counts[0] = seed as u16;
    for slot in &mut counts[1..] {
        for (i, v) in next.iter_mut().enumerate() {
            *v = mark(rule, window(&old, i));
        }
        *slot = next.iter().map(|v| *v as u16).sum();
        std::mem::swap(&mut old, &mut next);
    }
    counts
}

fn trajectory_table() -> Vec<Trajectory> {
    let mut f = file("rules", "rule,seed,t,count");
    (0..=255u8).map(|rule| {
        let blank = simulate(rule, 0);
        let count = simulate(rule, 1);
        for (s, a) in [(0, &blank), (1, &count)] {
            for (t, v) in a.iter().enumerate() {
                writeln!(f, "{rule},{s},{t},{v}").unwrap();
            }
        }
        let zero = blank.iter().all(|&x| x == 0);
        let peak = *count.iter().max().unwrap();
        let death = count.iter().position(|&x| x == 0).unwrap_or(0);
        let perfect =
            zero &&
                count.iter().enumerate().all(|(t, &x)|
                        x as usize == N.min(1 + 2 * t));
        let rises =
            count[..=128].windows(2).filter(|p| p[1] > p[0]).count();
        Trajectory { count, zero, peak, death, perfect, rises }
    }).collect()
}

#[derive(Clone, Copy, Default)]
struct Demo {
    x: u8,
    y: u8,
    old: [u8; K],
    new: [u8; K],
}

fn pack(vals: &[u8]) -> u16 {
    vals.iter().enumerate().map(|(i, &v)| (v as u16) << i).sum()
}

fn examples(r: &mut Rng, words: &[u8; 256]) -> [Demo; 16] {
    std::array::from_fn(|j| {
        let n = 1 + r.uniform(5);
        let mut old = [0u8; K];
        old[..n].fill(1);
        r.shuffle(&mut old);
        let new =
            std::array::from_fn(|i| (window(&old, i) != 0) as u8);
        Demo { x: words[j], y: words[j], old, new }
    })
}

fn variant(data: &[Demo; 16], k: usize, m: usize, r: &mut Rng) -> Vec<Demo> {
    let mut v = data[..k].to_vec();
    for (i, d) in v.iter_mut().enumerate() {
        match m {
            0 => {}
            1 => { d.x = data[0].x; d.y = d.x; }
            2 => {
                r.shuffle(&mut d.new);
                d.y = if k == 1 { !d.x } else { data[(i + 1) % k].y };
            }
            3 => { d.new = std::array::from_fn(|p| d.old[(p + K - 1) % K]); }
            _ => unreachable!(),
        }
    }
    v
}

// A hypothesis is a local suffix rule and 8 one-bit maps.
// Features 0 and 1 are constants. The remaining features are literals.
#[derive(Clone)]
struct Machine {
    rule: u8,
    word: [u8; 8],
}

fn feature(f: u8, x: u8) -> u8 {
    if f < 2 { f } else { ((x >> ((f - 2) / 2)) & 1) ^ (f & 1) }
}

impl Machine {
    fn predict(&self, x: u8) -> u8 {
        self.word.iter().enumerate().map(|(j, &f)| feature(f, x) << j).sum()
    }
}

fn fit(v: &[Demo], orders: &[[u8; 16]; 8]) -> Machine {
    let mut votes = [0i32; 8];
    for d in v {
        for i in 0..K {
            votes[window(&d.old, i) as usize] += 2 * (d.new[i] as i32) - 1;
        }
    }
    let rule =
        votes.iter().enumerate().map(|(i, &s)| ((s > 0) as u8) << i).sum();
    let word = std::array::from_fn(|j| {
        [0u8, 1].into_iter()
            .chain(orders[j].iter().copied())
            .min_by_key(|&f| v.iter().filter(|d| feature(f, d.x) != ((d.y >> j) & 1)).count())
            .unwrap()
    });
    Machine { rule, word }
}

fn main() {
    fs::create_dir_all("results").unwrap();
    let paths = trajectory_table();
    if std::env::args().any(|s| s == "rules") { return; }
    execute(&paths);
    extra();
}

// The learner sees training pairs only. The target is used again solely for scoring.
fn execute(paths: &[Trajectory]) {
    let mut demos = file("training", "run,example,word,old_mask,new_mask");
    let mut trials =
        file("runs",
            "condition,dose,mode,run,seed_word,rule,features,blank_quiet,first_zero,peak,rises128,marked32,marked128,marked256,exact32,exact128,exact256,perfect_marks,perfect_origin,contexts_ok,words_ok,transfer_inputs,joint,word_after_256");
    let mut sum =
        file("summary",
            "condition,dose,mode,n,mean_marks32,mean_exact32,mean_marks128,mean_marks256,mean_exact256,net_above_one32,strict_marks,strict_origin,all257_at_256,any_at_256,blank_ever_active,ever_zero,mean_first_zero_if_any,contexts_all,words_all,word_ok_of_240,transfer_inputs_ok_of_240,transfer_all,joint,context_correct_of_8");
    let mut traces =
        file("curves",
            "condition,dose,mode,t,mean_marks,mean_exact,active_runs,at_capacity");
    let mut freq = file("frequencies", "condition,dose,mode,rule,count");
    let mut counter =
        file("paired",
            "condition,dose,mode,both,amplify_only,transfer_only,neither");
    const GROUPS: usize = 24;
    let mut stats = [[0u64; 20]; GROUPS];
    let mut curves = vec![[[0u64; 4]; STEPS + 1]; GROUPS];
    let mut rules = [[0u32; 256]; GROUPS];
    let mut groups = [[0usize; 4]; GROUPS];
    for run in 0..RUNS {
        let mut r = Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95)));
        let mut words: [u8; 256] = std::array::from_fn(|i| i as u8);
        r.shuffle(&mut words);
        let data = examples(&mut r, &words);
        let orders = std::array::from_fn(|_| {
            let mut a = std::array::from_fn(|j| j as u8 + 2);
            r.shuffle(&mut a);
            a
        });
        for (j, d) in data.iter().enumerate() {
            writeln!(demos, "{run},{},{},{},{}", j + 1, d.x, pack(&d.old), pack(&d.new)).unwrap();
        }
        for (ix, &k) in DOSES.iter().enumerate() {
            let label = (b'A' + ix as u8) as char;
            for (m, mode) in MODE.iter().enumerate() {
                let g = 4 * ix + m;
                let v = variant(&data, k, m, &mut r);
                let a = fit(&v, &orders);
                let p = &paths[a.rule as usize];
                rules[g][a.rule as usize] += 1;
                // All sites initially have the same payload; the shared bit map keeps
                // them identical. The tag dynamics and payload dynamics factorize.
                let start = words[0];
                let mut x = start;
                let mut correct = [0u16; STEPS + 1];
                let mut retain = true;
                for t in 0..=STEPS {
                    if t != 0 { x = a.predict(x) }
                    let count = p.count[t];
                    correct[t] = if x == start { count } else { 0 };
                    retain &= x == start;
                    let c = &mut curves[g][t];
                    c[0] += count as u64;
                    c[1] += correct[t] as u64;
                    c[2] += (count > 0) as u64;
                    c[3] += (count as usize == N) as u64;
                }
                // Frozen copy. All 240 held-out symbols are absent from every training prefix.
                let words_ok =
                    words[16..].iter().filter(|&&z| a.predict(z) == z).count();
                let contexts =
                    (0..8).filter(|&b|
                                mark(a.rule, b) == (b != 0) as u8).count();
                let transferred = if contexts == 8 { words_ok } else { 0 };
                let strict = p.perfect && retain;
                let joint = strict && transferred == 240;
                if k > 0 && m != 2 { assert!(retain); }
                let values = [
                    p.count[32] as usize, correct[32] as usize,
                    p.count[128] as usize, p.count[256] as usize,
                    correct[256] as usize, (p.count[32] > 1 && p.zero) as usize,
                    p.perfect as usize, strict as usize,
                    (p.count[256] as usize == N) as usize,
                    (p.count[256] > 0) as usize, (!p.zero) as usize,
                    (p.death != 0) as usize, p.death, (contexts == 8) as usize,
                    (words_ok == 240) as usize, words_ok, transferred,
                    (transferred == 240) as usize, joint as usize, contexts,
                ];
                for (slot, value) in stats[g].iter_mut().zip(values) {
                    *slot += value as u64;
                }
                let idx =
                    (if strict { 0 } else { 2 }) +
                        (if transferred == 240 { 0 } else { 1 });
                groups[g][idx] += 1;
                let mut f = 0u64;
                for &a in &a.word { f = (f << 8) | (a as u64); }
                writeln!(trials, "{label},{k},{mode},{run},{start},{},{f:016x},{},{},{},{},{},{},{},{},{},{},{},{},{contexts},{words_ok},{transferred},{},{x}",
                        a.rule, p.zero as usize, p.death, p.peak, p.rises, p.count[32], p.count[128], p.count[256],
                        correct[32], correct[128], correct[256], p.perfect as usize, strict as usize, joint as usize).unwrap();
            }
        }
    }
    let n = RUNS as f64;
    for (ix, k) in DOSES.into_iter().enumerate() {
        let label = (b'A' + ix as u8) as char;
        for (m, mode) in MODE.iter().enumerate() {
            let g = 4 * ix + m;
            let s = stats[g];
            let mut vals = Vec::new();
            for i in 0..20 {
                let denom =
                    match i {
                        12 => s[11] as f64,
                        15 | 16 => 240.0 * n,
                        19 => 8.0 * n,
                        _ => n,
                    };
                vals.push(if denom > 0.0 {
                        format!("{:.10}", s[i] as f64 / denom)
                    } else { String::new() });
            }
            let [a, b, c, d] = groups[g];
            assert_eq!(a + b + c + d, RUNS);
            writeln!(sum, "{label},{k},{mode},{RUNS},{}", vals.join(",")).unwrap();
            writeln!(counter, "{label},{k},{mode},{a},{b},{c},{d}").unwrap();
            for (t, v) in curves[g].iter().enumerate() {
                writeln!(traces, "{label},{k},{mode},{t},{:.9},{:.9},{},{}",
                         v[0] as f64 / n, v[1] as f64 / n, v[2], v[3]).unwrap();
            }
            for (rule, v) in rules[g].iter().enumerate() {
                if *v > 0 {
                    writeln!(freq, "{label},{k},{mode},{rule},{v}").unwrap()
                }
            }
            if m == 0 {
                println!("{label} {k}: full amplitude {}/{RUNS}, mean_32 {:.3}, transfer {:.4}%, all {}, both {a}",
                         a + b, s[0] as f64 / n, s[16] as f64 * 100. / (240. * n), a + c);
            }
        }
    }
}

// Exploratory checks added after the A-F comparison. They do not change the
// sampler, fits or ordering of the original comparisons.
fn pattern(v: &[Demo], x: u8) -> bool {
    v.iter().any(|d| (0..K).any(|i| window(&d.old, i) == x))
}

fn handoff(a: &Machine, last: Option<&Demo>)
    -> (u32, u32, usize, usize, usize) {
    // Keep the actual 13 positions from the last demonstration. No reseeding.
    let mut cells = last.map_or([0; K], |d| d.new);
    let before = pack(&cells).count_ones();
    let mut point = last.map_or(0, |d| d.y);
    let mut first_full = 0;
    let mut first_zero = 0;
    let mut minimum = K;
    for t in 1..=STEPS {
        cells = std::array::from_fn(|i| mark(a.rule, window(&cells, i)));
        point = a.predict(point);
        if let Some(d) = last { assert_eq!(point, d.y); }
        let lit = pack(&cells).count_ones() as usize;
        if lit == K && first_full == 0 { first_full = t }
        if lit == 0 && first_zero == 0 { first_zero = t }
        if t >= 128 { minimum = minimum.min(lit); }
    }
    (before, pack(&cells).count_ones(), first_full, first_zero, minimum)
}

fn mixed_test(a: &Machine, unseen: &[u8]) -> bool {
    // Exact unassisted rollout with a fresh state: two seeds separated by one
    // unmarked site. All 240 held-out payloads occur together on the ring.
    let mut cells = [0u8; N];
    cells[N / 2 - 1] = 1;
    cells[N / 2 + 1] = 1;
    let mut words: [u8; N] =
        std::array::from_fn(|i| unseen[i % unseen.len()]);
    let start = words;
    for t in 1..=STEPS {
        let mut next = [0u8; N];
        for i in 0..N {
            next[i] = mark(a.rule, window(&cells, i));
            words[i] = a.predict(words[i]);
        }
        cells = next;
        // The scorer checks the entire frame. No mismatch is fed back.
        if words != start
            || (0..N).any(|i| cells[i] != (i.abs_diff(N / 2) <= t + 1) as u8)
        {
            return false;
        }
    }
    true
}

fn designed() -> Vec<Demo> {
    // 8 distinct, nonconstant input columns, also distinct up to negation.
    let keys = [0x00, 0x55, 0x66, 0x78, 0x80];
    let old = [0, 0, 0, 1, 0, 1, 1, 1, 0, 0, 0, 0, 0];
    let new = std::array::from_fn(|i| (window(&old, i) != 0) as u8);
    keys.iter().map(|&x| Demo { x, y: x, old, new }).collect()
}

// Exploratory paired exposure *before* cutoff. Both examples use the first
// symbol, start with five marks and end with eleven. Neither contains 101.
// The sets of observed neighbourhoods differ only by 111.
fn matched(data: &[Demo; 16], orders: &[[u8; 16]; 8], run: usize,
    f: &mut Out) {
    let before = fit(data, orders);
    let mut batch = data.to_vec();
    for (arm, sites) in
        [("control", [0, 1, 4, 5, 8]), ("with111", [0, 1, 2, 7, 10])] {
        let x = data[0].x;
        let old = std::array::from_fn(|i| u8::from(sites.contains(&i)));
        let new = std::array::from_fn(|i| u8::from(window(&old, i) != 0));
        assert_eq!(pack(&old).count_ones(), 5);
        assert_eq!(pack(&new).count_ones(), 11);
        batch.push(Demo { x, y: x, old, new });
        let after = fit(&batch, orders);
        assert_eq!(before.word, after.word);
        assert_eq!(after.rule, before.rule | if arm == "control" { 94 } else { 222 });
        let grew = matches!(after.rule, 222 | 254) && after.predict(x) == x;
        let transfer =
            after.rule == 254 && (0..=255u8).all(|y| after.predict(y) == y);
        writeln!(f, "{run},{arm},{},{},{},{},{},{}", pack(&old), pack(&new),
                before.rule, after.rule, grew as u8, transfer as u8).unwrap();
        batch.pop();
    }
}

fn extra() {
    let mut intervention =
        file("matched",
            "run,arm,old_mask,new_mask,rule_before,rule_after,strict_origin,transfer_all");
    let mut details =
        file("handoff_runs",
            "condition,run,initial,end,first_full,first_zero,min_late,mixed_pass,seen_111,seen_101,rule");
    let mut summary =
        file("handoff",
            "condition,dose,runs,mean_initial,mean_final,already_full,eligible,final_larger,full_late_from_partial,final_smaller,ever_extinct,mixed_pass,repeat_identical_strict,repeat_identical_transfer,missing_111");
    let mut counts = [[0u64; 12]; 6];
    let chosen = designed();
    assert!((0..8).all(|j| pattern(&chosen, j)));
    let reserve: Vec<u8> =
        (0..=255).filter(|&x| !chosen.iter().any(|d| d.x == x)).collect();
    for run in 0..RUNS {
        let mut r = Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95)));
        let mut words: [u8; 256] = std::array::from_fn(|i| i as u8);
        r.shuffle(&mut words);
        let data = examples(&mut r, &words);
        let orders = std::array::from_fn(|_| {
            let mut a = std::array::from_fn(|j| j as u8 + 2);
            r.shuffle(&mut a);
            a
        });
        matched(&data, &orders, run, &mut intervention);
        let better = fit(&chosen, &orders);
        assert_eq!(better.rule, 254);
        assert!((0..=255u8).all(|y| better.predict(y) == y));
        if run == 0 { assert!(mixed_test(&better, &reserve)); }
        for (ix, &k) in DOSES.iter().enumerate() {
            let label = (b'A' + ix as u8) as char;
            let a = fit(&data[..k], &orders);
            let (before, end, full, zero, minimum) =
                handoff(&a, data[..k].last());
            let seen111 = pattern(&data[..k], 7);
            let seen101 = pattern(&data[..k], 5);
            let mixed = mixed_test(&a, &words[16..]);
            assert_eq!(mixed, a.rule == 254 && words[16..].iter().all(|&z| a.predict(z) == z));
            let repeat = fit(&vec![data[0]; k], &orders);
            let one = fit(&data[..k.min(1)], &orders);
            assert_eq!(repeat.rule, one.rule);
            assert_eq!(repeat.word, one.word);
            let rep_ok =
                matches!(repeat.rule, 222 | 254) &&
                    repeat.predict(words[0]) == words[0];
            let rep_new =
                repeat.rule == 254 &&
                    words[16..].iter().all(|&z| repeat.predict(z) == z);
            let arr = [
                before as u64, end as u64, (before == K as u32) as u64,
                (before < K as u32 && before > 0) as u64,
                (end > before) as u64,
                (minimum == K && before < K as u32 && before > 0) as u64,
                (end < before) as u64, (zero != 0) as u64, mixed as u64,
                rep_ok as u64, rep_new as u64, (!seen111) as u64,
            ];
            for (q, v) in counts[ix].iter_mut().zip(arr) { *q += v; }
            writeln!(details, "{label},{run},{before},{end},{full},{zero},{minimum},{},{},{},{}",
                     mixed as u8, seen111 as u8, seen101 as u8, a.rule).unwrap();
        }
    }
    for (i, &k) in DOSES.iter().enumerate() {
        let s = &counts[i];
        let rest =
            s[2..].iter().map(u64::to_string).collect::<Vec<_>>().join(",");
        writeln!(summary, "{},{k},{RUNS},{:.9},{:.9},{rest}",
                 (b'A' + i as u8) as char, s[0] as f64 / RUNS as f64, s[1] as f64 / RUNS as f64).unwrap();
    }
    let mut record = file("designed", "example,word,old_mask,new_mask");
    for (i, d) in chosen.iter().enumerate() {
        writeln!(record, "{},{},{},{}", i + 1, d.x, pack(&d.old), pack(&d.new)).unwrap();
    }
    println!("Designed examples: 5. Tested {RUNS} tie orders; 251/251 unseen payloads and 8/8 contexts each.");
}

// Bridge to the original training and local prediction operations.
pub(super) struct Decoder {
    engine: Machine,
    unseen: Vec<u8>,
}
impl Decoder {
    pub(super) fn rule(&self) -> u8 { self.engine.rule }
    pub(super) fn word(&self, index: usize) -> u8 { self.unseen[index] }
    pub(super) fn predict(&self, value:u8) -> u8 { self.engine.predict(value) }
    pub(super) fn select(&self, high:bool, left:u8, center:u8, right:u8)->u8 {
        let pattern = (center<<1) | if high {left<<2} else {right};
        mark(self.engine.rule, pattern)
    }
}
pub(super) fn training(run:usize)->[Decoder;6] {
    let mut rng=Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95)));
    let mut words:[u8;256]=std::array::from_fn(|i|i as u8);
    rng.shuffle(&mut words);
    let data=examples(&mut rng,&words);
    let orders=std::array::from_fn(|_| {
        let mut a=std::array::from_fn(|j| j as u8+2);
        rng.shuffle(&mut a);
        a
    });
    DOSES.map(|k| Decoder { engine:fit(&data[..k],&orders),unseen:words[16..].to_vec() })
}
