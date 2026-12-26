# Security Policy

## Supported versions

Luce is pre-alpha. Only the latest release receives security fixes.

| Version | Supported |
|---|---|
| 0.1.x | Yes |
| Older snapshots | No |

## Reporting a vulnerability

Report vulnerabilities privately to [security@soridia.com](mailto:security@soridia.com). Please do not open a public issue.

Include:

- the affected component and version (`luce --version`) or commit,
- your operating system and architecture,
- the smallest example that shows the problem,
- what an attacker could do with it.

We will acknowledge your report, work on a fix with you, and agree with you on when to disclose it.

## Scope

- The Luce compiler and its native backend.
- The standard library and the runtime `libluce_rt.a`.
- The `luce` command-line tool, including the built-in `luce audit` command.
- Release archives, checksums and install scripts published by Soridia.

## Binary verification

Luce publishes binaries that anyone can check:

- **Binary verification.** `luce audit --strict-zero-llvm <binary>` reports the dynamic dependencies, size and ELF sections of a binary, and fails with exit code 3 if the binary contains an artifact of an external compiler backend (such a library in its `DT_NEEDED` entries, such a symbol, or a loader string).
- **Dependencies.** `ldd <binary>` lists the dynamic dependencies. Luce programs link the runtime statically and depend only on the system C library.
- **Text relocations.** `readelf -d <binary>` must not show a `TEXTREL` entry.
- **Reproducible compiler.** Rebuilding the compiler from a cold and a warm build store produces byte-identical binaries. See [docs/reproducibility.md](docs/reproducibility.md).

These checks show what a binary contains and how it was built. They are not a security audit of the compiled program.

## Release integrity

When release archives are published, each archive will be listed with its SHA-256 checksum. Verify downloads before running them:

```sh
sha256sum -c SHA256SUMS.txt
```
