---
id: computer-architecture
title: Computer Architecture
publish: upload
langs: python
gpu: false
order: 2.0
prerequisites: digital-design
---

Build a five-stage RISC-V processor in SystemVerilog. Decode real instruction words, resolve hazards and verify a 12-instruction RV32I subset against a Python model. Make a loop faster and defend the result with a cycle trace.

- [RISC-V International · RV32I v2.1](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html): Check the instruction layouts, immediate variants, arithmetic and control transfers.
- [Brown University · Building a pipelined CPU](https://cs.brown.edu/courses/csci1952y/2024/notes/pipelined_cpu.html): Compare the stage boundaries, bypasses and branch penalty with our EX-stage redirect.
- [Computation Structures · Performance](https://computationstructures.org/notes/performance/notes.html): Connect latency, throughput and clock period.
- [Verilator · Building a simulation](https://verilator.org/guide/latest/example_binary.html): Understand the build command used by the hardware project.

# 1 · The machine a program sees
Trace a loop in architectural time, then define exactly what the hardware must preserve.

## Why does a seven-word program take 26 cycles?
id: first_loop
minutes: 10
summary: Follow data from memory into a register and back again.
concepts: RISC-V, ISA, architectural state

<img class="gd-lesson-art" src="/static/rv32-core.webp" alt="Illustration of a CPU die connected to its ceramic package by gold bond wires.">

Three samples arrive in memory. Your processor must add **3, −2 and 7** and put the result in the next word. A colleague hands you a chip that returns 8. Would you approve it? A broken branch could have overwritten the output three times and still passed that test.

Your design review will need three kinds of evidence. Show what each instruction does, demonstrate exactly which writes reach memory and explain every cycle. In the final lab you’ll build the hardware that produces that evidence.

#### Start at the second instruction

The program counter (PC) is a **byte address**. Each instruction occupies four bytes. Register x1 points at the current sample, x2 holds the end address, x3 accumulates the sum and x4 holds one sample. x0 always reads as zero. We use a private register convention inside this small program.

```widget
rv-core step=2
```

Press **Step** to add the first sample. Before advancing again, predict the next value of x1. Pause on instruction 5. If x1 and x2 differ, execution jumps back 12 bytes from PC 16. By instruction 7 the second sample has reduced the sum to 1. At **Store**, inspect both the input words and byte 12.

| Byte PC | Assembly | Job |
|---|---|---|
| 0 | `addi x2,x0,12` | Set the exclusive end address |
| 4 | `lw x4,0(x1)` | Read a word at x1 |
| 8 | `add x3,x3,x4` | Accumulate |
| 12 | `addi x1,x1,4` | Advance one word |
| 16 | `bne x1,x2,-12` | Repeat while unequal |
| 20 | `sw x3,12(x0)` | Store x3 at byte 12 |
| 24 | `jal x0,0` | Jump to this same instruction |

There are seven **static** words. Execution visits four of them three times. The final jump is a testbench convention. We stop observing on its first retirement. A real CPU would keep jumping.

#### Your workbench

Bring binary arithmetic, Python and the clocked logic from [Digital Design](#/gym/digital-design). The browser grades the design exercises in Python. [Download the CPU project](/static/rv32-lab.zip) for a compiling SystemVerilog starter, assembler, reference model, simulation harness and separate solution. Run `python3 lab.py --model --case sum` inside the extracted folder now. The hardware milestones require Verilator 5, make and a C++ compiler.

## Which details belong to the ISA?
id: contract
minutes: 11
summary: Separate observable instruction semantics from implementation and testbench choices.
concepts: ISA, microarchitecture, retirement

An instruction set architecture (ISA) tells a programmer how each legal instruction changes state. For this project the state is the PC, 32 integer registers of 32 bits each, and data memory. Instruction memory stays fixed. A reference interpreter reads one instruction and computes the next state. It has no notion of a pipeline.

Microarchitecture is the machinery that realizes these transitions. An adder can be shared across cycles or duplicated. A value may come from a register file or from logic a few millimeters away. The next instruction must still see the same bits.

#### Define the boundary before building

| Rule | Source |
|---|---|
| Writes to x0 vanish and reads return zero | RV32I |
| ADD wraps to 32 bits and SLT compares signed values | RV32I |
| Only ADD, SUB, AND, XOR, SLT, ADDI, LW, SW, BEQ, BNE, JAL and JALR occur | Project input contract |
| Reset starts at zero with all registers clear | Project choice |
| One instruction can enter per cycle and branches resolve in EX | Microarchitecture |
| Stop when `0x0000006f` reaches the last stage | Testbench |

This subset excludes exceptions, privilege, interrupts, caches, compressed instructions and variable memory latency. Only aligned, in-range words and legal operations are supplied. The harness reports bad addresses. The core has no trap handler. See the [base ISA](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) when extending the contract.

#### Observe an instruction leaving the pipeline

Call a valid instruction reaching writeback **retired**. The checker records its original PC, machine word, destination and value. When there is no register update the last two entries are zero. A store already drove the memory port one stage earlier. Record that port separately. This convention works for our in-order design without exceptions. A design with faulting older instructions would need a way to prevent younger irreversible effects.

## Count the real work
id: visits
minutes: 4
difficulty: medium
summary: Reconcile static size, loop iterations and the stop rule.
concepts: dynamic instruction count, control flow

Generalize the opening loop to 11 words. Change the limit and output address to byte 44. Count retired instructions through the first self-jump, including all branch outcomes. Enter a decimal integer.

### Answer
- 47

### Hints
- Count setup once, the four body instructions per sample and two instructions after the loop.

### Explanation
There are 1 + 4 × 11 + 2 = 47 retirements. Ten branches redirect. The final comparison is false and still consumes an instruction.

## One bit pattern, two orderings
id: word_math
minutes: 9
summary: Derive signed comparison and distinguish it from a subtraction sign test.
concepts: two’s complement, ALU, overflow

A register holds bits. For a pattern u in [0, 2³²), its signed interpretation is u when bit 31 is clear and u − 2³² otherwise. Addition and subtraction give the same low 32 bits under either interpretation. Mask a Python result with `0xffffffff` before storing it.

Try `0x7fffffff + 1`. The hardware result is `0x80000000`. The mathematical signed sum exceeds the positive range, yet ADD writes the low word. An application that needs overflow detection must test for it.

#### A tempting comparator fails

Let A = −2³¹ and B = 1. Subtracting gives −2147483649, whose low word is `0x7fffffff`. A sign-only comparator concludes that A is greater or equal. The subtraction overflowed.

When signs differ, the negative operand is smaller. When signs agree, unsigned order within that half of the range works. Flipping bit 31 on both words exchanges the two halves and preserves order within each. That gives an unsigned implementation of signed less-than. In RTL, `$signed(a) < $signed(b)` makes both operands signed. Zero-extend the one-bit answer to 32 bits.

For BEQ and BNE just compare the words. Equal patterns represent equal values under either interpretation.

## Implement the integer execution unit
id: alu
minutes: 14
difficulty: medium
summary: Evaluate the five register operations with bit-exact boundaries.
concepts: ALU, signed comparison, masking

Return the unsigned 32-bit output for `add`, `sub`, `xor`, `and` or signed `slt`. Inputs a and b are unsigned 32-bit patterns. SLT emits 0 or 1. For example, `0xffffffff` denotes −1 in that comparison.

### Starter
```python
def solve(op, a, b):
    pass
```

### Solution
```python
def solve(op, a, b):
    if op == "slt":
        return int((a ^ 0x80000000) < (b ^ 0x80000000))
    return {"add":a+b, "sub":a-b, "and":a&b, "xor":a^b}[op] & 0xffffffff
```

### Tests
```python
solve("add", 4294967295, 1) == 0
solve("sub", 0, 1) == 4294967295
solve("slt", 2147483648, 1) == 1
solve("slt", 2147483647, 4294967295) == 0
solve("slt", 4294967295, 4294967295) == 0
solve("slt", 4294967294, 4294967295) == 1
solve("xor", 3435973836, 2863311530) == 1717986918
solve("and", 240, 90) == 80
solve("sub", 2147483648, 1) == 2147483647
solve("add", 2147483647, 1) == 2147483648
```

### Hints
- Map signed order onto unsigned order by toggling the high bit.

### Editorial
Bit 31 splits the ring of 32-bit residues in half. XOR moves the negative half before zero without changing relative order inside either half. Mask arithmetic outputs once at the unit boundary.

# 2 · From bits to control
Read real machine words and build the immediate generator that will drive the CPU.

## Find the registers before you know the operation
id: formats
minutes: 12
summary: Trace fixed register fields and reconstruct signed I, S, B and J values.
concepts: instruction decoding, immediates, sign extension

Take the word `0x004181b3`. Read position 0 at the right. Its low seven bits give opcode 0x33. The slices [11:7], [19:15] and [24:20] are 3, 3 and 4. Bits [14:12] and [31:25] are both zero. The decoder chooses `add x3,x3,x4`.

Register read ports can begin selecting those fixed source positions before the opcode check finishes. Control decides which reads matter. For `addi x6,x0,5` the supposed second source field looks like x5. Its bits belong to the constant.

| Format | Opcode in hex | Operation selection |
|---|---|---|
| R | 33 | funct3 0 gives ADD with funct7 0 or SUB with funct7 0x20. With funct7 0 use 2 for SLT, 4 for XOR, 7 for AND |
| I | 13, 03, 67 | ADDI with funct3 0, LW with 2, JALR with 0 |
| S | 23 | SW with funct3 2 |
| B | 63 | BEQ with funct3 0 or BNE with 1 |
| J | 6f | JAL |

#### Build the value from left to right

Here `i` is the instruction. Concatenate the listed slices in order. A trailing zero is a literal bit. For a width w, subtract 2ʷ when the top reconstructed bit is one.

| Format | Immediate from most to least significant | Width |
|---|---|---|
| I | i[31:20] | 12 |
| S | i[31:25], i[11:7] | 12 |
| B | i[31], i[7], i[30:25], i[11:8], 0 | 13 |
| J | i[31], i[19:12], i[20], i[30:21], 0 | 21 |

For `sw x3,12(x0)`, bits [11:7] are 12. An unconditional write enable would silently corrupt x12. For `lw x4,-4(x1)` the upper field 0xffc sign-extends to 0xfffffffc. An x1 of 8 selects byte 4.

The [immediate layouts](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) keep the sign at bit 31 and share wiring across formats. The B and J forms encode even byte distances. That encoding granularity and the alignment of this core are different constraints.

## Route a backward branch
id: branch_bits
minutes: 8
summary: Move a branch target and watch the noncontiguous sign and offset fields.
concepts: B format, alignment, target calculation

At PC 16 the loop needs to get back to PC 4. Its displacement is 4 − 16 = −12. Modulo 8192 that is 8180. The low bit is implicit, and the remaining bits have four separate destinations in the instruction.

```widget
rv-fields offset=-12
```

Follow the violet wire from instruction bit 7. Select **Bit 11** to see it switch on independently of the sign. **Bit 1** makes a legal encoding whose taken target is byte 18. A core using only four-byte instructions cannot fetch there under this project’s rules. A real RV32I implementation would raise an instruction-address-misaligned exception on a taken branch to that address.

**Loop** restores `0xfe209ae3`. In this word the sign and bit 11 are both one. A decoder that swaps them can pass the loop. Add positive 2048 and negative 4096 cases to separate the wires. The full representable range is −4096 through 4094 in steps of two. Our project assembler accepts only multiples of four.

## Assemble a branch with range checks
id: assemble_bne
minutes: 18
difficulty: hard
summary: Convert an absolute target into a checked 32-bit instruction word.
concepts: assembler, B format, alignment

Return the unsigned machine word for `bne rs1,rs2,target−pc`. Use opcode 0x63 and funct3 1. Source indexes are 0 through 31. The two addresses are nonnegative and in the same linear address space. Use ordinary subtraction without wrap. Return −1 if either address is not four-byte aligned or the signed byte displacement cannot fit B format. Ignore ROM capacity for this exercise.

### Starter
```python
def solve(pc, target, rs1, rs2):
    pass
```

### Solution
```python
def solve(pc, target, rs1, rs2):
    d = target - pc
    if (pc | target) & 3 or not -4096 <= d <= 4094:
        return -1
    fixed = (rs2 << 20) | (rs1 << 15) | 0x1063
    return (fixed | ((d >> 12 & 1) << 31) | ((d >> 5 & 63) << 25)
            | ((d >> 1 & 15) << 8) | ((d >> 11 & 1) << 7))
```

### Tests
```python
solve(16, 4, 1, 2) == 0xfe209ae3
solve(0, 2048, 0, 0) == 0x10e3
solve(4096, 0, 0, 0) == 0x80001063
solve(0, 4094, 1, 2) == -1
solve(0, 4096, 1, 3) == -1
solve(4100, 0, 2, 3) == -1
solve(2, 6, 5, 7) == -1
solve(64, 64, 31, 31)
solve(0, 4092, 0, 31)
solve(3000, 952, 21, 9)
```

### Hints
- Validate the original distance before masking. Extract bit 11 separately from bits 10 through 5.

### Editorial
The displacement is relative to the branch PC. Mask every right shift of a negative Python integer to the destination field width. Otherwise sign bits can overwrite the opcode, operand fields or high part of the result.

## Build a shared immediate generator
id: imm_gen
minutes: 22
difficulty: hard
summary: Recover signed constants from machine words without string operations.
concepts: decoder, I S B J formats, bit slicing

Return the signed byte immediate of any valid ADDI, LW, JALR, SW, BEQ, BNE or JAL word in the project. Return 0 for R format. Use the opcode to choose wiring. Accept the full encoded ranges including even offsets that would fail a taken-target alignment check. The input is an unsigned 32-bit integer.

### Starter
```python
def solve(word):
    pass
```

### Solution
```python
def solve(word):
    op = word & 127
    if op == 0x33:
        return 0
    if op == 0x23:
        u, n = (word >> 25 << 5) | (word >> 7 & 31), 12
    elif op == 0x63:
        u = ((word >> 31 << 12) | ((word >> 7 & 1) << 11)
             | ((word >> 25 & 63) << 5) | ((word >> 8 & 15) << 1))
        n = 13
    elif op == 0x6f:
        u = ((word >> 31 << 20) | (word & 0xff000)
             | ((word >> 20 & 1) << 11) | ((word >> 21 & 1023) << 1))
        n = 21
    else:
        u, n = word >> 20, 12
    return u - ((u >> (n-1)) << n)
```

### Tests
```python
solve(0xfe209ae3) == -12
solve(0x00302623) == 12
solve(0x8000006f) == -1048576
solve(0x004181b3) == 0
solve(0xffc0a203) == -4
solve(0xfe502e23) == -4
solve(0x001000ef) == 2048
solve(0x00200063) == 0
solve(0x00000163) == 2
solve(0x80000067) == -2048
solve(0x7ff00013) == 2047
solve(0xff9ff2ef) == -8
solve(0x7ffff06f) == 1048574
```

### Hints
- Decide width together with layout. Test the sign only after restoring the implicit low zero.

### Editorial
For the S form the bottom five bits replace rd. For B the old bottom bit becomes offset bit 11. The J form keeps 19 through 12 in place. Sign extension is a final subtraction of 2ʷ if the result occupies the upper half of its width.

## Catch two false dependencies
id: control_alias
minutes: 5
difficulty: medium
summary: Separate real source reads from overlapping instruction fields.
concepts: source masks, hazards

An older load will write x5. Which younger instructions **consume x5** and require a stall if they immediately follow that load? Select all that apply.

### Choices
- [ ] `addi x6,x0,5`
- [x] `sw x5,0(x2)`
- [ ] `jal x5,8`
- [x] `jalr x5,0(x5)`
- [x] `bne x0,x5,8`

### Hints
- A destination can also be a source. Read the operands before writing the result.

### Explanation
SW needs x5 as data, JALR needs the old base and BNE compares x5. ADDI uses immediate 5. JAL writes a link into x5 and has no register inputs.

# 3 · Make one instruction work
Translate a specification into multiplexers, write enables and an independent executable model.

## A single-cycle processor on paper
id: datapath
minutes: 13
summary: Choose the next PC, ALU inputs, memory action and writeback value.
concepts: datapath, control signals, critical path

Before splitting the machine into stages, design a slow version that finishes one instruction per edge. Start with state held in registers. The PC drives instruction memory. The word selects source registers, the immediate generator and control. Multiplexers choose which values reach the ALU and next-PC logic. A final selector returns a result to the register file.

Here A and B denote the old source values. I is the signed immediate. A dash disables the corresponding action. The next PC defaults to PC + 4.

| Operation | Execute | Data port | Register input | Redirect |
|---|---|---|---|---|
| R group | ALU(A,B) | — | ALU result | — |
| ADDI | A + I | — | ALU result | — |
| LW | A + I | Read | Memory word | — |
| SW | A + I | Write B | — | — |
| BEQ, BNE | Compare A and B | — | — | PC + I if true |
| JAL | PC + I | — | PC + 4 | Always to result |
| JALR | A + I | — | PC + 4 | Always to result with bit 0 clear |

#### Trace a store through the selectors

```widget
rv-core step=14
```

Trace `sw x3,12(x0)`. The second register port supplies 8 while the second input of the address adder selects 12. Those two values must travel on different wires. Reusing the selected ALU input as store data writes 12. Reusing the raw register as the offset writes at byte 8. Inspect the input array as well as the output.

#### Price the longest path

Suppose the PC takes 30 ps to launch, instruction memory takes 180 ps, register read takes 90 ps, parallel decode and immediate generation take 70 ps, operand selection takes 25 ps, addition takes 110 ps, RAM takes 200 ps, final selection takes 25 ps and setup takes 20 ps. The load path needs **680 ps**. Add the larger of 90 and 70 because those activities overlap. A shorter ALU instruction still waits for the same edge. The calculation assumes the other paths are shorter and excludes skew and routing margins.

## Will a faster ALU meet the clock?
id: timing_budget
minutes: 6
difficulty: medium
summary: Recompute the limiting path when the decoder grows.
concepts: timing, parallel paths

Start with the 680 ps load path just derived. Replace the 110 ps adder with a 70 ps adder. Decode now takes 130 ps in parallel with a 90 ps register read. Everything else stays fixed. What is the new load path in picoseconds?

### Answer
- 680

### Hints
- Determine the new maximum of the two parallel arrivals first.

### Explanation
The read and decode join moves from 90 to 130 ps, losing the entire 40 ps gained in the adder. The path is 30 + 180 + 130 + 25 + 70 + 200 + 25 + 20 = 680 ps.

## Byte addresses and a word-wide bus
id: memory
minutes: 9
summary: Derive the address slice and check aliasing at the RAM boundary.
concepts: little endian, address calculation, Harvard memory

The project uses separate instruction and data memories. Reading an instruction at PC 4 and reading a sample at data address 4 use independent ports and unrelated contents. With one unified single-port memory these requests would collide. A front end would have to wait or buffer instructions.

The data RAM has 256 entries of 32 bits. Software addresses bytes. Word index 2 covers bytes 8 through 11. In a little-endian byte view, the 32-bit pattern `0xfffffffe` appears at successive addresses as FE FF FF FF. The kit initializes **whole words** in hex, so the file line reads `fffffffe`.

#### Address checks have an order

1. Add a sign-extended byte offset to the base. Keep the low 32 bits.
2. Require the bottom two bits to be zero and all bits above bit 9 to be zero. The last legal word starts at 1020.
3. Extract [9:2] to select the word. Check before slicing or address 1024 will silently alias word zero.

The RTL exposes the whole byte address. Its testbench enforces alignment and range. A load into x0 still performs the read even though its result disappears. For stores, forward the value for rs2 just as carefully as the base for rs1. A correct address with stale data can hide for many instructions.

## Build a checked memory port
id: memory_port
minutes: 18
difficulty: hard
summary: Model wrapping addresses, rejected writes and little-endian loads.
concepts: memory model, byte order, address checks

Given a list of bytes with length divisible by four, process requests `[op,base,offset,data]` in order. Operations are `"lw"` or `"sw"`. Compute the address modulo 2³². Return `[responses, final_bytes]`. A valid load responds with an unsigned little-endian word. A valid store writes the low 32 bits of data and responds with 0. Respond −1 for a misaligned or out-of-bounds access, leave memory intact and continue. The error response is a model diagnostic.

### Starter
```python
def solve(memory, requests):
    pass
```

### Solution
```python
def solve(memory, requests):
    mem = list(memory)
    out = []
    for op, base, off, data in requests:
        p = (base + off) & 0xffffffff
        if p % 4 or p + 4 > len(mem):
            out.append(-1)
        elif op == "lw":
            out.append(sum(mem[p+i] << (8*i) for i in range(4)))
        else:
            mem[p:p+4] = [(data >> (8*i)) & 255 for i in range(4)]
            out.append(0)
    return [out, mem]
```

### Tests
```python
solve([1,2,3,4], [["lw",0,0,0]]) == [[67305985],[1,2,3,4]]
solve([0,0,0,0], [["sw",4,-4,-2],["lw",0,0,0]]) == [[0,4294967294],[254,255,255,255]]
solve([1,2,3,4], [["sw",4,0,8],["lw",0,-4,0]]) == [[-1,-1],[1,2,3,4]]
solve([0,0,0,0,0,0,0,0], [["sw",2,0,1],["sw",8,-4,257],["lw",4,0,0]])
solve([0,0,0,0], [["sw",4294967292,4,4294967297],["lw",0,0,0]])
solve([], [["lw",0,0,0]])
solve([255,255,255,255], [])
```

### Hints
- Associate byte i with shift 8i. Validate the whole access before touching any byte.

### Editorial
Truncating a negative Python index too late could read the tail of the array. Wrap the arithmetic first, then compare against the actual capacity. Loading reverses the byte split exactly.

## Can a jump overwrite its own target?
id: links
minutes: 9
summary: Resolve JAL and JALR with a saved return address and a source alias.
concepts: calls, return address, JALR

A jump has two outputs. **Where to fetch** and **where to return** are separate questions. JAL adds a signed byte displacement to its own PC and writes PC + 4 to rd. JALR uses a register plus an I-immediate for the target and clears bit 0 after adding. Its link is still PC + 4. Writing x0 simply discards that link.

| PC | Instruction | Effect |
|---|---|---|
| 0 | `jal x5,12` | x5 gets 4, jump to 12 |
| 12 | `addi x2,x5,3` | x2 gets 7 |
| 16 | `jalr x0,1(x5)` | 4 + 1 gives 5, clear bit 0 to return to 4 |
| 4 | `addi x3,x2,1` | x3 gets 8 |
| 8 | `jal x0,0` | End observation |

Now try `jalr x1,0(x1)` at PC 4 with x1 = 17. Read 17 first. The target is 16. Only after capturing that input may the instruction replace x1 with 8. If the implementation writes the link too early it jumps to byte 8, which could contain a store.

The same rule applies in a pipeline. Use the instruction’s own saved PC for the link, even if fetch is already two words ahead. Compare the `call` and `same_rd` programs in the kit. The latter puts a store on the wrong path.

## Write a control-transfer oracle
id: next_pc
minutes: 17
difficulty: hard
summary: Calculate targets and register effects, including source and destination overlap.
concepts: JALR, link, operand ordering

Inputs are a byte PC, one of `"beq"`, `"bne"`, `"jal"`, `"jalr"`, two unsigned source **values** a and b captured before the instruction, a signed byte immediate and an rd index. Ignore rd for branches. Return `[next_pc, write_rd, write_data]` with 32-bit wrapping and zeros for both write fields if no register changes. Return `[]` for a misaligned next PC. Check only the selected next address. Ignore memory capacity.

### Starter
```python
def solve(pc, op, a, b, imm, rd):
    pass
```

### Solution
```python
def solve(pc, op, a, b, imm, rd):
    link = (pc + 4) & 0xffffffff
    if op in ("beq", "bne"):
        taken = (a == b) == (op == "beq")
        dest = pc + imm if taken else link
        rd = 0
    else:
        dest = pc + imm if op == "jal" else (a + imm) & ~1
    return [] if dest & 3 else [dest & 0xffffffff, rd, link if rd else 0]
```

### Tests
```python
solve(4,"jalr",17,0,0,1) == [16,1,8]
solve(16,"bne",4,12,-12,31) == [4,0,0]
solve(12,"beq",1,2,2,3) == [16,0,0]
solve(12,"beq",2,2,2,3) == []
solve(8,"jalr",1,0,3,0) == [4,0,0]
solve(8,"jalr",2,0,1,5) == []
solve(4294967292,"jal",0,0,8,5) == [4,5,0]
solve(0,"jal",0,0,-4,0) == [4294967292,0,0]
solve(16,"bne",12,12,-12,7) == [20,0,0]
```

### Hints
- Keep a temporary link value. Clear target bit 0 after the JALR addition. Do not round away bit 1.

### Editorial
Select the next PC before applying its alignment check. A branch whose condition is false never tries the computed destination. Testing bit 1 after clearing bit 0 catches addresses like 3, which become 2.

# 4 · Time and dependencies
Split the slow datapath into five stages and supply each operand on the exact cycle it is needed.

## Watch the loop overlap itself
id: pipeline
minutes: 14
summary: Read a cycle diagram and identify held instructions, bubbles and discarded work.
concepts: pipeline, throughput, latency

A single-cycle machine must wait for its slowest instruction. Put registers between groups of operations. The clock period now covers the slowest **stage** plus register overhead. Five different instructions can occupy the hardware at once. Each still needs five cycles from fetch through writeback in the absence of stalls.

| Stage | Work this cycle | Keep for the next stage |
|---|---|---|
| IF | Read instruction memory | Valid, original PC and word |
| ID | Decode, read registers, expand immediate | Above plus operation, source tags and values, destination and immediate |
| EX | Select fresh operands, compute, resolve control | Result or address, store data, operation, destination and instruction identity |
| MEM | Access data port, select load result | Final value, destination and identity |
| WB | Publish retirement and update registers | Architectural state |

```widget
rv-pipeline cycle=4
```

Each row is a cycle. Each label is an operation and **decimal byte PC**. Read across to see simultaneous work. Follow one instruction diagonally down and right to see its life. A dot marks an invalid slot.

At cycle 4 the load in EX has computed an address. The ADD in ID needs the loaded word. Press **Clock**. The underlined pair holds its position and EX becomes empty. Advance once more. ADD can now obtain x4 from WB. At cycle 8 the branch redirects, crossing out a store and a jump. Neither should retire.

**Finish** compares useful work with elapsed time. Switch the order and return to cycle 4. The increment now uses a value already available. Its work fills the gap between load and ADD. Verify the output later in RTL.

#### Why five cycles for the first result?

Cycle 1 fetches instruction one. Cycle 5 retires it. With a full pipeline, cycle 6 can retire instruction two. N independent instructions therefore cost N + 4 cycles including fill and drain. The four extra cycles already account for both ends of this interval.

## Find the clock period
id: stage_delay
minutes: 5
difficulty: medium
summary: Include clock-to-Q and setup in the stage budget.
concepts: timing, throughput

The five combinational delays are 180, 105, 145, 200 and 65 ps. Each boundary adds 30 ps clock-to-Q and 20 ps setup. With no skew or margin, give the smallest safe period in picoseconds.

### Answer
- 250

### Hints
- Take the maximum between adjacent registers.

### Explanation
MEM dominates. The period is 30 + 200 + 20 = 250 ps. A single unstalled instruction now takes five periods, or 1250 ps, even though a long independent stream can retire one every 250 ps.

## Which version of x1 wins?
id: bypass
minutes: 12
summary: Construct a bypass network and account for reads in the writeback cycle.
concepts: RAW dependencies, forwarding, register file

Read-after-write (RAW) dependence means an instruction needs the value produced by an earlier one. ID may have read an obsolete register value several cycles before EX uses it. Keep both source **tags** alongside the saved values. At EX compare each tag with the destinations still in flight.

```text
addi x1,x0,1
addi x1,x1,2
add  x2,x1,x1
sub  x3,x2,x1
```

When ADD is in EX, the second ADDI is in MEM with 3. The first ADDI is in WB with 1. Both claim x1. Choose the **younger** writer, which is closer to the consumer. Both ADD inputs must see 3. A WB-first mux gives 2 instead of 6. At the following SUB, x2 comes from MEM and x1 from WB. The answer is 3.

#### Design the selection order

1. Register zero always yields zero. An invalid slot never claims a destination.
2. A matching nonzero MEM destination wins if its result is ready. For a load the MEM result bus here holds an address. The hazard unit must prevent a dependent instruction reaching EX then.
3. Otherwise check WB, then the source value latched during ID.

There is one more path. A producer in WB and a consumer in ID share a cycle. When the consumer reaches EX, that producer has left the pipeline. The starter’s `read_reg` explicitly returns the WB data on a match. Relying on source-code order inside edge-triggered blocks would capture the old array value.

Our single-issue design reads in order and writes in order at a fixed stage. A younger write cannot overtake an older write or an older operand read. Introducing an independently completing multiplier would require revisiting those assumptions.

## Resolve competing writers
id: choose_operand
minutes: 15
difficulty: hard
summary: Select the newest available value or detect an impossible issue.
concepts: forwarding, operand age, validity

Return `[source,value]` for one EX input. Source is `"ZERO"`, `"MEM"`, `"WB"`, `"ID"` or `"WAIT"`. Each producer is `[valid,rd,ready,value]`. Zero rd means no register update. MEM is younger than WB. If the youngest valid match is unready, return `["WAIT",0]` even when an older value is ready. An actual WAIT in EX flags an earlier hazard-control bug.

### Starter
```python
def solve(rs, saved, mem, wb):
    pass
```

### Solution
```python
def solve(rs, saved, mem, wb):
    if rs == 0:
        return ["ZERO", 0]
    for source, entry in (("MEM", mem), ("WB", wb)):
        valid, rd, ready, data = entry
        if valid and rs == rd:
            return [source, data] if ready else ["WAIT", 0]
    return ["ID", saved]
```

### Tests
```python
solve(1,0,[1,1,1,3],[1,1,1,1]) == ["MEM",3]
solve(2,7,[1,2,0,16],[1,2,1,8]) == ["WAIT",0]
solve(0,9,[1,0,1,17],[1,0,1,5]) == ["ZERO",0]
solve(5,22,[0,5,1,9],[1,5,1,0]) == ["WB",0]
solve(9,11,[1,8,1,0],[0,9,1,2]) == ["ID",11]
solve(3,8,[0,3,0,9],[1,3,0,4]) == ["WAIT",0]
solve(31,0,[1,31,1,4294967295],[0,31,1,1])
```

### Hints
- First select a producer by age and validity, then check readiness.

### Editorial
A stall is required when the newest writer cannot supply the operand. Falling through to a ready older match silently resurrects an obsolete value. The project prevents the unready MEM match by holding its consumer in ID.

## Why forwarding cannot fix every load
id: interlock
minutes: 10
summary: Derive the load-use interlock from availability and need times.
concepts: load-use hazard, stalls, bubble

In cycle 4 the load is in EX while the consumer is in ID. Without a stall the consumer would enter EX during cycle 5. The word appears only toward the end of that cycle in MEM. A path from RAM through the consumer ALU in the same cycle would combine both delays. This design deliberately omits that path.

| Cycle | Load | Dependent ADD | Next increment |
|---|---|---|---|
| 4 | EX computes address | ID detects hazard | IF |
| 5 | MEM reads word | ID repeats | IF repeats |
| 6 | WB supplies word | EX consumes forwarded word | ID |

Hold the PC and the IF/ID register. Clear the valid bit going into EX. Allow the current EX instruction and all older instructions to advance. Freezing every stage would leave the load parked in EX, recreating its own stall forever.

#### Generate a source mask

R operations, stores and branches consume both sources. ADDI, LW and JALR consume rs1 alone. JAL consumes neither. Ignore invalid slots and a load to x0. Stores use rs2 in EX because that is where the project captures store data. A later MEM-to-MEM path could change this specific decision.

A bubble has valid = 0. The encoded no-op `addi x0,x0,0` is a valid instruction. Both leave register data unchanged. Only one belongs in the retirement count.

## Detect stalls from raw instructions
id: stall_unit
minutes: 20
difficulty: hard
summary: Generate a precise interlock from two 32-bit instruction words.
concepts: hazards, field masks, EX and ID

Inputs are the EX and ID machine words and their respective 0/1 valid bits. Valid words belong to the 12-operation subset. Return integer 1 only if a load-use stall is needed this cycle. Store data is consumed in EX. A load into x0 must never block a consumer.

### Starter
```python
def solve(ex, ex_valid, dec, dec_valid):
    pass
```

### Solution
```python
def solve(ex, ex_valid, dec, dec_valid):
    rd = ex >> 7 & 31
    if not ex_valid or not dec_valid or ex & 127 != 3 or not rd:
        return 0
    op = dec & 127
    a = op != 0x6f and (dec >> 15 & 31) == rd
    b = op in (0x33,0x23,0x63) and (dec >> 20 & 31) == rd
    return int(a or b)
```

### Tests
```python
solve(0x0000a203,1,0x004181b3,1) == 1
solve(0x00002283,1,0x00500313,1) == 0
solve(0x00002283,1,0x00502023,1) == 1
solve(0x00002283,1,0x000280e7,1) == 1
solve(0x00002283,1,0x000280ef,1) == 0
solve(0x00002283,1,0x00501063,1) == 1
solve(0x00002003,1,0x00000033,1) == 0
solve(0x0000a203,0,0x004181b3,1) == 0
solve(0x0000a203,1,0x004181b3,0) == 0
solve(0x00400213,1,0x004181b3,1) == 0
solve(0x00002283,1,0x0002a283,1) == 1
```

### Hints
- Extract the EX destination with a five-bit mask. Gate both ID comparisons with actual use flags.

### Editorial
The single load opcode identifies the producer within the restricted input domain. A J-type offset can mimic either source tag. A store may consume the loaded word even when its base is independent. Both errors survive tests containing only ADD consumers.

# 5 · Recover and verify
Squash the wrong path, build a bounded interpreter and locate the earliest observable divergence.

## The store that must never happen
id: redirect
minutes: 12
summary: Prioritize branch recovery and suppress every wrong-path effect.
concepts: speculation, flush, branch penalty

The front end predicts sequential execution. When BNE at PC 16 reaches EX in cycle 8, the speculative store is in ID and the jump is in IF. The branch sees x1 = 4 forwarded from the pointer increment. Taking the branch discards both younger instructions. A stale comparison could also break the **last** iteration, when x1 first becomes 12.

```widget
rv-pipeline cycle=8
```

Advance to cycle 9. The next PC is 4, ID and EX are empty, and the branch advances into MEM. At cycle 10 it retires. Losing two sequential slots costs two cycles per redirect whose target must reach retirement. The final self-jump also redirects, but we stop before any successor retires.

#### Next-state priority

| Event | PC next | ID next | EX next | Older instructions |
|---|---|---|---|---|
| Reset | 0 | Invalid | Invalid | Clear |
| Redirect | Target | Invalid | Invalid | Advance |
| Load stall | Hold | Hold | Invalid | Advance |
| Ordinary | PC + 4 | Fetched word | Decoded ID | Advance |

A valid EX instruction cannot be both a load and a jump here. Giving the older redirect priority over a younger hold still makes the design easier to extend. Gate memory writes, reads, register writes, redirects and retirement with the appropriate valid bits. Flushing only the register destination would let a wrong-path store write RAM.

Use `kill` from the project. A load returns zero, a dependent BEQ skips two instructions and the first skipped store would write zero into a location already holding zero. **Even a final RAM comparison misses this bug.** Count port transactions.

## Audit the recovery edge
id: kill_mask
minutes: 6
difficulty: medium
summary: Protect older work while discarding a wrong-path store.
concepts: valid bits, precise side effects

A taken BEQ is in EX. An older SW is in MEM, a younger SW is in ID and an ADD is in IF. Reset is low. Which actions are correct at this edge?

### Choices
- [x] Allow the MEM store to complete.
- [x] Advance BEQ into MEM as valid.
- [ ] Let the ID store advance and clear only its rd.
- [x] Invalidate the new ID and EX slots.
- [ ] Cancel every memory write in the redirect cycle.

### Hints
- Draw an age boundary through the branch. Which side contains the store at the port?

### Explanation
The older store is part of the committed path. The branch also belongs in the retirement sequence. The younger store and ADD must disappear before either reaches a side-effecting stage.

## Write a bounded architectural interpreter
id: run_loop
minutes: 30
difficulty: hard
summary: Execute short programs with memory, loops and an instruction budget.
concepts: ISA model, PC, trace generation

Write an independent model for ADDI, ADD, LW, SW and BNE. Start with 32 zero registers, PC = 0 and a copy of the unsigned RAM words. Input rows are `[op,d,a,b]`. Use these exact tuple conventions.

| op | Meaning |
|---|---|
| addi | x[d] gets x[a] + signed b |
| add | x[d] gets x[a] + x[b] |
| lw | x[d] gets RAM word at byte x[a] + b |
| sw | Store x[d] at byte x[a] + b |
| bne | If x[d] differs from x[a], add signed b to the current byte PC |

Each row occupies four bytes. All executed accesses are aligned and in bounds. Wrap all register results and address sums to 32 bits. Ignore writes to x0. Stop **before** executing a row if PC equals four times the row count or the instruction budget is exhausted. Return `[pc, x3, final_ram, visited_pcs]`. Repeated visits count separately. The model uses fall-through termination here so the budget can also test infinite loops.

### Starter
```python
def solve(program, ram, budget):
    pass
```

### Solution
```python
def solve(program, ram, budget):
    r, mem, pc, trace = [0]*32, list(ram), 0, []
    mask = 0xffffffff
    for _ in range(budget):
        if pc == len(program)*4:
            break
        trace.append(pc)
        op, d, a, b = program[pc//4]
        nxt = (pc + 4) & mask
        if op == "bne":
            if r[d] != r[a]:
                nxt = (pc + b) & mask
        elif op == "sw":
            mem[((r[a]+b) & mask)//4] = r[d]
        elif op == "lw":
            r[d] = mem[((r[a]+b) & mask)//4]
        else:
            r[d] = (r[a] + (b if op == "addi" else r[b])) & mask
        r[0] = 0
        pc = nxt
    return [pc, r[3], mem, trace]
```

### Tests
```python
solve([["addi",3,0,-1],["addi",3,3,1]],[],4) == [8,0,[],[0,4]]
solve([["addi",3,0,1],["bne",3,0,0]],[],4) == [4,1,[],[0,4,4,4]]
solve([["lw",3,0,4],["sw",3,0,0]],[9,7],2) == [8,7,[7,7],[0,4]]
solve([["addi",0,0,8],["add",3,0,0]],[],2) == [8,0,[],[0,4]]
solve([["addi",2,0,12],["lw",4,1,0],["add",3,3,4],["addi",1,1,4],["bne",1,2,-12],["sw",3,0,12]],[3,4294967294,7,0],40) == [24,8,[3,4294967294,7,8],[0,4,8,12,16,4,8,12,16,4,8,12,16,20]]
solve([["addi",1,0,8],["lw",3,1,-4],["sw",3,1,-8]],[1,2],2)
solve([["lw",0,0,0],["addi",3,0,3]],[23],5)
solve([["addi",3,0,4]],[],0)
solve([],[],8)
```

### Hints
- Keep current PC unchanged while calculating a tentative next PC. Restore x0 after each instruction.

### Editorial
Iteration over program rows cannot model a backward branch. Index rows with PC divided by four and use the dynamic instruction budget as the loop bound. Record the address before each transition. In the hardware project the interpreter handles seven additional operations and reports the complete retirement bus.

## Why matching the final sum is weak evidence
id: lockstep
minutes: 10
summary: Align independent event streams and reduce a failure to one instruction.
concepts: differential testing, trace comparison

Imagine a bug that permits all three stores to execute. The output location receives 3, then 1, then 8. Reading it once at the end proves too little. On a device register even one extra write could matter.

The kit assembles tuples into machine words for RTL. Its Python model executes the **tuples** directly. Independent operand selection helps reveal a shared misunderstanding of bit positions in the assembler and decoder. Also check a few fixed encodings by hand. A perfectly compensating encoder and decoder bug can otherwise survive a round trip.

#### Compare events, then compare time

```text
STALL 4
RET 5 00000000 00c00113 2 0000000c
LOAD 00000000
RET 6 00000004 0000a203 4 00000003
REDIRECT 8
RET 8 00000008 004181b3 3 00000003
```

Read cycle and rd as decimal, the PC, word and data as hex. There is no retirement at cycle 7. Comparing interpreter step 3 with RTL clock 3 would fail every correct pipeline. Compare the third **retirement** with interpreter step 3, then independently check its time.

At the first mismatch inspect the PC first. A wrong PC suggests a target, stall or flush error. A correct PC and wrong instruction points to fetching or retaining the word. A correct word and wrong value suggests decoding, operand age or arithmetic. A matching retirement sequence still requires checking the port events and the total number of events. A timeout can look like a correct prefix.

## Find a silent trace failure
id: first_error
minutes: 15
difficulty: medium
summary: Compare a sparse hardware stream with an architectural trace.
concepts: verification, bubbles, termination

Expected rows are `[pc,word,rd,value]`. Hardware rows are `[cycle,valid,pc,word,rd,value]` in increasing cycle order. Ignore invalid cycles. Ignore value when rd = 0 on either side, but compare rd itself. Return `[k,cycle]` for the first mismatch, with zero-based retirement index k. Use cycle −1 for a missing event. An extra valid retirement is a mismatch at its own cycle. Return `[]` for equality.

### Starter
```python
def solve(expected, hardware):
    pass
```

### Solution
```python
def solve(expected, hardware):
    k = 0
    for cycle, valid, pc, word, rd, value in hardware:
        if not valid:
            continue
        if k == len(expected):
            return [k, cycle]
        p, i, r, v = expected[k]
        if (p,i,r) != (pc,word,rd) or (r and v != value):
            return [k, cycle]
        k += 1
    return [] if k == len(expected) else [k,-1]
```

### Tests
```python
solve([[4,3,0,0]],[[2,0,8,1,1,1],[6,1,4,3,0,77]]) == []
solve([[4,3,1,5]],[[6,1,4,3,1,6]]) == [0,6]
solve([[0,19,0,0],[4,3,2,1]],[[5,1,0,19,0,1]]) == [1,-1]
solve([],[[7,1,4,3,1,0]]) == [0,7]
solve([[0,19,0,0]],[[1,1,0,19,1,0]]) == [0,1]
solve([[0,19,0,0]],[[5,1,0,19,0,0],[8,1,4,111,0,0]]) == [1,8]
solve([],[])
solve([[0,1,0,0],[4,2,2,3]],[[5,1,0,1,0,7],[7,0,4,2,2,3],[8,1,4,3,2,3]])
```

### Hints
- Increment the reference index only after a successful valid retirement.

### Editorial
A plain zip truncates at the shorter input and can incorrectly accept a timeout. An explicit cursor catches both tails. The comparator works in linear time using constant extra space.

# 6 · Performance you can defend
Model real cycle counts, schedule around hazards and decide when a faster clock pays off.

## Recover three cycles without changing the hardware
id: schedule
minutes: 12
summary: Prove a legal reordering and calculate speedup and CPI.
concepts: scheduling, CPI, dependency graph

Write a dependency graph for one iteration. LW needs the current pointer. ADD needs the word and previous sum. The increment needs the old pointer and produces the next one. BNE consumes the new pointer and limit. Moving the increment before LW would change the accessed address. Moving it between LW and ADD is safe within our aligned, fault-free program.

```widget
rv-pipeline scheduled=1 cycle=5
```

At cycle 5 ADD consumes x4 from WB. Try the original order at this same cycle. EX contains a bubble. Compare branch timing too. The original branch consumes the pointer from MEM, while the scheduled branch consumes it from WB.

| Cost through first stop retirement | Original | Scheduled |
|---|---|---|
| Retired instructions | 15 | 15 |
| Fill and drain | 4 | 4 |
| Load holds | 3 | 0 |
| Two taken loop branches | 4 | 4 |
| Total cycles | 26 | 23 |

Cycles per instruction (CPI) equal cycles divided by retired instructions. CPI falls from 1.733 to 1.533. Elapsed time falls by 3/26, about 11.5%. Speedup at the same clock is 26/23, about 1.13×. Those percentages answer different questions.

For n ≥ 1 samples there are 4n + 3 instructions, n − 1 taken loop branches and n original load stalls. Total cycles are 7n + 5 and 6n + 5. The ratio approaches 7/6. If an interrupt handler could observe the intermediate pointer, or if precise exceptions were required, revisit the architectural assumptions before approving a reordering.

## Predict the last retirement
id: cycle_model
minutes: 22
difficulty: hard
summary: Price a dynamic instruction trace and identify every lost slot.
concepts: cycle model, load interlocks, redirects

Input is a dynamic list of correct-path instructions in retirement order. Each row is `[load_rd, src1, src2, redirects]`. Zero load_rd means no usable load result. Zero source means unused or x0. The last flag is 1 for a taken jump or branch and 0 otherwise. Loads never redirect. Assume this course’s five stages, forwarding and EX redirect. Return the list of **one-based retirement cycles**. Count a redirect penalty only for subsequent instructions and a load delay only once per consumer.

### Starter
```python
def solve(trace):
    pass
```

### Solution
```python
def solve(trace):
    times = []
    previous_load = previous_jump = 0
    t = 4
    for load, a, b, jump in trace:
        wait = int(previous_load != 0 and previous_load in (a,b))
        t += 1 + wait + 2*previous_jump
        times.append(t)
        previous_load, previous_jump = load, jump
    return times
```

### Tests
```python
solve([]) == []
solve([[0,0,0,1]]) == [5]
solve([[4,1,0,0],[0,3,4,0],[0,1,0,0],[0,1,2,1],[4,1,0,0]]) == [5,7,8,9,12]
solve([[2,0,0,0],[0,2,2,1],[0,0,0,1]]) == [5,7,10]
solve([[0,0,0,0],[0,0,0,0]]) == [5,6]
solve([[1,0,0,0],[2,1,0,0],[3,2,0,0],[0,0,3,0]]) == [5,7,9,11]
solve([[4,0,0,0],[0,1,0,0],[0,4,0,0]]) == [5,6,7]
solve([[0,0,0,1],[0,0,0,1],[0,0,0,1]]) == [5,8,11]
```

### Hints
- Start the time counter at four. Charge a penalty to the gap immediately after its producer.

### Editorial
Because instruction order is fixed, each penalty shifts all later retirement times equally. The recurrence needs just the preceding load tag and redirect bit. A jump after a load can suffer a data stall and then impose a separate penalty on its own successor.

## How much slower can the clock become?
id: break_even
minutes: 7
difficulty: hard
summary: Distinguish a cycle win from a wall-clock win.
concepts: clock period, performance

The original 26-cycle loop runs at a 250 ps period. A modified design finishes in 23 cycles. What is the largest **integer** period in picoseconds for the modified design to be strictly faster?

### Answer
- 282

### Hints
- Use 23T < 26 × 250.

### Explanation
The baseline takes 6500 ps. At 282 ps the new design takes 6486 ps, while at 283 ps it takes 6509 ps. CPI by itself cannot choose the winner.

## Is one bit of history enough?
id: prediction
minutes: 10
summary: Predict a repeated loop with saturating counters and account for target availability.
concepts: branch prediction, hysteresis, aliasing

Examine the branch outcomes for two calls of a four-sample loop. T means taken, N means fall through. The string is **TTTNTTTN**. A sequential predictor misses six times. A last-outcome predictor starting at N misses the first T and last N in each call, for four misses.

A two-bit saturating counter starts in state 1. States 0 and 1 predict N. States 2 and 3 predict T. After observing T increment up to 3, otherwise decrement down to 0. The first T moves 1 to 2. After the third T the counter is at 3. One exit only lowers it to 2. The next call starts with a correct taken prediction. There are three misses total.

To save cycles a taken prediction also needs a target early enough for IF. Assume a perfect target table in the next experiment. Price each misprediction at two slots and ignore update latency. These assumptions isolate direction prediction. A real front end must obtain tags, targets and history on time, recover speculative state and limit the effect of different branches sharing entries.

For example, a four-entry table indexed by (PC divided by 4) modulo 4 maps PCs 0 and 16 to the same entry. One always-taken branch can repeatedly train the wrong direction for its neighbor. Try constructing the shortest alternating counterexample.

## Measure destructive branch aliasing
id: predictor
minutes: 20
difficulty: hard
summary: Simulate a shared prediction table and price every misprediction.
concepts: saturating counter, aliasing, performance

Use a table of size `entries` ≥ 1. Every counter starts at 1. Each `[byte_pc,taken]` in events represents one resolved branch with taken equal to 0 or 1. Index by `(pc // 4) % entries`. Predict T at 2 or 3, record a miss before updating, then increment for T or decrement for N with saturation at 3 and 0. Return `[lost_cycles, final_counters]` at two lost cycles per miss. Ignore other penalties.

### Starter
```python
def solve(entries, events):
    pass
```

### Solution
```python
def solve(entries, events):
    table = [1]*entries
    lost = 0
    for pc, taken in events:
        i = (pc//4) % entries
        state = table[i]
        if (state >= 2) != bool(taken):
            lost += 2
        table[i] = max(0, min(3, state + (1 if taken else -1)))
    return [lost, table]
```

### Tests
```python
solve(1,[[0,1],[4,0],[0,1],[4,0]]) == [8,[1]]
solve(2,[[0,1],[4,0],[0,1],[4,0]]) == [2,[3,0]]
solve(1,[[16,1],[16,1],[16,1],[16,0],[16,1],[16,1],[16,1],[16,0]]) == [6,[2]]
solve(3,[]) == [0,[1,1,1]]
solve(3,[[8,0],[20,0],[32,1],[44,1]]) == [4,[1,1,2]]
solve(4,[[0,1],[16,0],[32,1],[48,0],[4,0],[20,1]])
```

### Hints
- Take the prediction from the old state. The PC identifies a word after dividing by four.

### Editorial
Alternating opposite branches can move a shared entry between 1 and 2, producing a miss on every access. Separating the entries allows both branches to train. Clamping preserves confidence at the limits. A two-bit wrapping increment would turn strong taken into strong not-taken.

# 7 · Build and defend your CPU
Implement the CPU in SystemVerilog, find a failure by injecting a fault and present measured evidence.

## Project 1 · Bring up the integer core
id: cpu_project
minutes: 40
summary: Compile the starter and implement R-type decode and execution.
concepts: SystemVerilog, Verilator, simulation

[Download the RISC-V CPU project](/static/rv32-lab.zip). Extract the archive and open a terminal in `rv32-lab`. You own **cpu.sv**. Keep the supplied ports and the testbench contract. All milestones modify the same processor. The complete design under `solution/` is available for comparison after an attempt.

Use Python 3.10 or later with Verilator 5, make and a C++ compiler on Linux, WSL or macOS. The Python model runs independently if you are still setting up [Verilator](https://verilator.org/guide/latest/install.html).

```sh
python3 lab.py --model --case alu
verilator --version
python3 lab.py --stage 0
python3 lab.py --stage 1
```

The starter handles ADDI and straight-line movement. The smoke test stops when the sentinel word retires, even before you implement its jump. Stage 1 should fail on the first unsupported arithmetic instruction. Save that failure. The harness recompiles automatically in a temporary directory on every invocation.

#### Read the state before editing

In `cpu.sv`, d, x, m and w are the four stage registers after IF, ID, EX and MEM. The combinational blocks produce dec, ex and wb. The single rising-edge block advances the pipeline. A packed struct carries the PC and word through every stage. Keep those fields with the data or the checker will attribute a correct value to the wrong instruction.

1. Search for both `TODO LAB 1` markers. For opcode 0x33 select ADD, SUB, AND_, XOR_ and SLT. Use a case on the ten-bit concatenation `{i[31:25], i[14:12]}`. Keep the existing safe defaults for unsupported values.
2. Add execute cases for all five results. Use a and b as the selected sources. Use explicit signed comparison and extend its one-bit result. Combinational assignments use `=`. Registers in the edge block use `<=`.
3. Trace −9 and 5 by hand. Expect −4, −14, 5, −14 and 1 in x3 through x7 respectively. Check the two bitwise results in hex before rerunning the test.
4. Run `python3 lab.py --case alu --trace`, then stage 1. The two no-ops after operand setup isolate arithmetic from forwarding.

**Checkpoint** · Save the first failing retirement and the corrected line. Explain how the two no-ops and WB-to-ID write-through make this test independent of EX forwarding.

## Wire the subtraction decoder
id: sub_decode
minutes: 5
difficulty: medium
summary: Choose the SystemVerilog field slices and exact discriminator.
concepts: SystemVerilog, SUB, funct7

Fill in the missing decimal slice bounds and three hexadecimal digits. SUB has funct7 = 0x20 and funct3 = 0.

### Blanks
```verilog
case ({i[31: [[25]] ], i[ [[14]] :12]})
    10'h[[100]]: dec.op = SUB;
    default: dec.op = INVALID;
endcase
```

### Hints
- The three low bits of this selector are funct3.

### Explanation
Seven bits for funct7 followed by three bits for funct3 give ten bits total. Shifting 0x20 left by three yields 0x100.

## Project 2 · Make dependent loads and stores work
id: memory_project
minutes: 55
summary: Complete the bypasses, memory path and load-use interlock.
concepts: RTL, bypass mux, memory port, pipeline control

Complete `TODO LAB 2` in the same file. The function `bypass(r,saved)` is called twice. Check x0, then matching valid m with a ready result, then an actual register write in w. Return saved if neither applies. The MEM load case depends on your interlock in the next milestone. The existing `read_reg` already handles WB colliding with ID.

```sh
python3 lab.py --case forward --trace
python3 lab.py --stage 2
```

Verify x1 = 1, then 3, x2 = 6 and x3 = 3. If x2 = 2, inspect the winner when MEM and WB have the same tag. If only one source gets bypassed, the two operands of the ADD disagree.

#### Wire the memory path

At `TODO LAB 3` use funct3 = 2 for word loads and stores. The starter defaults to I format. Replace the immediate for SW with a sign-extended S field, mark rs2 live and clear rd. Compute a + immediate in EX. The skeleton already captures forwarded b as store data. In MEM replace the value going to WB on a load. Keep the actual byte address visible at the port.

Implement the stall test you wrote in Python. A positive match holds PC and d. Insert an invalid next x, while m and w advance unconditionally. Leaving a clocked signal unassigned in that branch retains its old value. This is different from an incompletely assigned combinational block, which can infer a latch.

```sh
python3 lab.py --case memory --trace
python3 lab.py --case aliases --trace
python3 lab.py --stage 3
```

| Test | Cycles | Stalls | What to inspect |
|---|---|---|---|
| memory | 13 | 2 | Byte 4 receives 41 and byte 8 receives 42 |
| aliases | 10 | 0 | Load to x0 still reads and immediate 5 causes no hold |

**Checkpoint** · Annotate the first store’s address source and data source. Point out the edge on which the load changes stages while its consumer stays in ID. If your simulation times out, check whether you held the load in EX.

## Diagnose a paired failure
id: diagnose_store
minutes: 6
difficulty: hard
summary: Localize a data corruption using port events and timing.
concepts: debugging, forwarding, stores

The memory case shows the two expected stalls. The first load retires with x2 = 41. The first store drives the correct address 4 with data 0. The next load then returns 0. Which change best targets the earliest observed corruption?

### Choices
- [ ] Replace the S immediate with an I immediate.
- [x] Capture the forwarded rs2 value for the store instead of the saved ID value.
- [ ] Disable load-use stalls when the consumer is SW.
- [ ] Subtract four from the load address.

### Hints
- Separate the address input of the RAM from its data input.

### Explanation
The first incorrect observation is the store value. The stall creates the opportunity for WB forwarding but the stale operand may already have been sampled in ID. Passing the selected b into the store field uses the available value.

## Project 3 · Close the loop and call a function
id: control_project
minutes: 55
summary: Implement redirects, kill younger work and run directed and generated workloads.
concepts: RTL, branches, jumps, differential testing

Complete every `TODO LAB 4`. Reuse the immediate generator exercise. B and J forms already reconstruct a **byte** displacement including the low zero. A second shift doubles all jump distances.

- **Decode** · Both branch sources are live and rd is zero. JAL reads neither register. JALR uses rs1. Preserve rd for both links.
- **Execute** · Compare the forwarded values. The starter computes a PC-relative target from x.f.pc. Override it for JALR using the old, forwarded base. Save x.f.pc + 4 in the jump result. Qualify every redirect with validity.
- **Edge** · On redirect install the new PC and invalidate d and x. Leave the transfers into m and w intact. A branch that falls through costs no extra slot.

```sh
python3 lab.py --case kill --trace
python3 lab.py --case call --trace
python3 lab.py --case same_rd --trace
python3 lab.py --case negative_jump --trace
python3 lab.py --stage 4
python3 lab.py
```

The kill case retires five instructions in 12 cycles with one stall and **zero stores**. The call case retires at decimal PCs 0, 12, 16, 4, 8. In same_rd, x1 first receives 17, then 8, and x2 becomes 16. The negative jump exercises a backward J displacement independently of the loop’s B format.

Stage 5 adds eight deterministic programs with 80 operations each plus the sentinel. They stress arithmetic and memory interactions. Their straight-line generation leaves control-flow coverage to the directed tests. Passing all 19 programs is a baseline. Add a twentieth program of your own inside `programs()` in lab.py.

#### A useful boundary test

```python
    yield 5, "last_word", [
        ("addi", 1, 0, 1020), ("addi", 2, 0, -1),
        ("sw", 2, 1, 0), ("lw", 3, 1, 0),
        ("slt", 4, 3, 0), STOP
    ], []
```

Predict the store and x4 before running `python3 lab.py --case last_word --trace`. The value at the last word is 0xffffffff and the signed comparison produces 1. Adapt the example to stress a different dependency. Avoid hard-coding test results in the design.

## Which test kills the mutant?
id: coverage
minutes: 7
difficulty: hard
summary: Find a program that distinguishes correct and faulty JALR behavior.
concepts: mutation testing, JALR, aliasing

A faulty JALR clears bit 0 of the **base before addition** and never clears it afterward. A second faulty version writes the link before reading rs1. Which one test distinguishes the correct implementation from both faults? Assume PC = 4, x1 = 17, x2 = 16. The harness detects misaligned fetches.

### Choices
- [ ] `jalr x0,0(x2)`
- [ ] `jalr x1,0(x1)`
- [x] `jalr x1,3(x1)`
- [ ] `jalr x2,4(x1)`

### Hints
- Choose an odd base and an odd immediate. Make the link destination overlap the source.

### Explanation
Correct execution computes (17 + 3) rounded down to an even address, or 20. Clearing the base first gives 19. Using the new link as the base gives (8 + 3) with bit zero cleared, or 10. The faulty targets both violate the project’s four-byte alignment.

## Project 4 · Present a CPU design review
id: design_review
minutes: 35
summary: Demonstrate correctness, measure speedup and identify the next architectural constraint.
concepts: verification plan, benchmarking, GPU architecture

Treat your CPU as a component another engineer will integrate. Package the edited core, your extra program, reproducible commands and a short review. Save logs from your own implementation. The `--reference` option is useful when localizing a disagreement.

```sh
python3 lab.py --case sum --trace
python3 lab.py --case scheduled --trace
python3 lab.py --reference --case sum --trace
```

In both runs verify three reads at byte addresses 0, 4 and 8, one store of 8 to byte 12 and 15 retired instructions. For the original order locate stalls 4, 11 and 18 and branch redirects 8 and 15. The redirect at 24 belongs to the stop jump. Reconcile those observations with 26 cycles. Explain why the reordered program still stores 8 in 23 cycles despite a different instruction trace.

#### Break it on purpose

Save a working copy. Reverse MEM and WB priority, run `forward` and collect the first disagreement. Reduce the program while preserving the failure. Two successive writes to x1 followed by an ADD reading x1 twice are enough. Restore priority, rerun and retain both traces. Repeat with a fault of your choice. If all tests pass with the fault present, design a distinguishing input and record the gap.

#### Review rubric · 100 points

| Evidence | Points | Acceptance criterion |
|---|---|---|
| Implementation | 30 | All 12 operations work, x0 holds and the 19 supplied programs pass |
| Timing | 20 | Annotated cycles show a bypass, a hold, a bubble and both younger slots killed |
| Verification | 25 | An extra directed test and two failing mutations each have a first divergence and a passing repair |
| Performance | 15 | Correct event counts, CPI, speedup and clock-period break-even analysis |
| Limits | 10 | Explain memory assumptions and identify one new failure mode under variable latency |

The Python exercises are automatically graded. Use this rubric to assess the local hardware project. Simulation verifies the cases you ran. It does not establish timing closure or full RV32I compliance.

#### From one processor to many lanes

Imagine 16 lanes issuing the same load with different addresses. Our memory offers one word per cycle, so 16 distinct words require at least 16 service cycles on that port. Replicating arithmetic alone leaves lanes waiting. Sketch how a stalled memory stage would hold upstream state and prevent a store from firing twice. Then consider a branch taken by only five lanes. A single global flush cannot represent both paths. You will need a way to remember which lanes may update state on each path.

Keep the CPU as a reference for the memory systems and GPU architecture stages of the [GPU design program](#/gyms/gpu-design).
