pub fn mass(v:u8)->usize {
    assert!(Asks.approves(Plan{say:1,act:v}));
    (run(Some(v),false)*(LIFE*RING) as f64).round() as usize
}
