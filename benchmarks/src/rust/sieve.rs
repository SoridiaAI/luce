use std::hint::black_box;

#[inline(never)]
fn sieve_count(limit: usize) -> u64 {
    let mut flags = vec![1u8; limit + 1];
    flags[0] = 0;
    flags[1] = 0;
    let mut p = 2usize;
    while p * p <= limit {
        if flags[p] != 0 {
            let mut m = p * p;
            while m <= limit {
                flags[m] = 0;
                m += p;
            }
        }
        p += 1;
    }
    let mut count = 0u64;
    for k in 2..=limit {
        if flags[k] != 0 { count += 1; }
    }
    count
}

fn main() {
    let mut total = 0u64;
    for _ in 0..20 {
        total += sieve_count(black_box(2_000_000));
    }
    println!("{}", total);
}
