//! descent.rs を、条件を変えて潜らせ直す実験。
//! ここで「元の descent.rs」は、必ず傷つく最初の版のこと(git の履歴にある)。
//!
//! 動かすつまみは一つだけ。「一層降りるたびに体が傷つく確率」= Frailty。
//!   1.0 … 元の descent.rs と同じ。降りれば必ず傷つく
//!   0.0 … 何をしても傷つかない体
//!
//! 動かし方:  rustc -O unscathed.rs && ./unscathed
//! 乱数の種は固定してあるので、何度動かしても同じ数字が出る。
//! -O を付けないと遅いうえに、最後の実験は数字が溢れた所でエラーになって止まる。

const BODY: u32 = 8;
const DIVES: usize = 100_000;
const SEED: u64 = 20_261_228;

/// 一層ごとに体が傷つく確率。
#[derive(Clone, Copy)]
struct Frailty(f64);

/// 魂は何で育つか。
#[derive(Clone, Copy)]
enum Nourishment {
    /// 一層降りるごとに1。元の descent.rs はこちら。
    Layer,
    /// 傷ひとつごとに1。「体を魂に替えている」としたら、の比較用。
    Wound,
}

/// くじ。種が同じなら、同じ順番で同じ傷を引く。
struct Lot(u64);

impl Lot {
    /// 0以上1未満の数をひとつ引く(SplitMix64)。
    fn draw(&mut self) -> f64 {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^= z >> 31;
        (z >> 11) as f64 / (1u64 << 53) as f64
    }

    fn wound(&mut self, frailty: Frailty) -> u32 {
        (self.draw() < frailty.0) as u32
    }
}

#[derive(Clone, Copy, PartialEq)]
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

    fn name(self) -> &'static str {
        ["掘る者", "泣く者", "眠る者", "刈る者"][self as usize]
    }
}

#[derive(PartialEq)]
struct Delver {
    guise: Guise,
    body: u32,
    soul: u32,
    depth: u32,
}

enum Below {
    Dark(Delver),
    Ember(Delver),
}

impl Delver {
    fn new(body: u32) -> Self {
        Delver { guise: Guise::Miner, body, soul: 0, depth: 0 }
    }

    /// 元の descend と同じ順番。違うのは、傷が「必ず1」から「くじ」になったことだけ。
    fn descend(mut self, frailty: Frailty, food: Nourishment, lot: &mut Lot) -> Below {
        self.depth += 1;
        let wound = lot.wound(frailty);
        self.body = self.body.saturating_sub(wound);
        self.soul += match food {
            Nourishment::Layer => 1,
            Nourishment::Wound => wound,
        };
        self.guise = self.guise.rhyme();
        if self.body == 0 {
            Below::Ember(self)
        } else {
            Below::Dark(self)
        }
    }
}

/// 火に着いたときの記録。
struct Landing {
    depth: u32,
    soul: u32,
    last_to_dig: Guise,
}

fn dive(body: u32, frailty: Frailty, food: Nourishment, lot: &mut Lot) -> Landing {
    let mut delver = Delver::new(body);
    loop {
        let digging = delver.guise;
        match delver.descend(frailty, food, lot) {
            Below::Dark(deeper) => delver = deeper,
            Below::Ember(d) => {
                return Landing { depth: d.depth, soul: d.soul, last_to_dig: digging }
            }
        }
    }
}

/// 火に着いても着かなくても、決まった層数だけ降りて、そのときの体と魂を見る。
fn state_after(layers: u32, frailty: Frailty, food: Nourishment) -> (u32, u32) {
    let mut lot = Lot(SEED);
    let mut delver = Delver::new(BODY);
    for _ in 0..layers {
        delver = match delver.descend(frailty, food, &mut lot) {
            Below::Dark(d) | Below::Ember(d) => d,
        };
    }
    (delver.body, delver.soul)
}

fn control() {
    println!("== 0. 照合:傷つく確率100%は、元の descent.rs と同じになるか");
    let mut lot = Lot(SEED);
    let mut delver = Delver::new(BODY);
    loop {
        let who = delver.guise.name();
        let (d, bottom) = match delver.descend(Frailty(1.0), Nourishment::Layer, &mut lot) {
            Below::Dark(d) => (d, false),
            Below::Ember(d) => (d, true),
        };
        println!("{}層 {} 体{} 魂{}", d.depth, who, d.body, d.soul);
        if bottom {
            break;
        }
        delver = d;
    }
}

