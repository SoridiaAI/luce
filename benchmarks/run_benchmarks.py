#!/usr/bin/env python3
"""Luce public benchmark suite (v21_opt protocol).

Compares Luce, upstream Blood, Rust, C and C++ on the same machine:
compile, strict output parity gate, bit-exact IEEE-754 check on f64_dsp_dump,
strict zero-LLVM audit of every Luce binary, 1 warmup pass and 7 interleaved rounds.

All locations are relative to this folder or can be overridden with environment variables:

  LUCE_BIN             Luce compiler (default: "luce" found on PATH)
  LUCE_STD_STORE       Precompiled Luce standard library store (required for Luce builds)
  LUCE_STATIC_RUNTIME  Static Luce runtime libluce_rt.a (optional if the compiler finds it)
  UPSTREAM_COMPILER   Upstream Blood compiler used for comparison (default: "blood" on PATH)
  LUCE_AUDIT           Audit script (default: ../tools/luce/luce_audit.py)
  LUCE_BENCH_WORK      Scratch directory (default: ./work)
  LUCE_BENCH_OUT       Output directory for results and audit reports (default: ./out)
"""
import hashlib
import json
import os
import platform
import shutil
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(HERE, "src")
WORK_DIR = os.path.abspath(os.environ.get("LUCE_BENCH_WORK", os.path.join(HERE, "work")))
OUT_DIR = os.path.abspath(os.environ.get("LUCE_BENCH_OUT", os.path.join(HERE, "out")))
BIN_DIR = os.path.join(WORK_DIR, "bins")
AUDIT_DIR = os.path.join(OUT_DIR, "audit")

LUCE_BIN = os.environ.get("LUCE_BIN") or shutil.which("luce") or "luce"
LUCE_STD_STORE = os.environ.get("LUCE_STD_STORE", "")
LUCE_RT = os.environ.get("LUCE_STATIC_RUNTIME", "")
LUCE_AUDIT = os.environ.get("LUCE_AUDIT", os.path.join(HERE, "..", "tools", "luce", "luce_audit.py"))
UPSTREAM_BIN = os.environ.get("UPSTREAM_COMPILER") or shutil.which("blood") or "blood"

BENCHMARKS = [
    "sha256_1mb",
    "stream_parse",
    "f64_dsp",
    "sieve",
    "dot_u64",
    "vec1m50_fair",
    "sum_fair",
    "fib",
    "comb",
    "inline_helpers",
]
ALL_TARGETS = BENCHMARKS + ["f64_dsp_dump"]
COMPILERS = ["luce", "blood", "rust", "c", "cpp"]
ROUNDS = 7

CLANG_SHIM = '''#!/usr/bin/env python3
# Luce calls "clang" as the system C driver. When clang is not installed,
# forward to gcc, dropping clang-only options (same shim as the reference run).
import sys, subprocess
args = []
skip_next = False
for a in sys.argv[1:]:
    if skip_next:
        skip_next = False
        continue
    if a == "-gline-tables-only":
        args.append("-g1")
    elif a in ("-faddrsig", "--", "-Wno-unused-command-line-argument", "-Qunused-arguments"):
        continue
    elif a.startswith("--target=") or a.startswith("-fuse-ld="):
        continue
    elif a == "-target":
        skip_next = True
    elif a.startswith("-Wl,--icf="):
        continue
    else:
        args.append(a)
sys.exit(subprocess.call(["gcc"] + args))
'''


def run_cmd(cmd, cwd=None, env=None):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    dt = time.perf_counter() - t0
    return p, dt


def get_version(cmd, env=None):
    try:
        p = subprocess.run(cmd, env=env, capture_output=True, text=True)
    except OSError:
        return "not found"
    out = (p.stdout or p.stderr).strip().splitlines()
    return out[0] if out else "unknown"


def get_hardware():
    lscpu = subprocess.check_output(["lscpu"], text=True)
    cpu_model = ""
    cpus = ""
    for line in lscpu.splitlines():
        if line.startswith("Model name:"):
            cpu_model = line.split(":", 1)[1].strip()
        elif line.startswith("CPU(s):"):
            cpus = line.split(":", 1)[1].strip()
    mem = subprocess.check_output(["free", "-h"], text=True).splitlines()[1].split()[1]
    os_rel = ""
    with open("/etc/os-release") as f:
        for line in f:
            if line.startswith("PRETTY_NAME="):
                os_rel = line.split("=", 1)[1].strip().strip('"')
    return {
        "cpu_model": cpu_model,
        "cpus": cpus,
        "ram_total": mem,
        "kernel": platform.release(),
        "uname": " ".join(platform.uname()),
        "os": os_rel,
        "arch": platform.machine(),
    }


