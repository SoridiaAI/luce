#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

__attribute__((noinline))
static uint64_t dot_pair(const uint64_t *a, const uint64_t *b, uint64_t start, uint64_t n) {
    uint64_t acc = 0;
    for (uint64_t i = start; i < n; i++) {
        acc += a[i] * b[i];
    }
    return acc;
}

int main(void) {
    const uint64_t n = 1000000ULL;
    uint64_t *a = (uint64_t *)malloc(n * sizeof(uint64_t));
    uint64_t *b = (uint64_t *)malloc(n * sizeof(uint64_t));
    for (uint64_t k = 0; k < n; k++) a[k] = k * 3ULL + 1ULL;
    for (uint64_t j = 0; j < n; j++) b[j] = j * 5ULL + 2ULL;
    uint64_t total = 0;
    for (uint64_t r = 0; r < 40; r++) {
        asm volatile("" : "+r"(a), "+r"(b) :: "memory");
        total += dot_pair(a, b, r & 0ULL, n);
    }
    printf("%llu\n", (unsigned long long)total);
    free(a); free(b);
    return 0;
}
