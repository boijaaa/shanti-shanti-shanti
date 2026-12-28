//! 火の向こう。descent.rs が終わった所から始まる。
//!
//! 火は、触れた者を丸ごと奪う。一人に渡したら、もう残らない(所有権)。
//! 灯りは、貸すだけ。足元は見えるけれど、借りた火では誰も燃えない(&)。
//! 火の向こうから戻った者が灯りを掲げて、次の人を果てまで送る。
//!
//! 動かし方:  rustc -O lantern.rs && ./lantern
//! 種は固定してあるので、何度動かしても同じ数字が出る。SEED を変えると別の坑道になる。

use std::convert::TryFrom;

const BODY: u32 = 8;
/// 暗い層で傷つく確率。くじで決めていた頃の descent.rs と同じ。
const DARK: f64 = 0.5;
/// 灯りのついた層で傷つく確率。足元が見えるので減る。でも、無くなりはしない。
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

struct Flame;

impl Flame {
    /// 触れた者を体ごと包む。火は、包んだ者の手に残る。
    fn enfold(self, delver: Delver) -> Awakened {
        Awakened { soul: delver.depth, body_at_edge: delver.body_at_edge, flame: self }
    }
}

/// 灯り。中の火は渡さない。何人にでも貸せて、貸しても減らない。
struct Lantern {
    flame: Flame,
}

impl Lantern {
    fn shine(&self) -> &Flame {
        &self.flame
        // 借りた火で誰かを包もうとすると、コンパイルが通らない。
        // lantern.shine().enfold(delver) // error[E0507]: cannot move out of a shared reference
    }
}

struct Delver {
    body: u32,
    depth: u32,
    /// 果て(照らされた道の終わり)に立ったときの体。まだ着いていないなら None。
    body_at_edge: Option<u32>,
}

enum Below {
    Dark(Delver),
    Ember(Delver, Flame),
}

impl Delver {
    fn new(body: u32) -> Self {
        Delver { body, depth: 0, body_at_edge: None }
    }

    /// 一層降りる。規則は descent.rs と同じで、体が0なら、そこが火。
    fn descend(mut self, light: Option<&Flame>, lot: &mut Lot) -> Below {
        self.depth += 1;
        let chance = if light.is_some() { LIT } else { DARK };
        self.body = self.body.saturating_sub(lot.wound(chance));
        if self.body == 0 {
            Below::Ember(self, Flame)
        } else {
            Below::Dark(self)
        }
    }
}

/// 火に着いた者。降りた層の数が、そのまま魂になる。
struct Awakened {
    soul: u32,
    body_at_edge: Option<u32>,
    flame: Flame,
}

/// まだ誰も照らしていない深さで、火に着いた者。その火が灯りになる。
struct Pioneer {
    soul: u32,
    body_at_edge: u32,
    lantern: Lantern,
}

/// もう照らされた道の上で、火に着いた者。
struct Pilgrim {
    soul: u32,
}

/// 「Pioneer になれ」。なれないこともある。
impl TryFrom<Awakened> for Pioneer {
    type Error = Pilgrim;

    fn try_from(a: Awakened) -> Result<Self, Pilgrim> {
        match a.body_at_edge {
            Some(body_at_edge) => {
                Ok(Pioneer { soul: a.soul, body_at_edge, lantern: Lantern { flame: a.flame } })
            }
            None => Err(Pilgrim { soul: a.soul }),
        }
    }
}

/// 坑道。地上から frontier 層までが照らされている。
struct Mine {
    frontier: u32,
    lantern: Option<Lantern>,
}

impl Mine {
    fn dark() -> Self {
        Mine { frontier: 0, lantern: None }
    }

    fn light_at(&self, depth: u32) -> Option<&Flame> {
        match &self.lantern {
            Some(lantern) if depth <= self.frontier => Some(lantern.shine()),
            _ => None,
        }
    }

    fn dive(&self, lot: &mut Lot) -> Awakened {
        let mut delver = Delver::new(BODY);
        loop {
            if delver.depth == self.frontier {
                delver.body_at_edge = Some(delver.body);
            }
            let light = self.light_at(delver.depth + 1);
            match delver.descend(light, lot) {
                Below::Dark(deeper) => delver = deeper,
                Below::Ember(last, flame) => return flame.enfold(last),
            }
        }
    }

    /// 果てを越えた者が、新しい果てから地上まで照らして戻る。
    fn raise(&mut self, pioneer: Pioneer) {
        self.frontier = pioneer.soul;
        self.lantern = Some(pioneer.lantern);
    }
}

