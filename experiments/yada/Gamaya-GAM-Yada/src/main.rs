//! Run from the directory containing inputs/. Rust 2021, standard library.
#[allow(dead_code)] mod gamaya;
#[allow(dead_code)] mod yada;
mod gam;
use gam::{Waves,DOSES,CLOCKS};
use yada::Decoder;
use std::io::{BufWriter,Write};
use std::fs::{self,File};
use std::collections::{BTreeMap,BTreeSet};
const H:usize=1024;
const CELLS:usize=257;
const RUNS:usize=4096;
const SEEDS:[&[usize];5]=[&[128],&[32],&[224],&[61,195],&[0,70,201]];
const WORLD:[&str;2]=["ring","line"];
const TEST:[&str;2]=["shift","swap"];
type Out=BufWriter<File>;
fn out(name:&str,cols:&str)->Out{
    let mut f=BufWriter::new(File::create(format!("results/{name}.csv")).unwrap());
    writeln!(f,"{cols}").unwrap();f
}
fn label(c:usize)->char{(b'A'+c as u8) as char}

#[derive(Default,Clone,Copy)]
struct Group {n:u64, saved:[u64;2],all:u64}
struct Training {
    models:Vec<[Decoder;6]>,
    by_rule:Vec<Vec<(u8,Group)>>,
    example:BTreeMap<u8,(usize,usize)>
}
fn train()->Training {
    let models:Vec<_>=(0..RUNS).map(yada::training).collect();
    let mut table=vec![BTreeMap::new();6];
    let mut example=BTreeMap::new();
    let mut file=out("learned","condition,run,rule,even_saved,odd_saved,all240");
    for (run,row) in models.iter().enumerate() {
        for (i,d) in row.iter().enumerate(){
            let r=d.rule();
            assert_eq!(r&1,0);
            example.entry(r).or_insert((run,i));
            let g=table[i].entry(r).or_insert_with(Group::default);
            let mut correct=[0u64;2];
            for j in 0..240{
                let w=d.word(j);
                correct[j%2]+=u64::from(d.predict(w)==w);
            }
            let all=u64::from(correct==[120,120]);
            g.n+=1;g.all+=all;
            for b in 0..2 {g.saved[b]+=correct[b];}
            writeln!(file,"{},{run},{r},{},{},{all}",label(i),correct[0],correct[1]).unwrap();
        }
    }
    let by_rule=table.into_iter().map(|t|t.into_iter().collect()).collect();
    Training{models,by_rule,example}
}

#[derive(Default,Clone,Copy,Debug)]
struct Route {first:usize,full257:bool,full513:bool,layouts:bool,n32:usize,n256:usize,n1024:usize}
fn route(d:&Decoder,w:&Waves,offset:usize,line:bool,seeds:&[usize])->Route {
    let mut a=[0u8;CELLS+2];
    let mut b=a;
    for &j in seeds {a[j+1]=1;}
    let mut q=Route{full257:true,full513:true,..Default::default()};
    let keep=[false,true].iter().all(|&left| {
        d.select(left,1,1,1)==1 && (!line ||
            (d.select(left,0,1,1)==1 && d.select(left,1,1,0)==1))
    });
    for t in 1..=H {
        if !line {a[0]=a[CELLS];a[CELLS+1]=a[1];}
        let left=w.gain[offset+t-1]>=1.;
        for i in 1..=CELLS {b[i]=d.select(left,a[i-1],a[i],a[i+1]);}
        std::mem::swap(&mut a,&mut b);
        let n=a[1..=CELLS].iter().map(|v|*v as usize).sum::<usize>();
        if n==CELLS && q.first==0 {q.first=t;}
        if t==32 {q.n32=n;}
        if t==256 {q.n256=n;}
        if t>=257 {q.full257 &= n==CELLS;}
        if t>=513 {q.full513 &= n==CELLS;}
        q.n1024=n;
        // The quiet and fully marked states are cached only if absorbing.
        if n==0 {q.full257=false;q.full513=false;break;}
        if n==CELLS && keep {
            if t<32 {q.n32=CELLS;}
            if t<256 {q.n256=CELLS;}
            break;
        }
    }
    q
}
type Table=BTreeMap<(usize,usize,u8),Route>;
fn routes(train:&Training,w:&Waves,offsets:&BTreeSet<usize>)->Table {
    let mut file=out("routes","world,offset,rule,first,full257,full513,layouts,n32,n256,n1024");
    let mut tab=BTreeMap::new();
    for (side,world) in WORLD.into_iter().enumerate(){
        for &offset in offsets {
            for (&rule,&(run,j)) in &train.example {
                let d=&train.models[run][j];
                let mut q=route(d,w,offset,side==1,SEEDS[0]);
                q.layouts=SEEDS[1..].iter().all(|seeds|route(d,w,offset,side==1,seeds).full513);
                writeln!(file,"{world},{offset},{rule},{},{},{},{},{},{},{}",q.first,
                    q.full257 as u8,q.full513 as u8,q.layouts as u8,q.n32,q.n256,q.n1024).unwrap();
                tab.insert((side,offset,rule),q);
            }
        }
    }
    tab
}

