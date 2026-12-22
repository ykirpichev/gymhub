"""Scratch: run each exp/*.rt with the pinned toolchain; print output or errors."""
import sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from gymkit import rattle
from gymkit.cpp import CompileError
rattle.print = lambda *a, **k: None
part, parts = map(int, sys.argv[1].split("/"))
files = sorted(Path("exp").glob("*.rt"))[part-1::parts]
def one(f):
    t=time.monotonic(); src=f.read_text()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            b=rattle._verify(src, Path(tmp)); out="OK\n"+rattle._invoke([str(b)], Path(tmp), 30)
    except CompileError as e: out="FAIL\n"+str(e)[-5000:]
    return f"=====EXP {f.stem} {time.monotonic()-t:.0f}s {out}\n=====END"
with ThreadPoolExecutor(4) as p:
    for r in p.map(one, files): print(r, flush=True)
