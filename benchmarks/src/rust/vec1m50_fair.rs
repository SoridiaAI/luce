use std::hint::black_box;

#[inline(never)]
fn vec_checksum_from(s: &[u64], start: usize) -> u64 {
    let mut acc = 0u64;
    for i in start..s.len() {
        acc = acc.wrapping_add(s[i]);
    }
    acc
}

fn main() {
    let n = 1_000_000usize;
    let mut arr = Vec::with_capacity(n);
    for k in 0..n as u64 { arr.push(k.wrapping_mul(3).wrapping_add(1)); }
    let mut total = 0u64;
    for r in 0..50usize {
        total = total.wrapping_add(vec_checksum_from(black_box(&arr), r & 0));
    }
    println!("{}", total);
}
