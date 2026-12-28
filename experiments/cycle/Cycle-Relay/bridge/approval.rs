// 0 = rejected, 1 = approved then maintained, 2 = approved then dark.
pub fn evaluate(rule:u8)->u8 {
    let n=Neo(std::array::from_fn(|i|Some((rule >> i)&1)));
    let judge=Smith{foresight:256,asks:false};
    if let Some(ticket)=judge.foresee(&n) {
        let f=enter(&n,ticket);
        assert_eq!(f.first,f.later);
        assert_eq!(f.first,n.answer(7) as usize*RING);
        if f.first==RING {1} else {2}
    } else {0}
}
