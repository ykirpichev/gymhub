import sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from gymkit import rattle
from gymkit.cpp import CompileError
def go(f):
    t=time.time()
    with tempfile.TemporaryDirectory() as d:
        try:
            b=rattle._verify(f.read_text(), Path(d)); r="OK "+rattle._invoke([str(b)],Path(d),30)
        except CompileError as e: r="FAIL "+str(e)[-5000:]
    return f.name, time.time()-t, r
fs=sorted(Path(__file__).parent.glob("*.rt"))
with ThreadPoolExecutor(3) as ex: rs=list(ex.map(go,fs))
for n,s,r in rs: print(f"######## {n} {s:.0f}s {r}")
