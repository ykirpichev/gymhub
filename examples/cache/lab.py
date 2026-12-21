"""Run in the unpacked kit with Python 3.10+."""
import argparse
import csv
from pathlib import Path
from random import Random
import shutil
import subprocess
import tempfile

import rv32

HERE = Path(__file__).resolve().parent


def programs():
    data = [3,-2,7,0]+[0]*12+[11,12,13,14]
    def loads(addresses):
        return [("lw",1,0,a) for a in addresses]+[rv32.STOP]
    yield 0, "boot", [("addi",1,0,42),rv32.STOP], []
    yield 1, "stream", loads(range(0,64,4)), list(range(16))
    yield 1, "edge", loads([1020,1008,0,48,1020]), list(range(256))
    yield 2, "allocate", [("addi",1,0,99),("sw",1,0,4),("lw",2,0,0),
                          ("lw",3,0,4),("lw",4,0,8),rv32.STOP], data
    conflict = [("addi",1,0,99),("lw",2,0,0),("sw",1,0,4),("lw",3,0,64),
                ("lw",4,0,4),rv32.STOP]
    yield 3, "conflict", conflict, data
    yield 3, "reverse", [("sw",0,0,1020),("lw",1,0,60),("lw",2,0,1020),rv32.STOP], list(range(256))
    yield 4, "redirect", [("lw",0,0,0),("beq",0,0,8),("sw",0,0,8),("lw",3,0,8),rv32.STOP], data
    for _, name, rows, initial in rv32.programs():
        yield 5, name, rows, initial
    for seed in range(4):
        rng = Random(seed)
        rows = [(rng.choice(["lw","sw"]),rng.randrange(8),0,4*rng.randrange(256)) for _ in range(90)]
        yield 5, f"scatter{seed}", rows+[rv32.STOP], [rng.getrandbits(32) for _ in range(256)]


