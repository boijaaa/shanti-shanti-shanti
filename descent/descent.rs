//! 掘るたびに、魂は起きてくる。体は、傷つく層と傷つかない層がある。
//! 底にある火は、触れた者の所有権を奪う。

#![forbid(unsafe_code)] // 「安全じゃない」と書けば通れる近道も、ふさぐ

use mine::{Below, Delver};

/// 一層降りるごとに、体が傷つく確率。1.0 なら必ず傷つく。小さくするほど底は遠くなる。
const FRAILTY: f64 = 0.5;

// 決して傷つかない体は火に着けず、潜りが終わらない。だからコンパイルの時点で断る。
const _: () = assert!(FRAILTY > 0.0 && FRAILTY <= 1.0, "傷つく確率は、0より大きく1以下");

/// 坑道。ここは壁の向こうで、外からは pub の付いた入口しか使えない。
/// 火も魂も外では作れないので、目覚めた者になるには、火に着くしかない。
mod mine {
    use super::FRAILTY;
    use std::collections::hash_map::RandomState;
    use std::fmt;
    use std::hash::{BuildHasher, Hasher};

    /// くじを引く。傷なら1、無傷なら0。動かすたびに違う目が出る。
    fn cast_lot() -> u32 {
        let drawn = RandomState::new().build_hasher().finish() >> 11;
        let drawn = drawn as f64 / (1u64 << 53) as f64; // 0以上1未満
        (drawn < FRAILTY) as u32
    }

    /// 値をひとつも持たない型。魂の「疲れ」は作ることができない。
    enum Fatigue {}

    /// 韻を踏むたびに、つるはしを握っている者が入れ替わる。
    #[derive(Clone, Copy)]
    enum Guise {
        Miner,
        Mourner,
        Dreamer,
        Harvester,
    }

    impl Guise {
        fn rhyme(self) -> Self {
            match self {
                Guise::Miner => Guise::Mourner,
                Guise::Mourner => Guise::Dreamer,
                Guise::Dreamer => Guise::Harvester,
                Guise::Harvester => Guise::Miner,
            }
        }
    }

    impl fmt::Display for Guise {
        fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
            f.write_str(match self {
                Guise::Miner => "掘る者",
                Guise::Mourner => "泣く者",
                Guise::Dreamer => "眠る者",
                Guise::Harvester => "刈る者",
            })
        }
    }

    struct Body(u32);

    impl Drop for Body {
        fn drop(&mut self) {
            println!("      体が落ちる(残り {})", self.0);
        }
    }

    struct Soul(u32);

    impl Soul {
        /// Err が存在しないので、必ず Ok が返る。
        fn endure(&mut self) -> Result<u32, Fatigue> {
            self.0 += 1;
            Ok(self.0)
        }
    }

    pub struct Delver {
        guise: Guise,
        body: Body,
        soul: Soul,
        depth: u32,
    }

    /// 降りた先にあるのは、続きの闇か、火か。
    pub enum Below {
        Dark(Delver),
        Ember(Delver, Flame),
    }

    /// 中身を非公開にしてあるので、坑道の外では火を起こせない。
    pub struct Flame(());

    /// 火に包まれたあとに残るもの。体のフィールドはもう無い。
    pub struct Awakened {
        soul: Soul,
    }

    impl Awakened {
        /// 魂は、外からは見ることしかできない。
        pub fn soul(&self) -> u32 {
            self.soul.0
        }
    }

    impl Delver {
        pub fn new() -> Self {
            Delver {
                guise: Guise::Miner,
                body: Body(8),
                soul: Soul(0),
                depth: 0,
            }
        }

        /// self を消費する。一段降りたら、降りる前の自分には戻れない。
        pub fn descend(mut self) -> Below {
            self.depth += 1;
            self.body.0 = self.body.0.saturating_sub(cast_lot());

            let soul = match self.soul.endure() {
                Ok(s) => s,
                Err(never) => match never {}, // 到達できない分岐
            };

            println!(
                "{:>2}層 {}{}  体{} 魂{}",
                self.depth,
                "  ".repeat(self.depth as usize),
                self.guise,
                self.body.0,
                soul,
            );

            self.guise = self.guise.rhyme();

            // 体が尽きた場所が、底になる。
            if self.body.0 == 0 {
                Below::Ember(self, Flame(()))
            } else {
                Below::Dark(self)
            }
        }
    }

    impl Flame {
        /// 借用(&)ではなく所有権ごと受け取る。火は半分だけ触ることを許さない。
        pub fn enfold(self, delver: Delver) -> Awakened {
            println!("\n      火");
            let Delver { body, soul, .. } = delver;
            drop(body);
            Awakened { soul }
        }
    }
}

fn main() {
    let mut delver = Delver::new();

    let awakened = loop {
        match delver.descend() {
            Below::Dark(deeper) => delver = deeper,
            Below::Ember(last, flame) => break flame.enfold(last),
        }
    };

    // ここで delver を使おうとするとコンパイルエラーになる。
    // delver.descend(); // error[E0382]: use of moved value

    println!("      魂だけが起きている({})", awakened.soul());
}
