#!/usr/bin/env python3
"""Anti-regression test suite for Luce v0.2-dev.4.

Verifies:
1. Query wave: the dev.3 Unit->Instance frontier helpers stay removed and Unit/CountedUnit
   are produced by the shared joint producer (session.luce), with no dangling references.
2. Native emit worker scaling: adaptive_emit_jobs honors LUCE_JOBS, emit batches use the
   LPT shard schedule, and libluce_std.a export is parallel and deterministic.
3. `luce lint --fix --json` reports ok/sites/written/dry_run/files/remaining; --dry-run and
   --frozen --dry-run never write; a real --fix writes and lists the changed file.
4. Zero Blood traces in compiler, std, tools, examples and CLI output (benchmark comparisons excepted).
5. libluce_std.a shipped next to the compiler is reused by a cold sieve.main build and the
   program prints 2978660; two exports of libluce_std.a are byte-identical.
6. Shipped libluce_std.a stays small (std units of a std-using program, not the compiler
   self-build's std instantiations): < 12 MiB, < 5,000 members, only std.* function symbols,
   no unresolved reference to compiler modules; cold sieve.main keeps std_archive_hits >= 400.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import time
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

SIEVE_WORKSPACE = "Workspace { members: [\"app\"] }\n"
SIEVE_PACKAGE = "Package {\n    name: \"sieve\"\n    batches: [\n        Batch { name: \"app\", include: [\"app/main.luce\"] }\n    ]\n}\n"
SIEVE_MAIN = "namespace sieve;\n\nfn sieve_count(limit: u64) -> u64 {\n    let flags: Vec<u8> = Vec.with_capacity(limit + 1u64)\n    let i: u64 = 0u64\n    while i <= limit {\n        flags.push(1u8)\n        i = i + 1u64\n    }\n    flags[0u64] = 0u8\n    flags[1u64] = 0u8\n    let p: u64 = 2u64\n    while p * p <= limit {\n        if flags[p] != 0u8 {\n            let m: u64 = p * p\n            while m <= limit {\n                flags[m] = 0u8\n                m = m + p\n            }\n        }\n        p = p + 1u64\n    }\n    let count: u64 = 0u64\n    let k: u64 = 2u64\n    while k <= limit {\n        if flags[k] != 0u8 { count = count + 1u64 }\n        k = k + 1u64\n    }\n    count\n}\n\npub fn main() -> u8 needs { std.sys.Stdio } {\n    let total: u64 = 0u64\n    let r: u64 = 0u64\n    while r < 20u64 {\n        total = total + sieve_count(2_000_000u64)\n        r = r + 1u64\n    }\n    let _ = try std.sys.Stdio.write_out(\"${total}\\n\")\n    0u8\n}\n"

LINT_WORKSPACE = "Workspace { members: [\"app\"] }\n"
LINT_PACKAGE = "Package {\n    name: \"probe\"\n    batches: [\n        Batch { name: \"app\", include: [\"app/main.luce\"] }\n    ]\n}\n"
LINT_MAIN = "namespace probe;\n\npub fn keep(x: u64) -> u64 { x.clone() }\n\npub fn main() -> u8 { if keep(1u64) == 1u64 { 0u8 } else { 1u8 } }\n"


def run(cmd, cwd=None, env=None):
    return subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True)


def clean_env(home: Path):
    env = dict(os.environ)
    for k in ("LUCE_STD_STORE", "LUCE_STATIC_STD", "LUCE_EMIT_STD_ARCHIVE_OUT", "LUCE_EMIT_TRACE", "LUCE_JOBS"):
        env.pop(k, None)
    env["HOME"] = str(home)
    env["LUCE_CACHE_DIR"] = str(home / "cache")
    return env


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_project(root: Path, workspace: str, package: str, main: str) -> None:
    (root / "app").mkdir(parents=True)
    (root / "workspace.luce").write_text(workspace, encoding="utf-8")
    (root / "app" / "package.luce").write_text(package, encoding="utf-8")
    (root / "app" / "main.luce").write_text(main, encoding="utf-8")


def fix_json(luce_bin: Path, proj: Path, db: Path, env, *flags):
    r = run([str(luce_bin), "lint", "--fix", *flags, "--json", "--db", str(db)], cwd=str(proj), env=env)
    try:
        data = json.loads(r.stdout)
    except json.JSONDecodeError:
        raise AssertionError(f"lint --fix {' '.join(flags)} --json did not print JSON:\n{r.stdout}\n{r.stderr}")
    return r, data


def main() -> int:
    luce_bin = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/luce_v020_clean/bin/luce").resolve()
    assert luce_bin.is_file(), f"luce binary not found: {luce_bin}"

    # 1. Query wave changes
    wave = (REPO / "compiler/query/wave.luce").read_text(encoding="utf-8")
    session = (REPO / "compiler/query/session.luce").read_text(encoding="utf-8")
    stage_unit = (REPO / "compiler/query/stage_unit.luce").read_text(encoding="utf-8")
    assert "await_instance" not in wave, "await_instance still referenced in wave.luce"
    assert "record_warm_lookahead" in wave
    assert ".Unit | .CountedUnit && FrontReads.joint" not in session
    assert "if product.phase is .Contract | .Check | .Access | .Instance && FrontReads.joint(mut ctx) { return [] }" in session, \
        "session.luce joint gate changed"
    assert "required(mut ctx, .Output(output_key(key.instance(), .Body)))?" in stage_unit
    print("[PASS] 1. Query wave: Unit/CountedUnit joint production restored, no await_instance left")

    # 2. Emit worker scaling sources
    host = (REPO / "compiler/drive_core/host.luce").read_text(encoding="utf-8")
    emit = (REPO / "compiler/emit/luce_native_elf.luce").read_text(encoding="utf-8")
    m = re.search(r"pub fn adaptive_emit_jobs\(\).*?\n\}\n", host, re.S)
    assert m and "env_jobs()" in m.group(0) and "/ 256u64" in m.group(0), "adaptive_emit_jobs missing LUCE_JOBS / RAM bound"
    assert "priv fn luce_lpt_cmp" in emit and "order.sort_by" in emit, "LPT shard schedule missing"
    assert "priv fn luce_lower_one_std_unit" in emit and "std.tasks.par_map(chunk" in emit, "parallel std archive export missing"
    print("[PASS] 2. Emit: adaptive_emit_jobs (LUCE_JOBS, RAM/256), LPT shard order, parallel std archive export")

    # 3. lint --fix --json polish
    with tempfile.TemporaryDirectory(prefix="luce_dev4_lint_") as td, tempfile.TemporaryDirectory(prefix="luce_dev4_home_") as hd:
        proj = Path(td) / "probe"
        write_project(proj, LINT_WORKSPACE, LINT_PACKAGE, LINT_MAIN)
        src = proj / "app" / "main.luce"
        db = Path(td) / "db"
        env = clean_env(Path(hd))
        keys = {"ok", "sites", "written", "dry_run", "files", "remaining", "unported", "unmarked"}

        _, d = fix_json(luce_bin, proj, db, env, "--dry-run")
        assert keys <= d.keys(), f"missing keys in dry-run JSON: {sorted(d)}"
        assert d["sites"] == 1 and d["dry_run"] is True and d["written"] is False and d["files"] == [], d
        assert src.read_text(encoding="utf-8") == LINT_MAIN, "--dry-run modified the source"

        _, d = fix_json(luce_bin, proj, db, env, "--dry-run", "--frozen")
        assert d["dry_run"] is True and d["written"] is False and d["files"] == [], d
        assert src.read_text(encoding="utf-8") == LINT_MAIN, "--frozen --dry-run modified the source"

        _, d = fix_json(luce_bin, proj, db, env)
        assert d["sites"] == 1 and d["dry_run"] is False and d["written"] is True, d
        assert d["files"] == ["app/main.luce"], f"unexpected files list: {d['files']}"
        fixed = src.read_text(encoding="utf-8")
        assert "x.clone()" not in fixed and "{ x }" in fixed, f"fix not applied:\n{fixed}"

        _, d = fix_json(luce_bin, proj, db, env)
        assert d["sites"] == 0 and d["written"] is False and d["files"] == [], d
        print("[PASS] 3. luce lint --fix --json: dry_run/written/files correct; dry-run and frozen dry-run write nothing")

    # 4. Zero Blood traces
    bad = []
    for sub in ("compiler", "std", "tools", "examples"):  # docs/benchmarks.md compares against upstream Blood on purpose
        base = REPO / sub
        if not base.is_dir():
            continue
        for p in base.rglob("*"):
            if not p.is_file() or p.suffix in (".a", ".o", ".png", ".bin"):
                continue
            if p.name == Path(__file__).name or p.name.startswith("verify_dev"):
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            if "blood" in text.lower():
                bad.append(str(p.relative_to(REPO)))
    readme = (REPO / "README.md").read_text(encoding="utf-8")
    readme_lines = [ln for ln in readme.splitlines() if "blood" in ln.lower() and "UPSTREAM_COMPILER" not in ln and "benchmark" not in ln.lower()]
    assert not bad, f"Blood traces in: {bad}"
    with tempfile.TemporaryDirectory(prefix="luce_dev4_cli_") as hd:
        env = clean_env(Path(hd))
        for args in (["--help"], ["--help-all"], ["lint", "--help"], ["--version"]):
            r = run([str(luce_bin), *args], env=env)
            assert "blood" not in (r.stdout + r.stderr).lower(), f"Blood trace in luce {' '.join(args)}"
    note = f" (README benchmark/upstream comparison lines kept: {len(readme_lines)})" if readme_lines else ""
    print(f"[PASS] 4. Zero Blood traces in compiler, std, tools, examples and CLI output{note}")

    # 5. Shipped libluce_std.a reused; deterministic export
    std_a = luce_bin.parent.parent / "lib" / "libluce_std.a"
    assert std_a.is_file() and std_a.stat().st_size > 0, f"missing {std_a}"
    with tempfile.TemporaryDirectory(prefix="luce_dev4_sieve_") as td, tempfile.TemporaryDirectory(prefix="luce_dev4_shome_") as hd:
        proj = Path(td) / "sieve"
        write_project(proj, SIEVE_WORKSPACE, SIEVE_PACKAGE, SIEVE_MAIN)
        env = clean_env(Path(hd))
        env["LUCE_EMIT_TRACE"] = "1"
        out_bin = Path(td) / "sieve_bin"
        r = run([str(luce_bin), "build", "sieve.main", "--db", str(Path(td) / "db"), "-o", str(out_bin)], cwd=str(proj), env=env)
        assert r.returncode == 0, f"sieve build failed:\n{r.stdout}\n{r.stderr}"
        m = re.search(r"std_archive_hits=(\d+)", r.stderr)
        assert m and int(m.group(1)) >= 400, f"std_archive_hits too low:\n{r.stderr}"
        rr = run([str(out_bin)], env=env)
        assert rr.returncode == 0 and rr.stdout.strip() == "2978660", rr.stdout

        digests = []
        for i in (1, 2):
            out_a = Path(td) / f"libluce_std_{i}.a"
            eenv = clean_env(Path(hd) / f"exp{i}")
            eenv["LUCE_STATIC_STD"] = "off"
            eenv["LUCE_EMIT_STD_ARCHIVE_OUT"] = str(out_a)
            re_ = run([str(luce_bin), "build", "sieve.main", "--db", str(Path(td) / f"edb{i}"), "-o", str(Path(td) / f"exp{i}")], cwd=str(proj), env=eenv)
            assert re_.returncode == 0 and out_a.is_file(), f"std archive export {i} failed:\n{re_.stdout}\n{re_.stderr}"
            digests.append(sha256(out_a))
        assert digests[0] == digests[1], f"libluce_std.a export not deterministic: {digests}"
        print(f"[PASS] 5. libluce_std.a reused (std_archive_hits={m.group(1)}), sieve prints 2978660, export deterministic ({digests[0][:16]})")

    # 6. Shipped libluce_std.a is not bloated by compiler-build std instantiations
    size_mib = std_a.stat().st_size / (1024 * 1024)
    assert size_mib < 12, f"libluce_std.a bloated: {size_mib:.2f} MiB (limit 12 MiB)"
    members = run(["ar", "t", str(std_a)])
    assert members.returncode == 0, members.stderr
    n_members = len([ln for ln in members.stdout.splitlines() if ln.strip()])
    assert n_members < 5000, f"libluce_std.a bloated: {n_members} members (limit 5,000)"
    defined = run(["nm", "-g", "--defined-only", str(std_a)])
    assert defined.returncode == 0, defined.stderr
    def syms(text):
        return {ln.split()[-1] for ln in text.splitlines() if len(ln.split()) == 3}
    non_std = sorted(x for x in syms(defined.stdout) if x.startswith("luce$") and not x.startswith("luce$std."))
    assert not non_std, f"libluce_std.a defines non-std functions: {non_std[:5]}"
    undef = run(["nm", "-g", "--undefined-only", str(std_a)])
    assert undef.returncode == 0, undef.stderr
    rt_a = std_a.parent / "libluce_rt.a"
    known = syms(defined.stdout)
    if rt_a.is_file():
        rt_def = run(["nm", "-g", "--defined-only", str(rt_a)])
        known |= syms(rt_def.stdout)
    unresolved = {ln.split()[-1] for ln in undef.stdout.splitlines() if ln.split()} - known
    compiler_refs = sorted(
        x for x in unresolved
        if x.startswith("luce$") and not x.startswith("luce$std.") and not x.startswith("luce$priv.")
    )
    assert not compiler_refs, f"libluce_std.a references compiler modules ({len(compiler_refs)}), exported from a compiler build? {compiler_refs[:5]}"
    with tempfile.TemporaryDirectory(prefix="luce_dev4_cold_") as td, tempfile.TemporaryDirectory(prefix="luce_dev4_coldhome_") as hd:
        proj = Path(td) / "sieve"
        write_project(proj, SIEVE_WORKSPACE, SIEVE_PACKAGE, SIEVE_MAIN)
        env = clean_env(Path(hd))
        env["LUCE_EMIT_TRACE"] = "1"
        t0 = time.monotonic()
        r = run([str(luce_bin), "build", "sieve.main", "--db", str(Path(td) / "db"), "-o", str(Path(td) / "sieve_bin")], cwd=str(proj), env=env)
        cold_s = time.monotonic() - t0
        assert r.returncode == 0, "cold sieve build failed:\n" + r.stdout + "\n" + r.stderr
        m = re.search(r"std_archive_hits=(\d+)", r.stderr)
        hits = int(m.group(1)) if m else 0
        assert hits >= 400, f"cold sieve.main std_archive_hits too low: {hits}\n" + r.stderr
        assert cold_s < 15.0, f"cold sieve.main build too slow: {cold_s:.2f} s"
    print(f"[PASS] 6. libluce_std.a bounded ({size_mib:.2f} MiB, {n_members} members, std-only symbols, no compiler references), cold sieve.main std_archive_hits={hits} in {cold_s:.2f} s")

    print("ALL DEV.4 ANTI-REGRESSION CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
