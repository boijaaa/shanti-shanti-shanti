//! 一人で降りる歌の次は、みんなで登る歌。
//! breach は、壁の破れ目。ここでは、つないだ手が途切れた所のこと。
//!
//! 夜は14段。7つの試練が、順番に2周する。仲間は7人で、一人がひとつずつ試練を知っている。
//! 知っている試練では傷つかない。それ以外では、くじで決めていた頃の descent.rs と同じ50%で体が1減る。
//! 体は一人8。
//! まったく同じ傷を受けながら、三通りに登る。
//!   一人ずつ    … 倒れた人は、そこまで。ほかの人は登り続ける
//!   手をつなぐ  … 段ごとに全員がそろうまで、誰も次へ進まない。倒れる人は、黙って倒れる
//!   声を出す    … 手をつないだうえで、倒れるときに声が出る。いちばん余裕のある人が体を1分ける
//!
//! 動かし方:  rustc -O breach.rs && ./breach
//! 種は固定してあるので、何度動かしても同じ数字が出る。NIGHT を変えると別の夜になる。

use std::sync::atomic::{AtomicU32, AtomicUsize, Ordering::SeqCst};
use std::sync::{Arc, Barrier};
use std::thread;
use std::time::{Duration, Instant};

const FRIENDS: usize = 7;
const STEPS: usize = 14;
const BODY: u32 = 8;
const FRAILTY: f64 = 0.5;

/// くわしく見る夜。
const NIGHT: u64 = 0;
/// 数える夜。
const NIGHTS: u64 = 100_000;
/// 誰も動かなくなってから、あきらめるまで。
const PATIENCE: Duration = Duration::from_secs(3);

#[derive(Clone, Copy)]
enum Trial {
    Fire,
    Blizzard,
    Thunder,
    Tempest,
    Boulders,
    Darkness,
    Brightness,
}

impl Trial {
    const ALL: [Trial; FRIENDS] = [
        Trial::Fire,
        Trial::Blizzard,
        Trial::Thunder,
        Trial::Tempest,
        Trial::Boulders,
        Trial::Darkness,
        Trial::Brightness,
    ];

    /// その試練を受ける腕。match の枝を、Rust では arm(腕)と呼ぶ。
    /// 一本でも欠けると、登り始める前にコンパイラが止める。
    ///   error[E0004]: non-exhaustive patterns: `Trial::Darkness` not covered
    fn arm(self) -> &'static str {
        match self {
            Trial::Fire => "火",
            Trial::Blizzard => "氷",
            Trial::Thunder => "雷",
            Trial::Tempest => "風",
            Trial::Boulders => "岩",
            Trial::Darkness => "闇",
            Trial::Brightness => "光",
        }
    }
}

/// その夜、その段で、その人が傷つくか。夜が同じなら、どの登り方でも同じ傷になる。
fn wounded(night: u64, friend: usize, step: usize) -> bool {
    if step % FRIENDS == friend {
        return false; // 知っている試練
    }
    let place = night * (STEPS * FRIENDS) as u64 + (step * FRIENDS + friend) as u64 + 1;
    let mut z = place.wrapping_mul(0x9E37_79B9_7F4A_7C15);
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^= z >> 31;
    ((z >> 11) as f64 / (1u64 << 53) as f64) < FRAILTY
}

/// 倒れた人(残り0)に、いちばん余裕のある人が1分ける。
/// 分けたら自分が倒れる人しかいなければ、もう分けられない(None)。
fn share(mut left: [u32; FRIENDS]) -> Option<[u32; FRIENDS]> {
    while let Some(fallen) = (0..FRIENDS).find(|&f| left[f] == 0) {
        let strongest = (0..FRIENDS).max_by_key(|&f| left[f]).unwrap();
        if left[strongest] < 2 {
            return None;
        }
        left[strongest] -= 1;
        left[fallen] += 1;
    }
    Some(left)
}

/// みんなで持っているもの。最後の一人が手を離すまで、消えない(Arc)。
struct Camp {
    /// つないだ手。7人そろうまで、誰も先へ行けない。
    hands: Barrier,
    /// 一人ずつの残り。本人が伝えたことしか、ほかの人には分からない。
    heard: [AtomicU32; FRIENDS],
    /// 全員そろって越えた段。
    step: AtomicUsize,
    cries: AtomicUsize,
}

impl Camp {
    /// 7人そろうのを待ち、全員の残りを聞いて、分け合ったあとの自分の分を返す。
    /// 全員が同じことを聞いて、同じ計算をする。だから、指図する人はいらない。
    fn gather(&self, me: usize) -> Option<u32> {
        self.hands.wait();
        let heard = std::array::from_fn(|f| self.heard[f].load(SeqCst));
        self.hands.wait();
        share(heard).map(|left| left[me])
    }
}

/// 体。尽きて落ちるときに、声が出る。descent.rs の「体が落ちる」と同じ仕組み(Drop)。
/// 違うのは、聞く人がいること。
struct Body {
    left: u32,
    owner: usize,
    listeners: Option<Arc<Camp>>,
}

impl Drop for Body {
    fn drop(&mut self) {
        if self.left > 0 {
            return; // 尽きていない体は、声を出さない
        }
        if let Some(camp) = &self.listeners {
            camp.heard[self.owner].store(0, SeqCst);
            camp.cries.fetch_add(1, SeqCst);
        }
    }
}

