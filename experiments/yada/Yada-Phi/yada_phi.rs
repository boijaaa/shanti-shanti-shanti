//! Yada with the golden-ratio wave used by descent.rs.
//! rustc --edition=2021 -O yada_phi.rs -o run_phi
use std::f64::consts::PI;
use std::collections::BTreeSet;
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

const PHI:f64=1.618_033_988_749_895;
const H:usize=1024;
const PHASES:usize=256;
const SEARCH_PHASES:usize=16;
const MODES:[&str;8]=["both","alternating","golden","reversed","shuffled","sqrt2","gamaya","ratio"];
const MAPS:[&str;2]=["lr","update_center"];
const PLACES:[&[usize];5]=[&[128],&[32],&[224],&[61,195],&[0,70,201]];

fn wave(j:usize,mode:&str)->[bool;H] {
    let u=(j as f64+0.5)/PHASES as f64;
    if mode=="gamaya" {
        // The controller takes only its starting phase and an initial ratio of 1.
        let mut v=u;
        let mut x=1.0_f64;
        return std::array::from_fn(|_| {
            x=1.0+1.0/x;
            v+=1.0/x;
            (PI*v).cos().abs().powf(1.0/x)>0.8
        });
    }
    let mut phase=u*PI/PHI;
    let mut v=u;
    let mut flags=std::array::from_fn(|i|{
        phase+=PI/(PHI*PHI);
        let high=(phase*PHI).cos().abs().powf(1.0/PHI)>0.8;
        match mode {
            "both"=>true,
            "alternating"=>(j+i)%2==0,
            "golden" | "shuffled"=>high,
            "reversed"=>!high,
            "sqrt2"=>(PI*(u+(i+1) as f64*(2.0_f64.sqrt()-1.0))).cos().abs().powf(1.0/PHI)>0.8,
            "ratio"=>{
                let old=v.floor();
                v+=1.0/PHI;
                v.floor()>old
            },
            _=>unreachable!()
        }
    });
    if mode=="shuffled" {
        let mut rng=Rng(BASE ^ ((j as u64+1)*101));
        // Preserve high counts separately in each 256-step block.
        for block in flags.chunks_mut(256) {rng.shuffle(block);}
    }
    flags
}
fn action(high:bool,map:usize)->u8 {
    match (map,high) {(0,true)=>1,(0,false)=>2,(_,true)=>3,(_,false)=>0}
}

