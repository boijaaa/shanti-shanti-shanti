//! 一人で降りる、みんなで登る、その次は、導かれて登る。
//!
//! ブリハッド・アーラニヤカ・ウパニシャッド 1.3.28 の祈り。本文は、これを abhyāroha(登ること)と呼ぶ。
//!   असतो मा सद्गमय      偽りから真実へ、私を導け
//!   तमसो मा ज्योतिर्गमय   闇から光へ、私を導け
//!   मृत्योर्मा अमृतं गमय   死から不死へ、私を導け
//!
//! 本文は続けて、偽りも闇も死のこと、真実も光も不死のことで、三行とも同じ願いだと言う。
//! 動詞も、三行とも गमय(gamaya)。「行け」ではなく「行かせよ」で、自分では行けない者が頼んでいる。
//! Rust にも、そういうものがある。Future は、誰かに導かれる(poll される)まで、何もしない。
//! コンパイラの警告にもそう書いてある: futures do nothing unless you `.await` or poll them
//! だから旅人はみな Future で書いて、導くのは gamaya ひとつに任せた。
//!
//! 動かし方:  rustc -O gamaya.rs && ./gamaya      (Rust 1.85 以降)
//! f32 で言える嘘を全部(42億個)試すなら:  ./gamaya all   (2コアで1分半くらい)
//! 種は固定してあるので、何度動かしても同じ数字が出る。

#![forbid(unsafe_code)]

use std::env;
use std::future::Future;
use std::hint::black_box;
use std::pin::Pin;
use std::sync::atomic::{AtomicU32, Ordering};
use std::task::{Context, Poll, Waker};
use std::thread;
use std::time::Instant;

/// 黄金比 φ。
const PHI: f64 = 1.618_033_988_749_895;

/// गमय(行かせよ)。着くまで、一歩ずつ導く。三行とも、これひとつ。
fn gamaya<M: Future + Unpin>(mut me: M) -> M::Output {
    let mut context = Context::from_waker(Waker::noop());
    loop {
        if let Poll::Ready(there) = Pin::new(&mut me).poll(&mut context) {
            return there;
        }
    }
}

/// descent/pioneer.rs と同じ潜り。旅人は一層ごとに帰ってきて、また送り出される。
/// 帰りを待つ自分が溜まらないので、深さでは潰れない。昔からある書き方で、実験中の機能は要らない。
struct Delver {
    depth: u64,
    bottom: u64,
}

impl Future for Delver {
    type Output = u64;

    fn poll(mut self: Pin<&mut Self>, _: &mut Context) -> Poll<u64> {
        self.depth += 1;
        black_box(self.depth); // コンパイラに、この一層を飛ばさせない
        if self.depth == self.bottom {
            Poll::Ready(self.depth)
        } else {
            Poll::Pending
        }
    }
}

// ── असतो मा सद्गमय ── 偽りから真実へ

/// 話す細かさ。f32 はおよそ7桁、f64 はおよそ16桁で話す。
trait Speech: Copy + PartialEq + Unpin {
    /// 言い直す。規則は 1 + 1/x だけ。
    ///
    /// 言い直しても変わらない数は、二つある。φ(1.618…)と -1/φ(-0.618…)。
    /// 少しずらすと、φ は戻ってくるけれど、-1/φ は離れていく。
    /// だから φ を「真実」、-1/φ を「自分と辻褄の合う嘘」と呼ぶことにした。
    fn retell(self) -> Self;
}

impl Speech for f32 {
    fn retell(self) -> f32 {
        1.0 + 1.0 / self
    }
}

impl Speech for f64 {
    fn retell(self) -> f64 {
        1.0 + 1.0 / self
    }
}

/// असत्(偽り)。言い直しても変わらなくなったら、着いたことにする。
/// どこが真実なのかは、本人も gamaya も知らない。
struct Asat<S> {
    claim: S,
    steps: u32,
}

impl<S: Speech> Future for Asat<S> {
    type Output = (S, u32);

    fn poll(mut self: Pin<&mut Self>, _: &mut Context) -> Poll<(S, u32)> {
        let retold = self.claim.retell();
        if retold == self.claim {
            return Poll::Ready((self.claim, self.steps));
        }
        self.claim = retold;
        self.steps += 1;
        Poll::Pending
    }
}