fn is_the_bottom_fixed() {
    println!("\n== 1. 底は最初から決まっているか(体の大きさだけ変える。傷つく確率100%)");
    let mut lot = Lot(SEED);
    let mut off = 0;
    for body in 1..=10_000 {
        let l = dive(body, Frailty(1.0), Nourishment::Layer, &mut lot);
        off += (l.depth != body) as u32;
    }
    println!("体1〜10000で試して、底の深さが体の大きさとずれた回数:{off}");
    let empty = dive(0, Frailty(1.0), Nourishment::Layer, &mut lot);
    println!("体0(最初から空っぽ)だけは例外:{}層降りて、魂{}", empty.depth, empty.soul);
}

fn do_wounds_feed_the_soul() {
    println!("\n== 2. 傷は魂を育てているか(同じ{BODY}層を降りたところで比べる)");
    for (label, food) in [("層で育つ(元のコード)", Nourishment::Layer), ("傷で育つ(比較用)", Nourishment::Wound)] {
        for (state, frailty) in [("必ず傷つく", 1.0), ("無傷", 0.0)] {
            let (body, soul) = state_after(BODY, Frailty(frailty), food);
            println!("{label} / {state}:体{body} 魂{soul}");
        }
    }
}

fn thin_the_wounds() {
    println!("\n== 3. 傷を減らしていく(体{BODY}、それぞれ{DIVES}回潜る)");
    println!("確率,底の平均,標準偏差,最浅,5%点,中央,95%点,最深,魂の平均(層で育つ),魂の最小(傷で育つ),魂の最大(傷で育つ),最後に掘った者 掘/泣/眠/刈 %");
    for p in [1.0, 0.5, 0.1, 0.01, 0.001] {
        // 種をそろえるので、二つの育ち方は、まったく同じ傷を同じ順番で受ける。
        let mut lot = Lot(SEED);
        let by_layer: Vec<Landing> =
            (0..DIVES).map(|_| dive(BODY, Frailty(p), Nourishment::Layer, &mut lot)).collect();
        let mut lot = Lot(SEED);
        let by_wound: Vec<Landing> =
            (0..DIVES).map(|_| dive(BODY, Frailty(p), Nourishment::Wound, &mut lot)).collect();
        assert!(by_layer.iter().zip(&by_wound).all(|(a, b)| a.depth == b.depth));

        let n = DIVES as f64;
        let mean = by_layer.iter().map(|l| l.depth as f64).sum::<f64>() / n;
        let sd = (by_layer.iter().map(|l| (l.depth as f64 - mean).powi(2)).sum::<f64>() / n).sqrt();
        let soul = by_layer.iter().map(|l| l.soul as f64).sum::<f64>() / n;
        let mut depth: Vec<u32> = by_layer.iter().map(|l| l.depth).collect();
        depth.sort_unstable();
        let at = |q: f64| depth[((n - 1.0) * q) as usize];
        let mut last = [0u32; 4];
        by_layer.iter().for_each(|l| last[l.last_to_dig as usize] += 1);
        let share: Vec<String> = last.iter().map(|&c| format!("{:.1}", 100.0 * c as f64 / n)).collect();
        println!(
            "{p},{mean:.3},{sd:.3},{},{},{},{},{},{soul:.3},{},{},{}",
            depth[0], at(0.05), at(0.5), at(0.95), depth[DIVES - 1],
            by_wound.iter().map(|l| l.soul).min().unwrap(),
            by_wound.iter().map(|l| l.soul).max().unwrap(),
            share.join("/"),
        );
    }
}

fn two_endings() {
    println!("\n== 4. 二つの終わり方(どちらも体{BODY}から)");
    let show = |label: &str, layers: u64, d: &Delver, fire: &str| {
        println!("{label}:{layers}層 / {} 体{} 魂{} 深さ{} / {fire}", d.guise.name(), d.body, d.soul, d.depth);
    };

    let mut lot = Lot(SEED);
    let mut delver = Delver::new(BODY);
    let wounded = loop {
        match delver.descend(Frailty(1.0), Nourishment::Layer, &mut lot) {
            Below::Dark(d) => delver = d,
            Below::Ember(d) => break d,
        }
    };
    show("必ず傷つく", wounded.depth as u64, &wounded, "火に着いた");

    // 無傷のほうは、火に着くか、出発点とまったく同じ状態に戻るまで降ろし続ける。
    let start = Delver::new(BODY);
    let mut delver = Delver::new(BODY);
    let mut layers = 0u64;
    loop {
        layers += 1;
        delver = match delver.descend(Frailty(0.0), Nourishment::Layer, &mut lot) {
            Below::Dark(d) => d,
            Below::Ember(d) => return show("無傷", layers, &d, "火に着いた"),
        };
        if delver == start {
            return show("無傷", layers, &delver, "火に着かないまま、出発点と同じ状態に戻った");
        }
    }
}

fn main() {
    control();
    is_the_bottom_fixed();
    do_wounds_feed_the_soul();
    thin_the_wounds();
    two_endings();
}
