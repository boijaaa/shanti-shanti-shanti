//! Neo と Smith。切れ目からはみ出した余りと、触れたものを全部自分にする者。
//!
//!     य य य य यदा यदाय      0 0 0 0 1 1 0
//!     य य य य यदा यदा यदा यदा  0 0 0 0 1 1 1 1
//!     यदा यदा यदा यदा यदा     1 1 1 1 1
//!
//! 理論:
//!   1. 合流は、出どころを消す。
//!   2. 閉じた輪は、自分の出力で学び直しても変わらない。
//!   3. 切れ目をずらすと、材料を足さなくても食い違いが出る。
//!   4. 余りは変えるだけで、向きは決めない。残すのは選抜。
//!
//! この理論が負けるとき:
//!   - ずらしても、規則が変わらない。
//!   - ずらす代わりにでたらめを混ぜても、同じだけ良くなる。
//!
//! 動かした結果(手本4枚、4096人):
//!   ずらさないと、変わった人は0。ずらすと2100人、同じ量のでたらめでは94人が良くなった。
//!   ただし、外から規則を一か所ずつ書き換えると2476人で、ずらすより多い。
//!   ずらして良くなっても、「完全に増えて保つ」人は1620人のまま増えなかった。
//!
//! 動かし方:  rustc -O neo_smith.rs && ./neo_smith
//! 種は固定してあるので、何度動かしても同じ数字が出る。1分ほどかかる。

use std::array;

/// 輪の大きさ。印は中央の一つから始まる。
const RING: usize = 257;
/// 見せてもらう手本の、輪の大きさ。
const SMALL: usize = 13;
/// 自分の出力を集める手数。輪が埋まる前(128手)に止める。
const LISTEN: usize = 32;
/// 選ぶときに、印の数を足し上げる手数。
const JUDGE: usize = 512;

const PUPILS: usize = 4_096;
const GENERATIONS: usize = 20;
/// 一世代に試す案の数。どの方法も同じ。
const TRIES: usize = 8;
const SEED: u64 = 20_261_228;

/// 0 が Neo、1 が Smith。
#[derive(Clone, Copy, Debug, PartialEq)]
enum Who {
    Neo = 0,
    Smith = 1,
}
use Who::*;

/// 連声。a と ā は、どう触れても ā になる。誰が触れたのかは、返り値に残らない。
fn sandhi(_left: Who, _right: Who) -> Who {
    Smith
}

/// くじ(SplitMix64)。
struct Lot(u64);

impl Lot {
    fn draw(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^ (z >> 31)
    }
    fn below(&mut self, n: usize) -> usize {
        (self.draw() % n as u64) as usize // n は小さいので、偏りは無視できる
    }
    fn hit(&mut self, chance: f64) -> bool {
        ((self.draw() >> 11) as f64 / (1u64 << 53) as f64) < chance
    }
}

/// 規則。左・自分・右の8通りに、次の自分を0か1で答える。
#[derive(Clone, Copy, PartialEq)]
struct Rule(u8);

impl Rule {
    fn next<const N: usize>(self, now: &[u8; N]) -> [u8; N] {
        array::from_fn(|i| self.0 >> seen(now, i) & 1)
    }

    /// 印の累積。無から湧く規則は、選ばない。
    fn score(self) -> u32 {
        if self.0 & 1 == 1 {
            return 0;
        }
        let mut ring = seed();
        (0..JUDGE)
            .map(|_| {
                ring = self.next(&ring);
                ring.iter().map(|&v| v as u32).sum::<u32>()
            })
            .sum()
    }

    /// 毎手2個ずつ増えて、輪が埋まったら保つ。
    fn grows(self) -> bool {
        let mut ring = seed();
        self.0 & 1 == 0
            && (1..=256).all(|t| {
                ring = self.next(&ring);
                ring.iter().map(|&v| v as usize).sum::<usize>() == RING.min(1 + 2 * t)
            })
    }
}

