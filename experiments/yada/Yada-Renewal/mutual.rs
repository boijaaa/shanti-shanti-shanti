// Policy feedback experiment. Part of yada.rs. Standard library, Rust 2021.
use super::{N, BASE, RUNS, DOSES, Rng, examples, fit, mark, file, Out};
use std::{io::Write, collections::{BTreeMap,HashMap}};
type Row = [u8; N];
const LEFT:u8=1;
const RIGHT:u8=2;
const OPEN:Row=[3;N];
const H:usize=4096;

#[derive(Copy, Clone, PartialEq, Eq, Debug)]
enum Mode { Live, NoAction, NoReturn, Original, Blank, Two, Three, Left, Conflict, Late }
use Mode::*;
impl Mode {
    fn name(self)->&'static str{
        match self{Live=>"mutual", NoAction=>"no_action", NoReturn=>"no_return",
            Original=>"original",Blank=>"blank",Two=>"two",Three=>"three",Left=>"left",
            Conflict=>"no_collision",Late=>"resolve_after768"}
    }
    fn acts(self)->bool { !matches!(self, NoAction|Original) }
    fn returns(self)->bool { self!=NoReturn }
}
#[derive(Clone,PartialEq,Eq,Hash)]
struct State { m: Row, p: Row, shadow:Row }
fn init(mode:Mode)->State {
    let mut m=[0;N];
    let seeds:&[usize]=match mode { Blank=>&[], Two=>&[61,195], Three=>&[0,70,201],_=>&[128]};
    for &s in seeds {m[s]=1;}
    State{m,p:if mode==Left{[LEFT;N]}else{OPEN},shadow:if mode==NoReturn{m}else{[0;N]}}
}
#[inline(always)] fn l(i:usize)->usize{(i+N-1)%N}
#[inline(always)] fn r(i:usize)->usize{(i+1)%N}
#[inline(always)] fn context(m:&Row,p:&Row,j:usize)->u8 {
    let a=m[l(j)] & (p[l(j)]>>1);
    let b=m[r(j)] & p[r(j)];
    (a<<2) | (m[j]<<1) | b
}
#[inline(always)] fn decision(rule:u8,m:&Row,p:&Row,i:usize)->u8{
    if m[i]==0 {return 0}
    let a=context(m,p,l(i));
    let b=context(m,p,r(i));
    // Compare unilateral changes against the current delivery, using Yada for both.
    let left=mark(rule,a^1)>mark(rule,a);
    let right=mark(rule,b^4)>mark(rule,b);
    u8::from(left) | (u8::from(right)<<1)
}
fn resolve(mut d:Row)->Row{
    // No two donors modify the same recipient at once. Lower site index wins.
    for j in 0..N {
        if d[l(j)]&RIGHT!=0 && d[r(j)]&LEFT!=0 {
            if l(j)<r(j){d[r(j)] &= !LEFT;}else{d[l(j)] &= !RIGHT;}
        }
    }
    d
}
fn decide(rule:u8,s:&State,mode:Mode)->Row{
    if mode==Original{return [0;N]}
    let m=if mode.returns(){&s.m}else{&s.shadow};
    let d=std::array::from_fn(|i|decision(rule,m,&s.p,i));
    if mode==Conflict{resolve(d)}else{d}
}
fn go(rule:u8,s:&State,d:&Row,mode:Mode)->State{
    let p=std::array::from_fn(|i|s.p[i]^d[i]);
    let out=if mode.acts(){&p}else{&OPEN};
    let m=std::array::from_fn(|j|mark(rule,context(&s.m,out,j)));
    let shadow=if mode==NoReturn{
        std::array::from_fn(|j|mark(rule,context(&s.shadow,&OPEN,j)))
    }else{[0;N]};
    State{p,m,shadow}
}
fn count(x:&Row)->usize{x.iter().filter(|&&a|a!=0).count()}
type Links=Vec<(u16,u16)>;
#[derive(Default)]
struct Stats{
    marks:usize, updates:usize, flips:usize, cancel:usize, any_driver:usize, fresh:usize,
    echo:usize, growth:usize, losses:usize, conflicts:usize, hold_all:usize, group_feedback:usize, group_fresh:usize, links:Links
}
fn trial(rule:u8, mode:Mode, s:&State, d:&Row, y:&State, after:&Row,
    t:usize, example:&mut Out, witnesses:&mut [usize;2])->Stats {
    let mut a=Stats{marks:count(&y.m),updates:count(d),..Default::default()};
    if a.updates==0 {return a}
    let frozen=go(rule,s,&[0;N],mode);
    let delay=decide(rule,&frozen,mode);
    let mut hold_outcomes=frozen.clone();
    hold_outcomes.p=y.p;
    let no_effect=decide(rule,&hold_outcomes,mode);
    let mut driven=[false;N];
    let mut fresh=[false;N];
    for j in 0..N{
        a.flips+=d[j].count_ones() as usize;
        a.conflicts+=usize::from((d[l(j)]&RIGHT)!=0 && (d[r(j)]&LEFT)!=0);
        a.hold_all+=usize::from(after[j]!=0 && delay[j]==0);
        if after[j]!=0 && delay[j]==0 && no_effect[j]==0{
            a.group_feedback+=1;
            if d[j]==0{a.group_fresh+=1;}
        }
        a.growth+=usize::from(y.m[j]>frozen.m[j]);
        a.losses+=usize::from(y.m[j]<frozen.m[j]);
    }
    if mode==Conflict {assert_eq!(a.conflicts,0);assert_eq!(a.losses,0);}
    if count(after)==0 {return a}
    let mut alt=y.clone();
    for i in 0..N {
        if d[i]==0 {continue}
        // Undo ONLY i's policy change. All other synchronous commitments remain fixed.
        alt.p[i]=s.p[i];
        if mode.acts(){
            for h in [l(i),r(i)] {alt.m[h]=mark(rule,context(&s.m,&alt.p,h));}
        }
        let observed=if mode.returns(){&alt.m}else{&alt.shadow};
        // One message alters i +/- 1. A new decision reads at most two steps further.
        for delta in 0..7 {
            let j=(i+N-3+delta)%N;
            if after[j]==0 {continue}
            // After an accepted change, changing that bit again necessarily reverses it.
            // No raw incentive in each comparison, even before conflict arbitration.
            if decision(rule,observed,&alt.p,j)!=0 {continue}
            a.cancel+=1;
            // Outcome-only comparison keeps the post-decision policy of every point.
            if decision(rule,observed,&y.p,j)!=0 {continue}
            driven[j]=true;
            fresh[j]|=d[j]==0;
            a.links.push((i as u16,j as u16));
            a.echo+=usize::from(i==j);
            if mode==Live {
                let w=usize::from(t>=769);
                if witnesses[w]<4 {
                    writeln!(example,"{rule},{t},{i},{j},{},{},{},{},{},{},{},{},{},{}",
                    s.p[i],y.p[i],y.m[l(i)],alt.m[l(i)],y.m[r(i)],alt.m[r(i)],
                    d[j],after[j],decision(rule,observed,&alt.p,j),decision(rule,observed,&y.p,j)).unwrap();
                    witnesses[w]+=1;
                }
            }
        }
        alt.p[i]=y.p[i];alt.m[l(i)]=y.m[l(i)];alt.m[r(i)]=y.m[r(i)];
    }
    a.any_driver=driven.iter().filter(|&&v|v).count();
    a.fresh=fresh.iter().filter(|&&v|v).count();
    a
}
// Dynamic programming. A path is a chain of actual policy updates, one vertex per step.
fn longest(rows:&[Stats])->usize{
    let mut best=usize::from(rows.iter().any(|q|q.updates>0));
    let mut lengths=[1;N];
    for a in &rows[..rows.len()-1]{
        let mut next=[1;N];
        for &(i,j) in &a.links{
            let k=&mut next[j as usize];
            *k=(*k).max(lengths[i as usize]+1);
            best=best.max(*k);
        }
        lengths=next;
    }
    best
}
fn eternal(rows:&[Stats])->bool{
    // The cycle of the complete state induces a time-periodic graph. Propagate
    // all possible first vertices by full periods until the set stops shrinking.
    let mut init=[true;N];
    for _ in 0..=N {
        let mut frontier=init;
        for q in rows{
            let mut next=[false;N];
            for &(i,j) in &q.links {next[j as usize]|=frontier[i as usize];}
            if !next.contains(&true) {return false}
            frontier=next;
        }
        if frontier==init{return true}
        init=frontier;
    }
    unreachable!()
}
fn effective(mode:Mode,t:usize)->Mode{
    if mode==Late {if t<=768 {Live} else {Conflict}}else{mode}
}
struct Files {summary:Out, trace:Out, examples:Out, slices:Out, group:Out, pulse:Out}
// Exploratory. Only one synchronous step is modified, then the live policy resumes.
fn pulse(rule:u8,t:usize,s:&State,d:&Row,f:&mut Out){
    let mut z=*d;
    if let Some(i)=z.iter().position(|&x|x!=0){z[i]=0;}
    let mut w=*d;
    if let Some(i)=w.iter().rposition(|&x|x!=0){w[i]=0;}
    let base=go(rule,s,d,Live);
    for (name,a) in [("keep",*d),("cancel_first",z),("cancel_last",w),("hold_all",[0;N]),("resolve_once",resolve(*d))]{
        let mut y=go(rule,s,&a,Live);
        let altered=(0..N).filter(|&j|base.m[j]!=y.m[j]).count();
        let changed=(0..N).filter(|&j|a[j]!=d[j]).count();
        let (mut last,mut steps,mut full,mut sum,mut events)=(0,0,0,0,0);
        for h in t+1..=4096{
            let b=decide(rule,&y,Live);
            let k=count(&b);
            if k>0{last=h;}
            y=go(rule,&y,&b,Live);
            if h>3840{
                let n=count(&y.m);
                steps+=usize::from(k>0);
                events+=k;
                full+=usize::from(n==N);
                sum+=n;
            }
        }
        writeln!(f,"{rule},{t},{name},{changed},{last},{steps},{full},{sum},{events},{altered}").unwrap();
    }
}
fn simulate(rule:u8, mode:Mode, f:&mut Files){
    let mut s=init(mode);
    let mut seen=HashMap::new();
    let mut repeat=None;
    let mut rows=Vec::new();
    let mut witnesses=[0,0];
    let mut d=decide(rule,&s,effective(mode,1));
    for t in 1..=H+1 {
        if repeat.is_none() && (mode!=Late || t>=769) {
            if let Some(&a)=seen.get(&s){ repeat=Some((a,t-1-a)); }
            else{seen.insert(s.clone(),t-1);}
        }
        if t>H {break}
        let k=effective(mode,t);
        let y=go(rule,&s,&d,k);
        let after=decide(rule,&y,effective(mode,t+1));
        let a=trial(rule,k,&s,&d,&y,&after,t,&mut f.examples,&mut witnesses);
        if mode==Blank {assert_eq!(a.marks+a.updates,0);}
        if matches!(mode, NoAction|NoReturn|Original){assert!(a.links.is_empty())}
        if mode==Live && ((769..=1023).contains(&t) || (3841..=4095).contains(&t)) {
            writeln!(f.group,"{rule},{t},{},{},{},{},{}",a.hold_all,a.group_feedback,a.group_fresh,a.any_driver,a.fresh).unwrap();
        }
        if mode==Live && (769..=772).contains(&t){
            pulse(rule,t,&s,&d,&mut f.pulse);
        }
        if mode==Live || (mode==Late && (760..=790).contains(&t)) || (mode==Original && t<=1024){
            writeln!(f.trace,"{},{rule},{t},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                mode.name(),a.marks,a.updates,a.flips,a.conflicts,a.growth,a.losses,a.hold_all,
                a.cancel,a.links.len(),a.any_driver,a.fresh,a.echo,count(&after)).unwrap();
        }
        if mode==Live && ((123..=134).contains(&t) || (768..=772).contains(&t) || (255..=260).contains(&t)){
            let digits=|x:&Row|x.iter().map(|b|(b'0'+b)as char).collect::<String>();
            writeln!(f.slices,"{rule},{t},{},{},{}",digits(&y.m),digits(&y.p),digits(&d)).unwrap();
        }
        rows.push(a);
        d=after;
        s=y;
    }
    for h in [1024,H] {
        let all=&rows[..h];
        let tail=&all[h-256..];
        let edges=&tail[..255];
        let (start,period,cycle_active,endless)=match repeat{
            Some((a,p)) if a+p<=h =>{
                let cycle=&rows[a..a+p];
                (a.to_string(),p.to_string(),u8::from(cycle.iter().any(|q|q.updates>0)).to_string(),
                 u8::from(eternal(cycle)).to_string())
            },
            _=>(String::new(),String::new(),String::new(),String::new())
        };
        let filter=|s:&[Stats],test:fn(&Stats)->bool|s.iter().filter(|q|test(q)).count();
        let sum=|s:&[Stats],val:fn(&Stats)->usize|s.iter().map(val).sum::<usize>();
        let vals=[filter(all,|a|a.updates>0),sum(all,|a|a.updates),sum(&all[..h-1],|a|a.links.len()),
             longest(all),all.iter().rposition(|q|q.updates>0).map_or(0,|x|x+1),
             tail[255].marks,sum(tail,|q|q.marks),filter(tail,|q|q.marks==N),
             filter(tail,|q|q.updates>0),sum(tail,|q|q.updates),
             filter(edges,|q|q.hold_all>0),filter(edges,|q|q.cancel>0),
             filter(edges,|q|!q.links.is_empty()),sum(edges,|q|q.links.len()),sum(edges,|q|q.any_driver),
             sum(edges,|q|q.fresh),sum(edges,|q|q.echo),longest(tail),
             sum(tail,|q|q.conflicts),sum(tail,|q|q.growth),sum(tail,|q|q.losses),
             filter(tail,|q|q.conflicts>0),filter(tail,|q|q.growth>q.losses),
             filter(tail,|q|q.losses>q.growth)];
        writeln!(f.summary,"{},{rule},{h},{start},{period},{cycle_active},{endless},{}",
            mode.name(),vals.iter().map(usize::to_string).collect::<Vec<_>>().join(",")).unwrap();
    }
}
#[path = "lag.rs"]
mod lag;
pub(super) fn experiment(){
    std::fs::create_dir_all("results").unwrap();
    let mut freq=BTreeMap::new();
    let mut learned=file("learning","condition,dose,run,seed_word,rule,features,retained");
    for run in 0..RUNS {
        let mut rng=Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95)));
        let mut words:[u8;256]=std::array::from_fn(|i|i as u8);
        rng.shuffle(&mut words);
        let data=examples(&mut rng,&words);
        let orders=std::array::from_fn(|_|{
            let mut a=std::array::from_fn(|j|j as u8+2);
            rng.shuffle(&mut a);
            a
        });
        for (c,k) in DOSES.into_iter().enumerate(){
            let model=fit(&data[..k],&orders);
            let tag=(b'A'+c as u8) as char;
            let word=words[0];
            let good=u8::from(model.predict(word)==word);
            assert!(good==1 || k==0);
            assert_eq!(model.rule&1,0);
            let bits=model.word.iter().fold(0u64,|a,&v|(a<<8)|v as u64);
            writeln!(learned,"{tag},{k},{run},{word},{},{bits:016x},{good}",model.rule).unwrap();
            freq.entry(model.rule).or_insert([0;6])[c]+=1;
        }
    }
    let mut f=Files{
        group:file("group","rule,t,hold,via_marks,new_via_marks,individual,new_individual"),
        pulse:file("pulse","rule,intervention_at,kind,changed_donors,last_update,tail_update_steps,tail_full_steps,tail_marks_sum,tail_updates,first_altered_marks"),
        summary:file("feedback_rules","mode,rule,horizon,cycle_start,period,cycle_updates,endless_chain,update_steps,updates,links,max_chain,last_update,end_marks,tail_marks_sum,tail_full_steps,tail_update_steps,tail_updates,tail_hold_any_steps,tail_cancel_steps,tail_link_steps,tail_links,tail_driven_updates,tail_new_sites,tail_self_links,tail_max_chain,tail_conflicts,tail_gains,tail_losses,tail_conflict_steps,tail_positive_steps,tail_negative_steps"),
        trace:file("steps","mode,rule,t,marks,updates,channels_changed,conflicts,gains,losses,hold_all_needs,cancel_links,links,driven_updates,new_sites,self_links,next_updates"),
        examples:file("witness","rule,t,src,dst,old_policy,new_policy,actual_left,cancel_left,actual_right,cancel_right,dst_now_change,dst_next_change,cancel_change,outcome_only_change"),
        slices:file("snapshots","rule,t,marks,policy,changed_mask")
    };
    let mut fo=file("lag","rule,cycle_start,period,actors,max_lag,edges_at_lag,cycle,fresh_cycle,helps_cycle,fresh_helps_cycle,beneficial_actors,fresh_beneficial_actors");
    let mut detail=file("rule122","rule,phase,src,gain,lag,destination_phase,dst,fresh,action,cancel_change,outcome_only_change");
    for (rule,weights) in freq{
        lag::inspect(rule,&mut fo,&mut detail);
        println!("rule {rule:3} {weights:?}");
        for mode in [Live,Original,NoAction,NoReturn,Blank,Conflict,Two,Three,Left,Late]{
            simulate(rule,mode,&mut f);
        }
    }
}
