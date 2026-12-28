//! Yada: Can a feedback policy acquire oscillation from occupancy alone?
//! rustc --edition=2021 -O yada_emergence.rs -o study
//! Seven comparison methods share identical training prefixes, rules and policy draws.
use std::collections::{BTreeMap, BTreeSet};
use std::fs::{self, File};
use std::io::{BufWriter, Write};

const K: usize = 13;
const RUNS: usize = 4096;
const BASE: u64 = 20261228;
const DOSES: [usize; 6] = [0, 1, 2, 4, 8, 16];

type Out = BufWriter<File>;

fn file(name: &str, header: &str) -> Out {
    let mut f =
        BufWriter::new(File::create(format!("results/{name}.csv")).unwrap());
    writeln!(f, "{header}").unwrap();
    f
}

struct Rng(u64);

impl Rng {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }

    fn uniform(&mut self, n: usize) -> usize {
        let n = n as u64;
        let cut = n.wrapping_neg() % n;
        loop {
            let a = self.next();
            if a >= cut {
                return (a % n) as usize;
            }
        }
    }

    fn shuffle<T>(&mut self, x: &mut [T]) {
        for i in (1..x.len()).rev() { x.swap(i, self.uniform(i + 1)) }
    }
}

fn window<const S: usize>(old: &[u8; S], j: usize) -> u8 {
    (old[(j + S - 1) % S] << 2) | (old[j] << 1) | old[(j + 1) % S]
}
#[derive(Clone, Copy, Default)]
struct Demo {
    x: u8,
    y: u8,
    old: [u8; K],
    new: [u8; K],
}

fn examples(r: &mut Rng, words: &[u8; 256]) -> [Demo; 16] {
    std::array::from_fn(|j| {
        let n = 1 + r.uniform(5);
        let mut old = [0u8; K];
        old[..n].fill(1);
        r.shuffle(&mut old);
        let new =
            std::array::from_fn(|i| (window(&old, i) != 0) as u8);
        Demo { x: words[j], y: words[j], old, new }
    })
}
// A hypothesis is a local suffix rule and 8 one-bit maps.
// Features 0 and 1 are constants. The remaining features are literals.
#[derive(Clone)]
struct Machine {
    rule: u8,
    word: [u8; 8],
}

fn feature(f: u8, x: u8) -> u8 {
    if f < 2 { f } else { ((x >> ((f - 2) / 2)) & 1) ^ (f & 1) }
}

impl Machine {
    fn predict(&self, x: u8) -> u8 {
        self.word.iter().enumerate().map(|(j, &f)| feature(f, x) << j).sum()
    }
}

fn fit(v: &[Demo], orders: &[[u8; 16]; 8]) -> Machine {
    let mut votes = [0i32; 8];
    for d in v {
        for i in 0..K {
            votes[window(&d.old, i) as usize] += 2 * (d.new[i] as i32) - 1;
        }
    }
    let rule =
        votes.iter().enumerate().map(|(i, &s)| ((s > 0) as u8) << i).sum();
    let word = std::array::from_fn(|j| {
        [0u8, 1].into_iter()
            .chain(orders[j].iter().copied())
            .min_by_key(|&f| v.iter().filter(|d| feature(f, d.x) != ((d.y >> j) & 1)).count())
            .unwrap()
    });
    Machine { rule, word }
}

const POOL: usize = 8192;
const TRIES: usize = 64;
const H: usize = 1024;
const NAMES: [&str; 7] = ["original","fixed","random","peak","sum","sum_no_priority","late_only"];
type Policy = [u8;13];

