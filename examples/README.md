# Examples

Small Luce programs. Each one was compiled with Luce, run, and checked with `luce audit --strict-zero-llvm`.

| Example | Shows | Output |
|---|---|---|
| [`hello.luce`](hello.luce) | Minimal program that writes to standard output | `Hello from Luce` |
| [`cli_args.luce`](cli_args.luce) | Reading command-line arguments with `std.os.args()` | One line per argument |
| [`dsp_sine.luce`](dsp_sine.luce) | A floating-point sine buffer, printed as IEEE-754 bits | `samples=48000 ...` |
| [`sieve.luce`](sieve.luce) | Loops and arrays: sieve of Eratosthenes | `2978660` |

## Build an example

Each example is a package whose name matches its file name and namespace. Put it in a workspace and point `LUCE_STD_STORE` at the precompiled standard library, as described in the [Quickstart](../docs/quickstart.md):

```sh
example=sieve
mkdir -p ws/app
export LUCE_STD_STORE=/path/to/luce/std-store
printf 'Workspace { members: ["app"] }\n' > ws/workspace.luce
printf 'Package {\n    name: "%s"\n    batches: [\n        Batch { name: "app", include: ["app/main.luce"] }\n    ]\n}\n' "$example" > ws/app/package.luce
cp "examples/$example.luce" ws/app/main.luce

cd ws
luce build "$example.main" -o "../$example"
cd ..
```

## Run and audit

```sh
./sieve
# 2978660

./cli_args alpha beta
# arg 0: alpha
# arg 1: beta

luce audit --strict-zero-llvm ./sieve
readelf -d ./sieve | grep TEXTREL
```

`luce audit` reports the dynamic dependencies of the binary (`libc` and `libm` only for a Luce program), its size and ELF section footprint, and checks that it is self-contained native code. It exits with code 0 when the strict check passes, and `readelf` prints nothing when there are no text relocations (`DT_TEXTREL = 0`).
