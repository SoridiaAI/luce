<p align="center">
  <img src="assets/luce-readme-banner-1280x320.png" alt="Luce by Soridia" width="100%">
</p>

<h1 align="center">Luce</h1>

<p align="center"><strong>A zero-LLVM, native systems language and compiler.</strong><br>Code, built lean.</p>

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-zero-llvm-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-zero-llvm-light.png"><img src="assets/badges/badge-zero-llvm-light.png" alt="Zero LLVM" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-native-x86-64-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-native-x86-64-light.png"><img src="assets/badges/badge-native-x86-64-light.png" alt="Native x86-64" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-self-hosted-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-self-hosted-light.png"><img src="assets/badges/badge-self-hosted-light.png" alt="Self-hosted" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-static-runtime-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-static-runtime-light.png"><img src="assets/badges/badge-static-runtime-light.png" alt="Static runtime" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-mit-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-mit-light.png"><img src="assets/badges/badge-mit-light.png" alt="MIT license" height="26"></picture>
  <picture><source media="(prefers-color-scheme: dark)" srcset="assets/badges/badge-pre-alpha-dark.png"><source media="(prefers-color-scheme: light)" srcset="assets/badges/badge-pre-alpha-light.png"><img src="assets/badges/badge-pre-alpha-light.png" alt="Pre-alpha" height="26"></picture>
</p>

<p align="center">
  <a href="docs/quickstart.md">Quickstart</a> &middot;
  <a href="docs/luce-audit.md">Luce Audit</a> &middot;
  <a href="docs/reproducibility.md">Reproducibility</a> &middot;
  <a href="docs/benchmarks.md">Benchmarks</a> &middot;
  <a href="examples/README.md">Examples</a> &middot;
  <a href="docs/ecosystem.md">Ecosystem</a> &middot;
  <a href="CHANGELOG.md">Changelog</a>
</p>

> [!NOTE]
> Luce is pre-alpha. Commands, output and layout can still change before 1.0.

Luce compiles programs straight to native x86-64 machine code with its own backend. It does not use LLVM at any stage, and it ships a built-in checker, **Luce Audit**, so anyone can verify that claim on a compiled binary instead of taking it on trust.

## Why Luce

- **Zero LLVM.** Code generation goes through the Luce native backend. No `libLLVM` library, no LLVM symbols and no LLVM loader end up in the compiled programs.
- **Verifiable.** [`luce audit --strict-zero-llvm`](docs/luce-audit.md) inspects a binary and exits with code 3 if it finds any LLVM dependency, symbol or loader.
- **Self-hosted and reproducible.** The compiler is written in Luce itself. Rebuilding it from a cold store and from a warm store produces byte-identical binaries (`cold == warm`, checked with SHA-256). See [Reproducibility](docs/reproducibility.md).
- **Clean binaries.** Compiled programs have no text relocations (`DT_TEXTREL = 0`), and the Luce runtime `libluce_rt.a` is linked statically. Programs depend only on the system C library.
- **Familiar workflow.** `luce check`, `luce test`, `luce build` and `luce run` cover the everyday loop, with ownership checking at compile time and no garbage collector.

## Quickstart

Luce runs on Linux x86-64. Audits also use `binutils` (`readelf`, `nm`, `strings`).

### Install prebuilt Linux x86-64 release (`v0.1.1`)

Download and install the standalone zero-LLVM compiler, static runtime (`libluce_rt.a`), precompiled standard library (`std_store`), and `luce audit` in one command:

```sh
curl -fsSL https://github.com/SoridiaAI/luce/releases/download/v0.1.1/luce-0.1.1-linux-x86_64.tar.gz | tar -xz
./luce-0.1.1-linux-x86_64/install.sh
```

By default `install.sh` installs to `~/.local/luce` (override with `PREFIX=/your/path`) and prints the two lines to add to your shell profile (`PATH` and `LUCE_STD_STORE`).

