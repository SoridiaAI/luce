# The Luce ecosystem

<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="../assets/icons/luce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="../assets/icons/luce-light.svg"><img src="../assets/icons/luce-light.svg" alt="Luce" width="56" height="56"></picture>
</p>

<p align="center">Code, built lean.</p>

Luce is the foundation of a small family of tools made by [Soridia](https://soridia.com). Each tool has its own name and purpose.

<table>
  <tr><th></th><th>Project</th><th>What it is</th><th>Status</th></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/icons/luce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="../assets/icons/luce-light.svg"><img src="../assets/icons/luce-light.svg" alt="Luce" width="28" height="28"></picture></td><td><strong>Luce</strong></td><td>Zero-LLVM native systems language and compiler.</td><td>Pre-alpha, in this repository</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/icons/luce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="../assets/icons/luce-light.svg"><img src="../assets/icons/luce-light.svg" alt="Luce Audit" width="28" height="28"></picture></td><td><strong>Luce Audit</strong></td><td><code>luce audit</code>. Strict source and binary zero-LLVM and hygiene verification. See <a href="luce-audit.md">Luce Audit</a>.</td><td>Available</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/icons/reluce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="../assets/icons/reluce-light.svg"><img src="../assets/icons/reluce-light.svg" alt="Reluce" width="28" height="28"></picture></td><td><strong>Reluce</strong></td><td><em>Bring your code to Luce.</em> Verified migration tool, planned as <code>luce migrate</code> and <code>luce verify</code>.</td><td>Planned</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/icons/coluce-dark.svg"><source media="(prefers-color-scheme: light)" srcset="../assets/icons/coluce-light.svg"><img src="../assets/icons/coluce-light.svg" alt="Coluce" width="28" height="28"></picture></td><td><strong>Coluce</strong></td><td><em>Build together.</em> Official Luce package manager and registry.</td><td>Planned</td></tr>
  <tr><td><picture><source media="(prefers-color-scheme: dark)" srcset="../assets/icons/facette-dark.svg"><source media="(prefers-color-scheme: light)" srcset="../assets/icons/facette-light.svg"><img src="../assets/icons/facette-light.svg" alt="Facette" width="28" height="28"></picture></td><td><strong>Facette</strong></td><td>Visual interactive binary explorer written in Luce.</td><td>Planned</td></tr>
</table>

## Status meanings

- **Available**: part of the current Luce release.
- **Pre-alpha**: usable, but commands and behavior can still change before 1.0.
- **Planned**: announced, not released yet. Planned commands are not part of the current `luce` command line.

Questions: [luce@soridia.com](mailto:luce@soridia.com).
