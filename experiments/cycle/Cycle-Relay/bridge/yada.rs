// Use the exact question stream and tie orders of Yada-Dissent.
type Order = [[u8; 16]; 8];
pub fn stream(run:usize, channel:u64) -> impl FnMut(usize)->usize {
    let mut r=draw_rng(run,channel);
    move |n| r.uniform(n)
}
fn draw_rng(run:usize, channel:u64) -> Rng {
    Rng(BASE.wrapping_add((run as u64).wrapping_mul(0xd1342543de82ef95))
        .wrapping_add(channel.wrapping_mul(0x8cb92baa4c3242b5)))
}
fn order(r:&mut Rng)->Order {
    std::array::from_fn(|_| {
        let mut p=std::array::from_fn(|j|j as u8+2);
        r.shuffle(&mut p); p
    })
}
pub struct Set {
    material: [([Demo;16],Order);3],
    pub tags: [u8;3],
}
pub fn questions(run:usize)->Set {
    let mut r=draw_rng(run,0);
    let mut words:[u8;256]=std::array::from_fn(|i|i as u8);
    r.shuffle(&mut words);
    let a=examples(&mut r,&words);
    let o=order(&mut r);
    let material=std::array::from_fn(|g| {
        if g==0 {return (a,o)}
        let mut z=draw_rng(run,g as u64);
        let mut b=words;
        b.rotate_left(16*g);
        (examples(&mut z,&b),order(&mut z))
    });
    Set{material,tags:[words[48],words[49],words[50]]}
}
pub fn teach(set:&Set,k:usize)->[(u8,u64,bool);3] {
    let mut parent=Machine{rule:254,word:std::array::from_fn(|i|2+2*i as u8)};
    std::array::from_fn(|g| {
        let (prompts,o)=&set.material[g];
        let ds:Vec<Demo>=prompts[..k].iter().map(|d|Demo{
            x:d.x, y:parent.predict(d.x), old:d.old,
            new:std::array::from_fn(|i|mark(parent.rule,window(&d.old,i))),
        }).collect();
        let child=fit(&ds,o);
        assert_eq!(child.rule & !parent.rule,0);
        let pass=child.rule==254 && (0..=255u8).all(|x|child.predict(x)==x);
        parent=child;
        (parent.rule,u64::from_be_bytes(parent.word),pass)
    })
}