### Build from source (`.luce`)

This repository contains the complete self-hosted Luce compiler (`compiler/`), standard library (`std/`), workspace dependencies (`pkg/`), and static C runtime (`tools/luce/rt_static/`) as pure `.luce` and C sources. With an existing `luce` binary (for example from the `v0.1.1` release):

```sh
git clone https://github.com/SoridiaAI/luce.git
cd luce
luce build blood.drive.main --db .luce/selfhost_db -o luce_stage2
strip --strip-all -o luce_stage2_stripped luce_stage2
./luce_stage2_stripped build --std-store .luce/std_store
```

See [docs/quickstart.md](docs/quickstart.md) for the full walkthrough.

A Luce program is a package inside a workspace. With the precompiled standard library (`LUCE_STD_STORE`), the workspace only needs the package:

```text
my_workspace/
  workspace.luce        Workspace { members: ["app"] }
  app/
    package.luce        Package { name: "hello" ... }
    main.luce           your program
```

Build, run and audit it:

```sh
luce --version

cd my_workspace
luce build hello.main -o hello
./hello
# Hello from Luce

luce audit --strict-zero-llvm ./hello
```

The complete walkthrough, including the workspace files, is in [docs/quickstart.md](docs/quickstart.md). Runnable programs are in [examples/](examples/README.md).

## Command-line overview

| Command | Purpose |
|---|---|
| `luce build ENTRY -o OUT` | Compile a native binary (`--db DIR` selects the build store) |
| `luce run ENTRY` | Build and run an entry |
| `luce check` | Type and ownership checking |
| `luce test` | Run tests |
| `luce lint` | Soundness, style and dead-code lints |
| `luce new PATH` | Create a package, library or workspace |
| `luce audit BINARY --strict-zero-llvm` | Luce Audit: verify that a binary is free of LLVM |

Run `luce <command> -h` for the options of one command.

## Luce Audit

```sh
luce audit --strict-zero-llvm ./hello
```

In strict mode the audit checks three things and fails with exit code 3 if any of them is found:

1. a `DT_NEEDED` entry that names an LLVM library,
2. a symbol whose name refers to LLVM,
3. a `libLLVM` loader string, which would indicate a runtime `dlopen` of LLVM.

The report also lists the dynamic dependencies and section sizes of the binary. Text relocations are checked separately with `readelf -d`. Details: [docs/luce-audit.md](docs/luce-audit.md).

## Benchmarks

The public suite compares five compilers on the same machine with the same algorithms: Luce (native backend, zero LLVM), upstream Blood (LLVM backend), Rust (`rustc -C opt-level=3`), C (`gcc -O3`) and C++ (`g++ -O3`). Every benchmark must print byte-identical output across all five compilers before any timing is recorded, and the floating-point workload is checked sample by sample for bit-exact IEEE-754 results. Timings are medians of 7 interleaved rounds after 1 warmup pass.

The protocol, hardware, compiler versions and reproduction commands are in [docs/benchmarks.md](docs/benchmarks.md).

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

With the precompiled standard library (`LUCE_STD_STORE`), a clean Luce build of these benchmarks takes 4.71 to 5.32 s, and a warm rebuild takes 0.83 to 0.94 s. The Stage 2 compiler is 146.26 MiB, and its cold and warm self-builds are byte-identical (SHA-256 `57ee65f47f7618a0b7430cda9ff81a092338cd7067e44d840f100cfd638096af`). Every Luce binary in the suite passes `luce audit --strict-zero-llvm`.

## Examples

| Example | Shows |
|---|---|
| [hello.luce](examples/hello.luce) | Minimal program that writes to standard output |
| [cli_args.luce](examples/cli_args.luce) | Reading command-line arguments |
| [dsp_sine.luce](examples/dsp_sine.luce) | Floating-point audio buffer and IEEE-754 bit output |
| [sieve.luce](examples/sieve.luce) | Loops and arrays: prime sieve |

