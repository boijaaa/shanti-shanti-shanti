use std::f64::consts::TAU;
use std::fs;
use std::ops::{Add, Mul};
pub const DOSES:[usize;6]=[0,1,2,4,8,16];
pub const CLOCKS:[&str;4]=["dense","external","start","flat"];

#[derive(Copy,Clone,Default)]
pub struct Complex {pub x:f64, pub y:f64}
impl Add for Complex {
    type Output=Self;
    fn add(self,b:Self)->Self {Self{x:self.x+b.x, y:self.y+b.y}}
}
impl Mul for Complex {
    type Output=Self;
    fn mul(self,b:Self)->Self {Self{x:self.x*b.x-self.y*b.y, y:self.x*b.y+self.y*b.x}}
}
impl Complex {
    fn scale(self,s:f64)->Self {Self{x:self.x*s,y:self.y*s}}
    fn conj(self)->Self {Self{x:self.x,y:-self.y}}
    fn dist(self,other:Self)->f64 {(self.x-other.x).powi(2)+(self.y-other.y).powi(2)}
}

pub struct Waves {v:Vec<[Complex;3]>,pub gain:Vec<f64>}
impl Waves {
    pub fn from_ratio(p:f64)->Self {
        let v:Vec<[Complex;3]>=(0..1600).map(|t|std::array::from_fn(|j|{
            let a=TAU*(t as f64*[1.,p,p*p][j]/32. + j as f64/p);
            Complex{x:a.cos(),y:a.sin()}
        })).collect();
        let gain=v.iter().map(|z|1.+0.8*(z[0].x+z[1].x+z[2].x)/3.).collect();
        Self{v,gain}
    }
    pub fn read(&self,input:&[bool;48],start:usize,clock:&str)->Option<(Complex,usize)> {
        // One clock for all three frequencies. No inspection of future events.
        let mut anchor=match clock {
            "external"=>Some(0), "start"=>Some(start), _=>None
        };
        let mut z=[Complex::default();3];
        let mut mass=0.;
        for (t,&dense) in input.iter().enumerate() {
            if !dense {continue;}
            let at=start+t;
            let local=at-*anchor.get_or_insert(at);
            let weight=if clock=="flat" {1.0} else {self.gain[local]};
            for j in 0..3 {z[j]=z[j]+self.v[local][j].scale(weight);}
            mass+=weight;
        }
        if mass==0. {return None;}
        for x in &mut z {*x=x.scale(1./mass);}
        let p=z[0]*z[1]*z[2].conj();
        // First autonomous time step is the sample immediately AFTER the frame.
        Some((p.scale(1./p.x.hypot(p.y).max(1e-12)),start+48-anchor.unwrap()))
    }
}
pub struct Pattern {pub base:[bool;48],pub train:Vec<usize>,pub test:Vec<usize>,pub swap:[(usize,usize);32]}
pub fn inputs()->Vec<Pattern>{
    let parse=|s:&str|s.split_whitespace().map(|x|x.parse::<usize>().unwrap()).collect::<Vec<_>>();
    let mut patterns=Vec::new();
    for row in fs::read_to_string("inputs/patterns.csv").unwrap().lines().skip(1){
        let c:Vec<_>=row.split(',').collect();
        assert_eq!(c[0].parse::<usize>().unwrap(),patterns.len());
        let mut base=[false;48];for i in parse(c[1]) {base[i]=true;}
        assert_eq!(base.iter().filter(|&&v|v).count(),12);
        patterns.push(Pattern{base,train:parse(c[2]),test:parse(c[3]),swap:[(0,0);32]});
    }
    for row in fs::read_to_string("inputs/perturbation.csv").unwrap().lines().skip(1) {
        let c:Vec<_>=row.split(',').map(|x|x.parse::<usize>().unwrap()).collect();
        patterns[c[0]].swap[c[1]]=(c[2],c[3]);
    }
    assert_eq!(patterns.len(),256);
    patterns
}
impl Pattern {
    pub fn signal(&self,y:usize,j:Option<usize>)->[bool;48] {
        let mut x=self.base;
        if let Some(i)=j {
            let (a,b)=self.swap[i];
            assert!(x[a] && !x[b]);
            x[a]=false;x[b]=true;
        }
        if y==1 {x.reverse();}
        x
    }
    pub fn train(&self,w:&Waves,clock:&str)->[[Complex;2];6] {
        let mut means=[[Complex::default();2];6];
        for y in 0..2 {
            let input=self.signal(y,None);
            let mut total=Complex::default();
            for (i,&start) in self.train.iter().enumerate(){
                total=total+w.read(&input,start,clock).unwrap().0;
                if let Some(k)=DOSES.iter().position(|&dose|dose==i+1) {
                    means[k][y]=total.scale(1./(i+1) as f64);
                }
            }
        }
        means
    }
}
pub fn classify(feature:Complex,means:[Complex;2])->(usize,bool) {
    let delta=feature.dist(means[0])-feature.dist(means[1]);
    let tie=delta.abs()<=1e-10;
    (usize::from(delta>1e-10),tie)
}