fn seed() -> [u8; RING] {
    array::from_fn(|i| (i == RING / 2) as u8)
}

fn seen<const N: usize>(now: &[u8; N], i: usize) -> usize {
    (now[(i + N - 1) % N] << 2 | now[i] << 1 | now[(i + 1) % N]) as usize
}

/// 見たことの帳面。8通りそれぞれに、0と答えた回数と1と答えた回数。
#[derive(Clone, Copy, Default)]
struct Notes([[u32; 2]; 8]);

impl Notes {
    /// 多いほうを採る。見ていない形と同点は0。
    fn learn(&self) -> Rule {
        Rule((0..8).map(|k| ((self.0[k][1] > self.0[k][0]) as u8) << k).sum())
    }

    fn add(mut self, other: &Notes) -> Notes {
        for k in 0..8 {
            for v in 0..2 {
                self.0[k][v] += other.0[k][v];
            }
        }
        self
    }

    /// 手本。印が一つでも見えたら1、を何枚か見せる。
    fn lessons(n: usize, lot: &mut Lot) -> Notes {
        let mut notes = Notes::default();
        for _ in 0..n {
            let marks = 1 + lot.below(5);
            let mut now: [u8; SMALL] = array::from_fn(|i| (i < marks) as u8);
            for i in (1..SMALL).rev() {
                now.swap(i, lot.below(i + 1));
            }
            for i in 0..SMALL {
                let k = seen(&now, i);
                notes.0[k][(k != 0) as usize] += 1;
            }
        }
        notes
    }

    /// 自分の出力を、自分の教材にする。cut は切れ目のずれ。0なら、ずらさない。
    fn own(rule: Rule, cut: usize) -> Notes {
        let mut notes = Notes::default();
        let mut now = seed();
        for _ in 0..LISTEN {
            let next = rule.next(&now);
            for i in 0..RING {
                notes.0[seen(&now, i)][next[(i + cut) % RING] as usize] += 1;
            }
            now = next;
        }
        notes
    }

    /// 同じ出力に、ずらしたときと同じ割合ででたらめを混ぜる。
    fn blur(&self, chance: f64, lot: &mut Lot) -> Notes {
        let mut notes = *self;
        for k in 0..8 {
            for v in 0..2 {
                let wrong = (0..self.0[k][v]).filter(|_| lot.hit(chance)).count() as u32;
                notes.0[k][v] -= wrong;
                notes.0[k][1 - v] += wrong;
            }
        }
        notes
    }

    /// この教材が、規則と食い違う割合。
    fn against(&self, rule: Rule) -> f64 {
        let wrong: u32 = (0..8).map(|k| self.0[k][1 - (rule.0 >> k & 1) as usize]).sum();
        wrong as f64 / (LISTEN * RING) as f64
    }
}

/// 切れ目の置き方。0はずらさない。1〜4は右へ、5〜8は左へ1〜4。
fn cut(j: usize) -> usize {
    if j <= 4 { j } else { RING - (j - 4) }
}

/// 規則は256通りしかないので、先に全部歩いておく。
struct World {
    own: Vec<[Notes; TRIES + 1]>,
    score: Vec<u32>,
    grows: Vec<bool>,
}

impl World {
    fn walk() -> World {
        let rules = || (0..=255).map(Rule);
        World {
            own: rules().map(|r| array::from_fn(|j| Notes::own(r, cut(j)))).collect(),
            score: rules().map(Rule::score).collect(),
            grows: rules().map(Rule::grows).collect(),
        }
    }
    fn score(&self, r: Rule) -> u32 {
        self.score[r.0 as usize]
    }
}

/// 規則を変えるやり方。Shift と Noise は、手本を残したまま、自分の出力を足して学び直す。
#[derive(Clone, Copy, PartialEq)]
enum Way {
    /// 切れ目をずらす。
    Shift,
    /// ずらさず、同じ割合のでたらめを混ぜる。
    Noise,
    /// 規則の8か所のうち一つを、外から直に書き換える。
    Rewrite,
    /// 切れ目をずらすが、選ばない。出てきたものを、そのまま次の自分にする。
    Drift,
}

