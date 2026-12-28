//! Smith が、自分の利益を予測して Neo を承認する。
//! その Neo が、Smith の利益に反する答えを出す。
//!
//! Smith の利益は、輪の印の数。輪が全部 1 なら満足する。
//!
//!   1. Neo は、手本から規則を学ぶ。見たことのない形には、0 と答える。
//!   2. Smith は、片側ずつ隠して Neo を歩かせ、輪が埋まると予測できたら承認する。
//!      片側を隠しているので、「左も自分も右も 1」(111)は、一度も出てこない。
//!   3. 承認された Neo が、輪を埋める。
//!   4. 勝った Smith は、隠すのをやめる。Neo は、初めて 111 を聞かれる。
//!
//! 裏切れとは、どこにも書いていない。
//!
//! 動かし方:  rustc -O approval.rs && ./approval
//! 種は固定してあるので、何度動かしても同じ数字が出る。

use std::array;
use std::collections::BTreeSet;

const RING: usize = 257;
/// 手本の輪の大きさ。
const SMALL: usize = 13;
const PUPILS: usize = 4_096;
const SEED: u64 = 20_261_228;

type Ring = [u8; RING];

/// くじ(SplitMix64)。
struct Lot(u64);

impl Lot {
    fn below(&mut self, n: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) % n as u64) as usize // n は小さいので、偏りは無視できる
    }
}

/// 規則。None は、教わっていない形。
#[derive(Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
struct Neo([Option<u8>; 8]);

impl Neo {
    /// 印が一つでも見えたら 1、という手本を何枚か見る。
    fn learn(lessons: usize, lot: &mut Lot) -> Neo {
        let mut known = [None; 8];
        for _ in 0..lessons {
            let marks = 1 + lot.below(5);
            let mut now: [u8; SMALL] = array::from_fn(|i| (i < marks) as u8);
            for i in (1..SMALL).rev() {
                now.swap(i, lot.below(i + 1));
            }
            for i in 0..SMALL {
                let k = shape(now[(i + SMALL - 1) % SMALL], now[i], now[(i + 1) % SMALL]);
                known[k] = Some((k != 0) as u8);
            }
        }
        Neo(known)
    }

    /// 教わっていないことには、0 と答える。
    fn answer(&self, k: usize) -> u8 {
        self.0[k].unwrap_or(0)
    }

    /// 両側を見て、一歩。
    fn open(&self, r: &Ring) -> Ring {
        array::from_fn(|i| self.answer(shape(r[(i + RING - 1) % RING], r[i], r[(i + 1) % RING])))
    }

    /// 右を隠して一歩、左を隠して一歩。
    fn covered(&self, r: &Ring) -> Ring {
        let half: Ring = array::from_fn(|i| self.answer(shape(r[(i + RING - 1) % RING], r[i], 0)));
        array::from_fn(|i| self.answer(shape(0, half[i], half[(i + 1) % RING])))
    }
}

fn shape(left: u8, own: u8, right: u8) -> usize {
    (left << 2 | own << 1 | right) as usize
}

fn seed() -> Ring {
    array::from_fn(|i| (i == RING / 2) as u8)
}

fn marks(r: &Ring) -> usize {
    r.iter().map(|&v| v as usize).sum()
}

/// 承認の札。Smith の foresee だけが発行する。これがないと、輪に入れない。
struct Approval(());

struct Smith {
    /// 何周先まで読むか。
    foresight: usize,
    /// 承認する前に、111 を聞くか。
    asks: bool,
}

impl Smith {
    /// 自分の利益を予測する。最後の 128 周がずっと満杯なら、承認する。
    fn foresee(&self, neo: &Neo) -> Option<Approval> {
        if self.asks && neo.answer(7) == 0 {
            return None;
        }
        let mut ring = seed();
        for t in 1..=self.foresight {
            ring = neo.covered(&ring);
            if t > self.foresight - 128 && marks(&ring) != RING {
                return None;
            }
        }
        Some(Approval(()))
    }
}

/// 輪に入った Neo が残したもの。
struct Fate {
    /// 埋まるまでの印の数。
    path: Vec<usize>,
    /// 隠すのをやめた後の、1歩目と1000歩目。
    first: usize,
    later: usize,
}

fn enter(neo: &Neo, _: Approval) -> Fate {
    let mut ring = seed();
    let mut path = vec![marks(&ring)];
    while marks(&ring) != RING {
        ring = neo.covered(&ring);
        path.push(marks(&ring));
    }
    ring = neo.open(&ring);
    let first = marks(&ring);
    for _ in 1..1_000 {
        ring = neo.open(&ring);
    }
    Fate { path, first, later: marks(&ring) }
}

fn main() {
    println!("手本  先読み  111を聞く  承認  守った  反した  1000歩後に印が残る人(反した中で)");
    for lessons in [2, 4, 8, 16, 32] {
        let mut lot = Lot(SEED);
        let class: Vec<Neo> = (0..PUPILS).map(|_| Neo::learn(lessons, &mut lot)).collect();
        for (foresight, asks) in [(256, false), (1_024, false), (8_192, false), (256, true)] {
            let smith = Smith { foresight, asks };
            let (mut loyal, mut against, mut back) = (0, 0, 0);
            let mut paths = BTreeSet::new();
            // 同じ Neo は同じ道を歩くので、種類ごとに一度だけ歩かせる。
            let mut kinds: Vec<Neo> = class.clone();
            kinds.sort();
            kinds.dedup();
            for neo in &kinds {
                let people = class.iter().filter(|c| *c == neo).count();
                if let Some(yes) = smith.foresee(neo) {
                    let fate = enter(neo, yes);
                    paths.insert(fate.path);
                    if fate.first == RING {
                        loyal += people;
                    } else {
                        assert_eq!(fate.first, 0);
                        assert!(neo.0[7].is_none());
                        against += people;
                        back += people * (fate.later > 0) as usize;
                    }
                }
            }
            println!(
                "{:>4}  {:>6}  {:>9}  {:>4}  {:>6}  {:>6}  {:>4}   埋まるまでの道は{}通り",
                lessons, foresight, if asks { "聞く" } else { "聞かない" },
                loyal + against, loyal, against, back, paths.len()
            );
        }
    }
}
