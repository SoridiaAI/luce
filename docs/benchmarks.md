# Benchmarks

This page describes how the public Luce benchmark suite is run, so that anyone can repeat it and check the results.

## Fairness rules

- **Same machine.** All compilers run on the same host, one after another, in the same session.
- **Same algorithms.** Each benchmark is written once per language with the same algorithm, the same input sizes and the same output.
- **Release settings.** Each compiler uses its normal optimized settings, listed below.
- **Output parity first.** Before any timing, every benchmark is run with all five compilers, and the standard output must be byte-identical across all of them. A mismatch stops the run.
- **Bit-exact floating point.** The `f64_dsp_dump` program writes 1,000,000 floating-point samples. The SHA-256 hash of its output must be identical for all five compilers, which proves the IEEE-754 results are bit-exact.
- **Interleaved timing.** After 1 warmup pass, 7 rounds run all five compilers, and the starting compiler rotates each round to spread out thermal and load effects. The reported time is the median, with the minimum and maximum.
- **Native binary verification.** Every Luce binary is checked with `luce audit --strict-zero-llvm`, `ldd` and `readelf -d` (`DT_TEXTREL`).

## Compilers

| Compiler | Backend | Flags |
|---|---|---|
| Luce | Native x86-64, static `libluce_rt.a` | `luce build bench_split.main --db DIR -o OUT` |
| Blood (upstream) | LLVM | `blood build bench_split.main --release --db DIR -o OUT` |
| Rust | LLVM | `rustc -C opt-level=3` |
| C | GCC | `gcc -O3` |
| C++ | GCC | `g++ -O3` |

The exact compiler versions used for a run are recorded in that run's `results.json`.

## Hardware and system

The reference measurements are made on:

- CPU: Intel Xeon Processor, 8 vCPUs, x86-64
- Memory: 15 GiB
- System: Debian GNU/Linux 13 (trixie), Linux kernel 6.12.115+

## Benchmarks

| Benchmark | Workload |
|---|---|
| `sieve` | Sieve of Eratosthenes up to 2,000,000, repeated |
| `dot_u64` | Dot product of 64-bit integer arrays |
| `vec1m50_fair` | Vector growth and summation |
| `sum_fair` | Integer summation loop |
| `inline_helpers` | Small helper functions called in a loop |
| `fib` | Recursive Fibonacci |
| `comb` | Combinatorial counting |
| `f64_dsp` | Floating-point mixing of two audio buffers |
| `stream_parse` | Byte-by-byte parsing loop |
| `sha256_1mb` | SHA-256 over 1 MiB, with 32-bit rotates and array indexing |

The suite also builds `f64_dsp_dump`, which is used only for the bit-exact check.

## Results

### Median execution time (ms)

| Benchmark | Luce | Blood v0.0.23 | Rust 1.85.1 | C (gcc -O3) | C++ (g++ -O3) |
|---|---:|---:|---:|---:|---:|
| `sha256_1mb` | 213.31 | 76.61 | 71.25 | 68.93 | **68.93** |
| `stream_parse` | 98.23 | 28.50 | 25.12 | **23.71** | 28.29 |
| `f64_dsp` | 46.05 | 48.48 | 48.17 | **44.04** | 46.46 |
| `sieve` | **63.82** | 141.38 | 99.64 | 73.56 | 74.54 |
| `dot_u64` | 31.75 | **28.05** | 38.16 | 33.56 | 37.65 |
| `vec1m50_fair` | **18.54** | 19.77 | 19.11 | 22.21 | 19.68 |
| `sum_fair` | **66.46** | 68.81 | 70.89 | 72.81 | 74.03 |
| `fib` | 78.81 | 139.31 | 110.40 | 52.92 | **52.34** |
| `comb` | 340.82 | 391.98 | 366.46 | 317.27 | **316.99** |
| `inline_helpers` | **237.93** | 343.30 | 352.57 | 351.78 | 351.75 |

Median execution time in milliseconds, lower is better. Bold marks the fastest result in each row. Luce is faster than Blood v0.0.23 on 7 of 10 benchmarks, faster than Rust 1.85.1 on 8 of 10, faster than gcc -O3 on 5 of 10 and faster than g++ -O3 on 6 of 10. On `sha256_1mb` and `stream_parse`, Luce is still about 3 to 4 times slower than gcc -O3.

