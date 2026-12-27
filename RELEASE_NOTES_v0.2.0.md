# Luce v0.2.0

Self-hosted native x86-64 compiler. Faster rebuilds, built-in `luce audit`, native `luce test`. MIT.

## Highlights

- **Fast rebuilds.** `sieve`: 0.53 s after a 1-function edit, 0.02 s with no change, 3.40 s compiler time on a cold build (7.34 s total elapsed).
- **Precompiled standard library.** `libluce_std.a` (3.99 MiB) and `std_store/` ship in the archive. The compiler finds them next to its own binary: no `LUCE_STD_STORE` needed.
- **Built-in `luce audit`.** Binary footprint, dynamic dependencies, symbols, native-code check, and dead or unused source code with `--source`.
- **`luce test`** resolves the standard library natively. Reluce test suite: 9/9 passed.
- **`luce lint --fix --dry-run --json`.** Preview and machine-readable fixes.
- **Build reports.** `luce build --stats`, `--memory-report`, `--explain-rebuild`.
- **Self-hosted, bit for bit.** Stage 2 and Stage 3 are identical, SHA-256 `2c6dcf7007e414b9b5182cbb2b5bf49b83d59e90facfdea30f94bdecade9a78f`.
- **Memory safety** checked at compile time (ownership and borrows), no garbage collector. Explicit `needs`, `fails` and `provide` effects.

Linux x86-64 is the first target available in v0.2.0.

## Install

```sh
curl -fsSL https://github.com/SoridiaAI/luce/releases/download/v0.2.0/luce-0.2.0-linux-x86_64.tar.gz | tar -xz
./luce-0.2.0-linux-x86_64/install.sh
export PATH="$HOME/.local/luce/bin:$PATH"
luce --version
```

## Archive

`luce-0.2.0-linux-x86_64.tar.gz`: `bin/luce`, `lib/libluce_std.a`, `lib/libluce_rt.a`, `std_store/`, `install.sh`, `README.md`, `LICENSE`, `THIRD-PARTY-NOTICES.md`. Checksums in `SHA256SUMS.txt`.
