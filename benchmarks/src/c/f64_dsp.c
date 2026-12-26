#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

__attribute__((noinline))
static void mix_buf(double *out, const double *a, const double *b, uint64_t n, double g1, double g2) {
    for (uint64_t i = 0; i < n; i++) {
        out[i] = a[i] * g1 + b[i] * g2;
    }
}

int main(void) {
    const uint64_t n = 1000000ULL;
    double *a = (double *)malloc(n * sizeof(double));
    double *b = (double *)malloc(n * sizeof(double));
    double *out = (double *)calloc(n, sizeof(double));
    for (uint64_t k = 0; k < n; k++) {
        a[k] = (double)(k & 255ULL) * 0.00390625;
        b[k] = (double)((k * 3ULL) & 255ULL) * 0.00390625;
    }
    for (uint64_t r = 0; r < 40; r++) {
        asm volatile("" : "+r"(out), "+r"(a), "+r"(b) :: "memory");
        mix_buf(out, a, b, n, 0.625, 0.375);
    }
    double s = out[0] + out[12345] + out[999999];
    uint64_t bits = 0;
    memcpy(&bits, &s, sizeof(bits));
    printf("bits=%llu\n", (unsigned long long)bits);
    free(a); free(b); free(out);
    return 0;
}
