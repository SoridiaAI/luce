#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

__attribute__((noinline))
static uint64_t sieve_count(uint64_t limit) {
    uint8_t *flags = (uint8_t *)malloc(limit + 1);
    memset(flags, 1, limit + 1);
    flags[0] = 0;
    flags[1] = 0;
    for (uint64_t p = 2; p * p <= limit; p++) {
        if (flags[p] != 0) {
            for (uint64_t m = p * p; m <= limit; m += p) {
                flags[m] = 0;
            }
        }
    }
    uint64_t count = 0;
    for (uint64_t k = 2; k <= limit; k++) {
        if (flags[k] != 0) count++;
    }
    free(flags);
    return count;
}

int main(void) {
    uint64_t total = 0;
    for (uint64_t r = 0; r < 20; r++) {
        uint64_t lim = 2000000ULL;
        asm volatile("" : "+r"(lim) :: "memory");
        total += sieve_count(lim);
    }
    printf("%llu\n", (unsigned long long)total);
    return 0;
}
