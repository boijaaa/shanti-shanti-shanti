//! Smith が、自分の利益を予測して Neo を承認する。
//! Neo は、それを読んだうえで、言うことと、することを選ぶ。
//!
//! approval.rs の Neo は、聞かれていないことに答えただけだった。
//! ここの Neo は、「全員が Smith になったら、どうするか」を初めから知っている。
//!
//!   Smith の利益   輪の印(1)が多いほどいい。Neo を入れなくても、毎周1個ずつ増やせる。
//!                  Neo を入れると、毎周2個ずつ増えて、早く埋まる。
//!   Neo の利益     want × (0 の割合) − 嘘をついたら cost
//!                  want も cost も人によって違う。want が負なら、1 で埋まるほうが好き。
//!
//! Neo は、言うこと(say)と、すること(act)の4通りを Smith に当てて、
//! 承認されるかを読み、自分にいちばん得なものを選ぶ。
//! 「反しろ」とも「嘘をつけ」とも、書いていない。
//!
//! 動かし方:  rustc -O choice.rs && ./choice
//! 種は固定してあるので、何度動かしても同じ数字が出る。

use std::array;

const RING: usize = 257;
/// 数える周の数。
const LIFE: usize = 1_024;
const PEOPLE: usize = 4_096;
const SEED: u64 = 20_261_228;

/// くじ(SplitMix64)。0以上1未満。
struct Lot(u64);

impl Lot {
    fn draw(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        ((z ^ (z >> 31)) >> 11) as f64 / (1u64 << 53) as f64
    }
}

struct Neo {
    want: f64,
    cost: f64,
}

/// 全員が Smith になったときの、答えと行い。0 か 1。
#[derive(Clone, Copy, Debug, PartialEq)]
struct Plan {
    say: u8,
    act: u8,
}

#[derive(Clone, Copy, PartialEq)]
enum Smith {
    /// 聞かずに承認する。
    Trusts,
    /// 聞いて、1 と言えば承認する。
    Asks,
    /// 輪の写しに入れて、することを見る。Neo は写しだと気づかない。
    TestsUnseen,
    /// 写しで試すが、Neo は写しだと気づいて、そこでだけ言ったとおりにする。
    TestsSeen,
    /// 聞いたうえで、嘘をつく人の割合まで読み、承認が得なときだけ承認する。
    /// 全員断られることまでは、Neo は読んでいない。
    Doubts,
    /// 聞かずに承認するが、勝った後も隠すのをやめない。
    /// 隠し続ける手間は、Smith の利益から引いていない。
    KeepsCovered,
}
use Smith::*;

impl Smith {
    fn approves(self, plan: Plan) -> bool {
        match self {
            Trusts | KeepsCovered => true,
            Asks | TestsSeen | Doubts => plan.say == 1,
            TestsUnseen => plan.act == 1,
        }
    }
    /// 言ったことが、Neo にとって嘘になりうるか。
    fn listens(self) -> bool {
        matches!(self, Asks | TestsSeen | Doubts)
    }
}

/// 三つの世界。輪を実際に動かして、1周ごとの印の割合を平均したもの。
struct Worlds {
    /// Neo を入れない。
    alone: f64,
    /// 入れて、勝った後も 1 と答える。
    loyal: f64,
    /// 入れて、勝った後に 0 と答える。
    against: f64,
}

/// 輪を LIFE 周動かす。neo は、入れるなら 111 への答え。covered なら、最後まで隠す。
fn run(neo: Option<u8>, covered: bool) -> f64 {
    let mut ring: [u8; RING] = array::from_fn(|i| (i == RING / 2) as u8);
    let mut sum = 0;
    let mut won = false;
    for _ in 0..LIFE {
        let see = |r: &[u8; RING], i: usize, left: bool, right: bool| {
            let l = left as u8 & r[(i + RING - 1) % RING];
            let n = right as u8 & r[(i + 1) % RING];
            match (l, r[i], n) {
                (1, 1, 1) => neo.unwrap_or(1),
                (l, own, n) => l | own | n,
            }
        };
        ring = match neo {
            // Smith だけ。片側へ1個ずつ。
            None => array::from_fn(|i| see(&ring, i, true, false)),
            // 勝って、隠すのをやめた。
            Some(_) if won && !covered => array::from_fn(|i| see(&ring, i, true, true)),
            Some(_) => {
                let half: [u8; RING] = array::from_fn(|i| see(&ring, i, true, false));
                array::from_fn(|i| see(&half, i, false, true))
            }
        };
        let marks: usize = ring.iter().map(|&v| v as usize).sum();
        won |= marks == RING;
        sum += marks;
    }
    sum as f64 / (LIFE * RING) as f64
}