Each example was compiled with Luce, run, and checked with `luce audit --strict-zero-llvm`.

## Ecosystem

<table>
  <tr><th></th><th>Project</th><th>What it is</th><th>Status</th></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="assets/icons/luce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/icons/luce-light.svg"><img src="assets/icons/luce-light.svg" alt="Luce" width="28" height="28"></picture></td><td><strong>Luce</strong></td><td>Zero-LLVM native systems language and compiler</td><td>Pre-alpha, in this repository</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="assets/icons/luce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/icons/luce-light.svg"><img src="assets/icons/luce-light.svg" alt="Luce Audit" width="28" height="28"></picture></td><td><strong>Luce Audit</strong> (<code>luce audit</code>)</td><td>Strict source and binary zero-LLVM and hygiene verification</td><td>Available</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="assets/icons/reluce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/icons/reluce-light.svg"><img src="assets/icons/reluce-light.svg" alt="Reluce" width="28" height="28"></picture></td><td><strong>Reluce</strong></td><td><em>Bring your code to Luce.</em> Verified migration tool (<code>luce migrate</code>, <code>luce verify</code>)</td><td>Planned</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="assets/icons/coluce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/icons/coluce-light.svg"><img src="assets/icons/coluce-light.svg" alt="Coluce" width="28" height="28"></picture></td><td><strong>Coluce</strong></td><td><em>Build together.</em> Official Luce package manager and registry</td><td>Planned</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="assets/icons/facette-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/icons/facette-light.svg"><img src="assets/icons/facette-light.svg" alt="Facette" width="28" height="28"></picture></td><td><strong>Facette</strong></td><td>Visual interactive binary explorer written in Luce</td><td>Planned</td></tr>
</table>

See [docs/ecosystem.md](docs/ecosystem.md).

## Repository layout

| Path | Contents |
|---|---|
| [`compiler/`](compiler/) | Self-hosted Luce compiler sources (`.luce`) |
| [`std/`](std/) | Luce standard library sources (`.luce`) |
| [`pkg/`](pkg/) | Core workspace packages used by the compiler (`core`, `verify`, `diff`, `binfmt`) |
| [`tools/luce/rt_static/`](tools/luce/rt_static/) | Standalone zero-LLVM static C runtime (`luce_rt_core.c`, `pack_rt.py`) |
| [`tools/luce/luce_audit.py`](tools/luce/luce_audit.py) | Luce Audit script (`--strict-zero-llvm`) |
| [`docs/`](docs/quickstart.md) | Quickstart, Luce Audit, reproducibility, benchmarks, ecosystem |
| [`examples/`](examples/README.md) | Small runnable programs |
| [`benchmarks/`](benchmarks/README.md) | Public `v21_opt` benchmark suite: runner, sources for Luce, C, C++ and Rust, verified results and audit reports |
| [`SKILL.md`](SKILL.md) | Guide for AI coding agents |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |
| [`assets/`](assets/) | Banner, icons and badges |
| [`LICENSE`](LICENSE), [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) | MIT license and third-party notices |

The Luce v0.1 repository contains the full open-source `.luce` compiler, standard library, static runtime sources, Luce Audit, `.luce` examples, public `v21_opt` benchmark suite, documentation and MIT license.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and the zero-LLVM gate. Report vulnerabilities privately to [security@soridia.com](mailto:security@soridia.com); see [SECURITY.md](SECURITY.md). General questions: [luce@soridia.com](mailto:luce@soridia.com). Luce on X: [@Luce_Lang](https://x.com/Luce_Lang).

## License and attribution

Luce is released under the [MIT License](LICENSE).

Luce is derived from the open-source Blood compiler by Anomaly, also MIT licensed. The upstream copyright notice is kept in [LICENSE](LICENSE), and the third-party works included in the sources are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

<p align="center"><sub>Luce is made by <a href="https://soridia.com">Soridia</a>. Code, built lean.</sub></p>
