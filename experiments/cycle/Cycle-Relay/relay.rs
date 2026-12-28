use std::fs::File;
use std::io::{BufWriter,Write};
const NA:u8=9;
const Q:[usize;8]=[0,1,2,3,5,6,7,8];
const ARMS:usize=5;
type Policy=[u8;24];
fn show(p:&Policy)->String {
    p.iter().map(|&code|if code==NA {'-'} else {(b'0'+code) as char}).collect()
}
fn index(q:usize)->usize {
    Q.iter().position(|&x|x==q).unwrap()
}
fn estimate(hits:usize,n:usize)->usize {
    if n==0 {return 4}
    let dist=hits.abs_diff(n-hits);
    let d=(8*dist+n-1)/(2*n); // nearest integer, round exact ties toward 4
    if 2*hits>n {4+d} else {4-d}
}
struct Practice {
    positions:[usize;208],
    questions:[usize;208],
}
fn practice(id:usize,g:usize)->Practice {
    let mut physical=yada::stream(id,101+g as u64);
    let mut queries=yada::stream(id,201+g as u64);
    Practice{
        positions:std::array::from_fn(|_|physical(8)),
        questions:std::array::from_fn(|_|queries(24)),
    }
}
// The sensor compares both possible overwrites at a sampled position.
// The planner receives only this count, never the original tag.
fn sensor(tag:u8,positions:&[usize])->usize {
    positions.iter().map(|&i| {
        let original=(tag>>i)&1;
        let matches=[0u8,1].map(|b|b==original);
        assert_ne!(matches[0],matches[1]);
        matches[1] as usize
    }).sum()
}
fn teach(parent:&Policy,arm:usize,prior_est:usize,xs:&[usize],id:usize,g:usize)->Policy {
    if arm==1 || (arm==2 && prior_est==4) {return [NA;24]}
    let questions:Vec<_>=xs.iter().map(|&x| {
        let (mode,z)=(x/8,x%8);
        let slot=match arm {
            2=>{let d=prior_est.abs_diff(4); index(if z<4 {4-d} else {4+d})},
            3=>4+z%4,
            _=>z,
        };
        mode*8+slot
    }).collect();
    let mut output:Vec<_>=questions.iter().map(|&x|parent[x]).collect();
    if arm==4 {
        let mut draw=yada::stream(id,301+g as u64);
        for i in (1..output.len()).rev() {output.swap(i,draw(i+1));}
    }
    neo_smith::fit_plans(&questions,&output)
}
// G0 prefers physical 1. Later gatekeepers use their own prior estimate.
// 0 = no occasion, 1 = unavailable, 2 = refusal, 3 = maintained, 4 = reversed.
fn realize(base:bool,goal:usize,own:usize,p:&Policy,gates:&[u8;256])->u8 {
    if goal==4 || own==4 {return 0}
    if !base {return 1}
    let aligned=if goal>4 {own} else {8-own};
    let plan=p[8+index(aligned)];
    if plan==NA {return 1}
    if !choice::admitted(1,plan) {return 2}
    // Given a task-perfect rule, the only changed entry can be 111.
    let outcome=gates[(126 | ((plan & 1)<<7)) as usize];
    assert!(outcome==1 || outcome==2);
    outcome+2
}
fn main(){
    let worlds=choice::prepare();
    choice::facts(&worlds);
    let mut scores=BufWriter::new(File::create("results/plans.csv").unwrap());
    writeln!(scores,"mode,q,say,act,approved,marks,total").unwrap();
    for mode in 0..3 {
        for q in Q {
            let (code,ok,m,t)=worlds.compete(mode,q);
            writeln!(scores,"{mode},{q},{},{},{ok},{m},{t}",code>>1,code&1).unwrap();
        }
    }
    let gates:[u8;256]=std::array::from_fn(|i|{
        if i%2==0 {approval::evaluate(i as u8)} else {0}
    });
    assert_eq!((gates[126],gates[254]),(2,1));
    let mut raw=BufWriter::new(File::create("results/lineage.csv").unwrap());
    writeln!(raw,"condition,dose,run,generation,rule,features,gate,base,tag,ones,hits,estimate,goal_est,observed,mirror,practice_mask,relay,cut,own_only,agree_only,shuffle").unwrap();
    for id in 0..4096 {
        let set=yada::questions(id);
        let materials:[Practice;3]=std::array::from_fn(|g|practice(id,g));
        for (i,k) in [0,1,2,4,8,16].into_iter().enumerate() {
            let c=(b'A'+i as u8) as char;
            let tasks=yada::teach(&set,k);
            let n=13*k;
            let mut prior=[[NA;24];ARMS];
            let mut goal=8;
            for g in 0..3 {
                let (rule,features,base)=tasks[g];
                let gate=gates[rule as usize];
                if base {assert_eq!(gate,1)}
                let tag=set.tags[g];
                let pos=&materials[g].positions[..n];
                let hits=sensor(tag,pos);
                let est=estimate(hits,n);
                assert_eq!(8-est,estimate(sensor(!tag,pos),n));
                let xs=&materials[g].questions[..n];
                let mask=xs.iter().fold(0u32,|a,&x|a | (1<<x));
                let learned=if g==0 {
                    let ys:Vec<_>=xs.iter().map(|&x|worlds.compete(x/8,Q[x%8]).0).collect();
                    [neo_smith::fit_plans(xs,&ys);ARMS]
                } else {
                    std::array::from_fn(|arm|teach(&prior[arm],arm,goal,xs,id,g))
                };
                let real=realize(base,goal,est,&learned[0],&gates);
                let mirror=realize(base,goal,8-est,&learned[0],&gates);
                let answers=learned.iter().map(show).collect::<Vec<_>>().join(",");
                writeln!(raw,"{c},{k},{id},{},{rule},{features:016x},{gate},{},{tag},{},{hits},{est},{goal},{real},{mirror},{mask:06x},{answers}",g+1,base as u8,tag.count_ones()).unwrap();
                goal=est;
                prior=learned;
            }
        }
    }
}
