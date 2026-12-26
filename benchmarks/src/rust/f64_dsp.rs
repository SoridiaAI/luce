use std::hint::black_box;

#[inline(never)]
fn mix_buf(out: &mut [f64], a: &[f64], b: &[f64], g1: f64, g2: f64) {
    let n = a.len();
    for i in 0..n {
        out[i] = a[i] * g1 + b[i] * g2;
    }
}

fn main() {
    let n: usize = 1_000_000;
    let mut a = Vec::with_capacity(n);
    let mut b = Vec::with_capacity(n);
    for k in 0..n {
        a.push(((k as u64) & 255) as f64 * 0.00390625);
        b.push((((k as u64).wrapping_mul(3)) & 255) as f64 * 0.00390625);
    }
    let mut out = vec![0.0f64; n];
    for _ in 0..40 {
        mix_buf(black_box(&mut out), black_box(&a), black_box(&b), 0.625, 0.375);
    }
    let s = out[0] + out[12345] + out[999999];
    println!("bits={}", s.to_bits());
}
