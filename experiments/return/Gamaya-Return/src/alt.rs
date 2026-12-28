//! Finite exhaustive scan, including both infinities and both signed zeros.
//! T(x) = 1 + 1/x. U(x) = (x+1)/x. Test U once then T, or U throughout.
use std::{thread,env};
#[inline(always)] fn t(x:f32)->f32 {1.0_f32+1.0_f32/x}
#[inline(always)] fn u(x:f32)->f32 {(x+1.0_f32)/x}
fn main(){
    let p=1.618_033_988_749_895_f64 as f32;
    let l=(-1.0/1.618_033_988_749_895_f64) as f32;
    let r=u(p);
    assert!(p!=r && u(r)==p && t(r)==p);
    let workers=thread::available_parallelism().map_or(1,|k|k.get() as u64).min(12);
    let full=env::args().any(|v|v=="all");
    let span:u64=if full {1<<32} else {1<<22};
    let jobs:Vec<_>=(0..workers).map(|j|thread::spawn(move ||{
        let mut c=[0u64;12];
        for b in span*j/workers..span*(j+1)/workers {
            let x=f32::from_bits(if full{b as u32}else{(b as u32).wrapping_mul(2654435761)});
            if x.is_nan() {c[0]+=1;continue}
            c[1]+=1;
            let once=u(x);
            let mut a=once;
            let mut n=0;
            while n<128 && !a.is_nan() && a!=p && a!=l {a=t(a);n+=1;}
            if a==p {c[2]+=1;c[6]=c[6].max(n);}
            else if a==l {c[3]+=1;}
            else if a.is_nan(){c[4]+=1;}
            else{c[5]+=1;}
            let mut v=once;
            let mut m=1;
            while m<128 && !v.is_nan() && v!=p && v!=r {v=u(v);m+=1;}
            if v==p || v==r {c[7]+=1;c[11]=c[11].max(m);}
            else if v.is_nan(){c[8]+=1;}
            else if v==u(v){c[9]+=1;}
            else {c[10]+=1;}
        } c
    })).collect();
    let mut counts=[0u64;12];
    for h in jobs {for (k,v) in h.join().unwrap().iter().enumerate(){
        if k==6 || k==11 {counts[k]=counts[k].max(*v)} else {counts[k]+=*v}
    }}
    assert_eq!(counts[0]+counts[1],span);
    assert_eq!(counts[1],counts[2..6].iter().sum::<u64>());
    assert_eq!(counts[1],counts[7..11].iter().sum::<u64>());
    println!("quantity,count");
    for (item,v) in ["excluded_nan","tested","U_once_then_T_phi","U_once_then_T_negative","U_once_then_T_nan","U_once_then_T_other_at_cap","max_T_after_U_once_to_phi","U_always_period_two","U_always_nan","U_always_fixed_outside_pair","U_always_other_at_cap","max_U_checked_until_pair_min_one"].iter().zip(counts){println!("{item},{v}");}
}
