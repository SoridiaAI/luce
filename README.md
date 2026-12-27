<p align="center">
  <img src="assets/luce-readme-banner-1280x320.png" alt="Luce by Soridia" width="100%">
</p>

<h1 align="center">Luce</h1>

<p align="center"><strong>A self-hosted, native x86-64 systems programming language and compiler.</strong><br>Code, built lean.</p>

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-native-x86-64-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-native-x86-64-light.png"><img src="assets/badges/badge-native-x86-64-light.png" alt="Native x86-64" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-self-hosted-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-self-hosted-light.png"><img src="assets/badges/badge-self-hosted-light.png" alt="Self-hosted" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-static-runtime-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-static-runtime-light.png"><img src="assets/badges/badge-static-runtime-light.png" alt="Static runtime" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-mit-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-mit-light.png"><img src="assets/badges/badge-mit-light.png" alt="MIT license" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-pre-alpha-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-pre-alpha-light.png"><img src="assets/badges/badge-pre-alpha-light.png" alt="Pre-alpha" height="26"></picture>
</p>

<p align="center">
  <a href="#install">Install</a> &middot;
  <a href="#the-built-in-toolchain">Toolchain</a> &middot;
  <a href="docs/luce-audit.md"><code>luce audit</code></a> &middot;
  <a href="#compile-speed">Compile speed</a> &middot;
  <a href="docs/benchmarks.md">Benchmarks</a> &middot;
  <a href="docs/reproducibility.md">Reproducibility</a> &middot;
  <a href="CHANGELOG.md">Changelog</a>
</p>