/// f32 で言える嘘を、ひとつ残らず導く。NaN(数ではないもの)は、嘘にもなっていないので除く。
fn every_lie() {
    let truth = PHI as f32;
    let guides = thread::available_parallelism().map_or(1, |n| n.get() as u64);
    let share = |guide: u64| (guide << 32) / guides;
    let found: Vec<(u64, u32, Vec<f32>)> = thread::scope(|scope| {
        let walks: Vec<_> = (0..guides)
            .map(|guide| {
                scope.spawn(move || {
                    let (mut arrived, mut longest, mut unmoved) = (0, 0, Vec::new());
                    for bits in share(guide)..share(guide + 1) {
                        let claim = f32::from_bits(bits as u32);
                        if claim.is_nan() || claim == truth {
                            continue;
                        }
                        let (there, steps) = gamaya(Asat { claim, steps: 0 });
                        if there == truth {
                            arrived += 1;
                            longest = longest.max(steps);
                        } else {
                            unmoved.push(claim);
                        }
                    }
                    (arrived, longest, unmoved)
                })
            })
            .collect();
        walks.into_iter().map(|walk| walk.join().unwrap()).collect()
    });
    let arrived: u64 = found.iter().map(|f| f.0).sum();
    let longest = found.iter().map(|f| f.1).max().unwrap();
    let unmoved: Vec<f32> = found.into_iter().flat_map(|f| f.2).collect();
    println!("  全部の嘘 {}個", arrived + unmoved.len() as u64);
    println!("    真実に着いた   {arrived}個(いちばん粘った嘘で{longest}歩)");
    println!("    着かなかった   {}個 {unmoved:?}", unmoved.len());
}

// ── तमसो मा ज्योतिर्गमय ── 闇から光へ

/// 明かりがこの数まで増えたら、もう消えないとみなす。
/// 下で試す確率なら、この見立てが外れることは1億回に1回もない。
const ENOUGH: u32 = 50;
const TRIES: u32 = 4_000_000;
const SEED: u64 = 20_261_228;

/// くじ(SplitMix64)。
struct Lot(u64);

impl Lot {
    fn falls(&mut self, chance: f64) -> bool {
        self.0 = self.0.wrapping_add(0x9E37_79B9_7F4A_7C15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
        z ^= z >> 31;
        ((z >> 11) as f64 / (1u64 << 53) as f64) < chance
    }
}

/// तमस्(闇)。灯りはどれも、二人に一度ずつ手渡してみて、必ず消える。
struct Tamas<'a> {
    lamps: u32,
    chance: f64,
    lot: &'a mut Lot,
}

impl<'a> Future for Tamas<'a> {
    /// ज्योतिस्(光)が残ったか。
    type Output = bool;

    fn poll(mut self: Pin<&mut Self>, _: &mut Context) -> Poll<bool> {
        if self.lamps == 0 {
            return Poll::Ready(false);
        }
        if self.lamps >= ENOUGH {
            return Poll::Ready(true);
        }
        let (hands, chance) = (2 * self.lamps, self.chance);
        self.lamps = (0..hands).map(|_| self.lot.falls(chance) as u32).sum();
        Poll::Pending
    }
}

// ── मृत्योर्मा अमृतं गमय ── 死から不死へ

static DEATHS: AtomicU32 = AtomicU32::new(0);

/// 脈。持ち主がいなくなると止まる。
struct Pulse;

impl Drop for Pulse {
    fn drop(&mut self) {
        DEATHS.fetch_add(1, Ordering::Relaxed);
    }
}

/// 命。死ぬものを、ひとつ掴んでいられる。
struct Life<'a> {
    holding: Option<&'a str>,
    _pulse: Pulse,
}

impl<'a> Life<'a> {
    /// 掴んでいたものを手放す。脈はそのままで、縛りだけが無くなる。
    /// カタ・ウパニシャッド 2.3.14 も、死ぬものが不死になるのは、心に抱えたものを全部手放したときだと言う。
    fn let_go(self) -> Life<'static> {
        Life { holding: None, _pulse: self._pulse }
    }
}

