#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

__attribute__((noinline))
static uint64_t vec_checksum_from(const uint64_t *s, uint64_t start, uint64_t n) {
    uint64_t acc = 0;
    for (uint64_t i = start; i < n; i++) {
        acc += s[i];
    }
    return acc;
}

int main(void) {
    const uint64_t n = 1000000ULL;
    uint64_t *arr = (uint64_t *)malloc(n * sizeof(uint64_t));
    for (uint64_t k = 0; k < n; k++) arr[k] = k * 3ULL + 1ULL;
    uint64_t total = 0;
    for (uint64_t r = 0; r < 50; r++) {
        asm volatile("" : "+r"(arr) :: "memory");
        total += vec_checksum_from(arr, r & 0ULL, n);
    }
    printf("%llu\n", (unsigned long long)total);
    free(arr);
    return 0;
}
