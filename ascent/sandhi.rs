//! सन्धि(sandhi、連声)。となり合った語が、触れた所で音を変えて、くっつく。
//!
//! 語をばらばらに渡すと、
//!   1. 触れた所の音を変えて、つなぐ        ज्योतिस् + गमय → ज्योतिर्गमय
//!   2. 母音までをひとかたまりに切り分ける  ज्यो|ति|र्ग|म|य
//!   3. 書く順と読む順がずれる所を見つける  ति は ि が先、र्ग は र が後
//!   4. カタカナで読む                      ジョーティルガマヤ
//!
//! 動かし方:  rustc -O sandhi.rs && ./sandhi
//! 好きな語で:  ./sandhi तमसस् मा ज्योतिस् गमय
//! 祈りを何語でもつなぐ:  ./sandhi deep 5000000000
//! 止めるまでつなぐ:      ./sandhi deep
//! 持ち方を変えてつなぐ:  ./sandhi wait 70000   (前の語を待たせる)
//!                        ./sandhi keep         (つないだ文を全部抱える。メモリの上限を決めて動かすこと)
//!
//! 入れてあるのは、よく出る決まりだけ。例外(両数の語尾など)や、語の中の連声は扱わない。
//! 最後の ः は स् として受け取る(पुनः のように、もとが र् の語は पुनर् と書いて渡す)。

use std::env;
use std::hint::black_box;
use std::time::Instant;

/// 音。文字ではなく、聞こえる順に並べる。क は「k」と「a」の二つの音になる。
#[derive(Clone, Copy, PartialEq)]
enum Sound {
    Vowel(char),
    Consonant(char),
    /// ं  鼻に抜ける音
    Anusvara,
    /// ः  息だけの音
    Visarga,
    /// ऽ  消えた「ア」の跡。読まない
    Avagraha,
}

use Sound::*;

/// 母音。(ひとりで立つ形, 子音に付く印)。「ア」は子音に初めから入っているので、印がない。
const VOWELS: [(char, Option<char>); 11] = [
    ('अ', None),
    ('आ', Some('ा')),
    ('इ', Some('ि')),
    ('ई', Some('ी')),
    ('उ', Some('ु')),
    ('ऊ', Some('ू')),
    ('ऋ', Some('ृ')),
    ('ए', Some('े')),
    ('ऐ', Some('ै')),
    ('ओ', Some('ो')),
    ('औ', Some('ौ')),
];
/// 「母音なし」の印。
const VIRAMA: char = '\u{94D}';

const NASALS: &str = "ङञणनम";
/// 声の出る子音。スやトは、これに触れると引っぱられて声が出る。
const VOICED: &str = "गघङजझञडढणदधनबभमयरलवह";

/// 文字を、聞こえる順の音にほどく。
fn hear(text: &str) -> Vec<Sound> {
    let mut sounds = Vec::new();
    let mut letters = text.chars().peekable();
    while let Some(letter) = letters.next() {
        if VOWELS.iter().any(|v| v.0 == letter) {
            sounds.push(Vowel(letter));
        } else if ('क'..='ह').contains(&letter) {
            sounds.push(Consonant(letter));
            let next = letters.peek().copied();
            if next == Some(VIRAMA) {
                letters.next();
            } else if let Some(v) = VOWELS.iter().find(|v| next.is_some() && v.1 == next) {
                letters.next();
                sounds.push(Vowel(v.0));
            } else {
                sounds.push(Vowel('अ')); // 何も付いていなければ「ア」
            }
        } else {
            match letter {
                'ं' => sounds.push(Anusvara),
                'ः' => sounds.push(Visarga),
                'ऽ' => sounds.push(Avagraha),
                _ => panic!("読めない文字: {:?}", letter),
            }
        }
    }
    // 語の終わりの形を、変わる前の形に戻しておく。
    match sounds.last() {
        Some(Visarga) => *sounds.last_mut().unwrap() = Consonant('स'),
        Some(Anusvara) => *sounds.last_mut().unwrap() = Consonant('म'),
        _ => {}
    }
    sounds
}

