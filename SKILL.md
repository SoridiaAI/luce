---
name: luce
description: Write, build, run and audit Luce programs, the self-hosted native x86-64 systems language by Soridia. Use when a task touches Luce source files (.luce), a Luce workspace (workspace.luce, package.luce), the luce command line, or a `luce audit` verification of a compiled binary.
---

# Luce

Luce is a pre-alpha, self-hosted systems language and compiler by Soridia. It compiles to native x86-64 machine code with its own backend and links programs only against `libc` and `libm`. Source files use the `.luce` extension.

Read [docs/quickstart.md](docs/quickstart.md) for the full setup and [README.md](README.md) for the overview.

## Project layout

A program is a package inside a workspace. With the precompiled standard library (`LUCE_STD_STORE`), the workspace only needs the package:

```text
my_workspace/
  workspace.luce
  app/
    package.luce
    main.luce
```

`workspace.luce`:

```text
Workspace { members: ["app"] }
```

`app/package.luce` (the package name `hello` gives the build entry `hello.main`):

```text
Package {
    name: "hello"
    batches: [
        Batch { name: "app", include: ["app/main.luce"] }
    ]
}
```

The namespace declared in `main.luce` must match the package name.

## Build, run, audit

Run these from the workspace root:

```sh
luce build hello.main -o hello
./hello
luce audit --strict-zero-llvm ./hello
# or, from a source checkout:
python3 tools/luce/luce_audit.py --strict-zero-llvm ./hello
```

- `luce check` type-checks and runs the ownership checker.
- `luce test` runs `test "..." { ... }` blocks.
- `luce lint` reports soundness, style and dead-code issues.
- `luce <command> -h` prints the options of one command.

`luce audit` is Luce's built-in binary verification command: it reports the dynamic dependencies (`libc` and `libm` only for a Luce program), the size and ELF section footprint, and checks that the binary is self-contained native code. If the audit exits with code 3, the binary contains an external compiler backend dependency, symbol or loader. Do not ship it; report it.

## Writing Luce

These patterns are taken from programs that compile with Luce:

```text
namespace hello;

// main returns the exit status as u8 and declares the services it uses.
pub fn main() -> u8 needs { std.sys.Stdio } {
    let _ = try std.sys.Stdio.write_out("Hello from Luce\n")
    0u8
}
```

- Declare the namespace on the first line: `namespace hello;` or `namespace hello`.
- A native entry point is `pub fn main() -> u8 needs { ... }`. An entry written with `fails { ... }` instead of `-> u8` is rejected by the native backend.
- Integer literals carry their type: `0u8`, `1u64`, `2_000_000u64`. Float literals: `0.5f64`.
- `let x: u64 = 0u64` declares a variable; assign again with `x = x + 1u64`. Use `mut` at the call site for a mutable argument: `mix(mut out, a, b)`.
- Loops: `while i < n { ... }`. Early exit: `return 0u8`.
- Arrays: `Vec.with_capacity(n)`, `v.push(x)`, `v[i]`, `v.len()`.
- Text output: `std.sys.Stdio.write_out("...")`, with interpolation `"value=${x}\n"`. Wrap it in `let _ = try ...` when the error is not handled.
- Command-line arguments: `std.os.args()` (needs `std.sys.Env`). Index `0` is the first argument, not the program name.
- Math: `std.f64.sin(x)`. Inspect a float exactly with `x.to_bits()`.
- Comments start with `//`; documentation comments use `///`.

See [examples/](examples/README.md) for complete programs.

## Rules for agents

1. Keep the native backend. Never add LLVM, Clang code generation or an LLVM-based linker step to a Luce build.
2. After building a binary, run `luce audit --strict-zero-llvm` on it and check the exit code.
3. Do not claim performance numbers that are not in [docs/benchmarks.md](docs/benchmarks.md).
4. Keep changes small, and run `luce check` and `luce test` on what you changed.
5. Never commit build stores (`.luce-db`, `.luce/`, `*.db`), compiled binaries or secrets.
6. Follow [CONTRIBUTING.md](CONTRIBUTING.md) for commits and pull requests.
7. Use `LUCE_STD_STORE=/path/to/std-store` to build against the precompiled standard library. Do not document or rely on older environment variable names.
8. Treat exit code 3 from `luce audit --strict-zero-llvm` as a failed gate. Exit code 2 means the binary or source path was not found.
9. Do not publish performance numbers that differ from the verified tables in [docs/benchmarks.md](docs/benchmarks.md).
