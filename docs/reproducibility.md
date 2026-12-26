# Reproducibility

Luce is self-hosted: the compiler is written in Luce and compiles itself. This page explains how to check that the self-hosted compiler is reproducible.

## Stages

1. **Stage 1.** An existing Luce compiler builds the compiler from the Luce compiler sources. The result is the Stage 1 compiler.
2. **Stage 2, cold.** The Stage 1 compiler builds the compiler again from the same sources, with a fresh, empty build store.
3. **Stage 2, warm.** The Stage 1 compiler builds the compiler once more, reusing the build store filled by the cold build.

If the compiler is deterministic, the cold and warm Stage 2 binaries are identical byte for byte after stripping.

## Commands

The self-build runs from the root of the Luce compiler sources, with `STAGE1` pointing to the Stage 1 compiler, `ENTRY` naming the compiler entry of those sources, and the static runtime available to the build:

```sh
export LUCE_STATIC_RUNTIME="$PWD/bin/libluce_rt.a"

# Stage 2, cold: fresh build store
rm -rf /tmp/luce-s2-db
"$STAGE1" build "$ENTRY" --db /tmp/luce-s2-db -o /tmp/s2_cold_raw

# Stage 2, warm: same build store, reused
"$STAGE1" build "$ENTRY" --db /tmp/luce-s2-db -o /tmp/s2_warm_raw

strip --strip-all -o /tmp/s2_cold /tmp/s2_cold_raw
strip --strip-all -o /tmp/s2_warm /tmp/s2_warm_raw
```

The compiler sources are not part of this repository. The checksums below identify the verified Stage 2 compiler of the Luce v0.1 release.

## Verification

```sh
sha256sum /tmp/s2_cold /tmp/s2_warm
cmp /tmp/s2_cold /tmp/s2_warm && echo "cold == warm"
```

The check passes when both files have the same SHA-256 hash and `cmp` reports no difference.

Then check the result:

```sh
python3 tools/luce/luce_audit.py /tmp/s2_cold --strict-zero-llvm
readelf -d /tmp/s2_cold | grep TEXTREL
ldd /tmp/s2_cold
```

## What was verified

For the Luce `0.1.0` self-hosted compiler, the cold and warm Stage 2 builds were stripped and compared: their SHA-256 hashes are identical, the strict `luce audit` binary verification passes, and `DT_TEXTREL = 0`.

| Item | Value |
|---|---|
| Version | `luce 0.1.0 (Soridia; #0ae07761, store vintage #ce5d0f30)` |
| Stage 2 SHA-256 (cold and warm, stripped) | `57ee65f47f7618a0b7430cda9ff81a092338cd7067e44d840f100cfd638096af` |
| Stage 2 size | 153,360,640 bytes (146.26 MiB) |

The [CI workflow](../.github/workflows/ci.yml) checks this repository on every push and pull request: only `.luce` source files, valid Python tools, valid JSON results and working relative links in the documentation.