// Each policy's first action and twelve responses are sampled independently.
// 0 = centre only, 1 = left+centre, 2 = centre+right, 3 = all.
fn pool() -> Vec<Policy> {
    let mut g = Rng(BASE ^ 0x78a2db67);
    let mut ans = vec![[3;13], [0;13], [1;13], [2;13]];
    for _ in 0..POOL {
        ans.push(std::array::from_fn(|_| g.uniform(4) as u8));
    }
    ans
}
fn code(p: &Policy) -> String { p.iter().map(|&s|(b'0'+s) as char).collect() }
fn proposals(run: usize) -> [usize; TRIES] {
    let mut rng=Rng((run as u64).wrapping_mul(0x9e3779b97f4a7c15)^0x55efa189);
    let mut a = [0; TRIES];
    for i in 0..TRIES {
        loop {
            let v = 4 + rng.uniform(POOL);
            if !a[..i].contains(&v) { a[i] = v; break; }
        }
    }
    a
}

// Bit i represents site i, packed as 128+128+1. Outside the line is zero.
// Only rules from the actual training sample occur; all have 000 -> 0.
#[derive(Clone,Copy,Default,PartialEq,Eq)]
struct State(u128,u128,u128);
impl State {
    fn start(positions: &[usize]) -> Self {
        let mut w=[0u128;3];
        for i in positions { w[i/128] |= 1 << (i%128); }
        State(w[0],w[1],w[2])
    }
    fn size(self) -> u16 { (self.0.count_ones()+self.1.count_ones()+self.2.count_ones()) as u16 }
    fn step(self,r:u8,line:bool,a:u8) -> Self {
        let State(x,y,z)=self;
        let (l0,l1,l2)=if a & 1 == 0 {(0,0,0)}
            else {((x<<1)|if line {0} else {z}, (y<<1)|(x>>127), y>>127)};
        let (r0,r1,r2)=if a & 2 == 0 {(0,0,0)}
            else {((x>>1)|(y<<127), (y>>1)|(z<<127), if line {0} else {x&1})};
        let f=|l:u128,c:u128,b:u128| -> u128 {
            let mut out=0;
            if r&2!=0   {out |= !l & !c & b;}
            if r&4!=0   {out |= !l & c & !b;}
            if r&8!=0   {out |= !l & c & b;}
            if r&16!=0  {out |= l & !c & !b;}
            if r&32!=0  {out |= l & !c & b;}
            if r&64!=0  {out |= l & c & !b;}
            if r&128!=0 {out |= l & c & b;}
            out
        };
        State(f(l0,x,r0),f(l1,y,r1),f(l2,z,r2)&1)
    }
}
fn next_index(a:u8,n:u16,m:u16)->usize {
    1 + 3*a as usize + if m < n {0} else if m == n {1} else {2}
}
fn period<T: Eq>(v: &[T])->usize {
    if v.iter().all(|x| x==&v[0]) { return 0; }
    (2..=16).find(|&p|v[p..] == v[..v.len()-p]).unwrap_or(0)
}

#[derive(Clone,Copy,Default)]
struct Score { sum:u32, peak:u16, late:u32 }
fn score(r:u8,line:bool,p:&Policy)->Score {
    let mut state=State::start(&[128]);
    let mut n=1;
    let mut idx=0;
    let mut result=Score{sum:0,peak:1,late:0};
    for i in 1..=512 {
        let a=p[idx];
        state=state.step(r,line,a);
        let m=state.size();
        result.sum+=m as u32;
        if i>256 {result.late+=m as u32;}
        result.peak=result.peak.max(m);
        idx=next_index(a,n,m);
        n=m;
    }
    result
}

