use super::*;
type Table = [[u8;2];2]; // observation polarity × observed local bit
const ARMS:[&str;5]=["none","left","center","right","left_no_pair"];
fn key(c:u8,arm:usize)->usize {
    (match arm {0=>0,1|4=>c>>2,2=>(c>>1)&1,3=>c&1,_=>unreachable!()}) as usize
}
fn train(v:&[Record],o:&Orders)->u8 {
    // One instance of Yada's unchanged fit, using the same paired encoding as in dissent.rs.
    // Group identical records by net vote to avoid large rings of paired examples.
    let mut votes=[0i32;8];
    for rec in v {votes[rec.input as usize]+=2*rec.output as i32-1;}
    let mut ds=vec![];
    for q in 0..8u8 {
        let t=votes[q as usize];
        if t==0 {continue}
        let mut old=[0;K];
        old[0]=q>>2; old[1]=(q>>1)&1; old[2]=q&1;
        for pad in 0..2 {
            let mut new=[pad;K]; new[1]=(t>0) as u8;
            ds.push(Demo{old,new,x:0,y:0});
        }
    }
    let r=fit(&ds,o).rule;
    for q in 0..8 {assert_eq!(mark(r,q),(votes[q as usize]>0) as u8);}
    r
}
fn tables(arm:usize, k:usize, calibration:&[Demo;16],parent:Option<Table>,
          tests:&[[u8;K];16],o:&Orders)->Table {
    std::array::from_fn(|w| {
        let mut v:[Vec<Record>;2]=[vec![],vec![]];
        if let Some(p)=parent {
            for &t in tests[..k].iter().flatten() {
                let key=if arm==0 {0} else {(t>>3) as usize};
                let input=t&7;
                let output=mark(p[w][key],input);
                v[key].push(Record{input,output});
            }
        } else {
            for d in &calibration[..k] {
                for i in 0..K {
                    let c=window(&d.old,i);
                    let y=d.new[i]; // observed after the first generation's trial
                    for mask in [0,4,2,1,6] {
                        if mask==6 && (c!=7 || arm==4) {continue}
                        v[key(c,arm)].push(Record{input:(y*7)^mask^(w as u8),output:y});
                    }
                }
            }
        }
        [train(&v[0],o),train(&v[1],o)]
    })
}
fn test(arm:usize,t:Table)->(usize,usize,usize){
    let (mut normal,mut exposed,mut held)=(0,0,0);
    for c in 0..8 {
        let y=(c!=0) as u8;
        for w in 0..2 {
            let r=t[w][key(c,arm)];
            for mask in [0,4,2,1] {
                normal+=(mark(r,(7*y)^mask^(w as u8))==y) as usize;
            }
            if c==7 {exposed+=(mark(r,1^w as u8)==1) as usize;}
            if c==5 {held+=(mark(r,1^w as u8)==1) as usize;}
        }
    }
    (normal,exposed,held)
}
pub fn extra_test(){
    let mut cut=file("intervention","condition,dose,run,n_changed,g3_pass,g3_cut_pass,normal64_cut,held101_2_cut");
    let mut f=file("recheck","condition,dose,run,generation,arm,t00,t01,t10,t11,normal64,seen111_2,held101_2,pass68,linked68,first_saw111");
    for id in 0..RUNS {
        let mut r=stream(id,10);
        let calibration=examples(&mut r,&[0;256]);
        let ord=orders(&mut stream(id,100)); // dummy payload bits only
        let prompts:[[[u8;K];16];3]=std::array::from_fn(|g|{
            let mut z=stream(id,200+g as u64);
            std::array::from_fn(|_|std::array::from_fn(|_|z.uniform(16) as u8))
        });
        for (ix,k) in DOSES.into_iter().enumerate(){
            let name=(b'A'+ix as u8) as char;
            let seen=pattern(&calibration[..k],7) as u8;
            for (arm,title) in ARMS.iter().enumerate() {
                let mut parent=None;
                let mut linked=true;
                for (g,queries) in prompts.iter().enumerate(){
                    let t=tables(arm,k,&calibration,parent,queries,&ord);
                    let (n,x,h)=test(arm,t);
                    let pass=n+x+h==68;
                    linked &=pass;
                    if arm==0 || arm==2 || arm==4 {assert!(!pass)}
                    writeln!(f,"{name},{k},{id},{},{title},{},{},{},{},{n},{x},{h},{},{},{seen}",
                        g+1,t[0][0],t[0][1],t[1][0],t[1][1],pass as u8,linked as u8).unwrap();
                    if arm==1 && g==2 {
                        let mut mute=parent.unwrap();
                        let mut changes=0;
                        for w in 0..2 {
                            let query=1^(w as u8);
                            let old=mark(mute[w][1],query);
                            changes+=tests_at(&queries[..k],8|query)*old as usize;
                            mute[w][1] &= !(1<<query);
                        }
                        let alt=tables(arm,k,&calibration,Some(mute),queries,&ord);
                        let (aa,bb,cc)=test(arm,alt);
                        assert_eq!(aa,n);
                        assert_eq!((bb,cc),(0,0));
                        if pass {assert!(changes>0)}
                        writeln!(cut,"{name},{k},{id},{changes},{},0,{aa},{cc}",pass as u8).unwrap();
                    }
                    parent=Some(t);
                }
            }
        }
    }
}

fn tests_at(rows:&[[u8;K]],q:u8)->usize {rows.iter().flatten().filter(|&&x|x==q).count()}
