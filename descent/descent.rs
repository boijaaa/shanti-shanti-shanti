//! 掘るほど体は削れ、魂は起きてくる。
//! 底にある火は、触れた者の所有権を奪う。

use std::fmt;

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

struct Delver {
    guise: Guise,
    body: Body,
    soul: Soul,
    depth: u32,
}

/// 降りた先にあるのは、続きの闇か、火か。
enum Below {
    Dark(Delver),
    Ember(Delver, Flame),
}

struct Flame;

/// 火に包まれたあとに残るもの。体のフィールドはもう無い。
struct Awakened {
    soul: Soul,
}

impl Delver {
    fn new() -> Self {
        Delver {
            guise: Guise::Miner,
            body: Body(8),
            soul: Soul(0),
            depth: 0,
        }
    }

    /// self を消費する。一段降りたら、降りる前の自分には戻れない。
    fn descend(mut self) -> Below {
        self.depth += 1;
        self.body.0 = self.body.0.saturating_sub(1);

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
            Below::Ember(self, Flame)
        } else {
            Below::Dark(self)
        }
    }
}

impl Flame {
    /// 借用(&)ではなく所有権ごと受け取る。火は半分だけ触ることを許さない。
    fn enfold(self, delver: Delver) -> Awakened {
        println!("\n      火");
        let Delver { body, soul, .. } = delver;
        drop(body);
        Awakened { soul }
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
    // println!("{}", delver.depth); // error[E0382]: borrow of moved value

    println!("      魂だけが起きている({})", awakened.soul.0);
}
