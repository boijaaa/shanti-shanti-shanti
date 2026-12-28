const EXTRA:&str="from_unranked,from_unranked_robust,from_unranked_both,from_unranked_repair,no_top,from_topless,from_topless_robust,from_topless_both,single_rank,single_top,single_rank_five,single_top_five,single_rank_repair,single_top_repair,single_rank_both,single_top_both,possible_orders,single_decided,single_same_five,single_same_repair,single_same_both";
fn additional(w:&Mat,row:&str,sample:bool,d:&mut Out)->[usize;21] {
    let mut n=[0usize;21];
    for x in 0..76 {
        let single=x>=64;
        let mut a=[0;6];
        let idx=if single {(x-64)/2} else {6};
        if single {a[idx]=if x%2==0 {1} else {-1};} else {a=init(x);}
        let new_rank=rank(a).is_none();
        let new_top=top(a).is_none();
        if !single && new_top {n[4]+=1;}
        if !single && !new_rank {
            let mut ok=true;
            for i in 0..6 {
                let mut total=0;
                let mut biggest=0;
                for j in 0..6 {
                    let aligned=w[i][j]*(a[i]*a[j]) as i16;
                    total+=aligned;
                    biggest=biggest.max(aligned);
                }
                ok &= total>biggest;
            }
            if ok {n[16]+=1;}
        }
        let End::Fixed(b)=settle(w,a,6) else {continue};
        if single && !b.contains(&0) {
            let mut five=true;
            let mut recover=true;
            for j in 0..6 {
                if j!=idx {five &= settle(w,a,j)==End::Fixed(b);}
                let mut z=b;z[j]*= -1;
                recover &= settle(w,z,6)==End::Fixed(b);
            }
            n[17]+=1;
            n[18]+=five as usize;
            n[19]+=recover as usize;
            n[20]+=(five&&recover) as usize;
        }
        let Some(t)=top(b) else {continue};
        let r=rank(b).is_some();
        let (mut rr,mut rt,mut pr,mut pt)=(r,true,r,true);
        for j in 0..6 {
            if j!=idx {
                let hidden=settle(w,a,j);
                rr &= hidden==End::Fixed(b);
                rt &= matches!(hidden,End::Fixed(u) if top(u)==Some(t));
            }
            let mut z=b;z[j]*= -1;
            let test=settle(w,z,6);
            pr &= test==End::Fixed(b);
            pt &= matches!(test,End::Fixed(u) if top(u)==Some(t));
        }
        if !single {
            for (i,v) in [new_rank&&r,new_rank&&rr,new_rank&&rr&&pr,new_rank&&pr,
                          false,new_top,new_top&&rt,new_top&&rt&&pt].into_iter().enumerate() {
                n[i]+=v as usize;
            }
        } else {
            for (i,v) in [r,true,rr,rt,pr,pt,rr&&pr,rt&&pt].into_iter().enumerate(){
                n[i+8]+=v as usize;
            }
        }
        if sample && ((new_rank&&rr) || (new_top&&rt) || (!single&&rr) || (single&&pr)) {
            writeln!(d,"{row},{x},{},{},{},{},{},{},{},{}",encode(a),encode(b),
                rank(b).unwrap_or_default(),ALT[t] as char,rr as u8,rt as u8,pr as u8,pt as u8).unwrap();
        }
    }
    n
}