/// 音を、文字に書く。
fn write(sounds: &[Sound]) -> String {
    let mut text = String::new();
    for (i, sound) in sounds.iter().enumerate() {
        match *sound {
            Consonant(c) => {
                text.push(c);
                if !matches!(sounds.get(i + 1), Some(Vowel(_))) {
                    text.push(VIRAMA);
                }
            }
            Vowel(v) if i > 0 && matches!(sounds[i - 1], Consonant(_)) => {
                text.extend(VOWELS.iter().find(|x| x.0 == v).unwrap().1);
            }
            Vowel(v) => text.push(v),
            Anusvara => text.push('ं'),
            Visarga => text.push('ः'),
            Avagraha => text.push('ऽ'),
        }
    }
    text
}

fn long(v: char) -> char {
    match v {
        'अ' => 'आ',
        'इ' => 'ई',
        'उ' => 'ऊ',
        other => other,
    }
}

/// 二つの語が触れる。どちらの端も変わることがあるので、両方を &mut で借りる。
/// くっつけて書くなら true、あいだを空けて書くなら false を返す。
fn touch(left: &mut Vec<Sound>, right: &mut [Sound]) -> bool {
    let end = left.len() - 1;
    let before = if end > 0 { Some(left[end - 1]) } else { None };
    let voiced = match right[0] {
        Vowel(_) => true,
        Consonant(c) => VOICED.contains(c),
        _ => false,
    };

    match (left[end], right[0]) {
        // ── 終わりが ス ──
        // アス + ア → オー。右の「ア」は消えて、跡(ऽ)だけ残る
        (Consonant('स'), Vowel('अ')) if before == Some(Vowel('अ')) => {
            left.pop();
            left[end - 1] = Vowel('ओ');
            right[0] = Avagraha;
            true
        }
        // アス + 声の出る子音 → オー     असतस् मा → असतो मा
        (Consonant('स'), Consonant(_)) if voiced && before == Some(Vowel('अ')) => {
            left.pop();
            left[end - 1] = Vowel('ओ');
            false
        }
        // アス + ほかの母音、アース + 声の出る音 → スが消える     कामास् ये → कामा ये
        (Consonant('स'), _) if voiced && matches!(before, Some(Vowel('अ' | 'आ'))) => {
            left.pop();
            false
        }
        // ルは二つ続けて言えないので、前の母音をのばして消える
        (Consonant('स'), Consonant('र')) => {
            left.pop();
            if let Some(Vowel(v)) = before {
                left[end - 1] = Vowel(long(v));
            }
            false
        }
        // そのほかの母音のあとの ス + 声の出る音 → ル     ज्योतिस् गमय → ज्योतिर्गमय
        (Consonant('स'), _) if voiced => {
            left[end] = Consonant('र');
            true
        }
        // 声の出ない子音には、口の形を合わせる     बुद्धिस् च → बुद्धिश्च
        (Consonant('स'), Consonant('च' | 'छ')) => {
            left[end] = Consonant('श');
            true
        }
        (Consonant('स'), Consonant('ट' | 'ठ')) => {
            left[end] = Consonant('ष');
            true
        }
        (Consonant('स'), Consonant('त' | 'थ')) => true,
        (Consonant('स'), _) => {
            left[end] = Visarga;
            false
        }

        // ── 終わりが ト ──     सत् गमय → सद्गमय
        (Consonant('त'), next) => {
            left[end] = Consonant(match next {
                Consonant('च' | 'छ' | 'श') => 'च',
                Consonant('ज' | 'झ') => 'ज',
                Consonant('ट' | 'ठ') => 'ट',
                Consonant('ड' | 'ढ') => 'ड',
                Consonant('ल') => 'ल',
                Consonant(c) if NASALS.contains(c) => 'न',
                _ if voiced => 'द',
                _ => 'त',
            });
            match next {
                Consonant('श') => right[0] = Consonant('छ'),
                Consonant('ह') => right[0] = Consonant('ध'),
                _ => {}
            }
            true
        }

        // ── 終わりが ム ──     अमृतम् गमय → अमृतं गमय
        (Consonant('म'), Consonant(_)) => {
            left[end] = Anusvara;
            false
        }
        (Consonant(_), _) => true,

        // ── 母音と母音 ── とけ合って、ひとつになる     मा अमृतम् → मामृतम्
        (Vowel(a), Vowel(b)) => {
            let melted = match (a, b) {
                ('अ' | 'आ', 'अ' | 'आ') => 'आ',
                ('अ' | 'आ', 'इ' | 'ई') => 'ए',
                ('अ' | 'आ', 'उ' | 'ऊ') => 'ओ',
                ('अ' | 'आ', 'ए' | 'ऐ') => 'ऐ',
                ('अ' | 'आ', 'ओ' | 'औ') => 'औ',
                ('इ' | 'ई', 'इ' | 'ई') => 'ई',
                ('उ' | 'ऊ', 'उ' | 'ऊ') => 'ऊ',
                // 「ア」が消えて、跡だけ残る     ये अस्य → येऽस्य
                ('ए' | 'ओ', 'अ') => {
                    right[0] = Avagraha;
                    return true;
                }
                // 母音が子音に変わって、次の母音に席をゆずる     भवति अत्र → भवत्यत्र
                ('इ' | 'ई', _) => {
                    left[end] = Consonant('य');
                    return true;
                }
                ('उ' | 'ऊ', _) => {
                    left[end] = Consonant('व');
                    return true;
                }
                ('ऋ', _) => {
                    left[end] = Consonant('र');
                    return true;
                }
                ('अ' | 'आ', _) => {
                    left[end] = Vowel('अ');
                    left.push(Consonant('र'));
                    // 右の ऋ は、ここへ移った。あとで取り除けるように跡に変える
                    right[0] = Avagraha;
                    return true;
                }
                ('ए' | 'ओ', _) => {
                    left[end] = Vowel('अ');
                    return false;
                }
                ('ऐ', _) => {
                    left[end] = Vowel('आ');
                    return false;
                }
                _ => {
                    left[end] = Vowel('आ');
                    left.push(Consonant('व'));
                    return true;
                }
            };
            left.pop();
            right[0] = Vowel(melted);
            true
        }
        _ => false,
    }
}