/// 一人分の登り方。7人が、同時にこれを走る。
fn climb(me: usize, night: u64, camp: Arc<Camp>, voice: bool) {
    let stand = |left| Body { left, owner: me, listeners: if voice { Some(camp.clone()) } else { None } };
    let mut body = stand(BODY);
    for step in 0..STEPS {
        body.left -= wounded(night, me, step) as u32;
        if body.left == 0 {
            drop(body); // 体が落ちる。聞く人がいれば、ここで声が届く
            if !voice {
                return; // 誰も気づかない。ほかの6人は、この手を待ち続ける
            }
        } else {
            camp.heard[me].store(body.left, SeqCst);
        }
        match camp.gather(me) {
            Some(left) => body = stand(left),
            None => return, // もう誰も分けられない。全員で、ここまでにする
        }
        camp.step.fetch_max(step + 1, SeqCst);
    }
}

/// 7人で並んで登る。返すのは、全員で越えた段、まだ待っている人数、声の回数。
fn march(night: u64, voice: bool) -> (usize, usize, usize) {
    let camp = Arc::new(Camp {
        hands: Barrier::new(FRIENDS),
        heard: std::array::from_fn(|_| AtomicU32::new(BODY)),
        step: AtomicUsize::new(0),
        cries: AtomicUsize::new(0),
    });
    let friends: Vec<_> = (0..FRIENDS)
        .map(|me| {
            let camp = camp.clone();
            thread::spawn(move || climb(me, night, camp, voice))
        })
        .collect();
    let (mut last, mut since) = (0, Instant::now());
    loop {
        let waiting = friends.iter().filter(|f| !f.is_finished()).count();
        let step = camp.step.load(SeqCst);
        if step != last {
            last = step;
            since = Instant::now();
        }
        if waiting == 0 || since.elapsed() > PATIENCE {
            return (step, waiting, camp.cries.load(SeqCst));
        }
        thread::sleep(Duration::from_millis(1));
    }
}

/// 一人ずつ登って、夜明けに着いた人数。
fn alone(night: u64) -> usize {
    let wounds = |f| (0..STEPS).filter(|&s| wounded(night, f, s)).count();
    (0..FRIENDS).filter(|&f| wounds(f) < BODY as usize).count()
}

/// 声を出しながら登る夜を、数字だけで追う。段ごとの(分け合う前, 分け合ったあと)。
fn together(night: u64) -> Vec<([u32; FRIENDS], [u32; FRIENDS])> {
    let mut left = [BODY; FRIENDS];
    let mut record = Vec::new();
    for step in 0..STEPS {
        for f in 0..FRIENDS {
            left[f] -= wounded(night, f, step) as u32;
        }
        let before = left;
        match share(before) {
            Some(after) => left = after,
            None => break,
        }
        record.push((before, left));
    }
    record
}

fn watch(night: u64) {
    let names = |pick: &dyn Fn(usize) -> bool| -> String {
        (0..FRIENDS).filter(|&f| pick(f)).map(|f| Trial::ALL[f].arm()).collect::<Vec<_>>().join("と")
    };
    println!("ある夜。声を出しながら登る7人の、段ごとの体");
    println!("  段 試練  {}", Trial::ALL.iter().map(|t| t.arm()).collect::<Vec<_>>().join(" "));
    for (step, (before, after)) in together(night).iter().enumerate() {
        let row: Vec<String> = after.iter().map(|b| format!("{b:>2}")).collect();
        print!("  {:>2}  {}   {}", step + 1, Trial::ALL[step % FRIENDS].arm(), row.join(" "));
        let fallen = names(&|f| before[f] == 0);
        if fallen.is_empty() {
            println!();
        } else {
            println!("  {fallen}の声 → {}が分ける", names(&|f| after[f] < before[f]));
        }
    }

    println!("\n同じ夜、同じ傷で");
    println!("  一人ずつ    着いたのは{}人", alone(night));
    for (label, voice) in [("手をつなぐ", false), ("声を出す  ", true)] {
        let (step, waiting, cries) = march(night, voice);
        print!("  {label}  ");
        if waiting > 0 {
            println!("{step}段で止まった。{waiting}人が待ったまま、{}秒たっても動かない", PATIENCE.as_secs());
        } else if step == STEPS {
            println!("声が{cries}回。7人そろって夜明けに着いた");
        } else {
            println!("声が{cries}回。{step}段で、全員が尽きた");
        }
    }
}

fn count_nights() {
    let (mut arrived, mut all, mut voiced, mut cries) = (0, 0, 0, 0);
    for night in 0..NIGHTS {
        let a = alone(night);
        arrived += a;
        all += (a == FRIENDS) as usize;
        let record = together(night);
        voiced += (record.len() == STEPS) as usize;
        cries += record.iter().map(|(before, _)| before.iter().filter(|&&b| b == 0).count()).sum::<usize>();
    }
    let per = |n: usize| n as f64 / NIGHTS as f64;
    println!("\n{NIGHTS}の夜で(全員そろって着いた夜 / 着いた人数の平均)");
    println!("  一人ずつ    {:.1}%  {:.1}人", 100.0 * per(all), per(arrived));
    println!("  手をつなぐ  {:.1}%  {:.1}人", 100.0 * per(all), per(all * FRIENDS));
    println!("  声を出す    {:.1}%  {:.1}人(声は一晩に平均{:.1}回)", 100.0 * per(voiced), per(voiced * FRIENDS), per(cries));
}

fn main() {
    watch(NIGHT);
    count_nights();
}