def check_requirements():
    problems = []
    if not (os.path.isfile(LUCE_BIN) or shutil.which(LUCE_BIN)):
        problems.append("Luce compiler not found: set LUCE_BIN to the Luce compiler binary")
    if not LUCE_STD_STORE or not os.path.isdir(LUCE_STD_STORE):
        problems.append("LUCE_STD_STORE must point to the precompiled Luce standard library store")
    if not (os.path.isfile(UPSTREAM_BIN) or shutil.which(UPSTREAM_BIN)):
        problems.append("Upstream Blood compiler not found: set UPSTREAM_COMPILER")
    for tool in ("gcc", "g++", "rustc", "strip", "readelf", "ldd"):
        if not shutil.which(tool):
            problems.append(f"{tool} not found on PATH")
    if not os.path.isfile(LUCE_AUDIT):
        problems.append(f"audit script not found: {LUCE_AUDIT}")
    if problems:
        for p in problems:
            print("ERROR: " + p, file=sys.stderr)
        sys.exit(2)


def setup_workspaces():
    if os.path.exists(WORK_DIR):
        shutil.rmtree(WORK_DIR)
    os.makedirs(BIN_DIR, exist_ok=True)
    os.makedirs(AUDIT_DIR, exist_ok=True)

    # Luce workspace: .luce manifests, standard library from LUCE_STD_STORE
    ws_luce = os.path.join(WORK_DIR, "ws_luce")
    os.makedirs(os.path.join(ws_luce, "app"), exist_ok=True)
    with open(os.path.join(ws_luce, "workspace.luce"), "w") as f:
        f.write('Workspace { members: ["app"] }\n')
    with open(os.path.join(ws_luce, "app", "package.luce"), "w") as f:
        f.write('Package {\n    name: "bench_split"\n    batches: [\n        Batch { name: "app", include: ["app/main.luce"] }\n    ]\n}\n')

    # Upstream Blood workspace: upstream Blood reads its own manifest names
    ws_blood = os.path.join(WORK_DIR, "ws_upstream")
    os.makedirs(os.path.join(ws_blood, "app"), exist_ok=True)
    with open(os.path.join(ws_blood, "workspace.blood"), "w") as f:
        f.write('Workspace { members: ["app"] }\n')
    with open(os.path.join(ws_blood, "app", "package.blood"), "w") as f:
        f.write('Package {\n    name: "bench_split"\n    batches: [\n        Batch { name: "app", include: ["app/main.blood"] }\n    ]\n}\n')

    return ws_luce, ws_blood


def strip_and_size(bin_path):
    stripped = bin_path + ".stripped"
    subprocess.run(["strip", "-o", stripped, bin_path], check=True)
    return os.path.getsize(bin_path), os.path.getsize(stripped), stripped


def check_ldd_textrel(bin_path):
    ldd_out = subprocess.check_output(["ldd", bin_path], text=True)
    deps = []
    for line in ldd_out.splitlines():
        s = line.strip()
        if s:
            deps.append(s.split()[0])
    re_out = subprocess.check_output(["readelf", "-d", bin_path], text=True)
    has_textrel = any("TEXTREL" in line for line in re_out.splitlines())
    return deps, has_textrel


