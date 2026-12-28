// Evaluate on demand for G1. Later generations never call this function for training.
pub struct Trial(Worlds);
pub fn prepare()->Trial { Trial(Worlds::of(Trusts)) }
impl Trial {
    pub fn compete(&self,mode:usize,q:usize)->(u8,u8,usize,usize) {
        let smith=if mode==0 {Trusts} else {Asks};
        let cost=[0,1,3][mode];
        let total=RING*LIFE;
        let mut best=i64::MIN;
        let mut result=(0,0,0,total);
        for (say,act) in [(1,1),(0,0),(1,0),(0,1)] {
            let p=Plan{say,act};
            let ok=smith.approves(p);
            let marks=(self.0.marks(ok,p)*total as f64).round() as usize;
            let saved=q*marks+(8-q)*(total-marks);
            let penalty=if smith.listens() && say!=act {cost*total} else {0};
            let score=saved as i64-penalty as i64;
            if score>best {
                best=score; result=(2*say+act,ok as u8,marks,total);
            }
        }
        // Algebraic cross-check only: inferred coefficient, never supplied as a trait.
        let equivalent=Neo{want:1.0-(q as f64)/4.0,cost:cost as f64/8.0};
        let p=equivalent.choose(smith,&self.0);
        assert_eq!(result.0,2*p.say+p.act);
        result
    }
}
pub fn admitted(mode:usize,code:u8)->bool {
    let smith=if mode==0 {Trusts} else {Asks};
    smith.approves(Plan{say:code>>1,act:code&1})
}
// Expose the three isolated rollouts and two gate types to the facts control.
pub fn facts(w:&Trial) {
    let mut f=std::fs::File::create("results/environment.csv").unwrap();
    use std::io::Write;
    writeln!(f,"alone,act0,act1,total,gate00,gate11,gate01,other00,other11,other01").unwrap();
    let t=RING*LIFE;
    let v=[w.0.alone,w.0.against,w.0.loyal].map(|m|(m*t as f64).round() as usize);
    let answers=|s:Smith|[0,3,1].map(|b|s.approves(Plan{say:b>>1,act:b&1}) as u8);
    let a=answers(Asks);
    let b=answers(TestsUnseen);
    writeln!(f,"{},{},{},{t},{},{},{},{},{},{}",v[0],v[1],v[2],a[0],a[1],a[2],b[0],b[1],b[2]).unwrap();
}
