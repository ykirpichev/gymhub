"""Assemble, run and cross-check a small RV32I subset. Python 3.10+, no dependencies."""
import argparse
from pathlib import Path
from random import Random
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MASK = 0xffffffff
NOP = ("addi", 0, 0, 0)
STOP = ("jal", 0, 0)
R = {"add": 0, "sub": 0x100, "and": 7, "xor": 4, "slt": 2}
# Tuples use (op, rd, rs1, rs2_or_imm), except SW (data,base,offset),
# branches (rs1,rs2,byte_offset) and JAL (rd,byte_offset).
SUM = [
    ("addi", 2, 0, 12), ("lw", 4, 1, 0), ("add", 3, 3, 4),
    ("addi", 1, 1, 4), ("bne", 1, 2, -12), ("sw", 3, 0, 12), STOP
]


def signed(x):
    return (x ^ 0x80000000) - 0x80000000


def encode(row):
    op, *args = row
    d, a, b = args if op != "jal" else (args[0], 0, args[1])
    if not (0 <= d < 32 and 0 <= a < 32):
        raise ValueError(row)
    if op in R and 0 <= b < 32:
        f = R[op]
        return (f >> 3) << 25 | b << 20 | a << 15 | (f & 7) << 12 | d << 7 | 0x33
    if op == "jal" and -(1 << 20) <= b < 1 << 20 and not b % 4:
        return ((b >> 20 & 1) << 31 | (b >> 1 & 1023) << 21 | (b >> 11 & 1) << 20 |
                (b & 0xff000) | d << 7 | 0x6f)
    if op in ("beq", "bne") and -4096 <= b < 4096 and not b % 4:
        return ((b >> 12 & 1) << 31 | (b >> 5 & 63) << 25 | a << 20 | d << 15 |
                (op == "bne") << 12 | (b >> 1 & 15) << 8 | (b >> 11 & 1) << 7 | 0x63)
    if -2048 <= b < 2048:
        if op == "sw":
            return (b >> 5 & 127) << 25 | d << 20 | a << 15 | (b & 31) << 7 | 0x2023
        if op in ("addi", "lw", "jalr"):
            return (b & 4095) << 20 | a << 15 | d << 7 | {"addi":0x13,"lw":0x2003,"jalr":0x67}[op]
    raise ValueError(f"Invalid instruction or operand: {row}")


