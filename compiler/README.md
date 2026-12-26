# Compiler

Luce's compiler, written in Luce. To change it, follow the [contributing workflow](../CONTRIBUTING.md). To see what a directory holds, run `luce map compiler/own --docs`.

## Pipeline map

| Stage | Directories |
| --- | --- |
| Front end (lex, parse, AST, ingest, resolve) | `syntax/`, `ingest/`, `resolve/`, `rewrite/` |
| Types, derives & compile-time eval | `check/`, `derive/`, `eval/`, `comptime/` |
| Ownership, CFG & BIR verification | `cfg/`, `own/`, `prove/`, `bir/`, `ir/` |
| Code generation, linking & backends | `codegen/`, `emit/`, `asm/`, `link/`, `dev/`, `dev_arm64/`, `dev_x64/` |
| Store, query engine & serialization | `store_v2/`, `query/`, `codec/` |
| Driver, diagnostics, lint & tooling | `drive/`, `drive_core/`, `diag/`, `print/`, `lint/`, `find/`, `lsp/`, `runner/` |

## Quick check

- Change syntax: see `syntax/` and run `luce test compiler/syntax/parse_expr_tests.luce` and `luce test compiler/syntax/editor_drift_tests.luce`.
- Change ownership: see `own/` and run `luce test compiler/own/strict_tests.luce`.
- Build a development compiler: `luce build --dev blood.drive.main -o /tmp/luce-dev`.
