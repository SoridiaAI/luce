#include <cstdint>
#include <cstdio>
#include <vector>

__attribute__((noinline))
static uint64_t dot_pair(const std::vector<uint64_t> &a, const std::vector<uint64_t> &b, uint64_t start) {
    uint64_t acc = 0;
    const uint64_t n = a.size();
    const uint64_t *ap = a.data(), *bp = b.data();
    for (uint64_t i = start; i < n; i++) {
        acc += ap[i] * bp[i];
    }
    return acc;
}

int main() {
    const uint64_t n = 1000000ULL;
    std::vector<uint64_t> a(n), b(n);
    for (uint64_t k = 0; k < n; k++) a[k] = k * 3ULL + 1ULL;
    for (uint64_t j = 0; j < n; j++) b[j] = j * 5ULL + 2ULL;
    uint64_t total = 0;
    for (uint64_t r = 0; r < 40; r++) {
        const uint64_t *ap = a.data(), *bp = b.data();
        asm volatile("" : "+r"(ap), "+r"(bp) :: "memory");
        total += dot_pair(a, b, r & 0ULL);
    }
    std::printf("%llu\n", (unsigned long long)total);
    return 0;
}
