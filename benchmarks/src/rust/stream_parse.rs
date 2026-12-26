use std::hint::black_box;

fn push_u64_ascii(buf: &mut Vec<u8>, mut v: u64) {
    if v == 0 {
        buf.push(b'0');
        return;
    }
    let mut tmp = [0u8; 24];
    let mut k = 0usize;
    while v > 0 {
        tmp[k] = b'0' + (v % 10) as u8;
        k += 1;
        v /= 10;
    }
    while k > 0 {
        k -= 1;
        buf.push(tmp[k]);
    }
}

#[inline(never)]
fn parse_stream(buf: &[u8], min_amount: u64, cat_sum: &mut [u64; 8], cat_cnt: &mut [u64; 8]) -> u64 {
    let n = buf.len();
    let mut i = 0usize;
    let mut matched = 0u64;
    let mut total_amount = 0u64;
    let mut max_amount = 0u64;
    let mut mix: u64 = 0xcbf29ce484222325;
    while i < n {
        let mut ts = 0u64;
        while i < n && buf[i] != 44 {
            ts = ts.wrapping_mul(10).wrapping_add((buf[i] - 48) as u64);
            i += 1;
        }
        i += 2;
        let mut uid = 0u64;
        while i < n && buf[i] != 44 {
            uid = uid.wrapping_mul(10).wrapping_add((buf[i] - 48) as u64);
            i += 1;
        }
        i += 1;
        let cat = (buf[i] - 48) as usize;
        i += 2;
        let mut amt = 0u64;
        while i < n && buf[i] != 44 {
            amt = amt.wrapping_mul(10).wrapping_add((buf[i] - 48) as u64);
            i += 1;
        }
        i += 1;
        let status = (buf[i] - 48) as u64;
        i += 2;
        if status != 0 && amt >= min_amount {
            matched += 1;
            total_amount = total_amount.wrapping_add(amt);
            if amt > max_amount { max_amount = amt; }
            cat_sum[cat] = cat_sum[cat].wrapping_add(amt);
            cat_cnt[cat] += 1;
            let h = uid.wrapping_mul(31).wrapping_add(amt).wrapping_add(cat as u64).wrapping_add(ts & 255);
            mix = (mix ^ h).wrapping_mul(1099511628211);
        }
    }
    mix ^ total_amount ^ (matched << 16) ^ max_amount
}

fn main() {
    let rows = 100_000u64;
    let mut buf: Vec<u8> = Vec::with_capacity(3_600_000);
    let mut rng: u64 = 0x123456789abcdef0;
    for r in 0..rows {
        rng = rng.wrapping_mul(6364136223846793005).wrapping_add(1442695040888963407);
        let ts = 1700000000 + r;
        let uid = (rng >> 32) & 65535;
        let cat = (rng >> 16) & 7;
        let amt = ((rng >> 20) & 4095).wrapping_mul(5) + 10;
        let status = (rng >> 12) % 3;
        push_u64_ascii(&mut buf, ts);
        buf.push(b',');
        buf.push(b'u');
        push_u64_ascii(&mut buf, uid);
        buf.push(b',');
        buf.push(b'0' + cat as u8);
        buf.push(b',');
        push_u64_ascii(&mut buf, amt);
        buf.push(b',');
        buf.push(b'0' + status as u8);
        buf.push(b'\n');
    }
    let mut cat_sum = [0u64; 8];
    let mut cat_cnt = [0u64; 8];
    let mut acc = 0u64;
    for _pass in 0..8 {
        let min_amt = (acc & 7).wrapping_mul(200);
        acc ^= parse_stream(black_box(&buf), min_amt, &mut cat_sum, &mut cat_cnt);
    }
    let cs: u64 = cat_sum.iter().fold(0u64, |a, &x| a.wrapping_add(x));
    let cc: u64 = cat_cnt.iter().fold(0u64, |a, &x| a.wrapping_add(x));
    println!("bytes={} cc={} cs={} acc={}", buf.len(), cc, cs, acc);
}
