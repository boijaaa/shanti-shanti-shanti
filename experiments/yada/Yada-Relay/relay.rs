// Independent learners. The donor is dropped before any child fits its model.
use super::{K,BASE,DOSES,RUNS,Demo,Machine,Rng,fit,examples,mark,window,pack,file,Out};
use std::{io::Write, fmt::Write as TextWrite};
const ARMS: [&str;12]=["varied","trace","one_word","finished","shuffled","compact5","frozen","replay","perfect","thin","remix","remix_replay"];
type Order=[[u8;16];8];
const EXACT:[u8;8]=[2,4,6,8,10,12,14,16];
#[derive(Clone,Copy,Default)]
struct Raw {word:u8, cells:[u8;K]}
#[derive(Clone,Copy,Default)]
struct Packet {rows:[Demo;16], size:usize, last:Raw}
impl Packet {
    fn data(&self)->&[Demo]{&self.rows[..self.size]}
}
fn orders(r:&mut Rng)->Order{
    std::array::from_fn(|_| {
        let mut a=std::array::from_fn(|j|j as u8+2);
        r.shuffle(&mut a);
        a
    })
}
fn encode(a:&Machine)->u64{a.word.iter().fold(0u64,|z,&v|(z<<8)|v as u64)}
fn same(a:&Machine,b:&Machine)->bool{a.rule==b.rule && a.word==b.word}
fn respond(m:&Machine,q:Raw)->Demo{
    let old=q.cells;
    let new=std::array::from_fn(|i|mark(m.rule,window(&old,i)));
    Demo{x:q.word,y:m.predict(q.word),old,new}
}
fn first_seed(word:u8)->Raw{
    let mut cells=[0;K];cells[K/2]=1;
    Raw{word,cells}
}
fn task_seed(run:usize,node:usize)->u64{
    0x79a56d7b77c419efu64.wrapping_add((32*run+node) as u64*0x165667b1)
}
// Inputs contain no labels. The same tasks and tie orders are used across arms.
fn make_tasks(run:usize,k:usize,initial:&[Demo],compact:bool)->Vec<[Raw;16]>{
    let mut pool=vec![[Raw::default();16];32];
    for (i,r) in initial.iter().enumerate(){pool[1][i].word=r.x;}
    for node in 2..32{
        let mut rng=Rng(task_seed(run,node));
        let parent_k=if node<4 {initial.len()}else{k};
        let mut used=[false;256];
        for q in &pool[node/2][..parent_k] {used[q.word as usize]=true;}
        if compact{
            // No model outputs here. XOR and rotation make a fresh five-input codebook.
            let keys=[0u8,0x55,0x66,0x78,0x80];
            let rot=rng.uniform(8) as u32;
            let mask=loop{
                let mask=rng.uniform(256) as u8;
                if keys.iter().all(|x|!used[(x.rotate_left(rot)^mask)as usize]) {break mask}
            };
            for j in 0..5{
                let mut cells=[0,0,0,1,0,1,1,1,0,0,0,0,0];
                cells.rotate_left(rng.uniform(K));
                pool[node][j]=Raw{word:keys[j].rotate_left(rot)^mask,cells};
            }
        }else{
            for j in 0..k{
                let i=loop{let i=rng.uniform(256);if !used[i]{break i}};
                used[i]=true;
                let n=1+rng.uniform(5);
                let mut cells=[0;K];cells[..n].fill(1);
                rng.shuffle(&mut cells);
                pool[node][j]=Raw{word:i as u8,cells};
            }
        }
    }
    pool
}
fn contact(m:&Machine,inputs:&[Raw],start:Raw,arm:&str)->Packet{
    let mut pkt=Packet{size:inputs.len(),last:start,..Packet::default()};
    for (j,&q) in inputs.iter().enumerate(){
        let task=match arm {
            "trace"|"thin"=>pkt.last,
            "one_word"=>Raw{word:inputs[0].word,..q},
            _=>q
        };
        let d=respond(m,task);
        pkt.last=Raw{word:d.y,cells:d.new};
        pkt.rows[j]=if arm=="finished"{Demo{x:d.y,y:d.y,old:d.new,new:d.new}}else{d};
    }
    if arm=="shuffled" && inputs.len()>1{
        let original=pkt.rows;
        for j in 0..inputs.len(){
            let other=original[(j+1)%inputs.len()];
            pkt.rows[j].new=other.new;
            pkt.rows[j].y=other.y;
        }
    }
    pkt
}
// Delete the first recipients' fitted operators before they help the next
// generation. Leave them the full physical result from their last encounter.
fn replay(last:Raw,inputs:&[Raw])->Packet {
    let mut p=Packet{size:inputs.len(),last,..Packet::default()};
    for (j,r) in inputs.iter().enumerate(){
        p.rows[j]=Demo{x:r.word,old:r.cells,y:last.word,new:last.cells};
    }
    p
}
// Two additional probes of what happens when only the terminal frame survives.
// No external queries. The procedure itself is supplied, not learned.
fn thin(mut q:Raw)->Raw {
    let mut kept=false;
    for v in &mut q.cells{
        if kept{*v=0}else if *v!=0{kept=true;}
    }
    q
}
fn remix(q:Raw,side:usize)->[Raw;16]{
    // Fully deterministic masks derived only from the received endpoint and output port.
    let mut r=Rng(((pack(&q.cells)as u64)<<9) | ((q.word as u64)<<1) | side as u64);
    std::array::from_fn(|j|{
        if j==0{return q;}
        let bits=r.next();
        Raw{word:q.word^(bits as u8),
            cells:std::array::from_fn(|i|q.cells[i]^((bits>>(8+i))as u8 &1))}
    })
}
fn learn(pkt:&Packet,ties:&Order,arm:&str)->Machine{
    if arm=="frozen"{fit(&[],ties)}else{fit(pkt.data(),ties)}
}
fn log_model(f:&mut Out,label:char,run:usize,node:usize,m:&Machine,data:&[Demo]){
    let mut a=String::with_capacity(6*data.len());
    for d in data {write!(a,"{:02x}{:04x}",d.x,pack(&d.old)).unwrap();}
    writeln!(f,"{label},{run},{node},{},{:016x},{a}",m.rule,encode(m)).unwrap();
}
#[derive(Default)]
struct FilesStats{complete:u32,spread:u32,identity:u32,equiv:u32,single:u32}
fn record(s:&mut FilesStats,id:usize,m:&Machine,root:&Machine){
    let b=1u32<<(id-1);
    if m.rule==254{s.spread|=b;}
    if m.word==EXACT{s.identity|=b;}
    if m.rule==254 && m.word==EXACT{s.complete|=b;}
    if same(m,root){s.equiv|=b;}
    if matches!(m.rule,222|254){s.single|=b;}
}
// Codes in the results are passive observations. The learner has no access to them.
fn tree(run:usize,c:usize,root:&Machine,initial:&[Demo],seed:Raw,arm:&str,inputs:&[[Raw;16]],
    tie:&[Order],models:&mut Out)->FilesStats {
    let k=if arm=="compact5"{5}else{DOSES[c]};
    let mut s=FilesStats::default();
    let tag=(b'A'+c as u8)as char;
    if arm=="varied"{log_model(models,tag,run,1,root,initial);}
    let mut senders=vec![(root.clone(),seed)];
    for depth in 1..=4{
        let mut packets=Vec::with_capacity(1<<depth);
        let start=1usize<<depth;
        for (j,(sender,state)) in senders.into_iter().enumerate(){
            for side in 0..2{
                let id=start+2*j+side;
                let questions=&inputs[id][..k];
                if matches!(arm,"remix"|"remix_replay"){
                    let local=remix(state,side);
                    if arm=="remix_replay" && depth==2{
                        packets.push(replay(state,&local[..k]));
                    }else{
                        packets.push(contact(&sender,&local[..k],state,arm));
                    }
                }else if arm=="thin"{
                    let scratch=[Raw::default();16];
                    packets.push(contact(&sender,&scratch[..k],thin(state),arm));
                }else if depth==2 && arm=="replay" {
                    packets.push(replay(state,questions));
                }else{
                    packets.push(contact(&sender,questions,state,arm));
                }
            }
        }
        // All senders have been dropped. Only each recipient's own packet enters fit.
        if depth==1{record(&mut s,1,root,root);}
        senders=Vec::with_capacity(packets.len());
        for (j,pkt) in packets.into_iter().enumerate(){
            let id=start+j;
            let child=learn(&pkt,&tie[id],arm);
            if arm=="varied"{log_model(models,tag,run,id,&child,pkt.data());}
            if arm=="compact5"{assert!(same(&child,root));}
            record(&mut s,id,&child,root);
            // Only the endpoint is kept in trace, thin, remix, and the deletion controls.
            // The training pairs do not enter the next encounter.
            if matches!(arm,"replay"|"remix_replay") && depth==1{
                senders.push((fit(&[],&tie[id]),pkt.last));
            }else{
                senders.push((child,if matches!(arm,"trace"|"thin"|"remix"|"remix_replay"){pkt.last}else{Raw::default()}));
            }
        }
    }
    s
}
// Independent ablation in the original homogeneous ring, first cut after one step.
// Each target reads its incoming neighbors using its own fitted local rule.
fn native(f:&mut Out,tag:char,run:usize,m:&Machine){
    let mut seed=[0u8;super::N];
    let mid=super::N/2;
    seed[mid]=1;
    let mut z:[u8;super::N]=std::array::from_fn(|i|mark(m.rule,window(&seed,i)));
    z[mid]=0;
    let received=z[mid+1];
    let mut counts=[0;4];
    for (j,scenario) in ["equipped","erased_sender","blank_target","no_mark"].iter().enumerate(){
        let mut line=[0u8;super::N];
        line[mid+1]=if *scenario=="no_mark"{0}else{received};
        let mut rules=[m.rule;super::N];
        for i in mid+1..mid+9 {
            if *scenario=="erased_sender" {rules[i]=0;}
            if *scenario=="blank_target" {rules[i+1]=0;}
            let out=mark(rules[i+1],window(&line,i+1));
            line[i]=0;
            line[i+1]=out;
            if out==0{break}
            counts[j]+=1;
        }
    }
    writeln!(f,"{tag},{run},{received},{},{},{},{}",counts[0],counts[1],counts[2],counts[3]).unwrap();
}
pub(super) fn run(){
    std::fs::create_dir_all("results").unwrap();
    let mut isolated=file("isolated","condition,run,first_mark,equipped,erased_sender,blank_target,no_mark");
    let mut scores=file("trees","arm,condition,run,complete,spread,identity,equivalent,single");
    let mut models=file("models","condition,run,node,rule,features,inputs");
    let mut rng_root=file("sources","condition,dose,run,seed_word,rule,features");
    for run in 0..RUNS{
        let mut rng=Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95)));
        let mut words:[u8;256]=std::array::from_fn(|i|i as u8);
        rng.shuffle(&mut words);
        let data=examples(&mut rng,&words);
        let root_order=orders(&mut rng);
        let tie:Vec<_>=(0..32).map(|node|orders(&mut Rng(task_seed(run,node)^0xa5298699a7ba74ab))).collect();
        for (c,k) in DOSES.into_iter().enumerate(){
            let label=(b'A'+c as u8) as char;
            let root=fit(&data[..k],&root_order);
            native(&mut isolated,label,run,&root);
            let raw=make_tasks(run,k,&data[..k],false);
            let compact=make_tasks(run,5,&data[..k],true);
            let seed=first_seed(words[0]);
            writeln!(rng_root,"{label},{k},{run},{},{},{:016x}",words[0],root.rule,encode(&root)).unwrap();
            for arm in ARMS{
                let inputs=if arm=="compact5"{&compact}else{&raw};
                // Positive control only. All other arms use the learned source.
                let ideal=Machine{rule:254,word:EXACT};
                let donor=if arm=="perfect"{&ideal}else{&root};
                let s=tree(run,c,donor,&data[..k],seed,arm,inputs,&tie,&mut models);
                writeln!(scores,"{arm},{label},{run},{:08x},{:08x},{:08x},{:08x},{:08x}",s.complete,s.spread,s.identity,s.equiv,s.single).unwrap();
            }
        }
    }
}