def predict(program, data, gap=0):
    """Model whole lines atomically, independently of RTL state transitions."""
    events = []
    retired, _ = rv32.interpret(program, data, events=events)
    ram = [x & rv32.MASK for x in data]+[0]*(256-len(data))
    resident, dirty, log = {}, set(), []
    for write, a, value in events:
        block, offset = divmod(a//4, 4)
        row = block % 4
        victim = next((b for b in resident if b % 4 == row), None)
        if victim != block:
            log.append(("WAIT",))
            if victim in dirty:
                for j, v in enumerate(resident[victim]):
                    i = 4*victim+j
                    log.extend([("WAIT",)]*gap + [("BUS",1,i*4,v),("WAIT",)])
                    ram[i] = v
                dirty.remove(victim)
            resident.pop(victim, None)
            resident[block] = ram[4*block:4*block+4]
            for j,v in enumerate(resident[block]):
                log.extend([("WAIT",)]*gap + [("BUS",0,16*block+4*j,v),("WAIT",)])
        if write:
            resident[block][offset] = value
            dirty.add(block)
        assert resident[block][offset] == value
        log.append(("CPU",write,a,value))
    lines = sorted((b%4,j,b//4,int(b in dirty),v) for b,line in resident.items() for j,v in enumerate(line))
    return {"port":log, "RET":retired, "LINE":lines, "RAM":[(x,) for x in ram]}


def compare_csv(path, name, samples):
    """Compare port signals at each edge. The two trace experiments omit idle clocks."""
    cpu = name in ("sum", "scheduled")
    reads = writes = retired = hits = misses = cycle = 0
    replay = False
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f, strict=True))
    except (OSError, ValueError, csv.Error) as err:
        raise SystemExit(f"Cannot read simulator CSV: {err}")
    for sample in samples:
        (clock, request, store, addr, value, hold, done, valid, ready,
         bus_addr, write, word, retire) = sample
        if not cpu and not request:
            continue
        if cycle >= len(rows):
            raise SystemExit(f"{name}: CSV ends before cycle {cycle+1}")
        row = rows[cycle]
        cycle += 1
        retired += retire if cpu else 0
        accepted = valid and ready
        reads += accepted and not write
        writes += accepted and write
        op = (f"W{addr}={rv32.signed(value)}" if store else f"R{addr}") if request else ""
        expected = {}
        if valid:
            expected["phase"] = "Drain" if write else "Fill"
        elif request:
            if hold:
                misses += 1
                expected["phase"] = "Miss"
            else:
                hits += not replay
                expected["phase"] = "Replay" if replay else "Hit"
            replay = bool(hold)
        expected.update(cycle=clock if cpu else cycle, request=op, hold=hold, completed=done,
                        ram_address=bus_addr if valid else "", ram_accepted=accepted,
                        transferred_word=rv32.signed(word) if accepted else "",
                        retired=retired, hits=hits, misses=misses, reads=reads, writes=writes)
        for field, actual in expected.items():
            if row.get(field) != str(actual):
                raise SystemExit(f"{name} cycle {cycle} (RTL clock {clock}) {field}: "
                                 f"CSV {row.get(field)!r}, RTL {actual!r}. Check workload, capacity, ways and gap.")
    if len(rows) != cycle:
        raise SystemExit(f"{name}: CSV has {len(rows)} cycles, RTL has {cycle}")
    print(f"CSV matches {cycle} {'CPU' if cpu else 'data-port'} cycles")


def check(exe, folder, name, program, data, gap, trace, edges, compare=None):
    want = predict(program, data, gap)
    log = want["port"]
    waits = log.count(("WAIT",))
    cycles = "model"
    if exe:
        rv32.image(folder/"program.hex", [rv32.encode(row) for row in program],1024,rv32.encode(rv32.NOP))
        rv32.image(folder/"data.hex",data,256,0)
        command = [exe, f"+gap={gap}"]
        samples = []
        if compare:
            command.append("+csv")
        run = subprocess.run(command,cwd=folder,capture_output=True,text=True,timeout=25)
        got = {k:[] for k in want}
        if edges:
            print(f"{name} gap={gap}  ·  cycles with an active CPU request")
            print("cycle   addr ready  phase   beat  valid ready write bus_addr")
        for line in run.stdout.splitlines():
            k,*values = line.split() or [""]
            if k == "EDGE" and edges:
                print(line[5:])
            if k == "SAMPLE":
                samples.append(tuple(map(int, values)))
            if k == "CYCLES":
                cycles = int(values[0])
            elif k in ("BUS","CPU","WAIT"):
                got["port"].append((k,*(int(s,16) for s in values)))
            elif k in ("RET","LINE","RAM"):
                got[k].append(tuple(int(s,10 if (k=="RET" and i==2) or (k=="LINE" and i<4) else 16)
                                    for i,s in enumerate(values)))
        if run.returncode or cycles=="model":
            raise SystemExit(f"{name} failed\n{run.stdout[-420:]}{run.stderr[-300:]}")
        for k, expected in want.items():
            if expected != got[k]:
                i = next(i for i in range(max(len(expected),len(got[k]))) if expected[i:i+1]!=got[k][i:i+1])
                raise SystemExit(f"{name} gap={gap} {k} event {i+1} expected {expected[i:i+1]} got {got[k][i:i+1]}")
        if name in ("sum","scheduled") and cycles != (26 if name=="sum" else 23)+waits:
            raise SystemExit(f"{name} unexpected cycle count {cycles}")
        if compare:
            compare_csv(compare, name, samples)
    if trace:
        for event in log:
            if event[0] == "WAIT":
                continue
            port, write, address, value = event
            print(f"  {port} {'W' if write else 'R'} {address:4}  {value:08x}")
        print("Resident words (row, word, tag, dirty, value)",want["LINE"])
    print(f"{name:14} gap={gap} cycles={cycles} retired={len(want['RET'])} hold={waits} "
          f"reads={sum(e[:2]==('BUS',0) for e in log)} writes={sum(e[:2]==('BUS',1) for e in log)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--model",action="store_true")
    mode.add_argument("--reference",action="store_true")
    parser.add_argument("--trace",action="store_true")
    parser.add_argument("--stage",type=int,choices=range(6),default=5)
    parser.add_argument("--case")
    parser.add_argument("--gap",type=int,choices=range(9))
    parser.add_argument("--edges",action="store_true", help="show active CPU and RAM signals before each RTL edge")
    parser.add_argument("--own-cpu",action="store_true",help="use my_cpu.sv")
    parser.add_argument("--compare-model",action="store_true",help="also check the cumulative Python project")
    parser.add_argument("--compare-csv", type=Path, help="compare Save CSV with 64 B direct-mapped RTL")
    args = parser.parse_args()
    if args.compare_csv and (args.model or args.case not in ("sum","scheduled","stream","conflict")):
        parser.error("--compare-csv needs RTL and --case sum, scheduled, stream or conflict")
    if args.compare_model:
        import importlib
        import project
        student = importlib.import_module("solution.model" if args.reference else "model")
    cpu = HERE/("my_cpu.sv" if args.own_cpu else "cpu.sv")
    if args.edges and args.model:
        parser.error("--edges needs RTL. Use --trace for the atomic model.")
    cases = [(n,p,d) for s,n,p,d in programs() if (n==args.case if args.case else s<=args.stage)]
    if not cases:
        parser.error("unknown case")
    gaps = [args.gap] if args.gap is not None else ([0] if args.case or args.stage<4 else [0,1,3])
    with tempfile.TemporaryDirectory(prefix="cache-") as tmp:
        folder = Path(tmp)
        exe = None
        if not args.model:
            tool = shutil.which("verilator") or shutil.which("verilator-cli")
            if not tool:
                parser.error("Install Verilator 5 or use --model.")
            src = HERE/"solution/cache.sv" if args.reference else HERE/"cache.sv"
            build = subprocess.run([tool,"--binary","--top-module","tb","--Mdir",str(folder/"obj"),
                                    str(cpu),str(src),str(HERE/"tb.sv")],cwd=folder,capture_output=True,text=True)
            if build.returncode:
                raise SystemExit(build.stdout+build.stderr)
            exe = folder/"obj/Vtb"
        for case in cases:
            for gap in gaps:
                if args.compare_model:
                    project.cross_check(student,*case,gap)
                check(exe,folder,*case,gap,args.trace,args.edges,args.compare_csv)
    print("MODEL" if args.model else "PASS",len(cases)*len(gaps),"runs")


if __name__ == "__main__":
    main()
