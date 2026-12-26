# Quickstart

This guide builds, runs and audits a first Luce program on Linux x86-64.

## Requirements

- Linux x86-64.
- `binutils` for audits and inspection (`readelf`, `nm`, `strings`, `strip`).
- The Luce compiler and the precompiled Luce standard library (`std-store`).

> [!IMPORTANT]
> The commands below use `luce` as the compiler command and `LUCE_STD_STORE` to find the precompiled standard library.

Check the compiler:

```sh
luce --version
```

## Project layout

Luce builds packages inside a workspace. With the precompiled standard library (`LUCE_STD_STORE`), the workspace only needs your package:

```text
my_workspace/
  workspace.luce
  app/
    package.luce
    main.luce
```

Create the workspace and point `LUCE_STD_STORE` at the precompiled standard library:

```sh
mkdir -p my_workspace/app
cd my_workspace
export LUCE_STD_STORE=/path/to/luce/std-store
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

The package name, the namespace in `main.luce` and the build entry (`hello.main`) must agree.

## Build and run

From the workspace root:

```sh
luce build hello.main -o hello
./hello
```

Output:

```text
Hello from Luce
```

With `LUCE_STD_STORE`, the standard library is loaded precompiled, so the first build is already fast. You can also create a new package with `luce new my_app`, then run `luce test` inside it.

## Audit

```sh
luce audit --strict-zero-llvm ./hello
echo $?
```

Exit code `0` means no LLVM dependency, symbol or loader was found. Exit code `3` means the strict check failed.

Check the dependencies and text relocations:

```sh
ldd ./hello
readelf -d ./hello | grep TEXTREL
```

A Luce program lists only the system C library and the dynamic loader, and `readelf` prints nothing for `TEXTREL`.

## Next steps

- [Examples](../examples/README.md)
- [Luce Audit](luce-audit.md)
- [Reproducibility](reproducibility.md)
- [Benchmarks](benchmarks.md)
- [Guide for AI coding agents](../SKILL.md)
