#include <stdint.h>
#include <stdio.h>

static uint64_t mix_loop(uint64_t n) {
    uint64_t acc = 0x12345678ULL;
    for (uint64_t i = 0; i < n; i++) {
        acc = (acc * 3ULL + i) ^ (i >> 3);
    }
    return acc;
}

static uint64_t fib(uint64_t n) {
    if (n < 2) return n;
    return fib(n - 1) + fib(n - 2);
}

int main(void) {
    uint64_t n1 = 200000000ULL, n2 = 38ULL;
    asm volatile("" : "+r"(n1), "+r"(n2));
    uint64_t a = mix_loop(n1);
    uint64_t b = fib(n2);
    printf("a=%llu b=%llu\n", (unsigned long long)a, (unsigned long long)b);
    return 0;
}