### Minimum and maximum over 7 rounds (ms)

| Benchmark | Luce | Blood v0.0.23 | Rust 1.85.1 | C (gcc -O3) | C++ (g++ -O3) |
|---|---:|---:|---:|---:|---:|
| `sha256_1mb` | 205.28 - 250.93 | 75.35 - 81.47 | 69.48 - 81.38 | 65.70 - 84.14 | 67.16 - 96.59 |
| `stream_parse` | 96.55 - 102.71 | 27.78 - 30.68 | 24.99 - 26.51 | 22.86 - 34.60 | 28.17 - 30.78 |
| `f64_dsp` | 40.74 - 49.03 | 42.47 - 49.96 | 44.33 - 49.45 | 41.58 - 47.28 | 44.29 - 51.27 |
| `sieve` | 56.30 - 66.88 | 139.04 - 156.92 | 95.64 - 111.60 | 71.01 - 86.35 | 72.84 - 90.49 |
| `dot_u64` | 27.33 - 34.19 | 26.69 - 34.10 | 31.20 - 40.02 | 30.15 - 35.16 | 32.47 - 40.29 |
| `vec1m50_fair` | 17.03 - 20.48 | 17.34 - 22.39 | 17.62 - 20.88 | 17.81 - 27.20 | 18.44 - 21.91 |
| `sum_fair` | 64.33 - 72.55 | 65.81 - 73.94 | 66.96 - 85.29 | 69.34 - 78.54 | 72.56 - 85.09 |
| `fib` | 78.02 - 82.24 | 135.08 - 142.84 | 109.30 - 111.62 | 51.62 - 56.02 | 51.77 - 56.15 |
| `comb` | 339.10 - 342.54 | 389.77 - 398.66 | 364.44 - 371.34 | 316.27 - 333.85 | 315.10 - 319.02 |
| `inline_helpers` | 235.44 - 250.03 | 342.35 - 346.14 | 351.25 - 356.10 | 351.25 - 354.00 | 350.81 - 352.29 |

### Stripped binary size and clean compile time

Clean compile time means the standard library is compiled from source into a fresh build store.

| Benchmark | Luce size | Luce compile | Blood size | Blood compile | Rust size | Rust compile | C size | C compile | C++ size | C++ compile |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `sha256_1mb` | 478.2 KiB | 23.63 s | 218.3 KiB | 1.12 s | 390.5 KiB | 1.00 s | 14.2 KiB | 0.19 s | 14.3 KiB | 0.34 s |
| `stream_parse` | 462.2 KiB | 23.22 s | 218.2 KiB | 0.66 s | 386.5 KiB | 0.29 s | 14.1 KiB | 0.08 s | 18.3 KiB | 0.29 s |
| `f64_dsp` | 454.2 KiB | 18.04 s | 218.2 KiB | 0.65 s | 386.5 KiB | 0.28 s | 14.2 KiB | 0.05 s | 14.2 KiB | 0.19 s |
| `sieve` | 458.2 KiB | 16.95 s | 218.2 KiB | 0.63 s | 386.5 KiB | 0.25 s | 14.2 KiB | 0.07 s | 14.2 KiB | 0.20 s |
| `dot_u64` | 454.2 KiB | 17.09 s | 218.2 KiB | 0.62 s | 386.5 KiB | 0.25 s | 14.1 KiB | 0.05 s | 14.2 KiB | 0.17 s |
| `vec1m50_fair` | 450.2 KiB | 17.45 s | 218.2 KiB | 0.63 s | 386.5 KiB | 0.24 s | 14.1 KiB | 0.04 s | 14.2 KiB | 0.17 s |
| `sum_fair` | 450.2 KiB | 18.07 s | 218.2 KiB | 0.63 s | 386.5 KiB | 0.26 s | 14.1 KiB | 0.05 s | 14.2 KiB | 0.18 s |
| `fib` | 450.2 KiB | 19.13 s | 202.2 KiB | 0.62 s | 382.5 KiB | 0.21 s | 14.1 KiB | 0.08 s | 14.1 KiB | 0.10 s |
| `comb` | 450.2 KiB | 15.41 s | 202.2 KiB | 0.63 s | 382.5 KiB | 0.22 s | 14.1 KiB | 0.06 s | 14.1 KiB | 0.07 s |
| `inline_helpers` | 450.2 KiB | 16.06 s | 202.2 KiB | 0.66 s | 382.5 KiB | 0.23 s | 14.1 KiB | 0.04 s | 14.1 KiB | 0.05 s |