fn beyond_the_fire(lot: &mut Lot) {
    let first = Mine::dark().dive(lot);
    println!("1代目:{}層で火に着いた", first.soul);
    let (mut soul_alone, mut fires) = (Delver::new(0), 0);
    for _ in 0..first.soul {
        soul_alone = match soul_alone.descend(None, lot) {
            Below::Dark(d) => d,
            Below::Ember(d, _) => {
                fires += 1;
                d
            }
        };
    }
    println!("体のない魂が、もう一度{}層まで降りる:火だった層は{fires}", first.soul);
}

fn what_to_leave_behind(lot: &mut Lot) {
    const TRIES: u32 = 100_000;
    println!("\n次の人の魂(1代目が何を残したかで変わる)");

    let nothing: u64 = (0..TRIES).map(|_| Mine::dark().dive(lot).soul as u64).sum();
    println!("  何も残さない    平均 {:.1}", nothing as f64 / TRIES as f64);

    // 火を置いてきた道に、次の人が一歩入る。触れた瞬間に、体ごと包まれる。
    let mut next = Delver::new(BODY);
    next.depth += 1;
    println!("  火を置いてくる  いつも {}", Flame.enfold(next).soul);

    let lit: u64 = (0..TRIES)
        .map(|_| {
            let mut mine = Mine::dark();
            if let Ok(pioneer) = Pioneer::try_from(mine.dive(lot)) {
                mine.raise(pioneer);
            }
            mine.dive(lot).soul as u64
        })
        .sum();
    println!("  灯りにして貸す  平均 {:.1}", lit as f64 / TRIES as f64);
}

/// 何代かをまとめた記録。
#[derive(Clone, Copy, Default)]
struct Era {
    pioneers: u64,
    pilgrims: u64,
    distance: u64,
    body_at_edge: u64,
    nearly_spent: u64,
    newly_lit: u64,
    pioneer_souls: u64,
    pilgrim_souls: u64,
}

fn pass_it_on(lot: &mut Lot) {
    println!("\n灯りを{GENERATIONS}代つなぐ(坑道{MINES}本の平均)");
    println!("  代 | Pioneerになれた % | 果てまでの層 | 着いたときの体 | 体が1か2だった % | 新しく照らした層 | Pioneerの魂 | 巡礼者の魂");
    let mut eras = [Era::default(); 4];
    for _ in 0..MINES {
        let mut mine = Mine::dark();
        for generation in 1..=GENERATIONS {
            let era = &mut eras[match generation {
                1 => 0,
                2..=10 => 1,
                11..=100 => 2,
                _ => 3,
            }];
            match Pioneer::try_from(mine.dive(lot)) {
                Ok(p) => {
                    era.pioneers += 1;
                    era.distance += mine.frontier as u64;
                    era.body_at_edge += p.body_at_edge as u64;
                    era.nearly_spent += (p.body_at_edge <= 2) as u64;
                    era.newly_lit += (p.soul - mine.frontier) as u64;
                    era.pioneer_souls += p.soul as u64;
                    mine.raise(p);
                }
                Err(p) => {
                    era.pilgrims += 1;
                    era.pilgrim_souls += p.soul as u64;
                }
            }
        }
    }
    for (name, e) in ["1", "2〜10", "11〜100", "101〜1000"].iter().zip(&eras) {
        let of = |sum: u64, n: u64| if n == 0 { "-".to_string() } else { format!("{:.1}", sum as f64 / n as f64) };
        println!(
            "  {name} | {} | {} | {} | {} | {} | {} | {}",
            of(100 * e.pioneers, e.pioneers + e.pilgrims),
            of(e.distance, e.pioneers),
            of(e.body_at_edge, e.pioneers),
            of(100 * e.nearly_spent, e.pioneers),
            of(e.newly_lit, e.pioneers),
            of(e.pioneer_souls, e.pioneers),
            of(e.pilgrim_souls, e.pilgrims),
        );
    }
}

fn chronicle(lot: &mut Lot) {
    println!("\nある坑道の年代記");
    let mut mine = Mine::dark();
    let mut waiting = 0;
    for generation in 1..=GENERATIONS {
        match Pioneer::try_from(mine.dive(lot)) {
            Ok(p) => {
                if waiting > 0 {
                    println!("        (巡礼者 {waiting}人)");
                }
                println!("  {generation}代目 体{}で果てに立つ {} → {}層", p.body_at_edge, mine.frontier, p.soul);
                mine.raise(p);
                waiting = 0;
            }
            Err(_) => waiting += 1,
        }
    }
    println!("        (巡礼者 {waiting}人)");
}

fn main() {
    let mut lot = Lot(SEED);
    beyond_the_fire(&mut lot);
    what_to_leave_behind(&mut lot);
    pass_it_on(&mut lot);
    chronicle(&mut lot);
}