/// मृत्यु(死)。ここを通れるのは Life<'static>、つまり死ぬものを何も掴んでいない命だけ。
struct Mrityu(Option<Box<Life<'static>>>);

impl Future for Mrityu {
    /// अमृत(不死)。持ち主はもういないのに、プログラムが続くかぎり、いつでも会える。
    type Output = &'static Life<'static>;

    fn poll(mut self: Pin<&mut Self>, _: &mut Context) -> Poll<&'static Life<'static>> {
        let life = self.0.take().expect("もう着いている");
        // 持ち主が、命そのものを手放す。
        // 不死にするのは、この安全な一行でできる。取り上げて死なせるほうには unsafe が要る。
        Poll::Ready(Box::leak(life))
    }
}

/// 死を呼んで、そのあいだに止まった脈の数を返す。
fn deaths_during(call: impl FnOnce()) -> u32 {
    let before = DEATHS.load(Ordering::Relaxed);
    call();
    DEATHS.load(Ordering::Relaxed) - before
}

// ── शान्तिः शान्तिः शान्तिः ── 静けさ

/// 祈りの本文にはなく、唱え終わりに足される言葉。
/// 三回言うのは、騒ぎの元が三つ(天、まわり、自分)あるからだと言われている。
///
/// 揺れの大きさ。騒ぎの元はどれも同じ強さで、勝手に右(+1)か左(-1)へ押してくることにする。
/// 押し方の組み合わせを全部数えて、二乗の平均の平方根を取る。
fn trembling(sources: &[&str]) -> f64 {
    let ways = 1u32 << sources.len();
    let squares: i32 = (0..ways)
        .map(|way| {
            let pushed: i32 = (0..sources.len()).map(|i| if way >> i & 1 == 1 { 1 } else { -1 }).sum();
            pushed * pushed
        })
        .sum();
    (squares as f64 / ways as f64).sqrt()
}

fn main() {
    println!("गमय(行かせよ)");
    let traveller = Delver { depth: 0, bottom: 5_000_000_000 };
    println!("  導かれないと  {}層", traveller.depth);
    let start = Instant::now();
    println!("  導かれると    {}層({:.0}秒)", gamaya(traveller), start.elapsed().as_secs_f64());

    println!("\nअसतो मा सद्गमय(偽りから真実へ)");
    for claim in [-7.3f32, 0.0, 1e30] {
        let (there, steps) = gamaya(Asat { claim, steps: 0 });
        println!("  {claim:?} → {steps}歩で {there}");
    }
    let perfect_lie = (-1.0 / PHI) as f32;
    let (there, steps) = gamaya(Asat { claim: perfect_lie, steps: 0 });
    println!("  {perfect_lie} → {steps}歩。{there} のまま動かない");
    let (there, steps) = gamaya(Asat { claim: perfect_lie as f64, steps: 0 });
    println!("  同じ嘘を f64 で言わせる → {steps}歩で {there}");
    if env::args().any(|a| a == "all") {
        every_lie();
    }

    println!("\nतमसो मा ज्योतिर्गमय(闇から光へ)");
    println!("  一回の手渡しが成功する | 明かりが残る | 計算では");
    let mut lot = Lot(SEED);
    for chance in [0.45, 0.55, 1.0 / PHI, 0.75, 0.9] {
        let remained = (0..TRIES).filter(|_| gamaya(Tamas { lamps: 1, chance, lot: &mut lot })).count();
        let exact = (1.0 - ((1.0 - chance) / chance).powi(2)).max(0.0);
        println!("  {:.1} % | {:.1} % | {:.1} %", 100.0 * chance, 100.0 * remained as f64 / TRIES as f64, 100.0 * exact);
    }

    println!("\nमृत्योर्मा अमृतं गमय(死から不死へ)");
    let body = String::from("体"); // いつか死ぬもの
    let me = Life { holding: Some(&body), _pulse: Pulse };
    println!("  {}を掴んでいる。このままでは、不死への道を通れない", me.holding.unwrap_or("何も"));
    // gamaya(Mrityu(Some(Box::new(Life { holding: Some(&body), _pulse: Pulse })))); // error[E0597]: `body` does not live long enough
    let amrita = gamaya(Mrityu(Some(Box::new(me.let_go()))));
    println!("  手放したら、通れた");

    println!("मृत्यो मृत्यो(死よ、死よ)");
    let mortal = Life { holding: None, _pulse: Pulse };
    let died = deaths_during(|| drop(mortal));
    // drop(mortal); // error[E0382]: use of moved value: `mortal`
    println!("  死ぬもの    一度呼ぶと、{died}回死ぬ。もう死んでいるので、二度目は呼べない");
    #[allow(dropping_references)] // 外すとコンパイラが「何も起きない(does nothing)」と教えてくれる
    let died = deaths_during(|| {
        drop(amrita);
        drop(amrita);
    });
    println!("  死なないもの  二度呼んでも、死んだ回数は{died}。まだ会える(掴んでいるもの:{})", amrita.holding.unwrap_or("なし"));

    println!("\nशान्तिः शान्तिः शान्तिः");
    let mut sources = vec!["天からの騒ぎ", "まわりからの騒ぎ", "自分の中の騒ぎ"];
    let whole = trembling(&sources);
    println!("  揺れ 100 %");
    while !sources.is_empty() {
        let hushed = sources.remove(0);
        println!("  {hushed}が静まる → 揺れ {:.0} %", 100.0 * trembling(&sources) / whole);
    }
}

// Adapter for this experiment. No precomputed target is passed to Asat.
pub(super) fn generate() -> (f64, u32) {
    gamaya(Asat { claim: 1.0_f64, steps: 0 })
}
