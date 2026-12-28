// A zero-reward, six-cell circuit. Never consults a ranking for its update.
use std::{array,fs::File,io::{BufWriter,Write}};
const EDGES:[(usize,usize);6]=[(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)];
const ARMS:[&str;4]=["linked","split","visible","balanced"];
const DOSES:[usize;6]=[0,1,2,4,8,16];
const ALT:[u8;4]=*b"PQRS";
type A=[i8;6];
type Mat=[[i16;6];6];
type Out=BufWriter<File>;
fn out(name:&str)->Out {BufWriter::new(File::create(format!("results/{name}.csv")).unwrap())}
fn environment()->[usize;4] {
    let mut f=out("worlds");
    writeln!(f,"option,P,Q,R,S,marks,total").unwrap();
    let final_state=[approval::outcome(0),approval::outcome(1)];
    let mass=[choice::mass(0),choice::mass(1)];
    array::from_fn(|i| {
        let t:[usize;4]=array::from_fn(|j|final_state[(i!=j) as usize]);
        let m:usize=(0..4).map(|j|mass[(i!=j) as usize]).sum();
        assert_eq!(m,757_376);
        writeln!(f,"{},{},{},{},{},{},{}",ALT[i] as char,t[0],t[1],t[2],t[3],m,4*257*1024).unwrap();
        t.iter().position(|&v|v==0).unwrap()
    })
}
fn response(o:usize)->A {
    EDGES.map(|(p,q)|(o==p) as i8-(o==q) as i8)
}
fn observe(w:&mut Mat,z:A) {
    for i in 0..6 {
        for j in i+1..6 {
            w[i][j]+=(z[i]*z[j]) as i16;
            w[j][i]=w[i][j];
        }
    }
}
// Position labels are not global scores. The diagonal always stays at zero.
#[inline]
fn step(w:&Mat,a:A)->A {
    array::from_fn(|i| {
        let mut s=0i16;
        for j in 0..6 {s+=w[i][j]*a[j] as i16;}
        (s>0) as i8-(s<0) as i8
    })
}
#[derive(Clone,Copy,PartialEq,Debug)]
enum End{Fixed(A),Cycle}
fn settle(w:&Mat,mut a:A,hide:usize)->End {
    if hide<6 {a[hide]=0;}
    let mut old=[2i8;6];
    for _ in 0..729 {
        let output=step(w,a);
        let mut b=output;
        if hide<6 {b[hide]=0;}
        if b==a {return End::Fixed(output)}
        if b==old {return End::Cycle}
        old=a; a=b;
    }
    End::Cycle
}
fn reverse(e:End)->End {
    match e {End::Fixed(a)=>End::Fixed(a.map(|x|-x)),End::Cycle=>End::Cycle}
}
fn wins(a:A)->[u8;4] {
    let mut w=[0;4];
    for (&s,(i,j)) in a.iter().zip(EDGES) {
        if s==1 {w[i]+=1;}
        if s== -1 {w[j]+=1;}
    }
    w
}
fn top(a:A)->Option<usize> {wins(a).iter().position(|&v|v==3)}
fn rank(a:A)->Option<String> {
    if a.contains(&0) {return None}
    let w=wins(a);
    let mut order=[b'-';4];
    for (i,&v) in w.iter().enumerate() {order[3-v as usize]=ALT[i];}
    if order.contains(&b'-') {return None}
    Some(String::from_utf8(order.to_vec()).unwrap())
}
fn eligible(a:A)->usize {
    let mut yes=[true;4];
    for (j,(p,q)) in EDGES.into_iter().enumerate() {
        if a[j]==0 {yes[p]=false;yes[q]=false;}
    }
    yes.into_iter().filter(|&x|x).count()
}
fn encode(a:A)->String {
    a.into_iter().map(|x|match x{1=>'+',-1=>'-',_=>'.'}).collect()
}
fn init(x:usize)->A {array::from_fn(|j|if x>>j&1==1 {1} else {-1})}
const LEN:usize=16;
const KEYS:&str="fixed,decided,rank,top,robust_rank,robust_top,zero,same_six,top_slots,same_top_slots,repaired_rank,repaired_top,rank_and_repaired,top_and_repaired,initial_rank,created_rank";
fn evaluate(w:&Mat,mut detail:Option<&mut Out>,row:&str)->[usize;LEN]{
    assert_eq!(settle(w,[0;6],6),End::Fixed([0;6]));
    let mut n=[0usize;LEN];
    for x in 0..64 {
        let a=init(x);
        let z=settle(w,a,6);
        let start=rank(a).is_some();
        n[14]+=start as usize;
        assert_eq!(settle(w,init(63-x),6),reverse(z));
        let End::Fixed(b)=z else {continue};
        let order=rank(b);
        let r=order.is_some();
        let t=top(b);
        let mut same=b;
        let mut repaired=true;
        let mut fixed_top=t.is_some();
        let mut held=String::new();
        for j in 0..6 {
            let trial=settle(w,a,j);
            if let End::Fixed(y)=trial {
                for k in 0..6 {if b[k]!=y[k]{same[k]=0;}}
                if detail.is_some(){held.push_str(&encode(y));}
            } else {
                same=[0;6];
                if detail.is_some(){held.push_str("******");}
            }
            let mut bump=b;
            bump[j]*= -1;
            let after=settle(w,bump,6);
            repaired &= after==z;
            fixed_top &= matches!(after,End::Fixed(u) if top(u)==t);
        }
        let rr=r && same==b;
        let rt=t.is_some() && top(same)==t;
        let repair_rank=r && repaired;
        let items=[1,(!b.contains(&0)) as usize,r as usize,t.is_some() as usize,rr as usize,rt as usize,
            (b==[0;6]) as usize,(!same.contains(&0)) as usize,eligible(b),eligible(same),repair_rank as usize,
            fixed_top as usize,(rr && repair_rank) as usize,(rt && fixed_top) as usize,0,(r&&!start) as usize];
        for i in 0..LEN {n[i]+=items[i];}
        if let Some(d)=detail.as_mut() {
            writeln!(d,"{row},{x},{},{},{},{},{held},{},{},{},{}",encode(a),encode(b),
                order.unwrap_or_default(),t.map_or('-' ,|v|ALT[v] as char),
                rr as u8,rt as u8,repair_rank as u8,fixed_top as u8).unwrap();
        }
    }
    assert_eq!(n[14],24);
    n
}
fn main(){
    let worlds=environment();
    let mut f=out("fields");
    let mut m=out("matrices");
    let mut d=out("examples");
    let mut h=out("history");
    let mut sense=out("residual_runs");
    writeln!(sense,"condition,dose,run,arm,training,last,pulse,n_active,fixed,end,order,top,top_last,omit,omit_top,repaired,both,consistent").unwrap();
    let mut extra=out("additional");
    let mut matches=out("selected");
    writeln!(extra,"condition,dose,run,arm,{EXTRA}").unwrap();
    writeln!(matches,"condition,dose,run,arm,pulse,start,end,order,top,omit_order,omit_top,repair_order,repair_top").unwrap();
    writeln!(f,"condition,dose,run,arm,{KEYS}").unwrap();
    writeln!(m,"condition,dose,run,arm,k01,k02,k03,k04,k05,k12,k13,k14,k15,k23,k24,k25,k34,k35,k45").unwrap();
    writeln!(d,"condition,dose,run,arm,pulse,start,end,order,top,probes,robust_rank,robust_top,repaired_rank,repaired_top").unwrap();
    writeln!(h,"condition,dose,run,P,Q,R,S").unwrap();
    let empty=[[0i16;6];6];
    let mut bal=empty;
    for o in worlds {observe(&mut bal,response(o));}
    let ex0=additional(&empty,"",false,&mut matches);
    let exb=additional(&bal,"",false,&mut matches);
    let ez=evaluate(&empty,None,"");
    let bz=evaluate(&bal,None,"");
    for run in 0..4096 {
        let mut outcome=yada::draws(run,601);
        let mut on=yada::draws(run,602);
        let mut flip=yada::draws(run,603);
        let mut weights=[empty;4];
        let mut history=[0;4];
        let mut seen=0; let mut last=4; let mut sensory=[[0i8;6];3];
        for (di,k) in DOSES.into_iter().enumerate() {
            let c=(b'A'+di as u8) as char;
            while seen<k*13 {
                let o=worlds[outcome(4)];
                history[o]+=1;
                let shown=response(o);
                let z=shown.map(|x|x*(on(2) as i8));
                let split=z.map(|x|if flip(2)==1 {-x} else {x});
                last=o; sensory=[z,split,shown];
                observe(&mut weights[0],z);
                observe(&mut weights[1],split);
                observe(&mut weights[2],shown);
                weights[3]=bal;
                seen+=1;
            }
            writeln!(h,"{c},{k},{run},{},{},{},{}",history[0],history[1],history[2],history[3]).unwrap();
            for (arm,w) in ARMS.into_iter().zip(&weights) {
                let row=format!("{c},{k},{run},{arm}");
                if arm!="balanced" {
                    let idx=ARMS.iter().position(|n|*n==arm).unwrap();
                    residual(&mut sense,&row,w,sensory[idx],last);
                }
                write!(m,"{row}").unwrap();
                for i in 0..6 {for j in i+1..6 {write!(m,",{}",w[i][j]).unwrap();}}
                writeln!(m).unwrap();
                let record=if arm=="linked" && k==16 && run<64 {Some(&mut d)} else {None};
                let res=if *w==empty {ez} else if *w==bal {bz} else {evaluate(w,record,&row)};
                let ext=if *w==empty {ex0} else if *w==bal {exb} else {additional(w,&row,arm=="linked",&mut matches)};
                assert_eq!(ext[0],res[15]);
                assert!(res[4]==0 || ext[16]>0);
                write!(extra,"{row}").unwrap();
                for value in ext {write!(extra,",{value}").unwrap();}
                writeln!(extra).unwrap();
                write!(f,"{row}").unwrap();
                for value in res {write!(f,",{value}").unwrap();}
                writeln!(f).unwrap();
            }
        }
    }
}
