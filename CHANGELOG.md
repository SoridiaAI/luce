# Changelog

All notable changes to Luce are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added

- **Precompiled standard library.** `LUCE_STD_STORE` points to a precompiled `std-store`. On the benchmark suite, cold builds take 4.71 to 5.32 s and warm rebuilds take 0.83 to 0.94 s.
- **Native backend tuning** for byte and bit oriented loops. Compared with the previous build, `sha256_1mb` is 2.46 times faster (524.27 ms to 213.31 ms) and `stream_parse` is 1.31 times faster (129.16 ms to 98.23 ms).
- **Luce Audit in English.** The human-readable audit report is now in English. Command-line flags and JSON keys are unchanged.

### Benchmarks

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

See [docs/benchmarks.md](docs/benchmarks.md).

## [0.1.1] - 2026-12-26

### Fixed

- **Zero-Clang default on Linux x86-64.** `luce run` and `luce build` now automatically fall back to the system `cc` / `gcc` linker driver when `clang` is not installed, so native x86-64 builds work out of the box with zero Clang/LLVM dependency.
- **Per-user cache directory.** Default per-user cache and telemetry paths now use `~/.cache/luce` (`$XDG_CACHE_HOME/luce`, `%LOCALAPPDATA%\luce\cache`) and `~/.luce` instead of legacy cache directory names.

## [0.1.0] - 2026-12-26

First public snapshot of Luce by Soridia.

### Added

- **Zero-LLVM native x86-64 backend.** Programs are compiled to native Linux x86-64 machine code without LLVM.
- **Self-hosted compiler.** The compiler is written in Luce and builds itself: Stage 1 builds Stage 2 from the compiler sources.
- **Reproducible self-hosting.** A cold Stage 2 build (fresh build store) and a warm Stage 2 build (reused build store) produce byte-identical binaries, verified by comparing SHA-256 hashes (`cold == warm`). See [docs/reproducibility.md](docs/reproducibility.md).
- **Luce Audit** (`luce audit`), with `--strict-zero-llvm`, which checks a binary for LLVM libraries in `DT_NEEDED`, LLVM symbols and `libLLVM` loader strings, and exits with code 3 if any is found. It can also scan sources for dead code and unused private items. See [docs/luce-audit.md](docs/luce-audit.md).
- **Static Luce runtime** `libluce_rt.a`, linked statically into compiled programs.
- **Clean ELF output.** Compiled programs have no text relocations (`DT_TEXTREL = 0`).
- **Public benchmark suite** comparing Luce, upstream Blood, Rust, C and C++, with a strict output parity gate and a bit-exact IEEE-754 check. See [docs/benchmarks.md](docs/benchmarks.md) and [benchmarks/](benchmarks/README.md).
- **Examples** in [examples/](examples/README.md), each compiled, run and audited.
- **Documentation** for the quickstart, Luce Audit, reproducibility, benchmarks and the Soridia ecosystem, plus [SKILL.md](SKILL.md) for AI coding agents.

### Attribution

- Luce is derived from the MIT-licensed Blood compiler by Anomaly. See [LICENSE](LICENSE) and [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

[Unreleased]: https://github.com/SoridiaAI/luce/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/SoridiaAI/luce/releases/tag/v0.1.0
