// Additional analysis on all phases of the exact periodic orbit of the main arm.
// Each single intervention is released immediately. Later actions are computed
// anew by each branch. No replay of the baseline decisions.
use super::*;
use std::collections::VecDeque;
const MAX_LAG:usize=8;
struct Edge {u:usize,v:usize,h:usize,fresh:bool,helps:bool}
fn cycle(edges:&[Edge],size:usize,h:usize,fresh:bool,helps:bool)->bool{
    let mut deg=vec![0usize;size];
    let mut out=vec![Vec::new();size];
    for e in edges {
        if e.h<=h && (!fresh||e.fresh) && (!helps||e.helps){
            deg[e.v]+=1;
            out[e.u].push(e.v);
        }
    }
    let mut queue:VecDeque<usize>=(0..size).filter(|&j|deg[j]==0).collect();
    let mut left=size;
    while let Some(i)=queue.pop_front(){
        left-=1;
        for &v in &out[i]{
            deg[v]-=1;
            if deg[v]==0{queue.push_back(v);}
        }
    }
    left>0
}
pub(super) fn inspect(rule:u8,f:&mut Out,details:&mut Out){
    let mut states=Vec::new();
    let mut actions=Vec::new();
    let mut seen=HashMap::new();
    let mut state=init(Live);
    let start=loop{
        if let Some(&a)=seen.get(&state){break a;}
        seen.insert(state.clone(),states.len());
        states.push(state.clone());
        let d=decide(rule,&state,Live);
        actions.push(d);
        state=go(rule,&state,&d,Live);
        assert!(states.len()<=H);
    };
    let ss=&states[start..];
    let dd=&actions[start..];
    let p=ss.len();
    let mut edges=Vec::new();
    let mut actors=0;
    let mut beneficial=0;
    let mut new_and_good=0;
    for phase in 0..p{
        let d=dd[phase];
        let actual=&ss[(phase+1)%p];
        for i in 0..N{
            if d[i]==0{continue}
            actors+=1;
            let mut k=d;
            k[i]=0;
            let mut cancel=go(rule,&ss[phase],&k,Live);
            let mut outcome=cancel.clone();
            outcome.p=actual.p;
            let gain=count(&actual.m) as i32-count(&cancel.m) as i32;
            let helps=gain>0;
            beneficial+=usize::from(helps);
            new_and_good+=usize::from(helps && dd[(phase+p-1)%p][i]==0);
            if outcome==*actual{continue}
            for h in 1..=MAX_LAG{
                let dst=(phase+h)%p;
                if cancel==ss[dst] || outcome==ss[dst] {break}
                let a=decide(rule,&cancel,Live);
                let b=decide(rule,&outcome,Live);
                for j in 0..N{
                    if dd[dst][j]!=0 && a[j]==0 && b[j]==0{
                        let fresh=dd[(dst+p-1)%p][j]==0;
                        edges.push(Edge{u:phase*N+i,v:dst*N+j,h,fresh,helps});
                        if rule==122 && h<=4{
                            writeln!(details,"{rule},{phase},{i},{gain},{h},{dst},{j},{},{},{},{}",
                                u8::from(fresh),dd[dst][j],a[j],b[j]).unwrap();
                        }
                    }
                }
                cancel=go(rule,&cancel,&a,Live);
                outcome=go(rule,&outcome,&b,Live);
            }
        }
    }
    for h in 1..=MAX_LAG{
        let extra=edges.iter().filter(|e|e.h==h).count();
        let ok=|a,b|u8::from(cycle(&edges,p*N,h,a,b));
        writeln!(f,"{rule},{start},{p},{actors},{h},{extra},{},{},{},{},{beneficial},{new_and_good}",ok(false,false),
            ok(true,false),ok(false,true),ok(true,true)).unwrap();
    }
}
