// Standalone reproduction of the two expressions and the A-E challenge.
// The public code's queue and stopping rule are also checked by check_base.py.
use std::{fs::File,io::{BufWriter,Write}};
const P:f32=1.618_033_988_749_895_f64 as f32;
const L:f32=(-1.0/1.618_033_988_749_895_f64) as f32;
fn t(x:f32)->f32 {1.0 + 1.0/x}
fn u(x:f32)->f32 {(x+1.0)/x}
fn f64_once(x:f32)->f32 {(1.0_f64+1.0_f64/(x as f64)) as f32}
fn path(x:f32,mode:u8)->(f32,usize,usize) {
    let mut v=x;
    let mut seen=Vec::new();
    for i in 0..=128{
        if v.is_nan(){return (v,i,0)}
        if let Some(k)=seen.iter().position(|&z| z==v){return (v,k,i-k)}
        seen.push(v);
        v=match mode{0=>t(v),1=>u(v),_=>unreachable!()};
    }
    panic!("limit")
}
fn arrive(mut v:f32)->(f32,usize){
    for i in 0..128{let a=t(v);if a==v{return(v,i)}v=a;}
    panic!("limit")
}
fn blind(mut x:f32)->f32 {for _ in 0..64{x=t(x)} x}
fn history(mut x:f32)->Vec<f32>{
    let mut h=vec![x];
    for _ in 0..128{let z=t(x);if z==x{return h}h.push(z);x=z;}
    panic!("limit")
}
fn name(x:f32)->&'static str {if x==P{"phi"}else if x==L{"negative"}else{"other"}}
fn main(){
    let mut w=BufWriter::new(File::create("result/neighbors.csv").unwrap());
    writeln!(w,"origin,shock,parameter,post_bits,A,B,C,D,E,changes_C,changes_E_after_one").unwrap();
    println!("origin,shock,n,A_exact,B_exact,C_exact,D_exact,E_exact,C_phi,D_phi,E_phi,C_max_steps,E_max_extra");
    for initial in [-7.3_f32,L]{
        let h=history(initial);
        let before=*h.last().unwrap();
        let recorded=before.to_bits();
        let replay=history(h[0]); assert_eq!(h,replay);
        let a=*replay.last().unwrap();
        let b=f32::from_bits(recorded);
        for test in ["clean","near","one_bit","opposite"]{
            let mut stats=[0usize;11];
            let trials:Vec<_>=match test{
                "clean"=>vec![(0,before)],
                "near"=>(-4096..=4096).filter(|&i|i!=0).map(|i|(i,f32::from_bits((recorded as i64+i as i64) as u32))).collect(),
                "one_bit"=>(0..32).map(|i|(i,f32::from_bits(recorded^(1u32<<i)))).collect(),
                _=>vec![(0,if before==P {L}else{P})],
            };
            for (param,x) in trials{
                if x.is_nan(){continue}
                let (c,m)=arrive(x);let d=blind(x);let (e,n)=arrive(f64_once(x));
                assert_eq!(c,d);
                writeln!(w,"{},{test},{param},{:08x},{},{},{},{},{},{m},{n}",name(before),x.to_bits(),name(a),name(b),name(c),name(d),name(e)).unwrap();
                stats[0]+=1;
                for (i,val) in [a,b,c,d,e].into_iter().enumerate(){stats[i+1]+=(val==before) as usize;}
                for (i,val) in [c,d,e].into_iter().enumerate(){stats[i+6]+=(val==P) as usize;}
                stats[9]=stats[9].max(m);stats[10]=stats[10].max(n);
            }
            println!("{},{test},{}",name(before),stats.map(|n|n.to_string()).join(","));
        }
    }
    let mut alt=File::create("result/pulses.csv").unwrap();
    writeln!(alt,"origin,first_operation,initial_for_T,initial_bits,extra_T_changes,destination").unwrap();
    for x in [P,L] {
        for (k,v) in [("original",x),("cast_only",(x as f64)as f32),("once64",f64_once(x)),("once_U",u(x)),("one_ulp_down",f32::from_bits(x.to_bits().wrapping_add(if x<0.0 {1}else{u32::MAX}))),("one_ulp_up",f32::from_bits(x.to_bits().wrapping_add(if x<0.0 {u32::MAX}else{1})))]{
            let (y,n)=arrive(v);
            writeln!(alt,"{},{k},{:.17},{:08x},{n},{}",name(x),v,v.to_bits(),name(y)).unwrap();
        }
    }
    let mut trace=File::create("result/trace.csv").unwrap();
    writeln!(trace,"origin,rule,step,value,bits").unwrap();
    for x in [P,L]{
        let (_,_,cycle)=path(x,1);assert_eq!(cycle,2);
        for rule in ["T","U_once","U_always","cast_64_once"]{
            let mut v=x;
            for i in 0..=42{
                writeln!(trace,"{},{rule},{i},{v:.17},{:08x}",name(x),v.to_bits()).unwrap();
                v=match rule{
                    "U_always"=>u(v),
                    "U_once" if i==0=>u(v),
                    "cast_64_once" if i==0=>f64_once(v),
                    _=>t(v),
                };
            }
        }
    }
    let mut sw=File::create("result/noise.csv").unwrap();
    writeln!(sw,"origin,signs,after_3,after_2,after_1,changes_after_silence,destination").unwrap();
    for x in [P,L]{
        for seq in 0..64{
            let mut v=x;
            let mut states=[0.0;3];
            let mut b=0;
            for (j,count) in [3,2,1].into_iter().enumerate(){
                let mut push=0;
                for _ in 0..count{push+=if seq>>b&1==1{1}else{-1};b+=1;}
                v=t(v)+(push as f32);states[j]=v;
            }
            let (y,n)=arrive(v);
            writeln!(sw,"{},{seq:06b},{},{},{},{n},{}",name(x),states[0],states[1],states[2],name(y)).unwrap();
        }
    }
}
