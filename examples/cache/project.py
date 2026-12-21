"""Cumulative checks for the ten chapters. Run from the unpacked directory."""
import argparse
import csv
import importlib
from pathlib import Path
import subprocess
import sys

import lab
import rv32


def require(test, message):
    if not test:
        raise SystemExit(message)


def exercise(m, n):
    if n == 1:
        ram = m.Ram([3,-2,7])
        require(ram.read(4)==4294967294, "Read -2 as an unsigned 32-bit word")
        ram.write(1020,0x101234567)
        require(ram.bytes[1020:]==bytes.fromhex("67 45 23 01"), "Check byte order or width at 1020")
        ram.write(12, sum(ram.read(i) for i in (0,4,8)))
        require(ram.read(12)==8 and ram.read(8)==7, "The store must wrap and preserve neighbors")
        ram.write(8,0)
        require(ram.read(8)==0 and ram.read(12)==8, "Zero is a value. Overwrite the old word at byte 8.")
    if n == 2:
        for sets in (1,2,4,8):
            for a in range(0,1024,4):
                t,s,w = m.split(a,sets)
                require((t,s,w)==(a//(16*sets),a//16%sets,a//4%4), f"split {a} in {sets} sets")
                require(m.join(t,s,sets,w)==a, f"inverse at {a}")
    if n == 3:
        c = m.Cache(m.Ram(range(256)))
        for a in (12,0,16,64,12,1020,1008):
            require(c.access(a)==a//4, f"wrong data at {a}")
        require((c.hits,c.misses)==(2,5), "expect two hits, five misses")
        require(c.bus==[(0,b+j,(b+j)//4) for b in (0,16,64,0,1008) for j in range(0,16,4)],
                "capture all four refill beats starting at the aligned base")
    if n == 4:
        for policy, hits in (("LRU",1),("FIFO",2)):
            c = m.Cache(m.Ram(range(256)),4,2,policy)
            for b in (0,4,0,2,4):
                require(c.access(b*16)==b*4, "incorrect way selected")
            require(c.hits==hits and len(set(c.order[0]))==2, f"check {policy} hit promotion")
        # Fill four ways, touch the oldest, then introduce one more block.
        for policy, victim in (("LRU",1), ("FIFO",0)):
            c = m.Cache(m.Ram(range(256)),4,4,policy)
            for way in range(4):
                require(c.victim(0)==way, f"Use empty way {way} first in set zero")
                c.access(16*way)
            c.access(0)
            require(c.victim(0)==victim, f"{policy} chose the wrong four-way victim after a hit on block zero")
            c.access(64)
            require(c.find(0,victim) is None, f"{policy} must evict block {victim}")
            require(sorted(c.order[0])==list(range(4)), "Keep one entry per resident way")
    if n == 5:
        for ways in (1,2,4):
            c = m.Cache(m.Ram(range(256)),4,ways)
            c.access(84,99)
            require(c.ram.read(84)==21 and c.access(80)==20, "allocate a private copy")
            for a in (16,144,208,272):
                c.access(a)
            require(c.ram.read(84)==99 and c.access(84)==99, "lost dirty word")
            require([a for w,a,v in c.bus if w]==[80,84,88,92], "use the old tag and correct set")
        c = m.Cache(m.Ram([3,-2,7,8]))
        c.access(12,0)
        require(c.access(12)==0 and c.ram.read(12)==8, "A store of zero must update only the cached word")
        require(c.access(8)==7 and c.rows[0][0]["dirty"], "A read of a neighbor must preserve dirty state")
        old = c.rows[0][0]
        c.drain(0,old)
        require(c.ram.read(12)==0 and not old["dirty"], "Finish the drain and clear dirty after the last beat")
        transfers = len(c.bus)
        c.drain(0,old)
        require(len(c.bus)==transfers, "A second drain of a clean line must not write again")
    if n == 6:
        for _,name,program,data in lab.programs():
            if name not in ("sum","conflict","reverse","stream"):
                continue
            for gap in (0,1,3):
                cross_check(m,name,program,data,gap)
    if n == 9:
        ops = m.adversary()
        require(4<=len(ops)<=12 and any(a>=64 and a%64>=16 and v is not None for a,v in ops),
                "Use 4–12 accesses and store to a nonzero tag and index")
        def observe(broken):
            ram = m.Ram()
            c = m.Cache(ram)
            reads = []
            for a,v in ops:
                value = c.access(a,v)
                if v is None:
                    reads.append(value)
                    if broken:
                        c.rows[a//16%4][0]["dirty"] = False
            return reads
        correct, mutant = observe(False), observe(True)
        require(correct!=mutant, "Your test needs a later read that exposes the lost update")
        print("  reads",correct,"mutant",mutant)
    if n == 10:
        # Different names win for each rule. Check insertion order independently.
        for results, winner, rule in (
            ({"A":(90,1200,0),"B":(100,1000,32)}, "B", "compare cycles × period"),
            ({"A":(3,100,0),"C":(2,120,48)}, "C", "a shorter period alone does not win"),
            ({"A":(2,5,32),"Z":(1,10,16)}, "Z", "break equal-time ties by traffic"),
            ({"Y":(1,10,2),"Z":(2,5,1),"B":(1,10,1)}, "B", "break remaining ties by name"),
        ):
            for options in (results, dict(reversed(list(results.items())))):
                require(m.choose(options)==winner, f"Expected {winner} for {options}. {rule}.")
        sweep(m)


def cross_check(m,name,program,data,gap):
    cache = m.Cache(m.Ram(data))
    accesses, log = [], []
    rv32.interpret(program,data,events=accesses)
    for w,a,v in accesses:
        result,edges = cache.timed(a,v if w else None,gap)
        require(result==v, f"{name} wrong result at {a}")
        beats = [e for e in edges if isinstance(e,tuple)]
        expected = ["LOOKUP"]
        for beat in beats:
            expected.extend(["WAIT"]*gap+[beat])
        if beats:
            expected.append("REPLAY")
        require(edges==expected, f"{name} incorrect cycle sequence at {a}")
        for e in edges[:-1]:
            if isinstance(e,tuple):
                log.append(("BUS",*e))
            log.append(("WAIT",))
        log.append(("CPU",w,a,result))
    require(log==lab.predict(program,data,gap)["port"], f"{name} gap {gap} disagrees with independent oracle")
    return log


def sweep(m):
    rows = []
    for name,blocks in (("collision",[0,4]*8),("scan",list(range(16))),("tile",[0,4,0,2,4]*4)):
        scores = {}
        for label,ways,policy,ps in (("direct",1,"LRU",1000),("two-LRU",2,"LRU",1120),
                                    ("two-FIFO",2,"FIFO",1100),("four-LRU",4,"LRU",1400)):
            c = m.Cache(m.Ram(),4,ways,policy)
            cycles = sum(len(c.timed(b*16)[1]) for b in blocks)
            scores[label] = cycles,ps,len(c.bus)*4
            rows.append([name,label,cycles,ps,cycles*ps,len(c.bus)*4,c.hits])
        # Check the actual workload, too. The reference uses independent miss counts.
        expected_misses = {"collision":[16,2,2,2], "scan":[16,16,16,16], "tile":[17,13,12,3]}
        for label,misses in zip(scores,expected_misses[name]):
            cycles,ps,traffic = scores[label]
            require((cycles,traffic)==(len(blocks)+5*misses,16*misses),
                    f"{name} / {label}: expected {misses} clean misses. Check placement and replacement.")
        expected = sorted((t*ps,traffic,label) for label,(t,ps,traffic) in scores.items())[0][2]
        actual = m.choose(scores)
        require(actual==expected, f"{name}: expected {expected}, got {actual}. Check elapsed time and ties.")
        print(name, scores, "winner",actual)
    path = Path("measurements.csv")
    with path.open("w",newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["trace","design","cycles","period_ps","elapsed_ps","bus_bytes","hits"])
        writer.writerows(rows)
    print("Wrote",path)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("chapter",type=int,choices=range(1,11))
    p.add_argument("--reference",action="store_true")
    args = p.parse_args()
    m = importlib.import_module("solution.model" if args.reference else "model")
    for n in range(1,args.chapter+1):
        try:
            exercise(m,n)
        except NotImplementedError as e:
            raise SystemExit(f"Complete {e} in model.py")
        if n == 7:
            # M7 uses the adapted CPU. M8 switches to the learner's own freeze logic.
            flags = ["--reference"] if args.reference else []
            if args.chapter>=8 and not args.reference:
                flags.append("--own-cpu")
            flags += ["--stage", "3" if args.chapter==7 else "5"]
            if args.chapter>=8:
                flags += ["--compare-model"]
            result = subprocess.run([sys.executable,"lab.py",*flags])
            if result.returncode:
                raise SystemExit("Hardware check failed. Inspect the first difference above and rerun this checkpoint.")
        if n==8:
            print("  verified held CPU and model against all programs")
        print("PASS milestone",n, flush=True)


if __name__=="__main__":
    main()
