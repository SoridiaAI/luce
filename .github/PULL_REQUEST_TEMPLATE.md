## What and why

<!-- What changed, and the problem it solves. -->

Closes #

## Verification

<!-- Exact commands you ran and their results. -->

```sh
luce check
luce test
luce build <package>.main --db .luce-db -o <program>
luce audit --strict-zero-llvm <program>
```

## Checklist

- [ ] The change is focused, and a regression test is added for bug fixes.
- [ ] `luce check`, `luce test` and `luce lint` pass on the code I touched.
- [ ] Every binary produced by this change passes `luce audit --strict-zero-llvm`.
- [ ] The change adds no LLVM dependency, symbol or loader.
- [ ] Documentation and `CHANGELOG.md` are updated if users can see the change.
- [ ] No local paths, machine names, secrets, build stores or build outputs are in the diff.
- [ ] AI assistance, if any, is disclosed here, and I have read and verified every line.