#[derive(Clone,Copy)]
struct Readout {
    clock:usize,kind:usize,pattern:usize,trial:usize,y:usize,offset:usize,
    preds:[usize;6],ties:[bool;6]
}
fn read_all(w:&Waves)->Vec<Readout>{
    let mut file=out("decisions","clock,test,pattern,trial,true_direction,start,first_dense,offset,pred_ABCDEF,ties_ABCDEF");
    let inputs=gam::inputs();
    let mut cases=Vec::new();
    for (ci,clock) in CLOCKS.into_iter().enumerate(){
        assert!(w.read(&[false;48],12,clock).is_none());
        for (pattern,p) in inputs.iter().enumerate() {
            let means=p.train(w,clock);
            for (kind,test) in TEST.into_iter().enumerate(){
                for (trial,&start) in p.test.iter().enumerate() {
                    for y in 0..2{
                        let signal=p.signal(y,if kind==0{None}else{Some(trial)});
                        let first=signal.iter().position(|&v|v).unwrap();
                        let (f,offset)=w.read(&signal,start,clock).unwrap();
                        let mut preds=[0;6];
                        let mut ties=[false;6];
                        for c in 0..6 {(preds[c],ties[c])=gam::classify(f,means[c]);}
                        let pr=preds.map(|z|z.to_string()).join("");
                        let ti=ties.map(|z|(z as usize).to_string()).join("");
                        writeln!(file,"{clock},{test},{pattern},{trial},{y},{start},{first},{offset},{pr},{ti}").unwrap();
                        cases.push(Readout{clock:ci,kind,pattern,trial,y,offset,preds,ties});
                    }
                }
            }
        }
    }
    cases
}
#[derive(Clone,Copy,Default)]
struct Stats {
    n:u64,full:u64,late:u64,dir:u64,ret:u64,strict:u64,gate_late:u64,layouts:u64,
    total_n:u64,first_sum:u64,reached:u64,wrong:u64,
}
impl Stats {
    fn add(&mut self,b:Stats) {
        self.n+=b.n;self.full+=b.full;self.late+=b.late;self.dir+=b.dir;self.ret+=b.ret;
        self.strict+=b.strict;self.gate_late+=b.gate_late;self.layouts+=b.layouts;
        self.total_n+=b.total_n;self.first_sum+=b.first_sum;self.reached+=b.reached;
        self.wrong+=b.wrong;
    }
    fn account(&mut self,q:Route,g:Group,valid:bool,y:usize){
        self.n+=g.n;
        self.full+=g.n*q.full257 as u64;self.late+=g.n*q.full513 as u64;
        self.total_n+=g.n*q.n256 as u64;
        if q.first>0 {self.first_sum+=g.n*q.first as u64;self.reached+=g.n;}
        if valid {
            if q.full257 {self.dir+=g.n; self.ret+=g.saved[y];}
            if q.full513 {self.gate_late+=g.saved[y];}
            if q.layouts {self.layouts+=g.all;}
            if q.full257 && q.layouts {self.strict+=g.all;}
        } else if q.full257 { self.wrong+=g.saved[1-y]; }
    }
}
fn evaluate(cases:&[Readout],train:&Training,tab:&Table){
    let mut front=out("gam","clock,condition,test,accuracy,total,ties,correct_as_sent");
    let mut summary=out("summary","clock,world,condition,dose,test,gam_total,routes,full257,full513,direction_full,payload_full,payload_late,transfer,strict_transfer,wrong_propagated,mean_n256,mean_first_if_ever");
    let mut per=out("per_pattern","clock,world,condition,test,pattern,n,front_correct,full257,payload_full,payload_late,transfer,strict_transfer");
    for (ci,clock) in CLOCKS.into_iter().enumerate() {
        for (kind,test) in TEST.into_iter().enumerate(){
            let subset:Vec<_>=cases.iter().filter(|x|x.clock==ci && x.kind==kind).collect();
            assert_eq!(subset.len(),16384);
            for (c,dose) in DOSES.into_iter().enumerate(){
                let mut correct=0;let mut ties=0;let mut twice=0;
                let mut nright=[0;256];
                let mut totals=[[Stats::default();256];2];
                for &x in &subset {
                    let ok=x.preds[c]==x.y;
                    correct+=ok as usize;
                    nright[x.pattern]+=ok as usize;
                    ties+=x.ties[c] as usize;
                    twice+=if x.ties[c]{1}else{2*ok as usize};
                    for side in 0..2 {
                        for &(r,g) in &train.by_rule[c] {
                            let q=tab[&(side,x.offset,r)];
                            totals[side][x.pattern].account(q,g,ok,x.y);
                        }
                    }
                }
                let acc=twice as f64/(2*subset.len()) as f64;
                assert_eq!(correct*2,twice);
                writeln!(front,"{clock},{},{test},{acc:.12},{},{ties},{correct}",label(c),subset.len()).unwrap();
                for (side,world) in WORLD.into_iter().enumerate(){
                    let mut sum=Stats::default();
                    for (p,&a) in totals[side].iter().enumerate() {
                        sum.add(a);
                        writeln!(per,"{clock},{world},{},{test},{p},{},{},{},{},{},{},{}",
                            label(c),a.n,nright[p],a.full,a.ret,a.gate_late,a.layouts,a.strict).unwrap();
                    }
                    let n=sum.n as f64;
                    assert_eq!(sum.n,subset.len() as u64*RUNS as u64);
                    let first=if sum.reached==0{String::new()}else{format!("{:.9}",sum.first_sum as f64/sum.reached as f64)};
                    writeln!(summary,"{clock},{world},{},{dose},{test},{},{},{:.12},{:.12},{:.12},{:.12},{:.12},{:.12},{:.12},{:.12},{:.9},{first}",
                        label(c),subset.len(),sum.n,sum.full as f64/n,sum.late as f64/n,sum.dir as f64/n,
                        sum.ret as f64/(120.*n),sum.gate_late as f64/(120.*n),sum.layouts as f64/n,
                        sum.strict as f64/n,sum.wrong as f64/(120.*n),sum.total_n as f64/n).unwrap();
                    if ci==0 && side==0 {
                        println!("{} {test} direction {acc:.5} full {:.5} payload {:.5} transfer {:.5}",
                                 label(c),sum.full as f64/n,sum.ret as f64/(n*120.),sum.layouts as f64/n);
                    }
                }
            }
        }
    }
}

