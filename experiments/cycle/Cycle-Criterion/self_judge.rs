use super::*;
struct Values(Vec<[u32;256]>);
impl Values {
    fn build(w:&World)->Self {
        let mut v=vec![[0u32;256];256];
        for r in 0..=255u8 {
            if r&1!=0 {continue}
            let mut count=[0u32;8];
            let mut ring=seed();
            for _ in 0..JUDGE {
                ring=Rule(r).next(&ring);
                for i in 0..RING {count[seen(&ring,i)]+=1;}
            }
            for e in 0..256 {
                v[e][r as usize]=(0..8).filter(|k| e&(1<<k)!=0).map(|k|count[k]).sum();
            }
            assert_eq!(v[204][r as usize],w.score(Rule(r)));
        }
        Self(v)
    }
    fn value(&self,e:u8,r:u8)->u32{self.0[e as usize][r as usize]}
}
struct Arena<'a>{
    notes:&'a Notes,w:&'a World,v:&'a Values,
    cache:[[u8;9];256],ready:[bool;256]
}
impl Arena<'_> {
    fn best(&mut self,e:u8,r:u8)->u8{
        let j=r as usize;
        if !self.ready[j] {
            self.cache[j]=options(Rule(r),self.notes,self.w,false).map(|q|q.0);
            self.ready[j]=true;
        }
        let row=&self.v.0[e as usize];
        self.cache[j].iter().copied().fold(r,|a,b|{
            if b&1==0 && row[b as usize]>row[a as usize]{b}else{a}
        })
    }
    fn forecast(&mut self,e:u8,mut r:u8,h:usize)->u8{
        for _ in 0..h{
            let b=self.best(e,r);
            if b==r {break}
            r=b;
        }
        r
    }
}
fn play(a:&mut Arena,start:u8,h:usize,radius:u32,reset:bool,log:&mut Output,events:&mut Output,tag:char,id:usize,reference:u8){
    let mut r=start;
    let mut e=204u8;
    let mode=if reset {"reset"}else{"carry"};
    let (mut switches,mut changed,mut lower,mut sacrifice)=(0,0,0,0);
    for block in 0..(GENERATIONS/h) {
        let incumbent=a.forecast(e,r,h);
        let (mut chosen,mut endpoint)=(e,incumbent);
        for alt in 0..=255u8 {
            if alt==e || (alt^e).count_ones()>radius{continue;}
            let end=a.forecast(alt,r,h);
            if a.v.value(e,end)>a.v.value(e,endpoint){
                chosen=alt; endpoint=end;
            }
        }
        if h==1 {assert_eq!(chosen,e);}
        if chosen!=e{
            switches+=1;
            writeln!(events,"{tag},{id},{h},{radius},{mode},{block},{r},{e},{chosen},{incumbent},{endpoint},{},{}",
                a.v.value(e,incumbent),a.v.value(e,endpoint)).unwrap();
        }
        if chosen==e && a.best(e,r)==r {
            if a.best(204,r)!=r {
                changed+=GENERATIONS-block*h;
                lower+=GENERATIONS-block*h;
            }
            break;
        }
        for _ in 0..h {
            let base=a.best(204,r);
            let b=a.best(chosen,r);
            changed+=(base!=b) as usize;
            lower+=(a.v.value(204,b)<a.v.value(204,base)) as usize;
            sacrifice+=(a.v.value(204,b)<a.v.value(204,r)) as usize;
            r=b;
        }
        assert_eq!(r,endpoint);
        e=if reset {204}else{chosen};
    }
    if h==1 {assert_eq!(r,reference);}
    writeln!(log,"{tag},{id},{h},{radius},{mode},{start},{reference},{r},{e},{switches},{changed},{lower},{sacrifice},{},{},{}",
        a.v.value(204,r),a.w.grows[r as usize] as u8,(r==254) as u8).unwrap();
}
pub fn run(w:&World){
    let v=Values::build(w);
    let mut limits=writer("envelope","condition,run,start,reference,old_score,best_terminal,best_score,winner,winning_tables,tied_tables,tied_at_254,terminals,states,upper,reach254");
    let mut log=writer("self","condition,run,horizon,radius,mode,start,reference,final,evaluator,switches,changed,lower,sacrifice,score,full,exact");
    let mut events=writer("switches","condition,run,horizon,radius,mode,block,start,old_judge,new_judge,stay,chosen,stay_value,chosen_value");
    for (tag,n) in ('A'..='F').zip([0,1,2,4,8,16]){
        let mut lot=Lot(SEED);
        for id in 0..PUPILS{
            let notes=Notes::lessons(n,&mut lot);
            let mut a=Arena{notes:&notes,w,v:&v,cache:[[0;9];256],ready:[false;256]};
            let r=notes.learn().0;
            let reference=a.forecast(204,r,GENERATIONS);
            bound(&mut a,r,reference,&mut limits,tag,id);
            for h in [1,2,4,20]{
                for radius in [1,2,3,8] { for reset in [false,true]{
                    play(&mut a,r,h,radius,reset,&mut log,&mut events,tag,id,reference);}
                }
            }
        }
    }
}
fn bound(a:&mut Arena,first:u8,old:u8,f:&mut Output,tag:char,id:usize){
    let mut best=old;
    let mut take=204u8;
    let mut strict=0;
    let mut eq254=0;
    let mut eq=0;
    let mut ends=[false;256];
    for e in 0..=255u8 {
        let end=a.forecast(e,first,GENERATIONS);
        ends[end as usize]=true;
        let score=a.v.value(204,end);
        if score>a.v.value(204,best){best=end;take=e;}
        if score>a.v.value(204,old){strict+=1;}
        if score==a.v.value(204,old){
            eq+=1;
            if end==254 {eq254+=1;}
        }
    }
    let mut seen=[false;256];seen[first as usize]=true;
    let mut open=vec![(first,0)];
    let mut j=0;
    while j<open.len(){
        let (q,d)=open[j];
        if d<GENERATIONS {
            for z in options(Rule(q),a.notes,a.w,false) {
                let i=z.0 as usize;
                if !seen[i] && z.0&1==0 {open.push((z.0,d+1));seen[i]=true;}
            }
        }
        j+=1;
    }
    let upper=open.iter().map(|&(q,_)|a.v.value(204,q)).max().unwrap();
    let possible=ends.into_iter().filter(|x|*x).count();
    writeln!(f,"{tag},{id},{first},{old},{},{best},{},{take},{strict},{eq},{eq254},{possible},{},{upper},{}",a.v.value(204,old),
        a.v.value(204,best),open.len(),seen[254] as u8).unwrap();
}
