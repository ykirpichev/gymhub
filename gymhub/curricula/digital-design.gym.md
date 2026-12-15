---
id: digital-design
title: Digital Design for GPUs
publish: upload
langs: python
gpu: false
order: 1.9
prerequisites: chip-design
next: computer-architecture
---

Build one GPU arithmetic lane. Design an 8-bit floating-point multiplier, pipeline it in SystemVerilog and verify every input pair. Use Python for the graded models and Verilator for optional hardware simulation.

- [Computation Structures · Combinational logic](https://computationstructures.org/notes/combinational_logic/notes.html): Compare adder structures and delay.
- [NVIDIA · Floating-point computation](https://docs.nvidia.com/cuda/archive/13.2.1/cuda-programming-guide/05-appendices/mathematical-functions.html): Compare a fused operation with separate multiply and add instructions.
- [Oracle · IEEE arithmetic](https://docs.oracle.com/cd/E19957-01/806-3568/ncg_math.html): Compare the rounding rule with standard formats and their special values.
- [Computation Structures · Performance](https://computationstructures.org/notes/performance/notes.html): Work through latency, throughput and pipelining.
- [Ready and valid handshakes](https://fpgacpu.ca/fpga/handshake.html): Study transfers, stalls and the requirements on a source.
- [Verilator · Building a simulation](https://verilator.org/guide/latest/example_binary.html): Run the optional capstone locally.

# 1 · A number in eight wires
Find out why a multiplier can correctly return 1.5 when asked for 1.25 squared.

## Why is the product too small?
id: first_product
minutes: 7
summary: Predict a rounded result and explore the bits of a single arithmetic lane.
concepts: floating point, precision, GPU lanes, rounding

<img class="gd-lesson-art" src="/static/gpu-die.webp" alt="Illustration of an exposed GPU die with repeated arrays on its surface.">

The repeated shapes on a GPU die hint at a design strategy. Build one arithmetic lane, then replicate it. A rounding bug in a single lane can become a bug in every tile. Your first test case needs only two numbers.

A graphics kernel scales a pixel intensity by a gain. In one lane of the processor the intensity is 1.25 and the gain is 1.25. Your calculator says **1.5625**. The hardware returns **1.5**. Did someone drop a bit?

Try the **Tie ↓** example. The top two rows are input bytes A and B. The bottom row Y is the product. Toggle the leftmost bit of A and watch which output bit follows. Choose **Tie ↑** to see another exact halfway case. The orange marker shows the scaled product before rounding. Green marks the chosen integer. Compare the two possible results on either side of the midpoint.

```widget
mini-float
```

Near 1, our small format has just three fraction bits. It can store 1, 1.125, 1.25, 1.375, 1.5 and 1.625, among others. The exact product sits halfway between those last two candidates. Our tie rule picks the one whose last stored bit is zero. Here that is 1.5.

#### What are we building?

A GPU runs many pieces of arithmetic in parallel. A **lane** is one of the paths that can perform an operation on a pair of operands. We will build the multiply unit for one such path. A later architecture project will supply instructions, registers and many copies of the lane.

There are three design questions to settle. Which numbers fit? What happens to a result between representable values? Where does that result wait when the next block is busy?

**Prerequisites.** You should recognize a gate, a register and a rising edge. If changing an input and updating a register still feel like the same operation, try [the clock lab](#/gym/chip-design/clock_edges) first. You'll use Python lists, loops and a few bit operations introduced here.

## Decode a byte by hand
id: field_guide
minutes: 8
summary: Separate sign, biased exponent and fraction in a custom teaching format.
concepts: bit fields, binary fractions, exponent bias, significand

Our format is a course-specific design. It uses one sign bit S, four exponent bits E and three fraction bits F. This is a complete specification for the lab. Other eight-bit formats can assign different meanings to the same bits.

| Bits | Field | Example 00111010 |
|---|---|---|
| 7 | Sign S | 0 means positive |
| 6 through 3 | Stored exponent E | 0111 is 7 |
| 2 through 0 | Fraction F | 010 is 2 |

For E from 1 through 14, the value is **(−1)ˢ × (1 + F/8) × 2^(E−7)**. The exponent stores a bias of 7. Subtract it to obtain the actual power of two. The leading 1 of a normalized significand is implicit. The remaining three bits have weights 1/2, 1/4 and 1/8.

Read the example as `0 | 0111 | 010`. The significand is 1 + 2/8 = 1.25. The scale is 2⁰ = 1. The byte therefore represents +1.25. Its hexadecimal spelling is `0x3A`, or 58 in decimal. Each hex digit labels four bits. A through F stand for 10 through 15.

#### Define every exceptional case

- E equal to 0 or 15 decodes as zero for **all** signs and fractions. Always emit zero as `0x00`.
- The smallest positive normal is 1 × 2⁻⁶ = 1/64. Flush smaller exact magnitudes to zero before rounding.
- The largest is 1.875 × 2⁷ = 240. Clamp larger magnitudes to 240 and keep the sign.
- For other results use nearest rounding with ties to even. We have no subnormals, infinities or NaNs in this teaching circuit.

In Python, `x >> 3` shifts right by three positions and `& 15` keeps the bottom four bits. Thus `(x >> 3) & 15` extracts E. Use `x & 7` for F. In SystemVerilog the corresponding slices are `x[6:3]` and `x[2:0]`.

## Read a negative operand
id: read_byte
difficulty: easy
minutes: 3
summary: Recover a value from an eight-bit encoding.
concepts: binary fractions, sign bit
placeholder: Decimal value

Decode `1 | 1000 | 011`. Enter the signed decimal value.

### Answer
- -2.75

### Hints
- The stored exponent 1000 is eight. The three fraction bits encode three eighths.

### Explanation
The significand is 1 + 3/8 = 1.375. Subtracting the bias leaves an exponent of one. Doubling and negating gives −2.75.

## Implement the input decoder
id: decode_byte
difficulty: easy
minutes: 9
summary: Build an executable specification for all 256 possible input bytes.
concepts: Python, bit masking, input decoding

Write `solve(x)` for any unsigned byte from 0 to 255. Return the signed numerical value under the teaching format. For E in 1 through 14 use `(-1)**S * (1 + F/8) * 2**(E-7)`. All other exponent codes produce zero.

Examples include `solve(58) = 1.25` and `solve(186) = -1.25`. Python uses `**` for exponentiation and `^` for bitwise XOR.

### Starter
```python
def solve(x):
    sign = x >> 7
    exponent = (x >> 3) & 15
    fraction = x & 7
    pass
```

### Solution
```python
def solve(x):
    exponent = (x >> 3) & 15
    if exponent in (0, 15):
        return 0
    sign = -1 if x & 128 else 1
    return sign * (8 + (x & 7)) * 2 ** (exponent - 10)
```

### Tests
```python
solve(58) == 1.25
solve(186) == -1.25
solve(8) == 0.015625
solve(119) == 240
solve(247) == -240
solve(255) == 0
solve(7) == 0
solve(128) == 0
solve(195) == -2.75
```

### Hints
- Test exceptional exponents before applying the implicit leading one.
- Multiply the magnitude by −1 when the sign bit is set.

### Editorial
The normalized significand is (8 + F)/8. Moving the division by eight into the exponent gives E − 7 − 3 = E − 10. The same identity lets the hardware work with small integers. Decoding one fixed-width word takes constant time and space.

# 2 · Arithmetic built from gates
Construct the integer core that multiplies two four-bit significands.

## Turn one adder into a multiplier
id: partial_products
minutes: 9
summary: Turn each multiplier bit into a shifted row, then add the rows.
concepts: full adder, partial products, combinational logic, bit width

The counter in course 1 could add one. Now a column can contain two input bits and a carry from the preceding column. A **full adder** handles exactly these three bits. The low bit of their total is the sum. The high bit is the carry out.

```verilog
assign sum = a ^ b ^ cin;
assign cout = (a & b) | (cin & (a ^ b));
```

When both A and B are one, they generate a carry. When exactly one is one, the incoming carry passes through. Connect one column's carry out to the next column's carry in to get a ripple-carry adder. The top bit may have to wait for every preceding column.

#### Multiply 10 by 10 without a multiply operator

Each 1.25 input has F = 2. Restore the hidden bit and work with integer M = 8 + F = 10, binary 1010. Each multiplier bit either selects zero or a left-shifted copy of the other operand.

| Multiplier bit | Operation | Eight-bit row | Decimal |
|---|---|---|---|
| 0 is 0 | Skip | 00000000 | 0 |
| 1 is 1 | Shift 10 left once | 00010100 | 20 |
| 2 is 0 | Skip | 00000000 | 0 |
| 3 is 1 | Shift 10 left three | 01010000 | 80 |
| Sum | Add rows | 01100100 | 100 |

Each input integer is eight times its significand. Divide the product by 64 to recover 1.5625. A four-bit unsigned number can be as large as 15, so the product can reach 225. Keep **eight bits** even when a particular example fits in seven.

A synthesis tool may implement a multiply operator using a faster adder tree or a hardware multiplier. The row construction gives us a way to check the result independently.

## A carry on the longest path
id: adder_test
difficulty: easy
minutes: 3
summary: Identify a carry that crosses all four bit positions.
concepts: carry propagation, propagation delay

All four columns use the equations above. Which pair of unsigned four-bit operands makes the final carry out follow a change in the incoming carry at bit zero? The operands remain fixed.

### Choices
- [ ] 0000 and 0000
- [ ] 1111 and 1111
- [x] 1010 and 0101
- [ ] 1000 and 0001

### Hints
- Each column has to pass the carry through. Look at the XOR of the two operands.

### Explanation
1010 XOR 0101 is 1111. Every column propagates. With input carry zero the sum is 15. With input carry one the sum is 16, so the final carry toggles. Two ones in a column would force a carry regardless of its input.

## Can eight columns share the carry work?
id: carry_tree
difficulty: hard
minutes: 12
summary: Derive a parallel prefix network from the full adder's carry equation.
concepts: parallel prefix, adder, critical path, fanout

In a ripple adder the carry from column zero may travel across the entire word. Suppose we need a fast final adder for a multiplier. Instead of waiting for the actual incoming carry, characterize a group of columns by how it **would respond** to either possible incoming value.

For bit i define $g_i=a_i \land b_i$ and $p_i=a_i \oplus b_i$. The outgoing carry is $g_i \lor (p_i \land c_i)$. That expression describes a function of one bit. The pair (g, p) stores the function.

| Pair | Behavior | Example inputs |
|---|---|---|
| (0, 0) | Kill any incoming carry | 00 |
| (0, 1) | Propagate the incoming carry | 01 or 10 |
| (1, 0) | Generate a new carry | 11 |

#### Combine neighboring groups

Feed the carry from a lower group L into a higher group H. Substitute the expression for L into the carry equation for H and distribute AND over OR.

$$G = G_H \lor (P_H \land G_L), \qquad P = P_H \land P_L$$

The high group either generates its own carry or lets the lower group's carry through. Both groups must propagate for the original input carry to survive. Composing these functions is associative, so we can change the grouping. It is **not commutative**. A high kill after a low generate gives zero. Reverse them and the final generate gives one.

#### Double the span each round

With eight bits, combine each column with the group one position below it, then two positions below, then four. The table shows the range summarized at selected endpoints after each parallel round. A colon separates the highest and lowest bit indices.

| Distance used | Column 0 | Column 2 | Column 4 | Column 7 |
|---|---|---|---|---|
| Initial | 0 | 2 | 4 | 7 |
| 1 | 0 | 2:1 | 4:3 | 7:6 |
| 2 | 0 | 2:0 | 4:1 | 7:4 |
| 4 | 0 | 2:0 | 4:0 | 7:0 |

For 0111 + 0001, bit zero generates and bits one and two propagate. The high bit kills. Carries out of bits 0 through 3 are 1, 1, 1, 0. XOR each original propagate with the carry **into** its column to get 1000.

The network has three combine rounds for eight bits, plus the initial bit functions and final sum logic. It spends extra cells and wires to shorten the carry chain. Three rounds alone cannot predict the clock speed. A layout that routes long group signals poorly can lose the theoretical advantage.

## Build and audit a prefix adder
id: prefix_scan
difficulty: hard
minutes: 26
summary: Return the generate mask after every parallel round as well as the sum.
concepts: parallel prefix, carry, bit masks, Python

Write `solve(a, b, width, cin)` for unsigned width-bit operands and a one-bit carry in. Width ranges from 1 through 32 and need not be a power of two. Return `[low_sum, carry_out, masks]`.

Start with G = A AND B and P = A XOR B. Record the initial G mask. For distances 1, 2, 4 and so on while distance < width, combine each group ending at i with the group ending at i − distance using the previous lesson's equation. Leave columns below the distance unchanged. Record the new G mask after each **simultaneous** round. Bit zero of each mask represents column zero.

The masks summarize the operands alone. Inject cin only when recovering carries. For 7 + 1 with width 4 and cin 0 the masks are 1, 3, 7. Return `[8, 0, [1,3,7]]`. A ripple calculation that gets the sum right but skips intermediate states will fail this lab.

### Starter
```python
def solve(a, b, width, cin):
    # Track group functions and preserve the original bit propagates.
    pass
```

### Solution
```python
def solve(a, b, width, cin):
    mask = (1 << width) - 1
    g, p = a & b, a ^ b
    single = p
    masks = [g]
    d = 1
    while d < width:
        g, p = g | (p & (g << d)), p & ((p << d) | ((1 << d) - 1))
        masks.append(g)
        d *= 2
    carries = g | (p if cin else 0)
    return [(single ^ (carries << 1) ^ cin) & mask, carries >> (width - 1), masks]
```

### Tests
```python
solve(7, 1, 4, 0) == [8, 0, [1,3,7]]
solve(15, 0, 4, 1) == [0, 1, [0,0,0]]
solve(1, 1, 1, 1) == [1, 1, [1]]
solve(31, 1, 5, 0) == [0, 1, [1,3,15,31]]
solve(5, 3, 3, 1) == [1, 1, [1,3,7]]
solve(170, 85, 8, 1) == [0, 1, [0,0,0,0]]
solve(45, 23, 6, 0)
solve(4278190080, 16777215, 32, 1)
solve(90, 127, 7, 1)
```

### Hints
- Start with an array of pairs if that is easier. Read from an old array and write a new one, or visit columns in descending order.
- To operate on all columns with bitwise operators, shift the lower masks left. For the propagate expression, fill the vacated low positions of the shifted mask with ones.
- The carry out of column i is the carry into column i + 1. Recover the sum from the original XOR bits.

### Editorial
The mask version encodes all groups in one machine word per field. A shifted generate contributes only where the upper group propagates. A shifted propagate must preserve the unchanged low columns. Each combine doubles the summarized span. The final G and P describe every prefix, so applying cin gives all carries at once. The fixed-word implementation takes O(log width) rounds. A hardware network with this full pattern spends O(width × log width) combine cells.

## Generate partial products
id: make_rows
difficulty: medium
minutes: 10
summary: Model the four rows of a four-by-four unsigned multiplier.
concepts: shift and add, multiplier, Python

Implement `solve(a, b)` for two integers in 0 through 15. Return four integers, one partial product per bit of b in **least significant bit first** order. Include the zero rows. For `a=10, b=10` return `[0, 20, 0, 80]`.

Use `a << i` to shift left by i. Keep the full width of each shifted row. Verify for yourself that their sum equals the usual product.

### Starter
```python
def solve(a, b):
    rows = []
    for i in range(4):
        # Select a shifted copy of a or zero.
        pass
    return rows
```

### Solution
```python
def solve(a, b):
    return [a << i if (b >> i) & 1 else 0 for i in range(4)]
```

### Tests
```python
solve(10, 10) == [0, 20, 0, 80]
solve(15, 15) == [15, 30, 60, 120]
solve(0, 9) == [0, 0, 0, 0]
solve(7, 8) == [0, 0, 0, 56]
solve(12, 3) == [12, 24, 0, 0]
solve(9, 5) == [9, 0, 36, 0]
```

### Hints
- Shift b right by the index and keep its low bit.
- Shift a left by the same index only for a selected row.

### Editorial
The multiplier is a sum of powers of two. Distribute a across that sum. Each row requires a bit test and a shift. Hardware can create the four rows in parallel with AND gates and wiring. A Python loop visits them in order. For width w there are w rows.

## Split the arithmetic into three paths
id: raw_datapath
difficulty: medium
minutes: 7
summary: Calculate sign, biased exponent and raw product in parallel.
concepts: datapath, exponent bias, bit width, SystemVerilog

Suppose A = −1.5 and B = 1.5. Their encodings are `0xBC` and `0x3C`. Choose **Negative** and follow the three paths.

```widget
mini-float
```

| Path | Logic | This example |
|---|---|---|
| Sign | XOR the signs | 1 XOR 0 = 1 |
| Scale | Add stored exponents, remove one bias | 7 + 7 − 7 = 7 |
| Magnitude | Multiply restored four-bit integers | 12 × 12 = 144 |

The final exponent must still include one bias. Expanding the algebra gives `(Ea − 7) + (Eb − 7) + 7 = Ea + Eb − 7`. The intermediate biased exponent can be negative. Use a signed temporary wide enough for the whole range.

In SystemVerilog, braces concatenate fields. The expression `{1'b1, a[2:0]}` restores the hidden bit. The first pipeline stage registers the raw product with `product <= {1'b1,a[2:0]} * {1'b1,b[2:0]};` where product is eight bits wide.

**A trap.** 144/64 = 2.25 lies outside the normal significand range [1, 2). Halve it to 1.125 and double the scale. The stored exponent becomes 8. The answer is −2.25, stored as `0xC1`.

## Size the exponent register
id: exponent_width
difficulty: medium
minutes: 4
summary: Prevent a negative intermediate exponent from wrapping.
concepts: signed arithmetic, two's complement

Normal input exponent fields range from 1 to 14. Before normalization, store `Ea + Eb − 7` in a signed two's complement register. A signed w-bit register covers −2^(w−1) through 2^(w−1) − 1. What is the smallest safe width in bits?

### Answer
- 6

### Hints
- Compute both extremes. The positive limit of five signed bits is 15.

### Explanation
The intermediate range is −5 through 21. Six signed bits cover −32 through 31 and leave room for later adjustments. In the RTL we also extend both operands to six bits before adding.

# 3 · Normalize, round and pack
Use the discarded bits to distinguish exact values, true ties and rounding carries.

## Where should the binary point go?
id: normalize
difficulty: medium
minutes: 8
summary: Select a shift from the leading product bit and recover lost precision.
concepts: normalization, fixed point, significand, rounding

For nonzero operands each integer M is between 8 and 15. The raw product P is therefore between 64 and 225. Its leading one can be in just **two positions**. We want an integer significand K near the range 8 through 15.

| Raw product | Normalized significand | Ideal K | Exponent change |
|---|---|---|---|
| 64 through 127 | P / 64 | P / 8 | 0 |
| 128 through 225 | P / 128 | P / 16 | +1 |

The high bit P[7] tells the hardware which row to use. For P = 100, keep the top four significant bits and inspect the three discarded bits.

```text
  P = 0 1100 100
        └──┘ │└┘
          12 │ remaining bits = 00
             first discarded bit = 1
```

The first discarded bit is the **guard**. The OR of every lower discarded bit is the **sticky** bit. Guard zero means less than halfway. Guard one with sticky one means more than halfway. Guard one with sticky zero means exactly halfway. At a tie, add one only if the retained integer is odd.

For 100/8 the retained integer is 12 and the tail is exactly one half. Keep 12. For 108/8 the retained integer is 13 and the tail is one half. Increase it to 14. Both answers are even.

## Round without using floating point
id: round_even
difficulty: medium
minutes: 12
summary: Implement round-to-nearest-even using quotient and remainder.
concepts: rounding, ties to even, guard bit, Python

Implement `solve(product, shift)`. Return the nearest integer to `product / 2**shift`, breaking ties toward the even integer. The grader supplies a raw product from 64 through 225 and shift 3 below 128 or 4 otherwise. Use integer arithmetic so the same logic can be wired into the circuit.

For 100 and 3, return 12. For 108 and 3, return 14. Keep the value **16** if rounding produces it. The packing stage handles the carry.

### Starter
```python
def solve(product, shift):
    divisor = 1 << shift
    kept, remainder = divmod(product, divisor)
    pass
```

### Solution
```python
def solve(product, shift):
    divisor = 1 << shift
    kept, remainder = divmod(product, divisor)
    if 2 * remainder > divisor or (2 * remainder == divisor and kept & 1):
        kept += 1
    return kept
```

### Tests
```python
solve(100, 3) == 12
solve(108, 3) == 14
solve(126, 3) == 16
solve(128, 4) == 8
solve(168, 4) == 10
solve(185, 4) == 12
solve(183, 4) == 11
solve(225, 4) == 14
```

### Hints
- Compare twice the remainder with the divisor.
- When they are equal, inspect the least significant bit of kept.

### Editorial
Divide once to obtain the retained integer and remainder. A hardware implementation uses bit slices because the divisor is a power of two. The increment signal is `guard && (sticky || kept[0])`. Retain a fifth bit in the sum to distinguish 16 from zero. All fields have fixed width.

## The carry that changes the exponent
id: rounding_carry
difficulty: medium
minutes: 5
summary: Distinguish a carry from the initial normalization shift.
concepts: rounding overflow, saturation, underflow

Choose **Carry**. A is 1.125 and B is 1.75. Their restored integers are 9 and 14, giving P = 126. Since P is less than 128, the initial normalization leaves E at 7. Then 126/8 = 15.75 rounds to **16**.

```widget
mini-float
```

Simply taking the low three bits of 16 would produce a fraction of zero while leaving E at 7. That encodes 1.0. The correct result is 2.0. Replace 16 by 8 and increase E to 8. The desired byte is `0 | 1000 | 000`.

Try **Tiny**. Our specification flushes a normalized exponent below 1 before rounding. Now try **Overflow**. Clamp an exponent above 14 to E = 14 and F = 7. Preserve the sign for saturation. Return 0x00 for every zero.

## Write the rounding decision in RTL
id: round_rtl
difficulty: medium
minutes: 4
summary: Connect one guard bit, a sticky reduction and a parity bit.
concepts: SystemVerilog, guard bit, sticky bit

For a raw product with P[7] clear, keep P[6:3]. Supply the guard index, the lower slice for a reduction OR and the retained bit index used to break ties. Enter indices in decimal and the slice as high:low.

### Blanks
```verilog
assign kept = p[6:3];
assign guard_bit = p[ [[2]] ];
assign sticky = |p[ [[1:0]] ];
assign increment = guard_bit && (sticky || kept[ [[0]] ]);
```

### Hints
- The guard is the first discarded bit. Sticky includes every bit below it.

### Explanation
P[2] is the half-unit position and OR-reducing P[1:0] detects any remaining fraction. At a tie, kept[0] is one only for odd integers.

## Assemble the arithmetic core
id: multiply
difficulty: hard
minutes: 22
summary: Combine the three paths into a bit-exact multiplier.
concepts: floating point, bit packing, Python, arithmetic unit

Write `solve(a, b)` for two unsigned input bytes. Return the **encoded byte** for their product. Both inputs and the result are integers from 0 through 255. Use the following contract in priority order.

1. An exponent of 0 or 15 on either input gives 0.
2. XOR the signs. Start E at Ea + Eb − 7 and form P = (8 + Fa) × (8 + Fb).
3. If P ≥ 128, increase E by one and use divisor 16. Otherwise use divisor 8.
4. If E < 1, return 0. Round P/divisor to nearest with ties to even.
5. If the rounded integer is 16, replace it with 8 and increment E. If E exceeds 14, saturate to magnitude 119.
6. Pack the sign bit, four exponent bits and three fraction bits. For a normal result F is the final integer minus eight.

For 58 × 58 return 60 (1.5). For 188 × 60 return 193 (−2.25). For 57 × 62 return 64 (2.0).

### Starter
```python
def solve(a, b):
    ea, eb = (a >> 3) & 15, (b >> 3) & 15
    sign = (a ^ b) & 128
    # Form the raw product, normalize, round and pack.
    pass
```

### Solution
```python
def solve(a, b):
    ea, eb = (a >> 3) & 15, (b >> 3) & 15
    if ea in (0, 15) or eb in (0, 15):
        return 0
    sign = (a ^ b) & 128
    product = (8 + (a & 7)) * (8 + (b & 7))
    e = ea + eb - 7 + int(product >= 128)
    if e < 1:
        return 0
    d = 16 if product >= 128 else 8
    q, r = divmod(product, d)
    if r * 2 > d or (r * 2 == d and q % 2):
        q += 1
    if q == 16:
        q, e = 8, e + 1
    if e > 14:
        return sign | 119
    return sign | (e << 3) | (q - 8)
```

### Tests
```python
solve(58, 58) == 60
solve(188, 60) == 193
solve(57, 62) == 64
solve(57, 60) == 62
solve(60, 62) == 66
solve(119, 64) == 119
solve(247, 64) == 247
solve(8, 48) == 0
solve(8, 56) == 8
solve(120, 59) == 0
solve(255, 247) == 0
solve(184, 184) == 56
solve(7, 119) == 0
solve(63, 63) == 70
solve(15, 55) == 14
```

### Hints
- Use the low three bits for F. Never restore the hidden one for a zero operand.
- Reuse your rounding logic. Check the fifth bit before discarding it.
- Keep sign separate until after the flush decision. A negative input times zero must produce positive zero.

### Editorial
The hardware has one product path, one signed exponent path and one sign XOR. A single comparison on the product selects the shift and the exponent adjustment. Check for a rounding carry before packing the fields. Packing by OR works because the final fields occupy disjoint bit positions. All operations are constant time for eight-bit inputs. In the capstone we verify the arithmetic using an independent search over representable values.

## When rounding destroys the answer
id: cancellation
difficulty: hard
minutes: 14
summary: Compare fused multiply-add with two separately rounded operations and derive an exact integer reference.
concepts: fused multiply-add, cancellation, arithmetic error, fixed point

A dot product repeatedly adds products to a running sum. Now the small error in the first multiplier example matters. Compute **1.25 × 1.25 − 1.5** on two possible datapaths. Before reading the outputs, decide whether rounding once or twice can change the sign or even turn a nonzero value into zero.

```widget
fused-path
```

The exact product is 1.5625. Storing the product in our 8-bit format rounds it to 1.5. Subtract 1.5 and every bit cancels. If we keep the unrounded product through the adder, the residual is 0.0625, exactly representable as byte 24. A product error of 4% became a final relative error of 100% in the split path.

In a **fused multiply-add** the product and sum take effect before one final rounding. It does not restore input precision lost before the operation. And the fused and split pipelines can legitimately produce different values, so a verification model has to specify which one the architecture promises.

#### Three ways information can disappear

| Select in the diagram | What is discarded by an early pack? | Why the final answer changes |
|---|---|---|
| Cancellation | A half-step rounding residual | Subtracting nearly equal magnitudes exposes it. |
| Tiny product | A product below the minimum normal | Adding another small value can move the result into range. |
| Clipping | Magnitude above 240 | A later subtraction could have brought the result back into range. |

Our clamp and flush rules are course-specific. They apply at every **pack** point. A split operation has two such points. A fused operation has one. This distinction matters even when the final representable number is far from a rounding tie.

#### A common scale for exact accumulation

Let U(x) be the signed integer value of an operand in units of 1/512. For a normal byte it equals ±(8 + F) × 2^(E−1). The smallest exponent of a nonzero input is 1, so no fractional shift is needed. The product U(a)U(b) is in units of 1/262144. The addend is in coarser units. Scale it by 512 before adding.

$$T = U(a)U(b) + 512 U(c)$$

For the cancellation example, U(a) and U(b) are 640 and U(c) is −768. The result is 409600 − 393216 = 16384. Divide by 262144 to recover 0.0625. Exact integer arithmetic gives us a reference that makes no decisions about which internal floating-point bits to discard.

In a hardware design a wide integer adder has a cost. An alternative is to align exponents, retain extra product bits and compute the sticky information needed for the final rounding. Severe cancellation can expose low-order bits, so replacing the product with an already rounded byte is unsafe.

## How wide must a dot-product accumulator be?
id: accumulator_width
difficulty: hard
minutes: 8
summary: Size a signed exact accumulator from range and resolution.
concepts: accumulator, precision, overflow, dot product

Sum 32 products of arbitrary teaching-format bytes in a single signed two's complement integer register. Use the fixed scale 2⁻¹⁸ per integer count, start from zero and round only at the end. What is the **minimum register width including the sign bit** that guarantees no intermediate overflow?

Assume each operand magnitude is at most 240. Inputs can all have the same sign. Ignore the cost of encoding the final output.

### Answer
- 40

### Hints
- Bound the magnitude of the sum by 32 × 240². Convert this bound to integer counts.
- Check the positive maximum 2^(w−1) − 1. The sign bit consumes one position.

### Explanation
The worst case is attainable. All 32 products can contribute +57600 each. At the chosen scale this requires 483183820800 positive counts. It exceeds 2³⁸ − 1 but fits in 2³⁹ − 1, so 40 bits suffice. Any earlier prefix contains fewer terms and has a no-larger absolute bound. This width is specific to the prescribed scale.

## Build a bit-exact fused reference
id: fused_reference
difficulty: hard
minutes: 32
summary: Compute split and fused bytes using a nearest-value search and exact signed integers.
concepts: fused multiply-add, quantization, numerical methods, Python

Implement `solve(a, b, c)`. Return two bytes in order, **[fused, split]**. Use the teaching format from the [field guide](#/gym/digital-design/field_guide). Keep all intermediate calculations exact until a pack point.

- Fused computes pack(a × b + c).
- Split computes pack(decode(pack(a × b)) + c).

Here arithmetic acts on decoded values. Exponent 0 or 15 means zero regardless of the other bits. At each pack point flush magnitudes below 1/64 to byte zero. Otherwise choose the nearest normal magnitude from bytes 8 through 119 inclusive. On equal distance choose the even byte. Apply the sign bit after selecting a nonzero magnitude. Out-of-range magnitudes therefore saturate.

For `solve(58,58,188)` return `[24,0]`. For `solve(8,48,8)` the fused path rescues a tiny product and returns 12, while the split path returns 8. Do not assume which path has the larger absolute result.

### Starter
```python
def solve(a, b, c):
    def units(x):
        # Signed integer in units of 2**-9
        pass

    def pack(t):
        # t is a signed integer in units of 2**-18
        pass

    pass
```

### Solution
```python
def solve(a, b, c):
    def units(x):
        e = (x >> 3) & 15
        if e in (0, 15):
            return 0
        v = (8 + (x & 7)) << (e - 1)
        return -v if x & 128 else v

    def pack(t):
        if abs(t) < 4096:
            return 0
        best = min(range(8, 120), key=lambda i: (abs(512 * units(i) - abs(t)), i & 1))
        return best | (128 if t < 0 else 0)

    product = units(a) * units(b)
    addend = 512 * units(c)
    return [pack(product + addend), pack(512 * units(pack(product)) + addend)]
```

### Tests
```python
solve(58,58,188) == [24,0]
solve(57,60,190) == [152,0]
solve(8,48,8) == [12,8]
solve(119,64,247) == [119,0]
solve(247,64,119) == [247,0]
solve(188,60,65) == [0,0]
solve(57,62,192) == [144,0]
solve(58,58,0) == [60,60]
solve(255,186,193) == [193,193]
solve(58,58,58) == [67,67]
solve(119,119,0) == [119,119]
```

### Hints
- In product units the flush boundary is 4096. Apply it only when packing.
- Use a pair (distance, low bit) as the ordering key. This handles both tie directions.
- A packed byte is an encoding. Decode it and restore the common scale before adding c.

### Editorial
Enumerating all 112 positive normal encodings is a simple independent reference for this tiny format. Its cost is constant for eight bits and exponential in format width if generalized. The key invariant is dimensional. An encoded byte, an integer in units of 2⁻⁹ and an integer in units of 2⁻¹⁸ are three different objects even when Python represents all three as integers. Keeping the conversions explicit catches a surprisingly common reference-model bug.

# 4 · Pipeline the multiplier
Trade a longer wait for one answer against a higher rate of completed answers.

## Where should we put a register?
id: pipeline_cut
difficulty: medium
minutes: 8
summary: Calculate period, latency and throughput before and after a pipeline cut.
concepts: critical path, throughput, latency, pipelining

A stream of pixels needs one product per pixel. Suppose extracting fields and multiplying integers takes 360 ps. Normalizing, rounding and packing takes another 240 ps. Allow 60 ps per stage for clock-to-Q and setup combined. Assume no clock skew and no stalls.

| Design | Minimum period | Time for one result | Time for four results |
|---|---|---|---|
| One stage | 360 + 240 + 60 = 660 ps | 660 ps | 2640 ps |
| Two stages | max(360, 240) + 60 = 420 ps | 840 ps | 2100 ps |

One isolated pixel takes longer in the two-stage design. A long image finishes sooner because the first stage can multiply pixel B while the second stage rounds pixel A. **Latency** measures the delay to one result. **Throughput** measures results per unit time once the pipe is full.

For this lab we measure from the **input transfer edge** to the **output transfer edge**. Data sits in the raw register immediately after the first edge. It reaches the output register after the second edge. The receiver samples it at the third edge. Those three edges span two periods.

```widget
mul-pipeline
```

Press **Clock ↑** three times. The first accepted item is labeled #1. Each column records one edge. Follow the same number diagonally from Multiply to Pack to Delivered. Locate it after each step. When the first item leaves, two more are already in flight. The earlier timing table counts from the first input transfer to the last output transfer.

#### What travels together?

The raw register needs the eight-bit product, signed six-bit intermediate exponent, sign, zero flag and a **valid** bit. Valid tells us whether a slot contains work. Delaying the product while taking the sign from the next pixel would mix two independent transactions. Register every field on the same enable.

## Find the crossover
id: crossover
difficulty: medium
minutes: 5
summary: Calculate the smallest stream that benefits from a second stage.
concepts: pipeline fill, throughput
placeholder: Products

The one-stage design takes 660 ps per period and the two-stage design takes 420 ps. Both start empty and sustain one new input per cycle. How many products are needed before the two-stage design finishes **strictly sooner**? Count from the first input transfer to the last output transfer.

### Answer
- 2

### Hints
- For N products the one-stage design uses N periods and the two-stage design uses N + 1.

### Explanation
One product takes 660 versus 840 ps. Two products take 1320 versus 1260 ps. The extra fill time is recovered by the second product.

## Choose a cut from a delay report
id: best_cut
difficulty: medium
minutes: 13
summary: Find the register boundary that minimizes the slower stage.
concepts: timing, pipeline balance, Python

Write `solve(delays, overhead)`. Each positive integer in delays is a combinational block delay in ps. There are at least two blocks. Preserve their order and put one register boundary between adjacent blocks. Both stages pay the same nonnegative overhead in ps.

Return `[number_of_blocks_in_stage_1, minimum_period]`. On ties choose the earliest cut. For `[100, 260, 160, 80]` and overhead 60, cut after the second block. The period is max(360, 240) + 60 = 420 ps.

### Starter
```python
def solve(delays, overhead):
    total = sum(delays)
    left = 0
    pass
```

### Solution
```python
def solve(delays, overhead):
    total = sum(delays)
    left = 0
    best = None
    for cut in range(1, len(delays)):
        left += delays[cut - 1]
        option = (max(left, total - left) + overhead, cut)
        if best is None or option < best:
            best = option
    return [best[1], best[0]]
```

### Tests
```python
solve([100, 260, 160, 80], 60) == [2, 420]
solve([10, 10, 10], 2) == [1, 22]
solve([15, 100], 0) == [1, 100]
solve([80, 1, 1, 1], 12) == [1, 92]
solve([5, 5, 10, 25], 6) == [3, 31]
solve([40, 10, 40, 10], 10) == [2, 60]
```

### Hints
- Try every legal boundary. The second delay equals the total minus the first.
- Compare period first and cut index second.

### Editorial
Accumulate a running prefix sum. Each cut needs one subtraction and one maximum. Taking the smallest pair (period, cut) implements the tie rule. The scan is linear with constant extra space. Real cuts must also account for routing and check the shortest paths for hold.

# 5 · Control a stream under pressure
Keep data intact when the next unit cannot accept a result.

## The receiver stops reading
id: handshake
difficulty: medium
minutes: 9
summary: Read ready and valid on the same edge and predict exactly which registers can change.
concepts: handshake, backpressure, pipeline control

A lane can finish a product before the next unit is ready. A **ready/valid interface** carries a data word and two control bits. The source raises valid when it offers a word. The receiver raises ready when it can accept one. A transfer happens only at a rising edge where **both** are high. Once offered, a valid word stays valid and unchanged until accepted, unless reset cancels it.

In our simple design, one enable advances both stages. Outside reset, the pipeline can advance whenever its output slot is empty or the receiver is ready.

```verilog
assign in_ready = !reset && (!out_valid || out_ready);
```

**Make the receiver stall.** Press Clock twice, then set Output ready to 0. Press Clock twice more. Which product is trapped at the output? Set Output ready to 1 and press Clock again.

```widget
mul-pipeline
```

| Edge | Ready at output | After edge in raw | After edge in pack | Delivered on edge |
|---|---|---|---|---|
| 1 | 1 | #1 | empty | — |
| 2 | 1 | #2 | #1 | — |
| 3 | 0 | #2 | #1 | — |
| 4 | 0 | #2 | #1 | — |
| 5 | 1 | #3 | #2 | #1 |

During the stall the same word is visible twice, but it is never accepted. At edge 5 three things happen together. The receiver accepts #1, #2 takes its place and #3 enters the raw register.

**Try an empty slot.** Reset the lab and set Output ready to 0 before the first clock. Two products can still enter because the output was empty before each of those edges. Input valid can be lowered to insert a bubble. The lab locks an already offered valid input during a stall.

## Diagnose a dropped result
id: dropped_word
difficulty: medium
minutes: 4
summary: Find the update that overwrites an unconsumed product.
concepts: data loss, stall, valid bit

The raw register holds B and the packed output holds A. Both are valid. The receiver is blocked. A buggy design always copies raw into the output and clears raw when no new input arrives. What goes wrong at this edge?

### Choices
- [ ] A was delivered twice.
- [x] A disappears before the receiver accepts it.
- [ ] B is safely buffered behind A.
- [ ] Only the arithmetic precision changes.

### Hints
- Identify the owner of A before the edge. Was a transfer allowed?

### Explanation
The consumer has not taken A, yet B overwrites its only copy. Keeping the output valid bit high cannot repair the loss. The output data must remain stable too.

## Describe the control as a state machine
id: occupancy_fsm
difficulty: medium
minutes: 6
summary: Derive control transitions for four possible occupancy states.
concepts: finite state machine, bubbles, occupancy

Ignore the data for a moment. The control state is just two valid bits `[raw_valid, out_valid]`. Write 10 when only raw holds a word. A **bubble** is a slot with valid equal to zero. Data bits in a bubble have no meaning.

| Condition at the edge | Next state |
|---|---|
| Reset asserted | 00 |
| Output full and receiver blocked, reset low | Keep both bits |
| Otherwise | [input valid, old raw valid] |

Consider state 01. The raw slot is free but the output is occupied. If the receiver stalls, our global enable prevents even the free raw slot from accepting data. This makes the control simple and sometimes wastes a slot. Independently enabling each stage is a possible future optimization.

In SystemVerilog the state transition can be expressed by two nonblocking assignments under a common enable. The second line reads the previous raw valid bit, even though the first line also assigns it.

```verilog
raw_valid <= in_valid;
out_valid <= raw_valid;
```

The datapath needs the same treatment. If a stall freezes valid but the payload register keeps changing, a consumer can receive the wrong product under a perfectly plausible valid signal.

## Complete the enable logic
id: enable_rtl
difficulty: medium
minutes: 4
summary: Supply the Boolean operators for a globally stalled pipeline.
concepts: SystemVerilog, flow control

Supply two logical operators and the output validity signal `out_valid`. Block all input on reset. Otherwise advance if the output is empty or its receiver is ready.

### Blanks
```verilog
assign in_ready = [[!]]reset [[&&]] (![[out_valid]] || out_ready);
```

### Hints
- Either of the two output conditions is sufficient. Reset overrides both.

### Explanation
The expression is `!reset && (!out_valid || out_ready)`. Neglecting the empty-slot case would prevent the pipeline from filling while output ready is low.

## Simulate every transfer
id: simulate_pipe
difficulty: hard
minutes: 18
summary: Model a stalled two-stage unit with simultaneous input and output.
concepts: Python, simulation, pipeline, reset

Implement `solve(cycles)`. Start with two empty slots. Each row is `[reset, offered, ready]`. A nonnegative offered value identifies a transaction. −1 means no offer. Ready refers to the receiver at the output. A stalled producer repeats its offer.

For each edge return one row `[accepted, delivered, raw_after, out_after]`. Use −1 for a missing transaction or empty slot. **Zero is a valid ID.** Do not append extra drain cycles.

- Reset cancels both slots and all transfers.
- An occupied output with ready equal to zero freezes both slots. No transfer occurs.
- Otherwise deliver the previous output if present, move old raw to output and load the offer into raw.

For `[[0,4,1], [0,5,1], [0,6,0], [0,6,1]]`, the third result is `[-1,-1,5,4]` and the fourth is `[6,4,6,5]`.

### Starter
```python
def solve(cycles):
    raw = out = -1
    trace = []
    for reset, offered, ready in cycles:
        # Use pre-edge values to decide what transfers.
        pass
    return trace
```

### Solution
```python
def solve(cycles):
    raw = out = -1
    trace = []
    for reset, offered, ready in cycles:
        accepted = delivered = -1
        if reset:
            raw = out = -1
        elif out == -1 or ready:
            accepted, delivered = offered, out
            raw, out = offered, raw
        trace.append([accepted, delivered, raw, out])
    return trace
```

### Tests
```python
solve([[0,4,1], [0,5,1], [0,6,0], [0,6,1]]) == [[4,-1,4,-1], [5,-1,5,4], [-1,-1,5,4], [6,4,6,5]]
solve([]) == []
solve([[0,0,0],[0,-1,0],[0,1,0],[0,1,1]]) == [[0,-1,0,-1],[-1,-1,-1,0],[-1,-1,-1,0],[1,0,1,-1]]
solve([[0,7,1],[0,9,1],[1,10,0],[0,-1,1]]) == [[7,-1,7,-1],[9,-1,9,7],[-1,-1,-1,-1],[-1,-1,-1,-1]]
solve([[0,2,0],[0,3,0],[0,-1,0],[0,-1,1],[0,-1,1]]) == [[2,-1,2,-1],[3,-1,3,2],[-1,-1,3,2],[-1,2,-1,3],[-1,3,-1,-1]]
solve([[1,1,1],[0,0,1],[0,-1,1],[0,-1,1]]) == [[-1,-1,-1,-1],[0,-1,0,-1],[-1,-1,-1,0],[-1,0,-1,-1]]
```

### Hints
- Decide whether the edge can advance before writing any state.
- Python tuple assignment evaluates the entire right side first. Use it to mimic two nonblocking assignments.

### Editorial
Initialize transfers to −1 each cycle. Reset or stall prevents both transfers. On an advance, snapshot the old output for delivery before updating the two registers simultaneously. This costs one linear scan and two state variables in addition to the output trace. Testing `if out` would confuse a valid ID of zero with an empty slot.

## Let an empty stage work during a stall
id: elastic_control
difficulty: hard
minutes: 14
summary: Derive independent stage enables and follow backpressure from the receiver to the producer.
concepts: elastic pipeline, backpressure, ready valid, state transition

Our first multiplier stops both stages when a valid output cannot leave. Now consider state 01. The output is occupied, the raw slot is empty, and the receiver says no. Could we safely accept another pixel?

**Reproduce the state.** Clock once to capture #1. Lower Input valid and clock again to move #1 into Pack and leave Multiply empty. Lower Output ready, raise Input valid, and predict the next edge. Press Clock.

```widget
mul-pipeline mode=elastic
```

Pack still contains #1, but Multiply has accepted #2. The same experiment with the [original shared enable](#/gym/digital-design/handshake) leaves Multiply empty. This change increases the amount of work the pipeline can absorb during certain stalls. The receiver still limits how many results can leave.

#### Derive the rule backwards

Number stages from 0 at the source to D − 1 at the receiver. Each stores a payload and a valid bit V. Let R[i] mean that stage i can replace its contents on this edge. The boundary R[D] is the receiver's ready signal.

$$R_i = \neg V_i \lor R_{i+1}$$

A slot can accept data if it is empty or its current word can advance. Compute these enables from **old** occupancy, starting at the receiver. Then each enabled slot copies the previous stage's old valid bit and payload. An enabled slot receiving a bubble becomes empty. A disabled slot holds both fields.

| Old [raw, pack] | Receiver ready | Raw enabled | Pack enabled | Input accepted if offered |
|---|---|---|---|---|
| [empty, A] | 0 | Yes | No | Yes |
| [B, A] | 0 | No | No | No |
| [B, A] | 1 | Yes | Yes | Yes |
| [B, empty] | 0 | Yes | Yes | Yes |

#### A new critical path

A longer pipeline can reduce the forward data delay, yet the ready chain now runs backwards through every stage. In a naïve implementation each stage adds an OR gate and wiring to that chain. Suppose a stage contributes 35 ps and the fixed register and routing overhead is 80 ps. At depth 12 the control path costs 500 ps. A 400 ps target fails even if every arithmetic block is fast enough.

Registering ready changes when the source learns about a stall. A word might already be on its way. A **skid buffer** provides storage for that extra transfer. Before cutting the control path, account for every transfer the delay can permit.

## Find the shortest distinguishing trace
id: elastic_witness
difficulty: hard
minutes: 6
summary: Prove when a globally stalled multiplier and an elastic one first differ.
concepts: verification, minimal counterexample, throughput

Both two-slot designs start empty. Observe **input acceptance at each edge**. You may choose valid and receiver ready on every edge, provided a stalled offer is held until accepted. What is the fewest edges needed for the two designs to accept different numbers of words? The first edge counts as one. There is no reset.

Before submitting, construct a witness and explain why a shorter trace cannot work.

### Answer
- 3

### Hints
- Find an occupancy in which the two enable equations disagree.
- Output must be valid before the first edge on which they can disagree.

### Explanation
On edge 1 offer A. On edge 2 offer a bubble. A reaches the packed slot and raw empties. On edge 3 offer B with the receiver blocked. Only the elastic version accepts B. No earlier difference is possible because the output is empty before both of the first two edges, so both designs advance.

## Simulate an elastic pipeline of arbitrary depth
id: elastic_model
difficulty: hard
minutes: 28
summary: Compute simultaneous register updates for one to 64 stages.
concepts: Python, elasticity, flow control, simulation

Implement `solve(depth, cycles)`. Start with depth empty slots, in source-to-receiver order. Each cycle contains `[reset, offer, ready]`. The offer is a nonnegative transaction ID or −1 for a bubble. Stalled valid offers persist in the input trace. Each enabled stage copies its upstream value at the rising edge. There is **no bypass** through empty stages.

Return one row per edge, `[accepted_id, delivered_id, slots_after]`. Use −1 for every absence. A synchronous reset clears all slots and cancels transfers on that edge. Preserve a separate snapshot for every row.

For depth 2, use `[[0,4,1],[0,-1,1],[0,5,0],[0,6,1]]`. The third result is `[5,-1,[5,4]]` despite the blocked receiver. The last is `[6,4,[6,5]]`. A shared-enable design would reject the third offer. This trace targets the elastic contract only.

### Starter
```python
def solve(depth, cycles):
    slots = [-1] * depth
    trace = []
    # Compute enables backwards, then commit transfers simultaneously.
    pass
```

### Solution
```python
def solve(depth, cycles):
    slots = [-1] * depth
    trace = []
    for reset, offer, ready in cycles:
        accepted = delivered = -1
        if reset:
            slots = [-1] * depth
        else:
            if ready:
                delivered = slots[-1]
            advance = ready
            for i in range(depth - 1, -1, -1):
                advance = slots[i] == -1 or advance
                if advance:
                    slots[i] = slots[i-1] if i else offer
            if advance:
                accepted = offer
        trace.append([accepted, delivered, slots.copy()])
    return trace
```

### Tests
```python
solve(2, [[0,4,1],[0,-1,1],[0,5,0],[0,6,1]]) == [[4,-1,[4,-1]],[-1,-1,[-1,4]],[5,-1,[5,4]],[6,4,[6,5]]]
solve(1, [[0,0,0],[0,1,0],[0,1,1],[0,-1,1]]) == [[0,-1,[0]],[-1,-1,[0]],[1,0,[1]],[-1,1,[-1]]]
solve(3, [[0,1,0],[0,2,0],[0,3,0],[0,4,0],[1,4,0]]) == [[1,-1,[1,-1,-1]],[2,-1,[2,1,-1]],[3,-1,[3,2,1]],[-1,-1,[3,2,1]],[-1,-1,[-1,-1,-1]]]
solve(4, [[0,1,1],[0,2,1],[0,-1,1],[0,3,0],[0,4,0],[0,5,0],[0,5,1],[0,-1,1],[0,-1,1]])
solve(3, [[0,0,1],[0,-1,1],[0,-1,0],[0,1,0],[0,2,0],[0,-1,1],[0,-1,1],[0,-1,1]])
solve(64, [])
```

### Hints
- Save the old output before you modify any slots. Delivery depends on the receiver and the old output alone.
- Work from the last stage toward stage zero. When stage i reads stage i − 1 in that order, its upstream neighbor still holds the old value.
- A list appended to a trace by reference can silently rewrite history. Copy the state.

### Editorial
Carry one Boolean backwards, initially receiver ready. At each slot OR that Boolean with the old empty flag. If the result is true, take the old upstream value. A reverse scan preserves all upstream data until it is read. The final Boolean is input ready. The work is O(depth × cycles), matching the size of the requested trace. Working storage outside the result is O(depth).

# 6 · Verify a working lane
Test the arithmetic independently and catch a control bug that arithmetic tests alone would miss.

## How can we check all 65,536 pairs?
id: oracle
difficulty: medium
minutes: 7
summary: Construct an independent numerical reference from a grid of exact integers.
concepts: verification, exhaustive testing, scoreboard

A reference that copies the hardware's shifts and guard logic can copy its mistakes too. Instead enumerate the positive normal bytes from 8 to 119, decode each one, then look for the nearest representable magnitude. At equal distances choose the byte with an even low bit.

We can do every comparison exactly. Recall that an operand magnitude equals (8 + F) × 2^(E−10). Express it in units of 1/512 by multiplying by 512. It becomes the integer **(8 + F) × 2^(E−1)**. Multiplying two of those integers puts the product in units of 1/262144. Multiply each candidate's units by another 512 to compare on that same scale.

For 1.25 squared the integer product is 640 × 640 = 409600. The two neighbors 1.5 and 1.625 become 393216 and 425984. Both are 16384 away. The byte for 1.5 is even. For products smaller than 4096 in this scale, apply the flush rule first.

#### Check time as well as value

A **scoreboard** is a queue of expected results. On every accepted input, append a prediction. On every delivered output, compare it with the oldest prediction and remove that prediction. While blocked, check that the output stays valid and its bits stay the same. On reset discard pending work. After draining the pipeline, the queue must be empty.

Exhausting the input pairs covers the arithmetic function. Timing sequences are a different dimension. A fixed simulation cannot prove correct behavior under every possible schedule of stalls.

## Capstone · Build and test the RTL
id: rtl_project
difficulty: hard
minutes: 24
summary: Assemble two clocked stages, compare against a testbench and deliberately break two rules.
concepts: SystemVerilog, RTL, design verification, debugging

Your target is a unit that accepts a new pair every cycle when the receiver is ready. It must preserve order through stalls, clear pending work on reset and match the specified byte for every input pair.

**Design before reading the reference.** Sketch a raw register containing P, E, sign, zero and valid. Then sketch the packed output register with its own valid bit. Mark the shared enable. Write the two-stage update in SystemVerilog, starting with this interface.

```verilog
module mini_float (
    input  logic clk, reset, in_valid, out_ready,
    input  logic [7:0] a, b,
    output logic in_ready, out_valid,
    output logic [7:0] result
);
    // Compute in_ready. On reset clear both valid bits.
    // On an advance capture the next raw fields and pack the old fields.
endmodule
```

Use a side-effect-free function for packing. Keep the exponent signed until after range checks. Register every field in the same clocked block using nonblocking assignments. The 8-bit result has meaning only when out_valid is high.

#### Simulate your implementation

The [downloadable SystemVerilog lab](/static/mini_float.sv) contains a worked design followed by a testbench called `tb`. Save it as `mini_float.sv`. In a copy, replace only the first module with yours. Keep the time directive and the testbench. With Verilator 5 and a C++ toolchain, run both commands in that folder.

```sh
verilator --binary --top-module tb mini_float.sv
./obj_dir/Vtb
```

The testbench starts with a reset while blocked, then sends all 256 × 256 byte pairs with bubbles and backpressure. Look for `PASS - 65536 input pairs, stalls, bubbles and reset`. Only the first module is synthesizable hardware. The delays and nearest-value search belong to the testbench.

#### Prove your tests can fail

1. In the reference, replace the rounding increment condition with just `guard_bit`. Predict the bytes for 58 × 58. Rebuild and find the first failing pair. It may be earlier than your example.
2. Restore rounding. Remove the enable condition from the clocked update so both slots always advance. Rebuild. Find a blocked cycle where the output is overwritten.
3. Restore both rules and rerun. Keep a short record of each defect, its first symptom and the change that repaired it.

**Browser alternative.** Use the [bit explorer](#/gym/digital-design/first_product) to find a tie that the first bug changes. Use the [pipeline](#/gym/digital-design/handshake) to create a stall with two different items in flight. Predict the wrong and right outputs. The following graded exercise checks your ability to find the first failed transfer without a simulator.

## Find the first broken transfer
id: scoreboard
difficulty: hard
minutes: 16
summary: Check an observed output trace against a queue of accepted work.
concepts: verification, Python, scoreboard, FIFO

Implement `solve(log)`. Each row is `[reset, accepted_prediction, delivered_value]`. These are **completed transfers**, so a blocked signal never appears as a delivery. Values are bytes. The sentinel −1 means no transfer. A reset row contains no transfers and discards outstanding predictions.

Return the **zero-based index** of the first unexpected or incorrect delivery. An output must match the oldest prediction pending **before** that edge. Enqueue the current input after checking the output. If the log ends with undelivered predictions, return `len(log)`. Return −1 on success. Check order and values only. You need not enforce the exact latency or capacity.

For `[[0,60,-1],[0,64,-1],[0,-1,64]]` return 2. The first delivery should have been 60.

### Starter
```python
from collections import deque

def solve(log):
    pending = deque()
    for index, (reset, accepted, delivered) in enumerate(log):
        pass
    return -1
```

### Solution
```python
from collections import deque

def solve(log):
    pending = deque()
    for i, (reset, accepted, delivered) in enumerate(log):
        if reset:
            pending.clear()
            continue
        if delivered != -1 and (not pending or pending.popleft() != delivered):
            return i
        if accepted != -1:
            pending.append(accepted)
    return len(log) if pending else -1
```

### Tests
```python
solve([[0,60,-1],[0,64,-1],[0,-1,64]]) == 2
solve([[0,60,-1],[0,64,-1],[0,0,60],[0,-1,64],[0,-1,0]]) == -1
solve([[0,0,-1],[1,-1,-1],[0,-1,0]]) == 2
solve([[0,7,7]]) == 0
solve([[0,7,-1],[0,-1,-1]]) == 2
solve([[0,0,-1],[0,-1,0],[0,-1,0]]) == 2
solve([[0,1,-1],[1,-1,-1]]) == -1
solve([]) == -1
```

### Hints
- Use append on the right and popleft on the left.
- A new prediction cannot justify a delivery on the same edge when the queue was empty.

### Editorial
Process each row once. Clear on reset, compare any delivered byte with the queue head and only then append the current prediction. Report a nonempty queue at the end as a missing result. Time is linear in the log length. Storage is proportional to the maximum number of outstanding predictions. A duplicate and a lost transaction with identical bytes can look the same, so real verification may also track transaction IDs.

## Hardware challenge · Prove the pipeline keeps its promises
id: elastic_rtl
difficulty: hard
minutes: 35
summary: Implement independently enabled stages and test the design against a queue with time constraints.
concepts: SystemVerilog, hardware verification, invariants, backpressure

The first RTL capstone checked the arithmetic under a shared enable. Now isolate control by replacing each product with a transaction ID. If two products are numerically equal, a duplicate can pass an arithmetic comparison. Distinct IDs make a lost or repeated operation easier to see.

#### Write a specification that does not imitate the circuit

Suppose there are D one-word stages with no bypass. For the model in this course all stages move whenever permitted. There are three independent predictions.

1. **Conservation.** Since the last reset, accepted count minus delivered count equals the number of occupied slots. This must stay between 0 and D.
2. **Availability.** Outside reset, the input can accept a word if the number of occupied slots is below D or the receiver is ready. Expand the ready recurrence until the OR includes every empty bit to see why.
3. **Order and age.** Maintain a FIFO of accepted IDs and their earliest delivery edges. A word accepted at edge t cannot leave before t + D. The oldest remaining word must be visible once its earliest delivery edge arrives. If an older word blocks it, the two line up in adjacent slots. When the older word leaves, the younger one can occupy the output immediately after that edge.

Conservation alone is too weak. Duplicating A and dropping B can leave the total unchanged. A FIFO alone is also too weak. A pipeline that delivers the right words one cycle too early may pass an ordering test. Use both counts and timing.

#### Implement the hardware

Start with a module named `elastic_pipe`, using integer parameters DEPTH and WIDTH. Give it `clk`, `reset`, `in_valid`, `in_ready`, `out_valid`, `out_ready` and WIDTH-bit `in_data` and `out_data`. Use a combinational loop for the backward ready recurrence and a clocked loop for the data. Clear the valid vector on synchronous reset and deassert input ready during reset. Unused payload bits need no reset.

Open the [worked RTL and independent checker](/static/elastic_lab.sv). Save a copy as `elastic_lab.sv`. Keep the two testbench modules and replace only the first module with your design. Run the commands below with Verilator 5 and a C++ build toolchain.

```sh
verilator --binary --top-module elastic_tb elastic_lab.sv
./obj_dir/Velastic_tb
```

The checker drives 4,096 six-edge schedules at each of depths 1, 2 and 5. Each step has two stimulus bits, a request to offer data and receiver ready. Unaccepted offers persist. It also resets a full pipeline and drains pending work. The expected report begins `PASS - 4096 schedules`. These bounded simulations cover every six-step request pattern at those depths. They cannot establish correctness for arbitrarily long executions.

#### Break the implementation on purpose

Change stage zero's enable to the final stage's enable, leaving every other stage unchanged. Which depth cannot expose this defect? At depth one both names designate the same stage. At larger depths, an empty input slot ahead of a blocked occupied output can expose the mismatch. Predict whether the first symptom is an incorrect ready signal or a lost word, depending on whether you also changed the external input-ready assignment.

**Design review.** Restore the working design. Identify how to insert the raw product logic and the pack function from the multiplier at stage indices 0 and 1 of a two-slot design. For each stage name the control bit that must guard the sign, exponent, payload and valid flag. Explain how your design behaves when the output stalls exactly as a bubble reaches the raw stage.

## Design review · Scale to 32 lanes
id: lane_budget
difficulty: medium
minutes: 5
summary: Distinguish peak compute throughput from the bandwidth needed to sustain it.
concepts: GPU architecture, throughput, bandwidth

Replicate your multiplier 32 times at 1 GHz. Each lane can accept a pair of one-byte operands and eventually emits one byte. Assume no operand reuse, full occupancy, no stalls other than bandwidth, and one shared 48 GB/s interface for all reads and writes combined. Use decimal GB. Which statements hold in steady state? Select all that apply.

### Choices
- [x] The arithmetic peak is 32 billion products per second.
- [x] Feeding and draining all lanes at peak would require 96 GB/s.
- [ ] Two pipeline stages halve steady-state throughput even with no stalls.
- [x] The interface limits sustained throughput to at most 16 billion products per second.
- [ ] Replicating the lanes once more doubles the sustainable rate on the same interface.

### Hints
- Count two input bytes and one output byte per product.
- An occupied pipeline can complete a product on every edge.

### Explanation
32 lanes × 1 billion cycles/s gives 32 billion products/s. At three bytes each, that needs 96 GB/s. The shared interface can carry 48/3 = 16 billion products/s. The next architecture problem is how to keep operands in registers, issue useful instructions and avoid fetching the same data repeatedly. Continue to [Computer Architecture](#/gym/computer-architecture) or explore the [rest of the GPU program](#/gyms/gpu-design).
