//! Autonomous check: no target and no record of previous states.
use std::thread;
#[inline(always)]
fn t(x:f32)->f32 { 1.0 + 1.0/x }
#[inline(always)]
fn u(x:f32)->f32 { (x+1.0)/x }
#[inline(always)]
fn advance(x:f32)->f32 {
    let proposed=t(x);
    if proposed!=x {return proposed}
    // Challenge a stationary value once, internally, without changing precision.
    let probe=u(x);
    if t(probe)==x {x} else {probe}
}
fn main(){
    let workers=thread::available_parallelism().map_or(1,|n|n.get() as u64).min(12);
    let full=std::env::args().any(|arg|arg=="all");
    let n:u64=if full {1<<32} else {1<<20};
    let jobs:Vec<_>=(0..workers).map(|j| thread::spawn(move ||{
        let mut counts=[0u64;7];
        let phi=1.618_033_988_749_895_f64 as f32; // scoring only
        for bits in n*j/workers..n*(j+1)/workers {
            let mut x=f32::from_bits(if full {bits as u32}else{(bits as u32).wrapping_mul(2654435761)});
            if x.is_nan(){counts[0]+=1;continue}
            counts[1]+=1;
            let mut changes=0;
            loop{
                let next=advance(x);
                if x==next {
                    if x==phi{counts[2]+=1;}else{counts[3]+=1;}
                    counts[5]=counts[5].max(changes);
                    break
                }
                if changes==128 {counts[4]+=1;break}
                if t(x)==x {counts[6]+=1;}
                x=next; changes+=1;
            }
        }
        counts
    })).collect();
    let mut sum=[0u64;7];
    for h in jobs {for (i,v) in h.join().unwrap().iter().enumerate(){
        if i==5{sum[i]=sum[i].max(*v)}else{sum[i]+=*v}
    }}
    assert_eq!(sum[0]+sum[1],n);
    assert_eq!(sum[2]+sum[3]+sum[4],sum[1]);
    println!("quantity,count");
    for (k,v) in ["excluded_nan","tested","stopped_at_phi","stopped_other","cap_hit","max_changes","escaped_T_stationary"].iter().zip(sum){
        println!("{k},{v}");
    }
}
