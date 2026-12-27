#!/usr/bin/env python3
"""Anti-regression test suite for Luce v0.2-dev.3.

Verifies:
1. `luce --help` and `luce --help-all` list `audit` (and zero Blood traces).
2. Precompiled native `libluce_std.a` is present alongside the toolchain and reused during cold builds (`std_archive_hits > 0`).
3. `luce audit --binary` reports PASS on a binary linked against `libluce_std.a`.
4. `sieve.main` compiles cleanly with `libluce_std.a` and outputs `2978660`.
5. Reluce `luce test` passes 9/9 without `LUCE_STD_STORE` and keeps a lean `.luce` cache.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

SIEVE_WORKSPACE = "Workspace { members: [\"app\"] }\n"
SIEVE_PACKAGE = "Package {\n    name: \"sieve\"\n    batches: [\n        Batch { name: \"app\", include: [\"app/main.luce\"] }\n    ]\n}\n"
SIEVE_MAIN = "namespace sieve;\n\n// Counts the prime numbers up to 2,000,000 with the sieve of Eratosthenes,\n// repeated 20 times, and prints the total.\n\nfn sieve_count(limit: u64) -> u64 {\n    let flags: Vec<u8> = Vec.with_capacity(limit + 1u64)\n    let i: u64 = 0u64\n    while i <= limit {\n        flags.push(1u8)\n        i = i + 1u64\n    }\n    flags[0u64] = 0u8\n    flags[1u64] = 0u8\n    let p: u64 = 2u64\n    while p * p <= limit {\n        if flags[p] != 0u8 {\n            let m: u64 = p * p\n            while m <= limit {\n                flags[m] = 0u8\n                m = m + p\n            }\n        }\n        p = p + 1u64\n    }\n    let count: u64 = 0u64\n    let k: u64 = 2u64\n    while k <= limit {\n        if flags[k] != 0u8 { count = count + 1u64 }\n        k = k + 1u64\n    }\n    count\n}\n\npub fn main() -> u8 needs { std.sys.Stdio } {\n    let total: u64 = 0u64\n    let r: u64 = 0u64\n    while r < 20u64 {\n        total = total + sieve_count(2_000_000u64)\n        r = r + 1u64\n    }\n    let _ = try std.sys.Stdio.write_out(\"${total}\\n\")\n    0u8\n}\n\npriv fn dev2_bench_helper() -> i64 { 43 }\n"


def run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)


def clean_env_with_home(home_dir: Path):
    env = dict(os.environ)
    for k in ("LUCE_STD_STORE", "LUCE_STATIC_STD", "LUCE_EMIT_STD_ARCHIVE_OUT", "LUCE_EMIT_TRACE"):
        env.pop(k, None)
    env["HOME"] = str(home_dir)
    return env


def dir_size_bytes(path: Path) -> int:
    total = 0
    for p in path.rglob("*"):
        if p.is_file() and not p.is_symlink():
            total += p.stat().st_size
    return total


def main() -> int:
    luce_bin = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/luce_v020_clean/bin/luce").resolve()
    assert luce_bin.is_file(), f"luce binary not found: {luce_bin}"

    # 1. luce --help & luce --help-all list audit, zero Blood traces
    r_help = run([str(luce_bin), "--help"])
    assert r_help.returncode == 0, r_help.stderr
    assert re.search(r"(?m)^\s+audit\s+", r_help.stdout), f"audit missing from --help:\n{r_help.stdout}"
    assert "blood" not in (r_help.stdout + r_help.stderr).lower(), "Blood trace in --help"

    r_help_all = run([str(luce_bin), "--help-all"])
    assert r_help_all.returncode == 0, r_help_all.stderr
    assert "luce audit" in r_help_all.stdout, f"luce audit missing from --help-all:\n{r_help_all.stdout}"
    assert "blood" not in (r_help_all.stdout + r_help_all.stderr).lower(), "Blood trace in --help-all"
    print("[PASS] 1. luce --help & --help-all list audit (zero Blood traces)")

    # 2. libluce_std.a presence alongside toolchain
    std_a = luce_bin.parent.parent / "lib" / "libluce_std.a"
    assert std_a.is_file() and std_a.stat().st_size > 0, f"missing libluce_std.a at {std_a}"
    print(f"[PASS] 2. libluce_std.a present ({std_a}, {std_a.stat().st_size / (1024*1024):.2f} MiB)")

    # 3 & 4. Cold sieve.main build reuses libluce_std.a, outputs 2978660, passes luce audit
    with tempfile.TemporaryDirectory(prefix="luce_dev3_sieve_") as td, tempfile.TemporaryDirectory(prefix="luce_dev3_home_") as hd:
        proj = Path(td) / "sieve_proj"
        (proj / "app").mkdir(parents=True)
        (proj / "workspace.luce").write_text(SIEVE_WORKSPACE, encoding="utf-8")
        (proj / "app" / "package.luce").write_text(SIEVE_PACKAGE, encoding="utf-8")
        (proj / "app" / "main.luce").write_text(SIEVE_MAIN, encoding="utf-8")
        out_bin = Path(td) / "sieve_bin"
        db_dir = Path(td) / "db"

        env = clean_env_with_home(Path(hd))
        env["LUCE_EMIT_TRACE"] = "1"
        r_build = run(
            [str(luce_bin), "build", "sieve.main", "--db", str(db_dir), "-o", str(out_bin), "--stats"],
            cwd=str(proj),
            env=env,
        )
        assert r_build.returncode == 0, f"sieve build failed:\n{r_build.stdout}\n{r_build.stderr}"
        m_hits = re.search(r"std_archive_hits=(\d+)", r_build.stderr)
        assert m_hits is not None, f"missing std_archive_hits trace:\n{r_build.stderr}"
        hits = int(m_hits.group(1))
        assert hits >= 400, f"expected >= 400 std_archive_hits on sieve, got {hits}"
        print(f"[PASS] 3. Cold build reused libluce_std.a (std_archive_hits={hits})")

        r_run = run([str(out_bin)], env=env)
        assert r_run.returncode == 0, f"sieve_bin failed: {r_run.stderr}"
        assert r_run.stdout.strip() == "2978660", f"unexpected sieve output: {r_run.stdout!r}"
        print("[PASS] 4. sieve.main executed cleanly and printed 2978660")

        r_audit = run([str(luce_bin), "audit", "--binary", str(out_bin)], env=env)
        assert r_audit.returncode == 0, f"luce audit failed:\n{r_audit.stdout}\n{r_audit.stderr}"
        assert "Verdict: PASS" in r_audit.stdout, f"audit did not PASS:\n{r_audit.stdout}"
        assert "blood" not in (r_audit.stdout + r_audit.stderr).lower(), "Blood trace in audit output"
        print("[PASS] 5. luce audit PASS on binary linked against libluce_std.a")

    # 6. Reluce 9/9 luce test without LUCE_STD_STORE
    reluce_dir = Path("/tmp/reluce_astra/Reluce")
    if reluce_dir.is_dir():
        with tempfile.TemporaryDirectory(prefix="luce_dev3_rel_") as rtd, tempfile.TemporaryDirectory(prefix="luce_dev3_rel_home_") as rhd:
            env = clean_env_with_home(Path(rhd))
            db_dir = Path(rtd) / "db"
            r_rel = run([str(luce_bin), "test", "--db", str(db_dir)], cwd=str(reluce_dir), env=env)
            assert r_rel.returncode == 0, f"Reluce luce test failed:\n{r_rel.stdout}\n{r_rel.stderr}"
            assert "passed=9" in r_rel.stdout and "failed=0" in r_rel.stdout and "refused=0" in r_rel.stdout, r_rel.stdout
            sz_mib = dir_size_bytes(db_dir) / (1024 * 1024)
            assert sz_mib < 25.0, f"Reluce db too large: {sz_mib:.2f} MiB"
            print(f"[PASS] 6. Reluce luce test 9/9 without LUCE_STD_STORE (db={sz_mib:.2f} MiB)")

    print("ALL DEV.3 ANTI-REGRESSION CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