#[derive(Clone,Copy,Default)]
struct Results {
    early:usize,late:usize,nearly:usize,nlate:usize,full:bool,
    first:usize, late_n:u16, final_n:u16,
    at32:u16,at768:u16, switch32:bool, switch768:bool,
    transfer:bool, best32:u32, best768:u32, chosen32:u32, chosen768:u32,
    early_lr:bool, late_lr:bool, stable_state:bool,
}
fn freeze_choices(mut start: State, r:u8,line:bool, a:u8)->(u32,bool){
    let mut total=0;
    let mut full=true;
    for i in 1..=256 {
        start=start.step(r,line,a);
        let count=start.size();
        total+=count as u32;
        // Mid-growth counterfactual must be full for its final 32 updates.
        if i>224 { full &= count==257; }
    }
    (total,full)
}
fn counterfactual(x:State,r:u8,line:bool)->(u32,bool) {
    let mut best=0;
    let mut success=false;
    for a in 0..4 {
        let (s,b)=freeze_choices(x,r,line,a);
        best=best.max(s);
        success |= b;
    }
    (best,success)
}
fn retest(r:u8,line:bool,p:&Policy,pos:&[usize])->bool{
    let mut x=State::start(pos);
    let mut idx=0;
    for i in 1..=H {
        let n=x.size();
        let a=p[idx];
        x=x.step(r,line,a);
        let m=x.size();
        idx=next_index(a,n,m);
        if i>=513 && m!=257 {return false;}
    }
    true
}

fn validate(r:u8,line:bool,p:&Policy,expected:Score)->Results {
    let mut action=[0u8;H+1];
    let mut sizes=[0u16;H+1];
    let mut s=State::start(&[128]);
    let mut idx=0;
    sizes[0]=1;
    let mut out=Results{ stable_state:true,..Default::default() };
    // Reset and replay, with no further changes to the controller.
    for t in 1..=H {
        let old=s;
        action[t]=p[idx];
        s=s.step(r,line,action[t]);
        sizes[t]=s.size();
        idx=next_index(action[t],sizes[t-1],sizes[t]);
        if t>768 {out.stable_state &= old==s;}
        if t==32 {
            out.at32=sizes[t];
            (out.best32,out.switch32)=counterfactual(s,r,line);
        }
        if t==768 {
            out.at768=sizes[t];
            (out.best768,out.switch768)=counterfactual(s,r,line);
        }
        if out.first==0 && sizes[t]==257 {out.first=t;}
    }
    let total=|a,b| sizes[a..=b].iter().map(|&v|v as u32).sum::<u32>();
    assert_eq!(total(1,512),expected.sum);
    assert_eq!(total(257,512),expected.late);
    assert_eq!(sizes[..=512].iter().max().copied(),Some(expected.peak));
    out.chosen32=total(33,288);
    out.chosen768=total(769,1024);
    out.early=period(&action[33..=128]);
    out.late=period(&action[769..]);
    out.nearly=period(&sizes[33..=128]);
    out.nlate=period(&sizes[769..]);
    out.early_lr=out.early==2 && matches!((action[33],action[34]),(1,2)|(2,1));
    out.late_lr=out.late==2 && matches!((action[769],action[770]),(1,2)|(2,1));
    out.full=sizes[257..].iter().all(|&x|x==257);
    out.late_n=*sizes[769..].iter().min().unwrap();
    out.final_n=sizes[H];
    out.transfer=[&[32usize][..], &[224][..], &[61,195][..], &[0,70,201][..]]
        .iter().all(|pos|retest(r,line,p,pos));
    out
}

