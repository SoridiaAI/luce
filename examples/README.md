# Examples

Small Luce programs. Each one was compiled with Luce, run, and checked with the built-in `luce audit`.

| Example | Shows | Output |
|---|---|---|
| [`hello.luce`](hello.luce) | Minimal program that writes to standard output | `Hello from Luce` |
| [`cli_args.luce`](cli_args.luce) | Reading command-line arguments with `std.os.args()` | One line per argument |
| [`dsp_sine.luce`](dsp_sine.luce) | A floating-point sine buffer, printed as IEEE-754 bits | `samples=48000 ...` |
| [`sieve.luce`](sieve.luce) | Loops and arrays: sieve of Eratosthenes | `2978660` |

## Build an example

Each example is a package whose name matches its file name and namespace. Put it in a workspace, with `luce` from the release in `PATH`, as described in the [Quickstart](../docs/quickstart.md):

```sh
example=sieve
mkdir -p ws/app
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

luce audit ./sieve
readelf -d ./sieve | grep TEXTREL
```

`luce audit` reports the dynamic dependencies of the binary (`libc` and `libm` only for a Luce program), its size and ELF section footprint, and checks that it is self-contained native code. The report ends with `Verdict: PASS` when the checks pass, and `readelf` prints nothing when there are no text relocations (`DT_TEXTREL = 0`).
