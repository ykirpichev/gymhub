---
id: memory-systems
title: Memory Systems
publish: upload
langs: python
gpu: false
order: 2.1
prerequisites: computer-architecture
---

Turn a byte array into a working memory system for a RISC-V CPU. Run experiments in the interactive simulator and build your own cache through ten cumulative milestones, from Python to SystemVerilog.

- [Computation Structures · Memory hierarchy](https://computationstructures.org/lectures/caches/caches.html): Explore locality, associativity and write policies.
- [Carnegie Mellon · DRAM organization](https://users.ece.cmu.edu/~omutlu/pub/onur-ACACES2013-Lecture1-dram-basics-and-scaling-afterlecture.pdf): Explore bank organization and row commands.
- [CMU · Virtual memory](https://www.cs.cmu.edu/afs/cs/academic/class/15418-f24/www/lectures/13_virtualmemory.pdf): Compare translation and indexing strategies.
- [RISC-V · RV32I](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html): Check load and store semantics including writes to x0.
- [Charles LaForest · Ready and valid](https://fpgacpu.ca/fpga/handshake.html): Review the transfer rules used on both ports.
- [Verilator · Building a simulation](https://verilator.org/guide/latest/example_binary.html): See how the project builds an executable.
- [MIT · SRAM and DRAM](https://shd.mit.edu/2026/lectures/readings/6191-fall2023/L12.pdf): Examine memory cells and bit lines.
- [Carnegie Mellon · Prefetching](https://course.ece.cmu.edu/~ece447/s15/lib/exe/fetch.php?media=onur-447-spring14-lecture27-prefetching-afterlecture.pdf): Investigate prediction quality and scheduling.
- [Carnegie Mellon · Snooping coherence](https://www.cs.cmu.edu/~418/lectures/10_cachecoherence.pdf): Compare stable ownership states and bus activity.

# 1 · Why the CPU waits
Follow three temperature readings from RAM through the CPU. Build byte-addressable memory in Python.

## What happens before the CPU can add?
id: first_miss
minutes: 10
summary: Follow three temperature readings through a processor and identify the work required to move each number.
concepts: processor, memory, registers, load, store

<img class="gd-lesson-art" src="/static/cache-array.webp" alt="Illustration of a selected row running across banks of on-chip memory.">

A weather station records how much the temperature changes each hour. It rises by 3 degrees, falls by 2, then rises by 7. By the end of the morning the temperature has risen by **8 degrees**.

Suppose your job is to build the chip inside the station. You already have a circuit that can add two numbers. It sits idle at the start of the morning’s calculation. **Where does its first number come from?**

That question is the starting point for memory systems. If you built the RISC-V processor in Course 3, you may remember that a number appeared whenever the processor asked for it. We gave the processor a particularly convenient memory. This time we’ll build the part that makes slower memory work with that same processor. You can start here even if you haven’t built one before.

#### Three places to look

The **central processing unit**, or CPU, carries out a program. Each small command in the program is an **instruction**. We’ll follow them one at a time, then see how the hardware overlaps their work. Inside it, an **adder** takes two numbers and produces their sum. The adder needs a place to get its inputs and somewhere to leave its result.

A **register** is a small storage location inside the CPU. In our example we’ll use one register for the latest reading and another for the running total. We can keep the total there while we work through a whole morning of readings.

The station might collect thousands of readings, far more than we have registers. They live in a larger store called **main memory**. Our model uses random-access memory, or **RAM**. We can ask for a particular reading directly, even if we haven’t read the earlier ones.

#### Be the processor for a minute

Start with a total of zero. Press **Step** once. That first action is a **load**. It copies the first reading from RAM into the CPU. Notice which number stayed at zero. Now step again. The adder uses the reading and the old total to produce the new total.

```widget
cache-walk step=0
```

Before step 3, predict whether the first reading will disappear from RAM when the CPU loads the second one. Step through the rest of the morning. The final action is a **store**. It copies the total from the CPU to the space reserved for the result in RAM.

There were three additions. There were also **four trips to memory**. Even if we could make the adder twice as fast, it would still have to wait for each new input. A chip with many arithmetic units, such as a GPU, has to feed all of them. That’s why learning to design the memory system is part of learning to design a GPU.

#### What you’ll build

We’ll first give every reading an address and watch a real program request it. Then we’ll put a small, fast memory called a **cache** beside the CPU. It can keep nearby readings ready for the next calculation. You’ll decide what to keep, when it’s safe to reuse the space and how long the processor must wait.

#### One project in ten stages

The first three lessons run in your browser. Then [download the project folder](/static/cache-lab.zip) once. Chapters 1–6 build one Python model. Each milestone reuses your previous functions. Chapters 7 and 8 turn its predictions into a SystemVerilog controller and integrate it with the five-stage RISC-V processor. In the last two chapters you’ll design a test that exposes silent data loss and compare four architectures.

A basic familiarity with Python functions, lists and loops will help. We’ll explain the bit operations and hardware syntax as we use them. You need Python 3.10 or newer for the project. The hardware stages use Verilator 5, make and a C++ compiler. The kit includes the CPU, testbench and a reference solution you can run separately.

**How to study.** Try each prediction before opening its explanation. Use Practice for automatically checked exercises. Save your milestone code and lab notes in the downloaded folder. Each experiment remembers where you stopped in this browser. The standalone simulator opens your latest run. Pin one design to compare it across lessons. If you’re returning to a lesson, choose **Load lesson setup** to start its experiment again. You’ll meet the full simulator after you build your first cache.

**Try it** · Stop at step 6. If the station immediately sent the result from RAM to its display, what would the display show? What one action is still missing?

<details class="cpu-check"><summary>Show the reasoning</summary>

The display would show 0. The total register already holds 8, but the output location in RAM still has its initial value. Step 7 stores the 8. Compare the two locations before and after that last step.

</details>

The diagram lets us point to a reading by name. The CPU has a more precise way to ask for it. In the next lesson we’ll find out why the second reading lives at address 4.

## How does the CPU ask for the second reading?
id: byte_addresses
minutes: 12
summary: Distinguish a value from its address and translate a list index into a byte address.
concepts: byte, word, address, alignment, offset

Imagine a wire carrying the number 4 from the CPU to RAM. Does that mean “store the value 4” or “look in location 4”? A memory connection must make that distinction unambiguous. We’ll build up a request one part at a time.

#### Give the storage locations numbers

A **bit** can hold a zero or a one. Eight bits together make a **byte**. Our data RAM contains 1,024 bytes numbered from 0 through 1,023. We call each number an **address**. The address identifies a place. The bits kept there are its contents.

We chose to store each reading as a 32-bit signed integer, so even a small reading such as 3 occupies four bytes. Our processor works with these four-byte groups, called **words**. It names a word by the address of the first byte in the group.

| Purpose | Bytes occupied | Address sent | Value before the program |
| --- | --- | --- | --- |
| First reading | 0, 1, 2, 3 | 0 | 3 |
| Second reading | 4, 5, 6, 7 | 4 | −2 |
| Third reading | 8, 9, 10, 11 | 8 | 7 |
| Result | 12, 13, 14, 15 | 12 | 0 |

Run your finger along the second row. The CPU sends **4** as an address. The memory returns **−2** as data. Loading a word at 1 would overlap two readings. Our teaching processor accepts only **aligned** word accesses, so each starting address must be a multiple of four.

#### From a Python list to a byte address

Suppose the readings start at byte 32 instead. The starting address is the **base**. How far we move from there is the **offset**. Python counts elements from zero. Hardware counts the bytes we pass on the way to the desired element.

```python
readings = [3, -2, 7]
base = 32
i = 1
address = base + 4 * i    # 36
value = readings[i]       # -2
```

The multiplication converts an element count into a byte count. The addition places that offset inside the correct array. We’re modeling a packed array of four-byte integers here. Python’s own list storage is a separate implementation detail.

#### What crosses the connection?

A **port** is the collection of signals that lets two circuits communicate. The CPU sets the address, specifies read or write and, for a write, supplies the value. On a read, memory supplies the value. For the moment assume every request finishes before the next one begins.

In our original layout, write `R4` for “read the word starting at byte 4” and `W12=8` for “write the value 8 into the word starting at byte 12.” A list of requests in time order is a **trace**. The entire morning now fits on one line.

```text
R0       R4       R8       W12=8
 ↓        ↓        ↓          ↓
 3       −2        7      save total
```

**Try it** · Move the first reading to byte 32. Keep the three readings together and the result immediately after them. Write the four requests. Which parts of the calculation changed?

<details class="cpu-check"><summary>Show the reasoning</summary>

The requests become `R32, R36, R40, W44=8`. Moving the array changes the addresses. The three values, their order and the arithmetic stay the same. The final word occupies bytes 44 through 47.

</details>

This is everything the data memory needs to see. The processor also has to run the loop, decide when to stop and keep the running total alive. Let’s separate that work from the four data requests.

## Locate the output word
id: output_address
minutes: 4
difficulty: medium
summary: Apply the difference between counting elements and counting bytes.
concepts: word, byte address, offset

A station keeps five four-byte readings starting at byte 48. The next word holds their sum. What starting byte address must the store use? Enter a decimal integer.

### Answer
- 68

### Hints
- Start at 48 and move forward one whole word for each reading.

### Explanation
The readings start at 48, 52, 56, 60 and 64. The fifth word fills bytes 64 through 67. The next available address is 48 + 5 × 4 = 68.

## Read the loop through the eyes of memory
id: sensor_loop
minutes: 16
summary: Match a familiar loop to RISC-V instructions and discover why fifteen instructions produce four data requests.
concepts: RISC-V, register, instruction, program counter, trace

Go back to the original layout starting at byte 0. If you were writing the computation in Python you might express it like this.

```python
total = 0
for reading in [3, -2, 7]:
    total = total + reading
result = total
```

The loop hides some decisions. Where do we remember which reading comes next? How do we recognize the end? To see that work, we’ll run the same algorithm in **RISC-V**, the instruction set our processor understands.

#### Give each register one job

Our CPU has 32 registers, named x0 through x31. Each holds a 32-bit value. The special register x0 always reads as zero. In this experiment the others start at zero too. We only need four of them.

| Register | Meaning in this loop | Starting value before the first load |
| --- | --- | --- |
| x1 | address of next reading | 0 |
| x2 | address where readings end | 12 |
| x3 | running total | 0 |
| x4 | latest reading | 0 |

The **program counter** (PC) holds an instruction address. We keep instructions in a separate read-only memory. Each instruction in this example is four bytes long. This means instruction address 4 and data address 4 are in different memories. They can hold entirely different things.

#### Read one instruction slowly

At PC 4 the instruction is `lw x4,0(x1)`. Read `lw` as “load word.” The destination is x4. The expression `0(x1)` means to take the address in x1 and add a byte offset of zero. On the first trip x1 holds 0, so the CPU requests R0 and puts 3 in x4. On the second trip the **same instruction** requests R4 because x1 has changed.

Here is the whole program. The left column is the instruction address. The right column translates each instruction into a single action.

```text
 0   addi x2,x0,12     x2 = 0 + 12
 4   lw   x4,0(x1)     load the reading at x1
 8   add  x3,x3,x4     add the reading to the total
12   addi x1,x1,4      move ahead by four bytes
16   bne  x1,x2,-12    if unequal, go back to PC 4
20   sw   x3,12(x0)    store the total at byte 12
24   jal  x0,0         jump to self, our stopping signal
```

The `i` in `addi` means the instruction supplies a constant, called an immediate. The branch `bne` tests whether two registers differ. When they do, the processor adds −12 to the branch’s own address, 16, to get 4. Otherwise it continues at 20.

#### Watch the first two trips

The picture starts after the first instruction. Press **Step**. Look at x4 and the highlighted word in RAM. Press again. The total in x3 changes and memory says **Bypass**, meaning this instruction needs no data from RAM. Each step here shows one complete instruction. We’ll count individual clock cycles later.

```widget
rv-core step=1
```

Step through the branch at instruction 5. The next PC is 4. Stop at instruction 6 and compare the load with instruction 2. Then use **Store** to jump to the moment the result is written. The table below lets you check the intervening arithmetic.

| After adding | Latest reading x4 | Total x3 | Next address after increment | Branch decision |
| --- | --- | --- | --- | --- |
| First | 3 | 3 | 4 | go back |
| Second | −2 | 1 | 8 | go back |
| Third | 7 | 8 | 12 | continue to store |

The loop executes one setup instruction, three trips of four instructions each, one store and one stopping jump. That makes 15. Only the three loads and the store use the data port. An **instruction trace** records all fifteen instructions. A **data trace** records our four requests.

**Try it** · At instruction 6, which of these is 4 and which is −2 — the PC of the load, x1, or x4 after the load? Why do the first two happen to match?

<details class="cpu-check"><summary>Show the reasoning</summary>

The instruction is at PC 4. The second reading is also at data address 4, which is held in x1. The value copied into x4 is −2. Move the readings to another data address and the instruction can remain at PC 4. The matching numbers were a coincidence.

</details>

Now that you can trace the program, build the memory it reads. The first challenge is storing a negative temperature change in four unsigned bytes.

## Milestone 1 · Make memory remember the morning
id: word_lab
minutes: 38
summary: Build the RAM that will sit below your cache for the rest of the course.
concepts: little endian, Python, byte array

The CPU diagram gave us a word whenever we asked for one. Let’s take away that convenience. Imagine you open the memory chip and all you have are 1,024 slots holding numbers from 0 to 255. How do you fit a negative reading into those slots and recover the same bits later?

#### Spread one word over four bytes

A hexadecimal digit stands for four bits. The digits A through F stand for ten through fifteen. Two digits fit exactly in one byte. Python writes hexadecimal numbers with a `0x` prefix. Take `0x12345678`. The rightmost pair, 78, is the least significant byte. Changing this byte changes the value by at most 255. Changing the leftmost byte by one changes the value by 256³.

Our memory is **little endian**. It places the least significant byte at the lowest address. This is a convention both ends must agree on.

| Address | 4 | 5 | 6 | 7 |
| --- | --- | --- | --- | --- |
| Byte in hex | 78 | 56 | 34 | 12 |
| Weight | 1 | 256 | 65,536 | 16,777,216 |

To decode the word, multiply each byte by its weight and add. In Python, `int.from_bytes(chunk, "little")` performs exactly that sum. To pack a positive integer back into bytes, use `value.to_bytes(4, "little")`.

#### Where does the minus sign go?

There is no separate sign field in our RAM. We keep the remainder modulo 2³². Think of the possible 32-bit values as a counter that wraps after 4,294,967,295. Two counts before zero is 4,294,967,294, or `0xfffffffe`. That is the two’s-complement representation of −2. A bitwise AND with `0xffffffff` keeps exactly the low 32 bits. Add 3, that unsigned pattern and 7, keep the low 32 bits again and you recover 8.

#### Open the project once

[Download the ten-milestone kit](/static/cache-lab.zip). Extract it to one working directory and keep using that directory. Start a terminal there. The first six milestones need only Python 3.10 or newer. Run `python3 project.py 1`. The first run should point to an unfinished method. That is your starting point. The Practice editor grades separate short exercises. Save your project work in the extracted files.

Open `model.py`. In Python, `self` means this particular object. Each `Ram` object owns a `bytearray` named `self.bytes`. A slice `self.bytes[a:a+4]` includes a and stops just before a+4. The supplied `address` check rejects an unaligned or out-of-range word before anything changes.

1. Fill in both **TODO 1** methods. A write packs the masked value into the four-byte slice. A read returns an unsigned integer.
2. Run `python3 project.py 1` again. The check writes a word at the top of memory and adds the three readings.
3. In `report.md`, predict the bytes at 4 through 7 for −2. Inspect `list(Ram([3,-2,7]).bytes[4:8])` in a Python session after `from model import Ram`.

`python3 project.py 1 --reference` runs a known-good version separately. It never overwrites your file. Later checkpoints retest earlier work, so keep your code and your report together.

**Try it** · A test writes 0 and reads it back successfully. Why could both packing and unpacking still be wrong? Pick a better input.

<details class="cpu-check"><summary>Show the reasoning</summary>

Zero has four identical bytes. Even reversing all four bytes preserves it. Write 0x12345678 and inspect the raw bytes for 78, 56, 34, 12 in hexadecimal. Checking only a round trip can let two matching mistakes cancel.

</details>

Your RAM now gives the right answer. We still haven’t accounted for the time needed to extract those four bytes from a physical array.

## Recover a word without a library call
id: unpack
minutes: 24
difficulty: medium
summary: Recover a word without a library call.
concepts: endianness, two’s complement

Four integers in `octets` are bytes in increasing address order. Return the 32-bit word as a signed Python integer. Use the byte weights above. If the unsigned result is at least 2³¹, subtract 2³². For example, [254,255,255,255] represents −2.

### Starter
```python
def solve(octets):
    pass
```

### Solution
```python
def solve(octets):
    u = sum(b * 256**i for i,b in enumerate(octets))
    return u - (1<<32) if u >= (1<<31) else u
```

### Tests
```python
solve([254,255,255,255]) == -2
solve([120,86,52,18]) == 305419896
solve([0,0,0,128]) == -2147483648
solve([255,255,255,127]) == 2147483647
solve([0,1,0,0]) == 256
solve([0,0,0,0]) == 0
```

### Hints
- Use the index as the exponent, starting with zero.

### Editorial
Signed interpretation changes only the top half of the unsigned range. Decoding bytes and interpreting the result are distinct operations.

## When is it worth keeping a copy?
id: first_cache
minutes: 16
summary: Calculate the cost of waiting for data and predict when fetching neighboring words helps.
concepts: latency, clock cycle, cache line, hit, miss

The instruction after each load adds the latest reading to the total. Could that addition start before the reading arrives? Try doing the second addition with only the running total of 3. The answer depends on whether the missing reading is −2 or something else. This is a **data dependence**. The processor must wait for the value.

#### Put a price on the wait

A **clock cycle** is the time between successive ticks of the processor’s clock. **Latency** is the time from asking for something to getting it. To make the cost visible, imagine a memory that spends five cycles preparing a request and one cycle delivering each word. For now count just the time spent on the three loads. Leave the final store and arithmetic aside so that both designs do the same work.

Three separate reads mean paying the five-cycle preparation cost three times. Each takes 5 + 1 = 6 cycles, for **18 cycles** in total.

#### Try one larger request

Place a small, fast memory between the CPU and main RAM. This is the cache. When the CPU requests the first reading, the cache checks whether it already has the word. If it does, we call that a **hit**. If it doesn’t, we call it a **miss**.

On a miss our design fetches a group of four neighboring words, called a **cache line**. Four words occupy 16 bytes. Fetching the line starting at 0 gives us all three readings and the old contents of the result space. A transfer that brings a line into the cache is called a **fill**.

| Action | What the hardware does | Cycles |
| --- | --- | --- |
| R0 | check the empty cache | 1 |
| Still R0 | prepare once and bring in four words | 5 + 4 |
| Still R0 | check again and return 3 | 1 |
| R4 | find −2 in the cache | 1 |
| R8 | find 7 in the cache | 1 |

The first load took **11** cycles, almost twice the original six. But the next two loads each took just one. The total fell from 18 to **13**. If we had stopped after the first reading, the cache would have made us slower. The benefit comes from what the program does next.

#### Test your prediction

Each colored segment below shows how many cycles a task takes. Compare the purple preparation time on the two paths. Move **Readings used** down to one, then increase it one step at a time. The direct path pays for preparation every time. The cache spends that time once and uses its copy for the remaining reads.

```widget
cache-cost count=3 setup=5
```

Now keep all three readings and turn the preparation time down to zero. The direct path wins. There is no longer any preparation time to save, and the cache still fetches one word we didn’t read. This is why we’ll measure several programs before deciding which cache design is best.

#### Keep the assumptions with the numbers

This example assumes a five-cycle preparation delay followed by one word per cycle. In the hardware lab we’ll start with a RAM that can deliver the first word immediately and then introduce pauses ourselves. Setting the preparation cost above to zero makes the first load take 1 + 4 + 1 = 6 cycles in that model.

**Try it** · Suppose the program needs only the first two readings. How many cycles do two separate loads take? How many with the cache? When do we first break even?

<details class="cpu-check"><summary>Show the reasoning</summary>

Separate reads take 2 × 6 = 12 cycles. The first cached load costs 11 and the second costs one, also 12. The third use is where we first save time. If the second word had belonged to a different, absent line, another miss could have made the result worse.

</details>

Before implementing that fast copy, let’s open up the memory itself. What makes an array small enough to respond in one cycle?

## Decide whether the copy paid off
id: reuse_saving
minutes: 5
difficulty: medium
summary: Compare three direct reads with a fill followed by two hits.
concepts: latency, cache line, hit, miss

Read the three words starting at byte addresses 0, 4 and 8. This time RAM takes eight cycles to prepare a request, then one cycle per word. An uncached read requests one word. A cache miss spends one cycle checking, fetches four words together and spends a final cycle returning the requested word. Each subsequent hit costs one cycle. Starting empty, how many cycles does the cache save across all three loads? Enter a decimal integer.

### Answer
- 11

### Hints
- The first cached read pays the preparation cost once. The other two reads use the copy.

### Explanation
Three direct reads take 3 × (8 + 1) = 27 cycles. The first cached read takes 1 + 8 + 4 + 1 = 14 cycles. With two hits the total is 16, saving 11 cycles. Larger preparation delays make sharing that cost more valuable.

# 2 · Inside physical memory
Read a cell, open a DRAM row and route every legal address through your own decoder.

## Why move sixteen bytes to read four?
id: hierarchy
minutes: 14
summary: Connect circuit costs to spatial reuse and predict useful bytes per transfer.
concepts: SRAM, DRAM, locality, bandwidth

We gave the cache a one-cycle lookup and made the main memory take longer. Could we just make the entire memory as fast as the cache?

Picture a small rectangular grid of bits. To read one location, the address goes into a **decoder**, a circuit that activates the appropriate row. A second selection picks the requested data from that row. If you double the number of rows, you need to distinguish more locations and connect more cells to the wires that carry their values.

Those wires have an electrical cost. A longer wire generally needs more charge to change its voltage. Delivering that charge takes time. Designers can divide the array into smaller banks, but then they need circuitry and wires to choose among the banks. A small array beside the CPU can keep the common path short. A large memory can devote more of its area to storing bits. Putting the two together gives us a **memory hierarchy**.

| Level in our machine | What it holds | Who chooses its contents |
| --- | --- | --- |
| Registers | current reading and running total | program instructions |
| Data cache | copies of recently requested groups of words | cache controller |
| Main RAM | space for all readings and the output | addressed by the memory system |

A load first asks the cache. If it misses, the controller requests data from the next level down. In later lessons we’ll call that level **lower memory**. In this project it’s RAM.

#### What happens on a read

A typical **static RAM (SRAM)** cell uses two inverters, circuits that turn a 0 into a 1 and a 1 into a 0. Connect each output to the other input and the pair can reinforce either of two stable states. It remembers one bit while powered. A row-select wire called a word line connects selected cells to shared wires called bit lines. The read circuit senses a small voltage difference on those wires.

In a typical **dynamic RAM (DRAM)** cell a transistor controls access to a tiny store of charge called a capacitor. This compact cell can hold one bit, but charge leaks. The memory periodically restores it in a process called refresh. When we open a row for reading, circuits called sense amplifiers detect the bits and restore their charge. They also keep the row’s contents available for nearby reads. We’ll time those reads later in this chapter.

A small on-chip SRAM and a larger DRAM therefore offer different tradeoffs. SRAM spends more devices per bit. DRAM rewards useful work in an open row. A **cache line** is the unit our controller moves. A physical DRAM row is a separate, typically much larger structure. Our test RAM deliberately abstracts away row timing.

#### Two kinds of reuse

**Temporal locality** means returning soon to the same data. A counter updated a hundred times has it. **Spatial locality** means touching nearby data. Our three adjacent samples have it even though we never read a sample twice. A program that jumps to a fresh, distant address on every access may show neither.

A 32-bit port moves four bytes on each successful transfer, called a **beat**. A 16-byte line takes four beats. A stream reading all four words uses 16 of 16 fetched bytes. A stream reading only the first word of every fresh line uses 4 of 16. Counting useful unique bytes per fill separates spatial use from repeated hits on one word.

#### A cost you can compute

Return to the five cycles of preparation we assumed earlier. Four separate word requests kept RAM busy for 4 × (5 + 1) = 24 cycles. Asking for the four words in one **burst** keeps it busy for 5 + 4 = 9 cycles. Here we’re measuring the RAM port alone, so we leave out the two cache checks. If the other three words go unused, you paid three extra cycles plus space in the cache. This illustrative burst model differs from the per-beat delays you will implement later.

**Try it** · Eight loads visit addresses 0, 8, 16, 24, 32, 40, 48 and 56. Starting empty, how many useful bytes arrive per line?

<details class="cpu-check"><summary>Show the reasoning</summary>

Four lines arrive for 64 transferred bytes. The CPU uses two different four-byte words per line, so 8 bytes per line are useful. Repeating the same scan before eviction adds temporal hits without changing that first-pass fraction.

</details>

Locality tells us which data to bring closer. Let’s examine what it takes to keep just one bit in that fast memory.

## Read a bit without changing it
id: sram
minutes: 21
summary: Follow a six-transistor cell from precharge to sensing and estimate the cost of a longer column.
concepts: SRAM, bit lines, read stability

When your Python code reads the same byte twice you expect the same result. In a circuit that promise takes work. Attaching a tiny storage node to a large wire can change the voltage on the very node you are trying to measure.

#### Six switches for one bit

A CMOS inverter uses a pair of transistors to pull its output toward high or low. Two inverters connected in a loop therefore use four transistors. Their internal nodes, Q and Q′, hold opposite values. Two more transistors connect these nodes to the vertical bit lines BL and BL′. Both access transistors share a horizontal control wire called the word line (WL). That makes six transistors per stored bit in this conventional design.

Start with Q = 1. Step from precharge to selection. When the word line rises, the side storing zero starts pulling its bit line down. The other wire stays near its original high voltage. A **differential sense amplifier** decides which wire is higher. It can decide before either wire has moved through a full logic swing.

```widget
cache-cell
```

Change the stored bit and step again. The side that discharges should swap. The picture represents the access switches and the feedback pair as a latch. It omits the separate write drivers. To write, the drivers force opposite levels onto the bit lines while the word line connects them to the cell. They must overcome the previous state. During a read the cell must resist being disturbed. That tension influences transistor sizing.

#### Turn a small voltage into a time estimate

Capacitance C measures the charge needed per volt. To move a wire by ΔV, move charge Q = C × ΔV. A current I moves I units of charge each second. Under an approximate constant discharge current, time is C × ΔV / I.

For a 100 femtofarad wire, 0.1 volt of swing and 20 microamps, use 100 × 10⁻¹⁵ × 0.1 / (20 × 10⁻⁶) seconds. That is 0.5 nanoseconds. Double the wire capacitance and you get 1 nanosecond. This estimate covers discharge only. A full lookup also pays for decoding, sensing, comparison and data selection.

**Try it** · If the sense amplifier could reliably detect half the original voltage difference, would the whole cache become twice as fast?

<details class="cpu-check"><summary>Show the reasoning</summary>

Only the modeled discharge time halves. For example, if all other logic takes 0.8 ns, the full path goes from 1.3 ns to 1.05 ns. Smaller signals also leave less room for noise and mismatch.

</details>

SRAM invests six devices in keeping a bit stable. For a much larger memory, can we afford to trade away that stability to store more bits per unit area?

## Estimate bit-line discharge time
id: sense_time
minutes: 9
difficulty: medium
summary: Estimate bit-line discharge time.
concepts: capacitance, timing

A bit line has 150 femtofarads of capacitance. A constant 30 microamps discharges it by 80 millivolts. How many picoseconds does the discharge take? One picosecond is 10⁻¹² seconds. Enter a decimal integer.

### Answer
- 400

### Hints
- Convert 80 millivolts to 0.08 V.

### Explanation
150 × 10⁻¹⁵ × 0.08 / (30 × 10⁻⁶) gives 4 × 10⁻¹⁰ seconds or 400 picoseconds.

## Recover a bit from a tiny change in voltage
id: charge
minutes: 20
summary: Derive charge sharing and explain why an activated row must be restored.
concepts: DRAM, charge sharing, refresh

The station has collected years of data. A compact DRAM cell can store a bit using one access transistor and a capacitor. Imagine the capacitor as a conductor carrying a small amount of charge relative to a reference. The difficult part is sensing that charge on a much larger bit line.

#### Predict the voltage before sensing

Use an ideal 1 V supply. We represent a one with 1 V and a zero with 0 V. Start the bit line halfway between them at 0.5 V. Let the cell capacitance be C and the bit-line capacitance 9C. Before connection, total charge for a one is C × 1 + 9C × 0.5 = 5.5C.

Open the access transistor. Before the amplifier acts, both conductors share a voltage V. Their combined capacitance is 10C. Equal charge before and after gives 10C × V = 5.5C. Thus **V = 0.55 V**. For a zero the same calculation gives 0.45 V. A mere 50 millivolts on either side of the reference separates the outcomes from the decision boundary.

```widget
cache-charge
```

Increase the capacitance ratio. More of the final voltage is determined by the large line that started at 0.5 V. The sign of the difference still identifies the bit in the ideal model. Real sensing circuitry must distinguish the difference despite noise.

#### Why reading entails a write

The cell that started at 1 V is now near 0.55 V. Simply isolating it would leave a weak one. The sense amplifier drives the small difference toward full logic levels while the cell is still connected. In doing so, it restores the cell and holds a copy in the row buffer. Restoration after opening a row and scheduled refresh to compensate for leakage are related operations with different triggers.

A whole row shares one selection wire. Opening that row places many bits in sense amplifiers at once. Paying that activation cost once and requesting several columns explains the burst savings we calculated earlier.

**Try it** · Suppose the line has 19 times the cell capacitance. What voltage do you expect for a stored zero, just before amplification?

<details class="cpu-check"><summary>Show the reasoning</summary>

The shared charge is 19C × 0.5 = 9.5C. Divide by 20C to get 0.475 V, or 25 mV below the reference. Doubling total capacitance halved the signal.

</details>

Now that you know what it means to open a row, compare two schedules that read exactly the same data.

## Find the largest safe capacitance ratio
id: charge_margin
minutes: 9
difficulty: hard
summary: Find the largest safe capacitance ratio.
concepts: noise margin, algebra

The ideal cell starts at 1 V and the bit line starts at 0.5 V. A sense circuit needs at least 20 millivolts above the reference. What is the largest whole-number ratio of bit-line capacitance to cell capacitance that meets the requirement? Enter a decimal integer.

### Answer
- 24

### Hints
- Subtract the reference from the weighted average. The remaining swing is 0.5 / (1 + ratio) volts.

### Explanation
Require 0.5 / (1 + ratio) ≥ 0.020. Rearranging gives 1 + ratio ≤ 25, so the largest ratio is 24.

## Price a partially used burst
id: burst
minutes: 6
difficulty: medium
summary: Price a partially used burst.
concepts: burst, latency

A row activation costs 18 cycles once per burst. Each returned word adds 2 cycles including the first. Read three adjacent words using one four-word burst. How many cycles do you save versus three separately activated one-word bursts? Enter a decimal integer.

### Answer
- 34

### Hints
- Charge for the unused fourth beat too.

### Explanation
Independent accesses cost 3 × 20 = 60 cycles. The four-word burst costs 18 + 8 = 26. The saving is 34.

## Why four reads can cost 19 or 33 cycles
id: dram
minutes: 16
summary: Turn a lower-memory request stream into a timed command schedule.
concepts: DRAM, row buffer, scheduling

The controller treats a pause as an input. What might cause one? Follow a miss beyond the cache into a bank of dynamic RAM. Each bank has a **row buffer** that holds the contents of one open row. Reading another column of that same row can be much cheaper than switching rows.

Use a deliberately small model with one bank, 64 bytes per DRAM row and four 16-byte cache blocks per row. Each request below asks for one complete block. The bank begins closed. Only one command runs at a time.

| Command | Effect | Cycles in this example |
| --- | --- | --- |
| PRE · precharge | close the previous row and prepare bit lines | 3 |
| ACT · activate | open the selected row into the buffer | 4 |
| RD · read | transfer one block from the open row | 2 |

A closed bank needs ACT and RD. A row hit needs only RD. A row conflict needs all three commands. These are illustrative costs for a separate lower-level model. Our RTL still transfers one 32-bit word per accepted beat.

```widget
cache-dram grouped=0 pre=3
```

#### Reorder the same four requests

In arrival order, addresses 0, 64, 16 and 80 alternate between rows 0 and 1. Each address names a different block. The first access costs six cycles and each later switch costs nine. Select **Group by row**. Serve 0 and 16 together, then 64 and 80. One switch remains. The first word requested from the second row now waits behind an extra read even though total time falls.

A scheduler needs several pending independent requests to have this choice. The earlier blocking CPU cannot generate that queue alone. Multiple masters or multiple outstanding misses can. Each response must find its original requester, and dependent operations must retain required ordering. A policy that keeps serving row hits indefinitely can starve an older conflict. An age limit is one way to bound that unfairness.

The model omits refresh, command overlap across banks, minimum active times and shared-bus contention. Use it to explain the cost of switching, then state those assumptions whenever you quote the improvement.

**Try it** · Set precharge to five cycles. How many cycles does grouping save, and why is the saving larger?

<details class="cpu-check"><summary>Show the reasoning</summary>

Arrival order takes 6 + 3 × 11 = 39 cycles. Grouped order takes 6 + 2 + 11 + 2 = 21. The saving is 18 cycles. Two avoided switches now save five precharge cycles and four activation cycles each.

</details>

Try the bank scheduling problem, then build the address decoder that will route requests into the cache.

## Measure row-buffer pressure across banks
id: row_buffer
minutes: 18
difficulty: hard
summary: Measure row-buffer pressure across banks.
concepts: DRAM, bank mapping

Requests are already **block numbers**. Map block b to bank `b % banks`. In that bank, its row is `(b // banks) // 4`. All banks begin closed and retain their open rows independently. Serialize requests in order. Charge 3 for precharge on a row change, 4 to open a row and 2 per read. Return `[cycles, row_hits, precharges]`.

### Starter
```python
def solve(blocks, banks):
    pass
```

### Solution
```python
def solve(blocks, banks):
    opened = [None]*banks
    cycles = hits = closes = 0
    for b in blocks:
        i = b % banks
        row = b//banks//4
        if opened[i] == row:
            hits += 1
        else:
            if opened[i] is not None:
                cycles += 3
                closes += 1
            cycles += 4
            opened[i] = row
        cycles += 2
    return [cycles,hits,closes]
```

### Tests
```python
solve([0,4,1,5],1) == [33,0,3]
solve([0,1,4,5],1) == [19,2,1]
solve([0,1,2,3,4,5,6,7],2) == [24,6,0]
solve([0,1,8,3,0],2) == [32,1,2]
solve([],4) == [0,0,0]
solve([0,0,0],1) == [10,2,0]
```

### Hints
- Represent a closed bank with a distinct sentinel. Row zero is a valid open row.

### Editorial
Visiting another bank does not close the first one. Keep one remembered row per bank, even in this serial timing model.

## Milestone 2 · Turn a byte address into a route
id: route_lab
minutes: 35
summary: Implement a reversible decoder and test it across every legal address before using it in the cache.
concepts: decoder, quotient, remainder

A useful property of a memory request is that you can describe the same location in two ways. Software names a byte address. Hardware selects a group, a position inside that group and a word. You need to be able to go both ways before a cache can safely replace anything.

#### Make a map with four columns

Group RAM into 16-byte blocks, each containing four words. Write block numbers down a page in rows of four.

```text
              column 0    column 1    column 2    column 3
group 0           0           1           2           3
group 1           4           5           6           7
group 2           8           9          10          11
```

We will call a column a **set** and the group number the **tag**. Blocks sharing a column are candidates for the same storage. This table describes the cache’s placement rule. The physical DRAM rows in the previous lesson are a separate matter.

For address 92, use Python’s `divmod(92,16)` to get (5,12). That means block 5 and a byte offset of 12. Dividing 12 by four selects word slot 3. Read block 5 from the table. It lies in column 1 of group 1. The answer is tag 1, set 1, slot 3.

#### Implement and invert

In `model.py` find TODO 2. `divmod(b, sets)` gives the group and column for any positive set count. The quotient is also written `b // sets` and the remainder `b % sets`, read as “b modulo sets.” Return a tuple in the order `(tag, index, slot)`. The supplied guard already rejects invalid requests.

In `join`, rebuild the block number by multiplying the tag by the set count and adding the index. Convert that block number to a byte base. Add the byte offset for the desired word. Keep the word size and block size separate.

Run `python3 project.py 2`. The test independently checks the fields and also verifies that decoding and rebuilding every aligned byte address gives the original address for 1, 2, 4 and 8 sets. Document why a round trip alone might miss a pair of matching implementation errors.

**Try it** · Keep address 92 but reduce the set count to two. Which fields change? Does the byte address returned by join change?

<details class="cpu-check"><summary>Show the reasoning</summary>

Block 5 divided by two gives tag 2 and set 1. Slot 3 stays the same. Rebuilding gives 16 × (2 × 2 + 1) + 4 × 3 = 92. The block still refers to exactly the same bytes.

</details>

We can now route a request. Next we’ll install one line per set, starting with reads only, and see when the fast copy pays for itself.

# 3 · Build the first cache
Turn a block number into a hardware lookup. Verify a cache that can fetch and hold a complete line.

## Which line can hold address 92?
id: address_map
minutes: 18
summary: Derive four address fields from geometry and reconstruct the victim address.
concepts: tag, index, block offset, alignment

So far, our morning’s readings have occupied a single cache line. Suppose we now ask for another hour at byte 16. We could immediately throw away the first line, but that would make it expensive to revisit the morning. Instead, let’s build room for four lines.

Draw four rows, each holding four words. The **data capacity** is 4 × 4 × 4 = 64 bytes. RAM contains 64 blocks of 16 bytes. We number blocks, rows, slots and bits from zero, with bit 0 the least significant. A block is an aligned interval of addresses in RAM. A line is a slot where one block can reside. A direct-mapped cache gives every block exactly one possible row.

Give block 0 to row 0, block 1 to row 1 and so on through block 3. For block 4, start again at row 0. Blocks 0 and 4 now compete for space. When we open row 0 we’ll need a label to tell us which block is there.

#### Divide twice

For a byte address A, divide by 16. The quotient names the block and the remainder gives the offset inside it. Now divide the block number by four. The remainder chooses the row and the quotient is the **tag** stored there. For A = 92, block 5 begins at 80. It maps to row 1 with tag 1. Offset 12 selects word 3.

```widget
cache-map addr=92
```

Press **−64** to move from 92 to 28, then **+64** to return. In the picture the colored digits are bits. Each group is a binary number. For example, the word field 11 means 1 × 2 + 1 × 1 = 3. The same wires select a row and word in both cases. The tag comparison is the only thing distinguishing the two blocks once the row is valid.

| Bits of A | Width | Job |
| --- | --- | --- |
| 9 through 6 | 4 | identify one of 16 blocks competing for this row |
| 5 through 4 | 2 | select one of four rows |
| 3 through 2 | 2 | select one of four words |
| 1 through 0 | 2 | byte within a word, zero for this CPU |

Four choices require two bits because 2² = 4. A right shift discards low bits, and a bitwise AND with 3 keeps the lowest two. Thus `(A >> 4) & 3` selects the row. Check alignment and the 1 KiB range **before** discarding bits. Address 1024 would otherwise impersonate 0.

#### What will happen to the previous occupant?

Suppose the requested block needs a row that already holds a different block. The controller must remove the previous occupant, a process called **eviction**. We’ll call the outgoing line the **victim**. If that line is dirty, the controller must first write it to the place it came from. The old tag is the only record of which of the competing blocks owns those four words.

#### Run the decoder backwards

Given stored tag t, selected row r and transfer number j, a write to RAM goes to `64*t + 16*r + 4*j`. Concatenating the fields is equivalent because their bit positions never overlap. This inverse calculation becomes critical when an incoming request wants the same row as a modified block.

**Try it** · What addresses must be written if a miss at 92 replaces tag 6 in row 1?

<details class="cpu-check"><summary>Show the reasoning</summary>

The old base is 6 × 64 + 16 = 400. Write 400, 404, 408 and 412. Using the incoming tag would overwrite bytes starting at 80 before reading them.

</details>

Let’s implement both directions and count the bits that make a lookup trustworthy.

## Build a reversible address decoder
id: split_address
minutes: 18
difficulty: medium
summary: Build a reversible address decoder.
concepts: geometry, bit fields

For a direct-mapped cache with power-of-two row count `rows` and power-of-two line size `size` in bytes (at least four), return `[tag, row, word, old_base]` for aligned byte address `a`. Use `old` as the victim tag. Return `[]` for misaligned or out-of-range a. The byte address space has `limit` bytes, always a multiple of size.

### Starter
```python
def solve(a, rows, size, old, limit):
    pass
```

### Solution
```python
def solve(a, rows, size, old, limit):
    if a < 0 or a >= limit or a % 4:
        return []
    block, offset = divmod(a, size)
    tag, row = divmod(block, rows)
    return [tag, row, offset//4, (old*rows+row)*size]
```

### Tests
```python
solve(92,4,16,6,1024) == [1,1,3,400]
solve(1020,4,16,0,1024) == [15,3,3,48]
solve(0,1,4,9,256) == [0,0,0,36]
solve(300,8,32,2,4096) == [1,1,3,544]
solve(1024,4,16,0,1024) == []
solve(-4,4,16,1,1024) == []
solve(9,4,16,3,1024) == []
```

### Hints
- Start by dividing the byte address by the line size.

### Editorial
The remainder of each division names a position. Recombine the selected row with the old quotient to recover the victim base.

## A tag match can lie
id: lookup
minutes: 13
summary: Construct a hit predicate and determine what must be initialized on reset.
concepts: valid, dirty, metadata, hit time

In the address lesson we used the tag as a label for a block. Before trusting it, consider the instant the weather station powers up. Nobody has loaded any readings yet. What should the controller do with the labels left in its storage?

Power up a simulation where every tag happens to be zero. The first load is R0. Its requested tag is zero too. If equality alone meant a hit, the very first answer could come from uninitialized storage.

In the row display, each slot can start empty. A line with a block’s data will be called **resident**. We will initially implement reads only. Keep one more bit per line for Chapter 5, when stores can make the local copy newer than RAM. We call such a line **dirty**.

#### Record when the data is ready

Each row gets a **valid** bit. Set it only when all four words and their shared tag belong together. Reset clears valid. The data array may contain anything in an invalid row. A second bit, dirty, records whether the line owes RAM a write. A store can set dirty even when the bits stored are identical to the previous value. The bit tracks an obligation, so comparing every written word to RAM is unnecessary.

| Valid | Tags equal | Dirty | Consequence of a read |
| --- | --- | --- | --- |
| 0 | either | ignored | fetch the block |
| 1 | yes | either | return selected word |
| 1 | no | 0 | replace directly |
| 1 | no | 1 | preserve the outgoing data first |

The lookup combines three independent questions. Is there a request? Is this row valid and tagged correctly? Is the controller in its lookup state? Only when all are true can the CPU complete an access. A hit during a transfer must never escape as a completion.

#### Count cost on two axes

The tag, valid bit and dirty bit describe the data stored in each line. Together they are **metadata**. Our four tags need 16 bits total. Four valid and four dirty bits add eight more. The data array holds 512 bits, so overhead relative to data is 24 / 512 ≈ 4.69%, excluding control state and wiring. If we covered all 32 address bits, the tag would grow to 26 bits per row.

The timing cost matters too. Reading tags and data in parallel can overlap work. A late tag match still has to qualify the selected result before the next clock edge. The project assumes that path fits in one cycle. A real synchronous memory macro may require another stage.

**Try it** · A designer resets only valid and leaves dirty unknown. Can the controller drain a row merely because dirty reads as one?

<details class="cpu-check"><summary>Show the reasoning</summary>

No. The guard for a dirty eviction is valid AND dirty AND a tag mismatch during a request in lookup. A reset row owns no data. The supplied design also clears dirty to make traces easier to read.

</details>

We can now test a cold read sequence, then implement lookup and fill in the same Python file as the decoder.

## Predict the first miss of each line
id: first_hits
minutes: 24
difficulty: medium
summary: Predict the first miss of each line.
concepts: direct mapping, locality

For aligned byte addresses in `addresses`, return a list of zero-based positions of misses in a cold direct-mapped cache with four 16-byte lines. No writes occur. Example: [12,0,64,4] misses at positions [0,2,3].

### Starter
```python
def solve(addresses):
    pass
```

### Solution
```python
def solve(addresses):
    rows = [None]*4
    indices = []
    for i,a in enumerate(addresses):
        b = a//16
        if rows[b%4] != b:
            indices.append(i)
            rows[b%4] = b
    return indices
```

### Tests
```python
solve([12,0,64,4]) == [0,2,3]
solve([0,4,8,12]) == [0]
solve([0,16,32,48,12,20]) == [0,1,2,3]
solve([1020,60,1020]) == [0,1,2]
solve([]) == []
```

### Hints
- Use None as the initial block identity. Block 0 is legal.

### Editorial
A direct row holds one block identity. Store the whole block number in software to avoid a separate tag calculation.

## Measure the useful fraction of a fill
id: scan_bytes
minutes: 9
difficulty: medium
summary: Measure the useful fraction of a fill.
concepts: spatial reuse, traffic

From empty, visit 0, 0, 4, 16, 20, 20, 32, 36. Each fill fetches 16 bytes. Count each distinct requested word once within its line. What percentage of fetched bytes is useful? Enter a decimal integer.

### Answer
- 50

### Hints
- Repeated use of a word helps temporal locality, but count its four bytes only once.

### Explanation
Three lines deliver 48 bytes. Six distinct words use 24. The fraction is 24/48.

## Milestone 3 · Build a read-only cache
id: read_lab
minutes: 44
summary: Complete find and fill, then check the exact bus addresses against a running simulator.
concepts: lookup, fill, cold start

Until now an address has been a number to decode. Let’s make the answer depend on history. R12 followed by R0 should cause only one fill. R12 followed by R64 and then R0 should cause three. Before writing code, explain which copy disappeared.

#### The shared memory lab

This is your machine for the rest of the course. Each lesson starts with its own experiment and saves your last step locally when browser storage is available. A pinned run stays available across lessons. **Load lesson setup** returns to the example for this page. A setting change starts a new cold run at the current design’s default starting edge. **Reset** rewinds the same configuration. **Save CSV** exports every cycle of the current experiment. Rows include the CPU request, RAM address and whether a transfer was accepted. A cold cache starts with no valid lines. The Python lab represents all words as unsigned bit patterns. The browser displays the sensor values as signed integers, so 4294967294 in a Python log and −2 in a diagram denote the same word.

Load the lesson setup for **Sequential words**. This trace reads addresses 0 through 60 in steps of four. For this experiment RAM contains word numbers, so byte 12 holds 3. The grid shows the cache just after the selected clock edge. V records whether the row is valid. D records whether it has changed since a fill. It will stay zero for now.

```widget
cache-machine scene=stream lesson=read_lab
```

Press **Clock** until the first row has four values. It stays invalid for the first three transfers. Press **Access** to complete the pending CPU load. Advance another access. R4 can now use the same line. Finish the trace and check for four misses, 16 reads from RAM and no writes. The four words in any one line have just one tag.

#### Implement the two halves

In `model.py` a row contains a list of candidate slots called ways. For now each row has just one. An empty slot is `None`. A filled slot is a dictionary containing `tag`, `words` and `dirty`. The words are a new list of four unsigned integers, in address order.

For TODO 3, `find` should loop through `enumerate(self.rows[index])`. That supplies a way number and a line. Skip empty entries. Return the number of a matching way, or `None` if all candidates fail. A way number of zero is a valid result. Testing it as a Boolean would turn a hit into a miss.

In `fill`, loop over slots 0 to 3. Use your `join` from Chapter 2 to make each address. Use `self.ram.read` from Chapter 1 to retrieve its word. Append `(0, address, value)` to `self.bus` for each accepted read. Return the completed dictionary. The supplied `access` method installs it and selects the requested word.

Run `python3 project.py 3`. This model processes a whole request in one method call. In Chapter 6 you’ll expand the same actions into cycles.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · The stream ends with 16 accepted RAM reads and 16 CPU loads. Does that prove the cache provided no benefit?

<details class="cpu-check"><summary>Show the reasoning</summary>

No. Four fills fetched every word exactly once, and twelve of the loads were hits. The number of transfers matches uncached reads here. How long they take depends on startup cost and reuse. With immediate RAM the cache can even add overhead. Rerun the same addresses without evicting the lines and the second pass needs no RAM reads.

</details>

The direct design is easy to implement. Let’s deliberately break its performance with a workload whose working set should fit.

# 4 · When a working set still misses
Give competing blocks a second home and test whether the extra choice helps.

## A half-empty cache that misses every time
id: conflicts
minutes: 18
summary: Choose experiments that separate the effects of capacity and placement.
concepts: conflict, working set, hypothesis

A colleague sees a slow program and asks for twice as much SRAM. Before redesigning the chip, reproduce the problem with two numbers. Imagine alternating between a new reading at byte 0 and a calibration coefficient at byte 64. The program needs only two blocks, or 32 bytes of line storage.

Choose **Load lesson setup** below for **Alternating blocks** with a cold 64 B direct-mapped cache. The first access occupies set 0. The next access changes its tag from 0 to 1, leaving sets 1, 2 and 3 empty. On the following access, the new tag is wrong again. That is a **conflict**. A placement rule is forcing two useful blocks to displace one another.

```widget
cache-machine scene=collision lesson=conflicts
```

#### Control one variable at a time

Finish the 64-byte direct run and pin it. You should see 16 misses and 96 service cycles. Select 128 B. The larger cache has eight sets. Block 4 now goes to set 4, so only the first two accesses miss. This change helps, but it changes capacity and indexing together.

Return to 64 B. Choose two ways. We are spending the same number of data bits as the original design but allowing two blocks to occupy the same set. Use the pinned comparison to predict the result before pressing Finish.

Both changes give two misses and fourteen hits, or 2 × 6 + 14 = 26 cycles in the simulator. This is a data trace, so the clock count excludes instruction execution. The sensor workloads include the real loop schedule. Keep these measurements in separate columns.

**Try it** · Give a pair of addresses that would still collide in a 128-byte direct cache but fit in the two-way 64-byte cache.

<details class="cpu-check"><summary>Show the reasoning</summary>

Use 0 and 128. They are blocks 0 and 8. Both have remainder zero for eight sets. The two-way cache has two sets and both blocks choose set 0, but now each can occupy its own way. Try R0 R128 R0 R128 under My trace.

</details>

Extra ways give us a choice. The next problem is deciding which block to give up when the last free slot disappears.

## Give a block a second home
id: ways
minutes: 15
summary: Trade tag comparisons for flexibility at fixed capacity.
concepts: associativity, sets, LRU

Remember what made the value 99 hard to preserve. The controller needed to reuse row 0 for address 64 even though the rest of the cache was empty. That rule came from a design choice. We can change it while keeping exactly the same number of data bits.

Alternate R0 and R64 eight times. Two blocks occupy 32 bytes, yet every access misses in our 64-byte cache. Both blocks demand row 0. Three idle rows cannot help.

Group the same four lines into two **sets**, each containing two slots called **ways**. For block b, set = b modulo 2 and tag = floor(b / 2). Blocks 0 and 4 still select set 0. Now the controller can keep both. Check both valid tags in parallel and use the matching way to select data. On a miss use an invalid way first.

#### Recency is state

When both ways are occupied, **least recently used** (LRU) evicts the one whose last access is furthest in the past. With two ways, one bit can point at the next victim. Update it after hits as well as fills.

| Block requested | Set 0, oldest first | Event |
| --- | --- | --- |
| 0 | 0 | fill |
| 4 | 0, 4 | fill |
| 0 | 4, 0 | hit, refresh 0 |
| 2 | 0, 2 | evict 4 |
| 4 | 2, 4 | evict 0 |

All these blocks are even. Set 1 stays empty. A **fully associative** four-line cache puts all four ways in one set and can keep all three blocks in this example. The cost is more comparisons, wider selection logic and more replacement state. If those lengthen the critical path, even a program with fewer misses can run slower.

**Try it** · A controller updates its victim bit only on fills. At which request does its state first diverge from LRU? At which request can the CPU notice via timing?

<details class="cpu-check"><summary>Show the reasoning</summary>

The third access to block 0 must refresh it. At the fourth access both designs miss, but the faulty one evicts 0. At the fifth it hits on 4 while true LRU misses. The faulty policy behaves like first-in, first-out here.

</details>

Budget the metadata for the extra freedom. Then build both replacement policies and challenge them with the same sequence.

## Budget metadata for a larger design
id: overhead
minutes: 6
difficulty: hard
summary: Budget metadata for a larger design.
concepts: metadata, associativity

A 4 KiB (4,096-byte) data cache has 32-byte lines, two ways per set, 32-bit byte addresses, one valid and one dirty bit per line and one replacement bit per set. Each address selects one set and may occupy either way. Only the set number and byte offset can be omitted from the stored tag. How many metadata bits are needed? Enter a decimal integer.

### Answer
- 3008

### Hints
- Divide 128 lines across 64 sets before calculating the tag.

### Explanation
Five offset bits and six set bits leave 21 tag bits. Each of 128 lines uses 23 metadata bits. Adding 64 set bits gives 3,008.

## Milestone 4 · Give the cache a memory of its own
id: replace_lab
minutes: 40
summary: Implement two policies on the same data and explain a counterexample to the usual intuition.
concepts: LRU, FIFO, replacement metadata

When the station reads one calibration table constantly, keeping its most recently used entries makes sense. But a burst of unrelated reads can make recent history a poor guide. We need an experiment where a choice of victim changes the result.

Use block numbers 0, 4, 0, 2, 4. They select the same set in a two-way cache with two sets. Compare least recently used (LRU) with first in, first out (FIFO). Both insert a new block at the newest end. A hit changes the order only for LRU.

```widget
cache-ways
```

Stop on access 3. Both policies contain the same blocks. The difference is in the bookkeeping. Advance once. LRU evicts 4 while FIFO evicts 0. The final request needs 4, so the simpler policy wins this trace. The diagram lists **block identities**. Your controller maintains a queue of **way numbers** so it can find the physical slot without moving the data.

#### Implement a replacement queue

In TODO 4, `self.order[index]` stores the oldest way first. The list starts empty. In `victim` use the lowest empty way if any, otherwise choose the first way in that list. In `touch`, return early on a FIFO hit. For all other cases remove the way if already present, then append it. A newly filled way is always newest.

Python’s `list.remove(x)` removes a value. `list.pop(i)` removes by position. If the list is [1,0] and way 0 hits, removing position 0 would drop way 1. This mistake can choose a valid victim for many steps before it finally corrupts the queue.

Run `python3 project.py 4`. Choose **Load lesson setup** for **LRU vs FIFO** with two ways and 64 B. The requests use byte addresses 0, 64, 0, 32 and 64. Before running, convert them to block numbers and predict the victim on access 4.

```widget
cache-machine scene=policy ways=2 lesson=replace_lab
```

Press **Access** three times. Record the order of ways shown below the diagram. Finish and pin the LRU result. Change only the policy to FIFO and repeat. At which access do the queues first differ? When do the contents first differ? When does the cycle count first differ? These are three separate observations. If the first two agree with your prediction but the last does not, check whether you counted the replay cycle after a fill.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · In a two-way set, how much replacement state would real hardware need for exact LRU? Why is our Python list longer?

<details class="cpu-check"><summary>Show the reasoning</summary>

One bit per full set identifies which of two ways to replace next. Valid bits cover incomplete sets. The list is a convenient general representation for more than two ways. It does not estimate transistor count.

</details>

Knowing that a cache missed still doesn’t tell you whether more ways would help. Next we’ll give every miss a diagnosis.

## Simulate replacement at fixed capacity
id: lru
minutes: 18
difficulty: hard
summary: Simulate replacement at fixed capacity.
concepts: LRU, associativity

Return the sequence of evicted **block numbers** for a cache with `sets` sets and `ways` slots each. Inputs are block numbers, already divided by line size. Choose set by modulo. Start empty, refresh recency on every access and omit fills into empty slots.

### Starter
```python
def solve(blocks, sets, ways):
    pass
```

### Solution
```python
def solve(blocks, sets, ways):
    cache = [[] for _ in range(sets)]
    victims = []
    for b in blocks:
        row = cache[b%sets]
        if b in row:
            row.remove(b)
        elif len(row) == ways:
            victims.append(row.pop(0))
        row.append(b)
    return victims
```

### Tests
```python
solve([0,4,0,2,4],2,2) == [4,0]
solve([0,4,0,2,4],1,4) == []
solve([0,4,0,2,4],4,1) == [0,4,0]
solve([0,1,2,3,0,4,5],2,2) == [2,1]
solve([],1,1) == []
solve([7,7,7,8],1,1) == [7]
```

### Hints
- Represent each set with the most recent block last.

### Editorial
Remove a hit from its old position before appending. On a miss, only a full selected set needs an eviction.

## Find the first timing disagreement
id: policy_gap
minutes: 24
difficulty: hard
summary: Find the first timing disagreement.
concepts: LRU, FIFO

Two caches have one two-way set each. For block numbers in `blocks` return the first zero-based access where LRU and FIFO disagree on hit versus miss. Return −1 if there is none. Both start empty. A difference in replacement order alone does not count.

### Starter
```python
def solve(blocks):
    pass
```

### Solution
```python
def solve(blocks):
    lru, fifo = [], []
    for i,b in enumerate(blocks):
        if (b in lru) != (b in fifo):
            return i
        if b in lru:
            lru.remove(b)
        else:
            fifo = (fifo+[b])[-2:]
        lru = (lru+[b])[-2:]
    return -1
```

### Tests
```python
solve([0,4,0,2,4]) == 4
solve([0,4,0,2]) == -1
solve([2,3,2,4,2]) == 4
solve([1,1,1]) == -1
solve([]) == -1
solve([1,2,3,1,2,3]) == -1
```

### Hints
- Check membership in both models before updating either one.

### Editorial
FIFO changes only on fills. On the first disagreement return immediately, even if the models might converge later.

## Find an associativity that really helps
id: assoc_limit
minutes: 9
difficulty: hard
summary: Find an associativity that really helps.
concepts: associativity, indexing

An eight-line cache supports 1, 2, 4 or 8 ways, indexed by block number modulo set count. Repeat the block sequence 0, 8, 16 using LRU. What is the smallest supported way count for which the second pass has no misses? Enter a decimal integer.

### Answer
- 4

### Hints
- These blocks select the same set under every offered geometry.

### Explanation
All three identities must coexist. Two ways thrash in access order. Four ways is the first option with three available slots.

## Diagnose a miss with a second cache
id: three_cs
minutes: 16
summary: Use a shadow cache to give each demand miss a reproducible classification.
concepts: compulsory, capacity, conflict

A miss counter tells you how often the CPU waited. It gives little guidance on which design to change. For a precise diagnosis, run the same **block** trace through a second model, a fully associative LRU cache with equal data capacity. We call this model a shadow because it observes all references without supplying data.

#### Ask three questions before updating either cache

1. Did the real cache hit? If so, record a hit and update both caches.
2. On a miss, has this block ever appeared? A first encounter is **compulsory**.
3. For a repeat miss, would the shadow hit? If yes, classify it as **conflict**. Otherwise classify it as **capacity** under this LRU baseline.

Walk blocks 0, 4, 0, 1, 2, 3, 4 with four direct rows. The first two are new. The third access finds 4 in the real row, yet the shadow still has 0. That is a conflict. The next three are new. Before the final 4, the shadow’s four most recent distinct blocks are 0, 1, 2 and 3. The real row also lacks 4. That miss is capacity.

#### Work backwards instead

The **reuse distance** is the number of distinct other blocks since a block’s previous visit. In fully associative LRU of capacity C, a repeat hits exactly when its distance is less than C. Touching the same intervening block many times advances recency once relative to the target. This shortcut is valid for that replacement rule. A direct-mapped target can be evicted by just one unlucky neighbor.

**Try it** · Can the real direct cache hit while the equal-size shadow misses? Try blocks 0, 1, 5, 9, 13, 0.

<details class="cpu-check"><summary>Show the reasoning</summary>

Yes. All four intervening blocks fight over row 1, leaving row 0 intact. A four-entry LRU shadow evicts 0. The final request is still a real hit. Subtracting total miss counts can therefore miscount conflict events.

</details>

Use that counterexample to test a classifier before changing the layout.

## Classify direct-mapped misses
id: classify
minutes: 18
difficulty: hard
summary: Classify direct-mapped misses.
concepts: shadow cache, LRU

For a sequence of block numbers and `n` direct rows, return `[hits, compulsory, conflict, capacity]` using an initially empty, fully associative n-line LRU shadow. Update both structures on every reference.

### Starter
```python
def solve(blocks, n):
    pass
```

### Solution
```python
def solve(blocks, n):
    counts = [0]*4
    real, shadow, seen = {}, [], set()
    for b in blocks:
        i = b%n
        kind = 0 if real.get(i)==b else 1 if b not in seen else 2 if b in shadow else 3
        counts[kind] += 1
        real[i] = b
        seen.add(b)
        if b in shadow:
            shadow.remove(b)
        shadow.append(b)
        shadow = shadow[-n:]
    return counts
```

### Tests
```python
solve([0,4,0,1,2,3,4],4) == [0,5,1,1]
solve([0,1,5,9,13,0],4) == [1,5,0,0]
solve([7,7,7],1) == [2,1,0,0]
solve([0,1,0],1) == [0,2,0,1]
solve([1,2,1,3,1],2) == [1,3,1,0]
solve([],2) == [0,0,0,0]
```

### Hints
- Keep an unbounded history of first visits separate from the bounded shadow.

### Editorial
Classify before refreshing recency. The real-hit test has priority even when the shadow would miss.

## Fix the loop before enlarging the cache
id: stride
minutes: 17
summary: Predict a stride’s set coverage and test a layout change on two passes.
concepts: stride, padding, tiling

A matrix is stored row by row. Each row holds sixteen 4-byte numbers. Reading its first column visits addresses 0, 64, 128 and 192. Reading the second column revisits exactly the same blocks at offset 4. It sounds like excellent spatial reuse. But the four first-column loads have already displaced one another by the time we start the second column.

```widget
cache-stride stride=4 ways=1
```

The diagram makes two passes over four rows. Its stride control uses **lines**, so 4 means 64 bytes. Move to 5. We have padded each row with four unused words. The row starts are now 0, 80, 160 and 240. Their indices cycle through all four rows. The second column hits four times. Padding costs space, so first test whether changing the loop order is cheaper.

#### Predict the repetition

For S sets and a stride of k whole lines, indices advance by k modulo S. They repeat after the smallest positive p with p × k divisible by S. Divide S and k by their greatest common divisor to get **p = S / gcd(S,k)**. With S = 4 and k = 2 only sets 0 and 2 get traffic. Changing to two ways also halves S at fixed capacity, so recompute the period.

#### A different solution

If the output permits it, process a small rectangle of adjacent columns while each row is resident. This is **tiling**. Read both words at 0 and 4, then 64 and 68, and so on. That loop gets four hits even with the original layout. For a real kernel, include output and temporary arrays in the working set and check whether they compete for the same sets.

**Try it** · Keep the original stride at four lines and switch to two ways with four total lines. Will the second column now hit?

<details class="cpu-check"><summary>Show the reasoning</summary>

No. All four blocks still map to set 0 of two. Only two fit, and the next pass evicts each block before reuse. Four ways in one set would retain all four. Try all three choices in the diagram.

</details>

So far our fast copies have held the same bits as RAM. Bring back the last instruction of the weather station’s computation, the store of 8. What happens when the two copies disagree?

## Choose the smallest row pitch
id: padding
minutes: 6
difficulty: medium
summary: Choose the smallest row pitch.
concepts: stride, modulo

A 16-set direct cache uses 16-byte lines. A row needs 124 bytes and must start on a line boundary. Find the smallest row pitch in bytes that can spread sixteen successive row starts over all sixteen sets. Enter a decimal integer.

### Answer
- 144

### Hints
- Round up first, then require a line stride coprime to 16.

### Explanation
128 bytes is eight lines, alternating between two sets. Nine lines is coprime to sixteen. That gives a pitch of 144 bytes.

# 5 · Where the newest value lives
Follow the result of a store until the last dirty word is safely back in RAM.

## Where did the last store go?
id: stored_sum
minutes: 12
summary: Compare the same four requests with and without a cache and explain why RAM can still show zero.
concepts: write-back, dirty line, architectural value

In Chapter 1, when we ran the processor directly against RAM, pressing **Store** changed the word at address 12 from 0 to 8. Let’s run exactly the same instructions again. This time the cache keeps the four words it fetched for the first load.

#### Watch the point where the two copies diverge

The diagram starts just after R0. The top strip shows the four requests we extracted from the loop. **Cache** shows the four words the processor can reach quickly. **RAM 0** shows their original locations in main memory. Each column represents one word, so the rightmost column holds the result at byte 12. We’ll use the second group, **RAM 64**, in a later experiment.

```widget
cache-trace case=sum step=1
```

Press **Step** twice. The highlighted cell moves from 3 to −2 to 7. The RAM read counter stays at four because the first miss already fetched all four words. Before stepping one more time, predict what will change in the rightmost column.

Now step through W12=8. The cache shows 8, RAM shows 0 and the RAM write counter is still zero. A debugger that reads RAM directly would appear to report the wrong answer.

#### What did the processor promise?

Our CPU promises that a later load of the same address will see the stored value. All its data requests go through the cache. The cache can therefore accept the store now and copy the updated line to RAM later. This policy is called **write-back**.

How will the controller remember that it owes RAM a write? It keeps one extra bit alongside the line. After a fill, the copy agrees with RAM and is called **clean**. A store sets the bit and we call the line **dirty**. It’s safe to discard a clean copy. Discarding this dirty copy would lose the only 8 in the memory system.

| Moment | Cached word at 12 | RAM word at 12 | What a CPU load sees |
| --- | --- | --- | --- |
| Just after the fill | 0 | 0 | 0 |
| After the store | 8 | 0 | 8 |
| After writing the line back to RAM | 8 if still present | 8 | 8 |

The last row is a future event. Stopping the test program does not automatically write the line back. In the lab you’ll make that final transfer happen and inspect the address and data on every step.

**Try it** · Compare two moments. In the first lesson we stopped just before the store. Here we stopped just after the cached store. In both cases the total register contains 8 and RAM contains 0. What single experiment distinguishes them?

<details class="cpu-check"><summary>Show the reasoning</summary>

Have the CPU load address 12 before executing any more stores. In the first experiment it reads 0 because the total exists only in a register. In the second it reads 8 because the cache has accepted the store. Inspecting the register and RAM alone misses the difference.

</details>

The controller has to decide when to send that 8 to RAM and what to do if the target line is missing. Those are two separate decisions.

## Two decisions behind every store
id: stores
minutes: 16
summary: Separate write propagation from allocation, then defend the behavior of a store miss.
concepts: write-back, write-through, allocation

Suppose a program overwrites one counter twelve times. Sending every intermediate value to RAM uses twelve write beats. If only the CPU can observe the counter until its line is evicted, the cache could keep just the latest value.

#### When does the lower level see a write?

With **write-through**, each store propagates down. A buffer might let the CPU continue early, but then a later conflicting read must account for pending writes. With **write-back**, the resident line becomes dirty and absorbs subsequent stores. Eviction or an explicit clean operation eventually propagates the data. Our design writes all four beats because one bit describes the whole line.

#### What if the target is absent?

**Write allocate** brings the line into the cache. **No write allocate** sends a missed store downstream without installing the line. These choices are independent of the hit policy. Consider a cold W4=99 followed by R0 and R4. Use the selector to start with a store.

```widget
cache-trace case=allocate step=1
```

The new word completely replaces bytes 4–7. Bytes 0–3 and 8–15 are still needed. Our controller fetches the entire old block, then tries the held request again. This second lookup is called **replay**. The replayed store changes one slot and sets dirty. The following reads return 3 and 99.

A more elaborate controller could skip fetching the overwritten word. It would need a way to merge the new word into the refill and keep the whole line invisible until complete. The simple design spends one extra beat to keep the store logic in one place.

**Try it** · With an initially resident clean line, compare twelve writes to one word followed by eviction under write-through and our write-back policy. Count lower writes only.

<details class="cpu-check"><summary>Show the reasoning</summary>

Write-through sends twelve words. Write-back sends four on eviction. If there had been just one store, whole-line write-back would send four words versus one. Reuse determines which policy reduces traffic.

</details>

One alternative is to queue the outgoing stores. Follow the next load to see what happens if it catches up with a pending write.

## Count every transfer on a store miss
id: write_cost
minutes: 6
difficulty: medium
summary: Count every transfer on a store miss.
concepts: write allocate, traffic

From empty, issue W0=1, W4=2, W64=3, R0. Use the course cache without a final flush. Count all bytes transferred on the RAM port, reads plus writes. Enter a decimal integer.

### Answer
- 80

### Hints
- A store miss both fetches and dirties its line.

### Explanation
Three fills bring 48 bytes. Dirty blocks 0 and 4 each depart once for another 32 bytes.

## A pending write can outlive the instruction
id: store_bridge
minutes: 19
summary: Construct a load-after-store hazard and decide how to prevent it.
concepts: write buffer, forwarding, stale read

Our sensor now writes one result every minute. A designer suggests forwarding each write to RAM as soon as it occurs, then letting the processor continue while memory catches up. This can work, but it introduces a new place where the latest value might live.

#### Follow a store that has left the CPU

Consider an alternative machine with a small **write buffer**, a queue of writes waiting for the RAM port. It uses write-through and does not allocate on a store miss. Start with no cached line at address 12 and RAM[12] = 0. The CPU issues W12=8 and the queue accepts it. The program immediately asks for R12. RAM is still busy.

| Time | Buffer, oldest first | RAM at 12 | Required load result |
| --- | --- | --- | --- |
| Before store | empty | 0 | 0 |
| W12=8 accepted | 12→8 | 0 | 8 |
| W12=9 accepted | 12→8, 12→9 | 0 | 9 |
| First write drains | 12→9 | 8 | 9 |

The CPU can stall until every earlier write to that address has reached RAM. A faster design checks pending addresses and supplies the youngest matching value directly. This is called **store-to-load forwarding**. For our whole-word stores, one match supplies every byte. Partial stores could require merging byte lanes from several sources.

#### Return to the design we will build

Our write-back cache has no separate write queue. It keeps a dirty line resident until the last outgoing word is accepted. A new request cannot pass that eviction. This trades some overlap for a much simpler ownership rule. When the project mentions “complete,” always ask which port has completed. Accepting the CPU’s store and updating RAM may be far apart in time.

**Try it** · If two queued writes target 12 and then 16, is it safe to forward the newest entry to a load of 12?

<details class="cpu-check"><summary>Show the reasoning</summary>

The newest matching entry is the one for 12. Returning data from 16 would violate the address check. If no pending write matches, the controller may consult the ordinary read path under the assumed ordering rules.

</details>

We can now focus on the case our write-back implementation must handle perfectly. An unrelated load is about to take the only slot holding the latest value.

## Read around a write buffer
id: forward_latest
minutes: 24
difficulty: medium
summary: Read around a write buffer.
concepts: ordering, forwarding

RAM supplies `old` for address `a`. Each entry in `pending` is [address, value] in order from oldest to newest. Return the correct full-word load value with forwarding. A stored zero is real data.

### Starter
```python
def solve(a, old, pending):
    pass
```

### Solution
```python
def solve(a, old, pending):
    for addr,v in reversed(pending):
        if addr==a:
            return v
    return old
```

### Tests
```python
solve(12,0,[[12,8],[12,9]]) == 9
solve(12,4,[[12,0],[16,9]]) == 0
solve(0,7,[]) == 7
solve(4,5,[[0,4],[8,3]]) == 5
solve(16,0,[[16,3],[12,8],[16,4],[4,3]]) == 4
```

### Hints
- Scan from newest to oldest and stop on the first address match.

### Editorial
Returning immediately preserves the newest store. Checking the value for truth would lose a store of zero.

## Make the value 99 survive a collision
id: eviction
minutes: 17
summary: Prove that every completed store remains observable after two replacements.
concepts: eviction, writeback, invariant

We will use the same four operations in the simulator and the RTL lab. Begin with RAM words [3, −2, 7, 0] at byte 0 and [11, 12, 13, 14] at byte 64. Everything else is zero. Both blocks select row 0.

```widget
cache-trace case=conflict step=2
```

Stop after W4. RAM still contains −2 at 4. If we simply overwrite row 0 with block 4, the only copy of 99 disappears. So we **drain** the outgoing line before reusing its storage.

| Request | Result | Lower transfers | Owner of 99 afterward |
| --- | --- | --- | --- |
| R0 | 3 | read 0, 4, 8, 12 | not stored yet |
| W4=99 | accepted | none | row 0 |
| R64 | 11 | write 0–12, then read 64–76 in steps of 4 | RAM |
| R4 | 99 | read 0, 4, 8, 12 | RAM and a clean copy |

#### A proof you can use while debugging

At the boundary between completed requests, each word has a latest architectural value. If its block is absent or clean, RAM must hold that value. If dirty, the cache must hold it. A read hit changes nothing. A store hit moves responsibility to the cache. A miss first restores the RAM guarantee for the victim, then installs an exact copy of the requested block. Replay reduces the last step to a hit. Starting with all lines invalid establishes the first boundary.

During a drain, RAM may be part old and part new. The controller keeps the victim intact and prevents new observations until the handoff completes. This is why a boundary proof alone still needs a timing rule.

**Try it** · Inject a bug that uses the incoming tag for the writeback. Which load can fail first, and what would it return?

<details class="cpu-check"><summary>Show the reasoning</summary>

R64 can return 3 instead of 11. The first write beat copied the victim’s word 0 to address 64. Later R4 can also return −2 because RAM at 4 never received 99. A test checking only the last load misses the earlier clue.

</details>

You can now model the entire cache without a clock. Keep that model independent when we introduce timing.

## Implement an atomic write-back cache
id: traffic
minutes: 18
difficulty: hard
summary: Implement an atomic write-back cache.
concepts: simulation, dirty eviction

#### Translate a line into Python

Start with a list of four empty entries. A present entry needs its block number, four words and a dirty flag. The expression `row = (a // 16) % 4` selects the entry. Use a separate dictionary to represent RAM blocks. `ram.get(block, [0]*4)` supplies zeros for an absent block. Make a copy with `line[:]` so that a store cannot update RAM by accident.

Work through `[[0,-1],[4,99],[64,-1],[4,-1]]` on paper. The first read returns 0. The store changes just one slot. R64 must send the old line back before it reads 0. R4 then recovers 99. Expect `[[0,0,99],3,[0]]`. You may use the same way-finding logic as your project, but Practice starts with an independent function.

#### Your task

RAM initially contains zeros. Each operation is `[address, value]` with value −1 for reads and nonnegative for stores. Use four direct-mapped 16-byte lines and aligned byte addresses. Return `[read_results, fill_count, list_of_evicted_dirty_byte_bases]` in order. Allocate on store misses. Leave final dirty lines resident.

### Starter
```python
def solve(ops):
    pass
```

### Solution
```python
def solve(ops):
    data, ram, dirty = {}, {}, set()
    reads, evicted, fills = [], [], 0
    for a,v in ops:
        b,w = divmod(a,16)
        row = b % 4
        if row not in data or data[row][0] != b:
            if row in dirty:
                old,line = data[row]
                ram[old] = line[:]
                evicted.append(16*old)
                dirty.remove(row)
            data[row] = (b,ram.get(b,[0]*4)[:])
            fills += 1
        line = data[row][1]
        if v == -1:
            reads.append(line[w//4])
        else:
            line[w//4] = v
            dirty.add(row)
    return [reads,fills,evicted]
```

### Tests
```python
solve([]) == [[],0,[]]
solve([[0,-1],[4,99],[64,-1],[4,-1]]) == [[0,0,99],3,[0]]
solve([[68,8],[4,9],[68,-1],[4,-1]]) == [[8,9],4,[64,0]]
solve([[12,3],[0,-1],[12,-1],[16,1]]) == [[0,3],2,[]]
solve([[1020,7],[60,-1],[1020,-1]]) == [[0,7],3,[1008]]
solve([[0,0],[64,0],[128,0],[0,-1]]) == [[0],4,[0,64,128]]
```

### Hints
- Keep RAM and the resident line as separate copies. Save the outgoing block number before replacement.

### Editorial
Model a complete block exchange as one operation. A shallow copy of each four-integer list keeps an in-place store from silently changing RAM before eviction.

## Milestone 5 · Give a store exactly one owner
id: dirty_lab
minutes: 42
summary: Turn the read-only model into a write-allocate cache and check it on a dirty collision.
concepts: write-back, storage aliasing, data integrity

The station updates its second reading to 99 after calibration. A subsequent access to another region replaces the entire line. When we return to the second reading, the value must still be 99. This is the first milestone where the wrong answer can hide for several requests.

#### Follow the ownership transfer

Choose **Load lesson setup** for **Dirty collision** with one way and zero pauses. This trace starts with [3, −2, 7, 0] at byte 0 and [11, 12, 13, 14] at byte 64. Use **Access** twice. In the RAM inspector choose bytes 0–15 so the old location stays visible. The cache has 99 at slot 1 and V·D reads 1·1. RAM still has −2.

```widget
cache-machine scene=conflict lesson=dirty_lab
```

Advance one clock to see the miss at 64. During the drain the RAM row changes one word at a time. Watch for the precise edge that makes RAM[4] equal 99. The line must remain recoverable until all four writes are accepted. Finish and check the returned value of R4.

#### Implement the contract

In TODO 5, `store` masks the value to 32 bits, changes the selected word and sets the dirty flag. Zero is valid data. Only `None` denotes a read. Do not clear that flag on a subsequent read. `drain` receives the outgoing line. Return immediately for a missing or clean line. Draining a line twice should issue just four writes in total. For each of its four slots, combine the **stored** tag and the supplied set number using `join`. Write through your RAM object and append `(1, address, value)` to the bus log. Clear dirty after the loop.

There is a subtle Python trap when modeling two copies. If two names refer to the same list, assigning `cached[1] = 99` may change the backing list too. Build a fresh list on fill. The supplied byte array makes it easy to check that the write has stayed local.

Run `python3 project.py 5`. The directed test uses address 84 rather than 4 to force a nonzero tag and set in the direct cache. It repeats the experiment with more ways. Record the four write addresses before checking the answer.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · At zero pauses, on which service cycle does the value 99 reach byte 4 of RAM in Dirty collision?

<details class="cpu-check"><summary>Show the reasoning</summary>

R0 takes cycles 1–6 and W4 takes cycle 7. Cycle 8 detects the miss at 64. Cycle 9 writes byte address 0. Cycle 10 writes 99 at address 4. The CPU can complete R64 only after the remaining writes, the refill and the final lookup.

</details>

We have a correct value model. We’ll now put a clock on every action and ask whether a design that wins on hits also wins on elapsed time.

## Separate the two completion times
id: dirty_cost
minutes: 9
difficulty: hard
summary: Separate the two completion times.
concepts: dirty writeback, timing

Run the four-operation dirty collision from a cold cache. Each RAM beat is rejected once before acceptance. Count the first lookup as cycle 1. At which service cycle is 99 written back to byte 4? Enter a decimal integer.

### Answer
- 16

### Hints
- The first fill consumes eight transfer cycles. The store hits, then a miss starts a drain.

### Explanation
R0 ends at 10 and W4 at 11. The miss is detected at 12. Accept writes to 0 and 4 on cycles 14 and 16.

# 6 · Predict performance before building
Reconcile service time, pipeline clocks and bandwidth. Turn the Python model into a cycle trace.

## Price a miss without counting twice
id: amat
minutes: 15
summary: Weight clean and dirty replacements, then extend the calculation to two levels.
concepts: AMAT, local miss rate, penalty

A layout change helped our matrix program avoid four misses. How many cycles did we actually save? To answer that, we need to know what the controller did on each miss. A miss that replaces a dirty line takes longer than one that uses an empty row.

Return to the trace **R0, W4=99, R64, R4**. We’re now using the lab’s starting configuration. RAM accepts one four-byte word every cycle, with no preparation delay. A request from the CPU is called a **demand access**. Several transfers on the RAM side can serve that single demand.

Our controller spends one cycle looking up a request. A hit ends there. A clean miss needs four additional accepted reads and a final lookup. A dirty miss adds four writes first. With no pauses, the **total service times** are 1, 6 and 10 cycles. The **extra penalties** relative to a hit are 0, 5 and 9.

| CPU request | Check | Write old words | Read new words | Check again | Total |
| --- | --- | --- | --- | --- | --- |
| R0 | 1 | 0 | 4 | 1 | 6 |
| W4=99 | 1 | 0 | 0 | 0 | 1 |
| R64 | 1 | 4 | 4 | 1 | 10 |
| R4 | 1 | 0 | 4 | 1 | 6 |

For our collision trace the service times are 6 + 1 + 10 + 6 = 23 cycles. The average memory access time (AMAT) is 23 / 4 = 5.75 cycles per demand access. The CPU already budgets one cycle per access in its memory stage, abbreviated MEM. It loses only 23 − 4 = **19 extra cycles**.

#### Recover the same result using probabilities

Let m be the fraction of accesses that miss and d the fraction of misses with a dirty victim. Then AMAT = 1 + m × (5 + 4d). Here m = 3/4 and d = 1/3. Using 1/4 for d would dilute the dirty penalty twice. If every beat waits g cycles, replace 5 with 1 + 4(1 + g) and 4d with 4d(1 + g).

#### Add a second level carefully

Consider a different machine. Call the cache closest to the CPU level one (L1) and the next larger cache level two (L2). Every access pays 1 cycle at L1. Each L1 miss pays 8 more at L2. Each L2 miss pays 80 additional cycles. Out of 1,000 accesses, 100 reach L2 and 20 reach memory. L2's **local** miss rate is 20/100. Its **global** miss rate is 20/1,000. The average is 1 + 0.1 × (8 + 0.2 × 80) = 3.4 cycles. This serial model assumes no overlap, extra writebacks or queueing.

**Try it** · In the collision trace, add one rejected cycle before each accepted lower beat. What are total service time and extra time?

<details class="cpu-check"><summary>Show the reasoning</summary>

Three fills and one drain use 16 beats. Each adds one cycle. Total service rises to 39 and extra time to 35. The hit at W4 does not touch the lower port.

</details>

Now attach those penalties to a pipeline where most instructions never request data.

## Find the global cost of a local miss
id: nested_cost
minutes: 6
difficulty: medium
summary: Find the global cost of a local miss.
concepts: AMAT, conditional probability

For 2,000 demands, L1 costs 2 cycles on every demand and misses 15% of the time. L2 adds 6 cycles per visit and misses on 25% of visits. RAM adds 60 cycles per L2 miss. What is the total number of cycles without overlap? Enter a decimal integer.

### Answer
- 10300

### Hints
- Count 300 visits to L2.

### Explanation
The base costs 4,000, the 300 L2 probes add 1,800 and 75 RAM trips add 4,500 cycles.

## Reconcile 31 cycles with fifteen instructions
id: pipeline_cost
minutes: 16
summary: Predict end-to-end execution time and test whether a slower clock erases a miss-rate win.
concepts: CPI, pipeline, critical path

When you stepped through the morning’s program, each click finished one instruction. To understand actual runtime, slow the view down. An instruction passes through five stages of the CPU, one per clock cycle when nothing blocks it.

| Stage | Work for the second load |
| --- | --- |
| Fetch (IF) | read the instruction at PC 4 |
| Decode (ID) | recognize a load and read x1 |
| Execute (EX) | add the zero offset to x1, giving byte address 4 |
| Memory (MEM) | request the word at 4 and receive −2 |
| Writeback (WB) | put −2 in x4 |

While one instruction is in decode, the next can already use fetch. This overlap is **pipelining**. At the end of each cycle, registers between stages keep track of which instruction is doing which work. If a stage has to wait, the controller must prevent the next instruction from overwriting it.

#### Count completed instructions

In a straight stream the first instruction retires in cycle 5 and each subsequent instruction one cycle later. **Retirement** is the event that counts an instruction as finished. We include the first self-jump at PC 24.

#### Establish the baseline without cache delays

Fifteen instructions need 15 + 4 = 19 cycles. Each load has an immediate dependent add. Data from MEM arrives too late for the next execute stage, so each pair inserts one empty slot or **bubble**. Three such bubbles add three cycles. Each of two taken branches resolves in execute and discards two younger instructions. That adds four more. Total = 26 cycles.

Swap the add and the pointer increment at PCs 8 and 12. The pointer and accumulator are different registers, and the sample was already addressed. Now the increment gives the loaded data time to arrive. The scheduled baseline is 23.

#### Add only the missing time

Both versions use R0, R4, R8, W12. The cold fill costs five extra cycles. All other accesses hit. The totals are 31 and 28. The unscheduled cycles per instruction (CPI) is 31/15 ≈ 2.067. Dividing 31 by 4 would mix total processor time with a count of data requests.

| Schedule | Baseline | No pauses | One pause per beat |
| --- | --- | --- | --- |
| Original | 26 | 31 | 35 |
| Reordered | 23 | 28 | 32 |

A lower CPI helps only in proportion to clock period. At 1 ns per cycle, 31 cycles takes 31 ns. A design that saves three cycles but needs a 1.15 ns clock takes 32.2 ns. Use elapsed time to judge the combined change.

**Try it** · How slow can the 28-cycle design’s clock become before it loses the advantage over 31 cycles at 1 ns?

<details class="cpu-check"><summary>Show the reasoning</summary>

Break-even is 31/28 ns ≈ 1.107 ns, or about a 10.7% longer period. Rescheduling alone usually leaves the circuit unchanged. The comparison matters when changing hardware too.

</details>

We have priced a single outstanding request. Now look at what limits many requests arriving together.

## Predict both traffic and time
id: timing
minutes: 18
difficulty: medium
summary: Predict both traffic and time.
concepts: CPI, backpressure

Each entry in `kinds` is H for hit, C for a clean or empty miss, or D for a dirty miss. `pauses` gives the number of rejected cycles for each successive lower beat. Return `[total_cpu_cycles, bytes_read, bytes_written]`. The baseline already includes one cycle per access. Return `[]` if the list of nonnegative pause counts has the wrong length.

### Starter
```python
def solve(base, kinds, pauses):
    pass
```

### Solution
```python
def solve(base, kinds, pauses):
    fills = kinds.count("C")+kinds.count("D")
    drains = kinds.count("D")
    beats = 4*(fills+drains)
    if len(pauses) != beats:
        return []
    return [base+fills+beats+sum(pauses),16*fills,16*drains]
```

### Tests
```python
solve(26,"CHHH",[0,0,0,0]) == [31,16,0]
solve(4,"CHDC",[1,1,1,1,1,1,1,1,1,1,1,1,1,1,1,1]) == [39,48,16]
solve(1,"D",[1,0,0,0,0,0,0,3]) == [14,16,16]
solve(10,"HH",[]) == [10,0,0]
solve(1,"C",[]) == []
solve(3,"H",[0]) == []
```

### Hints
- Count fills and drains separately. Every fill also requires replay.

### Editorial
A miss spends one extra lookup plus all accepted and rejected transfer cycles. The total has one such lookup per fill.

## When a faster port cannot help yet
id: bandwidth
minutes: 14
summary: Compute a throughput bound and identify the state needed to overlap misses.
concepts: throughput, concurrency, bandwidth

Imagine a lower memory that takes 40 cycles to return a full line, but can start a new line every four cycles. These are different properties. **Latency** is time from a request to its result. **Throughput** is the sustained rate of results once the system is busy.

A single outstanding request obtains at most 16 bytes every 40 cycles, or 0.4 bytes per cycle, even with perfect scheduling. The port could carry 16/4 = 4 bytes per cycle. To sustain one start every four cycles, roughly 40/4 = 10 operations must be in flight. This follows from average occupancy = completion rate × average time in the system.

#### Where does the unfinished work live?

A nonblocking cache can reserve a structure called a **miss status holding register** (MSHR) for each outstanding block. It records the block identity, destination and consumers waiting for data. Two loads to different words in one missing line may share an entry. A store arriving before the refill completes needs ordering and data merging. Two misses choosing the same victim require a reservation rule.

Our controller uses the frozen CPU request as its only record of unfinished work. The trade is simple verification and no overlap. Its four accepted beats on a 1 GHz, 32-bit port represent a peak 4 GB/s in decimal units. Rejected cycles, replay, dirty traffic and unused words reduce useful bandwidth.

**Try it** · A workload generates 0.2 misses per cycle, each lasting 30 cycles on average. Six MSHRs exist. Is that guaranteed to avoid stalls?

<details class="cpu-check"><summary>Show the reasoning</summary>

Mean occupancy would be six. Bursts can exceed the mean, and simultaneous conflicts can exhaust a particular resource. Six is a necessary average budget for that rate without merging, not a guarantee for every arrival pattern.

</details>

If we have a little spare bandwidth, can we use it to start a request before the CPU asks?

## Size the outstanding request window
id: bound
minutes: 6
difficulty: medium
summary: Size the outstanding request window.
concepts: latency, throughput

A port can begin a 32-byte response every 3 cycles. A miss occupies an entry for exactly 50 cycles. Assuming independent misses, immediate reuse of released entries and no other bottlenecks, how many entries are needed to sustain that launch rate? Enter a decimal integer.

### Answer
- 17

### Hints
- Consider how many starts occur at cycles 0, 3, 6 and so on before the first release.

### Explanation
The seventeenth start occurs at cycle 48 and the first release at 50. Round 50/3 up.

## What if the next reading arrived early?
id: ahead
minutes: 22
summary: Derive a useful prefetch distance and account for traffic from bad predictions.
concepts: prefetch, timeliness, coverage

Our station now processes a long stream of samples. By the time we reach the last word in a line, the next line is a good bet. A **prefetch** requests data before the instruction that will use it. The hardware is making a prediction. A bad prediction can spend bandwidth and remove a useful resident line.

#### How early is early enough?

Imagine independent computation takes four cycles per block and memory needs ten cycles to supply a line. Requesting the next block while processing the current one gives memory only four cycles of notice. Six cycles of delay remain. Requesting a block two positions ahead gives eight cycles. At distance three the line can arrive two cycles early.

```widget
cache-ahead
```

Choose the smallest distance d such that d × time per block is at least the fill latency. This assumes requests can overlap and early arrivals remain resident. The initial blocks may still miss while the prediction pipeline warms up. Set the lead distance too high in a tiny cache and the prefetched line may be evicted before use.

#### Measure three different things

Start with 100 misses without prefetching. Issue 80 prefetches. Suppose 60 requested blocks are eventually used, but only 45 arrive in time to turn an original miss into a hit. Assume each timely arrival eliminates exactly one miss and no other misses change.

**Accuracy** here is 60/80, or 75% of predictions eventually used. **Timeliness among useful predictions** is 45/60, also 75% for different reasons. **Coverage** here is 45/100, or 45% of the baseline misses eliminated. A late request may still reduce waiting even if the miss counter remains unchanged.

The 20 unused lines cost 320 bytes at 16 bytes each. If bandwidth is already saturated, these transfers can slow down demand reads. Our blocking RTL cannot service a concurrent prefetch. We’re analyzing a possible extension.

**Try it** · Could accuracy rise while coverage falls? Propose counts for a more selective predictor.

<details class="cpu-check"><summary>Show the reasoning</summary>

Issue only 40 prefetches and use all 40 in time. Accuracy becomes 100%, but coverage is 40% against the same 100 baseline misses. Filtering removed many mistakes and five useful hits.

</details>

An early request only helps if we can remember unfinished work. Next we’ll decide how many records the cache needs.

## Choose the first timely distance
id: lookahead
minutes: 9
difficulty: medium
summary: Choose the first timely distance.
concepts: prefetch, latency

Independent computation takes seven cycles per block. A fill needs 23 cycles. Assume no contention or eviction. What is the smallest integer distance in blocks that can hide the entire steady-state latency? Enter a decimal integer.

### Answer
- 4

### Hints
- Round up the ratio of latency to work per block.

### Explanation
Three blocks give 21 cycles, leaving two exposed. Four give 28.

## Let one miss pass another
id: pending
minutes: 23
summary: Distinguish a new miss from a second request for an unfinished block.
concepts: MSHR, nonblocking cache, merging

R0 misses. While it waits, another requester asks for R4. Both need data from the same 16-byte block. Issuing two full reads wastes traffic. Marking the line valid before either returns risks using uninitialized data. Instead record that the block is on its way.

A **miss status holding register** (MSHR) is a record of unfinished work. It can contain the block identity, a reserved destination, the requested words and where to send their results. Another read of the same missing block can **merge** into that entry. A request for a different absent block needs another entry. A hit on an unrelated resident line can proceed if the design has the required ports.

#### Schedule eight independent fills

Suppose an entry is occupied from cycle 0 until the beginning of cycle 8. A second fill can launch in cycle 1 if a second entry exists. A third will wait until cycle 8 unless we add another entry. Releases happen before launches at a shared boundary.

```widget
cache-window
```

Compare one, two and four entries. With one, launches are at 0, 8, 16 and so on. The eighth fill finishes at 64. With two, launches are 0, 1, 8, 9, 16, 17, 24, 25 and the last finishes at 33. This picture assumes independent blocks with no shared destination conflicts.

#### When merging is dangerous

Suppose a store to 4 arrives between the two reads. The first read may need the old value while the second requires the new value. A design may serialize that store or track which bytes and which consumers see each version. Two different blocks might also reserve the same destination way. A reservation rule must keep one refill from overwriting another. Our single held CPU request avoids both hazards by admitting only one outstanding access.

**Try it** · For requests to byte addresses 0, 4, 16, 12 before any response, how many entries are needed if each entry can hold arbitrarily many waiting readers?

<details class="cpu-check"><summary>Show the reasoning</summary>

Two. Bytes 0, 4 and 12 all belong to block 0, while byte 16 starts block 1. Four consumers are waiting on just two transfers. That distinction is why a count of outstanding loads can exceed the number of entries.

</details>

We’ll keep this as a comparison design. Your next milestone adds precise timing to the one-request controller so the reference remains simple enough to verify.

## Route requests into outstanding fills
id: merge
minutes: 24
difficulty: hard
summary: Route requests into outstanding fills.
concepts: MSHR, merging

Events are block numbers. A nonnegative b requests a block. A negative event −1−b completes its outstanding fill. Return one string per request, either "new", "merge" or "stall". Omit completions. There are `capacity` entries. A stalled request is dropped for this exercise. Completed blocks immediately leave this tracking model. Completions always refer to outstanding blocks.

### Starter
```python
def solve(events, capacity):
    pass
```

### Solution
```python
def solve(events, capacity):
    live, out = set(), []
    for b in events:
        if b < 0:
            live.remove(-1-b)
        elif b in live:
            out.append("merge")
        elif len(live)==capacity:
            out.append("stall")
        else:
            live.add(b)
            out.append("new")
    return out
```

### Tests
```python
solve([0,0,1,2,1,-1,2],2) == ["new","merge","new","stall","merge","new"]
solve([2,2,-3,2],1) == ["new","merge","new"]
solve([0,1,-1,1],1) == ["new","stall","new"]
solve([],2) == []
solve([3,3],0) == ["stall","stall"]
```

### Hints
- Look for a pending match before testing for free space.

### Editorial
A full table rejects a new block, but it may still accept consumers for existing entries. Completion removes an identity, independent of any future cache hit.

## Milestone 6 · Make every cycle accountable
id: timed_lab
minutes: 43
summary: Extend the Python controller with a timed trace and reconcile two schedules.
concepts: cycle model, comparison, backpressure

Your current model applies a whole cache request inside `access`. That is enough to prove where the latest value lives. It cannot yet tell the CPU how long to wait. We’ll preserve that value model and add a record of what the controller must do at each edge.

#### Build the timeline from your bus log

Open `timed` at TODO 6. It records how long the bus log was, calls your previous code and takes a slice of the new entries. It gives you the answer and the exact sequence of accepted beats. Now add the intervals between them.

Start with the string `"LOOKUP"`. On a hit that single string is the whole timeline. For each beat on a miss, append `gap` copies of `"WAIT"` and then append the original transfer tuple. After the last beat append `"REPLAY"` once. Return `(result, edges)`. An edge means one clock tick. A gap of one means every offered beat spends one clock waiting before the clock on which RAM accepts it.

For R0 on an empty cache, zero gap and data [3, −2, 7, 0], the trace is

```text
LOOKUP
(0, 0, 3)
(0, 4, 4294967294)
(0, 8, 7)
(0, 12, 0)
REPLAY
```

Only the last edge completes the CPU request. Five held cycles have been added to the one cycle already in the processor baseline.

#### Compare equal work

Choose **Load lesson setup** for **Sensor loop** with zero pauses. Finish and pin it. Change the workload to **Scheduled loop**. Look at the same fifteen retirements in fewer clocks. A stage label such as lw·4 names the operation and its instruction address. Use **Retire** to advance to the next completed instruction. Register values show committed state.

```widget
cache-machine scene=sum lesson=timed_lab
```

Change the gap to one and explain the extra four cycles. The simulator’s gap is paid on every word, unlike the once-per-burst preparation time in Chapter 1. `python3 project.py 6` checks the cycle trace against an independent model. It replays 12 program and delay combinations including an eviction at the end of RAM.

One limitation matters. Your Python wrapper changes its state atomically and reconstructs time afterward. The RTL must actually preserve intermediate state through each wait. The next chapter turns this prediction into a sequence of physical updates.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · At gap one, the final sum loop retires 15 instructions in 35 cycles. How many bytes cross the RAM port, and what is the average traffic per processor cycle?

<details class="cpu-check"><summary>Show the reasoning</summary>

Four accepted reads transfer 16 bytes. The cached result is still dirty, so there is no RAM write. Dividing 16 by 35 gives about 0.46 bytes per cycle. Pauses consume time without transferring data.

</details>

Now we need a shared rule for deciding which clock really transferred each word. That rule is the interface between your controller and RAM.

## Recover holds from a timestamped log
id: timeline
minutes: 24
difficulty: medium
summary: Recover holds from a timestamped log.
concepts: CPI, timing

Each request is [first_cycle, completion_cycle], inclusive, in chronological order. Other instructions may execute between requests. Return [total_holds, total_cycles] for a CPU with `base` cycles before memory holds. Reject with [] if a request completes before it begins or overlaps the previous one. Cycles start at 1.

### Starter
```python
def solve(base, requests):
    pass
```

### Solution
```python
def solve(base, requests):
    end = extra = 0
    for start,stop in requests:
        if start<=end or stop<start:
            return []
        extra += stop-start
        end = stop
    return [extra,base+extra]
```

### Tests
```python
solve(26,[[5,10],[18,18]]) == [5,31]
solve(4,[[1,6],[7,7],[8,17],[18,23]]) == [19,23]
solve(10,[]) == [0,10]
solve(12,[[1,2],[2,2]]) == []
solve(12,[[4,3]]) == []
solve(1,[[0,0]]) == []
```

### Hints
- A one-cycle hit has the same first and last cycle.

### Editorial
Subtracting the endpoints counts waiting edges. The successful edge already belongs to the base pipeline schedule.

# 7 · Build the controller in SystemVerilog
Translate a request into a sequence of clocked transfers and verify the controller with a supplied processor.

## How many writes happened?
id: handshake
minutes: 16
summary: Count rising-edge transfers and catch a request that changes under pressure.
concepts: valid, ready, backpressure

The DRAM schedule in Chapter 2 showed why a request can take several cycles. Now put yourself at the cache’s RAM port. You see the same write of 99 to address 4 for three consecutive cycles. Did the cache write three times, or did it wait twice and write once? The address and data alone can’t tell you.

The clock alternates between low and high. Each change from low to high is a **rising edge**. We’ll use those edges as shared moments when both circuits decide whether a word has changed hands.

The **source** raises valid when it offers a word. The **destination** raises ready when it can take that word. A transfer occurs at an edge with both high. The source may issue the next word immediately after that edge. If valid is high and ready is low, the source must keep valid high and the address, direction and write data stable. This ability to make a producer wait is called **backpressure**.

| Edge | Valid | Ready | Byte address | Accepted |
| --- | --- | --- | --- | --- |
| 1 | 1 | 0 | 0 | no |
| 2 | 1 | 0 | 0 | no |
| 3 | 1 | 1 | 0 | yes |
| 4 | 1 | 1 | 4 | yes |

Continuous valid can mean a long wait or several successive transfers. Never use the rising transition of valid as an acceptance counter.

#### Two interfaces, different units

On the CPU side, `mem_read || mem_write` means a request is present. `mem_ready` completes the original operation. On the RAM side, `bus_valid && bus_ready` accepts one beat. A read response is available on **that same edge** by our RAM contract. A real protocol with delayed responses needs distinct tracking for outstanding reads. While ready is low, the test RAM deliberately drives misleading read data.

```widget
cache-bus dirty=0 gap=1 cycle=2
```

Press Clock once. The first word is accepted, but the CPU is still waiting. Compare cycle 2 and cycle 3. The selected address must stay at 64 through both edges.

**Try it** · Can the RAM wait to see valid before asserting ready if the cache also waits for ready before asserting valid?

<details class="cpu-check"><summary>Show the reasoning</summary>

The two sides could wait forever. Drive valid from pending work independent of ready. The environment must eventually accept each stable offer for the controller to make progress.

</details>

Let’s make the transfer rule executable before drawing the controller.

## Write a protocol monitor
id: monitor
minutes: 18
difficulty: hard
summary: Write a protocol monitor.
concepts: handshake, verification

Each sample is `[valid, ready, address, write, data]`. Check that after every rejected valid offer, valid and the entire payload (including data even on reads for this interface) remain stable through acceptance. Return `[first_bad_index, accepted_before_error]` with a zero-based index or −1 if legal. Ending with a pending offer is legal. Ignore payload when idle.

### Starter
```python
def solve(samples):
    pass
```

### Solution
```python
def solve(samples):
    held = None
    count = 0
    for i,row in enumerate(samples):
        v,r = row[:2]
        if held is not None and (not v or row[2:] != held):
            return [i,count]
        if v and r:
            count += 1
        held = row[2:] if v and not r else None
    return [-1,count]
```

### Tests
```python
solve([]) == [-1,0]
solve([[1,0,8,1,4],[1,1,8,1,4],[1,1,12,1,5]]) == [-1,2]
solve([[1,0,8,1,4],[1,1,8,1,9]]) == [1,0]
solve([[0,1,9,0,1],[1,0,8,1,1],[0,1,8,1,1]]) == [2,0]
solve([[1,1,0,0,0],[1,0,4,0,0],[1,0,0,0,0]]) == [2,1]
solve([[1,0,8,0,4]]) == [-1,0]
```

### Hints
- Check the previous obligation before counting this edge.

### Editorial
An offer is owed only after valid without ready. Two adjacent successful beats may carry different payloads.

## Draw the three-state machine
id: controller
minutes: 19
summary: Specify every state transition, output and data update needed for a blocking miss.
concepts: FSM, replay, beat counter

A finite-state machine (FSM) remembers which part of an operation is in progress. Instead of storing the entire history, keep a phase and a two-bit beat counter. A **blocking** cache handles one CPU operation at a time. The CPU already holds the request stable, so its MEM register supplies the target address and store value throughout the miss.

#### Follow R64 after W4

```widget
cache-bus dirty=1 gap=1 cycle=3
```

The white cursor marks one edge. Colored cells mean high. The thin strip shows time in each phase. Move to cycle 9. The controller is accepting its fourth old word. Cycle 10 can present the first read of the new block. The final CPU transfer happens at cycle 18. **Replay is a second visit to LOOKUP**, shown separately to identify that last edge.

| Phase | Condition at edge | Action and next phase |
| --- | --- | --- |
| LOOKUP | idle | stay |
| LOOKUP | hit | return load or update store, complete |
| LOOKUP | miss | set beat 0, choose DRAIN for valid dirty, otherwise invalidate and FILL |
| DRAIN | rejected | preserve all state |
| DRAIN | accepted | advance beat, after 3 clear valid and dirty, start FILL at 0 |
| FILL | rejected | preserve all state |
| FILL | accepted | capture word, after 3 install tag and valid, clear dirty and return to LOOKUP |

#### Why the fourth word is special

Each accepted read writes one array word. Until the fourth edge, the array mixes blocks. An invalid line prevents accidental use. On the fourth edge the last data word and valid bit change together. On the next cycle lookup can safely select any word, including the last one. A two-bit counter wraps from 3 to 0. Test its **old** value to detect the last accepted beat.

With gap g before each beat, a dirty miss occupies 1 + 8 × (1 + g) + 1 cycles. An empty miss occupies 1 + 4 × (1 + g) + 1. The finite bounds assume the gap is bounded. No amount of internal logic can force an unresponsive RAM to finish.

**Try it** · The final fill beat is presented for three cycles with ready = 0, 0, 1. When may valid become one? When is the earliest possible CPU completion?

<details class="cpu-check"><summary>Show the reasoning</summary>

At the third edge of that sequence the fourth word is accepted, so valid can be installed. CPU completion is one lookup edge later. Testing beat == 3 outside the acceptance guard can expose stale data two cycles early.

</details>

The state diagram tells us which action to take. The implementation challenge is deciding exactly when each register may change.

## Generate the exact lower-port waveform
id: offers
minutes: 18
difficulty: hard
summary: Generate the exact lower-port waveform.
concepts: FSM, backpressure

A request for aligned byte address `a` misses in the course cache. `victim` is the old dirty tag or −1 when no drain is needed. Starting immediately after miss detection, consume a list of ready bits. Return one integer per offered edge until the final accepted read or the list ends. Encode a read at x as x and a write as −1−x. Exclude replay.

### Starter
```python
def solve(a, victim, ready):
    pass
```

### Solution
```python
def solve(a, victim, ready):
    base = a//16*16
    old = victim*64 + base%64
    beats = ([-1-old-4*i for i in range(4)] if victim>=0 else [])
    beats += [base+4*i for i in range(4)]
    out = []
    for r in ready:
        out.append(beats[0])
        if r:
            beats.pop(0)
            if not beats:
                break
    return out
```

### Tests
```python
solve(76,0,[0,1,1,1,1,1,1,1,1,1]) == [-1,-1,-5,-9,-13,64,68,72,76]
solve(92,6,[1,1,0,1,1,1]) == [-401,-405,-409,-409,-413,80]
solve(1020,-1,[1,1,1,0,0,1]) == [1008,1012,1016,1020,1020,1020]
solve(4,-1,[]) == []
solve(4,-1,[0,0,1,1,1,1,1]) == [0,0,0,4,8,12]
```

### Hints
- Build an ordered list of transfers first. Advance through it only when ready is high.

### Editorial
Present the current beat before checking ready. A rejected edge repeats the exact same encoding, even on the last word of a drain.

## Read a register transfer as a before-and-after table
id: edge_reason
minutes: 19
summary: Translate one hardware rule into concrete state changes before writing the full controller.
concepts: RTL, nonblocking assignment, wraparound

You are about to turn a Python trace into a circuit. There is one difference worth slowing down for. In a Python function, the line after `beat += 1` sees the incremented value. In a clocked SystemVerilog block, nonblocking assignments schedule the next register contents. The other expressions on that edge still see the old register contents.

Take a two-bit beat counter initially equal to 2. A memory transfer is accepted, then rejected, then accepted again. We want the last word to become valid only after it really arrives.

| Edge | Beat before | Accepted | Slot written | Beat after | Line valid after |
| --- | --- | --- | --- | --- | --- |
| 1 | 2 | yes | 2 | 3 | no |
| 2 | 3 | no | none | 3 | no |
| 3 | 3 | yes | 3 | 0 | yes |

#### Find the condition that owns each change

A counter of width two wraps at four because it retains only its lowest two bits. On edge 3 the expression `beat == 3` is true even though `beat <= beat + 2'd1` also runs. The old value selects slot 3. The new zero belongs to the next transaction.

If the counter test sits outside the acceptance condition, edge 2 can publish an incomplete line. To catch that bug, choose a requested word in the last slot, arrange a pause immediately before its transfer and put a conspicuous dummy value on the input during the pause. Our testbench drives the hexadecimal pattern `deadbeef` during rejected reads. If it appears in the final line, the controller sampled an invalid response.

#### A simple review method

For each register in your proposed design, write the condition that authorizes an update. Valid changes at reset, invalidation or successful completion of a fill. The word array changes on a store hit or an accepted fill beat. During a rejected offer, none of the fields needed to repeat that offer can change. This is register-transfer level design, usually shortened to **RTL**.

**Try it** · A counter starts at 3 and ready stays low for two cycles. Should the controller keep bus_valid high? How many writes to the data array are allowed?

<details class="cpu-check"><summary>Show the reasoning</summary>

Keep the offer valid and stable through both cycles. Neither rejection authorizes an array update. A third cycle with ready high can commit one word, wrap the counter and publish the line together.

</details>

Use this table as your first debugging tool when you turn the controller into SystemVerilog.

## Catch premature line publication
id: beat_index
minutes: 9
difficulty: medium
summary: Catch premature line publication.
concepts: RTL, valid

Starting with beat zero and a pending fill, ready is 1, 0, 1, 1, 0, 0, 1. Count the first sample as edge 1. Which edge may first set the valid bit? Enter a decimal integer.

### Answer
- 7

### Hints
- Count successful transfers, including the last one.

### Explanation
Edges 1, 3, 4 and 7 transfer data. Edges 5 and 6 offer beat three without accepting it.

## Check an edge-level invariant
id: publish
minutes: 24
difficulty: hard
summary: Check an edge-level invariant.
concepts: verification, control

Samples are [beat_before, ready, publish] during a continuously valid four-word fill. The first expected beat is 0. Return the first zero-based index where the beat is wrong, publish differs from accepting beat 3 or samples continue after publication. Return −1 for a legal prefix, including one that stops early.

### Starter
```python
def solve(samples):
    pass
```

### Solution
```python
def solve(samples):
    beat = 0
    for i,(b,r,p) in enumerate(samples):
        if beat==4 or b!=beat or bool(p)!=(beat==3 and bool(r)):
            return i
        beat += r
    return -1
```

### Tests
```python
solve([[0,1,0],[1,1,0],[2,1,0],[3,0,0],[3,1,1]]) == -1
solve([[0,1,0],[1,1,0],[2,1,0],[3,0,1]]) == 3
solve([[0,0,0],[1,1,0]]) == 1
solve([[0,1,0],[1,1,0],[2,1,0],[3,1,0]]) == 3
solve([[0,1,0],[1,1,0],[2,1,0],[3,1,1],[0,1,0]]) == 4
solve([]) == -1
```

### Hints
- Keep the number of accepted words as a separate integer. Let it reach four.

### Editorial
The monitor must infer the expected beat independently. Using the device's counter as the only source of truth would miss a skipped beat.

## From a Python timeline to a clocked circuit
id: lab_start
minutes: 22
summary: Run a dependency-free model, compile the starter and locate the request boundaries.
concepts: SystemVerilog, Verilator, testbench

You’ve designed the behavior of the controller on paper. Now you’ll connect it to the processor. Start with the familiar sensor loop. Your first goal is to recognize the four requests you predicted in Chapter 1 in the output from a hardware simulation.

#### Find your place in the project

The Python model predicts what should happen. The hardware description specifies what each circuit does on a clock edge. A **testbench** surrounds the CPU and cache with simulated memory, supplies the clock and records what actually happens. The runner compares the two accounts and stops at a discrepancy.

| File | What to look for |
| --- | --- |
| `rv32.py` | the sensor program and the instruction-by-instruction result |
| `lab.py` | the test programs, predicted transfers and comparison logic |
| `cpu.sv` | the pipeline that waits for memory |
| `cache.sv` | the incomplete controller you will edit |
| `tb.sv` | the memory port and the signals recorded at each edge |

Continue in the directory containing your finished `model.py`. If you joined here, [download the complete kit](/static/cache-lab.zip) and extract it. Open a terminal in the directory containing `lab.py`. The project is self-contained. It includes an adapted five-stage CPU, instruction encoder, independent instruction interpreter, RAM, test programs, a cache skeleton and a reference implementation in `solution/`.

#### Start without hardware tools

Use Python 3.10 or newer. The model uses only the standard library. First run `python3 lab.py --model --case sum --trace`. Find the four CPU entries. You should recognize reads of 0, 4 and 8 followed by a write of 8 at address 12. Four RAM reads appear before the first CPU read. Look for a RAM write of the sum. Its absence is the puzzle you solved when you learned about dirty lines.

Now add the second block that competes for the same row.

```sh
python3 lab.py --model --case conflict --trace
```

Read the output from top to bottom. BUS means an accepted RAM beat. CPU means the original request completed. The direction comes next, followed by a decimal byte address and an eight-digit hexadecimal value. The pattern `fffffffe` is −2 in 32-bit two’s complement, and `00000063` is 99. The first four BUS reads must precede CPU R0. The model predicts 19 held cycles and prints the final resident words.

#### Compile your first circuit

Install Verilator 5, make and a C++ compiler. With Homebrew and the macOS command line tools use `brew install verilator`. On Debian or Ubuntu try `sudo apt install verilator build-essential`. Check that `verilator --version` reports version 5. From the extracted folder run these commands separately.

```sh
python3 lab.py --stage 0
python3 lab.py --reference --case sum --trace
```

The first compiles your unfinished cache with `cpu.sv` and `tb.sv`. Boot uses no data memory, so it should pass. The second compiles the supplied solution. You should see 31 cycles, 15 retirements and four reads. The runner builds in a temporary directory and leaves your source untouched.

#### Read the starter as a circuit

Open `cache.sv`. A `logic [31:0]` is a bundle of 32 bits. `words [4][4]` indexes row then slot. A continuous `assign` or `wire` expression follows its inputs. An `always_comb` block computes current outputs with blocking assignments (`=`). Defaults on every path prevent unintended storage. In `always_ff @(posedge clk)`, nonblocking assignments (`<=`) compute from old values and update registers together after the edge.

#### Translate one rule into hardware

Start with a rule you already know. A word crosses the RAM port when valid and ready are both high. In hardware we can give that condition a name and use it to update a counter.

```systemverilog
wire accepted = bus_valid && bus_ready;
logic [1:0] count;
always_ff @(posedge clk) begin
    if (reset) count <= 0;
    else if (accepted) count <= count + 2'd1;
end
```

This is a separate example to read. The starter already has a beat counter. Here `2'd1` is the number one written with two bits. A two-bit counter can hold 0 through 3, so after 3 it wraps to 0. When neither condition is true, the register keeps its value.

Try a trace with count initially zero and acceptance values 1, 0, 0, 1. Just after each edge the count reads 1, 1, 1, 2. Two cycles went by without changing which word we wanted. In your controller the same idea applies separately to the drain and fill phases.

The TODO comments divide your work into three build stages. Work only in the top-level `cache.sv` for now. Keep array names because the checker inspects their final contents.

**Try it** · Why does boot pass with hit hardwired low? What failure should you expect if you now run stage 1 unchanged?

<details class="cpu-check"><summary>Show the reasoning</summary>

Boot executes only an addition and the stop jump. Neither accesses data. The first load of the stream program will instead hold forever until the testbench timeout. This separates a working toolchain from a working cache.

</details>

Your first implementation target is sixteen sequential loads, with no stores to confuse the evidence.

## Controller build · Make the six-cycle load work
id: lab_fill
minutes: 32
summary: Implement clean misses, hits and replay, then test the last legal word in memory.
concepts: RTL, refill, alignment

Start with `python3 lab.py --model --case stream --trace`. Sixteen loads access 0, 4, …, 60. RAM contains its word numbers. Predict the first return and the final return. Byte 0 selects word 0. Byte 60 selects word 15. The challenge is returning each exactly once.

#### Complete the TODO 1 slots

1. In the combinational block compute hit from valid and the selected tag. Read `words[row][slot]` into load_data. The supplied completion logic also checks phase and request.
2. During FILL, assert bus_valid and drive a read address. For a request at 12 the first beat must read 0. In SystemVerilog braces concatenate fields. For example, `{addr[31:4], 4'b0000}` clears the offset. Replace the high two zeros of that suffix with the two-bit beat counter.
3. On a lookup miss, invalidate the selected row and enter FILL. The starter already resets beat there.
4. Inside the accepted FILL branch, capture bus_rdata into the slot indexed by **beat**. Increment beat. On the old beat 3, write the tag, set valid, clear dirty and return to LOOKUP. The held load now succeeds.

```sh
python3 lab.py --stage 1
python3 lab.py --case edge --trace
```

The stream should have four misses, twelve hits, sixteen accepted reads and twenty held cycles. The edge test starts with R1020. Its block begins at 1008. Addresses 1008, 1012, 1016 and 1020 are legal. A request-derived burst starting at 1020 walks outside RAM on the second beat.

#### Diagnose a failure by its first event

If the first returned value is correct and the second is wrong, inspect the array write index. The requested slot stays fixed during the refill. The beat changes. Using slot for both can overwrite the same word four times. If the run times out after a complete fill, inspect the installed valid bit and tag before touching the CPU.

**Try it** · For the stream, how many times should the counter wrap? How many times should CPU readiness be observed on a request?

<details class="cpu-check"><summary>Show the reasoning</summary>

Four wraps, one per fill. There are sixteen CPU completions. Counting four CPU completions per fill happens to give the same total here, but fails for R1020 alone. One line transaction services one pending CPU request.

</details>

Once loads work, make a store create a dirty line without changing its neighbors.

## Protect partial lines from lookup
id: install
minutes: 18
difficulty: medium
summary: Protect partial lines from lookup.
concepts: refill, counters

A cold refill starts with four unknown words represented by −1. For each `[ready, data]` sample up to and including the fourth accepted beat, append the visible requested word if the line is now complete, otherwise −1. Return `[visibility, final_words]`. Values are nonnegative. Ignore later samples.

### Starter
```python
def solve(slot, samples):
    pass
```

### Solution
```python
def solve(slot, samples):
    line = [-1]*4
    n = 0
    visible = []
    for ready,value in samples:
        if ready:
            line[n] = value
            n += 1
        visible.append(line[slot] if n==4 else -1)
        if n==4:
            break
    return [visible,line]
```

### Tests
```python
solve(0,[[1,7],[1,8],[1,9],[0,0],[1,10]]) == [[-1,-1,-1,-1,7],[7,8,9,10]]
solve(3,[[1,0],[1,1],[1,2],[1,3],[1,4]]) == [[-1,-1,-1,3],[0,1,2,3]]
solve(1,[[0,7],[1,8],[1,9]]) == [[-1,-1,-1],[8,9,-1,-1]]
solve(0,[]) == [[],[-1,-1,-1,-1]]
```

### Hints
- Count accepted words, starting at zero. Report visibility after each edge.

### Editorial
Receiving the requested word early is insufficient for a line-level valid bit. The fourth acceptance is the publication point.

## Milestone 7 · Save a dirty victim in hardware
id: lab_dirty
minutes: 38
summary: Implement write allocation and writeback with a falsifiable corruption experiment.
concepts: RTL, store replay, victim address

The same lookup that completes a load can now accept a store. The CPU and cache both observe the rising edge. The CPU moves on, and the cache updates exactly one word and sets its row’s dirty bit.

#### Hardware stage 2 · A store as the first operation

Inside the hit branch, condition the update on mem_write. Use slot as the word index. Do nothing to dirty on a load hit. A store miss follows the existing fill path and eventually reappears as a hit. Run `python3 lab.py --stage 2`. The new program writes 99 at 4 before loading addresses 0, 4 and 8. The three returns should be 3, 99 and 7. There are no accepted RAM writes.

#### Hardware stage 3 · Commit the old address

Revisit the miss branch you wrote in milestone 1. Test valid and dirty before invalidating anything. For a dirty victim enter DRAIN and leave the old line untouched. Drive bus_valid and bus_write throughout that phase. Use the victim’s tag, selected row, beat and two low zeros. The meaningful fields have widths 4 + 2 + 2 + 2 = 10. Prefix 22 zero bits for the full address port. Select bus_wdata with the beat counter.

Increment only on an accepted write. After beat 3 clear valid and dirty, wrap to zero and enter FILL. Reuse the clean refill and replay logic.

```sh
python3 lab.py --stage 3
python3 lab.py --case conflict --trace
python3 lab.py --case reverse --trace
```

In **reverse**, a cold store of zero at 1020 dirties the highest block. R60 selects the same row. The first write must go to 1008. R1020 must later return zero. This checks that a nonzero old tag and a nonzero row both survive reconstruction.

#### Break it on purpose

Save a copy. Substitute the incoming tag in the write address. Run conflict and note the first mismatch. Restore your version and run stage 3 again. Explain why checking only the total write count cannot detect the substitution.

#### Connect the first seven milestones

Run `python3 project.py 7`. This command retests the Python model you built in Chapters 1–6 and then tests your cache against the supplied CPU through hardware stage 3. The numbered hardware stages in `lab.py` are smaller checkpoints inside the project. `project.py` uses chapter numbers throughout. Keep both your working RTL and the failing trace from the mutation experiment.

**Try it** · What would happen if every read hit cleared dirty, and the program performed W4=99, R0, R64, R4?

<details class="cpu-check"><summary>Show the reasoning</summary>

The second operation hits the same line and mistakenly clears its obligation. R64 can discard the block without a drain. R4 then returns the old −2. This sequence is a useful additional test because it reads a different word between the store and eviction.

</details>

The cache now works with a CPU that already knows when to wait. Next you’ll implement the missing control logic on the CPU side.

## Locate the last victim beat
id: reverse_addr
minutes: 6
difficulty: medium
summary: Locate the last victim beat.
concepts: writeback, bit fields

R60 replaces a dirty block containing byte 1020. The first write is accepted, the second waits twice, and the third is accepted immediately. What byte address must remain on the port throughout any waits for the fourth write? Enter a decimal integer.

### Answer
- 1020

### Hints
- Recover the old block base and add three word offsets.

### Explanation
Tag 15 and row 3 reconstruct 960 + 48 = 1008. Beat 3 adds 12. Waiting does not advance the beat.

# 8 · Integrate the five-stage RISC-V CPU
Make the real pipeline wait, resume and retire exactly once. Compare its behavior with your model.

## Freeze a pipeline without losing a branch
id: freeze
minutes: 18
summary: Distinguish a load-use bubble from a complete hold and resolve competing updates.
concepts: interlock, writeback, forwarding

A register between pipeline stages holds the current instruction until the next edge. A signal called an **enable** lets us choose whether to capture new inputs or keep the current contents. We can use those enables to make the CPU wait while the cache continues to run.

Place a load in MEM, a taken branch in execute and an older add in writeback. The load misses. If the branch takes effect now, younger instructions might move while MEM is occupied. If the older add is counted on each waiting edge, one instruction retires many times. If the whole chip stops clocking, the miss can never finish.

Here **older** means earlier in program order. The branch is younger than the load, and the add is older. **Forwarding** lets an instruction use a result directly from a later stage before that value reaches the register file. Keeping the older result available is one reason to hold writeback too.

#### Use a clock enable on pipeline state

In the SystemVerilog below, `||` means either signal is true, `&&` means both are true and `!` reverses a true or false condition. Read the first line aloud. Hold the pipeline when the CPU is requesting a read or a write and the cache is still unable to complete it.

```systemverilog
wire hold = (mem_read || mem_write) && !mem_ready;
assign retire = w.f.valid && !reset && !hold;
assign reg_write = retire && w.rd != 0;
```

Here `w.f.valid` means writeback contains a real instruction, and `w.rd` is its destination register. Set PC and pipeline registers to their initial values on reset. Otherwise update them and the register file only when hold is false. Leave the cache running on every clock. A writeback value needed for forwarding stays in its register during the wait.

| Priority | Action |
| --- | --- |
| reset | clear pipeline and start a fresh experiment |
| memory hold | freeze PC, decode, execute, MEM and writeback |
| redirect | let older stages advance, discard two younger instructions and redirect PC |
| load-use dependence | advance older work, hold fetch and decode, insert empty execute slot |
| ordinary | advance all stages |

On the release edge the branch can redirect and the older add can commit once. The memory request must remain driven by MEM while held. Gating it with hold can make the request disappear while the cache is trying to complete it.

#### An invisible destination

A load into x0 still makes a memory request. Only its register write disappears. The project includes such a load immediately before a branch. A checker that looked only at final registers could miss the absent access.

**Try it** · Suppose a miss freezes the machine for five cycles while an older store is in writeback. How many times should that store be issued to the cache during the freeze?

<details class="cpu-check"><summary>Show the reasoning</summary>

Zero. Its memory operation completed when it left MEM. Writeback holds the instruction for retirement accounting. On release it retires once, without issuing the store again.

</details>

You have the necessary control rules. Next make them concrete in the supplied CPU and controller.

## Audit a held retirement
id: release
minutes: 6
difficulty: medium
summary: Audit a held retirement.
concepts: commit, hold

A valid writeback instruction is present from cycle 8. A simultaneous MEM request misses on cycle 8, drains a dirty victim and refills. There are exactly three rejected beats in total. On which numbered cycle does that older instruction retire? Enter a decimal integer.

### Answer
- 20

### Hints
- Count cycle 8 as the first of the service cycles.

### Explanation
Ten service cycles plus three rejected edges span cycles 8 through 20 inclusive. The CPU advances on cycle 20.

## Choose the pipeline action
id: hold_logic
minutes: 24
difficulty: hard
summary: Choose the pipeline action.
concepts: priority, control

Each sample is [reset, request, ready, redirect, load_use, wb_valid] with 0/1 flags. Return a list of [action, retire] pairs. Use priority RESET, HOLD, JUMP, BUBBLE, RUN. An older valid writeback retires on a jump or bubble, but never during reset or hold.

### Starter
```python
def solve(samples):
    pass
```

### Solution
```python
def solve(samples):
    out = []
    for reset,req,rdy,jump,dep,valid in samples:
        hold = req and not rdy
        act = "RESET" if reset else "HOLD" if hold else "JUMP" if jump else "BUBBLE" if dep else "RUN"
        out.append([act,int(valid and not reset and not hold)])
    return out
```

### Tests
```python
solve([[0,1,0,1,0,1],[0,1,1,1,0,1]]) == [["HOLD",0],["JUMP",1]]
solve([[1,1,0,1,1,1]]) == [["RESET",0]]
solve([[0,0,0,0,1,1],[0,0,0,0,0,0]]) == [["BUBBLE",1],["RUN",0]]
solve([[0,1,1,1,1,0]]) == [["JUMP",0]]
solve([]) == []
```

### Hints
- Ready matters only with an active request.

### Editorial
Control priority and retirement are related but different decisions. A bubble inserted in EX still allows an older instruction to leave WB.

## Milestone 8 · Wire your cache into the pipeline
id: cpu_lab
minutes: 48
summary: Implement the three changes that let a five-stage core wait and resume exactly once.
concepts: CPU integration, register enable, retirement

The previous chapter tested your controller against a supplied CPU that already knows how to wait. Now you own that interface. You’ll make three changes to a second copy of the CPU and compare your result with the one that passed the earlier tests. Keep your working `cache.sv`.

#### Try the broken interface first

Run `python3 lab.py --own-cpu --case sum --gap 1`. This selects `my_cpu.sv`, a version with the new port but three unfinished behaviors. The CPU can advance while the first reading is still missing. Depending on the first exposed error you may see a premature commit or a changed request. Record the first failure.

Choose **Load lesson setup** for **Sensor loop**, 64 B, one way and one pause per beat. Advance to cycle 5, when the first load reaches MEM. x2’s setup instruction is in WB. Move one clock at a time and watch both instructions stay in place until the data is safe to use.

```widget
cache-machine scene=sum gap=1 lesson=cpu_lab
```

#### Edit only my_cpu.sv

**TODO 8a · Request lifetime.** The memory stage holds the address, write data and direction. Define hold from a pending read or write and the absence of mem_ready. A cycle with no request must always be allowed to advance. Do not feed hold back into mem_read or mem_write.

**TODO 8b · Retirement.** The existing valid and reset checks identify a candidate. Exclude a held cycle too. Check that reg_write already depends on retire. This keeps the visible result stable for forwarding and suppresses repeated writes.

**TODO 8c · Register update.** In the clocked block, keep reset as the first priority. Add a condition to the branch that updates the PC, the register file and all pipeline registers. While held, execute none of those assignments. Let the cache continue clocking in its own module. On the release edge allow the ordinary redirect and dependency logic to take effect.

#### Which clock releases the pipeline?

First predict how many times RAM will accept a read while the CPU keeps presenting R0. Run `python3 lab.py --own-cpu --case sum --gap 1 --edges`. In each printed row, the first ready belongs to the CPU and the second belongs to RAM. These signals are sampled immediately before the named edge. The simulator shows the same request alongside the resulting storage and counters.

| Clock | CPU sees | RAM sees | What changes at the edge |
| --- | --- | --- | --- |
| 5 | R0, ready low | No offer | LOOKUP detects a miss and starts FILL. |
| 6 and 7 | R0 held | One read of byte 0, accepted at 7 | Word 0 becomes 3. |
| 8 and 9 | R0 held | Read byte 4, accepted at 9 | Word 1 becomes −2. |
| 10 and 11 | R0 held | Read byte 8, accepted at 11 | Word 2 becomes 7. |
| 12 and 13 | R0 held | Read byte 12, accepted at 13 | Word 3 becomes 0 and the line becomes valid. |
| 14 | R0, ready high | No offer | LOOKUP now hits. The load advances and the older instruction writes x2. |

There is only one CPU read here. The controller spends nine clocks holding it, then one completing it. The browser calls the second lookup **Replay** because it belongs to the original miss. Counting it as a new hit would inflate your hit rate. At clock 14 the first retirement belongs to the setup instruction in WB. The load still has to reach WB itself.

#### Check your prediction against your own circuit

Choose **Save CSV**. Put `sum-cycles.csv` beside `lab.py`. If you started with an earlier kit, extract the new kit separately and copy only `lab.py`, `project.py` and `tb.sv` into your working folder. Keep your edited files.

```text
python3 lab.py --own-cpu --case sum --gap 1 --compare-csv sum-cycles.csv
```

Look for `CSV matches 35 CPU cycles`. For a controlled failure, rerun the same file with `--gap 0`. Predict the first differing clock before reading the diagnostic. With no pause, the offer at clock 6 is accepted immediately. The address still agrees, but `ram_accepted` differs. A matching final sum alone would miss that distinction.

Switch to **Scheduled loop**, export again and use `--case scheduled --gap 1 --compare-csv scheduled-cycles.csv` with the same CPU. Explain how the total can fall by three cycles while the number of held clocks stays at nine.

Finally run `python3 project.py 8`. This compiles your cache with your CPU and checks your Python event stream as well as RTL against the independent model. For a version of your own Course 3 processor, port these same changes on a separate copy after this baseline passes.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · What happens if you change only the retirement condition and leave the sequential block advancing?

<details class="cpu-check"><summary>Show the reasoning</summary>

While retirement is suppressed, the next instruction can overwrite the MEM register. The original request can disappear and the saved writeback value can be lost. Preventing double counts and preserving the pipeline are separate obligations.

</details>

The next task is to convince a skeptical reviewer that a test can distinguish a plausible broken implementation from a correct one.

## Predict the scheduled sensor loop
id: end_to_end
minutes: 9
difficulty: medium
summary: Predict the scheduled sensor loop.
concepts: pipeline, cycles

The scheduled loop has fifteen retired instructions and two taken branches with a two-cycle penalty each. There are no load-use bubbles. Starting empty, RAM rejects every beat twice. How many cycles elapse through retirement of the stopping jump? Enter a decimal integer.

### Answer
- 36

### Hints
- Add four pipeline fill cycles and a single clean miss penalty.

### Explanation
The ideal baseline is 15 + 4 + 4 = 23. Add four transfers taking three cycles each and one extra lookup. Total 36.

## Stress test · Prove the CPU still works
id: lab_stress
minutes: 35
summary: Run the full integration suite and design an adversarial test of your own.
concepts: simulation, differential testing, regression

Run the controller with deliberate pauses. In the RAM model a gap of three means each beat is rejected three times before being accepted. Idle cycles between offers never spend this budget.

```sh
python3 lab.py --own-cpu --stage 4
python3 lab.py --own-cpu --case conflict --gap 3 --trace
python3 lab.py --own-cpu --compare-model
```

The gap-three conflict run must have 19 + 16 × 3 = **67 held cycles**. Stage 4 also places a taken branch behind a missing load into x0. Watch for an extra store at 8. The final command runs 30 programs at three gap settings. It includes the original CPU regression and four reproducible scattered-access programs.

#### Match the diagram to your hardware

Run `python3 lab.py --own-cpu --case conflict --gap 1 --edges`. Each row shows signals just before a rising edge that has a CPU request. The first ready belongs to the CPU. The valid, ready and write columns on the right belong to RAM. Ignore bus_addr whenever valid is zero. Find the 18 consecutive rows where the CPU address is 64. Count from the start of that group, since the diagram uses local cycle numbers.

```widget
cache-bus dirty=1 gap=1 cycle=9
```

The ninth row should accept a write to byte 12. The tenth row should offer a read at 64 while RAM is paused. The eighteenth row is the replay. It appears as LOOKUP in the circuit and the CPU is finally ready. If any of those differ, find the first mismatch before inspecting the final sum.

#### Three independent questions

**Did the program execute correctly?** The sequential interpreter in rv32.py executes one legal instruction at a time. Compare each retired PC, instruction word, destination and result against it. This catches accidental extra retirements, even when they leave the final register values unchanged.

**Did the controller perform exactly the right transactions?** The Python cache model in lab.py works a whole block at a time. It predicts a stream containing CPU accesses, BUS transfers and WAIT events. A BUS event followed by WAIT describes one accepted lower beat during a held CPU cycle. They share an edge. The testbench also checks that pending offers remain stable.

**Where is each value now?** Compare all RAM words and every valid line’s tag, dirty bit and data at the stop instruction. Checking just RAM would reject a correct dirty store. Checking just the cache would miss damage to an evicted block.

#### Add one regression

In `programs()` in lab.py, after the local data array is defined, insert this case. A tuple for sw uses source, base, byte offset. A tuple for lw uses destination, base, byte offset.

```python
    yield 5, "keep_dirty", [
        ("addi",1,0,99), ("sw",1,0,4), ("lw",2,0,0),
        ("lw",3,0,64), ("lw",4,0,4), rv32.STOP
    ], data
```

Run `python3 lab.py --own-cpu --case keep_dirty --gap 2 --trace`. Now deliberately clear dirty on each read hit. Confirm that the new test fails and undo the change. This is **mutation testing**. It checks whether a plausible defect can survive your tests.

**Try it** · Would a test comparing only final x4 detect a duplicated writeback of exactly the same value to the same address?

<details class="cpu-check"><summary>Show the reasoning</summary>

Usually no. The final bits can agree even when the port violated the contract. Ordered bus events and total held cycles expose the duplicate. An extra operation might have visible side effects with a different destination device.

</details>

Your CPU now has a memory system that survives delayed responses. Next we’ll ask what happens when another observer reads the same address.

## Reconstruct architectural memory at halt
id: overlay
minutes: 18
difficulty: hard
summary: Reconstruct architectural memory at halt.
concepts: verification, ownership

Return a new list of logical words from `ram` and a list of resident valid rows `[row, tag, dirty, words]`. RAM has a multiple of 16 words and all entries fit. Each of the four rows appears at most once. Return `[]` on any clean line that disagrees with RAM. Dirty rows supply all four words. Do not mutate the inputs.

### Starter
```python
def solve(ram, lines):
    pass
```

### Solution
```python
def solve(ram, lines):
    out = ram[:]
    for row,tag,dirty,words in lines:
        i = 16*tag + 4*row
        if not dirty and ram[i:i+4] != words:
            return []
        out[i:i+4] = words
    return out
```

### Tests
```python
solve([3,-2,7,0,0,0,0,0,0,0,0,0,0,0,0,0],[[0,0,1,[3,-2,7,8]]]) == [3,-2,7,8,0,0,0,0,0,0,0,0,0,0,0,0]
solve([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[[3,0,0,[0,0,0,1]]]) == []
solve([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[[2,0,1,[1,2,3,4]]]) == [0,0,0,0,0,0,0,0,1,2,3,4,0,0,0,0]
solve([0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0],[[1,1,1,[1,2,3,4]]]) == [0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,1,2,3,4,0,0,0,0,0,0,0,0]
```

### Hints
- The inverse address gives bytes. Divide by four before indexing RAM.

### Editorial
A clean copy carries a consistency promise that a dirty one does not. Check the promise separately from reconstructing the logical contents.

# 9 · When more than one observer sees memory
Reason about translation, ownership and ordering. Catch a defect that hides behind a correct final register.

## How can a debugger safely see the sum?
id: flush
minutes: 16
summary: Extend the ownership argument to a second observer and design an explicit clean operation.
concepts: clean, invalidate, coherence

At the end of the lab, go back to the very first diagram. Its last step copied 8 directly from a register to RAM. The cached machine in your simulation took a different route. Even after the store, RAM[12] still reads zero. The CPU’s cache contains 8. A subsequent R12 by the core would return 8. A device reading RAM directly could see zero. Our proof assumed exactly one observer using the cache. Adding another observer changes the contract.

#### Force the answer out using existing hardware

Append a load from 64 after the store and before the stop jump. It competes for row 0. A correct controller must send four old words to RAM, including 8 at address 12, before filling the new line. Try adding `rv32.SUM[:-1] + [("lw",5,0,64),rv32.STOP]` as a new program with initial data [3,−2,7]. Trace it with gap zero. This demonstration relies on a particular mapping. Software cannot generally assume arbitrary real hardware has that mapping.

#### Design a clean command

**Clean** means write dirty contents to the lower level. **Invalidate** means discard a cached copy. Define the semantics of a flush explicitly. For a clean-and-invalidate operation, stop accepting new requests, wait for any active access to finish, then walk rows 0 through 3. Send four beats for each valid dirty row. Invalidate clean rows directly. Clear a dirty row only after the final accepted beat. Signal completion after the final row. A reset that simply clears valid can lose data. The lab uses reset only to start a new experiment.

#### More than one writer

If a device can also write RAM, cleaning beforehand is insufficient. A cached clean line can become stale afterward. One solution is an ownership protocol where the CPU stops accessing a buffer, cleans it, the device operates and the CPU invalidates obsolete copies before reading again. Hardware coherence can track sharers and arrange invalidation or forwarding. Ordering operations across different addresses is a further question. The supplied controller implements neither multi-agent coherence nor device access.

**Try it** · A device writes 17 to address 12 while the CPU still owns a dirty line with 8 there. Could an unrelated later access destroy the 17?

<details class="cpu-check"><summary>Show the reasoning</summary>

Yes. R64 can drain the whole old line, putting 8 back over 17. Even changes to neighboring words can be lost with a whole-line writeback. Ownership boundaries should respect the transfer granularity.

</details>

Write a clean planner that names every beat before you add the optional state machine.

## Plan a clean-and-invalidate sweep
id: clean_plan
minutes: 18
difficulty: medium
summary: Plan a clean-and-invalidate sweep.
concepts: flush, eviction

Entries arrive in arbitrary order as `[row, valid, dirty, tag]` with unique row numbers 0–3. Omitted rows are invalid. Return the list of write byte addresses in ascending row order, then ascending beat order within a row. Do not sort by physical address.

### Starter
```python
def solve(entries):
    pass
```

### Solution
```python
def solve(entries):
    writes = []
    for row,valid,dirty,tag in sorted(entries):
        if valid and dirty:
            base = tag*64 + row*16
            writes.extend(base+4*j for j in range(4))
    return writes
```

### Tests
```python
solve([[3,1,1,0],[0,1,1,1]]) == [64,68,72,76,48,52,56,60]
solve([[0,0,1,9],[2,1,0,3]]) == []
solve([[3,1,1,15]]) == [1008,1012,1016,1020]
solve([]) == []
solve([[1,1,1,0],[0,1,0,1],[2,1,1,1]]) == [16,20,24,28,96,100,104,108]
```

### Hints
- The row counter supplies the index even when no CPU request is active.

### Editorial
Sweep rows in controller order. Concatenate the stored tag with the counter and the current beat. Invalid rows create no traffic regardless of dirty.

## Can a lookup start before translation finishes?
id: translation
minutes: 18
summary: Derive a safe indexing limit using a page offset and construct an aliasing counterexample.
concepts: virtual memory, TLB, VIPT

Our core sends physical byte addresses straight to RAM. A processor running multiple programs may instead present each process with its own **virtual** address space. A page table maps fixed-size virtual pages to physical frames, along with permissions. A translation lookaside buffer (TLB) caches recently used mappings. A TLB miss asks for translation work. A data-cache miss asks for data. Either can happen without the other.

#### Find the bits that survive translation

For a 4 KiB page, the low twelve address bits are a byte offset carried unchanged into the physical address. In hexadecimal, each digit represents four bits. Suppose virtual page 0x12 maps to physical frame 0x97. Address 0x12348 translates to 0x97348. The low three digits stay 348. The TLB or page-table walk must also confirm permission before a load or store completes.

The simplest physically indexed and tagged cache waits for the physical address before choosing the set. A **virtually indexed, physically tagged** (VIPT) cache can read the candidate set using virtual bits while the TLB produces the physical tag. Compare the physical tags once translation finishes. This overlap is particularly simple when every bit selecting a set is inside the page offset.

#### Derive the limit

With 64-byte lines, six offset bits are spoken for. Six of the twelve page-offset bits remain, enough for 64 sets. Multiply 64 sets by 64 bytes and you get 4 KiB per way. With eight ways, a 32 KiB cache can use this layout. In general, **capacity divided by ways must fit in one page** for this simple power-of-two indexing scheme without extra alias handling.

Why care? Virtual pages 0x12 and 0x13 might map to the same physical frame. If address bit 12 chooses a set, these two names can put copies of the same physical block in different sets. Updating one can leave the other stale. Physical tag comparison inside only the selected set will not find the other copy.

Keep the 4 KiB page and 64-byte line fixed in the diagram. Begin with 64 KiB and eight ways. Count how many set-selection bits sit outside the page offset. Double the ways, then explain why the problem disappears even though the total data capacity stays constant.

```widget
cache-pages
```

**Try it** · In a 64 KiB cache with eight ways and 64-byte lines, how many bits index a set? What goes wrong with a 4 KiB page?

<details class="cpu-check"><summary>Show the reasoning</summary>

There are 1,024 lines and 128 sets. Seven set bits plus six offset bits use thirteen low bits, one too many. A designer could double associativity, wait for translation before indexing or add explicit alias handling.

</details>

Even when every core agrees on the physical address, private caches can hold different copies of its data. We need a way to coordinate ownership.

## Size the cache for parallel translation
id: vipt
minutes: 6
difficulty: hard
summary: Size the cache for parallel translation.
concepts: page offset, VIPT

A 64 KiB cache has 128-byte lines and uses simple power-of-two VIPT indexing. The minimum page size is 8 KiB. What is the minimum number of ways that keeps all set-selection bits inside the page offset? Enter a decimal integer.

### Answer
- 8

### Hints
- Bound the capacity of one way by the smallest page size.

### Explanation
Thirteen page-offset bits minus seven line-offset bits leave six index bits. The 512 lines must share at most 64 sets. Eight ways suffice.

## Two processors, two answers to the same load
id: coherence
minutes: 25
summary: Trace a snooping protocol that permits many readers or a single writer.
concepts: coherence, MSI, ownership

Add a second processor to the station. Core A computes the new temperature. Core B updates the display. Each has its own cache and both refer to the same physical result word. A writes 8. B reads the word and sees zero. You already know how that can happen with a debugger. This time B can keep returning zero even after RAM changes, because B may have its own old copy.

#### Give a line permissions

The **MSI** protocol associates a state with each cached line. Our teaching version assumes a shared bus that serializes ownership transactions. Both caches observe those transactions, a technique called snooping. Each state describes what the local core is allowed to do.

| State | Read locally | Write locally | Who can hold another valid copy? |
| --- | --- | --- | --- |
| I · invalid | no | no | anyone |
| S · shared | yes | request ownership first | other readers |
| M · modified | yes | yes | nobody |

A read miss asks the bus for a copy. In this version, if a modified owner exists it provides the newest words and updates RAM, then both cores end in S. A writer obtains exclusive permission before changing its copy. If it was already a reader, it can invalidate other readers without fetching the same data again. For this simplified bus model, assume all required acknowledgments arrive before the operation completes.

```widget
cache-share
```

#### Reproduce the disagreement

Switch to **Private copies**. Stop at event 2. Both cores hold zero. Event 3 writes 8 into A. Event 4 reads from B’s stale copy. Select **Snooping MSI** without changing the event. B now returns 8. Go back one event. When A became the writer, B lost permission to read its old line.

The rule worth testing is **single writer or multiple readers**. At a completed boundary an M copy excludes every other valid copy. When there are only S copies in our model, they agree with RAM. The controller you built is a single-core device. This diagram introduces a separate protocol model. Adding snooping to the RTL would also require transient states for waiting on other caches.

**Try it** · At event 5, B stores 12. Which copy is valid? What does the backing RAM contain, assuming MSI is enabled?

<details class="cpu-check"><summary>Show the reasoning</summary>

B has the only valid copy, in M. A is invalid. RAM still holds 8 from the previous read intervention. Coherence permits stale RAM while one cache is the designated owner.

</details>

Exclusive permission covers the entire line. That creates a surprising cost when the two processors update different words.

## Audit stable MSI snapshots
id: msi
minutes: 24
difficulty: medium
summary: Audit stable MSI snapshots.
concepts: coherence, invariants

Each snapshot is [A_state, A_value, B_state, B_value, ram]. States are "M", "S" or "I". In our simplified protocol, any M must be the only valid copy. Every S must agree with RAM. Ignore invalid data. Return the first bad zero-based snapshot index, or −1. Check stable states only.

### Starter
```python
def solve(snapshots):
    pass
```

### Solution
```python
def solve(snapshots):
    for i,(a,x,b,y,r) in enumerate(snapshots):
        if a=="M" and b!="I" or b=="M" and a!="I":
            return i
        if a=="S" and x!=r or b=="S" and y!=r:
            return i
    return -1
```

### Tests
```python
solve([["I",7,"I",4,0],["M",8,"I",0,0],["S",8,"S",8,8]]) == -1
solve([["M",2,"M",2,2]]) == 0
solve([["I",1,"M",9,0],["S",0,"M",9,0]]) == 1
solve([["S",3,"I",2,4]]) == 0
solve([["I",0,"S",2,4]]) == 0
solve([]) == -1
```

### Hints
- Check exclusivity independently of data equality.

### Editorial
Two writers are illegal even when they happen to store equal values. Two readers cannot disagree in a completed state of this bus protocol.

## When independent counters compete for one line
id: sharing
minutes: 21
summary: Separate ownership traffic on a line from the ordering of accesses across lines.
concepts: false sharing, ordering, synchronization

A now counts samples while B counts display updates. Give A byte 0 and B byte 4. They never touch the same word. Every update still requires permission for **the same line**. If the processors take turns writing, each one must take ownership back from the other. This is **false sharing**.

#### Count handoffs, then change one address

Begin with no owner. A stores at 0, B stores at 4, A stores at 0 and B stores at 4. The first store acquires a free line. The next three transfer ownership between cores. A private cache can be large enough for every word here and still stall repeatedly.

Move B’s counter to 16. The counters now occupy different lines in our 16-byte model. Each core acquires once and keeps its own line. The extra space reduces ownership traffic. If the cores actually require the same counter, padding would change the algorithm. A possible alternative is to maintain private counts and reduce them less often.

#### A different question about visibility

Suppose A stores the sum at 0 and announces completion by setting a flag at 16. B first reads the flag and then reads the sum. A rule about one line’s owners cannot by itself establish the order in which operations on **different** lines become visible. That is a memory consistency question.

In a programming model with release and acquire synchronization, the producer publishes the flag with a release operation. The consumer reads it with an acquire operation. If that acquire observes the release, writes made before publication become visible to the properly synchronized consumer. The exact instructions depend on the language and processor. Our teaching core has no such multi-core instructions. Here we reason about the required contract.

#### Bring it back to the lab

A hardware reviewer should ask what each checker assumes. A RAM-only checker fails on dirty data. A single-core cache overlay fails when a different core owns a newer line. A coherence checker alone cannot prove that an entire producer-consumer program is synchronized.

**Try it** · With A, A, B, B repeated twice on one line, how many handoffs occur after the initial acquisition? Compare with strict alternation over eight stores.

<details class="cpu-check"><summary>Show the reasoning</summary>

The owners are A, A, B, B, A, A, B, B. There are three changes. Strict alternation changes owners seven times. Batching updates reduces handoffs even without changing the layout.

</details>

Your final verification challenge is to design a test that reveals an error without relying on the correct implementation to tell you where to look.

## Count ownership transfers
id: handoffs
minutes: 24
difficulty: hard
summary: Count ownership transfers.
concepts: sharing, coherence

Each entry is [core, byte_address] for a store. Initially no line has an owner. Ownership persists until a different core writes that line. Count transfers between distinct cores for line size `size` in bytes. Initial acquisitions are free.

### Starter
```python
def solve(writes, size):
    pass
```

### Solution
```python
def solve(writes, size):
    owners = {}
    changes = 0
    for core,a in writes:
        b = a//size
        if b in owners and owners[b]!=core:
            changes += 1
        owners[b] = core
    return changes
```

### Tests
```python
solve([[0,0],[1,4],[0,0],[1,4]],16) == 3
solve([[0,0],[1,16],[0,0],[1,16]],16) == 0
solve([[0,0],[1,16],[0,0],[1,16]],32) == 3
solve([[2,4],[2,8],[0,20],[1,8],[2,20]],16) == 2
solve([],64) == 0
```

### Hints
- Key ownership by physical block.

### Editorial
Track each line independently. Count transitions only after it already has an owner.

## Separate transfers from acquisitions
id: snoop_count
minutes: 9
difficulty: medium
summary: Separate transfers from acquisitions.
concepts: MSI, false sharing

From cold, A writes byte 4, B writes 16, A writes 12, B writes 8, B writes 20 and A writes 0. Under 16-byte line ownership with no evictions, how many handoffs between cores occur after excluding initial acquisitions? Enter a decimal integer.

### Answer
- 2

### Hints
- Keep separate owners for blocks starting at 0 and 16.

### Explanation
Block 0 changes from A to B at byte 8, then back to A at byte 0. B retains block 16 throughout.

## Milestone 9 · Write a test that catches a real defect
id: mutation_lab
minutes: 37
summary: Create a short trace that turns silent loss of dirty state into a wrong CPU read.
concepts: mutation testing, differential checking

A controller returns the correct sensor sum, passes a stream of reads and even survives a dirty eviction. A one-line change can still break it. Suppose a programmer tries to “clean up” the dirty flag by clearing it when a load hits. Most tests will never notice.

#### Reason backward from an observation

To observe lost data the CPU must read the affected word after its block has left the cache. To make the eviction destructive, RAM must still contain an older value. To trigger the faulty rule we need a load between the store and the eviction. These conditions suggest a four-request witness.

Choose a nonzero set and a nonzero tag. Store a nonzero value, read a neighbor in the same line, request an address that competes for that set and read the stored word again. In **My trace** use `R` followed by a byte address for reads and `Waddress=value` for writes. Set the cache to 64 B and one way. Write down the first bus event the broken controller would omit.

```widget
cache-machine scene=dirty lesson=mutation_lab
```

#### Make your witness executable

In `model.py` fill in TODO 9. Return a list of 4 to 12 pairs `(address, value)` where `None` marks a read. The checker starts from zeroed memory, runs your model twice and deliberately clears the dirty bit after reads in one run. It requires different **read results**. The test cannot pass merely by counting writes.

Run `python3 project.py 9`. Keep the output in your report along with an explanation of which earlier transfer differed. The mutation runs on a separate model instance. The RTL suite still runs with your own CPU and cache. Add the two-core timeline from the previous lesson as a boundary on what your test proves.

#### What the test cannot show

A passing witness shows sensitivity to one defect. The exact same trace can fail to expose an address bug that occurs only on the last word of RAM. Vary the word slot, set number, tag and pause length independently when expanding the suite.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · Why is a store of zero a poor choice for this particular mutation test, and when would zero become an excellent choice?

<details class="cpu-check"><summary>Show the reasoning</summary>

In zeroed RAM a lost zero often reads back as zero, hiding the defect. With nonzero initial data, storing zero is a useful test of code that mistakes a false-valued store for the absence of a write.

</details>

You’ve tested one processor in detail. To build a GPU, we now need to ask which costs change when a whole group of lanes requests data at once.

# 10 · Feed a GPU and defend the design
Map simultaneous requests onto lines and banks. Use your own measurements to choose a design.

## Turn a lane request into a transaction plan
id: transactions
minutes: 20
summary: Make a concrete transaction map for a partially active group of lanes.
concepts: coalescing, alignment, masks

A processor with eight arithmetic lanes can ask for eight different words at once. In this lab a **lane** is one position in that group. Every active lane performs the same kind of operation on its own data. Some lanes may be disabled for the last partial group of an array. We need to know both which blocks to read and where each returned word belongs.

#### Start from the scalar decoder

Reuse the split you built in Chapter 2. Divide each active byte address by 16 to get the block and use the remainder divided by four to get the slot. Group requests that need the same block. A queue entry also keeps a list of destination lanes. That last step matters when two lanes ask for the same word.

| Lane | Address | Block | Slot |
| --- | --- | --- | --- |
| 0 | 12 | 0 | 3 |
| 1 | 16 | 1 | 0 |
| 2 | 20 | 1 | 1 |
| 3 | 16 | 1 | 0 |
| 4 | disabled | — | — |
| 5 | 44 | 2 | 3 |

Fetch bases 0, 16 and 32. When block 1 returns, route its first word to lanes 1 and 3. One memory response can serve two consumers. In this example three transactions move 48 bytes. There are five active lane reads but only four distinct words. Counting unique useful bytes gives 16/48, while counting delivered lane bytes gives 20/48. Always say which numerator you used.

#### Try it on the controller you built

Choose **Load lesson setup** below. **My trace** now issues `R12 R16 R20 R16 R44`, one request per active lane in lane order. Predict the hit or miss for each request before pressing **Access** five times.

```widget
cache-machine scene=custom trace=R12,R16,R20,R16,R44 lesson=transactions
```

The serial model needs three fills and two hits. An ideal grouping unit could request three blocks before returning any results. The unique block count agrees here, but the serial model still performs five lookups and cannot overlap misses. With conflicts a serial order can refetch a block that the grouped design requests just once.

This chapter uses a small illustrative machine. A production GPU’s transaction sizes and grouping rules depend on the architecture. The reusable design skill is to make the mapping explicit.

**Try it** · If lane 5 is also disabled, how many transactions disappear? What happens if lane 3 alone is disabled?

<details class="cpu-check"><summary>Show the reasoning</summary>

Disabling lane 5 removes the only request for block 2, saving one transaction. Disabling only lane 3 saves no transaction because lane 1 needs the same word. Removing work from a lane does not always reduce traffic.

</details>

Next split these same requests across independent on-chip banks. The grouping that minimizes external traffic can still create a local bottleneck.

## Build a masked gather plan
id: gather
minutes: 24
difficulty: hard
summary: Build a masked gather plan.
concepts: coalescing, lanes

Input `addresses` gives one aligned byte address per lane. −1 disables a lane. Return a list of [block_base, lane_numbers] sorted by ascending 16-byte block base. Preserve lane order and repeated consumers. For [4,4,−1] return [[0,[0,1]]].

### Starter
```python
def solve(addresses):
    pass
```

### Solution
```python
def solve(addresses):
    groups = {}
    for i,a in enumerate(addresses):
        if a>=0:
            groups.setdefault(a//16*16,[]).append(i)
    return [[b,groups[b]] for b in sorted(groups)]
```

### Tests
```python
solve([12,16,20,16,-1,44]) == [[0,[0]],[16,[1,2,3]],[32,[5]]]
solve([64,0,64,4]) == [[0,[1,3]],[64,[0,2]]]
solve([-1,-1]) == []
solve([4,4,-1]) == [[0,[0,1]]]
solve([1020,1008]) == [[1008,[0,1]]]
```

### Hints
- Mask inactive lanes before grouping, then append the original index to the group.

### Editorial
A block request may have multiple consumers, including two consumers for the same slot. Deduplicate the transaction while retaining every active destination.

## From one load to a group of lanes
id: banks
minutes: 17
summary: Separate the number of lines touched from the number of bank service rounds.
concepts: banking, coalescing, GPU

Imagine eight arithmetic lanes issuing loads together. A **lane** performs one element’s operation. A memory unit can combine requests to the same line into one transaction. This grouping is called **coalescing**. Consider an illustrative machine with 16-byte transactions. Aligned word addresses 0, 4, …, 28 occupy two lines. Shift the start to byte 4 and addresses 4 through 32 occupy three. Counting distinct line bases tells us the minimum number of such transactions in this model.

#### A second bottleneck inside the chip

Now place the data in a scratchpad, an explicitly managed on-chip array. Our example splits it into eight independent **banks**, each able to supply one distinct word per cycle. Word number w selects bank w modulo 8. Identical word reads can broadcast to all requesting lanes in one cycle. Different words in the same bank must take turns.

| Lane word numbers | Distinct words per busiest bank | Service rounds |
| --- | --- | --- |
| 0, 1, 2, 3, 4, 5, 6, 7 | 1 | 1 |
| 0, 2, 4, 6, 8, 10, 12, 14 | 2 | 2 |
| 0, 8, 16, 24, 32, 40, 48, 56 | 8 | 8 |
| 3, 3, 3, 3, 3, 3, 3, 3 | 1 | 1 |

This table describes a teaching machine. Transaction sizes, bank selection and broadcast behavior are architecture-specific. A bank conflict delays simultaneous service. A cache conflict displaces a resident block and can increase future traffic. The same modulo arithmetic appears for different reasons.

Set the stride to eight words and count how many lanes request bank 0. Change it to nine. Now move the first word by one position and see whether the number of transactions changes. The bottom row identifies the bank servicing each request.

```widget
cache-lanes
```

#### Reuse the padding idea

A tile with eight words per row maps every element of column 0 to bank 0. Reserve a ninth word of padding. The next row now moves one bank ahead. Across eight rows the column visits all banks. For an 8 × 8 tile the extra eight words cost 12.5% more storage.

**Try it** · For eight lanes with word stride 3 starting at word 0, how many bank rounds are needed? How many of our 16-byte lines are touched?

<details class="cpu-check"><summary>Show the reasoning</summary>

The residues are 0, 3, 6, 1, 4, 7, 2, 5, so one bank round. The block numbers are 0, 0, 1, 2, 3, 3, 4, 5, so six lines. Excellent bank balance can coexist with substantial transfer traffic.

</details>

The mapping tells us how many transfers the work needs. Now compare the rate of those transfers with the arithmetic rate of the lanes.

## Model a lane group with broadcast
id: lanes
minutes: 18
difficulty: hard
summary: Model a lane group with broadcast.
concepts: coalescing, banking

For aligned byte addresses in `addresses`, return `[distinct_16_byte_lines, service_rounds]` under the two separate models from the lesson. A bank serves one distinct word per round. Repeated reads of the same word broadcast. There are `banks` independent banks. Return zero rounds for an empty group.

### Starter
```python
def solve(addresses, banks):
    pass
```

### Solution
```python
def solve(addresses, banks):
    lines = set()
    queues = [set() for _ in range(banks)]
    for a in addresses:
        lines.add(a//16)
        w = a//4
        queues[w%banks].add(w)
    return [len(lines),max(len(q) for q in queues)]
```

### Tests
```python
solve([0,4,8,12,16,20,24,28],8) == [2,1]
solve([4,8,12,16,20,24,28,32],8) == [3,1]
solve([0,32,64,96,128,160,192,224],8) == [8,8]
solve([12,12,12,12],8) == [1,1]
solve([0,12,24,36,48,60,72,84],8) == [6,1]
solve([],4) == [0,0]
solve([0,16,16,4,20,32],4) == [3,3]
```

### Hints
- Deduplicate full word numbers inside each bank. Deduplicating line numbers would merge different words.

### Editorial
The busiest bank bounds completion because all banks run in parallel. The number of line transactions uses a different partition of the same requests.

## Can the memory system keep the lanes busy?
id: roof
minutes: 21
summary: Bound useful arithmetic throughput from data movement and identify a worthwhile optimization.
concepts: operational intensity, roofline, bandwidth

A designer doubles the number of arithmetic lanes and expects a twofold speedup. We can check the proposal before drawing another circuit. Count how many useful operations one byte of traffic can support.

#### Keep the boundary fixed

Suppose a group computes eight independent sums, each from a pair of 32-bit inputs, and writes eight 32-bit answers. Ignoring any extra allocation traffic, that is 64 input bytes and 32 output bytes for eight additions. **Operational intensity** at this boundary is useful operations divided by transferred bytes, or 8/96 = 1/12 operations per byte.

A memory path sustaining 24 bytes per cycle can supply at most 24 × 1/12 = 2 additions per cycle. If arithmetic peaks at eight additions per cycle, the useful rate cannot exceed the smaller of the compute peak and the memory bound. This upper envelope is often drawn as a **roofline**.

#### Change the algorithm before adding lanes

Suppose you can perform four useful arithmetic operations per output while keeping intermediate values in registers. The same traffic now supports 32 operations, so intensity rises to 1/3. The memory bound becomes eight operations per cycle. That is the point at which doubling the memory bandwidth alone can no longer lift this bound.

Now include one extra 16-byte read for each of two cold output lines due to write allocation. Traffic grows from 96 to 128 bytes. At 32 operations the intensity falls to 1/4 and the memory bound falls to six operations per cycle. A single policy choice moved the bottleneck.

These are upper bounds. A dependency chain, an unbalanced bank or too few outstanding requests can lower the achieved rate. Count accesses at one named boundary, such as the RAM port. Mixing CPU load counts with external bandwidth can conceal cache reuse.

**Try it** · If measured throughput is three operations per cycle while the modeled bound is six, does this prove the port is saturated?

<details class="cpu-check"><summary>Show the reasoning</summary>

No. The model permits up to six. Measure actual bytes per cycle, time waiting for operands and occupancy of outstanding request entries before attributing the remaining gap to memory bandwidth.

</details>

You now have a way to price two scarce resources, cycles and bytes. Use them to choose the final hardware configuration for the station.

## Bound sustained arithmetic throughput
id: roof_cost
minutes: 9
difficulty: medium
summary: Bound sustained arithmetic throughput.
concepts: intensity, throughput

A tile executes 192 useful operations. It transfers 96 input bytes, 32 output bytes and 64 bytes of allocation traffic. The port supplies 12 bytes per cycle and compute peaks at 16 operations per cycle. What is the upper bound in operations per cycle? Enter a decimal integer.

### Answer
- 12

### Hints
- Use all three sources of traffic in the denominator.

### Explanation
192 operations over 192 bytes gives one operation per byte. The port permits 12 operations per cycle, less than the compute limit.

## Decide whether two ways pay for themselves
id: decision
minutes: 6
difficulty: hard
summary: Decide whether two ways pay for themselves.
concepts: critical path, miss rate

A direct design takes 1,000 baseline cycles plus 80 clean misses at five extra cycles each. A two-way design has the same baseline cycle count, only 40 such misses and a 10% longer clock period. If the original period is 1 ns, how many nanoseconds does the two-way design save? Enter a decimal integer.

### Answer
- 80

### Hints
- Multiply each entire cycle count by its own clock period.

### Explanation
Direct takes 1,400 ns. Two ways take 1,200 × 1.1 = 1,320 ns. The timing benefit is 80 ns.

## Rank alternatives by elapsed time
id: rank
minutes: 24
difficulty: medium
summary: Rank alternatives by elapsed time.
concepts: latency, design space

Each row is [cycles, period_ps, bytes]. Return all zero-based design indices ordered first by increasing elapsed picoseconds, then increasing traffic, then index. Return [] for no candidates.

### Starter
```python
def solve(rows):
    pass
```

### Solution
```python
def solve(rows):
    return sorted(range(len(rows)),key=lambda i:(rows[i][0]*rows[i][1],rows[i][2],i))
```

### Tests
```python
solve([[96,1000,256],[26,1120,32],[26,1100,32],[26,1400,32]]) == [2,1,3,0]
solve([[1,20,8],[2,10,4],[1,20,4]]) == [1,2,0]
solve([[4,40,1],[5,30,2]]) == [1,0]
solve([]) == []
solve([[100,2,2]]) == [0]
```

### Hints
- Compute the elapsed time as a product before comparing traffic.

### Editorial
A fast clock and short cycle count are different objectives. The elapsed time combines them, then the other keys give a deterministic ordering.

## Milestone 10 · Choose a design under a clock budget
id: sweep
minutes: 45
summary: Use the same model to compare four cache designs and defend a workload-specific recommendation.
concepts: benchmarking, CSV, design space

The station will run three workloads. One repeatedly alternates between two blocks. One streams through fresh lines. The last reuses three blocks in a small tile. You have the same 64-byte storage budget for every design. Is a single design best for all three?

#### Reproduce one row by hand

Choose **Load lesson setup** for **Alternating blocks**, 64 B, one way and no pauses. Finish and pin it. Now choose two ways and FIFO. The idealized hit time is one cycle in both runs, but the extra comparisons may lengthen the physical clock period. We’ll price that with explicit assumptions.

```widget
cache-machine scene=collision lesson=sweep
```

| Design | Assumed period in picoseconds | Associativity |
| --- | --- | --- |
| direct | 1,000 | 1 |
| two-LRU | 1,120 | 2 |
| two-FIFO | 1,100 | 2 |
| four-LRU | 1,400 | 4 |

For alternating blocks the direct cache takes 96 cycles. That is 96,000 ps or 96 ns. Either two-way policy takes 26 cycles. At the assumed periods they take 29.12 ns and 28.60 ns. We assume these periods for the experiment. Measuring a fabricated chip could give different values.

#### Run your sweep

In TODO 10 the argument `results` maps a design name to a tuple `(cycles, period_ps, bus_bytes)`. Choose the smallest elapsed time. Break ties by lower traffic, then by name in ascending alphabetical order. Python’s `min` can compare tuples from left to right. Return the winning name.

Run `python3 project.py 10`. The checker repeats the earlier milestones, including your controller and CPU. It then writes `measurements.csv` in the current directory. Save a copy before changing parameters. Compare the trace labels collision, scan and tile with **Alternating blocks**, **One word per line** and **Three-block tile** in the simulator. The sweep uses zero gap, equal capacity and data-port service cycles only. The two-way and four-way designs are Python experiments. Your tested hardware is the direct version.

Record the winning design on each workload. In a copy of the spreadsheet, vary the assumed period of the four-way cache and recompute elapsed time as cycles × period until it loses its advantage on tile. Keep the original measurements for comparison. Explain what additional measurement you would need before recommending an actual clock target.

[Project kit](/static/cache-lab.zip) · Continue in the same extracted folder to keep your earlier work.

**Try it** · Why does direct win the scan even though every design ties on misses? What period would make four-LRU tie two-FIFO on tile?

<details class="cpu-check"><summary>Show the reasoning</summary>

All four designs miss on all sixteen scan requests. The shortest period therefore wins. On tile, two-FIFO takes 80 × 1,100 = 88,000 ps. Four-LRU needs 35 cycles, so it ties at 88,000/35 ≈ 2,514.29 ps and loses above that. A physical target needs timing analysis of the implementation.

</details>

Finish with a short engineering review. Support each claim with one number, one trace or one invariant, and describe where your model stops.

## Design review · Defend your controller
id: review
minutes: 28
summary: Deliver a reproducible design argument with measurements, a counterexample and an extension.
concepts: engineering tradeoffs, verification, cache design

A teammate proposes doubling associativity because the collision trace is awful. Before accepting, ask what the target workload does. The sum loop has one compulsory miss. Keeping more competing lines cannot remove that miss. A two-block alternating loop can gain a great deal. You need enough evidence to distinguish those workloads.

#### Deliver a reproducible experiment

Assemble `model.py`, `cache.sv`, `my_cpu.sv`, your added test, `measurements.csv` and the completed `report.md`. Include the commands needed to reproduce your results. Start from a cold cache for every row. Measure gaps 0 and 1. Fill in predictions before running each experiment. Use the following gap-zero checks to diagnose counting errors.

| Program | CPU data operations | RAM reads | RAM writes | Held cycles |
| --- | --- | --- | --- | --- |
| sum | 4 | 4 | 0 | 5 |
| scheduled | 4 | 4 | 0 | 5 |
| conflict | 4 | 12 | 4 | 19 |
| stream | 16 | 16 | 0 | 20 |

**Correctness · 40 points.** Show all baseline runs passing. Explain why an invalid line cannot hit, why replay changes one word exactly once and why the victim remains recoverable until its fourth accepted write. Include the RAM-versus-cache explanation for the 8.

**Verification · 25 points.** Show a failing mutation and the first differing event. Explain why a final register comparison alone is weaker. Add one test with a nonzero tag, a nonzero index and a delayed last beat. Identify where you check stability.

**Performance · 20 points.** Reconcile the scheduled and original runtimes, including pipeline fill and branch cost. Predict how one pause per beat changes each row. Explain which bytes were useful in the matrix example.

**Extension · 15 points.** Sketch a two-way cache of unchanged data capacity. Give its address split, victim-selection state and writeback address. Compare alternating blocks 0 and 4 with blocks 0, 2 and 4. Supply a trace where the added hardware does not help. Use the two-way Python experiment to predict the hardware cost. For an optional extension, build the second way in RTL or add the explicit clean command. Keep the baseline available for comparison.

**Try it** · At equal capacity, how many metadata bits does the two-way design need in our 10-bit address space? Which change makes the old write address expression unsafe?

<details class="cpu-check"><summary>Show the reasoning</summary>

Two sets require one index bit. Four offset bits leave five tag bits. Four lines each need five tag bits, valid and dirty. Two replacement bits bring the total to 30. Use the selected victim way’s five-bit tag, the one-bit set, beat and low zeros. The previous four-bit tag would discard a significant address bit.

</details>

You can now explain where the sum lives at every step, force it back to RAM and prove that the CPU still observes the same program. The next design problem is to keep several arithmetic lanes busy when many of them ask for data at once.