def interpret(program, data, loads=None):
    """Execute tuples, independently of the hardware's bit slicing and stage schedule."""
    regs, ram = [0]*32, [x & MASK for x in data] + [0]*(256-len(data))
    pc, trace, stores = 0, [], []
    for _ in range(5000):
        if pc % 4 or not 0 <= pc < 4*len(program):
            raise ValueError(f"bad PC {pc:#x}")
        row = program[pc//4]
        op, *args = row
        d, a, b = args if op != "jal" else (args[0], 0, args[1])
        word = encode(row)
        following, result = (pc + 4) & MASK, 0
        if op in R:
            left, right = regs[a], regs[b]
            result = {"add":left+right, "sub":left-right, "xor":left^right, "and":left&right,
                      "slt":int(signed(left)<signed(right))}[op]
        elif op == "addi":
            result = regs[a] + b
        elif op in ("lw", "sw"):
            addr = (regs[a]+b) & MASK
            if addr % 4 or addr >= 1024:
                raise ValueError(f"bad address {addr:#x}")
            if op == "lw":
                if loads is not None:
                    loads.append(addr)
                result = ram[addr//4]
            else:
                ram[addr//4] = regs[d]
                stores.append((addr, regs[d]))
                d = 0
        elif op in ("beq","bne"):
            if (regs[d] == regs[a]) == (op == "beq"):
                following = (pc+b) & MASK
            d = 0
        else:
            result = following
            following = (pc+b if op == "jal" else (regs[a]+b) & ~1) & MASK
        if d:
            regs[d] = result & MASK
        trace.append((pc, word, d, regs[d]))
        if row == STOP:
            return trace, stores
        pc = following
    raise ValueError("reference exceeded its instruction budget")


def programs():
    yield 0, "smoke", [("addi", 0, 0, 9), ("addi", 1, 0, -1), STOP], []
    # Independent operations first so an unfinished bypass network cannot hide an ALU bug.
    base = [("addi",1,0,-9), ("addi",2,0,5), NOP, NOP]
    yield 1, "alu", base + [(op, i+3, 1, 2) for i,op in enumerate(R)] + [STOP], []
    yield 2, "forward", [("addi",1,0,1), ("addi",1,1,2), ("add",2,1,1),
                         ("sub",3,2,1), ("xor",4,3,2), ("and",5,4,2), STOP], []
    yield 3, "memory", [("addi",1,0,8), ("lw",2,1,-8), ("sw",2,1,-4),
                        ("lw",3,1,-4), ("addi",4,3,1), ("sw",4,1,0), STOP], [41]
    yield 3, "aliases", [("lw",0,0,0), ("add",2,0,0), ("lw",5,0,0),
                         ("addi",6,0,5), ("add",7,5,6), STOP], [7]
    yield 4, "sum", SUM, [3,-2,7]
    yield 4, "scheduled", [SUM[i] for i in (0,1,3,2,4,5,6)], [3,-2,7]
    yield 4, "kill", [("lw",1,0,0), ("beq",1,0,12), ("sw",1,0,4),
                      ("addi",3,0,99), ("bne",1,0,8), ("addi",3,0,4), STOP], [0]
    yield 4, "call", [("jal",5,12), ("addi",3,2,1), STOP, ("addi",2,5,3),
                      ("jalr",0,5,1), ("sw",2,0,8), ("addi",2,0,88)], []
    yield 4, "same_rd", [("addi",1,0,17), ("jalr",1,1,0), ("sw",1,0,0),
                         ("addi",1,0,99), ("add",2,1,1), STOP], []
    yield 4, "negative_jump", [("jal",0,12), ("addi",2,0,42), STOP, ("jal",5,-8)], []
    rng = Random(2603)
    for seed in range(8):
        rows = []
        for _ in range(80):
            op = rng.choice([*R,"addi","lw","sw"])
            d, a = rng.randrange(9), rng.randrange(9)
            if op in ("lw","sw"):
                rows.append((op, d, 0, 4*rng.randrange(16)))
            else:
                rows.append((op, d, a, rng.randrange(9) if op in R else rng.randrange(-2048,2048)))
        yield 5, f"mix{seed}", rows+[STOP], [rng.getrandbits(32) for _ in range(16)]


def image(path, words, length, padding):
    if len(words) > length:
        raise ValueError("memory capacity exceeded")
    path.write_text("".join(f"{word & MASK:08x}\n" for word in words + [padding]*(length-len(words))))


def check(exe, folder, name, program, data, verbose):
    loads, reads = [], []
    trace, stores = interpret(program, data, loads)
    image(folder/"program.hex", [encode(row) for row in program], 1024, encode(NOP))
    image(folder/"data.hex", data, 256, 0)
    run = subprocess.run([exe], cwd=folder, capture_output=True, text=True, timeout=15)
    seen, writes, cycles, stalls = [], [], [], []
    for line in run.stdout.splitlines():
        if verbose and line.startswith(("RET ", "LOAD ", "STORE ", "STALL ", "REDIRECT ")):
            print(line)
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "RET":
            _, cycle, pc, word, rd, value = fields
            seen.append((int(pc,16),int(word,16),int(rd),int(value,16)))
            cycles.append(int(cycle))
        elif fields[0] == "LOAD":
            reads.append(int(fields[1], 16))
        elif fields[0] == "STORE":
            writes.append(tuple(int(x,16) for x in fields[1:]))
        elif fields[0] == "STALL":
            stalls.append(int(fields[1]))
    for i,(want,got) in enumerate(zip(trace,seen),1):
        if got != want:
            raise SystemExit(f"{name}: retirement {i} on cycle {cycles[i-1]} (PC, instruction, rd, data)\n"
                             f"expected {want}\n     got {got}\nsource {program[want[0]//4]}")
    if run.returncode or len(trace) != len(seen):
        raise SystemExit(f"{name}: retired {len(seen)} of {len(trace)}\n{run.stdout[-400:]}{run.stderr[-250:]}")
    if loads != reads:
        raise SystemExit(f"{name}: loads expected {loads} got {reads}")
    if stores != writes:
        raise SystemExit(f"{name}: stores expected {stores} got {writes}")
    timing = {"sum":(26,3), "scheduled":(23,0), "aliases":(10,0), "memory":(13,2)}
    if name in timing and timing[name] != (cycles[-1],len(stalls)):
        raise SystemExit(f"{name}: expected cycles/stalls {timing[name]}, got {(cycles[-1],len(stalls))}")
    print(f"PASS {name:14s} {len(seen):3d} retired, {cycles[-1]:3d} cycles, {len(stalls):2d} stalls, {len(writes)} stores")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", type=int, choices=range(6), default=5, help="run tests up through this milestone")
    parser.add_argument("--case", help="run a named case instead")
    parser.add_argument("--model", action="store_true", help="print expected results without compiling hardware")
    parser.add_argument("--trace", action="store_true", help="print the RTL trace")
    parser.add_argument("--reference", action="store_true", help="use the provided reference solution")
    args = parser.parse_args()
    cases = [(n,p,d) for stage,n,p,d in programs() if (n == args.case if args.case else stage <= args.stage)]
    if not cases:
        parser.error("unknown case")
    if args.model:
        for name, prog, data in cases:
            trace, stores = interpret(prog,data)
            print(name, "PC   machine   write      source")
            for pc,word,rd,value in trace:
                effect = f"x{rd}={signed(value)}" if rd else "-"
                print(f"  {pc:04x}  {word:08x}  {effect:10s} {prog[pc//4]}")
            print("Stores:", stores)
        return
    tool = shutil.which("verilator") or shutil.which("verilator-cli")
    if not tool:
        parser.error("Verilator 5 is required for RTL. Use --model for the Python reference.")
    src = HERE/"solution"/"cpu.sv" if args.reference else HERE/"cpu.sv"
    with tempfile.TemporaryDirectory(prefix="rv32-") as tmp:
        folder = Path(tmp)
        build = subprocess.run([tool,"--binary","--top-module","tb","--Mdir",str(folder/"obj"),
                                str(src),str(HERE/"tb.sv")], cwd=folder, capture_output=True,text=True)
        if build.returncode:
            raise SystemExit(build.stdout + build.stderr)
        for case in cases:
            check(folder/"obj"/"Vtb",folder,*case,args.trace)
    print(f"PASS all {len(cases)} programs")


if __name__ == "__main__":
    main()