/// 語を順につないで、続けて書く形にする。渡した語は、ここで使い切られる。
/// つないだあとの形だけを見ても、もとの語は一つに決まらない。だから元に戻す関数は無い。
fn join(words: Vec<Vec<Sound>>) -> Vec<Vec<Sound>> {
    let mut written: Vec<Vec<Sound>> = Vec::new();
    for mut word in words {
        let together = match written.last_mut() {
            Some(left) => {
                let melting_r = matches!((left.last(), word[0]), (Some(Vowel('अ' | 'आ')), Vowel('ऋ')));
                let together = touch(left, &mut word);
                if melting_r {
                    word.remove(0);
                }
                together
            }
            None => false,
        };
        if together {
            written.last_mut().unwrap().append(&mut word);
        } else {
            written.push(word);
        }
    }
    // 息をつく所では、スもルも息だけになる。
    if let Some(last) = written.last_mut().and_then(|w| w.last_mut()) {
        if matches!(last, Consonant('स' | 'र')) {
            *last = Visarga;
        }
    }
    written
}

/// 母音までを、ひとかたまりにする。
fn clusters(word: &[Sound]) -> Vec<Vec<Sound>> {
    let mut all: Vec<Vec<Sound>> = Vec::new();
    let mut open = false; // まだ母音が来ていない
    for &sound in word {
        match sound {
            Consonant(_) | Vowel(_) if !open => all.push(vec![sound]),
            _ if all.is_empty() => all.push(vec![sound]),
            _ => all.last_mut().unwrap().push(sound),
        }
        open = matches!(sound, Consonant(_));
    }
    all
}

/// 左から見たときの並び。読む順と同じなら None。
/// 「イ」の印は左へ、かたまりの頭の र् は右上へ動く。
fn drawn(cluster: &[Sound]) -> Option<Vec<String>> {
    let hook = cluster.len() > 1 && cluster[0] == Consonant('र') && matches!(cluster[1], Consonant(_));
    let left_i = cluster[0] != Vowel('इ') && cluster.contains(&Vowel('इ'));
    if !hook && !left_i {
        return None;
    }
    let mut seen: Vec<String> = Vec::new();
    if left_i {
        seen.push("ि".into());
    }
    for sound in &cluster[hook as usize..] {
        match *sound {
            Consonant(c) => seen.push(c.to_string()),
            Vowel('अ') | Vowel('इ') => {}
            Vowel(v) => seen.extend(VOWELS.iter().find(|x| x.0 == v).unwrap().1.map(String::from)),
            _ => seen.push(write(&[*sound])),
        }
    }
    if hook {
        let at = if cluster.last() == Some(&Avagraha) { seen.len() - 1 } else { seen.len() };
        seen.insert(at, "र्(上のかぎ)".into());
    }
    Some(seen)
}

