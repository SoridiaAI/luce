#include <cstdint>
#include <cstdio>
#include <vector>

__attribute__((noinline))
static uint64_t vec_checksum_from(const std::vector<uint64_t> &s, uint64_t start) {
    uint64_t acc = 0;
    const uint64_t n = s.size();
    const uint64_t *p = s.data();
    for (uint64_t i = start; i < n; i++) acc += p[i];
    return acc;
}

int main() {
    const uint64_t n = 1000000ULL;
    std::vector<uint64_t> arr(n);
    for (uint64_t k = 0; k < n; k++) arr[k] = k * 3ULL + 1ULL;
    uint64_t total = 0;
    for (uint64_t r = 0; r < 50; r++) {
        const uint64_t *p = arr.data();
        asm volatile("" : "+r"(p) :: "memory");
        total += vec_checksum_from(arr, r & 0ULL);
    }
    std::printf("%llu\n", (unsigned long long)total);
    return 0;
}
