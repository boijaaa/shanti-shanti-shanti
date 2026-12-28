// Appended to the unaltered definitions of cycle/neo_smith.rs by run.py.
use std::io::{Write, BufWriter};
use std::fs::File;
type Output=BufWriter<File>;
fn writer(name:&str, header:&str)->Output {
    let mut out=BufWriter::new(File::create(format!("results/{name}.csv")).unwrap());
    writeln!(out,"{header}").unwrap(); out
}
#[derive(Clone,Copy,PartialEq)]
enum Method {Fixed,Last,Replay,Tie,Reverse,Priority}
use Method::*;
const METHODS:[(Method,&str);6]=[(Fixed,"fixed"),(Last,"tie_last"),(Replay,"replay"),
    (Tie,"tie"),(Reverse,"reverse"),(Priority,"priority")];

#[derive(Clone,Copy,Default)]
struct Memory {known:u8, ones:u8}
impl Memory {
    fn mistakes(self,r:Rule)->u32 {((self.ones ^ r.0) & self.known).count_ones()}
    fn recall(log:&Notes)->Self {
        let mut mem=Memory::default();
        for i in 0..8 {
            let [a,b]=log.0[i];
            if a+b>0 {
                assert!(a==0 || b==0);
                mem.known|=1<<i;
                if b>0 {mem.ones|=1<<i;}
            }
        }
        mem
    }
    // For an unobserved placement, require unanimous agreement between
    // at least two different observed placements of equal Hamming weight.
    fn infer(self)->Self {
        let mut m=Self::default();
        for k in 0u8..8 {
            if self.known & (1<<k)!=0 {continue;}
            let mut same=0u8;
            for i in 0u8..8 {
                if k.count_ones()==i.count_ones(){same|=1<<i;}
            }
            let seen=self.known & same;
            if seen.count_ones()<2 {continue;}
            let pos=self.ones&seen;
            if pos!=0 && pos!=seen {continue;}
            m.known|=1<<k;
            if pos==seen {m.ones|=1<<k;}
        }
        m
    }
    fn update(&mut self, method:Method, history:Memory, split:u8){
        if matches!(method,Fixed|Last) {return}
        let guess=if method==Replay {history} else {history.infer()};
        let extra=split & guess.known & !self.known;
        self.known |= extra;
        self.ones |= extra & if method==Reverse {!guess.ones} else {guess.ones};
    }
}
struct Trial {
    final_rule:Rule, mem:Memory, changed:usize, lower:usize, tie:usize, down_parent:usize,
    first_event:usize, old_choice:u8, new_choice:u8, prev:u8, at_mask:u8, at_ones:u8
}
fn options(parent:Rule, notes:&Notes, w:&World, flip:bool)->[Rule;9] {
    let mut unused=Lot(0);
    array::from_fn(|i| if i==0 {parent} else if flip {Rule(parent.0 ^ (1<<(i-1)))}
        else {propose(Way::Shift,parent,i,notes,w,&mut unused)})
}
fn trial(start:Rule,notes:&Notes,w:&World,flip:bool,m:Method,steps:usize)->Trial{
    let mut t=Trial{final_rule:start,mem:Memory::default(),changed:0,lower:0,tie:0,down_parent:0,
        first_event:0,old_choice:0,new_choice:0,prev:0,at_mask:0,at_ones:0};
    for step in 1..=steps {
        let p=t.final_rule;
        let candidates=options(p,notes,w,flip);
        let valid=|| candidates.iter().copied().filter(|q|q.0&1==0);
        let old=valid().fold(p,|a,b|if w.score(b)>w.score(a){b}else{a});
        let split=valid().filter(|&a| !matches!(m,Tie|Reverse) || w.score(a)==w.score(old))
            .fold(0u8,|mask,r| mask|(old.0^r.0));
        t.mem.update(m,Memory::recall(&w.own[p.0 as usize][0]),split);
        let rank=|r:Rule| {
            let fit=8-t.mem.mistakes(r);
            let value=w.score(r);
            if matches!(m,Replay|Priority) {(fit,value)} else {(value,fit)}
        };
        let chosen=valid().fold(p,|a,b|if rank(b)>rank(a) || (m==Last && rank(b)==rank(a)){b}else{a});
        if old!=chosen {
            t.changed+=1;
            t.lower+=(w.score(chosen)<w.score(old)) as usize;
            t.tie+=(w.score(chosen)==w.score(old)) as usize;
            if t.first_event==0 {
                t.first_event=step;t.old_choice=old.0;t.new_choice=chosen.0;t.prev=p.0;
                t.at_mask=t.mem.known;t.at_ones=t.mem.ones;
            }
        }
        t.down_parent+=(w.score(chosen)<w.score(p)) as usize;
        t.final_rule=chosen;
    }
    t
}
mod self_judge;
fn main(){
    let w=World::walk();
    self_judge::run(&w);
    let mut rows=writer("trials","condition,dose,run,proposal,judge,initial,final,known,ones,changed,lower,ties,drop_parent,first_event,parent_at_event,old_choice,new_choice,mask_at_event,ones_at_event");
    let mut late=writer("late","condition,dose,run,start,shift_options,flip_options,shift_fixed,shift_tie,shift_reverse,flip_fixed,flip_tie,flip_reverse");
    let mut sum=writer("summary","condition,dose,proposal,judge,n,learned,reranked,tie_effect,lower_effect,dropped,full,exact254,exact222,miss101,more_exact,lost_exact,more_full,lost_full,sum_marks");
    let mut rules=writer("rules","rule,score,full,seen,ones,inferred_mask,inferred_ones");
    for i in 0..=255u8{
        let hist=Memory::recall(&w.own[i as usize][0]);
        let inf=hist.infer();
        writeln!(rules,"{i},{},{},{},{},{},{}",w.score(Rule(i)),w.grows[i as usize] as u8,
            hist.known,hist.ones,inf.known,inf.ones).unwrap();
    }
    let mut lessons_csv=writer("lessons","condition,dose,run,initial,v000,v001,v010,v011,v100,v101,v110,v111");
    for (condition,n) in ('A'..='F').zip([0,1,2,4,8,16]) {
        let mut rng=Lot(SEED);
        let mut counts=[[[0u64;15];6];2];
        for id in 0..PUPILS {
            let notes=Notes::lessons(n,&mut rng);
            let first=notes.learn();
            let votes=notes.0.iter().map(|[a,b]|(*b as i32-*a as i32).to_string()).collect::<Vec<_>>().join(",");
            writeln!(lessons_csv,"{condition},{n},{id},{},{votes}",first.0).unwrap();
            let ref_rule=live(Way::Shift,first,&notes,&w,&mut Lot(SEED+1));
            for (ix,(flip,source)) in [(false,"shift"),(true,"flip8")].into_iter().enumerate() {
                let mut baseline=first;
                for (j,(m,label)) in METHODS.into_iter().enumerate(){
                    let t=trial(first,&notes,&w,flip,m,GENERATIONS);
                    let q=t.final_rule;
                    if m==Fixed {
                        baseline=q;
                        if !flip {assert!(q==ref_rule);}
                    }
                    let good=w.grows[q.0 as usize];
                    let orig=w.grows[baseline.0 as usize];
                    let metrics=[true,t.mem.known!=0,t.changed>0,t.tie>0,t.lower>0,t.down_parent>0,good,
                        q.0==254,q.0==222,q.0&32==0,q.0==254 && baseline.0!=254,
                        q.0!=254 && baseline.0==254,good && !orig,!good && orig];
                    for (dst,ok) in counts[ix][j].iter_mut().zip(metrics){*dst+=ok as u64;}
                    counts[ix][j][14]+=w.score(q) as u64;
                    writeln!(rows,"{condition},{n},{id},{source},{label},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                        first.0,q.0,t.mem.known,t.mem.ones,t.changed,t.lower,t.tie,t.down_parent,t.first_event,
                        t.prev,t.old_choice,t.new_choice,t.at_mask,t.at_ones).unwrap();
                }
            }
            if ref_rule.0==222 {
                let mut line=format!("{condition},{n},{id},{}",first.0);
                for flip in [false,true] {
                    let candidates=options(ref_rule,&notes,&w,flip);
                    let codes=candidates[1..].iter().map(|r|r.0.to_string()).collect::<Vec<_>>().join("|");
                    line.push_str(&format!(",{codes}"));
                }
                for flip in [false,true] {
                    for m in [Fixed,Tie,Reverse]{
                        line.push_str(&format!(",{}",trial(ref_rule,&notes,&w,flip,m,1).final_rule.0));
                    }
                }
                writeln!(late,"{line}").unwrap();
            }
        }
        for (i,src) in ["shift","flip8"].into_iter().enumerate(){
            for (j,(_,m)) in METHODS.into_iter().enumerate(){
                let line=counts[i][j].iter().map(|x|x.to_string()).collect::<Vec<_>>().join(",");
                writeln!(sum,"{condition},{n},{src},{m},{line}").unwrap();
            }
        }
    }
}
