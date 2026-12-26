# binfmt

Pure-Luce readers and writers for native toolchain binary formats (`caps: []`, zero `unsafe`, zero `.copy()`). Every read is bounds-checked and malformed input returns a typed refusal or `None`.

## Files

- `elf64.luce` — ELF64 and `ar` archives
- `macho64.luce`, `codesign.luce` — Mach-O 64 and ad-hoc code signatures
- `pe.luce` — PE32 / PE32+
- `dwarf_line.luce` — DWARF line tables
- `x86_isa_scan.luce` — x86-64 instruction scanning
- `endian.luce`, `patch.luce` — endian helpers and binary patching

## Tests

```sh
luce check pkg/binfmt/
luce test pkg/binfmt/
```
