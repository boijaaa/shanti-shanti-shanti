//! Rust には `become`(〜になれ)という言葉が予約されている。まだ実験中で、正式には使えない。
//! 「次の層へ行け」(return)と「次の層の自分になれ」(become)で、潜り方がどう変わるかを見る。
//! homebound と pioneer の違いは、最後の一語だけ。
//!
//! 動かし方:  RUSTC_BOOTSTRAP=1 rustc -O pioneer.rs && ./pioneer
//! RUSTC_BOOTSTRAP=1 は、実験中の機能を開ける裏口(nightly 版の Rust なら要らない)。
//! 遊び用で、仕事のコードには使わない。

#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]

use std::env;
use std::hint::black_box;
use std::process::{Command, Stdio};
use std::time::Instant;

/// その層に立っている自分。
struct Myself {
    depth: u64,
    aloud: bool,
}

impl Myself {
    fn stand(depth: u64, aloud: bool) -> Self {
        if aloud {
            println!("  {depth}層に立つ");
        }
        Myself { depth, aloud }
    }
}

impl Drop for Myself {
    fn drop(&mut self) {
        if self.aloud {
            println!("  {}層の自分を手放す", self.depth);
        }
        black_box(self.depth); // コンパイラに、この一層を飛ばさせない
    }
}

/// 底で火に着く。降りた層の数が、そのまま魂になる。
fn fire(depth: u64, aloud: bool) -> u64 {
    if aloud {
        println!("  火");
    }
    depth
}

/// 帰るつもりの者。次の層へ「行け」と言われ、前の自分は帰りを待って残る。
fn homebound(depth: u64, bottom: u64, aloud: bool) -> u64 {
    let _me = Myself::stand(depth, aloud);
    if depth == bottom {
        return fire(depth, aloud);
    }
    return homebound(depth + 1, bottom, aloud);
}

/// 切り開く者。次の層の自分に「なれ」と言われ、前の自分は残らない。
fn pioneer(depth: u64, bottom: u64, aloud: bool) -> u64 {
    let _me = Myself::stand(depth, aloud);
    if depth == bottom {
        return fire(depth, aloud);
    }
    become pioneer(depth + 1, bottom, aloud);
}

/// 別のプロセスで潜らせる。潰れても、こちらは巻き込まれない。
fn survives(manner: &str, bottom: u64) -> bool {
    Command::new(env::current_exe().unwrap())
        .args([manner, &bottom.to_string()])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .status()
        .unwrap()
        .success()
}

/// 潰れる深さを、1000層の細かさまで挟み撃ちで探す。
/// メモリの上限が無い設定だと潰れないので、LIMIT で切り上げる。
fn deepest(manner: &str) -> Option<u64> {
    const LIMIT: u64 = 4_096_000;
    let (mut safe, mut crushed) = (0, 1_000);
    while survives(manner, crushed) {
        if crushed >= LIMIT {
            return None;
        }
        safe = crushed;
        crushed *= 2;
    }
    while crushed - safe > 1_000 {
        let middle = (safe + crushed) / 2;
        if survives(manner, middle) {
            safe = middle;
        } else {
            crushed = middle;
        }
    }
    Some(safe)
}

/// 無傷の体が振り出しに戻った 4,294,967,296 層(unscathed.rs)より、さらに先。
const FAR_FRONTIER: u64 = 5_000_000_000;

fn main() {
    let args: Vec<String> = env::args().collect();
    if let [_, manner, bottom] = args.as_slice() {
        let bottom = bottom.parse().unwrap();
        let soul = match manner.as_str() {
            "become" => pioneer(1, bottom, false),
            _ => homebound(1, bottom, false),
        };
        println!("{soul}");
        return;
    }

    println!("行け(return)");
    homebound(1, 3, true);
    println!("なれ(become)");
    pioneer(1, 3, true);

    println!("どこまで潜れるか");
    match deepest("return") {
        Some(depth) => println!("  行け:{depth}層あたりで潰れる"),
        None => println!("  行け:この環境では潰れなかった"),
    }
    let start = Instant::now();
    let passed = survives("become", FAR_FRONTIER);
    let end = if passed { "潜って、潰れなかった" } else { "行けずに潰れた" };
    println!("  なれ:{FAR_FRONTIER}層まで{end}({:.0}秒)", start.elapsed().as_secs_f64());
}