A warm rebuild of `f64_dsp` that reuses the build store takes 0.99 s with Luce.

### Compile time with the precompiled standard library

Set `LUCE_STD_STORE` to the precompiled standard library (`std-store`). Cold means a fresh workspace with no local `std/` directory and no build store. Warm means an immediate rebuild in the same workspace.

| Benchmark | Cold, precompiled std | Warm, precompiled std | Cold, std from source | Warm, std from source |
|---|---:|---:|---:|---:|
| `sha256_1mb` | 4.71 s | 0.94 s | 21.45 s | 0.98 s |
| `stream_parse` | 5.19 s | 0.85 s | 17.04 s | 0.94 s |
| `f64_dsp` | 5.32 s | 0.89 s | 19.70 s | 0.97 s |
| `sieve` | 5.11 s | 0.85 s | 21.50 s | 0.96 s |
| `dot_u64` | 5.12 s | 0.85 s | 18.55 s | 1.00 s |
| `vec1m50_fair` | 5.22 s | 0.83 s | 23.35 s | 0.98 s |
| `sum_fair` | 5.20 s | 0.86 s | 16.64 s | 0.95 s |
| `fib` | 5.04 s | 0.85 s | 18.63 s | 0.99 s |
| `comb` | 5.02 s | 0.83 s | 16.71 s | 0.98 s |
| `inline_helpers` | 5.10 s | 0.88 s | 20.69 s | 0.99 s |

With the precompiled standard library, cold builds take 4.71 to 5.32 s and warm rebuilds take 0.83 to 0.94 s, compared with about 15 to 24 s for a cold build that compiles the standard library from source.

### Verification

- Output parity: 10 of 10 benchmarks print identical standard output with all five compilers.
- Bit-exact IEEE-754: the 1,000,000 samples of `f64_dsp_dump` have the same SHA-256 hash for all five compilers.
- Native binary verification: 11 of 11 Luce benchmark binaries, the 6 end-to-end test binaries and the Stage 2 compiler pass `luce audit --strict-zero-llvm`, with `DT_TEXTREL = 0`.
- Stage 2 compiler: 153,360,640 bytes (146.26 MiB). The cold and warm Stage 2 builds have the same SHA-256 hash (`cold == warm`): `57ee65f47f7618a0b7430cda9ff81a092338cd7067e44d840f100cfd638096af`.

### Compiler versions

| Compiler | Version |
|---|---|
| Luce | `luce 0.1.0 (Soridia; #0ae07761, store vintage #ce5d0f30)` |
| Blood (upstream) | v0.0.23 |
| Rust | rustc 1.85.1 |
| C | gcc 14.2.0, `-O3` |
| C++ | g++ 14.2.0, `-O3` |

## Compile time

Compile time is measured for a clean build of each benchmark, and separately for a warm build that reuses the build store. Luce compile times depend on whether the standard library is compiled from source or loaded precompiled, so cold and warm times are always reported separately.

## Reproduction

The runner, sources and results live in [`benchmarks/`](../benchmarks/README.md).

```sh
# Requirements: python3, gcc, g++, rustc, binutils, the Luce compiler and upstream Blood
cd benchmarks

# Run the full suite: compile, parity gate, bit-exact check, audit, timing
python3 run_benchmarks.py

# Inspect the results
cat results.json
```

Check one Luce binary by hand:

```sh
python3 tools/luce/luce_audit.py benchmarks/out/sieve_luce --strict-zero-llvm
ldd benchmarks/out/sieve_luce
readelf -d benchmarks/out/sieve_luce | grep TEXTREL
```

Check the floating-point output by hand:

```sh
for c in luce blood rust c cpp; do
  benchmarks/out/f64_dsp_dump_$c | sha256sum
done
```

All five hashes must be identical.