/// 子音の行。ア・イ・ウ・エ・オと、母音なしのとき。
fn row(c: char) -> [&'static str; 6] {
    match c {
        'क' | 'ख' => ["カ", "キ", "ク", "ケ", "コ", "ク"],
        'ग' | 'घ' => ["ガ", "ギ", "グ", "ゲ", "ゴ", "グ"],
        'च' | 'छ' => ["チャ", "チ", "チュ", "チェ", "チョ", "チュ"],
        'ज' | 'झ' => ["ジャ", "ジ", "ジュ", "ジェ", "ジョ", "ジュ"],
        'ट' | 'ठ' | 'त' | 'थ' => ["タ", "ティ", "トゥ", "テ", "ト", "ト"],
        'ड' | 'ढ' | 'द' | 'ध' => ["ダ", "ディ", "ドゥ", "デ", "ド", "ド"],
        'ञ' => ["ニャ", "ニ", "ニュ", "ニェ", "ニョ", "ン"],
        'ङ' | 'ण' | 'न' => ["ナ", "ニ", "ヌ", "ネ", "ノ", "ン"],
        'प' | 'फ' => ["パ", "ピ", "プ", "ペ", "ポ", "プ"],
        'ब' | 'भ' => ["バ", "ビ", "ブ", "ベ", "ボ", "ブ"],
        'म' => ["マ", "ミ", "ム", "メ", "モ", "ム"],
        'य' => ["ヤ", "イ", "ユ", "イェ", "ヨ", "イ"],
        'र' | 'ल' => ["ラ", "リ", "ル", "レ", "ロ", "ル"],
        'व' => ["ヴァ", "ヴィ", "ヴ", "ヴェ", "ヴォ", "ヴ"],
        'श' | 'ष' => ["シャ", "シ", "シュ", "シェ", "ショ", "シュ"],
        'स' => ["サ", "シ", "ス", "セ", "ソ", "ス"],
        _ => ["ハ", "ヒ", "フ", "ヘ", "ホ", "フ"],
    }
}

/// カタカナで読む。近い音で写すだけなので、細かい違い(त と ट など)は消える。
fn kana(word: &[Sound]) -> String {
    const STOPS: [&str; 5] = ["कखगघ", "चछजझ", "टठडढ", "तथदध", "पफबभ"];
    let mut read = String::new();
    let mut i = 0;
    let mut last_column = 0;
    while i < word.len() {
        let column = |v: char| match v {
            'अ' | 'आ' | 'ऐ' | 'औ' => 0,
            'इ' | 'ई' | 'ऋ' => 1,
            'उ' | 'ऊ' => 2,
            'ए' => 3,
            _ => 4,
        };
        let tail = |v: char| match v {
            'ऐ' => "イ",
            'औ' => "ウ",
            'अ' | 'इ' | 'उ' | 'ऋ' => "",
            _ => "ー",
        };
        match (word[i], word.get(i + 1).copied()) {
            // チャ・ジャ・シャの行は、ヤ行をのみこむ
            (Consonant('च' | 'ज' | 'श'), Some(Consonant('य'))) if matches!(word.get(i + 2), Some(Vowel(_))) => {
                if let (Consonant(c), Vowel(v)) = (word[i], word[i + 2]) {
                    last_column = column(v);
                    read += row(c)[last_column];
                    read += tail(v);
                }
                i += 2;
            }
            (Consonant(c), Some(Vowel('ऋ'))) => {
                last_column = 1;
                read += row(c)[5];
                read += "リ";
                i += 1;
            }
            (Consonant(c), Some(Vowel(v))) => {
                last_column = column(v);
                read += row(c)[last_column];
                read += tail(v);
                i += 1;
            }
            (Consonant('त' | 'थ'), Some(Consonant('य'))) => read += "ティ",
            (Consonant(a), Some(Consonant(b))) if STOPS.iter().any(|s| s.contains(a) && s.contains(b)) => read += "ッ",
            (Consonant(c), _) => read += row(c)[5],
            (Vowel('ऋ'), _) => {
                last_column = 1;
                read += "リ";
            }
            (Vowel(v), _) => {
                last_column = column(v);
                read += ["ア", "イ", "ウ", "エ", "オ"][last_column];
                read += tail(v);
            }
            (Anusvara, _) => read += "ン",
            (Visarga, _) => read += ["ハ", "ヒ", "フ", "ヘ", "ホ"][last_column],
            (Avagraha, _) => {}
        }
        i += 1;
    }
    read
}

