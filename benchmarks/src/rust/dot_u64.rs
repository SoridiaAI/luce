use std::hint::black_box;

#[inline(never)]
fn dot_pair(a: &[u64], b: &[u64], start: usize) -> u64 {
    let mut acc = 0u64;
    let n = a.len();
    for i in start..n {
        acc = acc.wrapping_add(a[i].wrapping_mul(b[i]));
    }
    acc
}

fn main() {
    let n = 1_000_000usize;
    let mut a = Vec::with_capacity(n);
    let mut b = Vec::with_capacity(n);
    for k in 0..n as u64 { a.push(k.wrapping_mul(3).wrapping_add(1)); }
    for j in 0..n as u64 { b.push(j.wrapping_mul(5).wrapping_add(2)); }
    let mut total = 0u64;
    for r in 0..40usize {
        total = total.wrapping_add(dot_pair(black_box(&a), black_box(&b), r & 0));
    }
    println!("{}", total);
}
