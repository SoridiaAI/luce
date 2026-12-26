use std::hint::black_box;

fn mix_step(x: u64, i: u64) -> u64 {
    let a = x.wrapping_mul(3).wrapping_add(i);
    let b = a ^ (i >> 3);
    if (b & 1) == 0 { b.wrapping_add(7) } else { b ^ 0x9e3779b9 }
}

fn fold_pair(acc: u64, i: u64) -> u64 {
    let m1 = mix_step(acc, i);
    mix_step(m1, i.wrapping_add(1))
}

fn main() {
    let mut acc: u64 = 0x12345678;
    let n = black_box(80_000_000u64);
    for i in 0..n {
        acc = fold_pair(acc, i);
    }
    println!("{}", acc);
}
