# Luce public benchmarks

This folder holds the public benchmark suite described in [docs/benchmarks.md](../docs/benchmarks.md).

## Contents

This folder contains the verified `v21_opt` suite:

| Path | Contents |
|---|---|
| `run_benchmarks.py` | Runner: compile, output parity gate, bit-exact IEEE-754 check, native binary audit with `luce audit`, 1 warmup pass and 7 interleaved rounds |
| `src/luce/` | Benchmark sources in Luce (`.luce`), also compiled by the upstream compiler used for comparison |
| `src/c/` | Same algorithms in C (`gcc -O3`) |
| `src/cpp/` | Same algorithms in C++ (`g++ -O3`) |
| `src/rust/` | Same algorithms in Rust (`rustc -C opt-level=3`) |
| `results.json` | Verified `v21_opt` measurements: hardware and compiler metadata, per-round timings, medians, sizes, compile times and audit results |
| `audit/` | `luce audit --strict-zero-llvm` JSON reports for the Luce binaries |
| `MD5SUMS.txt` | Checksums of the files in this folder |

## Run

Requirements: Linux x86-64, `python3`, `gcc`, `g++`, `rustc`, `binutils`, the Luce compiler with its precompiled standard library, and upstream Blood for the comparison.

```sh
cd benchmarks
export LUCE_BIN=/path/to/luce
export LUCE_STD_STORE=/path/to/luce/std-store
export LUCE_STATIC_RUNTIME=/path/to/luce/libluce_rt.a
export UPSTREAM_COMPILER=/path/to/blood
python3 run_benchmarks.py
```

All paths used by the runner are relative to this folder or set with these environment variables. Scratch files go to `work/`, and the new measurements and audit reports go to `out/`, so the verified `results.json` is not overwritten. If `clang` is not installed, the runner creates a small `clang` shim that forwards to `gcc`, as in the reference run.

## Results

Median execution time in milliseconds, lower is better. Bold marks the fastest result in each row.

| Benchmark | Luce v0.1 | Blood v0.0.23 | Rust 1.85.1 | C (gcc -O3) | C++ (g++ -O3) |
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

Full tables, including ranges, binary sizes and compile times, are in [docs/benchmarks.md](../docs/benchmarks.md).
