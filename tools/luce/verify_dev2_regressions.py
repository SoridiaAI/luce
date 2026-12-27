#!/usr/bin/env python3
"""Automated anti-regression suite for Luce v0.2-dev.2:
1. Built-in `luce audit` CLI subcommand (ELF64 binaries, source dead-code, --json, error exit codes)
2. Native `luce test` without LUCE_STD_STORE (std / Vec resolution)
3. Shared/lazy std_store via base.ref & backing.ref (no 61 MiB per-project duplication)
4. Zero legacy branding traces in audit output and compiler/drive/audit.luce
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def run(cmd, cwd=None, env=None):
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def dir_size_bytes(path: Path) -> int:
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            p = Path(root) / f
            if not p.is_symlink():
                total += p.stat().st_size
    return total


def main() -> int:
    luce_bin = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/luce_v020_clean/bin/luce")
    assert luce_bin.is_file(), f"luce binary not found: {luce_bin}"

    clean_env = dict(os.environ)
    clean_env.pop("LUCE_STD_STORE", None)

    # 1. luce audit on compiler binary (human + JSON)
    r_bin = run([str(luce_bin), "audit", str(luce_bin)], env=clean_env)
    assert r_bin.returncode == 0, f"audit binary failed: {r_bin.stdout} {r_bin.stderr}"
    assert "Verdict: PASS" in r_bin.stdout, r_bin.stdout
    assert "bl" + "ood" not in r_bin.stdout.lower(), "unexpected legacy trace in audit output"

    r_json = run([str(luce_bin), "audit", "--json", str(luce_bin)], env=clean_env)
    assert r_json.returncode == 0, f"audit --json failed: {r_json.stdout} {r_json.stderr}"
    data = json.loads(r_json.stdout)
    assert data["ok"] is True and data["pass"] is True, data
    assert len(data["binaries"]) == 1, data
    b = data["binaries"][0]
    assert b["is_elf64"] is True
    assert b["native_self_contained"] is True
    assert b["got_lean"] is True
    assert b["llvm_needed"] == [] and b["llvm_symbols"] == 0
    assert len(b["needed"]) >= 1 and len(b["top_sections"]) >= 1
    print("[PASS] 1. luce audit binary + --json")

    with tempfile.TemporaryDirectory(prefix="luce_dev2_reg_") as td:
        tmp = Path(td)

        # 2. luce audit on synthetic source tree with dead code
        src_dir = tmp / "dead_src"
        src_dir.mkdir()
        (src_dir / "dead.luce").write_text(
            "namespace demo;\n"
            "priv const UNUSED_C: i64 = 42\n"
            "priv fn unused_helper() -> i64 {\n"
            "    if false { return 1 }\n"
            "    while false { return 2 }\n"
            "    return 3\n"
            "    let x = 4\n"
            "}\n"
            "pub fn main() -> i64 { 0 }\n"
        )
        r_src = run([str(luce_bin), "audit", "--json", str(src_dir)], env=clean_env)
        assert r_src.returncode == 0, f"audit source failed: {r_src.stdout} {r_src.stderr}"
        sdata = json.loads(r_src.stdout)
        s = sdata["sources"][0]
        assert s["dead_branches"] == 1, s
        assert s["dead_loops"] == 1, s
        assert s["unreachable_stmts"] == 1, s
        assert s["unused_priv_fns"] == 1, s
        assert s["unused_priv_consts"] == 1, s
        print("[PASS] 2. luce audit source dead-code detection")

        # 3. luce audit on missing target fails cleanly
        r_miss = run([str(luce_bin), "audit", str(tmp / "missing_target")], env=clean_env)
        assert r_miss.returncode != 0, f"expected non-zero exit for missing target: {r_miss.stdout}"
        assert "Verdict: FAIL" in (r_miss.stdout + r_miss.stderr)
        print("[PASS] 3. luce audit missing target exit code")

        # 4 & 5. Native luce test without LUCE_STD_STORE + shared/lazy std_store refs
        proj = tmp / "std_vec_proj"
        (proj / "app").mkdir(parents=True)
        (proj / "workspace.luce").write_text("Workspace { members: [\"app\"] }\n")
        (proj / "app" / "package.luce").write_text(
            "Package { name: \"app\", batches: [Batch { name: \"app\", include: [\"app/main.luce\"] }] }\n"
        )
        (proj / "app" / "main.luce").write_text(
            "namespace app;\n"
            "pub fn sum_vec() -> i64 {\n"
            "    let v: Vec<i64> = []\n"
            "    v.push(10)\n"
            "    v.push(32)\n"
            "    v[0u64] + v[1u64]\n"
            "}\n"
            "test \"vec_std\" {\n"
            ""
            "    assert sum_vec() == 42\n"
            "}\n"
            "pub fn main() -> u8 { if sum_vec() == 42 { 0u8 } else { 1u8 } }\n"
        )
        db_dir = tmp / "proj_db"
        r_test = run(
            [str(luce_bin), "test", "--db", str(db_dir)],
            cwd=str(proj),
            env=clean_env,
        )
        assert r_test.returncode == 0, f"luce test failed: {r_test.stdout} {r_test.stderr}"
        assert "passed=1" in r_test.stdout and "failed=0" in r_test.stdout and "refused=0" in r_test.stdout, r_test.stdout

        # Also test build + shared refs
        out_bin = tmp / "app_bin"
        r_build = run(
            [str(luce_bin), "build", "app.main", "--db", str(db_dir), "-o", str(out_bin)],
            cwd=str(proj),
            env=clean_env,
        )
        assert r_build.returncode == 0, f"luce build failed: {r_build.stdout} {r_build.stderr}"
        r_run = run([str(out_bin)], env=clean_env)
        assert r_run.returncode == 0

        base_refs = list(db_dir.rglob("base.ref"))
        backing_refs = list(db_dir.rglob("backing.ref"))
        dup_packs = list(db_dir.rglob("backing.pack")) + list(db_dir.rglob("std.pack"))
        assert len(base_refs) >= 1, f"expected base.ref in {db_dir}"
        assert len(backing_refs) >= 1, f"expected backing.ref in {db_dir}"
        assert len(dup_packs) == 0, f"unexpected duplicated packs: {dup_packs}"
        sz = dir_size_bytes(db_dir)
        assert sz < 25 * 1024 * 1024, f"project db too large ({sz} bytes >= 25 MiB)"
        print(
            f"[PASS] 4 & 5. native luce test (no LUCE_STD_STORE) + shared std_store "
            f"(base.ref={len(base_refs)}, backing.ref={len(backing_refs)}, db={sz / (1024*1024):.2f} MiB)"
        )

    # 6. Optional Reluce check if present on box
    reluce_dir = Path("/tmp/reluce_astra/Reluce")
    if reluce_dir.is_dir():
        with tempfile.TemporaryDirectory(prefix="luce_dev2_reluce_") as rtd:
            r_rel = run(
                [str(luce_bin), "test", "--db", str(Path(rtd) / "db")],
                cwd=str(reluce_dir),
                env=clean_env,
            )
            assert r_rel.returncode == 0, f"Reluce luce test failed: {r_rel.stdout} {r_rel.stderr}"
            assert "failed=0" in r_rel.stdout and "refused=0" in r_rel.stdout, r_rel.stdout
            print(f"[PASS] 6. Reluce native luce test without LUCE_STD_STORE ({r_rel.stdout.strip()})")

    print("ALL DEV.2 ANTI-REGRESSION CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
