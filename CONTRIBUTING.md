# Contributing to Luce

Thank you for your interest in Luce. Bug reports, ideas and focused changes are welcome.

## Before you start

- Luce is pre-alpha. Discuss larger changes in an issue before writing code, so the work is not lost to a design change.
- Read [SKILL.md](SKILL.md) for the project layout and the language patterns that compile with Luce.
- By contributing, you agree that your contribution is licensed under the [MIT License](LICENSE).

## Workflow

1. Fork the repository and create a branch from `main`: `git checkout -b fix/short-description`.
2. Make one focused change.
3. Build the affected programs and run the checks below.
4. Update the documentation and add an entry under `[Unreleased]` in [CHANGELOG.md](CHANGELOG.md) when the change is visible to users.
5. Open a pull request using the pull request template.

## Checks

Run these before opening a pull request:

```sh
luce check
luce test
luce lint
luce build <package>.main --db .luce-db -o <program>
luce audit --strict-zero-llvm <program>
```

A pull request is ready for review only when:

- the build succeeds and the tests pass,
- every binary produced by the change passes `luce audit --strict-zero-llvm` (exit code 0),
- `readelf -d <program>` shows no `TEXTREL` entry,
- the examples in [examples/](examples/README.md) still build, run and pass the audit.

## Native backend policy

Luce generates native code with its own backend. A change must not:

- add a dependency on LLVM, `libLLVM` or an LLVM-based code generator,
- add a runtime loader that opens an LLVM library,
- weaken or skip the `luce audit --strict-zero-llvm` gate in CI.

If a change needs a new code generation path, describe it in the pull request and show the audit output.

## Code style

- Follow the style of the surrounding code.
- Use `pub` for exported items and `priv` for hidden ones.
- Write comments that explain why, not what.
- Keep documentation in English, clear and short. Do not use emojis in repository files.

## Commits

- Use short, imperative subject lines, for example `fix(backend): keep loop index in register`.
- Keep unrelated changes in separate commits.
- Mention the issue number when there is one: `Closes #12`.

## Pull requests

- Explain what changed and why.
- List the exact commands you ran and their results.
- Disclose AI assistance if you used it, and confirm that you read and verified every line.

## Security

Do not report security issues in public issues or pull requests. Write to [security@soridia.com](mailto:security@soridia.com). See [SECURITY.md](SECURITY.md).