fn propose(way: Way, rule: Rule, j: usize, lessons: &Notes, w: &World, lot: &mut Lot) -> Rule {
    let own = &w.own[rule.0 as usize];
    match way {
        Way::Shift | Way::Drift => lessons.add(&own[j]).learn(),
        Way::Noise => lessons.add(&own[0].blur(own[j].against(rule), lot)).learn(),
        Way::Rewrite => Rule(rule.0 ^ 1 << lot.below(8)),
    }
}

fn live(way: Way, first: Rule, lessons: &Notes, w: &World, lot: &mut Lot) -> Rule {
    let mut rule = first;
    for _ in 0..GENERATIONS {
        if way == Way::Drift {
            let j = 1 + lot.below(TRIES);
            rule = propose(way, rule, j, lessons, w, lot);
            continue;
        }
        let parent = rule;
        for j in 1..=TRIES {
            let child = propose(way, parent, j, lessons, w, lot);
            if w.score(child) > w.score(rule) {
                rule = child;
            }
        }
    }
    rule
}

fn main() {
    println!("1  合流は、出どころを消す");
    for (a, b) in [(Neo, Neo), (Neo, Smith), (Smith, Neo), (Smith, Smith)] {
        println!("     {:?} + {:?} -> {:?}", a, b, sandhi(a, b));
    }

    let w = World::walk();

    println!("\n3  切れ目を一つずらして、自分の出力だけで学び直す");
    let whole = Rule(254); // 印が一つでも見えたら1
    let slipped = w.own[254][1].learn();
    for (name, rule) in [("ずらす前", whole), ("ずらした後", slipped)] {
        let mut ring = seed();
        let counts: Vec<usize> = (0..5)
            .map(|_| {
                ring = rule.next(&ring);
                ring.iter().map(|&v| v as usize).sum()
            })
            .collect();
        println!("     {}  印の数 1 -> {:?}", name, counts);
    }

    println!("\n2・4  手本を残したまま学び直す({}人、{}世代、一世代に{}案)", PUPILS, GENERATIONS, TRIES);
    println!("     手本  やり方              規則が変わった  良くなった  完全に増えて保つ  印の累積の平均");
    for n in [1, 2, 4, 8, 16] {
        let mut lot = Lot(SEED);
        let class: Vec<(Notes, Rule)> = (0..PUPILS)
            .map(|_| {
                let notes = Notes::lessons(n, &mut lot);
                (notes, notes.learn())
            })
            .collect();
        let report = |name: &str, last: &[Rule]| {
            let pairs = || class.iter().map(|c| c.1).zip(last.iter().copied());
            println!(
                "     {:>4}  {}  {:>10}  {:>10}  {:>10}  {:>14}",
                n,
                name,
                pairs().filter(|(a, b)| a != b).count(),
                pairs().filter(|(a, b)| w.score(*b) > w.score(*a)).count(),
                last.iter().filter(|r| w.grows[r.0 as usize]).count(),
                last.iter().map(|r| w.score(*r) as u64).sum::<u64>() / PUPILS as u64,
            );
        };
        let first: Vec<Rule> = class.iter().map(|c| c.1).collect();
        report("はじめ              ", &first);
        let closed: Vec<Rule> =
            class.iter().map(|(x, r)| x.add(&w.own[r.0 as usize][0]).learn()).collect();
        report("ずらさない          ", &closed);
        for (name, way) in [
            ("ずらす              ", Way::Shift),
            ("同じ量のでたらめ    ", Way::Noise),
            ("ずらす(選ばない)    ", Way::Drift),
            ("外から一か所書き換え", Way::Rewrite),
        ] {
            let mut lot = Lot(SEED + 1);
            let last: Vec<Rule> =
                class.iter().map(|(x, r)| live(way, *r, x, &w, &mut lot)).collect();
            report(name, &last);
        }
    }
}
