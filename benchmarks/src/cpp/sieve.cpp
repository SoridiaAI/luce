#include <cstdint>
#include <cstdio>
#include <vector>

__attribute__((noinline))
static uint64_t sieve_count(uint64_t limit) {
    std::vector<uint8_t> flags(limit + 1, 1);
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
    return count;
}

int main() {
    uint64_t total = 0;
    for (uint64_t r = 0; r < 20; r++) {
        uint64_t lim = 2000000ULL;
        asm volatile("" : "+r"(lim) :: "memory");
        total += sieve_count(lim);
    }
    std::printf("%llu\n", (unsigned long long)total);
    return 0;
}
