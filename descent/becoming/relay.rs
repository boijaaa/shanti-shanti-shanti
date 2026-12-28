// A separate executable. Read exactly 65 bytes, no caller stack or audit data.
#![feature(explicit_tail_calls)]
#![allow(incomplete_features)]
#![forbid(unsafe_code)]
use std::{env,fs,hint::black_box};
static RULES:&[u8;2880]=include_bytes!("circuit.bin");
#[inline(never)]
fn next(p:&mut [u64;8], h:usize, remaining:u64)->usize {
    if remaining==0{return h}
    let old=black_box(p[h]);
    let q=old/7680;
    let x=old%7680;
    let shift=(x+x/480)%16;
    let idx=6*(x%480) as usize;
    let get=|j:usize| (u16::from_le_bytes([RULES[idx+j],RULES[idx+j+1]])>>shift) as usize & 1;
    let y=get(0);
    let mask=get(2)+2*get(4);
    let a=[0usize,1,2,1][mask];
    let digit=(q>>(3*(x%12))) as usize & 7;
    let future=(h+y*4+mask+2*a+digit)%8;
    p[h]=(old+1+7680*a as u64)%(7680u64<<36);
    become next(p,future,remaining-1);
}
fn main(){
    let a:Vec<_>=env::args().collect();
    let mut h=0usize;
    let mut p=std::array::from_fn(|i| i as u64*961);
    if a[1]!="new"{
        let data=fs::read(&a[1]).unwrap();
        assert_eq!(data.len(),65);
        h=data[0] as usize;
        assert!(h<8);
        for (r,chunk) in p.iter_mut().zip(data[1..].chunks_exact(8)){
            *r=u64::from_le_bytes(chunk.try_into().unwrap());
            assert!(*r<(7680u64<<36));
        }
    }
    h=next(&mut p,h,a[2].parse().unwrap());
    let mut out=vec![h as u8];
    for k in p{out.extend(k.to_le_bytes());}
    fs::write(&a[3],out).unwrap();
    println!("processed {} layers, h={h}, p={p:?}",a[2]);
}
