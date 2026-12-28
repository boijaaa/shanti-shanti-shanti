// Rust 2021. Re-evaluate the 4096 F policy selections on a line with the original rule.
use std::{env,fs};
use std::io::{BufWriter,Write};
use std::path::PathBuf;

// 257 sites in five 64-bit limbs. The last limb has a single valid bit.
type State=[u64;5];
fn step(x:State,action:u8,rule:u8)->State {
    // The four rules are 94, 126, 222 and 254.
    // 126 activates mixed triples. 94 also excludes the triple 101.
    let mut out=[0;5];
    for i in 0..5 {
        let c=x[i];
        let l=if action&1==0 {0} else {(c<<1)|if i>0 {x[i-1]>>63}else{0}};
        let r=if action&2==0 {0} else {(c>>1)|if i<4 {x[i+1]<<63}else{0}};
        let mut b=(l|c|r)&!(l&c&r);
        if rule&128!=0 {b |= l & c & r;}
        if rule&32==0 {b &= !(l & !c & r);}
        out[i]=b;
    }
    out[4] &= 1;
    out
}
fn trajectory(rule:u8,p:&[u8;13],pos:&[usize],from:usize)->(bool,u32) {
    let mut x=[0;5];
    for &j in pos {x[j/64] |= 1<<(j%64);}
    let mut n=pos.len() as u32;
    let mut a=p[0];
    let mut sum=0; let mut ok=true;
    for t in 1..=1024 {
        x=step(x,a,rule);
        let m=x.iter().map(|q|q.count_ones()).sum::<u32>();
        if t<=512 {sum+=m;}
        if t>=from && m!=257 {ok=false; if t>=512 {break;}}
        let i=1+3*(a as usize)+if m<n{0}else if m==n{1}else{2};
        a=p[i];n=m;
    }
    (ok,sum)
}
fn main(){
    let source=PathBuf::from(env::args().nth(1).unwrap());
    let rows=fs::read_to_string(source.join("Yada-Emergence/results/selected.csv")).unwrap();
    let mut out=BufWriter::new(fs::File::create("results/layout_replay.csv").unwrap());
    writeln!(out,"run,rule,policy,cohort,words,variant,edits,score512,central,from32,from224,pair,triple,all4,other254,two64").unwrap();
    let mut trials=0;
    for line in rows.lines().skip(1){
        let c:Vec<_>=line.split(',').collect();
        if (c[0],c[1],c[3]) != ("line","F","sum"){continue;}
        trials+=1;
        let rule:u8=c[4].parse().unwrap();
        assert!(matches!(rule,94|126|222|254));
        let cohort=if rule>=128 {"seen"}else if c[15]=="0" {"late"}else if c[29]=="1" {"alternating"}else{"other"};
        let words=c[7];
        let orig:[u8;13]=c[6].bytes().map(|b|b-b'0').collect::<Vec<_>>().try_into().unwrap();
        if cohort=="alternating" {assert_eq!((orig[6],orig[9],words),(2,1,"1"));}
        for v in ["observed","left_only","right_only","reverse","repeat"]{
            let mut p=orig;
            if v=="left_only"||v=="reverse" {p[5]=2;}
            if v=="right_only"||v=="reverse" {p[8]=1;}
            if v=="repeat" {p[5]=1;p[8]=2;}
            let edits=(p[5]!=orig[5]) as usize + (p[8]!=orig[8]) as usize;
            let (ok,score)=trajectory(rule,&p,&[128],257);
            let cases:[&[usize];4]=[&[32],&[224],&[61,195],&[0,70,201]];
            let layout=cases.map(|s|trajectory(rule,&p,s,513).0 as u8);
            let all=layout.into_iter().min().unwrap();
            if v=="observed"{
                assert_eq!(ok,c[15]=="1");assert_eq!(all,c[23].parse().unwrap());
                assert_eq!(all * words.parse::<u8>().unwrap(),c[24].parse().unwrap());
                assert_eq!(score,c[8].parse().unwrap());
            }
            let mut unseen=String::new();
            let mut pairs=String::new();
            if cohort=="alternating" && (v=="observed"||v=="reverse") {
                let n=(0..257).filter(|i|![32,128,224].contains(i) && trajectory(rule,&p,&[*i],513).0).count();
                unseen=n.to_string();
                // 64 new two-seed arrangements, one in each half.
                let m=(0..64).filter(|i|trajectory(rule,&p,&[2*i,129+((37*i)%128)],513).0).count();
                pairs=m.to_string();
            }
            writeln!(out,"{},{rule},{},{cohort},{words},{v},{edits},{score},{},{},{},{},{},{all},{unseen},{pairs}",
              c[2],c[6],ok as u8,layout[0],layout[1],layout[2],layout[3]).unwrap();
        }
    }
    assert_eq!(trials,4096);
}
