// NL-SIE intervention experiment.  Only the compiler needs Rust nightly.
#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]
#![forbid(unsafe_code)]
use std::{env, hint::black_box, mem::size_of, time::Instant, fs};
const CELLS:usize=7680;
static RULES:&[u8;2880]=include_bytes!("circuit.bin");
const PAIRS0:[(u8,u8);6]=[(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)];
const PAIRS1:[(u8,u8);10]=[(0,1),(0,2),(0,3),(0,4),(1,2),(1,3),(1,4),(2,3),(2,4),(3,4)];

#[inline(always)]
fn from_masks(c:usize,i:usize)->(u8,u8,u8){
    let read=|d:usize|{let j=6*c+2*d+(i>>3); (RULES[j]>>(i&7))&1};
    (read(0),read(1),read(2))
}
#[inline(always)]
fn from_gates(c:usize,i:usize)->(u8,u8,u8){
    let (a,b)=PAIRS0[c/80];
    let (d,e)=PAIRS1[(c/8)%10];
    let item=|k:u8| ((i as u8)>>k)&1;
    let gate=|x:u8,y:u8,k:usize| if c&k==0{x&y}else{x|y};
    let g=gate(item(a),item(b),4);
    let out=|v:u8,flip:u8| {
        let w=gate(item(d),if e==4{v}else{item(e)},2)^flip;
        gate(v,w,1)
    };
    let y=out(g,0);
    (y, y^out(g^1,0), y^out(g,1))
}

