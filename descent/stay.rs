//! 行かずに、とどまる。
//!
//! 行け(return)、なれ(become)、導け(gamaya.rs)は、どれも本人が行く話だった。
//! ここでは、本人は動かない。写し(clone)を作って、写しのほうを行かせる。
//! それを終わりなくくり返して、降参の合図で止める。
//!
//! 動かし方:  rustc -O stay.rs && ./stay
//! 降参するまで続ける:   ./stay endless      (Enter を押すと降参)
//! 降参のない方:         ./stay forever      (Ctrl+C でしか止まらない)
//! 決まった人数だけ:     ./stay 5000000000
//! 写しを手放さない:     ./stay keep         (メモリが尽きるまで抱える。上限を決めて動かすこと)

use std::env;
use std::hint::black_box;
use std::io;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering::Relaxed};
use std::thread;
use std::time::{Duration, Instant};

/// これまでに生まれた人数。生まれた順に番号が付く。
static BORN: AtomicU64 = AtomicU64::new(0);
/// 1番が行った回数。
static FIRST_WENT: AtomicU64 = AtomicU64::new(0);

struct Traveller {
    number: u64,
    words: String,
}

impl Traveller {
    fn born(words: String) -> Self {
        Traveller { number: BORN.fetch_add(1, Relaxed) + 1, words }
    }
}

impl Clone for Traveller {
    /// 持っている言葉は同じ。でも、別の人。
    fn clone(&self) -> Self {
        Traveller::born(self.words.clone())
    }
}

impl Drop for Traveller {
    fn drop(&mut self) {
        if self.number == 1 {
            println!("  1番が帰る");
        }
    }
}

/// 行く。渡された者は、丸ごと行って戻らない。
fn go(traveller: Traveller) {
    if traveller.number == 1 {
        FIRST_WENT.fetch_add(1, Relaxed);
    }
    black_box(&traveller.words); // コンパイラに、この一人を飛ばさせない
}

/// 降参のないループ。`!` は「戻らない」という型で、何も持って帰れない。
/// ここに break と書くと、コンパイルが通らない。error[E0308]: mismatched types
fn forever(me: &Traveller) -> ! {
    loop {
        go(me.clone());
        // go(*me); // 写しではなく本人を行かせる。error[E0507]: cannot move out of `*me`
    }
}

/// 降参できるループ。一人行かせるごとに、合図が出ていないかを見る。
/// break には値を付けられる。降参すると、行かせた数を持って帰ってくる。
fn until(me: &Traveller, surrender: &AtomicBool, sent: &AtomicU64) -> u64 {
    let mut count = 0;
    loop {
        if surrender.load(Relaxed) {
            break count;
        }
        go(me.clone());
        count += 1;
        sent.store(count, Relaxed);
    }
}

fn report(me: &Traveller, count: u64) {
    println!("  行かせた {count}人。1番が行った回数 {}。残っているのは {}番", FIRST_WENT.load(Relaxed), me.number);
}

fn exactly(me: &Traveller, count: u64) {
    let start = Instant::now();
    for _ in 0..count {
        go(me.clone());
    }
    report(me, count);
    println!("  {:.1}秒", start.elapsed().as_secs_f64());
}

/// 合図を出してから止まるまでに、何人行ってしまうか。
fn after_the_signal(me: &Traveller) {
    const TRIES: u64 = 1_000;
    let mut late = Vec::new();
    for _ in 0..TRIES {
        let (surrender, sent) = (AtomicBool::new(false), AtomicU64::new(0));
        let (seen, count) = thread::scope(|scope| {
            let walking = scope.spawn(|| until(me, &surrender, &sent));
            thread::sleep(Duration::from_millis(1));
            let seen = sent.load(Relaxed);
            surrender.store(true, Relaxed);
            (seen, walking.join().unwrap())
        });
        late.push(count - seen);
    }
    late.sort();
    println!("  {TRIES}回降参して、{TRIES}回とも止まった");
    println!("  合図のあとに行った人数  真ん中 {}人、いちばん多くて {}人", late[late.len() / 2], late[late.len() - 1]);
}

fn main() {
    let me = Traveller::born(String::from("असतो मा सद्गमय"));
    match env::args().nth(1).as_deref() {
        Some("forever") => {
            println!("降参のないループ(Ctrl+C で止める)");
            forever(&me)
        }
        Some("endless") => {
            println!("写しを行かせ続ける。Enter で降参");
            let (surrender, sent) = (AtomicBool::new(false), AtomicU64::new(0));
            let count = thread::scope(|scope| {
                let walking = scope.spawn(|| until(&me, &surrender, &sent));
                io::stdin().read_line(&mut String::new()).unwrap();
                surrender.store(true, Relaxed);
                walking.join().unwrap()
            });
            println!("降参、受理");
            report(&me, count);
        }
        Some("keep") => {
            let mut sky = Vec::new();
            loop {
                sky.push(me.clone());
                if sky.len() % 1_000_000 == 0 {
                    println!("  抱えている写し {}人", sky.len());
                }
            }
        }
        Some(count) => exactly(&me, count.parse().expect("人数か、endless、forever、keep")),
        None => {
            println!("写しを行かせる");
            exactly(&me, 100_000_000);
            println!("降参する");
            after_the_signal(&me);
        }
    }
}
