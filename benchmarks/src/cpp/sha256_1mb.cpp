#include <cstdint>
#include <cstdio>
#include <vector>

static inline uint32_t rotr32(uint32_t x, uint32_t n) {
    return (x >> n) | (x << (32u - n));
}

static void sha256_compress(uint32_t state[8], const uint32_t k_tbl[64], uint32_t w[64], const uint8_t *block, uint64_t off) {
    for (uint64_t i = 0; i < 16; i++) {
        uint64_t j = off + i * 4;
        w[i] = ((uint32_t)block[j] << 24) | ((uint32_t)block[j + 1] << 16) |
               ((uint32_t)block[j + 2] << 8) | (uint32_t)block[j + 3];
    }
    for (uint64_t t = 16; t < 64; t++) {
        uint32_t x0 = w[t - 15];
        uint32_t s0 = rotr32(x0, 7) ^ rotr32(x0, 18) ^ (x0 >> 3);
        uint32_t x1 = w[t - 2];
        uint32_t s1 = rotr32(x1, 17) ^ rotr32(x1, 19) ^ (x1 >> 10);
        w[t] = w[t - 16] + s0 + w[t - 7] + s1;
    }
    uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
    uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
    for (uint64_t r = 0; r < 64; r++) {
        uint32_t s1 = rotr32(e, 6) ^ rotr32(e, 11) ^ rotr32(e, 25);
        uint32_t ch = (e & f) ^ ((e ^ 0xffffffffu) & g);
        uint32_t temp1 = h + s1 + ch + k_tbl[r] + w[r];
        uint32_t s0 = rotr32(a, 2) ^ rotr32(a, 13) ^ rotr32(a, 22);
        uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
        uint32_t temp2 = s0 + maj;
        h = g; g = f; f = e; e = d + temp1;
        d = c; c = b; b = a; a = temp1 + temp2;
    }
    state[0] += a; state[1] += b; state[2] += c; state[3] += d;
    state[4] += e; state[5] += f; state[6] += g; state[7] += h;
}

int main() {
    static const uint32_t k_tbl[64] = {
        0x428a2f98u, 0x71374491u, 0xb5c0fbcfu, 0xe9b5dba5u,
        0x3956c25bu, 0x59f111f1u, 0x923f82a4u, 0xab1c5ed5u,
        0xd807aa98u, 0x12835b01u, 0x243185beu, 0x550c7dc3u,
        0x72be5d74u, 0x80deb1feu, 0x9bdc06a7u, 0xc19bf174u,
        0xe49b69c1u, 0xefbe4786u, 0x0fc19dc6u, 0x240ca1ccu,
        0x2de92c6fu, 0x4a7484aau, 0x5cb0a9dcu, 0x76f988dau,
        0x983e5152u, 0xa831c66du, 0xb00327c8u, 0xbf597fc7u,
        0xc6e00bf3u, 0xd5a79147u, 0x06ca6351u, 0x14292967u,
        0x27b70a85u, 0x2e1b2138u, 0x4d2c6dfcu, 0x53380d13u,
        0x650a7354u, 0x766a0abbu, 0x81c2c92eu, 0x92722c85u,
        0xa2bfe8a1u, 0xa81a664bu, 0xc24b8b70u, 0xc76c51a3u,
        0xd192e819u, 0xd6990624u, 0xf40e3585u, 0x106aa070u,
        0x19a4c116u, 0x1e376c08u, 0x2748774cu, 0x34b0bcb5u,
        0x391c0cb3u, 0x4ed8aa4au, 0x5b9cca4fu, 0x682e6ff3u,
        0x748f82eeu, 0x78a5636fu, 0x84c87814u, 0x8cc70208u,
        0x90befffau, 0xa4506cebu, 0xbef9a3f7u, 0xc67178f2u
    };
    const uint64_t n = 1048576ULL;
    std::vector<uint8_t> buf(n);
    for (uint64_t i = 0; i < n; i++) {
        buf[i] = static_cast<uint8_t>((i * 131ULL + 17ULL) & 255ULL);
    }
    uint8_t pad[64] = {0};
    pad[0] = 0x80u;
    pad[61] = 0x80u;

    uint32_t state[8] = {0};
    uint32_t w[64] = {0};
    for (uint64_t round = 0; round < 16; round++) {
        buf[round] ^= static_cast<uint8_t>((round + 1ULL) & 255ULL);
        state[0] = 0x6a09e667u; state[1] = 0xbb67ae85u;
        state[2] = 0x3c6ef372u; state[3] = 0xa54ff53au;
        state[4] = 0x510e527fu; state[5] = 0x9b05688cu;
        state[6] = 0x1f83d9abu; state[7] = 0x5be0cd19u;
        for (uint64_t off = 0; off < n; off += 64) {
            sha256_compress(state, k_tbl, w, buf.data(), off);
        }
        sha256_compress(state, k_tbl, w, pad, 0);
        for (uint64_t di = 0; di < 8; di++) {
            uint32_t v = state[di];
            buf[di * 4] = static_cast<uint8_t>((v >> 24) & 255u);
            buf[di * 4 + 1] = static_cast<uint8_t>((v >> 16) & 255u);
            buf[di * 4 + 2] = static_cast<uint8_t>((v >> 8) & 255u);
            buf[di * 4 + 3] = static_cast<uint8_t>(v & 255u);
        }
    }
    for (int i = 0; i < 8; i++) std::printf("%08x", state[i]);
    std::putchar('\n');
    return 0;
}
