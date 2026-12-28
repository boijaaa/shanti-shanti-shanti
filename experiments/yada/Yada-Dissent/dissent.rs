// Extension to the original Yada learner. All decisions use mark and fit in yada.rs.
use super::*;
type Orders = [[u8;16];8];
type Policies = [u8;2];
const START:u64=0xd1342543de82ef95;
fn stream(id:usize, channel:u64)->Rng {
    Rng(BASE.wrapping_add((id as u64).wrapping_mul(START))
        .wrapping_add(channel.wrapping_mul(0x8cb92baa4c3242b5)))
}
fn orders(r:&mut Rng)->Orders {
    std::array::from_fn(|_| {
        let mut p=std::array::from_fn(|j| j as u8+2);
        r.shuffle(&mut p); p
    })
}
fn encode(m:&Machine)->u64 { u64::from_be_bytes(m.word) }
fn retained(m:&Machine)->bool { (0..=255u8).all(|x| m.predict(x)==x) }
fn teach(m:&Machine, question:&Demo)->Demo {
    let old=question.old;
    let x=question.x;
    // Neither of the reference answers produced by the question generator is used.
    Demo{x,y:m.predict(x),old,new:std::array::from_fn(|i| mark(m.rule,window(&old,i)))}
}
#[derive(Clone,Copy,Default)]
struct Record { input:u8, output:u8 }
type Block=[Record;K];
// Encode one judgment at site 1. At all other sites opposite labels give
// exactly zero net vote even when the same context occurs multiple times.
// The factor of 2 at site 1 leaves both sign and tie behavior unchanged.
fn learn(samples:&[Block],order:&Orders)->u8 {
    let mut batch=Vec::with_capacity(2*K*samples.len());
    let mut votes=[0i32;8];
    for r in samples.iter().flatten() {
        let q=r.input;
        votes[q as usize]+=2*r.output as i32-1;
        let mut old=[0;K];
        old[0]=q>>2;
        old[1]=(q>>1)&1;
        old[2]=q&1;
        for dummy in [0u8,1] {
            let mut new=[dummy;K];
            new[1]=r.output;
            batch.push(Demo{x:0,y:0,old,new});
        }
    }
    let a=fit(&batch,order).rule;
    for q in 0..8 { assert_eq!(mark(a,q),(votes[q as usize]>0) as u8); }
    a
}
struct Board{
    // Only the first generation learns from outcomes.
    first:[Block;16], queries:[[u8;K];16], perm:[[usize;K];16],
}
fn board(id:usize,g:usize)->Board {
    let mut r=stream(id,10+g as u64);
    let blank=[0;256];
    let reference=examples(&mut r,&blank);
    let first=std::array::from_fn(|j| std::array::from_fn(|i| {
        let y=reference[j].new[i];
        let fault=[0,4,2,1][r.uniform(4)];
        Record{input:(7*y)^fault,output:y}
    }));
    let queries=std::array::from_fn(|_|std::array::from_fn(|_| r.uniform(8) as u8));
    let perm=std::array::from_fn(|_| {
        let mut p=std::array::from_fn(|i|i); r.shuffle(&mut p); p
    });
    Board{first,queries,perm}
}
fn learn_pair(board:&Board,prev:Option<Policies>,k:usize,orders:&Orders)->[Policies;3] {
    let mut policies=[[0;2];3];
    for w in 0..2 {
        let mut normal=Vec::new();
        let mut obey=Vec::new();
        let mut shuffled=Vec::new();
        for j in 0..k {
            let b:Block=std::array::from_fn(|i| match prev {
                None => { let mut a=board.first[j][i]; a.input^=w as u8; a }
                Some(parent) => {
                    let input=board.queries[j][i];
                    Record{input,output:mark(parent[w],input)}
                }
            });
            normal.push(b);
            obey.push(std::array::from_fn(|i| Record{input:b[i].input,output:b[i].input>>2}));
            shuffled.push(std::array::from_fn(|i|
                Record{input:b[i].input,output:b[board.perm[j][i]].output}));
        }
        for (p,s) in [normal,obey,shuffled].iter().enumerate(){
            policies[p][w]=learn(s,orders);
        }
    }
    policies
}
fn score(p:Policies)->bool {
    for y in 0..2 {
        for w in 0..2 {
            for mask in [0u8,4,2,1] {
                if mark(p[w],(7*y)^mask^(w as u8))!=y {return false}
            }
        }
    }
    true
}
// Replay the 8 actual neighborhood decisions of parent and child, before
// cutting their link permanently. No scores or post-test states enter teaching.
fn direct(parent:&Machine,child:&Machine,policy:Policies)->[usize;6] {
    let mut s=[0;6];
    for c in 0..8 {
        let target=(c!=0) as u8;
        let teach=mark(parent.rule,c);
        let own=mark(child.rule,c);
        for w in 0..2 {
            let q=(teach<<2)|(own<<1)|(target^w as u8);
            for (j,mask) in [0,4,2,1,6].iter().enumerate() {
                s[j]+=(mark(policy[w],q^mask)==target) as usize;
            }
            if teach!=target && own!=target && mark(policy[w],q)==target {s[5]+=1}
        }
    }
    s
}
#[path="recheck.rs"] mod recheck;
pub fn run(){
    fs::create_dir_all("results").unwrap();
    recheck::extra_test();
    let mut f=file("lineage","condition,dose,run,generation,rule,features,base,native_bad,native_fixed,judge0,judge1,obey0,obey1,shuffle0,shuffle1");
    let mut summary=file("summary","condition,dose,generation,n,base,judge,both,linked,judge_linked,obey,shuffle,raw_flawed,raw_repaired");
    let mut probes=file("probes","condition,dose,generation,run,normal16,advice_fault16,own_fault16,check_fault16,dual_fault16,natural_corrected");
    let mut counts=[[[0usize;9];3];6];
    let perfect=Machine{rule:254,word:std::array::from_fn(|i| 2+2*i as u8)};
    for id in 0..RUNS {
        let mut r=stream(id,0);
        let mut words:[u8;256]=std::array::from_fn(|i| i as u8);
        r.shuffle(&mut words);
        let first=examples(&mut r,&words);
        let o1=orders(&mut r);
        let material:[([Demo;16],Orders);3]=std::array::from_fn(|g| {
            if g==0 {return (first,o1)}
            let mut z=stream(id,g as u64);
            let mut rotated=words;
            rotated.rotate_left(16*g);
            (examples(&mut z,&rotated),orders(&mut z))
        });
        let boards:[Board;3]=std::array::from_fn(|g|board(id,g));
        for (ix,k) in DOSES.into_iter().enumerate(){
            let name=(b'A'+ix as u8) as char;
            let mut parent=perfect.clone();
            let mut prev=None;
            let (mut linked,mut j_linked)=(true,true);
            for g in 0..3 {
                let (prompts,o)=&material[g];
                let demos:Vec<Demo>=prompts[..k].iter().map(|d|teach(&parent,d)).collect();
                let child=fit(&demos,o);
                let base=child.rule==254 && retained(&child);
                let bad=parent.rule^254;
                let fixed=bad & !(child.rule^254);
                assert_eq!(child.rule & !parent.rule,0);
                let [p,b,s]=learn_pair(&boards[g],prev,k,o);
                let j=score(p);
                let duo=base && j;
                linked &=duo; j_linked &=j;
                let trials=direct(&parent,&child,p);
                if child.rule==254 && parent.rule==254 {
                    assert_eq!(j,trials[..4]==[16;4]);
                    if j {assert_eq!(trials[4],0);}
                }
                let a=[base,j,duo,linked,j_linked,score(b),score(s),bad!=0,fixed!=0];
                for (dst,ok) in counts[ix][g].iter_mut().zip(a){*dst+=ok as usize}
                writeln!(f,"{name},{k},{id},{},{},{:016x},{},{},{},{},{},{},{},{},{}",
                    g+1,child.rule,encode(&child),base as u8,bad.count_ones(),fixed.count_ones(),
                    p[0],p[1],b[0],b[1],s[0],s[1]).unwrap();
                writeln!(probes,"{name},{k},{},{id},{},{},{},{},{},{}",g+1,trials[0],trials[1],trials[2],trials[3],trials[4],trials[5]).unwrap();
                parent=child;
                prev=Some(p);
            }
        }
    }
    for (ix,k) in DOSES.into_iter().enumerate(){
        let name=(b'A'+ix as u8) as char;
        for g in 0..3 {
            let values=counts[ix][g].iter().map(usize::to_string).collect::<Vec<_>>().join(",");
            writeln!(summary,"{name},{k},{},{RUNS},{values}",g+1).unwrap();
            println!("{name}, G{}: {values}",g+1);
        }
    }
}