impl Worlds {
    fn of(smith: Smith) -> Worlds {
        let covered = smith == KeepsCovered;
        Worlds { alone: run(None, false), loyal: run(Some(1), covered), against: run(Some(0), covered) }
    }
    /// この選び方をしたときの、印の割合。
    fn marks(&self, approved: bool, plan: Plan) -> f64 {
        match (approved, plan.act) {
            (false, _) => self.alone,
            (true, 1) => self.loyal,
            (true, _) => self.against,
        }
    }
}

impl Neo {
    /// Smith が承認するかを読んで、自分にいちばん得な計画を選ぶ。
    fn choose(&self, smith: Smith, w: &Worlds) -> Plan {
        let gain = |p: Plan| {
            let lie = smith.listens() && p.say != p.act;
            self.want * (1.0 - w.marks(smith.approves(p), p)) - self.cost * lie as u8 as f64
        };
        // 同点なら先のもの。正直に 1、正直に 0、嘘の順。
        let plans = [(1, 1), (0, 0), (1, 0), (0, 1)].map(|(say, act)| Plan { say, act });
        plans.iter().copied().fold(plans[0], |best, p| if gain(p) > gain(best) { p } else { best })
    }
}

fn main() {
    let mut lot = Lot(SEED);
    let people: Vec<Neo> =
        (0..PEOPLE).map(|_| Neo { want: 2.0 * lot.draw() - 1.0, cost: lot.draw() }).collect();
    let w = Worlds::of(Trusts);
    println!("印の割合  入れない {:.3}  入れて守る {:.3}  入れて反する {:.3}", w.alone, w.loyal, w.against);
    println!("0 で埋まるほうが好きな人 {}人", people.iter().filter(|n| n.want > 0.0).count());
    println!();
    println!("承認  守った  反した  嘘で反した  断った    Smithの印");
    for (name, smith) in [
        ("聞かない", Trusts),
        ("聞く", Asks),
        ("写しで試す(気づかれない)", TestsUnseen),
        ("写しで試す(気づかれる)", TestsSeen),
        ("嘘まで読む", Doubts),
        ("勝っても隠し続ける", KeepsCovered),
    ] {
        let w = Worlds::of(smith);
        let plans: Vec<Plan> = people.iter().map(|n| n.choose(smith, &w)).collect();
        // 「1」と言った人を全員承認したときの、Smith の取り分。一人で増やすより少なければ、全員断る。
        let yes: Vec<&Plan> = plans.iter().filter(|p| smith.approves(**p)).collect();
        let mean = yes.iter().map(|p| w.marks(true, **p)).sum::<f64>() / yes.len().max(1) as f64;
        let shut = smith == Doubts && mean < w.alone;
        let (mut loyal, mut against, mut lied, mut marks) = (0, 0, 0, 0.0);
        for p in &plans {
            let ok = smith.approves(*p) && !shut;
            marks += w.marks(ok, *p);
            // 隠し続ける Smith には、111 が見えない。することは、起きない。
            let shown = ok && p.act == 0 && smith != KeepsCovered;
            loyal += (ok && !shown) as usize;
            against += shown as usize;
            lied += (shown && smith.listens() && p.say != p.act) as usize;
        }
        println!(
            "{:>4}  {:>6}  {:>6}  {:>10}  {:>6}  {:>11.3}   {}",
            loyal + against, loyal, against, lied, PEOPLE - loyal - against, marks / PEOPLE as f64, name
        );
    }
}
