#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>

__attribute__((noinline))
static void mix_buf(std::vector<double> &out, const std::vector<double> &a, const std::vector<double> &b, double g1, double g2) {
    const uint64_t n = a.size();
    double *op = out.data();
    const double *ap = a.data();
    const double *bp = b.data();
    for (uint64_t i = 0; i < n; i++) {
        op[i] = ap[i] * g1 + bp[i] * g2;
    }
}

int main() {
    const uint64_t n = 1000000ULL;
    std::vector<double> a(n), b(n), out(n, 0.0);
    for (uint64_t k = 0; k < n; k++) {
        a[k] = static_cast<double>(k & 255ULL) * 0.00390625;
        b[k] = static_cast<double>((k * 3ULL) & 255ULL) * 0.00390625;
    }
    for (uint64_t r = 0; r < 40; r++) {
        double *op = out.data();
        asm volatile("" : "+r"(op) :: "memory");
        mix_buf(out, a, b, 0.625, 0.375);
    }
    double s = out[0] + out[12345] + out[999999];
    uint64_t bits = 0;
    std::memcpy(&bits, &s, sizeof(bits));
    std::printf("bits=%llu\n", (unsigned long long)bits);
    return 0;
}
