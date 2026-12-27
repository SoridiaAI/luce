# Quickstart

Install Luce v0.2.0, then build, run and audit a first program. Linux x86-64 is the first target available in v0.2.0.

## Requirements

- Linux x86-64.
- `binutils` for audits and inspection (`readelf`, `nm`, `strings`, `strip`).
- `gcc` (only needed if rebuilding the static C runtime `libluce_rt.a` from source).

## Option A: Install the prebuilt `v0.2.0` release

One command installs the compiler (`bin/luce`), the static runtime (`lib/libluce_rt.a`), the precompiled standard library (`std_store/` and `lib/libluce_std.a`) and the built-in `luce audit`:

```sh
curl -fsSL https://github.com/SoridiaAI/luce/releases/download/v0.2.0/luce-0.2.0-linux-x86_64.tar.gz | tar -xz
./luce-0.2.0-linux-x86_64/install.sh
```

By default this installs to `~/.local/luce` (set `PREFIX=/custom/dir` to change it). Add the line printed by `install.sh` to your shell profile. The compiler finds its standard library and runtime next to its own binary, so no other variable is needed:

```sh
export PATH="$HOME/.local/luce/bin:$PATH"
```

Check the installation:

```sh
luce --version
```

## Option B: Build from the `.luce` source tree

The repository includes the full self-hosted compiler (`compiler/`), standard library (`std/`), compiler support packages (`pkg/`), and static C runtime (`tools/luce/rt_static/`). With a bootstrap `luce` binary (such as the `v0.2.0` release above):

```sh
git clone https://github.com/SoridiaAI/luce.git
cd luce

# 1. Self-host compile the Luce compiler from .luce sources
luce build luce.drive.main --db .luce/selfhost_db -o luce_stage2
strip --strip-all -o luce_stage2_stripped luce_stage2

# 2. Seal the matching precompiled standard library sysroot
./luce_stage2_stripped build --std-store .luce/std_store

# 3. Verify the native binary with luce audit
./luce_stage2_stripped audit ./luce_stage2_stripped
```

To rebuild the static runtime archive `libluce_rt.a` with GCC, see `tools/luce/rt_static/pack_rt.py`.

## First project with `luce new`

With `luce` in `PATH`:

```sh
luce new my_app
cd my_app
luce test
luce build my_app.main -o my_app
./my_app
```

## Manual workspace layout

Luce builds packages inside a workspace. With the precompiled standard library shipped in the release, a workspace only needs your package:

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

`app/package.luce`:

```text
Package {
    name: "hello"
    batches: [
        Batch { name: "app", include: ["app/main.luce"] }
    ]
}
```

`app/main.luce`:

```text
namespace hello;

// Writes one line to standard output and exits with status 0.
pub fn main() -> u8 needs { std.sys.Stdio } {
    let _ = try std.sys.Stdio.write_out("Hello from Luce\n")
    0u8
}
```

Build and run from the workspace root:

```sh
luce build hello.main -o hello
./hello
# Hello from Luce
```

## Audit

```sh
luce audit ./hello
echo $?
```

`luce audit` is built into Luce. It reports the binary size and ELF section footprint, its dynamic dependencies (a Luce program depends only on `libc` and `libm`), and checks that it is self-contained native code. With `--source PATH`, it points out dead and unused code. The report ends with `Verdict: PASS` or a failure.

Check dynamic dependencies and text relocations:

```sh
ldd ./hello
readelf -d ./hello | grep TEXTREL
```

A Luce program lists only the system C library and dynamic loader, and `readelf` prints nothing for `TEXTREL`.

## Next steps

- [Examples](../examples/README.md)
- [`luce audit`](luce-audit.md)
- [Reproducibility](reproducibility.md)
- [Benchmarks](benchmarks.md)
- [Guide for AI coding agents](../SKILL.md)