// Physical handoff check. Every marked site actually carries a payload in this replay.
// Validate the shared-word optimization against a fully expanded state.
fn explicit(cases:&[Readout],train:&Training,tab:&Table,w:&Waves) {
    let mut trace=out("explicit","clock,world,condition,test,pattern,trial,truth,prediction,run,rule,pair,word,word_after_1024,offset,first,n1024,full257,retained,success,mark_trace");
    for (idx,x) in cases.iter().enumerate(){
        if idx%1021!=0 && !(x.pattern==0 && x.trial==0) {continue;}
        for c in 0..6 {
            let run=(idx*37+11*c)%RUNS;
            let d=&train.models[run][c];
            let pair=(x.pattern+7*x.trial)%120;
            let pred=x.preds[c];
            let symbol=d.word(2*pair+pred);
            for (side,world) in WORLD.into_iter().enumerate(){
                let mut active=[false;259];active[129]=true;
                let mut word=[0;259];word[129]=symbol;
                let mut expected=symbol;
                let mut first=0;let mut full=true;let mut retained=true;
                let mut path=Vec::new();
                for t in 1..=H {
                    if side==0 {
                        active[0]=active[257];active[258]=active[1];
                        word[0]=word[257];word[258]=word[1];
                    }
                    let high=w.gain[x.offset+t-1]>=1.;
                    let mut next=[false;259];let mut payload=[0;259];
                    expected=d.predict(expected);
                    let mut lit=0;
                    for i in 1..=257 {
                        if d.select(high,active[i-1] as u8,active[i] as u8,active[i+1] as u8)>0 {
                            let source=if active[i]{i}else if high{i-1}else{i+1};
                            assert!(active[source]);
                            next[i]=true;payload[i]=d.predict(word[source]);
                            assert_eq!(payload[i],expected);
                            retained &= payload[i]==symbol;
                            lit+=1;
                        }
                    }
                    active=next;word=payload;
                    if first==0 && lit==257 {first=t;}
                    if t>=257 {full &= lit==257;}
                    path.push(lit);
                }
                let reference=tab[&(side,x.offset,d.rule())];
                assert_eq!((first,full,path[H-1]),(reference.first,reference.full257,reference.n1024));
                if full {assert_eq!(retained,d.predict(symbol)==symbol);}
                let vals=path.iter().map(|n|n.to_string()).collect::<Vec<_>>().join(" ");
                writeln!(trace,"{},{world},{},{},{},{},{},{pred},{run},{},{pair},{symbol},{},{},{first},{},{},{},{},{vals}",
                    CLOCKS[x.clock],label(c),TEST[x.kind],x.pattern,x.trial,x.y,d.rule(),
                    if active[129]{word[129].to_string()}else{String::new()},x.offset,path[H-1],full as u8,
                    retained as u8,(full && retained && pred==x.y) as u8).unwrap();
            }
        }
    }
}
fn main() {
    fs::create_dir_all("results").unwrap();
    let (p,updates)=gamaya::generate();
    let w=Waves::from_ratio(p);
    println!("Gamaya returned {p:.16} after {updates} changes");
    let mut osc=out("wave","time,phi,updates,gain,read_left");
    for (j,g) in w.gain.iter().enumerate(){writeln!(osc,"{j},{p:.16},{updates},{g:.16},{}",(*g>=1.) as u8).unwrap();}
    let models=train();
    let cases=read_all(&w);
    let offsets=cases.iter().map(|x|x.offset).collect::<BTreeSet<_>>();
    let tab=routes(&models,&w,&offsets);
    println!("{} carrier offsets / {} routes",offsets.len(),tab.len());
    evaluate(&cases,&models,&tab);
    explicit(&cases,&models,&tab,&w);
}
