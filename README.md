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
  <a href="docs/quickstart.md">Quickstart</a> &middot;
  <a href="#the-built-in-toolchain">Toolchain</a> &middot;
  <a href="docs/luce-audit.md"><code>luce audit</code></a> &middot;
  <a href="docs/reproducibility.md">Reproducibility</a> &middot;
  <a href="docs/benchmarks.md">Benchmarks</a> &middot;
  <a href="examples/README.md">Examples</a> &middot;
  <a href="docs/ecosystem.md">Ecosystem</a> &middot;
  <a href="CHANGELOG.md">Changelog</a>
</p>

> [!NOTE]
> Luce is pre-alpha. Commands, output and layout can still change before 1.0.

Luce is a systems programming language made by [Soridia](https://soridia.com). It comes with its own compiler, written in Luce itself, that turns Luce programs directly into native x86-64 machine code and Linux ELF executables. The same command-line tool also creates projects, checks, tests and runs programs, and audits the binaries it produces.

## How the compiler works

The Luce compiler does the whole job from source code to executable with its own components:

1. **Front end.** The compiler reads the `.luce` sources of a workspace, parses them, resolves names, and checks types, ownership and effects before any code is generated.
2. **Own intermediate representation (IR).** Checked programs are lowered to the Luce IR (BIR), which is verified before code generation.
3. **Optimizer.** The IR is optimized before it reaches the native backend.
4. **Register allocator.** The native backend assigns processor registers to values and lays out stack frames.
5. **Native ELF emitter.** The backend writes x86-64 machine code and produces the ELF executable directly. The Luce runtime `libluce_rt.a` is linked statically, so a compiled program depends only on the system C library (`libc` and `libm`).
6. **Self-hosted.** The compiler is written in Luce and builds itself from the sources in this repository. A cold rebuild and a warm rebuild produce byte-identical binaries (`cold == warm`, checked with SHA-256). See [Reproducibility](docs/reproducibility.md).

As one technical detail: code generation uses the Luce native backend rather than an external compiler backend, and the emitted binaries link only against `libc` and `libm`.

## Language features

### Explicit services and effects

Luce uses explicit services and effects. A function signature says which services it uses and which errors it can raise:

- `needs { std.sys.Stdio }` declares the services (effects) a function needs, such as standard output, the file system, the clock or the environment. The caller, usually `main` or a test, provides them with `provide { ... }`. This makes input/output and resource access visible in the code, and lets tests provide fixed versions of a service, for example a fixed clock.
- `fails { E }` declares the error types a function can raise. `?` passes an error to the caller, `??` gives a default value, and `try { ... } catch { ... }` handles errors where they are expected.
- `defer` and `errdefer` release resources, such as an open file, when a function exits, including when it exits with an error.

```luce
namespace hello;

// Writes one line to standard output and exits with status 0.
pub fn main() -> u8 needs { std.sys.Stdio } {
    let _ = try std.sys.Stdio.write_out("Hello from Luce\n")
    0u8
}
```

### Compile-time ownership and borrow checking

Luce checks memory ownership and borrows at compile time, with no garbage collector:

- Every value has one owner, which frees it. Passing a value to a function borrows it by default; `mut` borrows it exclusively so the function can modify it, and `move` transfers ownership.
- Borrowed views cannot outlive the value they point to, and a value cannot be modified while a view of it is still in use.
- Linear types, such as file descriptors and tasks, must be released exactly once.
- There is no garbage collector and no hidden reference counting, so programs do not pause for garbage collection and memory use stays predictable.

## The built-in toolchain

One `luce` command covers the whole workflow:

| Command | What it does |
|---|---|
| `luce new PATH` | Creates a new package, library (`--lib`) or workspace (`--workspace`) with its `package.luce` and source files. |
| `luce check` | Checks types, ownership and effects without producing a binary, and reports errors with their location. |
| `luce test` | Builds and runs the `test "..." { ... }` blocks in the project. |
| `luce run ENTRY` | Builds an entry and runs it right away. |
| `luce build ENTRY -o OUT` | Compiles a native x86-64 binary (`--db DIR` selects the build store). |
| `luce lint` | Reports soundness, style and dead-code issues. |
| `luce audit BINARY` | Built-in binary verification: inspects an emitted native binary and reports its integrity and cleanliness (see below). |

Run `luce <command> -h` for the options of one command, and `luce guide` for the built-in language guide.

## `luce audit`: built-in binary verification

`luce audit` is part of Luce itself. It inspects a compiled native binary and reports what it contains:

```sh
luce audit --strict-zero-llvm ./hello
```

The report shows:

- **Dynamic library dependencies.** The `DT_NEEDED` entries of the binary. A Luce program links the runtime statically and depends only on `libc` and `libm`.
- **Binary footprint and ELF sections.** The binary size and the size of each group of sections: code, read-only data, unwind data, writable data, and debug and symbol tables, including the sizes of `.text`, `.rodata`, the GOT and `.data`.
- **Self-contained native verification.** In strict mode, the audit checks that the binary contains no artifact of an external compiler backend: no such library in `DT_NEEDED`, no such symbol, and no loader string that would load one at runtime. It exits with code 3 if any is found.
- **Unused and dead source code.** With `--src PATH`, it also scans Luce sources for unused private items and dead code.

`DT_TEXTREL = 0` (no text relocations) is verified alongside the audit with `readelf -d ./hello | grep TEXTREL`: no output means the binary has no text relocations. Details: [docs/luce-audit.md](docs/luce-audit.md).

## Quickstart

Luce runs on Linux x86-64. `luce audit` also uses `binutils` (`readelf`, `nm`, `strings`).

### Install the prebuilt Linux x86-64 release (`v0.1.1`)

Download and install the compiler, the static runtime (`libluce_rt.a`), the precompiled standard library (`std_store`) and `luce audit` in one command:

```sh
curl -fsSL https://github.com/SoridiaAI/luce/releases/download/v0.1.1/luce-0.1.1-linux-x86_64.tar.gz | tar -xz
./luce-0.1.1-linux-x86_64/install.sh
```

By default `install.sh` installs to `~/.local/luce` (override with `PREFIX=/your/path`) and prints the two lines to add to your shell profile (`PATH` and `LUCE_STD_STORE`).

### Start a project

```sh
luce --version
luce new my_workspace --workspace
```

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
cd my_workspace
luce check
luce build hello.main -o hello
./hello
# Hello from Luce

luce audit --strict-zero-llvm ./hello
```

The complete walkthrough, including the workspace files, is in [docs/quickstart.md](docs/quickstart.md). Runnable programs are in [examples/](examples/README.md).

### Build the compiler from source (`.luce`)

This repository contains the complete self-hosted Luce compiler (`compiler/`), standard library (`std/`), workspace dependencies (`pkg/`) and static C runtime (`tools/luce/rt_static/`) as `.luce` and C sources. With an existing `luce` binary (for example from the `v0.1.1` release):

```sh
git clone https://github.com/SoridiaAI/luce.git
cd luce
luce build blood.drive.main --db .luce/selfhost_db -o luce_stage2
strip --strip-all -o luce_stage2_stripped luce_stage2
./luce_stage2_stripped build --std-store .luce/std_store
```

See [docs/quickstart.md](docs/quickstart.md) for the full walkthrough.

## Benchmarks

The public suite compares five compilers on the same machine with the same algorithms: Luce (native x86-64 backend), upstream Blood (LLVM backend), Rust (`rustc -C opt-level=3`), C (`gcc -O3`) and C++ (`g++ -O3`). Every benchmark must print byte-identical output across all five compilers before any timing is recorded, and the floating-point workload is checked sample by sample for bit-exact IEEE-754 results. Timings are medians of 7 interleaved rounds after 1 warmup pass.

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

With the precompiled standard library (`LUCE_STD_STORE`), a clean Luce build of these benchmarks takes 4.71 to 5.32 s, and a warm rebuild takes 0.83 to 0.94 s. The Stage 2 compiler is 146.26 MiB, and its cold and warm self-builds are byte-identical (SHA-256 `57ee65f47f7618a0b7430cda9ff81a092338cd7067e44d840f100cfd638096af`).

### Reproduce the benchmarks

```sh
cd benchmarks
export LUCE_BIN=/path/to/luce
export LUCE_STD_STORE=/path/to/luce/std-store
export LUCE_STATIC_RUNTIME=/path/to/luce/libluce_rt.a
export UPSTREAM_COMPILER=/path/to/blood
python3 run_benchmarks.py
```

You need Linux x86-64, `python3`, `gcc`, `g++`, `rustc` and `binutils`. The new measurements go to `benchmarks/out/`, so the verified `results.json` is not overwritten. The protocol, hardware, compiler versions and full tables are in [docs/benchmarks.md](docs/benchmarks.md) and [benchmarks/](benchmarks/README.md).

## Examples

| Example | Shows |
|---|---|
| [hello.luce](examples/hello.luce) | Minimal program that writes to standard output |
| [cli_args.luce](examples/cli_args.luce) | Reading command-line arguments |
| [dsp_sine.luce](examples/dsp_sine.luce) | Floating-point audio buffer and IEEE-754 bit output |
| [sieve.luce](examples/sieve.luce) | Loops and arrays: prime sieve |

Each example was compiled with Luce, run, and checked with `luce audit`.

## Ecosystem

<table>
  <tr><th></th><th>Project</th><th>What it is</th><th>Status</th></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="assets/icons/luce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="assets/icons/luce-light.svg"><img src="assets/icons/luce-light.svg" alt="Luce" width="28" height="28"></picture></td><td><strong>Luce</strong></td><td>Self-hosted native x86-64 systems language and compiler, with built-in <code>luce audit</code> binary verification</td><td>Pre-alpha, in this repository</td></tr>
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
| [`tools/luce/rt_static/`](tools/luce/rt_static/) | Standalone static C runtime (`luce_rt_core.c`, `pack_rt.py`) |
| [`tools/luce/luce_audit.py`](tools/luce/luce_audit.py) | The `luce audit` binary and source verification script |
| [`docs/`](docs/quickstart.md) | Quickstart, `luce audit`, reproducibility, benchmarks, ecosystem |
| [`examples/`](examples/README.md) | Small runnable programs |
| [`benchmarks/`](benchmarks/README.md) | Public `v21_opt` benchmark suite: runner, sources for Luce, C, C++ and Rust, verified results and audit reports |
| [`SKILL.md`](SKILL.md) | Guide for AI coding agents |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |
| [`assets/`](assets/) | Banner, icons and badges |
| [`LICENSE`](LICENSE), [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md) | MIT license and third-party notices |

The Luce v0.1 repository contains the full open-source `.luce` compiler, standard library, static runtime sources, the `luce audit` script, `.luce` examples, public `v21_opt` benchmark suite, documentation and MIT license.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and the binary verification checks. Report vulnerabilities privately to [security@soridia.com](mailto:security@soridia.com); see [SECURITY.md](SECURITY.md). General questions: [luce@soridia.com](mailto:luce@soridia.com). Luce on X: [@Luce_Lang](https://x.com/Luce_Lang).

## License

Luce is released under the [MIT License](LICENSE). The copyright notices are kept in [LICENSE](LICENSE), and the third-party works included in the sources are listed in [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).

<p align="center"><sub>Luce is made by <a href="https://soridia.com">Soridia</a>. Code, built lean.</sub></p>
