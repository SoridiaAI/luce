#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void push_u64_ascii(uint8_t *buf, uint64_t *len, uint64_t v) {
    if (v == 0) {
        buf[(*len)++] = '0';
        return;
    }
    uint8_t tmp[24];
    uint64_t k = 0;
    while (v > 0) {
        tmp[k++] = (uint8_t)('0' + (v % 10));
        v /= 10;
    }
    while (k > 0) {
        buf[(*len)++] = tmp[--k];
    }
}

__attribute__((noinline))
static uint64_t parse_stream(const uint8_t *buf, uint64_t n, uint64_t min_amount, uint64_t cat_sum[8], uint64_t cat_cnt[8]) {
    uint64_t i = 0, matched = 0, total_amount = 0, max_amount = 0;
    uint64_t mix = 0xcbf29ce484222325ULL;
    while (i < n) {
        uint64_t ts = 0;
        while (i < n && buf[i] != 44) {
            ts = ts * 10ULL + (uint64_t)(buf[i] - 48);
            i++;
        }
        i += 2; // ',' and 'u'
        uint64_t uid = 0;
        while (i < n && buf[i] != 44) {
            uid = uid * 10ULL + (uint64_t)(buf[i] - 48);
            i++;
        }
        i++;
        uint64_t cat = (uint64_t)(buf[i] - 48);
        i += 2;
        uint64_t amt = 0;
        while (i < n && buf[i] != 44) {
            amt = amt * 10ULL + (uint64_t)(buf[i] - 48);
            i++;
        }
        i++;
        uint64_t status = (uint64_t)(buf[i] - 48);
        i += 2;
        if (status != 0 && amt >= min_amount) {
            matched++;
            total_amount += amt;
            if (amt > max_amount) max_amount = amt;
            cat_sum[cat] += amt;
            cat_cnt[cat] += 1;
            uint64_t h = uid * 31ULL + amt + cat + (ts & 255ULL);
            mix = (mix ^ h) * 1099511628211ULL;
        }
    }
    return mix ^ total_amount ^ (matched << 16) ^ max_amount;
}

int main(void) {
    const uint64_t rows = 100000ULL;
    uint8_t *buf = (uint8_t *)malloc(3600000ULL);
    uint64_t len = 0;
    uint64_t rng = 0x123456789abcdef0ULL;
    for (uint64_t r = 0; r < rows; r++) {
        rng = rng * 6364136223846793005ULL + 1442695040888963407ULL;
        uint64_t ts = 1700000000ULL + r;
        uint64_t uid = (rng >> 32) & 65535ULL;
        uint64_t cat = (rng >> 16) & 7ULL;
        uint64_t amt = ((rng >> 20) & 4095ULL) * 5ULL + 10ULL;
        uint64_t status = (rng >> 12) % 3ULL;
        push_u64_ascii(buf, &len, ts);
        buf[len++] = ',';
        buf[len++] = 'u';
        push_u64_ascii(buf, &len, uid);
        buf[len++] = ',';
        buf[len++] = (uint8_t)('0' + cat);
        buf[len++] = ',';
        push_u64_ascii(buf, &len, amt);
        buf[len++] = ',';
        buf[len++] = (uint8_t)('0' + status);
        buf[len++] = '\n';
    }
    uint64_t cat_sum[8] = {0}, cat_cnt[8] = {0};
    uint64_t acc = 0;
    for (uint64_t pass = 0; pass < 8; pass++) {
        uint64_t min_amt = (acc & 7ULL) * 200ULL;
        asm volatile("" : "+r"(buf) :: "memory");
        acc ^= parse_stream(buf, len, min_amt, cat_sum, cat_cnt);
    }
    uint64_t cs = 0, cc = 0;
    for (int j = 0; j < 8; j++) { cs += cat_sum[j]; cc += cat_cnt[j]; }
    printf("bytes=%llu cc=%llu cs=%llu acc=%llu\n",
           (unsigned long long)len, (unsigned long long)cc,
           (unsigned long long)cs, (unsigned long long)acc);
    free(buf);
    return 0;
}
