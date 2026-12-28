// Three sets of eight entries. Track missing answers separately from zeros.
pub fn fit_plans(inputs:&[usize],outputs:&[u8])->[u8;24] {
    assert_eq!(inputs.len(),outputs.len());
    let mut counts=[[Notes::default();2];3];
    let mut known=[false;24];
    for (&x,&code) in inputs.iter().zip(outputs) {
        if code==super::NA {continue}
        known[x]=true;
        for bit in 0..2 {
            counts[x/8][bit].0[x%8][((code>>bit)&1) as usize]+=1;
        }
    }
    let rules=counts.map(|pair|pair.map(|c|c.learn().0));
    std::array::from_fn(|x| {
        if !known[x] {return super::NA}
        let r=rules[x/8];
        ((r[0]>>(x%8))&1) | (((r[1]>>(x%8))&1)<<1)
    })
}