#[derive(Clone,Copy)]
struct Learned {r:u8, words:bool}
fn original(run:usize)->[Learned;6] {
    let mut rng=Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95)));
    let mut words:[u8;256]=std::array::from_fn(|i|i as u8);
    rng.shuffle(&mut words);
    let data=examples(&mut rng,&words);
    let orders=std::array::from_fn(|_|{
        let mut a=std::array::from_fn(|j|j as u8+2);rng.shuffle(&mut a);a
    });
    DOSES.map(|k|{
        let a=fit(&data[..k],&orders);
        assert_eq!(a.rule&1,0);
        if k>0 {assert_eq!(a.predict(words[0]),words[0]);}
        Learned{r:a.rule,words:words[16..].iter().all(|&z|a.predict(z)==z)}
    })
}
fn best(indices: impl Iterator<Item=usize>, scores:&[Score], criterion:u8) -> usize {
    let value=|i:usize| match criterion {1=>scores[i].peak as u32,2=>scores[i].late,_=>scores[i].sum};
    indices.reduce(|old,i|if value(i)>value(old) {i} else {old}).unwrap()
}
fn run_world(line:bool, rules:&BTreeSet<u8>, ps:&[Policy], learned:&[[Learned;6]], out:&mut Out,bank:&mut Out) {
    let world=if line {"line"} else {"ring"};
    let mut sets=BTreeMap::new();
    for &r in rules {
        let scores:Vec<Score>=ps.iter().map(|p|score(r,line,p)).collect();
        for (i,q) in scores.iter().enumerate() {
            writeln!(bank,"{world},{r},{i},{},{},{}",q.sum,q.peak,q.late).unwrap();
        }
        let fix=best(0..4,&scores,0);
        sets.insert(r,(scores,fix));
    }
    let mut cache=BTreeMap::new();
    for (run, row) in learned.iter().enumerate() {
        let draws=proposals(run);
        for (ix, &Learned{r,words}) in row.iter().enumerate() {
            let label=(b'A'+ix as u8) as char;
            let (scores,fix)=&sets[&r];
            let modes=[0,*fix,draws[0],best((0..4).chain(draws),scores,1),
                       best((0..4).chain(draws),scores,0),best(draws.into_iter().chain(0..4),scores,0),
                       best((0..4).chain(draws),scores,2)];
            for (name,id) in NAMES.into_iter().zip(modes) {
                let q=scores[id];
                let v=*cache.entry((r,id)).or_insert_with(||validate(r,line,&ps[id],q));
                let gain=q.sum as i32-scores[*fix].sum as i32;
                let values=[
                    v.early,v.late,v.nearly,v.nlate,v.full as usize,v.first,
                    v.late_n as usize,v.final_n as usize,v.at32 as usize,v.at768 as usize,
                    v.switch32 as usize,v.switch768 as usize,v.transfer as usize,
                    (v.transfer && words) as usize, v.best32 as usize,v.best768 as usize,
                    v.chosen32 as usize,v.chosen768 as usize,v.early_lr as usize,
                    v.late_lr as usize,v.stable_state as usize
                ];
                let rest=values.map(|a|a.to_string()).join(",");
                writeln!(out,"{world},{label},{run},{name},{r},{id},{},{},{},{},{gain},{rest}",
                         code(&ps[id]),words as u8,q.sum,q.peak).unwrap();
            }
        }
    }
    println!("{world}: {} selected (rule, controller) pairs",cache.len());
}

fn main() {
    fs::create_dir_all("results").unwrap();
    let ps=pool();
    let mut policies=file("policies","id,policy");
    for (i,p) in ps.iter().enumerate() {writeln!(policies,"{i},{}",code(p)).unwrap();}
    let mut draws=file("draws","run,draws_in_order");
    let learned:Vec<_>=(0..RUNS).map(original).collect();
    let mut rules=BTreeSet::new();
    for (i,row) in learned.iter().enumerate() {
        let entries=proposals(i).map(|j|j.to_string()).join(" ");
        writeln!(draws,"{i},{entries}").unwrap();
        for learned in row { rules.insert(learned.r); }
    }
    let mut out=file("selected","world,condition,run,method,rule,id,policy,words,sum512,peak512,gain_vs_fixed,early,late,nearly,nlate,full,first,late_min,final,at32,at768,any_fixed_full32,any_fixed_full768,layouts,layouts_words,best_sum32,best_sum768,chosen_sum32,chosen_sum768,early_lr,late_lr,stable_state");
    let mut bank=file("bank" ,"world,rule,id,sum512,peak512,late256");
    for line in [false,true] {
        run_world(line,&rules,&ps,&learned,&mut out,&mut bank);
    }
    println!("{} fitted rules, {} policies, {} worlds, {} paired training series.",rules.len(),ps.len(),2,RUNS);
}
