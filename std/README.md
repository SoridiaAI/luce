# Standard library

> [!WARNING]
> **`std.crypto` and Luce's BLAKE3 implementation in `std.hash` are early pre-alpha and unaudited. Do not use them in production.** Their APIs will change. See [`crypto/`](crypto/README.md).

Luce's standard library (`std`). Run `luce map 'std.path.*' --docs` to list a namespace. For services such as `std.sys.Fs`, see `luce guide effects`; for conventions, see the [code style section](../CONTRIBUTING.md#code-style).

## Layout

Core types, facades, and single-file modules live at the root of `std/` (such as `vec.luce`, `map.luce`, `sort.luce`, `log.luce`, `mime.luce`, `slot_map.luce`, `soa.luce`, and `worklist.luce`), alongside focused subdirectories:

| Area | Subdirectories |
| --- | --- |
| Collections & data structures | `algebra/`, `btree/`, `bytes/`, `heap/`, `map/`, `patch/`, `vec/` |
| Text, encoding & web formats | `enc/`, `json/`, `parse/`, `text/`, `url/` |
| Math & numerics | `bigint/`, `math/` |
| Compression, crypto & serialization | `bind/`, `bit/`, `compress/`, `crypto/` |
| OS, host services & FFI | `ffi/`, `mem/`, `os/`, `path/`, `sys/` |
| Concurrency, runtime & tooling | `cli/`, `hot/`, `meta/`, `perf/`, `rt/`, `sim/`, `sync/`, `test/`, `ws/` (compiler diagnostic and trace types) |

## Tests

```sh
luce check std/
luce test std/sort_tests.luce
```
