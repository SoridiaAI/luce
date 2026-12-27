# `luce audit`: built-in binary and source audit

`luce audit` is part of Luce itself. It inspects a compiled native binary, Luce sources, or both.

## What it checks

**On a binary** (`luce audit ./hello`):

- **Binary footprint.** File size and the size of each ELF section group: code, read-only data, unwind data, writable data, debug and symbol tables, including `.text`, `.rodata` and the GOT.
- **Dependencies.** The dynamic libraries the binary needs (`DT_NEEDED`). A Luce program links the runtime `libluce_rt.a` statically and depends only on `libc` (and `libm` for math).
- **Symbols.** Total symbol count and symbols from an external compiler backend.
- **Native code.** That the binary is self-contained native code: no dependency or symbol from an external compiler backend.

**On sources** (`luce audit --source app`):

- dead branches (constant conditions such as `if false`),
- loops that never run or have an empty body,
- unreachable statements, such as code after `return`, `break` or `continue`,
- unused private functions and constants.

## Usage

```sh
luce audit [TARGET...] [--binary PATH] [--source PATH] [--json]
```

| Argument | Meaning |
|---|---|
| `TARGET` | Binary or source path to inspect |
| `--binary PATH` | Binary to inspect |
| `--source PATH` | Luce source file or directory to scan |
| `--json` | Print the full report as JSON |

With no argument, `luce audit` scans the Luce sources in the current directory.

## Example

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

```sh
luce audit --source app
```

```text
Luce Audit Report
=================
Source: app (2 .luce files)
  Findings:    dead_branches=0, dead_loops=0, unreachable=0, unused_priv_fn=0, unused_priv_const=0
Verdict: PASS
```

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Audit completed |
| 1 | A given binary or source path was not found, or an unknown flag was used |

## Checks done next to the audit

```sh
# Text relocations: no output means DT_TEXTREL = 0
readelf -d ./hello | grep TEXTREL

# Dynamic dependencies: only the system C library and the dynamic loader
ldd ./hello
```
