#!/usr/bin/env python3
"""
Luce Unified Audit Tool (luce_prune + ELF64 Binary Audit) — MIT License
Combines:
  1. Source-level `luce_prune` analysis (dead branches, dead loops, unreachable code,
     unused priv fn / priv const, legacy/non-Linux backend footprint).
  2. Binary-level ELF64 analysis (dynamic NEEDED deps, section weights, debug/symtab
     bloat, exact libLLVM vs Luce symbol footprint).
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple


# ---------- 1. SOURCE-LEVEL LUCE_PRUNE ANALYZER ----------

RE_PRIV_FN = re.compile(r'^\s*priv\s+fn\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?:<|\()', re.M)
RE_PRIV_CONST = re.compile(r'^\s*priv\s+const\s+([A-Za-z_][A-Za-z0-9_]*)\s*:', re.M)
RE_DEAD_BRANCH = re.compile(
    r'\bif\s+(?:false|true|0\s*==\s*1|1\s*==\s*0|1\s*==\s*1|0\s*!=\s*0)\b'
)
RE_DEAD_LOOP = re.compile(
    r'\b(?:while\s+false\b|for\s+[A-Za-z0-9_]+\s+in\s+(\d+)\s*\.\.\s*\1\b|while\s+[^{]+\{\s*\})'
)
RE_UNUSED_LOOP_ASSIGN = re.compile(
    r'let\s+([A-Za-z_][A-Za-z0-9_]*)\s*(?::\s*[A-Za-z0-9_<>]+)?\s*=\s*0[A-Za-z0-9_]*\s*\n'
    r'(?:\s*//[^\n]*\n)*'
    r'\s*(?:for|while)\s+[^{]+\{[^}]*?\b\1\s*=',
    re.S,
)
RE_UNREACHABLE = re.compile(
    r'\n([ \t]+)(?:return|break|continue)\b[^\n;{}]*\n\1(?!(?:\}|//|///|else\b))([A-Za-z_][A-Za-z0-9_]*)'
)


def strip_line_comments(src: str) -> str:
    return re.sub(r'//[^\n]*', '', src)


def try_ast_luce_prune(src_path: pathlib.Path) -> Optional[Dict[str, Any]]:
    """Run exact fixpoint AST luce_prune from tools/luce/luce.py on single Luce source files."""
    if not src_path.is_file():
        return None
    try:
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import luce as luce_mod  # type: ignore
        text = src_path.read_text(encoding="utf-8")
        prog = luce_mod.Parser(luce_mod.tokenize(text)).parse_program()
        stats = luce_mod.PruneStats()
        opt_fns = {}
        for name, fn in prog.funcs.items():
            opt_fns[name] = luce_mod.optimize_fn_fixpoint(fn, stats)
        # Whole-program tree-shaking from main
        live = set()
        stack = ["main"] if "main" in opt_fns else []
        def collect_calls(stmts):
            out = set()
            for st in stmts:
                k = st[0]
                def walk_e(e):
                    if not isinstance(e, tuple): return
                    if e[0] == "call":
                        out.add(e[1])
                        for a in e[2]: walk_e(a)
                    else:
                        for x in e[1:]:
                            if isinstance(x, tuple): walk_e(x)
                            elif isinstance(x, list):
                                for it in x:
                                    if isinstance(it, tuple): walk_e(it)
                if k in ("let", "assign_field"): walk_e(st[3])
                elif k in ("assign",): walk_e(st[2])
                elif k in ("return", "expr"): walk_e(st[1])
                elif k == "if":
                    walk_e(st[1]); out |= collect_calls(st[2]); out |= collect_calls(st[3])
                elif k == "for":
                    walk_e(st[2]); walk_e(st[3]); out |= collect_calls(st[4])
                elif k == "while":
                    walk_e(st[1]); out |= collect_calls(st[2])
            return out
        while stack:
            cur = stack.pop()
            if cur in live or cur not in opt_fns:
                continue
            live.add(cur)
            for callee in collect_calls(opt_fns[cur].body):
                if callee in opt_fns and callee not in live:
                    stack.append(callee)
        dead_fns = sorted(set(opt_fns.keys()) - live) if "main" in opt_fns else []
        return {
            "engine": "exact_ast_fixpoint",
            "const_folded": stats.const_folded,
            "dead_branches": stats.dead_branches,
            "dead_loops": stats.dead_loops,
            "licm_hoisted": stats.licm_hoisted,
            "dead_vars_and_stmts": stats.dead_vars_and_stmts,
            "dead_functions_count": len(dead_fns),
            "dead_functions": dead_fns,
        }
    except Exception:
        return None


def analyze_sources(src_target: pathlib.Path, include_tests: bool = False) -> Dict[str, Any]:
    files: List[pathlib.Path] = []
    if src_target.is_file():
        files = [src_target]
    else:
        for p in sorted(list(src_target.rglob("*.luce")) + list(src_target.rglob("*.blood"))):
            if ".git" in p.parts:
                continue
            is_test = p.name.endswith(("_tests.luce", "_test.luce", "_tests.blood", "_test.blood")) or "tests" in p.parts
            if is_test and not include_tests:
                continue
            files.append(p)

    exact_ast = try_ast_luce_prune(src_target) if src_target.is_file() else None

    total_lines = 0
    total_bytes = 0
    dead_branches: List[str] = []
    dead_loops: List[str] = []
    unreachable_hits: List[str] = []
    priv_fns: List[Tuple[str, str]] = []     # (name, relpath)
    priv_consts: List[Tuple[str, str]] = []  # (name, relpath)
    all_word_counts: Dict[str, int] = {}

    # Subsystem breakdown (especially for compiler/)
    subsystems: Dict[str, Dict[str, int]] = {}
    legacy_buckets: Dict[str, Dict[str, int]] = {
        "llvm_backend": {"files": 0, "lines": 0, "bytes": 0},
        "wasm_target": {"files": 0, "lines": 0, "bytes": 0},
        "windows_target": {"files": 0, "lines": 0, "bytes": 0},
        "macos_macho_target": {"files": 0, "lines": 0, "bytes": 0},
        "arm64_backend": {"files": 0, "lines": 0, "bytes": 0},
        "x64_native_backend": {"files": 0, "lines": 0, "bytes": 0},
        "luce_innovations": {"files": 0, "lines": 0, "bytes": 0},
    }

    for p in files:
        raw = p.read_text(encoding="utf-8", errors="replace")
        rel = str(p.relative_to(src_target)) if src_target.is_dir() else p.name
        nlines = raw.count("\n") + 1
        nbytes = len(raw.encode("utf-8"))
        total_lines += nlines
        total_bytes += nbytes

        top = rel.split("/")[0] if "/" in rel else "."
        sub = subsystems.setdefault(top, {"files": 0, "lines": 0, "bytes": 0})
        sub["files"] += 1; sub["lines"] += nlines; sub["bytes"] += nbytes

        low = rel.lower()
        if "luce_" in low or "soriq" in low or "lattice" in low or "graft" in low:
            b = legacy_buckets["luce_innovations"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes
        if "llvm" in low:
            b = legacy_buckets["llvm_backend"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes
        if "wasm" in low:
            b = legacy_buckets["wasm_target"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes
        if "win" in low or "coff" in low or "pe_" in low or "pdb" in low:
            b = legacy_buckets["windows_target"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes
        if "macho" in low or "darwin" in low or "macos" in low:
            b = legacy_buckets["macos_macho_target"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes
        if "arm64" in low or "a64" in low:
            b = legacy_buckets["arm64_backend"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes
        if "x64" in low or "elf" in low:
            b = legacy_buckets["x64_native_backend"]
            b["files"] += 1; b["lines"] += nlines; b["bytes"] += nbytes

        clean = strip_line_comments(raw)
        # Count identifier occurrences across the whole tree (for unused priv fn/const)
        for w in re.findall(r'\b[A-Za-z_][A-Za-z0-9_]*\b', clean):
            all_word_counts[w] = all_word_counts.get(w, 0) + 1

        for m in RE_PRIV_FN.finditer(clean):
            priv_fns.append((m.group(1), rel))
        for m in RE_PRIV_CONST.finditer(clean):
            priv_consts.append((m.group(1), rel))
        for m in RE_DEAD_BRANCH.finditer(clean):
            ln = clean[:m.start()].count("\n") + 1
            dead_branches.append(f"{rel}:{ln}: {m.group(0).strip()}")
        for m in RE_DEAD_LOOP.finditer(clean):
            ln = clean[:m.start()].count("\n") + 1
            dead_loops.append(f"{rel}:{ln}: {m.group(0).strip()}")
        for m in RE_UNREACHABLE.finditer(clean):
            ln = clean[:m.start()].count("\n") + 1
            unreachable_hits.append(f"{rel}:{ln}: after return/break -> {m.group(2)}")

    # Unused priv fn / priv const = identifier occurs ONLY ONCE (its own declaration!)
    unused_priv_fns = [f"{rel}: {name}" for (name, rel) in priv_fns if all_word_counts.get(name, 0) <= 1]
    unused_priv_consts = [f"{rel}: {name}" for (name, rel) in priv_consts if all_word_counts.get(name, 0) <= 1]

    top_subsystems = sorted(subsystems.items(), key=lambda kv: kv[1]["bytes"], reverse=True)[:12]

    return {
        "target": str(src_target),
        "files_scanned": len(files),
        "total_lines": total_lines,
        "total_bytes": total_bytes,
        "exact_ast_prune": exact_ast,
        "static_prune": {
            "dead_branches_count": len(dead_branches),
            "dead_branches_sample": dead_branches[:15],
            "dead_loops_count": len(dead_loops),
            "dead_loops_sample": dead_loops[:15],
            "unreachable_stmts_count": len(unreachable_hits),
            "unreachable_stmts_sample": unreachable_hits[:15],
            "total_priv_fns": len(priv_fns),
            "unused_priv_fns_count": len(unused_priv_fns),
            "unused_priv_fns_sample": unused_priv_fns[:20],
            "total_priv_consts": len(priv_consts),
            "unused_priv_consts_count": len(unused_priv_consts),
            "unused_priv_consts_sample": unused_priv_consts[:20],
        },
        "legacy_and_target_buckets": legacy_buckets,
        "top_subsystems_by_size": [{"name": k, **v} for k, v in top_subsystems],
    }


# ---------- 2. ELF64 BINARY ANALYZER ----------

def run_cmd(cmd: List[str]) -> str:
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=30)
        return p.stdout
    except Exception as e:
        return f"ERROR: {e}"


def analyze_binary(bin_path: pathlib.Path) -> Dict[str, Any]:
    size_bytes = bin_path.stat().st_size

    # Dynamic dependencies
    dyn_out = run_cmd(["readelf", "-d", str(bin_path)])
    needed = re.findall(r'\(NEEDED\)\s+Shared library:\s+\[([^\]]+)\]', dyn_out)
    ldd_out = run_cmd(["ldd", str(bin_path)]).strip()
    is_static = (len(needed) == 0)

    # Section sizes via readelf -SW
    sec_out = run_cmd(["readelf", "-SW", str(bin_path)])
    sec_buckets = {
        "code_text": 0,
        "rodata": 0,
        "eh_unwind": 0,
        "data_rw": 0,
        "debug": 0,
        "symtab_strtab": 0,
        "other": 0,
    }
    sections_list = []
    for line in sec_out.splitlines():
        m = re.match(r'^\s*\[\s*\d+\]\s+(\S+)\s+(\S+)\s+[0-9a-fA-F]+\s+[0-9a-fA-F]+\s+([0-9a-fA-F]+)', line)
        if not m:
            continue
        name, stype, hex_sz = m.group(1), m.group(2), m.group(3)
        if stype == "NOBITS":
            continue  # .bss takes 0 bytes on disk
        sz = int(hex_sz, 16)
        if sz == 0:
            continue
        sections_list.append((name, sz))
        if name.startswith(".text") or name in (".init", ".fini", ".plt"):
            sec_buckets["code_text"] += sz
        elif name.startswith(".rodata"):
            sec_buckets["rodata"] += sz
        elif name.startswith(".eh_frame") or name.startswith(".gcc_except"):
            sec_buckets["eh_unwind"] += sz
        elif name.startswith(".data") or name.startswith(".got") or name.startswith(".init_array"):
            sec_buckets["data_rw"] += sz
        elif name.startswith(".debug"):
            sec_buckets["debug"] += sz
        elif name in (".symtab", ".strtab", ".shstrtab", ".dynsym", ".dynstr"):
            sec_buckets["symtab_strtab"] += sz
        else:
            sec_buckets["other"] += sz

    # Symbol footprint breakdown (libLLVM vs Luce vs C/C++ stdlib)
    nm_out = run_cmd(["nm", "-S", "--size-sort", str(bin_path)])
    sym_buckets = {
        "llvm_libllvm": {"count": 0, "bytes": 0},
        "luce_code": {"count": 0, "bytes": 0},
        "cpp_stdlib_runtime": {"count": 0, "bytes": 0},
        "other_symbols": {"count": 0, "bytes": 0},
    }
    total_syms = 0
    for line in nm_out.splitlines():
        parts = line.split()
        if len(parts) < 4:
            continue
        try:
            sz = int(parts[1], 16)
        except ValueError:
            continue
        stype = parts[2]
        sname = parts[3]
        if stype in ("B", "b", "U"):
            continue
        total_syms += 1
        sl = sname.lower()
        if "llvm" in sl or sname.startswith("_ZN4llvm") or sname.startswith("_ZNK4llvm") or sname.startswith("LLVM"):
            sym_buckets["llvm_libllvm"]["count"] += 1
            sym_buckets["llvm_libllvm"]["bytes"] += sz
        elif "blood" in sl or "luce" in sl or sname.startswith("std.") or "__blood" in sl:
            sym_buckets["luce_code"]["count"] += 1
            sym_buckets["luce_code"]["bytes"] += sz
        elif sname.startswith("_ZNSt") or sname.startswith("_ZNKSt") or sname.startswith("__cxa") or sname.startswith("__gxx") or sname.startswith("_Unwind"):
            sym_buckets["cpp_stdlib_runtime"]["count"] += 1
            sym_buckets["cpp_stdlib_runtime"]["bytes"] += sz
        else:
            sym_buckets["other_symbols"]["count"] += 1
            sym_buckets["other_symbols"]["bytes"] += sz

    # Check for any libLLVM dlopen loader strings in binary (.rodata / strings)
    strings_out = run_cmd(["strings", str(bin_path)])
    llvm_loaders = [
        ln.strip() for ln in strings_out.splitlines()
        if (
            (ln.strip().startswith("libLLVM") and ".so" in ln and " " not in ln.strip())
            or "/libLLVM" in ln
            or ln.strip() == "LLVM-C.dll"
        )
    ]
    llvm_needed = [lib for lib in needed if "llvm" in lib.lower()]
    zero_llvm_ok = (
        len(llvm_needed) == 0
        and len(llvm_loaders) == 0
        and sym_buckets["llvm_libllvm"]["count"] == 0
    )

    strippable_bytes = sec_buckets["debug"] + sec_buckets["symtab_strtab"]

    # Native x86-64 optimizer metrics: exact .text, .rodata, .got, .data sizes
    size_out = run_cmd(["size", "-A", str(bin_path)])
    exact_secs = {}
    for ln in size_out.splitlines():
        parts = ln.split()
        if len(parts) >= 2 and parts[0].startswith("."):
            try:
                exact_secs[parts[0]] = int(parts[1])
            except ValueError:
                pass
    got_bytes = exact_secs.get(".got", 0) + exact_secs.get(".got.plt", 0)
    data_bytes = exact_secs.get(".data", 0)
    text_exact = exact_secs.get(".text", sec_buckets.get("code_text", 0))
    rodata_exact = exact_secs.get(".rodata", sec_buckets["rodata"])
    native_x64_opt = {
        "text_bytes": text_exact,
        "rodata_bytes": rodata_exact,
        "got_bytes": got_bytes,
        "data_bytes": data_bytes,
        "got_lean_ok": got_bytes <= 16384,
    }

    return {
        "binary": str(bin_path),
        "size_bytes": size_bytes,
        "size_mib": round(size_bytes / (1024 * 1024), 2),
        "autonomous_zero_so": is_static,
        "zero_llvm_verified": zero_llvm_ok,
        "llvm_needed": llvm_needed,
        "llvm_dlopen_loaders_count": len(llvm_loaders),
        "llvm_dlopen_loaders_sample": llvm_loaders[:5],
        "dynamic_needed_count": len(needed),
        "dynamic_needed": needed,
        "ldd_summary": ldd_out.splitlines()[0] if ldd_out else "",
        "sections_bytes": sec_buckets,
        "native_x64_opt": native_x64_opt,
        "strippable_debug_symtab_bytes": strippable_bytes,
        "strippable_debug_symtab_mib": round(strippable_bytes / (1024 * 1024), 2),
        "symbols_analyzed": total_syms,
        "symbol_footprint": sym_buckets,
    }


def fmt_mb(b: int) -> str:
    if b >= 1024 * 1024:
        return f"{b / (1024 * 1024):.2f} MiB"
    if b >= 1024:
        return f"{b / 1024:.1f} KiB"
    return f"{b} B"


def print_report(report: Dict[str, Any]) -> None:
    print("============================================================")
    print("  LUCE AUDIT (ELF64 Binary + luce_prune Source Analysis)")
    print("============================================================")
    if "binary" in report:
        b = report["binary"]
        verdict = "STATIC (0 shared libraries)" if b["autonomous_zero_so"] else f"DYNAMIC ({b['dynamic_needed_count']} shared libraries: {', '.join(b['dynamic_needed'])})"
        print(f"[BINARY] {b['binary']}")
        print(f"  Size            : {b['size_bytes']:,} B ({fmt_mb(b['size_bytes'])})")
        print(f"  Dependencies    : {verdict}")
        z_verdict = "VERIFIED (0 libLLVM NEEDED, 0 LLVM symbols, 0 dlopen loaders)" if b["zero_llvm_verified"] else (
            f"FAILED (needed={len(b['llvm_needed'])}, syms={b['symbol_footprint']['llvm_libllvm']['count']}, dlopen={b['llvm_dlopen_loaders_count']})"
        )
        print(f"  Zero-LLVM       : {z_verdict}")
        if "native_x64_opt" in b:
            nx = b["native_x64_opt"]
            got_v = "OK (GOT lean)" if nx["got_lean_ok"] else "BLOAT (.got > 16 KiB)"
            print(f"  Native x86-64   : .text={fmt_mb(nx['text_bytes'])}, .rodata={fmt_mb(nx['rodata_bytes'])}, .got={nx['got_bytes']} B, .data={nx['data_bytes']} B [{got_v}]")
        sb = b["sections_bytes"]
        tot = max(1, b["size_bytes"])
        print("  Sections        :")
        for k, v in sb.items():
            if v > 0:
                print(f"    - {k:16s}: {fmt_mb(v):>10s} ({100.0 * v / tot:5.1f}%)")
        print(f"  Debug+Symtab    : {fmt_mb(b['strippable_debug_symtab_bytes'])} reclaimable by strip")
        if b["symbols_analyzed"] > 0:
            print(f"  Symbols ({b['symbols_analyzed']:,}) :")
            labels = {}
            for k, d in b["symbol_footprint"].items():
                print(f"    - {labels.get(k, k):20s}: {d['count']:6,d} syms, {fmt_mb(d['bytes']):>10s}")
    if "source" in report:
        s = report["source"]
        print(f"[SOURCE / luce_prune] {s['target']}")
        print(f"  Files           : {s['files_scanned']:,} (.luce) - {s['total_lines']:,} lines ({fmt_mb(s['total_bytes'])})")
        if s["exact_ast_prune"]:
            a = s["exact_ast_prune"]
            print(f"  AST Fixpoint    : const_folded={a['const_folded']}, dead_branches={a['dead_branches']}, "
                  f"dead_loops={a['dead_loops']}, licm={a['licm_hoisted']}, "
                  f"dead_vars/stmts={a['dead_vars_and_stmts']}, dead_fns={a['dead_functions_count']}")
        sp = s["static_prune"]
        print(f"  Dead branches   : {sp['dead_branches_count']}")
        print(f"  Dead loops      : {sp['dead_loops_count']}")
        print(f"  Unreachable code: {sp['unreachable_stmts_count']}")
        print(f"  Unused priv fn  : {sp['unused_priv_fns_count']} / {sp['total_priv_fns']}")
        print(f"  Unused priv const: {sp['unused_priv_consts_count']} / {sp['total_priv_consts']}")
        if s["files_scanned"] > 1:
            print("  Target / legacy breakdown :")
            for k, d in s["legacy_and_target_buckets"].items():
                if d["files"] > 0:
                    print(f"    - {k:20s}: {d['files']:4d} files, {d['lines']:7,d} lines ({fmt_mb(d['bytes'])})")
    print("============================================================")


def main() -> int:
    ap = argparse.ArgumentParser(prog="luce audit", description="Luce unified binary + luce_prune source audit")
    ap.add_argument("binary", nargs="?", help="Path to ELF64 binary to audit")
    ap.add_argument("--src", help="Path to .luce source file or directory for luce_prune analysis")
    ap.add_argument("--include-tests", action="store_true", help="Include *_tests.luce files in source scan")
    ap.add_argument("--json", dest="json_out", help="Write full JSON report to this path")
    ap.add_argument("--strict-zero-llvm", action="store_true", help="Exit with code 3 if any libLLVM dep, symbol, or dlopen loader is detected")
    args = ap.parse_args()

    if not args.binary and not args.src:
        ap.print_help()
        return 1

    report: Dict[str, Any] = {}
    if args.binary:
        bp = pathlib.Path(args.binary)
        if not bp.is_file():
            print(f"error: binary not found: {bp}", file=sys.stderr)
            return 2
        report["binary"] = analyze_binary(bp)
    if args.src:
        sp = pathlib.Path(args.src)
        if not sp.exists():
            print(f"error: source path not found: {sp}", file=sys.stderr)
            return 2
        report["source"] = analyze_sources(sp, include_tests=args.include_tests)

    print_report(report)
    if args.json_out:
        pathlib.Path(args.json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    if args.strict_zero_llvm and "binary" in report and not report["binary"]["zero_llvm_verified"]:
        print("error: strict zero-LLVM audit failed!", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
