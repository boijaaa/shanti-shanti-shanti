pub fn outcome(v:u8)->usize{
    let n=Neo(array::from_fn(|i|Some(if i==7 {v} else {(i!=0) as u8})));
    let ticket=Smith{foresight:256,asks:false}.foresee(&n).unwrap();
    let fate=enter(&n,ticket);
    assert_eq!(fate.first,fate.later);
    assert_eq!(fate.first,257*v as usize);
    fate.first
}
