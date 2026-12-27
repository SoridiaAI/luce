# Reproducibility

Luce is self-hosted: the compiler is written in Luce and compiles itself. The repository contains the full compiler sources (`compiler/`), the standard library (`std/`), the compiler support packages (`pkg/`) and the static C runtime (`tools/luce/rt_static/`). This page explains how to rebuild the compiler from these sources and check that the result is reproducible.

## Three-stage bootstrap

The compiler entry is `luce.drive.main`. Starting from an existing Luce compiler (for example the `v0.1.2` release), the self-build has three stages:

1. **Stage 1.** The existing compiler builds the compiler from the sources in this repository. The result is the Stage 1 compiler.
2. **Stage 2.** The Stage 1 compiler builds the compiler again from the same sources, with a fresh, empty build store.
3. **Stage 3.** The Stage 2 compiler builds the compiler once more from the same sources, with a fresh, empty build store.

If the compiler is deterministic and fully self-hosted, the Stage 2 and Stage 3 binaries are identical byte for byte.

## Commands

Run the commands from the root of the repository. `BOOTSTRAP` points to the existing compiler, and the static runtime and a precompiled standard library readable by each compiler must be available (`LUCE_STATIC_RUNTIME` and `LUCE_STD_STORE`):

```sh
# Stage 1: the existing compiler builds the sources of this repository
rm -rf /tmp/luce-s1-db
"$BOOTSTRAP" build luce.drive.main --db /tmp/luce-s1-db -o /tmp/luce_s1

# Stage 2: the Stage 1 compiler builds the same sources
rm -rf /tmp/luce-s2-db
/tmp/luce_s1 build luce.drive.main --db /tmp/luce-s2-db -o /tmp/luce_s2

# Stage 3: the Stage 2 compiler builds the same sources
rm -rf /tmp/luce-s3-db
/tmp/luce_s2 build luce.drive.main --db /tmp/luce-s3-db -o /tmp/luce_s3
```

A compiler only reads a precompiled standard library sealed by a compiler with the same store format. If a stage reports that the std-store cannot be read, seal a matching one from the same checkout with `luce build --std-store DIR` into an empty directory, using that stage's compiler.

## Verification

```sh
sha256sum /tmp/luce_s2 /tmp/luce_s3
cmp /tmp/luce_s2 /tmp/luce_s3 && echo "stage 2 == stage 3"
```

The check passes when both files have the same SHA-256 hash and `cmp` reports no difference.

Then check the result:

```sh
python3 tools/luce/luce_audit.py /tmp/luce_s3 --strict-zero-llvm
readelf -d /tmp/luce_s3 | grep TEXTREL
ldd /tmp/luce_s3
```

## What was verified

For the Luce `0.2.0` development compiler (`0.2-dev.1`) built from this repository, the Stage 2 and Stage 3 binaries are identical byte for byte, the strict `luce audit` binary verification passes, `DT_TEXTREL` is absent, and `ldd` lists only `libm.so.6` and `libc.so.6`.

| Item | Value |
|---|---|
| Version | `luce 0.2.0 (Soridia; #1a1da13d, store vintage #6f597df3)` |
| Stage 1 SHA-256 | `ba9d5cf198763b467c12913e185788c971fcddc7693c1677ecc4c970d48f21ad` |
| Stage 2 SHA-256 | `4f9f82468c01e3f50a0f36168434031cf8a543d8573cbf5af68bb20d98c525c4` |
| Stage 3 SHA-256 | `4f9f82468c01e3f50a0f36168434031cf8a543d8573cbf5af68bb20d98c525c4` |
| Stage 2 / Stage 3 size | 153,323,776 bytes (146.22 MiB) |

Stage 1 differs from Stage 2 and Stage 3 because it is produced by the bootstrap compiler; Stage 2 and Stage 3 are produced by compilers built from these sources.

The [CI workflow](../.github/workflows/ci.yml) checks this repository on every push and pull request: only `.luce` source files, valid Python tools, valid JSON results and working relative links in the documentation.
