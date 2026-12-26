#!/usr/bin/env python3
"""Build the standalone zero-LLVM static runtime archive (libluce_rt.a)."""
import argparse, glob, os, re, shutil, subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", ".."))

parser = argparse.ArgumentParser(description='Pack libluce_rt.a from GCC-compiled core + Luce std.rt objects')
parser.add_argument('--cache', default=os.path.join(REPO_ROOT, '.luce', 'rt_static_db', 'k2-objects', 'luce-native-x64-cache'))
parser.add_argument('--work-dir', default=os.path.join(REPO_ROOT, '.luce', 'rt_static_pack'))
parser.add_argument('--out', default=os.path.join(REPO_ROOT, 'bin', 'libluce_rt.a'))
parser.add_argument('--core-c', default=os.path.join(SCRIPT_DIR, 'luce_rt_core.c'))
args = parser.parse_args()

shutil.rmtree(args.work_dir, ignore_errors=True)
os.makedirs(args.work_dir, exist_ok=True)
os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)

# 1. Compile luce_rt_core.c with GNU GCC (zero LLVM)
core_o = os.path.join(args.work_dir, "luce_rt_core.o")
subprocess.run([
    "gcc", "-O3", "-Wall", "-Wextra", "-fPIC",
    "-ftls-model=initial-exec", "-ffunction-sections", "-fdata-sections",
    "-c", args.core_c, "-o", core_o
], check=True)

# 2. Process Luce-compiled std.rt .o files
objs = [core_o]
redefs_total = []
for src_o in sorted(glob.glob(os.path.join(args.cache, "*.o"))):
    base = os.path.basename(src_o)
    if base == "glue_latest.o" or base.startswith("entry_"):
        continue
    dst_o = os.path.join(args.work_dir, base)
    nm = subprocess.check_output(["nm", "--defined-only", "-g", src_o], text=True)
    redefs = []
    for line in nm.splitlines():
        parts = line.split()
        if len(parts) < 3:
            continue
        sym = parts[2]
        m = re.search(r"luce_rt_export_([a-z0-9_]+)\$[0-9a-f]+$", sym) or re.search(r"luce_rt_export_([a-z0-9_]+)$", sym)
        if m:
            redefs.append((sym, "blood_dev_" + m.group(1)))
        else:
            m2 = re.search(r"(luce_rt_raw_[a-z0-9_]+)\$[0-9a-f]+$", sym)
            if m2:
                redefs.append((sym, m2.group(1)))
    cmd = ["objcopy", "--weaken"]
    for old, new in redefs:
        cmd += ["--redefine-sym", f"{old}={new}"]
    cmd += [src_o, dst_o]
    subprocess.run(cmd, check=True)
    redefs_total.extend(redefs)
    objs.append(dst_o)

# 3. Create deterministic static archive libluce_rt.a
if os.path.exists(args.out):
    os.remove(args.out)
subprocess.run(["ar", "rcsD", args.out] + objs, check=True)
print(f"Built {args.out}: {os.path.getsize(args.out)} bytes ({len(redefs_total)} bridges)")
