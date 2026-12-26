# `luce audit`: built-in binary verification

`luce audit` is Luce's built-in binary verification command. It inspects a compiled native binary, Luce sources, or both, and reports the integrity and cleanliness of the binary: its dynamic library dependencies, its size and ELF section footprint, and, in strict mode (`--strict-zero-llvm`), that it contains no artifact of an external compiler backend.

## Usage

```sh
luce audit [BINARY] [--src PATH] [--include-tests] [--json FILE] [--strict-zero-llvm]
```

| Argument | Meaning |
|---|---|
| `BINARY` | ELF64 binary to inspect |
| `--src PATH` | Luce source file or directory to scan |
| `--include-tests` | Include `*_tests.luce` files in the source scan |
| `--json FILE` | Write the full report as JSON |
| `--strict-zero-llvm` | Exit with code 3 if any external compiler backend dependency, symbol or loader is found |

At least one of `BINARY` or `--src` is required. If the binary or source path does not exist, the command exits with code 2.

## What the binary report shows

For a binary, the report always shows:

- the binary size,
- the dynamic dependencies (`DT_NEEDED`). A Luce program links the runtime `libluce_rt.a` statically and depends only on `libc` and `libm`,
- the size of each group of sections (code, read-only data, unwind data, writable data, debug and symbol tables),
- the sizes of `.text`, `.rodata`, the GOT and `.data`.

## What `--strict-zero-llvm` checks

The strict check reads the binary with `readelf`, `nm` and `strings`, and fails if it finds any of the following:

| Check | How it is read | Fails when |
|---|---|---|
| Dynamic dependencies | `DT_NEEDED` entries from `readelf -d` | An entry names an LLVM library |
| Symbols | Symbol table from `nm` | A symbol name refers to LLVM |
| Loaders | Strings in the binary | A `libLLVM` shared library name or `LLVM-C.dll` appears, which would indicate a runtime `dlopen` of LLVM |

The binary passes only when all three counts are zero.

## Checks done outside the audit

Two properties of Luce binaries are verified with standard tools next to the audit: `DT_TEXTREL = 0` (no text relocations) and the dynamic dependencies.

```sh
# Text relocations: no output means DT_TEXTREL = 0
readelf -d ./hello | grep TEXTREL

# Dynamic dependencies: only the system C library and the dynamic loader
ldd ./hello
```

The Luce runtime `libluce_rt.a` is linked statically, so no Luce runtime library appears as a dynamic dependency.

## Source scan

With `--src`, `luce audit` scans sources for hygiene issues:

- constant conditions such as `if false` or `if true`,
- loops that never run or have an empty body,
- code after `return`, `break` or `continue` in the same block,
- private functions and constants.

```sh
luce audit --src app/ --json audit-src.json
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Audit completed, and the strict check passed or was not requested |
| 1 | No binary and no source path given |
| 2 | Binary or source path not found |
| 3 | `--strict-zero-llvm` failed |

## In continuous integration

The [CI workflow](../.github/workflows/ci.yml) builds the examples, runs `luce audit --strict-zero-llvm` on each binary and on the compiler, and fails if `readelf -d` reports `TEXTREL`.