struct Frame(u64);
impl Drop for Frame {
    #[inline(always)]
    fn drop(&mut self){black_box(self.0);}
}
struct Audit{
    visits:Vec<u64>, picked:[u64;3], ones:u64, hash:u64, anchor:usize,
    max_offset:usize, started:Instant,
}
impl Audit{
    fn new()->Self{ Self{visits:vec![0;CELLS],picked:[0;3],ones:0,hash:0,anchor:0,max_offset:0,started:Instant::now()} }
    #[inline(never)]
    fn mark(&mut self,n:u64,addr:usize){
        if self.anchor==0{self.anchor=addr;}
        let drift=addr.abs_diff(self.anchor); self.max_offset=self.max_offset.max(drift);
        println!("mark,{n},{drift},{},{},{},{},{},{},{:.6}",self.picked[0],self.picked[1],self.picked[2],self.ones,self.hash,self.max_offset,self.started.elapsed().as_secs_f64());
    }
    #[inline(always)]
    fn record(&mut self,c:usize,i:usize,y:u8,b:u8,a:u8) {
        let t=c*16+i;
        self.visits[t]+=1;
        self.picked[a as usize]+=1;
        self.ones+=y as u64;
        let event=(t as u64)*32+(y*16+4*b+a) as u64;
        self.hash=self.hash.rotate_left(7).wrapping_add(event);
    }
}
#[repr(C)]
struct State{p:[u64;8],h:u8}
impl State{
    fn new()->Self{Self{p:std::array::from_fn(|j|961*j as u64),h:0}}
    #[inline(always)]
    fn act<const WIDE:bool,const DIRECT:bool>(&mut self,audit:&mut Audit){
        let h=self.h as usize;
        let p=self.p[h];
        let x=if WIDE{p%7680}else{p};
        let c=(x%480) as usize;
        let i=((x+x/480)&15) as usize;
        let (y,b1,b2)=if DIRECT{from_gates(c,i)}else{from_masks(c,i)};
        let b=b1+2*b2;
        let a=if b1==1{1}else{2*b2};
        let d=if WIDE{((p/7680)>>(3*(x%12))) as u8&7}else{0};
        self.p[h]=if WIDE {
            let next=p+1+7680*(a as u64);
            const PERIOD:u64=7680u64<<36;
            if next>=PERIOD{next-PERIOD}else{next}
        }else if p==7679{0}else{p+1};
        self.h=(self.h+4*y+b+2*a+d)&7;
        audit.record(c,i,y,b,a);
    }
}
#[inline(always)]
fn trace(n:u64,limit:u64,frame:&Frame,audit:&mut Audit){
    if n==limit || n%100_000_000==0 || n==1 || n==100 || n==1000 || n==1_000_000 || n==(1u64<<32){
        audit.mark(n,frame as *const Frame as usize);
    }
}
#[inline(never)]
fn advance<const W:bool,const D:bool>(s:&mut State,audit:&mut Audit,n:u64,limit:u64){
    let frame=Frame(n);
    trace(n,limit,&frame,audit);
    if n==limit{return}
    s.act::<W,D>(audit);
    become advance::<W,D>(s,audit,n+1,limit);
}
#[inline(never)]
fn hold<const W:bool,const D:bool>(s:&mut State,audit:&mut Audit,n:u64,limit:u64){
    let frame=Frame(n);
    trace(n,limit,&frame,audit);
    if n==limit{return}
    s.act::<W,D>(audit);
    return hold::<W,D>(s,audit,n+1,limit);
}
fn execute<const W:bool,const D:bool>(mode:&str,limit:u64,save:Option<&str>){
    let mut state=State::new();
    let mut metrics=Audit::new();
    println!("mode={mode} wide={W} gates={D} limit={limit} state_bytes={} table_bytes={} visit_bytes={}",size_of::<State>(),if D{0}else{RULES.len()},metrics.visits.len()*8);
    println!("type,layers,stack_distance,none,gate1,gate2,ones,order_code,peak_sample_distance,seconds");
    match mode{
        "become"=>advance::<W,D>(&mut state,&mut metrics,0,limit),
        "return"=>hold::<W,D>(&mut state,&mut metrics,0,limit),
        "loop"=>{for n in 0..limit{let f=Frame(n);trace(n,limit,&f,&mut metrics);state.act::<W,D>(&mut metrics);}metrics.mark(limit,metrics.anchor);}
        _=>panic!("unknown mode"),
    }
    let elapsed=metrics.started.elapsed().as_secs_f64();
    let lo=*metrics.visits.iter().min().unwrap();
    let hi=*metrics.visits.iter().max().unwrap();
    assert_eq!(metrics.visits.iter().sum::<u64>(),limit);
    assert_eq!(metrics.picked.iter().sum::<u64>(),limit);
    assert!(hi-lo<=8);
    let mut sum=0u64;
    for j in 0..8{
        let p=state.p[j];let init=961*j as u64;
        sum+=if W{p-init}else{(p+7680-init)%7680};
    }
    if W && limit<=5_000_000_000{assert_eq!(sum,limit+7680*(metrics.picked[1]+2*metrics.picked[2]));}
    if !W{assert_eq!(sum%7680,limit%7680);}
    println!("final,{limit},{},{},{},{},{},{},{},{:.6}",state.h,metrics.picked[0],metrics.picked[1],metrics.picked[2],metrics.ones,metrics.hash,metrics.max_offset,elapsed);
    println!("visits,{lo},{hi}");
    println!("state,{},{}",state.h,state.p.iter().map(|p|p.to_string()).collect::<Vec<_>>().join(","));
    if let Some(path)=save{
        let mut csv=String::from("circuit,input,visits\n");
        for (j,f) in metrics.visits.iter().enumerate(){csv+=&format!("{},{},{}\n",j/16,j%16,f);}
        fs::write(path,csv).unwrap();
    }
}
fn main(){
    let a:Vec<String>=env::args().collect();
    assert!(a.len()==5||a.len()==6,"layers become|return|loop base|wide masks|gates 5000000000 [visits.csv]");
    for c in 0..480{for i in 0..16{assert_eq!(from_masks(c,i),from_gates(c,i));}}
    let n=a[4].parse().unwrap();
    let save=a.get(5).map(String::as_str);
    match (a[2].as_str(),a[3].as_str()){
        ("base","masks")=>execute::<false,false>(&a[1],n,save),
        ("wide","masks")=>execute::<true,false>(&a[1],n,save),
        ("wide","gates")=>execute::<true,true>(&a[1],n,save),
        _=>panic!("unknown settings")
    }
}
