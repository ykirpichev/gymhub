"""Runs inside a Modal GPU sandbox (grader image): grades every exercise of one GPU gym with the
CUDA or Triton solution printed in its EDITORIAL.md, and times each step. Prints one JSON object.

    python inner.py /gyms/gpu cuda       python inner.py /gyms/triton triton
"""
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from wrappers import WRAPPERS  # noqa: E402

root, lang = Path(sys.argv[1]), sys.argv[2]
only = sys.argv[3].split(",") if len(sys.argv) > 3 and sys.argv[3] else None
fence = "cuda" if lang == "cuda" else "python"
ext = "cu" if lang == "cuda" else "py"
work = Path("/tmp/measure")
work.mkdir(parents=True, exist_ok=True)
env = {**os.environ, "GPU_GYM_ROOT": str(root), "GPU_GYM_CACHE": "/tmp/cache/gpu",
       "GPU_GYM_PROGRESS_FILE": "/tmp/progress.json", "NO_COLOR": "1", "TERM": "dumb", "GYM_SANDBOX": "1"}
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def run(*args, timeout=240):
    t = time.perf_counter()
    try:
        p = subprocess.run(["python", "-m", "gpu_gym", *args], env=env, capture_output=True, text=True, timeout=timeout)
        rc, text = p.returncode, ANSI.sub("", p.stdout + p.stderr)
    except subprocess.TimeoutExpired as e:
        rc, text = "timeout", ANSI.sub("", (e.stdout or b"").decode(errors="replace") if isinstance(e.stdout, bytes) else (e.stdout or ""))
    return rc, round(time.perf_counter() - t, 2), text


def editorial_code(d: Path):
    f = d / "EDITORIAL.md"
    if not f.exists():
        return None
    m = re.search(r"^```" + fence + r"\n(.*?)^```", f.read_text(), re.S | re.M)
    if not m:
        return None
    code = m.group(1)
    if lang == "cuda":
        code = "#include <cuda_runtime.h>\n#include <cuda_fp16.h>\n#include <stdint.h>\n#include <math.h>\n" + code
        if "extern \"C\"" not in code and d.name in WRAPPERS:  # the editorial prints only the kernel
            sig = re.search(r'extern "C" void solve\((.*?)\)\s*\{', (d / "starter" / "solution.cu").read_text(), re.S)
            code += f'\nextern "C" void solve({sig.group(1)}) {{ {WRAPPERS[d.name]} }}\n'
    return code


def num(pattern, text):
    m = re.search(pattern, text)
    return float(m.group(1)) if m else None


out = {"gym": root.name, "lang": lang, "exercises": []}
smi = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,compute_cap,memory.total", "--format=csv,noheader"],
                     capture_output=True, text=True)
out["gpu"] = smi.stdout.strip()
t = time.perf_counter()
p = subprocess.run(["python", "-c", "import torch;print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"],
                   capture_output=True, text=True)
out["torch"] = (p.stdout + p.stderr).strip()[-300:]
out["torch_import_s"] = round(time.perf_counter() - t, 2)
nv = subprocess.run(["sh", "-c", "nvcc --version | tail -1"], capture_output=True, text=True)
out["nvcc"] = nv.stdout.strip()

starter_name = "solution.cu" if lang == "cuda" else "triton_solution.py"
for d in sorted(p for p in (root / "problems").iterdir() if p.is_dir() and not p.name.startswith("_")):
    if only and d.name not in only:
        continue
    row = {"slug": d.name}
    out["exercises"].append(row)
    code = editorial_code(d)
    if code is None:
        row["status"] = "no editorial solution"
        continue
    src = work / f"{d.name}.{ext}"
    src.write_text(code)
    shutil.rmtree("/tmp/cache/gpu/cuda", ignore_errors=True)
    shutil.rmtree("/tmp/.triton", ignore_errors=True)
    rc, row["test_cold_s"], text = run("test", d.name, "--lang", lang, "--file", str(src))
    row["pass"] = rc == 0
    if os.environ.get("QUICK"):  # one submission as the board sends it: compile + test, nothing else
        row["status"] = "ok" if rc == 0 else "fails"
        if rc != 0:
            row["log"] = text[-1500:]
        continue
    if rc != 0:
        row["status"] = "timeout" if rc == "timeout" else "fails"
        row["log"] = text[-1500:]
    else:
        rc2, row["test_warm_s"], _ = run("test", d.name, "--lang", lang, "--file", str(src))
        row["compile_s"] = round(max(0.0, row["test_cold_s"] - row["test_warm_s"]), 2)
        rc3, row["bench_s"], btext = run("bench", d.name, "--lang", lang, "--file", str(src), "--runs", "10")
        if rc3 == 0:
            row["ms"] = num(r"time\s+([0-9.]+) ms", btext)
            row["baseline_ms"] = num(r"torch\s+([0-9.]+) ms", btext)
            row["peak_share_pct"] = num(r"= ([0-9.]+)% of this GPU", btext)
            row["gbps"] = num(r"memory\s+([0-9.]+) GB/s", btext)
            row["tflops"] = num(r"compute ([0-9.]+) TFLOP/s", btext)
            if row["ms"] and row["baseline_ms"]:
                row["ratio"] = round(row["baseline_ms"] / row["ms"], 3)
            gate = re.search(r"speed\s+(target met|too slow)", btext)
            if gate:
                row["speed_gate"] = gate.group(1)
            row["status"] = "ok"
        else:
            row["status"] = "bench fails"
            row["log"] = btext[-1500:]
    starter = d / "starter" / starter_name
    if starter.exists():
        rc4, row["starter_s"], _ = run("test", d.name, "--lang", lang, "--file", str(starter))
        row["starter_rejected"] = rc4 != 0
    print(json.dumps(row), file=sys.stderr, flush=True)

if os.environ.get("QUICK"):
    print(json.dumps(out))
    sys.exit(0)
# Fail fast: a submission that does not compile.
bad = work / f"broken.{ext}"
bad.write_text('extern "C" void solve( { this does not compile\n' if lang == "cuda" else "def solve(:\n")
first = next((r["slug"] for r in out["exercises"] if r.get("pass")), "vector_add")
rc, out["compile_error_s"], _ = run("test", first, "--lang", lang, "--file", str(bad))
out["compile_error_rejected"] = rc != 0
print(json.dumps(out))
