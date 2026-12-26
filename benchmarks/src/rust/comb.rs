use std::hint::black_box;

fn mix_loop(n: u64) -> u64 {
    let mut acc: u64 = 0x12345678;
    for i in 0..n {
        acc = acc.wrapping_mul(3).wrapping_add(i) ^ (i >> 3);
    }
    acc
}

fn fib(n: u64) -> u64 {
    if n < 2 { return n; }
    fib(n - 1) + fib(n - 2)
}

fn main() {
    let a = mix_loop(black_box(200_000_000));
    let b = fib(black_box(38));
    println!("a={} b={}", a, b);
}