#[derive(Default)]
struct Trial {
    sum:u32, first:usize, ontime:bool, late:bool, n256:u16, n512:u16, n1024:u16
}
fn rollout(rule:u8,line:bool,actions:&[u8;H],seed:&[usize],mut trace:Option<&mut Vec<u16>>)->Trial {
    let mut x=State::start(seed);
    let mut q=Trial{ontime:true,late:true,..Trial::default()};
    for (i,&a) in actions.iter().enumerate() {
        x=x.step(rule,line,a);
        let n=x.size();
        let t=i+1;
        if let Some(ref mut vec)=trace {vec.push(n);}
        if t<=512 {q.sum+=n as u32;}
        if t==256 {q.n256=n;}
        if t==512 {q.n512=n;}
        if t==1024 {q.n1024=n;}
        if n==257 && q.first==0 {q.first=t;}
        if t>=257 {q.ontime &= n==257;}
        if t>=513 {q.late &= n==257;}
    }
    q
}
fn totals(rows:&[[Learned;6]],rules:&[u8])->([[u64;256];6],[[u64;256];6]) {
    let mut count=[[0;256];6];
    let mut identity=[[0;256];6];
    let mut f=file("fits","condition,run,rule,words");
    for (i,row) in rows.iter().enumerate(){
        for (j,x) in row.iter().enumerate() {
            assert!(rules.contains(&x.r));
            count[j][x.r as usize]+=1;
            identity[j][x.r as usize]+=x.words as u64;
            writeln!(f,"{},{i},{},{}",(b'A'+j as u8) as char,x.r,x.words as u8).unwrap();
        }
    }
    (count,identity)
}
fn pilot(rules:&[u8],count:&[[u64;256];6],identity:&[[u64;256];6]) {
    let mut cases=file("cases","mode,map,world,phase,rule,sum512,first,full257,full513,n256,n512,n1024,layouts");
    let mut summary=file("summary","mode,map,world,condition,dose,n,full257,full513,layouts_words,average512,mean256,mean512,mean1024,full257_all_phases,full513_all_phases");
    let mut trace=file("trace","mode,map,world,phase,rule,counts_after_each_step");
    let mut plans=file("plans","mode,phase,high256,high512,high1024,bits");
    for mode in MODES {
        let waves:Vec<_>=(0..PHASES).map(|j|wave(j,mode)).collect();
        for (j,bits) in waves.iter().enumerate() {
            let high=|n:usize|bits[..n].iter().filter(|&&b|b).count();
            let s:String=bits.iter().map(|&b|if b{'1'}else{'0'}).collect();
            writeln!(plans,"{mode},{j},{},{},{},{s}",high(256),high(512),high(1024)).unwrap();
        }
        for (k,map) in MAPS.into_iter().enumerate(){
            if mode=="both" && k==0 {continue;}
            for (line,world) in [(false,"ring"),(true,"line")] {
                let mut acc=[[0u64;9];6];
                for &r in rules {
                    let mut a=[0u64;7];
                    for (j,bits) in waves.iter().enumerate() {
                        let actions=bits.map(|b|action(b,k));
                        let mut ns=Vec::new();
                        let detailed=j==0 && matches!(r,54|126|254);
                        let q=rollout(r,line,&actions,PLACES[0],if detailed{Some(&mut ns)}else{None});
                        if detailed {
                            let values=ns.iter().map(|n|n.to_string()).collect::<Vec<_>>().join(" ");
                            writeln!(trace,"{mode},{map},{world},{j},{r},{values}").unwrap();
                        }
                        let layouts=PLACES[1..].iter().all(|seed|rollout(r,line,&actions,seed,None).late);
                        writeln!(cases,"{mode},{map},{world},{j},{r},{},{},{},{},{},{},{},{}",
                            q.sum,q.first,q.ontime as u8,q.late as u8,q.n256,q.n512,q.n1024,layouts as u8).unwrap();
                        let buf=[q.ontime as u64,q.late as u64,layouts as u64,q.sum as u64,q.n256 as u64,q.n512 as u64,q.n1024 as u64];
                        for (slot,x) in a.iter_mut().zip(buf) {*slot+=x;}
                    }
                    for c in 0..6 {
                        let n=count[c][r as usize];
                        let words=identity[c][r as usize];
                        for b in 0..7 {acc[c][b]+=a[b]*if b==2 {words}else{n};}
                        acc[c][7]+=u64::from(a[0]==PHASES as u64)*n;
                        acc[c][8]+=u64::from(a[1]==PHASES as u64)*n;
                    }
                }
                for (i,z) in acc.iter().enumerate() {
                    let n=(RUNS*PHASES) as u64;
                    let avg=|k:usize|z[k] as f64/n as f64;
                    writeln!(summary,"{mode},{map},{world},{},{},{n},{},{},{},{:.9},{:.9},{:.9},{:.9},{},{}",
                        (b'A'+i as u8) as char,DOSES[i],z[0],z[1],z[2],avg(3)/512.,avg(4),avg(5),avg(6),z[7],z[8]).unwrap();
                }
            }
        }
    }
}

// Blind score surface: no golden constant in the grid, threshold, or loss.
// The off-grid reference is evaluated after the 513 regularly spaced rates.
fn scan(rules:&[u8],count:&[[u64;256];6]) {
    let mut out=file("scan","map,world,index,alpha,condition,score,mean");
    let mut sub=file("scan_rules","map,world,index,alpha,rule,score");
    for i in 512..=1025 {
        let alpha=if i==1025 {1.0/PHI} else {i as f64/1024.0};
        let plans:Vec<[bool;512]>=(0..SEARCH_PHASES).map(|j|{
            let phase=(j as f64+0.5)/SEARCH_PHASES as f64 + 0.000137;
            std::array::from_fn(|t|{
                let u=(phase+(t+1) as f64*alpha).fract();
                u<0.25 || u>0.75
            })
        }).collect();
        for (k,map) in MAPS.into_iter().enumerate(){
            for (line,world) in [(false,"ring"),(true,"line")] {
                let mut acc=[0u64;6];
                for &r in rules {
                    let mut score=0u64;
                    for plan in &plans {
                        let mut x=State::start(&[128]);
                        for &b in plan {
                            x=x.step(r,line,action(b,k));
                            score+=x.size() as u64;
                        }
                    }
                    writeln!(sub,"{map},{world},{i},{alpha:.16},{r},{score}").unwrap();
                    for c in 0..6 {acc[c]+=score*count[c][r as usize];}
                }
                for (c,q) in acc.into_iter().enumerate(){
                    writeln!(out,"{map},{world},{i},{alpha:.16},{},{q},{:.9}",
                             (b'A'+c as u8) as char,q as f64/(RUNS*SEARCH_PHASES*512) as f64).unwrap();
                }
            }
        }
    }
}
fn main(){
    fs::create_dir_all("results").unwrap();
    let rows:Vec<_>=(0..RUNS).map(original).collect();
    let rules=rows.iter().flatten().map(|x|x.r).collect::<BTreeSet<_>>().into_iter().collect::<Vec<_>>();
    let (count,identity)=totals(&rows,&rules);
    pilot(&rules,&count,&identity);
    println!("{} phase starts, {} rules, A-F complete",PHASES,rules.len());
    scan(&rules,&count);
    println!("513 rates plus one off-grid reference complete");
}