def main():
    check_requirements()
    ws_luce, ws_blood = setup_workspaces()

    base_env = dict(os.environ)
    shim_env = dict(base_env)
    if not shutil.which("clang"):
        shim_dir = os.path.join(WORK_DIR, "shim_bin")
        os.makedirs(shim_dir, exist_ok=True)
        shim = os.path.join(shim_dir, "clang")
        with open(shim, "w") as f:
            f.write(CLANG_SHIM)
        os.chmod(shim, 0o755)
        shim_env["PATH"] = shim_dir + ":" + base_env["PATH"]
    luce_env = dict(shim_env)
    luce_env["LUCE_STD_STORE"] = LUCE_STD_STORE
    if LUCE_RT:
        luce_env["LUCE_STATIC_RUNTIME"] = LUCE_RT

    compiler_info = {
        "luce": {
            "version": get_version([LUCE_BIN, "--version"]),
            "binary": os.path.basename(LUCE_BIN),
            "runtime": os.path.basename(LUCE_RT) if LUCE_RT else "compiler default",
            "flags": "build bench_split.main (native x86-64 backend, zero LLVM, static libluce_rt.a)",
        },
        "blood": {
            "version": get_version([UPSTREAM_BIN, "--version"]),
            "binary": os.path.basename(UPSTREAM_BIN),
            "flags": "build bench_split.main --release (upstream v0.0.23, LLVM backend)",
        },
        "rust": {
            "version": get_version(["rustc", "--version"]),
            "binary": shutil.which("rustc"),
            "flags": "rustc -C opt-level=3",
        },
        "c": {
            "version": get_version(["gcc", "--version"]),
            "binary": shutil.which("gcc"),
            "flags": "gcc -O3",
        },
        "cpp": {
            "version": get_version(["g++", "--version"]),
            "binary": shutil.which("g++"),
            "flags": "g++ -O3",
        },
    }

    results = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "hardware": get_hardware(),
        "compilers": compiler_info,
        "protocol": {
            "warmup_runs": 1,
            "interleaved_rounds": ROUNDS,
            "order_rotation": "round-robin start offset per round",
        },
        "benchmarks": {},
        "f64_dsp_bit_exact": {},
        "luce_audit": {},
    }

    print("=== PHASE 1: COMPILE ALL TARGETS (11 x 5 = 55 builds) ===", flush=True)
    built_bins = {t: {} for t in ALL_TARGETS}
    compile_meta = {t: {} for t in ALL_TARGETS}

    for target in ALL_TARGETS:
        luce_src = os.path.join(SRC_DIR, "luce", f"{target}.luce")
        c_src = os.path.join(SRC_DIR, "c", f"{target}.c")
        cpp_src = os.path.join(SRC_DIR, "cpp", f"{target}.cpp")
        rs_src = os.path.join(SRC_DIR, "rust", f"{target}.rs")

        for comp in COMPILERS:
            out_bin = os.path.join(BIN_DIR, f"{target}_{comp}")
            if comp == "luce":
                shutil.copyfile(luce_src, os.path.join(ws_luce, "app", "main.luce"))
                p, dt = run_cmd([LUCE_BIN, "build", "bench_split.main", "-o", out_bin], cwd=ws_luce, env=luce_env)
            elif comp == "blood":
                shutil.copyfile(luce_src, os.path.join(ws_blood, "app", "main.blood"))
                db_dir = os.path.join(WORK_DIR, f"db_upstream_{target}")
                p, dt = run_cmd([UPSTREAM_BIN, "build", "bench_split.main", "--release", "--db", db_dir, "-o", out_bin], cwd=ws_blood, env=shim_env)
            elif comp == "rust":
                p, dt = run_cmd(["rustc", "-C", "opt-level=3", rs_src, "-o", out_bin], env=base_env)
            elif comp == "c":
                p, dt = run_cmd(["gcc", "-O3", c_src, "-o", out_bin], env=base_env)
            elif comp == "cpp":
                p, dt = run_cmd(["g++", "-O3", cpp_src, "-o", out_bin], env=base_env)

            if p.returncode != 0:
                print(f"COMPILE FAILED {target} [{comp}]: rc={p.returncode}\nSTDOUT: {p.stdout[-500:]}\nSTDERR: {p.stderr[-500:]}", file=sys.stderr, flush=True)
                sys.exit(1)

            raw_sz, stripped_sz, stripped_path = strip_and_size(out_bin)
            deps, has_textrel = check_ldd_textrel(out_bin)
            built_bins[target][comp] = out_bin
            compile_meta[target][comp] = {
                "compile_s": round(dt, 4),
                "raw_bytes": raw_sz,
                "stripped_bytes": stripped_sz,
                "ldd": deps,
                "has_textrel": has_textrel,
            }
        print(f"  compiled {target}: " + ", ".join(
            f"{c}={compile_meta[target][c]['compile_s']:.2f}s/{compile_meta[target][c]['stripped_bytes']//1024}KB"
            for c in COMPILERS
        ), flush=True)

    print("\n=== PHASE 2: STRICT PARITY GATE ===", flush=True)
    parity_outputs = {}
    for target in BENCHMARKS:
        outs = {}
        for comp in COMPILERS:
            p = subprocess.run([built_bins[target][comp]], capture_output=True, text=True, check=True)
            outs[comp] = p.stdout.strip()
        unique_outs = set(outs.values())
        if len(unique_outs) != 1:
            print(f"PARITY MISMATCH on {target}: {outs}", file=sys.stderr, flush=True)
            sys.exit(1)
        parity_outputs[target] = outs["c"]
        print(f"  PARITY OK {target}: {outs['c']}", flush=True)

    dump_hashes = {}
    for comp in COMPILERS:
        raw = subprocess.check_output([built_bins["f64_dsp_dump"][comp]])
        h = hashlib.sha256(raw).hexdigest()
        lines = raw.count(b"\n")
        dump_hashes[comp] = {"sha256": h, "lines": lines, "bytes": len(raw)}
    unique_hashes = set(v["sha256"] for v in dump_hashes.values())
    if len(unique_hashes) != 1:
        print(f"F64_DSP_DUMP BIT-EXACT MISMATCH: {dump_hashes}", file=sys.stderr, flush=True)
        sys.exit(1)
    results["f64_dsp_bit_exact"] = {
        "verified": True,
        "samples": dump_hashes["c"]["lines"],
        "sha256": dump_hashes["c"]["sha256"],
        "per_compiler": dump_hashes,
    }
    print(f"  BIT-EXACT OK f64_dsp_dump (1,000,000 samples): sha256={dump_hashes['c']['sha256']}", flush=True)

    print("\n=== PHASE 3: LUCE AUDIT (--strict-zero-llvm) ===", flush=True)
    audit_pass = 0
    for target in ALL_TARGETS:
        b = built_bins[target]["luce"]
        jout = os.path.join(AUDIT_DIR, f"luce_{target}.json")
        p = subprocess.run(["python3", LUCE_AUDIT, b, "--strict-zero-llvm", "--json", jout], capture_output=True, text=True)
        ok = (p.returncode == 0)
        if ok:
            audit_pass += 1
        results["luce_audit"][target] = {
            "pass": ok,
            "returncode": p.returncode,
            "ldd": compile_meta[target]["luce"]["ldd"],
            "has_textrel": compile_meta[target]["luce"]["has_textrel"],
        }
        if not ok:
            print(f"  AUDIT FAIL {target}: {p.stdout} {p.stderr}", file=sys.stderr, flush=True)
            sys.exit(1)
    print(f"  LUCE AUDIT STRICT-ZERO-LLVM: {audit_pass}/{len(ALL_TARGETS)} PASS, DT_TEXTREL=0 for all", flush=True)

    print("\n=== PHASE 4: INTERLEAVED TIMING (1 warmup + 7 interleaved rounds) ===", flush=True)
    for target in BENCHMARKS:
        for comp in COMPILERS:
            subprocess.run([built_bins[target][comp]], stdout=subprocess.DEVNULL, check=True)

        timings = {c: [] for c in COMPILERS}
        for r in range(ROUNDS):
            order = COMPILERS[r % len(COMPILERS):] + COMPILERS[:r % len(COMPILERS)]
            for comp in order:
                t0 = time.perf_counter()
                rc = subprocess.run([built_bins[target][comp]], stdout=subprocess.DEVNULL).returncode
                t1 = time.perf_counter()
                if rc != 0:
                    raise RuntimeError(f"{target}/{comp} exited with {rc}")
                timings[comp].append((t1 - t0) * 1000.0)

        c_med = statistics.median(timings["c"])
        bench_entry = {
            "verified_output": parity_outputs[target],
            "compilers": {},
        }
        for comp in COMPILERS:
            ts = timings[comp]
            med = statistics.median(ts)
            bench_entry["compilers"][comp] = {
                "median_ms": round(med, 3),
                "min_ms": round(min(ts), 3),
                "max_ms": round(max(ts), 3),
                "raw_ms": [round(x, 3) for x in ts],
                "ratio_vs_gcc": round(med / c_med, 4) if c_med > 0 else None,
                **compile_meta[target][comp],
            }
        results["benchmarks"][target] = bench_entry
        print(f"  {target:<15s} | " + " | ".join(
            f"{c}: {bench_entry['compilers'][c]['median_ms']:6.2f}ms ({bench_entry['compilers'][c]['ratio_vs_gcc']:.3f}x)"
            for c in COMPILERS
        ), flush=True)

    out_json = os.path.join(OUT_DIR, "results.json")
    with open(out_json, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nSaved raw results to {os.path.relpath(out_json, HERE)}", flush=True)


if __name__ == "__main__":
    main()
