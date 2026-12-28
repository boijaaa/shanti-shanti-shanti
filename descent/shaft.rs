//! 近道。lantern.rs の坑道に、地上から果てまで、まっすぐ降りる縦穴(shaft)を掘る。
//!
//! 規則は lantern.rs と同じ。体は8。暗い層では50%、灯りのついた層では5%で、体が1減る。
//! 魂は、自分の足で降りた層の数。縦穴で飛ばした層は数えない。
//!
//! 動かし方:  rustc -O shaft.rs && ./shaft
//! 種は固定してあるので、何度動かしても同じ数字が出る。

const BODY: u32 = 8;
const DARK: f64 = 0.5;
const LIT: f64 = 0.05;
const GENERATIONS: u32 = 1_000;
const MINES: u32 = 2_000;
const SEED: u64 = 20_261_228;

/// くじ(SplitMix64)。
struct Lot(u64);

impl Lot {
    fn wound(&mut self, chance: f64) -> u32 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^= z >> 31;
        let drawn = (z >> 11) as f64 / (1u64 << 53) as f64; // 0以上1未満
        (drawn < chance) as u32
    }
}

/// 果てまでの行き方。
#[derive(Clone, Copy)]
enum Way {
    /// 地上から全部歩く。lantern.rs と同じ。
    Walk,
    /// 縦穴で果てまで降りる。
    Shaft,
    /// 縦穴を途中で出て、果てまでの最後の何層かは歩く。
    LeaveEarly(u32),
}

/// 深さと魂。歩くだけなら、この二つはいつも同じ数だった。
/// lantern.rs では一つの数字で済ませていたのを、近道のために二つに分けた。
struct Delver {
    body: u32,
    depth: u32,
    soul: u32,
}

/// 火に着いた者。
struct Awakened {
    depth: u32,
    soul: u32,
    /// 果てに立ったときの体。果てに着く前に火に着いたなら None。
    body_at_edge: Option<u32>,
}

/// 地上から frontier 層までが照らされている。
fn dive(frontier: u32, way: Way, lot: &mut Lot) -> Awakened {
    let start = match way {
        Way::Walk => 0,
        Way::Shaft => frontier,
        Way::LeaveEarly(on_foot) => frontier.saturating_sub(on_foot),
    };
    let mut d = Delver { body: BODY, depth: start, soul: 0 };
    let mut body_at_edge = None;
    loop {
        if d.depth == frontier {
            body_at_edge = Some(d.body);
        }
        d.depth += 1;
        d.soul += 1;
        let lit = d.depth <= frontier;
        d.body = d.body.saturating_sub(lot.wound(if lit { LIT } else { DARK }));
        if d.body == 0 {
            return Awakened { depth: d.depth, soul: d.soul, body_at_edge };
        }
    }
}

/// 果てを越えた人だけが、果てを進める。
fn pass_it_on(frontier: &mut u32, way: Way, lot: &mut Lot) -> Awakened {
    let a = dive(*frontier, way, lot);
    if a.body_at_edge.is_some() {
        *frontier = a.depth;
    }
    a
}

fn compare_ways(lot: &mut Lot) {
    println!("{GENERATIONS}代つなぐ(坑道{MINES}本の平均)");
    println!("  行き方 | 最後の果て | 果てに着けた % | 着いたときの体 | 魂");
    let ways = [
        ("全部歩く", Way::Walk),
        ("縦穴", Way::Shaft),
        ("最後の40層は歩く", Way::LeaveEarly(40)),
        ("最後の80層は歩く", Way::LeaveEarly(80)),
        ("最後の120層は歩く", Way::LeaveEarly(120)),
    ];
    for (name, way) in ways {
        let (mut last, mut arrived, mut bodies, mut souls) = (0u64, 0u64, 0u64, 0u64);
        for _ in 0..MINES {
            let mut frontier = 0;
            for _ in 0..GENERATIONS {
                let a = pass_it_on(&mut frontier, way, lot);
                souls += a.soul as u64;
                if let Some(body) = a.body_at_edge {
                    arrived += 1;
                    bodies += body as u64;
                }
            }
            last += frontier as u64;
        }
        let all = (MINES * GENERATIONS) as f64;
        println!(
            "  {name} | {:.0} | {:.1} | {:.1} | {:.1}",
            last as f64 / MINES as f64,
            100.0 * arrived as f64 / all,
            bodies as f64 / arrived as f64,
            souls as f64 / all,
        );
    }
}

fn when_the_shaft_closes(lot: &mut Lot) {
    const WALKERS: u32 = 1_000_000;
    println!("\n縦穴を何代か使ったあとで、ふさぐ。そこから歩いて果てに着ける人は");
    println!("  使った代 | 果て | 着ける人 | 歩いた人の魂");
    for used in [1, 5, 10, 15, 20, 25, 30, GENERATIONS] {
        let (mut arrived, mut souls, mut edge) = (0u32, 0u64, 0u64);
        for _ in 0..1_000 {
            let mut frontier = 0;
            for _ in 0..used {
                pass_it_on(&mut frontier, Way::Shaft, lot);
            }
            edge += frontier as u64;
            for _ in 0..WALKERS / 1_000 {
                let a = dive(frontier, Way::Walk, lot);
                arrived += a.body_at_edge.is_some() as u32;
                souls += a.soul as u64;
            }
        }
        println!(
            "  {used} | {:.0} | 100万人のうち{arrived}人 | {:.0}",
            edge as f64 / 1_000.0,
            souls as f64 / WALKERS as f64,
        );
    }
}

fn main() {
    let mut lot = Lot(SEED);
    compare_ways(&mut lot);
    when_the_shaft_closes(&mut lot);
}