**Luce v0.2.0** is a systems language by [Soridia](https://soridia.com) with its own compiler, written in Luce. It compiles programs to native x86-64 executables, checks memory safety at compile time, and ships its tools in one command: build, run, test, lint and the built-in `luce audit`. MIT license.

| | v0.2.0 |
|---|---|
| Rebuild after a 1-function edit (`sieve`) | **0.53 s** |
| Rebuild with no change (`sieve`) | **0.02 s** |
| Cold build (`sieve`, empty cache) | **3.40 s** compiler time, 7.34 s total elapsed |
| Self-hosted | Stage 2 and Stage 3 binaries identical, SHA-256 `2c6dcf70…` |
| Memory safety | Ownership and borrow checking, no garbage collector |

Medians of 3 runs on Linux x86-64. Linux x86-64 is the first target available in v0.2.0.

> [!NOTE]
> Luce is pre-alpha. Commands, output and layout can still change before 1.0.

## Install

One command installs the compiler, the static runtime, the precompiled standard library (`std_store/` and `libluce_std.a`) and the built-in tools:

```sh
curl -fsSL https://github.com/SoridiaAI/luce/releases/download/v0.2.0/luce-0.2.0-linux-x86_64.tar.gz | tar -xz
./luce-0.2.0-linux-x86_64/install.sh
export PATH="$HOME/.local/luce/bin:$PATH"
luce --version
# luce 0.2.0 (Soridia; ...)
```

`install.sh` installs to `~/.local/luce` (`PREFIX=/your/path` to change it). The compiler finds its standard library and runtime next to its own binary, so no other variable is needed. You need Linux x86-64 and `binutils` (`readelf`, `nm`, `strings`) for `luce audit`.

## First program

```sh
luce new hello_ws --workspace
cd hello_ws
luce new app
```

Add `"app"` to the members in `workspace.luce`:

```text
Workspace {
    members: ["app"]
}
```

`luce new app` already writes a working `app/main.luce`. Build, run, test and audit it:

```sh
luce build app.main -o hello
./hello
# hello from app

luce test
luce audit ./hello
luce audit --source app
```

Details: [docs/quickstart.md](docs/quickstart.md). More programs: [examples/](examples/README.md).

## The built-in toolchain

| Command | What it does |
|---|---|
| `luce new PATH` | Creates a package, library (`--lib`) or workspace (`--workspace`). |
| `luce check` | Checks types, ownership and effects without producing a binary. |
| `luce build ENTRY -o OUT` | Compiles a native x86-64 binary. `--stats`, `--memory-report` and `--explain-rebuild` show what the build did. |
| `luce run ENTRY` | Builds and runs a program. |
| `luce test` | Builds and runs the `test "..." { ... }` blocks of the project. |
| `luce lint` | Reports soundness, style and dead-code issues. `--fix` applies fixes, `--dry-run` previews them, `--json` prints machine-readable output. |
| `luce audit` | Built-in audit of binaries and sources (see below). |

`luce <command> -h` shows the options of one command. `luce guide` opens the built-in language guide.

## `luce audit`: built-in

`luce audit` is part of Luce itself. It checks:

- **Binary footprint.** File size and the size of each ELF section group (code, read-only data, writable data, debug and symbol tables).
- **Dependencies.** The dynamic libraries the binary needs. A Luce program links its runtime statically and depends only on `libc` (and `libm` for math).
- **Native code.** That the binary is self-contained native code, with no dependency, symbol or loader from an external compiler backend.
- **Dead and unused code.** With `--source PATH`, dead branches, loops that never run, unreachable code, and unused private functions and constants.

```sh
luce audit ./hello
```

```text
Luce Audit Report
=================
Binary: ./hello
  Size:        410 KiB (420096 bytes)
  Libraries:   libc.so.6
  Sections:    .text=363 KiB, .rodata=31 KiB, .got=344 B (lean), .eh_frame=0 KiB, .symtab=1 KiB, .debug=0 KiB
  Symbols:     total=41, luce=0, llvm=0
  Native:      PASS (0 LLVM dependencies, 0 LLVM symbols)
Verdict: PASS
```

Details: [docs/luce-audit.md](docs/luce-audit.md).

## Language

- **Memory safety without a garbage collector.** Each value has one owner. Other code reads or modifies it only through a checked borrow (`mut` for exclusive access, `move` to transfer ownership). Errors are refused at compile time, and programs never pause for garbage collection.
- **Visible effects.** A function lists the services it needs in `needs { ... }` (output, files, clock) and the errors it can raise in `fails { ... }`. The caller supplies services with `provide { ... }`, so a test can use a fixed clock.
- **Errors and cleanup.** `?` passes an error to the caller, `??` gives a default, `try`/`catch` handles it. `defer` and `errdefer` release resources on exit.

```luce
namespace hello;

// Writes one line to standard output and exits with status 0.
pub fn main() -> u8 needs { std.sys.Stdio } {
    let _ = try std.sys.Stdio.write_out("Hello from Luce\n")
    0u8
}
```

## How the compiler works

1. **Front end.** Parses the `.luce` sources and checks names, types, ownership and effects.
2. **Own IR.** Lowers checked programs to the Luce IR, verified before code generation.
3. **Optimizer and register allocator.** Optimizes the IR, assigns CPU registers and lays out stack frames.
4. **Native ELF emitter.** Writes x86-64 machine code and the ELF executable directly. The runtime `libluce_rt.a` is linked statically.
5. **Self-hosted.** The compiler builds itself from this repository. Stage 2 and Stage 3 are byte-identical. See [docs/reproducibility.md](docs/reproducibility.md).

## Compile speed

| `sieve` build | Time | Peak memory |
|---|---:|---:|
| Cold, empty cache | 3.40 s compiler time (7.34 s total elapsed) | 267 MiB |
| After a 1-function edit | 0.53 s | 135 MiB |
| No change | 0.02 s | 69 MiB |

Medians of 3 runs, Linux x86-64, with the precompiled standard library shipped in the release.

## Runtime benchmarks

The public suite compares five compilers on the same machine with the same algorithms: Luce (native x86-64 backend), upstream Blood (LLVM backend), Rust (`rustc -C opt-level=3`), C (`gcc -O3`) and C++ (`g++ -O3`). Every benchmark must print byte-identical output across all five before any timing is recorded. Timings are medians of 7 interleaved rounds after 1 warmup pass. These results were measured with Luce v0.1.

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

Median execution time in milliseconds, lower is better. Bold marks the fastest result in each row. Luce is faster than Blood v0.0.23 on 7 of 10 benchmarks, faster than Rust 1.85.1 on 8 of 10, faster than gcc -O3 on 5 of 10 and faster than g++ -O3 on 6 of 10. On `sha256_1mb` and `stream_parse`, Luce is still about 3 to 4 times slower than gcc -O3.

```sh
cd benchmarks
export LUCE_BIN=/path/to/luce
export LUCE_STD_STORE=/path/to/luce/std_store
export LUCE_STATIC_RUNTIME=/path/to/luce/lib/libluce_rt.a
export UPSTREAM_COMPILER=/path/to/blood
python3 run_benchmarks.py
```

Protocol, hardware and full tables: [docs/benchmarks.md](docs/benchmarks.md).

## Build the compiler from source

```sh
git clone https://github.com/SoridiaAI/luce.git
cd luce
luce build luce.drive.main --db .luce/selfhost_db -o luce_stage2
```

See [docs/reproducibility.md](docs/reproducibility.md) for the three-stage bootstrap.

## Ecosystem

| Project | What it is | Status |
|---|---|---|
| **Luce** | Self-hosted native x86-64 systems language and compiler, with built-in `luce audit` | Pre-alpha, in this repository |
| **Reluce** | *Bring your code to Luce.* Migration tool | Planned |
| **Coluce** | *Build together.* Official Luce package manager and registry | Planned |
| **Facette** | Visual binary explorer written in Luce | Planned |

See [docs/ecosystem.md](docs/ecosystem.md).

## Repository layout

| Path | Contents |
|---|---|
| [`compiler/`](compiler/) | Self-hosted Luce compiler sources (`.luce`) |
| [`std/`](std/) | Standard library sources (`.luce`) |
| [`pkg/`](pkg/) | Workspace packages used by the compiler |
| [`tools/luce/rt_static/`](tools/luce/rt_static/) | Static C runtime sources |
| [`docs/`](docs/quickstart.md) | Quickstart, `luce audit`, reproducibility, benchmarks, ecosystem |
| [`examples/`](examples/README.md) | Small runnable programs |
| [`benchmarks/`](benchmarks/README.md) | Public benchmark suite and verified results |
| [`SKILL.md`](SKILL.md) | Guide for AI coding agents |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md). Report vulnerabilities privately to [security@soridia.com](mailto:security@soridia.com); see [SECURITY.md](SECURITY.md). Questions: [luce@soridia.com](mailto:luce@soridia.com). X: [@Luce_Lang](https://x.com/Luce_Lang).

## License

Luce is released under the [MIT License](LICENSE). Third-party works are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

<p align="center"><sub>Luce is made by <a href="https://soridia.com">Soridia</a>. Code, built lean.</sub></p>
