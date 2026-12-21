---
id: computer-architecture
title: Computer Architecture
publish: upload
langs: python
gpu: false
order: 2.0
prerequisites: digital-design
next: memory-systems
---

Follow one program from a Python loop to a working five-stage RISC-V CPU. Learn to read assembly, design a datapath and explain every cycle. Build and test a processor that implements 12 instructions from the RV32I base instruction set in SystemVerilog.

- [RISC-V International · RV32I v2.1](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html): Check the instruction layouts, immediate variants, arithmetic and control transfers.
- [Brown University · Building a pipelined CPU](https://cs.brown.edu/courses/csci1952y/2024/notes/pipelined_cpu.html): Compare the stage boundaries, bypasses and branch penalty with our EX-stage redirect.
- [Computation Structures · Performance](https://computationstructures.org/notes/performance/notes.html): Connect latency, throughput and clock period.
- [Verilator · Building a simulation](https://verilator.org/guide/latest/example_binary.html): Understand the build command used by the hardware project.

# 1 · The machine a program sees
Trace a loop in architectural time, then define exactly what the hardware must preserve.

## How does a CPU add three numbers?
id: first_loop
minutes: 14
summary: Read your first three instructions and distinguish a value, a register and an address.
concepts: RISC-V, registers, instruction, program counter

<img class="gd-lesson-art" src="/static/rv32-core.webp" alt="Illustration of a CPU die connected to its ceramic package by gold bond wires.">

Imagine a sensor has recorded three changes in temperature. The readings are **3, −2 and 7**. Your job is to build a processor that can read them, compute the net change and leave the answer where another device can find it.

You can solve the arithmetic in your head. The interesting question is how to make the same pieces of hardware do the right thing on every pass through a loop.

```python
samples = [3, -2, 7]
total = 0
for sample in samples:
    total = total + sample
```

Cover the last line and think about the second pass. Where did the first 3 go while you were getting −2? You had to keep it somewhere. That need for a small piece of memory is our starting point.

#### What you’ll build

In the first two units you’ll act as the processor, then learn to read the bits that tell it what to do. In units 3 and 4 you’ll draw the circuits and let several instructions share them at once. Units 5 and 6 ask whether the answer is trustworthy and how fast you can get it. In unit 7 you’ll implement the design in SystemVerilog, a language for describing hardware.

You’ll use Python loops, lists and integer arithmetic. We’ll explain the bit operations when we need them. You can work through the lessons with pencil and paper. Open the diagrams to check predictions. Each **Try it** has a worked answer. Practice adds graded problems. You only need a hardware simulator for the final project.

#### Where does a value live?

A **register** holds a value inside the CPU until an instruction replaces it. Our CPU has 32 integer registers named x0 through x31. Each holds 32 bits, enough for one **word** in this machine. We start them all at zero. One register is special. x0 always reads as zero, even after a write.

**Data memory** holds the samples. Each numbered location, or address, identifies one byte of eight bits. A word takes four consecutive bytes. That’s why the first three samples begin at 0, 4 and 8. We reserve the next word for the answer.

| Byte address | Initial contents | Role |
|---|---|---|
| 0 | 3 | First reading |
| 4 | −2 | Second reading |
| 8 | 7 | Third reading |
| 12 | 0 | Space for the result |

We’ll use x1 for the address of the current sample, x2 for the address just beyond the input, x3 for the running total and x4 for the sample itself. These are choices made by the programmer. The hardware has no built-in idea of a temperature or a total.

#### Read three instructions

An **instruction** is a single command to the CPU. **Assembly** is a way of writing those commands with short names. Read the operation first. For these three instructions the destination register comes next, followed by the inputs.

1. `addi x2,x0,12` adds the number 12 to the zero in x0 and writes 12 into x2. The final “i” means **immediate**, a number carried inside the instruction.
2. `lw x4,0(x1)` means **load word**. Add the offset 0 to the address in x1. Read the word there and copy it into x4. Since x1 holds 0, the word is 3.
3. `add x3,x3,x4` reads the old x3 and x4, adds them and writes back to x3. It’s the hardware version of `total = total + sample`.

A separate register called the **program counter** (PC) holds the address of the instruction to run. In this project instructions have their own memory. Each instruction also takes four bytes. The first three are at PC 0, 4 and 8. When the CPU reads the instruction at PC 4 it can use that instruction to read **data** at address 0.

#### Take the first three steps

Follow one instruction through the picture. **Decode** identifies the command. **Read** gets the register inputs. **Execute** does the arithmetic. **Memory** reads or writes data when requested, and **Writeback** saves a result in a register. The label RAM stands for random-access memory. A label such as `@4` means “the word starting at byte 4.” We’ll build these pieces one by one.

The diagram starts just after the load. Press **Reset** to see the first instruction’s result. Follow the arrows from PC through the operation to the changed register. The bottom row shows data memory. Press **Step** twice. For now, stop at instruction 3.

```widget
rv-core step=2
```

**Try it** · After instruction 3, x3 and x4 both hold 3. Why keep both registers? What would happen if the next load wrote into x3 instead?

<details class="cpu-check"><summary>Show the reasoning</summary>

x3 remembers the sum while x4 is free to receive the next reading. Loading −2 into x3 would destroy the running total. With separate registers we can keep 3 in x3, put −2 in x4 and add them to get 1.

</details>

We can add one sample. To process the rest we need to change the data address and make the PC revisit an earlier instruction. Those are two different updates.

## Turn the three instructions into a loop
id: sum_program
minutes: 14
summary: Translate a loop into assembly, trace it by hand and justify the stopping condition.
concepts: assembly, branch, address, loop invariant

At the end of the first addition, x1 still points to byte 0. If we simply repeated the load and add now, we’d count 3 twice. We need a rule that moves the pointer exactly once for every sample we add.

#### Make the hidden work explicit

Think of the input as a little table keyed by byte address. The following Python code does the bookkeeping that a `for` loop normally hides.

```python
memory = {0: 3, 4: -2, 8: 7, 12: 0}
pointer, end, total = 0, 12, 0
while pointer != end:
    sample = memory[pointer]
    total += sample
    pointer += 4
memory[end] = total
```

Now map `pointer` to x1, `end` to x2, `total` to x3 and `sample` to x4. The machine begins with x1 and x3 clear. Because we know there is at least one sample, we can put the test at the bottom of the loop. That decision will matter if we ever allow an empty input.

| PC | Instruction | How to read it |
|---|---|---|
| 0 | `addi x2,x0,12` | Set the end address |
| 4 | `lw x4,0(x1)` | Copy the current sample into x4 |
| 8 | `add x3,x3,x4` | Include that sample in the total |
| 12 | `addi x1,x1,4` | Advance the pointer one word |
| 16 | `bne x1,x2,-12` | Go back if the pointer differs from the end |
| 20 | `sw x3,12(x0)` | Copy the total into data memory at 0 + 12 |
| 24 | `jal x0,0` | Jump back to this instruction |

**BNE** means branch if not equal. A **taken** branch replaces the usual next PC with a target. Its offset is relative to the branch’s own address, so the target is 16 − 12 = 4. If the values agree we **fall through** to 16 + 4 = 20.

**SW** means store word. Its first register supplies the data to write. Compare it with LW, where that register receives data. The final jump loops in place. Our testbench, the program that drives and observes the simulated hardware, ends its measurement when that jump first completes.

#### Make a trace before looking at the answer

A **trace** is a list of observations in order. On paper make a row each time BNE runs. Start with the two rows below. Then use the diagram to check the last row, pausing at instruction 13 before you select **Store**.

```widget
rv-core step=5
```

| Pass | Sample x4 | Total x3 | New x1 | Next PC |
|---|---|---|---|---|
| 1 | 3 | 3 | 4 | 4 |
| 2 | −2 | 1 | 8 | 4 |
| 3 | ? | ? | ? | ? |

**Try it** · Complete the last row. How many instructions have finished by the time the final jump completes?

<details class="cpu-check"><summary>Show the reasoning</summary>

The last load gives 7. The total becomes 1 + 7 = 8 and the pointer reaches 12. BNE sees equal values, so PC becomes 20. The store and jump follow. Count one setup instruction, four body instructions on each of three passes, then two final instructions. That gives 1 + 4 × 3 + 2 = **15**. Only seven different words occupy instruction memory.

</details>

#### Why the loop works

Just before each load, x3 contains the sum of every sample **before** the address in x1. This statement, called a **loop invariant**, is true initially because there are no samples before byte 0. Adding the current value and moving the pointer one word restores it. When x1 reaches 12, the total covers the entire input.

If the length could be zero, the Python loop would skip its body. The assembly would still read once. A comparison before the first load could send that case straight to the store. Even then the output location would have to be chosen consistently with the input length.

We’ve described what should happen, including the order of the writes. Next we’ll turn that description into a contract that two very different processors can both satisfy.

## Which details belong to the ISA?
id: contract
minutes: 11
summary: Separate observable instruction semantics from implementation and testbench choices.
concepts: ISA, microarchitecture, retirement

Suppose you built one CPU that finishes each instruction before starting the next. A teammate built another that starts reading the next instruction while the current one adds. Can both run the same seven words? To answer, agree on what the program can observe.

#### Specify one step

An **instruction set architecture** (ISA) defines the instructions a program can use and their effects. RISC-V is the ISA family we’ll use. RV32I is its 32-bit base integer instruction set. Our project implements twelve operations from that set.

The **architectural state** in our model consists of the PC, the register values and data memory. To describe a step, take a snapshot of this state, read the inputs, calculate changes and apply them together. Everything you leave out must stay the same.

Consider the second visit to PC 8, where the machine executes `add x3,x3,x4`.

| State | Before | After |
|---|---|---|
| PC | 8 | 12 |
| x3 | 3 | 1 |
| x4 | −2 | −2 |
| x1 | 4 | 4 |
| Data memory | 3, −2, 7, 0 | 3, −2, 7, 0 |

This small table is an executable idea. A **reference interpreter** is a program that repeats this rule for every instruction. Later we’ll write one and compare its steps with a simulated circuit.

#### Decide what we can change

The internal arrangement of adders, registers and control logic is the **microarchitecture**. Changing it can change how many clock cycles the work takes. Both implementations must still preserve the specified sequence of effects.

| Who decides? | Example |
|---|---|
| The RV32I specification | x0 reads as zero. ADD keeps the low 32 bits. |
| Our project | Reset clears the registers. Program and data memories are separate. |
| The CPU designer | Work overlaps in five stages. The branch decision happens in the third. |
| The testbench author | End the test on the first completed self-jump. |

Our twelve instructions cover arithmetic and bit operations (ADD, SUB, AND, XOR, SLT, ADDI), memory (LW, SW), comparisons that change the PC (BEQ, BNE), and jumps (JAL, JALR). We’ll introduce each as we need it. Use the [RV32I reference](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) to explore the full set.

For this project we supply legal instructions and valid, four-byte-aligned addresses. The testbench reports bad accesses. We leave out exception handling, privilege, interrupts, caches, compressed instructions and variable memory delays.

#### What should we measure?

Count an instruction as **retired** when it finishes at the final stage of our CPU. A branch counts even when it falls through. We’ll record the original PC, instruction bits and any register update. We’ll also observe memory accesses separately because a store reaches the data port one stage earlier.

**Try it** · Machine A stores 8 once. Machine B also stores 3 and 1 at the same output address on its first two passes, then stores 8. What observation distinguishes them?

<details class="cpu-check"><summary>Show the reasoning</summary>

Their final memory contents match. A log of writes shows one transaction for A and three for B. If the address belonged to a display, someone might see two unintended readings. We’ll use this example when we discard work after a branch.

</details>

One detail is still missing from our snapshot. We wrote −2 as a familiar integer. The physical register holds 32 bits. How can those bits make an addition smaller?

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

The leftmost bit of a signed word tells us whether the value is negative. The easiest way to see how the other bits work is to build a smaller machine.

#### Try it with four bits

Four bits give 16 patterns. Start at `0000` and subtract one. Borrowing across the low four positions leaves `1111`. Add one back and the low four bits return to `0000`. This is why the same circuit can treat `1111` as 15 for unsigned arithmetic or as −1 for signed arithmetic.

For the sensor’s second sample, write 2 as `0010`. Invert the four bits to get `1101` and add one to get `1110`. That is −2 in **two’s complement**. Add `0011` for 3. The five-bit result is `10001`. Keeping four bits gives `0001`, exactly the total from the second pass.

#### Scale up to a word

We write long patterns in hexadecimal. Each digit represents four bits. After 9 come A through F, with F equal to 15. The prefix `0x` introduces a hexadecimal number. Repeating the sign bit on the left turns `1110` into `0xfffffffe`, the same −2 in 32 bits. This is **sign extension**. Padding on the left with zeros would give +14.

For a pattern u in [0, 2³²), its signed interpretation is u when bit 31 is clear and u − 2³² otherwise. Addition and subtraction give the same low 32 bits under either interpretation. In Python, use `result & 0xffffffff` to keep the low 32 bits. The mask has a one in each of those positions and zero everywhere above them.

Try `0x7fffffff + 1`. The hardware result is `0x80000000`. The mathematical signed sum exceeds the positive range, yet ADD writes the low word. An application that needs overflow detection must test for it.

#### A tempting comparator fails

Let A = −2³¹ and B = 1. Subtracting gives −2147483649, whose low word is `0x7fffffff`. A sign-only comparator concludes that A is greater or equal. The subtraction overflowed.

When signs differ, the negative operand is smaller. When signs agree, unsigned order within that half of the range works. Flipping bit 31 on both words exchanges the two halves and preserves order within each. That gives an unsigned implementation of signed less-than. In SystemVerilog, `$signed(a) < $signed(b)` treats both operands as signed. To store the one-bit answer in a register, put 31 zero bits on its left.

For branch if equal (BEQ) and branch if not equal (BNE), just compare the words. Equal patterns represent equal values under either interpretation.

#### Put the operations in one circuit

An **arithmetic logic unit** (ALU) computes a value selected by a control signal. ADD and SUB do arithmetic. AND keeps a one only where both inputs have a one. XOR sets a one wherever the bits differ. For `1100` and `1010`, AND gives `1000` and XOR gives `0110`. SLT means **set less than**. It produces a whole word containing 1 for a true signed comparison and 0 otherwise.

**Try it** · With four-bit inputs 1110 and 0011, what do ADD, XOR and signed SLT produce?

<details class="cpu-check"><summary>Show the reasoning</summary>

ADD wraps to `0001`. XOR differs at the first, second and fourth positions from the left, giving `1101`. Signed SLT compares −2 with +3 and emits `0001`. The first and third operations happened to give the same bits for very different reasons.

</details>

We can now decide what the ALU should do if someone tells us the operation. In the next unit the CPU has to discover that operation from the instruction bits.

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
Translate the loop into machine words and reconstruct the numbers hidden inside those words.

## Find the registers before you know the operation
id: formats
minutes: 12
summary: Trace fixed register fields and reconstruct signed I, S, B and J values.
concepts: instruction decoding, immediates, sign extension

Our loop contains `add x3,x3,x4`. An **assembler** translates that text into the 32-bit word `0x004181b3`. The CPU’s **decoder** goes the other way. It turns groups of bits into register numbers and signals that control the ALU. Let’s unpack the word without consulting a table of thousands of instructions.

#### Cut one word into fields

Number the bits from 0 on the right through 31 on the left. The notation `[11:7]` means bits 11, 10, 9, 8 and 7, including both ends. Five bits can select any of 32 registers. For an operation with two register inputs, called **R format**, line up the fields like this.

```text
31     25 24 20 19 15 14 12 11  7 6     0
0000000   00100 00011  000  00011 0110011
funct7     rs2   rs1    f3    rd   opcode
```

Read the bottom row from the right. The **opcode** `0110011` (0x33) selects the register arithmetic group. The **destination** rd is 3. The two **source** registers rs1 and rs2 are 3 and 4. The function fields funct3 and funct7 refine the group. Both are zero, which selects ADD. Changing funct7 alone to `0100000` selects SUB without changing any register number.

#### Extract a field in Python

A right shift moves the bottom of a field to bit zero. A bitwise AND with a row of ones keeps just the field we want. For width w, that row is `(1 << w) - 1`. Try these expressions with the same word.

```python
word = 0x004181b3
opcode = word & 0x7f       # seven low bits, 51 decimal
rd = (word >> 7) & 31      # five bits, 3
rs1 = (word >> 15) & 31    # 3
rs2 = (word >> 20) & 31    # 4
```

The shifts describe fixed wire selections in the decoder. Each register read port is a circuit that takes a register number and returns its stored value.

The **register file**, the bank of 32 registers, can start looking up rs1 and rs2 before the opcode check finishes. Control decides which reads matter. For `addi x6,x0,5` the supposed second source field looks like x5. Its bits belong to the constant.

| Format | Opcode in hex | Operation selection |
|---|---|---|
| R | 33 | funct3 0 gives ADD with funct7 0 or SUB with funct7 0x20. With funct7 0 use 2 for SLT, 4 for XOR, 7 for AND |
| I | 13, 03, 67 | ADDI with funct3 0, LW with 2, JALR with 0 |
| S | 23 | SW with funct3 2 |
| B | 63 | BEQ with funct3 0 or BNE with 1 |
| J | 6f | JAL |

#### Where can we fit a constant?

An ADDI instruction needs one register input and a number. Reuse the space that R format gives to rs2 and funct7. The result is the contiguous 12-bit **I format** immediate.

A store needs both source registers, one for the address and one for the word. It has no register destination, so **S format** splits its constant across the old funct7 and rd positions. Try storing at offset 36. In 12 bits that is `0000001 00100`. Joining the top seven bits and the bottom five gives `(1 << 5) + 4 = 36`.

Branches (B) and direct jumps (J) also carry a distance. Keep this wiring table for the rest of the project.

Here `i` is the instruction. Concatenate the listed slices in order. A trailing zero is a literal bit. For a width w, subtract 2ʷ when the top reconstructed bit is one.

| Format | Immediate from most to least significant | Width |
|---|---|---|
| I | i[31:20] | 12 |
| S | i[31:25], i[11:7] | 12 |
| B | i[31], i[7], i[30:25], i[11:8], 0 | 13 |
| J | i[31], i[19:12], i[20], i[30:21], 0 | 21 |

For `sw x3,12(x0)`, bits [11:7] are 12. An unconditional write enable would silently corrupt x12. For `lw x4,-4(x1)` the upper field 0xffc sign-extends to 0xfffffffc. An x1 of 8 selects byte 4.

The [immediate layouts](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) keep the sign at bit 31 and share wiring across formats. The B and J forms encode even byte distances. That encoding granularity and the alignment of this core are different constraints.

**Try it** · Decode 0x00c00113, the first word of the sum program. Which value enters the register file?

<details class="cpu-check"><summary>Show the reasoning</summary>

The low seven bits give 0x13. funct3 is zero, so this is ADDI. Bits [11:7] select x2 and bits [19:15] select x0. Shifting the word right by 20 gives 12. We have reconstructed `addi x2,x0,12`, so x2 receives 12. Treating bits [24:20] as a register would incorrectly introduce a dependency on x12.

</details>

Next we’ll reconstruct the most easily misplaced wire in the loop, the bit that allows its branch to go backward.

## Route a backward branch
id: branch_bits
minutes: 8
summary: Move a branch target and watch the noncontiguous sign and offset fields.
concepts: B format, alignment, target calculation

The pointer is 4 and the limit is 12. BNE at PC 16 therefore needs to fetch the instruction at PC 4. Compute the displacement from the address of the branch itself. Using 20, the address of the following instruction, would send the CPU four bytes too far back.

#### Encode the distance by hand

1. Subtract 16 from 4 to obtain −12. In 13-bit two’s complement this is 8192 − 12 = 8180.
2. Write the pattern as `1 1 111111 1010 0`. The groups are bits 12, 11, 10 through 5, 4 through 1 and 0.
3. The distance is even, so bit 0 is known. A decoder can wire it directly to zero. The other four groups are scattered around the two register numbers and the function field.
4. Read the diagram from bottom to top to assemble the instruction. Read from top to bottom to decode it. The gray fields at the top select BNE and x1, x2. They stay fixed when you change the offset.

```widget
rv-fields offset=-12
```

Follow the violet wire from instruction bit 7. Select **Bit 11** to see it switch on independently of the sign. **Bit 1** makes a legal encoding whose taken target is byte 18. A core using only four-byte instructions cannot fetch there under this project’s rules. A real RV32I implementation would raise an instruction-address-misaligned exception on a taken branch to that address.

**Loop** restores `0xfe209ae3`. In this word the sign and bit 11 are both one. A decoder that swaps them can pass the loop. Add positive 2048 and negative 4096 cases to separate the wires. The full representable range is −4096 through 4094 in steps of two. Our project assembler accepts only multiples of four.

**Try it** · Imagine a decoder that mistakenly uses instruction bit 7 as the sign and bit 31 as offset bit 11. What displacement does it produce when you select Bit 11?

<details class="cpu-check"><summary>Show the reasoning</summary>

The intended +2048 sets bit 11 and clears bit 12. Swapping them produces a 13-bit pattern whose only one is the sign bit. That is −4096. Both outputs are divisible by four, so an alignment test alone would miss this fault.

</details>

To build the reverse mapping in software, mask a field, shift it into its destination and combine disjoint fields with bitwise OR. For instance `((offset >> 11) & 1) << 7` puts distance bit 11 into instruction bit 7. The hardware will need the inverse of that wiring.

## Assemble a branch with range checks
id: assemble_bne
minutes: 18
difficulty: hard
summary: Convert an absolute target into a checked 32-bit instruction word.
concepts: assembler, B format, alignment

You’re building the small part of an assembler that turns a loop label into a jump distance. Start with a forward jump from byte 8 to 20. The distance is 12. Only bits 3 and 2 are set, so the contribution from the immediate to the word is `0x00000600`. The other fields still need to be filled.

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

Return the signed byte immediate of any valid ADDI, LW, JALR, SW, BEQ, BNE or JAL word in the project. Return 0 for R format. Use the opcode to choose wiring. For a quick reference, `word & 127` gives the opcode. Codes 0x13, 0x03 and 0x67 use I, 0x23 uses S, 0x63 uses B, 0x6f uses J and 0x33 uses R. Reconstruct the signed field before any address addition. Accept the full encoded ranges including even offsets that would fail a taken-target alignment check. The input is an unsigned 32-bit integer.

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

A store reads the value to write and the base address. A branch compares two register values. A direct jump (JAL) takes its target from the PC and an offset, while a register jump (JALR) reads a base register. Both jumps can save a return address in a destination register.

The decoder must mark which register values an instruction actually reads. Suppose `lw x5,0(x1)` is still fetching its result. The next instruction must wait one cycle if it needs that new value. We call that wait a **stall**. Which instructions read x5 and therefore need the wait? Select all that apply.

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

The decoder can now say “read x1, add zero and put the loaded word into x4.” What connects those actions? The **datapath** is the network of registers, wires, memories and arithmetic circuits that carries out an instruction. **Control** chooses what each part does.

Start with a simple machine that completes one instruction per clock cycle. A **clock edge** is the instant at which a register takes its new value. Between edges, the old values travel through logic and the outputs settle. The next edge records the results. The period of the clock must be long enough for the slowest required result to settle.

#### Build the load, then reuse its parts

Follow `lw x4,0(x1)` on pass two. At the start of the cycle PC is 4 and x1 holds 4.

1. Instruction memory returns `0x0000a203`. The opcode selects a load. The decoder asks for x1 and expands the immediate to 0.
2. The register file supplies 4. The ALU computes the effective address 4 + 0.
3. Data memory returns the word at byte 4. It is `0xfffffffe`, or −2.
4. The next edge writes that word to x4 and advances PC to 8. The clocked register holding x1 keeps its old value.

At PC 8 the ADD needs the ALU again. It needs x4 as the second ALU input instead of the immediate. A **multiplexer**, or mux, is a switch controlled by a signal. Here it chooses between those two inputs. Another mux selects the value written into the register file. A separate write enable decides whether to change a register at all.

#### Turn the paths into control decisions

In this table BEQ tests equality, BNE tests inequality, and the two jump instructions save a return address in rd. JAL jumps relative to the PC. JALR jumps relative to a register. We’ll trace both after the memory unit.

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

Suppose the PC takes 30 ps to launch, instruction memory takes 180 ps, register read takes 90 ps, parallel decode and immediate generation take 70 ps, operand selection takes 25 ps, addition takes 110 ps, RAM takes 200 ps, final selection takes 25 ps and setup takes 20 ps. The unit ps means picoseconds, or trillionths of a second. Launch is the time until the old register’s output is ready. Setup is the time the next register’s input must be stable before the edge.

The load path needs **680 ps**. The calculation is `30 + 180 + max(90,70) + 25 + 110 + 200 + 25 + 20`. Add the larger of 90 and 70 because those activities overlap. A shorter ALU instruction still waits for the same edge. The calculation assumes the other paths are shorter and excludes skew and routing margins.

**Try it** · A broken writeback mux always selects the ALU result. During the second load, what goes into x4, and what total will the next ADD produce if x3 was 3?

<details class="cpu-check"><summary>Show the reasoning</summary>

The ALU computed byte address 4. The correct data was −2. With the broken mux x4 receives 4, and the next ADD computes 7 instead of 1. A test where the word equals its address could conceal this bug.

</details>

We used the address 4 to select the second word. Let’s build the part of memory that makes that conversion precise.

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

Our random-access memory (RAM) has 256 entries of 32 bits. Each entry stores four bytes, for 1024 bytes in total. Software addresses bytes. Word index 2 covers bytes 8 through 11. In a little-endian byte view, the 32-bit pattern `0xfffffffe` appears at successive addresses as FE FF FF FF. The kit initializes **whole words** in hex, so the file line reads `fffffffe`.

#### Rebuild one word from bytes

Use a value whose bytes are all different. Storing `0x12345678` at byte 8 leaves the following four entries in a byte-by-byte view.

| Address | Byte | Contribution when loading |
|---|---|---|
| 8 | 0x78 | 0x00000078 |
| 9 | 0x56 | 0x00005600 |
| 10 | 0x34 | 0x00340000 |
| 11 | 0x12 | 0x12000000 |

Shift each byte left by eight times its position and combine the four contributions with OR. The first byte has the smallest weight. That is the meaning of **little-endian**. The word-wide RAM used in our simulation performs the whole transfer in one access.

#### Address checks have an order

1. Add a sign-extended byte offset to the base. Keep the low 32 bits.
2. Require the bottom two bits to be zero and all bits above bit 9 to be zero. The last legal word starts at 1020.
3. Extract [9:2] to select the word. Check before slicing or address 1024 will silently alias word zero.

The RTL exposes the whole byte address. Its testbench enforces alignment and range. A load into x0 still performs the read even though its result disappears. For stores, forward the value for rs2 just as carefully as the base for rs1. A correct address with stale data can hide for many instructions.

**Try it** · x1 holds 1020. A store uses offset 4. If the designer uses only address bits [9:2] without checking the whole address, what gets overwritten?

<details class="cpu-check"><summary>Show the reasoning</summary>

The byte address becomes 1024, a one in bit 10 followed by ten zeros. Selecting [9:2] gives index zero. The first sample would be overwritten. The harness checks the full address and reports an error before allowing that store.

</details>

There’s another place where we add an offset to an address. A jump can compute its destination from a register, and sometimes it also needs to write that very register.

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

Suppose we want to reuse the same short calculation from two places. We can put its instructions in one place, jump there and let the code jump back. The reusable code is a **subroutine**. Each caller has a different next instruction, so the CPU must remember which address to return to. We call that saved address the **link**.

A jump has two outputs. **Where to fetch** and **where to return** are separate questions. JAL means **jump and link**. It adds a signed byte displacement to its own PC and writes PC + 4 to rd. JALR, the register-based form, uses a register plus an I-immediate for the target and clears bit 0 after adding. Its link is still PC + 4. Writing x0 simply discards that link.

| PC | Instruction | Effect |
|---|---|---|
| 0 | `jal x5,12` | x5 gets 4, jump to 12 |
| 12 | `addi x2,x5,3` | x2 gets 7 |
| 16 | `jalr x0,1(x5)` | 4 + 1 gives 5, clear bit 0 to return to 4 |
| 4 | `addi x3,x2,1` | x3 gets 8 |
| 8 | `jal x0,0` | End observation |

Now try `jalr x1,0(x1)` at PC 4 with x1 = 17. Read 17 first. The target is 16. Only after capturing that input may the instruction replace x1 with 8. If the implementation writes the link too early it jumps to byte 8, which could contain a store.

The same rule applies in a pipeline. Use the instruction’s own saved PC for the link, even if fetch is already two words ahead. Compare the `call` and `same_rd` programs in the kit. The latter puts a store on the wrong path.

**Try it** · In the call example, the callee uses x5 to return. What goes wrong if it makes a nested call using JAL with x5 as the destination again?

<details class="cpu-check"><summary>Show the reasoning</summary>

The inner call replaces the return address 4. The callee can return from its nested call, but it has lost the way back to the outer caller. Save the first link in another available register or in memory before making the second call, then restore it before returning.

</details>

We’ve now traced sequential instructions, memory accesses and changes of direction. We could run them all with one long clock period. The next unit asks how much work we can overlap while preserving those results.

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

When our single-cycle CPU is adding two registers, the instruction memory has already finished its work. Could it use the rest of the time to fetch the next word? Yes, if we give the first instruction a place to keep its own PC and bits while the second one arrives.

Split the work into five **stages**. At each clock edge a bank of registers passes a partially completed instruction to the next stage. During the following cycle, each stage works on a different instruction. This organization is a **pipeline**. The clock period must cover the slowest stage plus the time needed to transfer its results across the registers.

#### What crosses each boundary?

Every instruction carries an identity, its original PC and word. It also carries a **valid bit**. A zero means the slot is empty, even if some wires happen to contain old values. A **tag** here is just the number of a register. Keep both the tag x4 and its value 3, because we may have to replace an older copy of the value.

| Stage | Work this cycle | Keep for the next stage |
|---|---|---|
| IF · Instruction fetch | Read instruction memory | Valid, original PC and word |
| ID · Instruction decode | Decode, read registers, expand immediate | Above plus operation, source tags and values, destination and immediate |
| EX · Execute | Select fresh operands, compute, resolve control | Result or address, store data, operation, destination and instruction identity |
| MEM · Memory | Access data port, select load result | Final value, destination and identity |
| WB · Writeback | Publish retirement and update registers | Architectural state |

#### Start with two independent instructions

Suppose A sets x2 to 12 and B sets x6 to 5 using x0. Neither needs the result of the other. Read one row for the journey of a single instruction, then scan down column 3 to see the two circuits working simultaneously.

| Instruction | 1 | 2 | 3 | 4 | 5 | 6 |
|---|---|---|---|---|---|---|
| A | IF | ID | EX | MEM | WB | · |
| B | · | IF | ID | EX | MEM | WB |

The **latency** of A is five cycles. Once full, this pipeline can finish one instruction per cycle. That rate is its **throughput**. A five-cycle wait for one result can coexist with a high rate of results for a long stream.

#### Now trace our real program

The diagram below rotates the view. Time runs down the page. The columns are physical stages. Press **Reset** and step forward with **Clock** until cycle 4. Follow the load at PC 4 and find the ADD at PC 8. Which one has the value needed by the other?

```widget
rv-pipeline cycle=4
```

Each row is a cycle. Each label is an operation and **decimal byte PC**. Read across to see simultaneous work. Follow one instruction diagonally down and right to see its life. A dot marks an invalid slot.

At cycle 4 the load in EX has computed an address. The ADD in ID needs the loaded word. Press **Clock**. The underlined pair holds its position and EX becomes empty. Advance once more. ADD can now obtain x4 directly from WB. Sending a fresh result back to an earlier stage like this is called **forwarding**. At cycle 8 the branch redirects, crossing out a store and a jump. Neither should retire.

**Finish** compares useful work with elapsed time. Switch the order and return to cycle 4. The increment now uses a value already available. Its work fills the gap between load and ADD. Verify the output later in RTL.

#### Why five cycles for the first result?

Cycle 1 fetches instruction one. Cycle 5 retires it. With a full pipeline, cycle 6 can retire instruction two. N independent instructions therefore cost N + 4 cycles including fill and drain. The four extra cycles already account for both ends of this interval.

**Try it** · With a clock period of 250 ps, how long do two independent instructions take? Compare that with two instructions on our 680 ps single-cycle CPU. When does the pipeline first win?

<details class="cpu-check"><summary>Show the reasoning</summary>

Two pipelined instructions cost 6 × 250 = 1500 ps. Two single-cycle instructions cost 2 × 680 = 1360 ps. For three, the pipeline costs 7 × 250 = 1750 ps and the single-cycle design costs 2040 ps. Three is the first win under these assumptions.

</details>

Our sum depends on its previous value. To keep that program moving, we need to know exactly where to find the latest copy of a register.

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

At the end of a simple instruction we could read the register file to find the latest answer. With overlapping instructions, the answer might still be traveling toward it. A **producer** creates a value. A **consumer** reads it. When the consumer needs the result of an earlier write we call this a **read-after-write dependence** (RAW). ID may have read an obsolete register value several cycles before EX uses it. Keep both source **tags** alongside the saved values. At EX compare each tag with the destinations still in flight.

```text
addi x1,x0,1
addi x1,x1,2
add  x2,x1,x1
sub  x3,x2,x1
```

Label these instructions A, B, C and D in order. In cycle 3 the first ADDI produces 1. In cycle 4 the second ADDI needs that 1, so we connect the output of the register holding A’s result directly to B’s ALU input. Waiting for the write to x1 would delay B. Follow the decisions through the next two cycles.

| Cycle | EX consumer | MEM producer | WB producer | Selected EX inputs |
|---|---|---|---|---|
| 4 | B · ADDI | A · x1 = 1 | Empty | 1 and immediate 2 |
| 5 | C · ADD | B · x1 = 3 | A · x1 = 1 | 3 and 3 |
| 6 | D · SUB | C · x2 = 6 | B · x1 = 3 | 6 and 3 |

When ADD is in EX, the second ADDI is in MEM with 3. The first ADDI is in WB with 1. Both claim x1. Choose the **younger** writer, which is closer to the consumer. Both ADD inputs must see 3. A WB-first mux gives 2 instead of 6. At the following SUB, x2 comes from MEM and x1 from WB. The answer is 3.

#### Design the selection order

1. Register zero always yields zero. An invalid slot never claims a destination.
2. A matching nonzero MEM destination wins if its result is ready. For a load the MEM result bus here holds an address. The hazard unit must prevent a dependent instruction reaching EX then.
3. Otherwise check WB, then the source value latched during ID.

There is one more path. A producer in WB and a consumer in ID share a cycle. When the consumer reaches EX, that producer has left the pipeline. The starter’s `read_reg` explicitly returns the WB data on a match. Relying on source-code order inside edge-triggered blocks would capture the old array value.

Our single-issue design reads in order and writes in order at a fixed stage. A younger write cannot overtake an older write or an older operand read. Introducing an independently completing multiplier would require revisiting those assumptions.

**Try it** · Put two independent instructions between a producer and its consumer. The producer is in WB at cycle 5. Where is the consumer, and why can’t an EX bypass alone rescue an old value?

<details class="cpu-check"><summary>Show the reasoning</summary>

The consumer entered IF in cycle 4, so it is in ID during cycle 5. In cycle 6 it enters EX and the producer has left WB. The WB-to-ID connection must deliver the new value in cycle 5 so that the consumer carries it across the edge.

</details>

A bypass works only after the producer has computed the value. A load spends its EX cycle computing an address. The next lesson examines what to do while we’re still waiting for the word.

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

A **hazard** is a situation where continuing on the normal schedule would give a wrong result. The loop’s first load is an example. The value we want is 3, but its address is 0. Sending the address down the bypass wire would add zero to the total.

An **interlock** is the logic that detects the danger and holds back the consumer. Return to the original order in the timeline. Predict which stages will have to wait, then advance two cycles.

```widget
rv-pipeline cycle=4
```

In cycle 4 the load is in EX while the consumer is in ID. Without a stall the consumer would enter EX during cycle 5. The word appears only toward the end of that cycle in MEM. A path from RAM through the consumer ALU in the same cycle would combine both delays. This design deliberately omits that path.

| Cycle | Load | Dependent ADD | Next increment |
|---|---|---|---|
| 4 | EX computes address | ID detects hazard | IF |
| 5 | MEM reads word | ID repeats | IF repeats |
| 6 | WB supplies word | EX consumes forwarded word | ID |

The empty slot we create is called a **bubble**. Hold the PC and the IF/ID register. Clear the valid bit going into EX. Allow the current EX instruction and all older instructions to advance. Freezing every stage would leave the load parked in EX, recreating its own stall forever.

#### Generate a source mask

R operations, stores and branches consume both sources. ADDI, LW and JALR consume rs1 alone. JAL consumes neither. Ignore invalid slots and a load to x0. Stores use rs2 in EX because that is where the project captures store data. A later MEM-to-MEM path could change this specific decision.

A bubble has valid = 0. The encoded no-op `addi x0,x0,0` is a valid instruction. Both leave register data unchanged. Only one belongs in the retirement count.

**Try it** · A load writes x5. Compare the next instructions `addi x6,x0,5` and `add x6,x5,x5`. How many extra cycles does each need?

<details class="cpu-check"><summary>Show the reasoning</summary>

ADDI needs zero extra cycles. The number 5 is a literal. ADD needs one cycle. Both inputs wait for the same word and can use it together. Combine the two source matches with OR so a single dependency costs a single hold.

</details>

The interlock keeps an instruction we still want. A taken branch creates a different problem. Some instructions already in the pipeline should never have been there.

## Detect stalls from raw instructions
id: stall_unit
minutes: 20
difficulty: hard
summary: Generate a precise interlock from two 32-bit instruction words.
concepts: hazards, field masks, EX and ID

Wire this into the decoder you built earlier. For example, `0x0000a203` is a load to x4. The word `0x004181b3` is an ADD using x4, so this pair must pause for one cycle. A word with the same bits in its immediate field may need no pause.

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

We know how to tell the hardware “wait for that load.” Now we need to tell it “forget the work you just started.”

The **front end** fetches and decodes. It predicts sequential execution by fetching PC + 4 while the CPU is still working out a branch. This is **speculative** work. The CPU can keep it if the guess turns out to be right. Otherwise it must **flush** the unwanted instructions by clearing their valid bits. When BNE at PC 16 reaches EX in cycle 8, the speculative store is in ID and the jump is in IF. The branch sees x1 = 4 forwarded from the pointer increment. Taking the branch discards both younger instructions. A stale comparison could also break the **last** iteration, when x1 first becomes 12.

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

#### A mistake you can’t see in a memory dump

Here is the essential part of the project’s `kill` test. **BEQ** branches when the two values are equal. The word at byte 0 and the output at byte 4 both start at zero.

```text
PC  0   lw   x1,0(x0)
PC  4   beq  x1,x0,12
PC  8   sw   x1,4(x0)
PC 12   addi x3,x0,99
PC 16   bne  x1,x0,8
```

The load returns zero. After one hold the BEQ compares the fresh value with x0 and jumps to PC 16. The first skipped instruction would write zero into a location already holding zero. **Even a final RAM comparison misses this bug.** Count port transactions.

**Try it** · Suppose the designer clears the destination register number on both younger instructions but leaves their valid bits set. What would you see?

<details class="cpu-check"><summary>Show the reasoning</summary>

The store needs no register destination. It can still drive the memory port. You might also count two extra retirements. The correct fix is to clear both valid bits and make every irreversible effect depend on validity.

</details>

A cycle diagram helps with five instructions. For a long program we need a second, simpler way to decide which events should have happened.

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

## Write the simplest CPU that can check yours
id: step_model
minutes: 18
summary: Turn a state transition into a working interpreter, including repeated visits and a stop rule.
concepts: reference interpreter, simulation, instruction budget

When a pipeline returns the wrong sum, the bug might be in the program or in the hardware. We need an independent prediction. Build a small interpreter in Python. It will finish each instruction in one step and know nothing about clock cycles, forwarding or speculation.

#### First run two instructions

Use a list for the 32 registers. Represent a command as a tuple, with the operation followed by its operands. Here we have already decoded the instruction. The tuple `("addi", 3, 3, -1)` means “read x3, add −1 and put the result back in x3.”

```python
program = [("addi", 3, 0, 2), ("addi", 3, 3, -1)]
regs = [0] * 32
pc = 0
while pc < 4 * len(program):
    op, rd, rs1, imm = program[pc // 4]
    old = regs[rs1]
    if rd != 0:
        regs[rd] = (old + imm) & 0xffffffff
    pc += 4
print(pc, regs[3])
```

Run it mentally or in Python 3. The first step uses list index 0 and sets x3 to 2. The second uses index 1 and leaves x3 equal to 1. The printout is `8 1`. The PC counts bytes, while the list counts instructions.

#### Add a backward edge

Let’s count down to zero by placing a BNE at byte 8. Its displacement of −4 returns to the decrement at byte 4. We need two changes. First, start each step with a tentative next PC. Override it only for a taken branch. Second, give the program a budget so that a bad branch cannot run forever.

```python
program = [("addi", 3, 0, 2),
           ("addi", 3, 3, -1),
           ("bne", 3, 0, -4)]
regs = [0] * 32
pc, visits = 0, []
for step in range(10):
    if pc == 4 * len(program):
        break
    visits.append(pc)
    op, d, a, b = program[pc // 4]
    next_pc = pc + 4
    if op == "addi" and d != 0:
        regs[d] = (regs[a] + b) & 0xffffffff
    elif op == "bne" and regs[d] != regs[a]:
        next_pc = pc + b
    pc = next_pc
print(visits, pc, regs[3])
```

For BNE, d names a source register. The branch writes no register. In hardware the same distinction tells us which fields to compare for a stall.

**Try it** · Trace the first four steps. Which PC is next at that point? Then let the program finish.

<details class="cpu-check"><summary>Show the reasoning</summary>

The first four visits are 0, 4, 8, 4. The decrement has just produced zero and the next PC is 8. That last BNE still needs to execute. The complete output is `[0, 4, 8, 4, 8] 12 0`. With a budget of four the same register value would hide an unfinished program.

</details>

#### Scale up to the sum loop

For ADD use b as a second register index. For LW and SW compute the effective byte address from `regs[a] + b` and divide by four for a word list. A load reads that entry into register d. A store reads register d and changes the entry. Record the current PC before executing each step.

The Practice exercise stops when the PC moves just beyond the list. The project model implements the rest of the twelve instructions and stops at the self-jump. You can run the complete version with Python alone. [Download the project](/static/rv32-lab.zip), unzip it, open a terminal inside `rv32-lab` and run `python3 lab.py --model --case sum`. When you have the output, focus on the first three rows. The next lesson explains how to compare them with a circuit whose clock keeps ticking during a stall.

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

The interpreter predicts one event per instruction. A hardware trace includes clock numbers, empty cycles, discarded instructions and separate memory transactions. Which lines should you put beside each other?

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

Look at the third RET line. PC `00000008` identifies ADD. Word `004181b3` is the encoding we decoded earlier. Register 3 receives `00000003`. Although the earlier REDIRECT message also says 8, that number is a **cycle**. It describes the younger branch now in EX. The ADD at byte 8 is already older and reaches WB on that same cycle.

At the first mismatch inspect the PC first. A wrong PC suggests a target, stall or flush error. A correct PC and wrong instruction points to fetching or retaining the word. A correct word and wrong value suggests decoding, operand age or arithmetic. A matching retirement sequence still requires checking the port events and the total number of events. A timeout can look like a correct prefix.

**Try it** · Your trace contains the right first fourteen retirements and the correct store of 8. The test then times out. What evidence is missing?

<details class="cpu-check"><summary>Show the reasoning</summary>

The fifteenth retirement should be the jump at PC 24. Comparing only matching pairs can accept a truncated list. Check that both streams end together, and keep a cycle limit in case the CPU stalls forever.

</details>

Once the event sequence is correct, clock numbers become useful again. We can ask which empty cycles we could remove without changing the result.

## Find a silent trace failure
id: first_error
minutes: 15
difficulty: medium
summary: Compare a sparse hardware stream with an architectural trace.
concepts: verification, bubbles, termination

Turn the comparison you just made by hand into a checker. A gap between cycles 6 and 8 is fine if cycle 7 held no valid retirement. A missing event at the very end is a failure.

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

The original loop finishes correctly. It also leaves EX idle every time we load a new sample. The pointer has to advance eventually. Could we put that addition in the empty slot?

#### Decide what can move

Draw an arrow between two instructions when the second needs the first to have run. These arrows form a **dependency graph**. For our four instructions, think through the inputs. LW needs the current pointer. ADD needs the word and previous sum. The increment needs the old pointer and produces the next one. BNE consumes the new pointer and limit. Moving the increment before LW would change the accessed address. Moving it between LW and ADD is safe within our aligned, fault-free program.

| Byte PC | Original body | Scheduled body |
|---|---|---|
| 4 | `lw x4,0(x1)` | `lw x4,0(x1)` |
| 8 | `add x3,x3,x4` | `addi x1,x1,4` |
| 12 | `addi x1,x1,4` | `add x3,x3,x4` |
| 16 | `bne x1,x2,-12` | `bne x1,x2,-12` |

Focus on pass two. The load takes its address from x1 while it still holds 4. After that, ADD only uses x3 and x4. It can sum 3 and −2 even if x1 has already advanced to 8. At the branch both orders have x1 = 8 and x3 = 1. This is the point where the two executions agree again.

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

**Try it** · The scheduled version finishes in fewer cycles. Would it still win at a period of 290 ps if the original runs at 250 ps?

<details class="cpu-check"><summary>Show the reasoning</summary>

Elapsed time is cycles multiplied by clock period. The original costs 26 × 250 = 6500 ps. The alternative costs 23 × 290 = 6670 ps. It loses by 170 ps. For our actual software-only reorder, both sequences use the same circuit, so the same period is the natural comparison.

</details>

We recovered the cycles lost to data dependencies. Four cycles are still lost when the branch sends us back to the loop. Can we predict that turn before we reach EX?

## Predict the last retirement
id: cycle_model
minutes: 22
difficulty: hard
summary: Price a dynamic instruction trace and identify every lost slot.
concepts: cycle model, load interlocks, redirects

Recreate the timing of the pipeline diagram from the instructions that finish. An independent instruction followed by a load and its dependent ADD would finish on cycles 5, 6 and 8. Cycle 7 carries the bubble.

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

So far the processor always guessed the next PC would be PC + 4. For a loop with many samples this is usually the wrong choice. A **branch predictor** uses past decisions to guess the next one. This lesson is a design experiment. The CPU you’ll build keeps the simpler sequential guess so its timing stays easy to verify.

Examine the branch outcomes for two calls of a four-sample loop. T means taken, N means fall through. The string is **TTTNTTTN**. A sequential predictor misses six times. A last-outcome predictor starting at N misses the first T and last N in each call, for four misses.

A two-bit saturating counter starts in state 1. States 0 and 1 predict N. States 2 and 3 predict T. After observing T increment up to 3, otherwise decrement down to 0. The first T moves 1 to 2. After the third T the counter is at 3. One exit only lowers it to 2. The next call starts with a correct taken prediction. There are three misses total.

#### Practice updating one counter

Read each row from left to right. Make the prediction from the old state, reveal the outcome and only then update the state. Notice how the first exit leaves enough confidence to predict the next entry correctly.

| Visit | Old state | Guess | Outcome | New state |
|---|---|---|---|---|
| 1 | 1 | N | T | 2 |
| 2 | 2 | T | T | 3 |
| 3 | 3 | T | T | 3 |
| 4 | 3 | T | N | 2 |
| 5 | 2 | T | T | 3 |

To save cycles a taken prediction also needs a target early enough for IF. Assume a perfect target table in the next experiment. Price each misprediction at two slots and ignore update latency. These assumptions isolate direction prediction. A real front end must obtain tags, targets and history on time, recover speculative state and limit the effect of different branches sharing entries.

For example, a four-entry table indexed by (PC divided by 4) modulo 4 maps PCs 0 and 16 to the same entry. One always-taken branch can repeatedly train the wrong direction for its neighbor. Try constructing the shortest alternating counterexample.

**Try it** · Alternate two branches four times in total. PC 0 is taken, PC 16 falls through, then repeat. Both use the same entry starting at 1. How often are you right?

<details class="cpu-check"><summary>Show the reasoning</summary>

Zero times. The first T takes state 1 to 2. The next N takes 2 back to 1. The same two wrong guesses repeat. With independent entries, only the very first T misses. This is **aliasing**, two different branches sharing one piece of stored history.

</details>

Before adding hardware for speculation, we should be able to reproduce the 26-cycle baseline in real simulation. We now have an instruction model, a cycle prediction and a test program. The remaining task is to connect them to the hardware description.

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

## Read a clocked circuit in SystemVerilog
id: rtl_bridge
minutes: 22
summary: Follow an existing ADDI through the starter and map each pipeline register to its source.
concepts: RTL, SystemVerilog, nonblocking assignments, simulation

Until now you could calculate a result, write it down and move to the next line. A CPU has many registers changing on the same edge. **Register-transfer level** (RTL) design describes what those registers hold, the logic between them and the transfers that happen at each edge. SystemVerilog lets us write that description and simulate it.

#### Open the project

[Download the RISC-V CPU project](/static/rv32-lab.zip). Extract it and open the folder called `rv32-lab`. A plain text editor and a terminal are enough. Here is how the pieces fit together.

| File | Job |
|---|---|
| `cpu.sv` | The processor you will finish. Search for the numbered TODO comments. |
| `tb.sv` | The testbench provides the clock, reset, memories and event log. |
| `lab.py` | Builds instruction words, runs the Python model, launches the simulation and compares results. |
| `README.md` | Command reference, assumptions and milestones. |
| `solution/cpu.sv` | A working design to compare with your own attempt. |

First use the model. In a terminal opened in that folder run the commands below. You need Python 3.10 or later. The model uses only the standard library.

```sh
python3 --version
python3 lab.py --model --case smoke
```

The first instruction tries to write 9 to x0. There should be no register update. The second writes −1 into x1. The third is our stop jump. If Python cannot find `lab.py`, list the files in your working directory with `ls` and move into the extracted folder with `cd rv32-lab` if needed.

#### Learn the language from a two-register example

```verilog
logic [31:0] first, second, incoming;
always_comb begin
    incoming = first + 32'd1;
end

always_ff @(posedge clk) begin
    if (reset) begin
        first  <= '0;
        second <= '0;
    end else begin
        first  <= incoming;
        second <= first;
    end
end
```

This fragment belongs inside a module with a clock and reset. `logic [31:0]` declares a 32-bit signal. `32'd1` is a 32-bit decimal one. The literal `'0` fills the destination with zeros.

Read `always_comb` as logic that recomputes when its inputs change. A blocking assignment `=` makes a new value available to the next statement in the block. Give outputs defaults so that every path assigns a value.

Read `always_ff @(posedge clk)` as a collection of registers sampling at a rising clock edge. The nonblocking assignments `<=` evaluate their right-hand sides before applying the updates. The second register takes the **old** first value.

**Try it** · Reset both registers to zero. Lower reset and step through three rising edges. Which pair do you see after each edge?

<details class="cpu-check"><summary>Show the reasoning</summary>

After the first edge you see (1, 0), then (2, 1), then (3, 2). The second register trails the first by one cycle. That delay is what keeps two different instructions in adjacent stages.

</details>

#### Find those same pieces in cpu.sv

The file groups related fields in a `struct packed`, a group of bits with named parts. In `x.f.pc`, x is the instruction in EX, f is its saved fetch information and pc is its original address. A field like `x.rs1` is the register number. The associated `x.a` is the value collected in ID.

| During this cycle | At the next ordinary edge |
|---|---|
| Fetch reads the word at pc | d captures the word, its PC and valid bit |
| Decode reads d and prepares dec | x captures dec |
| Execute reads x and prepares ex | m captures ex |
| Memory reads m and prepares wb | w captures wb |
| Writeback reads w | The register file accepts an enabled write |

Trace the existing `addi x2,x0,12` path with your finger. In decode, `7'h13` is the seven-bit hexadecimal opcode. The expression `{{20{i[31]}}, i[31:20]}` repeats the sign bit twenty times and joins it to the twelve immediate bits. In execute, `ADDI: ex.result = a + x.imm` produces 12. The memory block copies m to wb. When w becomes valid with destination 2, the writeback logic enables the register write.

While reading the rest of the starter, use `&&` for logical AND, `||` for logical OR, `!` for logical negation and `==` for an equality test. The bitwise operations `&` and `^` act separately on each pair of bits. Use `32'hffff_fffe` as a mask when you want to clear only bit zero.

You have just followed a complete instruction through the starter. Use that working path as a template for the operations you add next.

## Project 1 · Bring up the integer core
id: cpu_project
minutes: 40
summary: Compile the starter and implement R-type decode and execution.
concepts: SystemVerilog, Verilator, simulation

Keep the [CPU project](/static/rv32-lab.zip) open in your editor. Work in `cpu.sv` through all four milestones. The aim here is to make the ALU test pass while keeping the small smoke test green.

#### Establish a baseline

For hardware simulation you’ll need Verilator 5, make and a C++ compiler on Linux, WSL or macOS. Verilator translates your SystemVerilog design into a simulator. The build tools compile it. The supplied Python driver handles the build and runs the tests.

Run `verilator --version`, `make --version` and `c++ --version` to check your tools. The [Verilator installation guide](https://verilator.org/guide/latest/install.html) covers setup. If the build fails before the first RET event, start with the first compiler message. If it runs and reports different values, you’re ready to debug the design.

```sh
python3 lab.py --model --case alu
verilator --version
python3 lab.py --stage 0
python3 lab.py --stage 1
```

The starter handles ADDI and straight-line movement. The smoke test stops when the sentinel word retires, even before you implement its jump. Stage 1 should fail on the first unsupported arithmetic instruction. Save that failure. The harness recompiles automatically in a temporary directory on every invocation.

#### Turn one failed comparison into a plan

For the first ADD in the ALU test, the expected destination is x3 and the operands are −9 and 5. The starter recognizes the R opcode but has no case for ADD, so it leaves the operation invalid and clears rd. It can still report the right instruction word with no destination. Check the destination before you debug the arithmetic.

In a SystemVerilog `case`, the expression in parentheses selects one matching arm. Braces concatenate fields. The expression `{i[31:25],i[14:12]}` places seven bits above three bits. That gives a ten-bit selector. A literal such as `10'h004` is the ten-bit hexadecimal code for XOR. Its execute arm can use `a ^ b`. Use this example to connect each remaining decode arm to the corresponding ALU operation.

#### Read the state before editing

In `cpu.sv`, d, x, m and w are the four stage registers after IF, ID, EX and MEM. The combinational blocks produce dec, ex and wb. The single rising-edge block advances the pipeline. A packed struct carries the PC and word through every stage. Keep those fields with the data or the checker will attribute a correct value to the wrong instruction.

1. Search for both `TODO LAB 1` markers. For opcode 0x33 select ADD, SUB, AND_, XOR_ and SLT. Use a case on the ten-bit concatenation `{i[31:25], i[14:12]}`. Keep the existing safe defaults for unsupported values.
2. Add execute cases for all five results. Use a and b as the selected sources. Use explicit signed comparison and extend its one-bit result. Combinational assignments use `=`. Registers in the edge block use `<=`.
3. Trace −9 and 5 by hand. Expect −4, −14, 5, −14 and 1 in x3 through x7 respectively. Check the two bitwise results in hex before rerunning the test.
4. Run `python3 lab.py --case alu --trace`, then stage 1. The two no-ops after operand setup isolate arithmetic from forwarding.

**Checkpoint** · Save the first failing retirement and the corrected line. Explain how the two no-ops and WB-to-ID write-through make this test independent of EX forwarding.

**Try it** · The first ADD’s destination is now x3, but it receives zero. Which signal would you inspect next, and why?

<details class="cpu-check"><summary>Show the reasoning</summary>

Inspect the operation tag x.op and selected inputs a and b while the ADD is in EX. A correct ADD tag and inputs −9 and 5 narrow the problem to the execute result or its later selection. A correct nonzero result in m that disappears in w points to the memory or writeback path.

</details>

Now remove the protection of those two no-ops. The next program makes the ALU reuse a result before it has reached the register file.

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

The ALU works when its inputs have settled in the register file. For the next test, predict the result of `addi x1,x0,1` followed immediately by `addi x1,x1,2`. The second instruction needs 1 even though it may have read 0 during decode.

Complete `TODO LAB 2` in `cpu.sv`. The function `bypass(r,saved)` is called twice. Check x0, then matching valid m with a ready result, then an actual register write in w. Return saved if neither applies. The MEM load case depends on your interlock in the next milestone. The existing `read_reg` already handles WB colliding with ID.

```sh
python3 lab.py --case forward --trace
python3 lab.py --stage 2
```

Verify x1 = 1, then 3, x2 = 6 and x3 = 3. If x2 = 2, inspect the winner when MEM and WB have the same tag. If only one source gets bypassed, the two operands of the ADD disagree.

#### Wire the memory path

At `TODO LAB 3` use funct3 = 2 for word loads and stores. The starter defaults to I format. Replace the immediate for SW with a sign-extended S field, mark rs2 live and clear rd. Compute a + immediate in EX. The skeleton already captures forwarded b as store data. In MEM replace the value going to WB on a load. Keep the actual byte address visible at the port.

Build the stall condition from three questions. Is x a valid LW with a nonzero destination? Is d valid? Does either live source in dec match the destination of x? Combine the two source comparisons with OR, then require all three conditions. For example, the first match is `use_a && dec.rs1 == x.rd`. The second comparison must also consider a store’s data. A positive match holds PC and d. Insert an invalid next x, while m and w advance unconditionally. Leaving a clocked signal unassigned in that branch retains its old value. This is different from an incompletely assigned combinational block, which can infer a latch.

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

**Try it** · A load feeds a store. The trace shows one stall and the store’s address is correct, yet it writes the original zero. Which data path should you inspect?

<details class="cpu-check"><summary>Show the reasoning</summary>

Follow the store’s second register source from dec.rs2 to x.rs2. In EX the bypass function should select the value in WB for b. That selected value must enter ex.store and later m.store. The correct address only confirms that the base and offset path worked.

</details>

Straight-line programs can now read, compute and store. To execute the three-sample program we still need the CPU to go back for the next sample.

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

At PC 16 of the sum program, execution has two possible futures. In one, the CPU will fetch byte 4 again. In the other, the store already waiting at byte 20 is legitimate. The branch and the state of the two younger slots must agree on which future we chose.

Complete every `TODO LAB 4`. Use the same concatenation rule as the immediate generator. For a B displacement, join `i[31]`, `i[7]`, `i[30:25]`, `i[11:8]` and a low zero. That makes 13 bits. Repeat the sign bit 19 times above them for a 32-bit result. A J displacement uses `i[31]`, `i[19:12]`, `i[20]`, `i[30:21]` and a low zero, with 11 extra sign bits. B and J forms already reconstruct a **byte** displacement including the low zero. A second shift doubles all jump distances.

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

**Try it** · The call test reaches byte 12 correctly but later returns to byte 12 instead of byte 4. Where would you look before changing the JALR calculation?

<details class="cpu-check"><summary>Show the reasoning</summary>

Inspect the link written by the original JAL at PC 0. In EX, the live fetch PC can already be 8. Adding 4 to that gives the observed 12. Using the jump’s saved PC gives the required link 4. Check the value of x5 on the first RET line to distinguish a bad link from a bad return.

</details>

Keep a clean passing trace. In the final review you’ll deliberately break the design and use that trace to show which check detects the fault.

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

#### Write a review someone else can reproduce

A useful report pairs each claim with an observation. Here is one example of the level of detail to aim for.

> In the original sum loop, cycle 4 reports a stall. The load at PC 4 is producing x4 and the ADD at PC 8 needs it. The retirement log skips cycle 7. After moving the pointer increment between those instructions, I expect no stall there. I will check the read addresses and final write as well as the cycle count.

**Try it** · A reviewer objects that the two versions of the loop retire different instructions at PC 8. Does that prove the scheduling change is wrong? What should you compare?

<details class="cpu-check"><summary>Show the reasoning</summary>

The reorder changes which word lives at PC 8. Compare each run to its own reference instruction trace. Across versions compare the intended effects, including the three read addresses, the single write of 8 at byte 12 and the final registers. Only then compare elapsed cycles.

</details>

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

#### Return to the sensor

At the start you kept a running total in your head. You can now name the register that holds it, identify the wires that feed the adder, point to the cycle when a sample becomes available and explain how the processor prevents an early store. The final answer is still 8. The engineering result is a CPU and a set of experiments that tell you why it got there.

Connect your CPU to a write-back cache in [Memory Systems](#/gym/memory-systems) or explore the [GPU design program](#/gyms/gpu-design).
