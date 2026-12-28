pub fn draws(id:usize,channel:u64)->impl FnMut(usize)->usize {
    let mut r=Rng(BASE.wrapping_add((id as u64).wrapping_mul(0xd1342543de82ef95))
                .wrapping_add(channel.wrapping_mul(0x8cb92baa4c3242b5)));
    move |n| r.uniform(n)
}
