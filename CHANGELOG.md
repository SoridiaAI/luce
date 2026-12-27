# Changelog

All notable changes to Luce are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

Nothing yet.

## [0.2.0] - 2026-12-27
Self-hosted native x86-64 compiler. Faster rebuilds, built-in `luce audit`, native `luce test`. MIT.

### Highlights

- **Fast rebuilds.** `sieve`: 0.53 s after a 1-function edit, 0.02 s with no change, 3.40 s compiler time on a cold build (7.34 s total elapsed).
- **Precompiled standard library.** `libluce_std.a` (3.99 MiB) and `std_store/` ship in the archive. The compiler finds them next to its own binary: no `LUCE_STD_STORE` needed.
- **Built-in `luce audit`.** Binary footprint, dynamic dependencies, symbols, native-code check, and dead or unused source code with `--source`.
- **`luce test`** resolves the standard library natively. Reluce test suite: 9/9 passed.
- **`luce lint --fix --dry-run --json`.** Preview and machine-readable fixes.
- **Build reports.** `luce build --stats`, `--memory-report`, `--explain-rebuild`.
- **Self-hosted, bit for bit.** Stage 2 and Stage 3 are identical, SHA-256 `2c6dcf7007e414b9b5182cbb2b5bf49b83d59e90facfdea30f94bdecade9a78f`.
- **Memory safety** checked at compile time (ownership and borrows), no garbage collector. Explicit `needs`, `fails` and `provide` effects.

Linux x86-64 is the first target available in v0.2.0.

### Install

```sh
curl -fsSL https://github.com/SoridiaAI/luce/releases/download/v0.2.0/luce-0.2.0-linux-x86_64.tar.gz | tar -xz
./luce-0.2.0-linux-x86_64/install.sh
export PATH="$HOME/.local/luce/bin:$PATH"
luce --version
```

### Archive

`luce-0.2.0-linux-x86_64.tar.gz`: `bin/luce`, `lib/libluce_std.a`, `lib/libluce_rt.a`, `std_store/`, `install.sh`, `README.md`, `LICENSE`, `THIRD-PARTY-NOTICES.md`. Checksums in `SHA256SUMS.txt`.

## [0.1.2] - 2026-12-26

Maintenance release of Luce, the self-hosted native x86-64 compiler by Soridia, with compile-time ownership and borrow checking (no garbage collector) and explicit `needs`, `fails` and `provide` effects.

### Changed

- **Internal identifier cleanup.** Internal compiler, standard library and runtime identifiers now use Luce names throughout the source tree (2,096 files). The prebuilt compiler, the static runtime `libluce_rt.a` and the precompiled standard library (`std_store`) shipped in this release are built from the cleaned sources.
- **Documentation.** README, guides and `luce audit` documentation present Luce as a self-hosted native x86-64 compiler and describe `luce audit` as a built-in command of Luce.

### Verified

- **Byte-identical three-stage bootstrap.** Stage 2 and Stage 3 of the cleaned compiler are byte-identical (SHA-256 `82c72b02dff490c273a6118e72547e9dcc97b91ce2adb4e105f5db5644371d19`).
- **Built-in `luce audit`.** The release compiler passes `luce audit --strict-zero-llvm`, links only `libm.so.6` and `libc.so.6`, and has `DT_TEXTREL = 0`.

## [0.1.1] - 2026-12-26

### Fixed

- **Zero-Clang default on Linux x86-64.** `luce run` and `luce build` now automatically fall back to the system `cc` / `gcc` linker driver when `clang` is not installed, so native x86-64 builds work out of the box with zero Clang/LLVM dependency.
- **Per-user cache directory.** Default per-user cache and telemetry paths now use `~/.cache/luce` (`$XDG_CACHE_HOME/luce`, `%LOCALAPPDATA%\luce\cache`) and `~/.luce` instead of legacy cache directory names.

## [0.1.0] - 2026-12-26

First public snapshot of Luce by Soridia.

### Added

- **Native x86-64 backend.** Programs are compiled directly to native Linux x86-64 machine code by the Luce backend.
- **Self-hosted compiler.** The compiler is written in Luce and builds itself: Stage 1 builds Stage 2 from the compiler sources.
- **Reproducible self-hosting.** A cold Stage 2 build (fresh build store) and a warm Stage 2 build (reused build store) produce byte-identical binaries, verified by comparing SHA-256 hashes (`cold == warm`). See [docs/reproducibility.md](docs/reproducibility.md).
- **Built-in `luce audit`** binary verification, which reports a binary's dynamic dependencies, size and ELF sections and, with `--strict-zero-llvm`, exits with code 3 if the binary contains an artifact of an external compiler backend. It can also scan sources for dead code and unused private items. See [docs/luce-audit.md](docs/luce-audit.md).
- **Static Luce runtime** `libluce_rt.a`, linked statically into compiled programs.
- **Clean ELF output.** Compiled programs have no text relocations (`DT_TEXTREL = 0`).
- **Public benchmark suite** comparing Luce, upstream Blood, Rust, C and C++, with a strict output parity gate and a bit-exact IEEE-754 check. See [docs/benchmarks.md](docs/benchmarks.md) and [benchmarks/](benchmarks/README.md).
- **Examples** in [examples/](examples/README.md), each compiled, run and audited.
- **Documentation** for the quickstart, `luce audit`, reproducibility, benchmarks and the Soridia ecosystem, plus [SKILL.md](SKILL.md) for AI coding agents.

[Unreleased]: https://github.com/SoridiaAI/luce/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/SoridiaAI/luce/compare/v0.1.2...v0.2.0
[0.1.2]: https://github.com/SoridiaAI/luce/compare/v0.1.1...v0.1.2
[0.1.1]: https://github.com/SoridiaAI/luce/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/SoridiaAI/luce/releases/tag/v0.1.0