fn convert(words: &[&str]) -> String {
    println!("{}", words.join(" + "));
    let written = join(words.iter().map(|w| hear(w)).collect());
    let line = written.iter().map(|w| write(w)).collect::<Vec<_>>().join(" ");
    println!("  つなぐ  {line}");
    let cut = |w: &Vec<Sound>| clusters(w).iter().map(|c| write(c)).collect::<Vec<_>>().join("|");
    println!("  切る    {}", written.iter().map(cut).collect::<Vec<_>>().join("  "));
    println!("  読む    {}", written.iter().map(|w| kana(w)).collect::<Vec<_>>().join(" "));
    for cluster in written.iter().flat_map(|w| clusters(w)) {
        if let Some(seen) = drawn(&cluster) {
            println!("  ずれ    {} は「{}」と読むけれど、左から {}", write(&cluster), kana(&cluster), seen.join(" "));
        }
    }
    line
}

/// ばらした語と、ウパニシャッドの本に書かれている形。変換した形がこれと同じになれば、決まりが合っている。
/// 三つ目は मृत्योर्मा अमृतं と切って書かれることもある。決まりどおりにつなぐと、मा の「アー」と अ がとけ合う。
const TEXTS: [(&str, &str); 8] = [
    ("असतस् मा सत् गमय", "असतो मा सद्गमय"),
    ("तमसस् मा ज्योतिस् गमय", "तमसो मा ज्योतिर्गमय"),
    ("मृत्योस् मा अमृतम् गमय", "मृत्योर्मामृतं गमय"),
    ("यदा पञ्च अवतिष्ठन्ते ज्ञानानि मनसा सह", "यदा पञ्चावतिष्ठन्ते ज्ञानानि मनसा सह"),
    ("बुद्धिस् च न विचेष्टते ताम् आहुस् परमाम् गतिम्", "बुद्धिश्च न विचेष्टते तामाहुः परमां गतिम्"),
    ("यदा सर्वे प्रमुच्यन्ते कामास् ये अस्य हृदि श्रितास्", "यदा सर्वे प्रमुच्यन्ते कामा येऽस्य हृदि श्रिताः"),
    ("अथ मर्त्यस् अमृतस् भवति अत्र ब्रह्म समश्नुते", "अथ मर्त्योऽमृतो भवत्यत्र ब्रह्म समश्नुते"),
    ("शान्तिस् शान्तिस् शान्तिस्", "शान्तिः शान्तिः शान्तिः"),
];

/// 祈りの三行。gamaya.rs と同じもの。
const PRAYER: &str = "असतस् मा सत् गमय तमसस् मा ज्योतिस् गमय मृत्योस् मा अमृतम् गमय";

/// 祈りをくり返して、つないだ語の数を層と数える。いま持っている語と、ここまでの音の数を返す。
///
/// 連声で変わるのは、触れた所の音だけ。つなぎ終わった語は、この先に何が来ても変わらない。
/// だから、つなぎ終わった語から手放して、次に触れるのを待つ一語だけを持って行く。
fn walk(bottom: Option<u64>, aloud: bool) -> (String, u128) {
    let words: Vec<Vec<Sound>> = PRAYER.split(' ').map(hear).collect();
    let start = Instant::now();
    let mut held = words[0].clone();
    let mut next = Vec::with_capacity(32);
    let (mut depth, mut sounds, mut turn) = (1u64, 0u128, 0);
    while Some(depth) != bottom {
        turn = if turn + 1 == words.len() { 0 } else { turn + 1 };
        next.clear();
        next.extend_from_slice(&words[turn]);
        touch(&mut held, &mut next);
        sounds += black_box(&held).len() as u128; // ここで手放す
        std::mem::swap(&mut held, &mut next);
        depth += 1;
        if aloud && depth % 1_000_000_000 == 0 {
            println!("  {}億層 {:.0}秒", depth / 100_000_000, start.elapsed().as_secs_f64());
        }
    }
    let length = held.len() as u128;
    (write(&held), sounds + length)
}

