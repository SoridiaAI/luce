#include <stdint.h>
#include <stdio.h>

static uint64_t mix_step(uint64_t x, uint64_t i) {
    uint64_t a = x * 3ULL + i;
    uint64_t b = a ^ (i >> 3);
    return ((b & 1ULL) == 0ULL) ? (b + 7ULL) : (b ^ 0x9e3779b9ULL);
}

static uint64_t fold_pair(uint64_t acc, uint64_t i) {
    uint64_t m1 = mix_step(acc, i);
    return mix_step(m1, i + 1ULL);
}

int main(void) {
    uint64_t acc = 0x12345678ULL;
    uint64_t n = 80000000ULL;
    asm volatile("" : "+r"(n));
    for (uint64_t i = 0; i < n; i++) {
        acc = fold_pair(acc, i);
    }
    printf("%llu\n", (unsigned long long)acc);
    return 0;
}