/// 歩かずに言い当てる。祈りは12語で一周するので、2層目から先は、持っている語も12層ごとに同じになる。
/// 1層目だけは違う。前に何もない अ は最初の一回だけで、二周目からは गमय の「ア」ととけ合って आ になる。
fn foretell(bottom: u64) -> (String, u128) {
    if bottom < 25 {
        return walk(Some(bottom), false);
    }
    let near = 13 + (bottom - 13) % 12;
    let (held, sounds) = walk(Some(near), false);
    let round = walk(Some(near + 12), false).1 - sounds;
    (held, sounds + round * ((bottom - near) / 12) as u128)
}

fn deep(bottom: Option<u64>) {
    let Some(bottom) = bottom else {
        println!("止めるまで、つなぎ続ける(Ctrl+C で止まる)");
        walk(None, true);
        return;
    };
    let foretold = foretell(bottom);
    println!("歩く前の予想  持っている語 {}、音の数 {}", foretold.0, foretold.1);
    let arrived = walk(Some(bottom), true);
    println!("{bottom}層に着いた  持っている語 {}、音の数 {}", arrived.0, arrived.1);
    println!("{}", if arrived == foretold { "予想と同じ" } else { "予想と違う" });
}

/// 前の語を待たせたまま、次の語へ行く。先が全部終わってから、自分の音を数えて帰る。
/// walk と同じ決まりでつなぐので、数は同じになる。深いと、待っている語でメモリが埋まって潰れる。
fn wait(depth: u64, bottom: u64, words: &[Vec<Sound>], mut held: Vec<Sound>) -> u128 {
    if depth == bottom {
        return held.len() as u128;
    }
    let mut next = words[(depth % words.len() as u64) as usize].clone();
    touch(&mut held, &mut next);
    let ahead = wait(depth + 1, bottom, words, next);
    ahead + held.len() as u128
}

/// つなぎ終わった語も手放さずに、全部抱えて行く。メモリが尽きるまで続ける。
fn keep(words: &[Vec<Sound>]) {
    let mut line = vec![words[0].clone()];
    loop {
        let mut next = words[line.len() % words.len()].clone();
        touch(line.last_mut().unwrap(), &mut next);
        line.push(next);
        if line.len() % 1_000_000 == 0 {
            println!("  抱えている語 {}", line.len());
        }
    }
}

fn main() {
    let given: Vec<String> = env::args().skip(1).collect();
    if given.first().map_or(false, |a| a == "deep") {
        deep(given.get(1).map(|n| n.parse().ok().filter(|&n| n > 0).expect("層の数は、1以上の整数で")));
        return;
    }
    let prayer: Vec<Vec<Sound>> = PRAYER.split(' ').map(hear).collect();
    if given.first().map_or(false, |a| a == "wait") {
        let bottom: u64 = given.get(1).and_then(|n| n.parse().ok()).filter(|&n| n > 0).expect("層の数を、1以上の整数で");
        println!("{bottom}層に着いた  音の数 {}", wait(1, bottom, &prayer, prayer[0].clone()));
        return;
    }
    if given.first().map_or(false, |a| a == "keep") {
        keep(&prayer);
    }
    if !given.is_empty() {
        convert(&given.iter().map(|w| w.as_str()).collect::<Vec<_>>());
        return;
    }
    let mut same = 0;
    for (words, book) in TEXTS {
        let line = convert(&words.split(' ').collect::<Vec<_>>());
        if line == book {
            same += 1;
        } else {
            println!("  本では  {book}");
        }
        println!();
    }
    println!("本と同じ形になった文 {same}/{}", TEXTS.len());
}
