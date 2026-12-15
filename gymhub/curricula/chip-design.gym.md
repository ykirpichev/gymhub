---
id: chip-design
title: Microelectronics and Chip Design
publish: upload
langs: python
gpu: false
order: 1.8
next: digital-design
---

Design a two-bit event counter from silicon switches to Verilog. Explore a CMOS inverter, trace clock cycles, test a design and choose a layout that meets timing and power limits. Start with algebra and Python. Advanced labs cover nonlinear discharge, fault diagnosis and clock scheduling with graphs. No hardware required.

- [University of Michigan · MOSFET review](https://eecs311.eecs.umich.edu/exam3/index_review.html): Check the device regions and ideal current equations.
- [AMD · Timing closure guide](https://docs.amd.com/api/khub/documents/kbXAr0OtZYeJrgPWBol0ig/content#page=65): Relate clock skew to setup and hold constraints.
- [Computation Structures · CMOS](https://computationstructures.org/notes/cmos/notes.html): Switches, complementary networks and propagation delay.
- [Computation Structures · Sequential Logic](https://computationstructures.org/notes/sequential_logic/notes.html): Registers and timing constraints.
- [UMBC · Power dissipation](https://courses.cs.umbc.edu/undergraduate/CMPE315/Spring22/cpatel2/lectures/chap4_lect12_power.pdf): Switching energy and activity.
- [HDLBits · Decade counter](https://hdlbits.01xz.net/wiki/Count10): Try a different rollover rule in a Verilog simulator.
- [OpenROAD Flow · User guide](https://openroad-flow-scripts.readthedocs.io/en/latest/user/UserGuide.html): Follow a design from synthesis to layout verification.

# 1 · Charge, voltage and digital signals
Find the physical quantities behind a bit and decide whether a receiver can read it reliably.

## How can a chip count events?
id: first_bit
minutes: 5
summary: Turn a sensor specification into a design with four states.
concepts: digital design, binary, state

<img class="gd-lesson-art" src="/static/wafer-probe.webp" alt="Illustration of a probe approaching one of the repeated dies on a silicon wafer.">

Before the wafer is cut apart, a probe can contact a die and apply test patterns. Suppose your job is to decide whether the tiny counter on that die works. Which behavior would you ask the test equipment to check?

A sensor on a conveyor produces a pulse each time a box passes. A controller reads the number of boxes in a batch. It has only two wires for the count. What should the controller see when a fourth box arrives?

**Our design will report zero, one, two or three or more.** When the count reaches three it stays there until a reset. This is a saturating counter. If we simply threw away the extra bit of a binary sum, the fourth box would make a busy conveyor look empty.

| Boxes since reset | High bit Q1 | Low bit Q0 | What the controller reads |
|---|---|---|---|
| 0 | 0 | 0 | Empty |
| 1 | 0 | 1 | One |
| 2 | 1 | 0 | Two |
| 3 or more | 1 | 1 | Full |

Each **bit** has two values. Two independent bits give four combinations. Read them as an unsigned binary number by computing `2 × Q1 + Q0`. We write the high bit first, so `10` means two.

#### Count your first batch

Leave Enable at 1 and press **Clock ↑** four times. The green box predicts the next count. The blue register remembers the current one. Turn Reset on. Which box changes before the next click?

```widget
logic-lab
```

Changing reset immediately changes the proposed value. Only a clock edge writes it into the register.

#### What we will build

Assume another circuit has already turned each detection into a clean signal called `en` for one clock cycle. At each rising clock edge, our chip reads two inputs. A high `reset` starts a new batch and clears both bits, even when `en` is high. Otherwise a high `en` counts one box. A low `en` leaves the count alone.

Two storage elements remember the bits. Logic between their outputs and inputs computes the next count. Every connection carries a voltage, and every change takes time.

**Try a prediction.** Starting at zero with reset low, suppose the chip reads `en = 1, 0, 1, 1, 1`. Write the count after each edge. Keep the result for the clock lab. First we'll look closely at one of those wires.

## Where does a bit live?
id: node_charge
minutes: 6
summary: Use capacitance and current to estimate how fast a node can change.
concepts: capacitance, electric charge, current, interconnect

Take the metal wire carrying Q0, including all the transistor inputs attached to it. Electrically connected points make a **node**. We measure its voltage relative to ground. A supply called VDD provides the energy to raise the node toward a high voltage.

Metal and neighboring conductors are separated by insulating material. They form a small capacitor. The gate of each receiving transistor adds more capacitance. A driver must move charge each time the node voltage changes.

| Quantity | Meaning | Unit here |
|---|---|---|
| Voltage V | Electrical potential difference | volt (V) |
| Current I | Charge transferred per second | microampere (µA) |
| Capacitance C | Charge needed per volt | femtofarad (fF) |
| Charge Q | Amount of electric charge | femtocoulomb (fC) |

For a fixed capacitance, **ΔQ = C × ΔV**. A 12 fF node rising from 0.2 V to 1 V needs `12 × 0.8 = 9.6 fC`. The symbol Δ means final value minus initial value.

If the average current is 80 µA, the time is `ΔQ / I = 9.6 / 80 = 0.12 ns`, or 120 picoseconds. Femto means 10⁻¹⁵ and micro means 10⁻⁶, so dividing fC by µA gives 10⁻⁹ seconds, a nanosecond.

**Design consequence.** Connect a second identical load and keep the same current. Twice the charge takes twice as long. Later we'll replace the constant-current estimate with a model in which current falls as the node charges.

## Add a long wire
id: wire_charge
difficulty: easy
minutes: 2
summary: Calculate the charge delivered to a wire and its attached gates.
concepts: capacitance, voltage
placeholder: Charge in fC

A wire contributes 8 fF. Each of three inputs on that wire adds 4 fF. How many **fC** must the driver supply to raise the entire node from 0.1 V to 0.9 V?

### Answer
- 16

### Hints
- Add the capacitances on the same node. Multiply by the voltage change.

### Explanation
The total is 8 + 3 × 4 = 20 fF. A swing of 0.8 V requires 16 fC. Using 0.9 V would count charge that was already there.

## When is a voltage a one?
id: logic_levels
minutes: 5
summary: Read a voltage specification and compute both noise margins.
concepts: noise margin, logic levels, digital abstraction

A gate driving a high level may produce only 0.9 V on a 1 V supply. A receiver can still recognize a one if its input specification accepts every voltage at or above 0.7 V.

| At this 1 V interface | Low | High |
|---|---|---|
| Driver guarantees | at most 0.1 V (VOL max) | at least 0.9 V (VOH min) |
| Receiver accepts | at most 0.3 V (VIL max) | at least 0.7 V (VIH min) |

The **high noise margin** is the worst guaranteed high output minus the minimum accepted high input, or 0.9 − 0.7 = 0.2 V. The **low noise margin** is the maximum accepted low input minus the worst low output, also 0.2 V here. These are budgets for disturbances in opposite directions.

A reading of 0.5 V lies between the input limits. The receiver might interpret it either way. A changing signal normally crosses this region, so we need to sample only after it settles. These example limits describe a whole gate. A single transistor's threshold voltage has a different meaning.

## Will the next gate agree?
id: noise_check
difficulty: easy
minutes: 3
summary: Distinguish a guaranteed logic level from an uncertain input.
concepts: noise margin, input thresholds

A driver guarantees at least 0.85 V for high and at most 0.12 V for low. The receiver accepts high from 0.70 V and low through 0.30 V. A disturbance can move a settled voltage up or down by as much as 0.16 V. Which levels are guaranteed to survive?

### Choices
- [ ] Both levels
- [x] Only low
- [ ] Only high
- [ ] Neither level

### Hints
- Push the worst high down and the worst low up.

### Explanation
A low can rise to 0.28 V and still qualify. A high can fall to 0.69 V, just below the guarantee. That high might still work on one device, but the specification cannot promise it.

# 2 · Silicon switches and CMOS
Follow a path through a transistor network, then measure the delay and energy of an output transition.

## How a gate controls silicon
id: inverter
minutes: 10
summary: Connect carriers, an insulated gate and a pair of complementary switches.
concepts: silicon, MOSFET, CMOS, inverter

Pure silicon has relatively few mobile charge carriers at room temperature. Adding small amounts of selected atoms, called **doping**, lets us make regions with extra mobile electrons (n-type) or mobile vacancies called holes (p-type). A hole behaves like a positive charge.

A metal-oxide-semiconductor field-effect transistor, or **MOSFET**, has two current terminals called source and drain. An insulated gate controls the electric field at the silicon surface. In a conventional enhancement-mode nMOS device, raising the gate sufficiently above the source attracts electrons into a conducting channel between source and drain. A pMOS device uses holes and turns on when its gate is sufficiently below its source.

#### Look beneath the gate

This cross-section shows a simplified planar nMOS. The two n+ regions have a high concentration of mobile electrons. A thin insulator separates the gate conductor from the silicon. The source and the body are both at ground. Assume 1 V on the gate is enough to form a channel.

Raise the gate to 1 V, then set the drain to 0 V. **Can a transistor be on while carrying no net current?**

```widget
mos-section
```

Yes. The gate controls whether a path exists. A voltage difference along that path drives net current. That distinction explains why a settled CMOS gate can have a conducting transistor and still use very little steady power.

#### Make an inverter

Connect a pMOS between VDD and the output. Connect an nMOS between the output and ground. Drive both gates from one input. This is complementary MOS, or **CMOS**. For inputs at the supply rails we can treat each transistor as a switch.

| Input | Upper pMOS | Lower nMOS | Settled output |
|---|---|---|---|
| Low | Closed | Open | High |
| High | Open | Closed | Low |

**Change the input below.** Each experiment starts with the output settled at its previous level. Trace the closed switch from the output to a supply rail. Which transistor removes charge when the input goes high?

```widget
cmos-inverter
```

The nMOS discharges the output to ground. The pMOS charges it from VDD on the opposite transition. The insulating gate draws very little steady current, but changing its voltage still takes charge. Real devices also leak, and both may conduct briefly while the input changes.

## Why does the output curve bend?
id: rc_delay
minutes: 6
summary: Estimate half-swing delay from effective resistance and load capacitance.
concepts: resistance, RC delay, propagation delay

A conducting transistor offers some resistance to current. Replace it with a resistor R for a first estimate. During a rising output, the voltage across that resistor is VDD minus the current output voltage. Ohm's law gives `I = (VDD − Vout) / R`. The closer the output gets to VDD, the smaller the charging current becomes.

The **time constant** is τ = RC. With R in kilohms and C in femtofarads, τ is in picoseconds. After one time constant a rising output has covered about 63% of the swing. A falling output has about 37% left.

For an instantaneous input step and an initially discharged node, `Vout / VDD = 1 − exp(−t / RC)`. Set this fraction to 0.5 and solve for t. The half-swing delay is **ln(2) × RC ≈ 0.693 × RC**. A falling output follows `exp(−t / RC)` and has the same half-swing time for the same R.

**Try 4 kΩ and 20 fF.** Expect τ = 80 ps and a halfway crossing near 55 ps. Double only C. Then halve R. What returns to its original value?

```widget
cmos-inverter input=0 r=4 c=20
```

The delay returns to its original value. The charge for a full rise has still doubled. In a physical design a stronger driver can reduce effective resistance, but its larger input may slow the gate before it. This model ignores input slew and nonlinear transistor resistance.

## Set a load limit
id: max_load
difficulty: medium
minutes: 3
summary: Invert the delay estimate to budget wire and gate capacitance.
concepts: RC delay, fanout
placeholder: Whole inputs

A 5 kΩ driver feeds a 6 fF wire. Each attached input adds 3 fF. Use `0.693 × R × C` for delay in ps. How many whole inputs can you attach while keeping the delay at or below 70 ps?

### Answer
- 4

### Hints
- Find the total capacitance allowed. Subtract the wire capacitance before dividing by 3.

### Explanation
The budget is 70 / (0.693 × 5) ≈ 20.2 fF. Four inputs give 18 fF and 62.37 ps. Five give 21 fF and 72.765 ps.

## Follow a transistor through two operating regions
id: drain_current
difficulty: hard
minutes: 13
summary: Derive the discharge current from overdrive and locate the change of operating region.
concepts: MOSFET, square law, saturation, triode region, overdrive

In the RC model a driver had one resistance. In the switch model it was simply on. Neither predicts the shape of the current as a charged node falls. To see what each model misses, connect the nMOS source and body to ground, drive its gate high and watch the drain voltage fall from 1 V. The pMOS is off.

#### Voltage controls the conducting channel

Use an ideal long-channel nMOS with threshold $V_T$ and gain factor $k$ in µA/V². Define overdrive $u=V_{GS}-V_T$ and drain voltage $v=V_{DS}$. Assume $v$ is nonnegative. In this exercise we ignore leakage, body effect, velocity saturation and channel-length modulation.

| Region | Condition | Drain current in µA |
|---|---|---|
| Cutoff | $u \le 0$ | 0 |
| Triode | $0 \le v < u$ and $u>0$ | $k(uv-v^2/2)$ |
| Saturation | $v \ge u$ and $u>0$ | $ku^2/2$ |

Along the channel the potential rises from the source toward the drain. At a point with potential x, the gate has only $u-x$ of overdrive left. Integrating that linear factor from 0 to v gives $uv-v^2/2$. At v = u, the inversion charge at the drain end approaches zero. In this ideal model the effective upper limit stops at u. Substitute v = u into both expressions and check that the currents agree.

**Saturation here describes current.** The counter saturates because its update rule stops incrementing. The transistor current saturates for a different physical reason.

#### Work one falling edge

With a 1 V gate, a 0.4 V threshold and k = 500 µA/V², the overdrive is 0.6 V. The discharge starts in saturation at 90 µA. At a drain voltage of 0.3 V the current is 500 × (0.18 − 0.045) = 67.5 µA. At 0.1 V it is just 27.5 µA.

On a 12 fF node the first 0.4 V of swing takes 12 × 0.4 / 90 ns, or **53.33 ps**. The last 0.4 V from 0.5 V to 0.1 V takes about **82.46 ps**. Equal voltage steps can take very different amounts of time.

**Design implication.** Near v = 0 the quadratic term becomes small, so the channel looks approximately resistive with conductance ku. Near the start of this discharge it behaves more like a current source. This long-channel approximation helps explain the shape. Timing a real process requires characterized device or cell models.

## Integrate a nonlinear falling edge
id: discharge_time
difficulty: hard
minutes: 22
summary: Predict discharge time without assuming constant current or resistance.
concepts: numerical integration, device physics, Python, propagation delay

Write `solve(gate, threshold, k, cap, start, stop, steps)`. Use the previous ideal transistor model. Return the falling time in **ps** using exactly the specified number of equal voltage intervals. Evaluate the current at each interval's **midpoint**. Return −1 if the gate cannot turn on.

All voltages are in V. The source and body are at zero. Assume start > stop > 0, positive k in µA/V², positive capacitance in fF and a positive integer number of steps. The gate stays fixed throughout. Compute the time for each small charge removal using its own current. Do not round intermediate results.

For a 12 fF load falling from 1.0 to 0.5 V with gate 1.0 V, threshold 0.4 V and k = 500, one midpoint gives about 66.667 ps. Five midpoints give about 66.760 ps. Explain why the one-step estimate is optimistic before increasing the resolution.

### Starter
```python
def solve(gate, threshold, k, cap, start, stop, steps):
    # Sum the duration of each voltage slice.
    pass
```

### Solution
```python
def solve(gate, threshold, k, cap, start, stop, steps):
    u = gate - threshold
    if u <= 0:
        return -1
    dv = (start - stop) / steps
    total = 0
    for j in range(steps):
        v = start - (j + 0.5) * dv
        z = min(v, u)
        current = k * z * (u - z / 2)
        total += 1000 * cap * dv / current
    return total
```

### Tests
```python
solve(1.0, 0.4, 500, 12, 1, 0.5, 1) == 66.666666666667
solve(1.0, 0.4, 500, 12, 1, 0.5, 5) == 66.759906759907
solve(1.0, 0.4, 500, 12, 0.5, 0.1, 1000) == 82.456895523329
solve(1.2, 0.2, 200, 8, 0.8, 0.4, 2) == 38.915750915751
solve(0.8, 0.4, 1000, 20, 1, 0.8, 1) == 50
solve(0.4, 0.4, 500, 12, 1, 0.5, 5) == -1
solve(0.1, 0.4, 500, 12, 1, 0.5, 5) == -1
solve(1.0, 0.4, 500, 12, 1, 0.5, 1000) == 66.7922219818565
```

### Hints
- A midpoint lies half an interval below its upper voltage. Update the region decision for every midpoint.
- Dividing fC by µA gives ns. Convert to ps. Average reciprocal current if you want to average anything.

### Editorial
Use the smaller of drain voltage and overdrive in the triode equation. It automatically reaches the saturation current above the boundary. Each step removes the same charge, so intervals with lower current take longer. The one-step midpoint at 0.75 V misses the slow tail below 0.6 V. Integrating the reciprocal current takes linear time in the number of slices and constant space.

## Size the driver without slowing its neighbor
id: driver_size
difficulty: hard
minutes: 10
summary: Find and quantize a continuous optimum for a two-stage delay model.
concepts: gate sizing, fanout, optimization, capacitance

A stronger final inverter makes its own transition faster, but the previous gate must now drive a larger input. Let w be a dimensionless width multiplier.

| Stage | Resistance (kΩ) | Load (fF) |
|---|---|---|
| Previous gate | 10 | 4 + 2w |
| Final inverter | 12/w | 24 + 2w |

Approximate the total delay as 0.693 times the sum of the two RC products. The library offers widths 1, 2, 3, 4, 6 and 8. Your team requires a delay under 151 ps. Among legal sizes choose the one with the **smallest total delay**.

Before entering the width, derive the continuous minimum. Decide whether doubling the external 24 fF load would double the optimum width.

### Answer
- 4

### Hints
- Collect the terms proportional to w, proportional to 1/w, and independent of w.
- The variable terms aw and b/w have their smallest sum when equal. Check the library neighbors of the continuous optimum.

### Explanation
The RC sum is 64 + 20w + 288/w. Its derivative vanishes at w = √(288/20) ≈ 3.795 and the second derivative is positive. Widths 3 and 4 produce 152.46 and 149.688 ps respectively. The delay grows beyond the minimum. Width 8 takes 180.18 ps. Doubling the external load scales the continuous optimum by √2. If minimizing energy under a deadline, the smallest passing width could be preferable to the fastest.

## Where does switching energy go?
id: switching
minutes: 5
summary: Separate stored energy from the energy supplied on a full swing.
concepts: dynamic power, switching activity, energy

A full rise to VDD moves charge C × VDD through the supply. The supply delivers **C × VDD²** of energy. In the resistor model half ends up stored in the capacitor and half heats the charging path. When the node falls, the stored half heats the discharge path.

A complete low–high–low excursion therefore costs the supply C × VDD². Count **rising transitions** when using this expression. For 20 fF at 1 V, one rise draws 20 femtojoules (fJ). At 0.8 V it draws 12.8 fJ.

If a node averages α rises per clock cycle and the clock frequency is f, the average switching power is `α × C × VDD² × f`. With energy in fJ and frequency in MHz, the product gives nanowatts (nW). At 100 MHz with one rise per four cycles, the 1 V example uses 500 nW.

A stopped counter can still draw power. Its clock distribution may keep switching, and real transistors leak. We will model just the specified nodes. Lowering voltage can also slow the circuit, so timing must be checked again.

## Measure energy from a trace
id: trace_energy
difficulty: easy
minutes: 8
summary: Count charging events without counting the initial state as a transition.
concepts: dynamic power, transitions, Python

Implement `solve(bits, cap_ff, volts)`. The first sample is the initial settled state. Each adjacent pair records at most one transition. Return the supply energy in **fJ** for all full rises. The list contains at least one binary sample.

For `[1, 0, 1, 1, 0]`, just one rise occurs. With 10 fF at 0.8 V the answer is 6.4 fJ.

### Starter
```python
def solve(bits, cap_ff, volts):
    # Count 0 -> 1 pairs, then scale by the energy per rise.
    pass
```

### Solution
```python
def solve(bits, cap_ff, volts):
    rises = sum(bits[i - 1] == 0 and bits[i] == 1 for i in range(1, len(bits)))
    return rises * cap_ff * volts ** 2
```

### Tests
```python
solve([1, 0, 1, 1, 0], 10, 0.8) == 6.4
solve([1], 15, 1.2) == 0
solve([1, 1, 0, 0], 20, 1) == 0
solve([0, 1, 0, 1], 20, 1) == 40
solve([0, 0, 1, 1, 0, 1, 0, 1], 8, 0.5) == 6
solve([0, 1], 5, 1.2) == 7.2
```

### Hints
- Start with index 1 so there is always a previous sample.
- A repeated high draws no additional charging energy in this model.

### Editorial
Compare each sample with its predecessor. Add one only when the previous bit was zero and the current bit is one. Multiply the count by the capacitance and the square of the voltage. A single scan takes linear time and constant extra space. Any transitions between samples that the trace missed would make this an underestimate.

# 3 · From gates to arithmetic
Build the logic that chooses whether to increment or hold a two-bit value.

## Build a NAND gate from four switches
id: nand
minutes: 6
summary: Translate series and parallel paths into Boolean logic.
concepts: NAND, CMOS, pull-up, pull-down

To produce a low output only when **both** A and B are high, put two nMOS transistors in series between the output and ground. Each input controls one switch. A break anywhere interrupts the path. For the pull-up, place two pMOS transistors in parallel between VDD and the output. Either low input now provides a path to VDD.

```widget
logic-lab mode=nand
```

| A | B | Conducting path | Y |
|---|---|---|---|
| 0 | 0 | Both upper branches | 1 |
| 0 | 1 | Upper A | 1 |
| 1 | 0 | Upper B | 1 |
| 1 | 1 | Lower series pair | 0 |

This is NAND, the inverse of AND. Connect both inputs to the same signal and you get an inverter. Invert a NAND output and you get AND. Our counter needs AND to detect when both stored bits are high.

**Design check.** At every stable binary input a static complementary gate should have one rail driving its output. Paths to both rails create contention. With no path, the output floats and any stored charge can leak away.

## Change NAND into NOR
id: nor_network
difficulty: easy
minutes: 3
summary: Choose complementary networks for an output high only at 00.
concepts: NOR, series, parallel

A NOR gate must drive low if **either** input is high. Each input controls one nMOS and one pMOS. Which connections implement this gate?

### Choices
- [ ] Series nMOS and parallel pMOS
- [ ] Parallel nMOS and parallel pMOS
- [x] Parallel nMOS and series pMOS
- [ ] Series nMOS and series pMOS

### Hints
- At 01 the output needs a complete path to ground and no path to VDD.

### Explanation
Parallel nMOS branches allow either high input to pull down. Series pMOS devices complete the pull-up only for 00. Two parallel networks would connect both rails at 01.

## A NAND gate that remembers yesterday
id: open_fault
difficulty: medium
minutes: 9
summary: Design a two-pattern experiment that exposes a broken pull-up path.
concepts: CMOS faults, stuck-open, observability, state

A healthy static NAND settles to a value determined by its present inputs. Imagine a broken contact that leaves p(A) permanently open. Which truth-table entry should fail?

At 01 the only intended route to VDD goes through p(A). That path is gone. One lower transistor is also open, so the output is **floating**. Its load capacitor may retain the old voltage briefly. For a short test interval we will model it as holding its last bit. Over longer intervals leakage, coupling and the measurement instrument itself can alter that voltage.

Try two sequences in the [switch diagram](#/gym/chip-design/nand). Trace the healthy paths, then imagine removing p(A).

| Sequence | How the first vector initializes Y | Healthy second Y | Faulty second Y |
|---|---|---|---|
| 00 → 01 | p(B) can charge the node | 1 | 1 |
| 11 → 01 | Both nMOS devices discharge it | 1 | 0 |

The first sequence hides the fault. The second initializes the node to the opposite of the expected new value and forces the defective path to do the work.

#### Detection and diagnosis

Seeing a wrong output can establish that something failed. Identifying the particular device can be impossible. The two nMOS devices are in series. Opening either breaks the only path to ground. Under our two-state retention model, no experiment that observes Y alone distinguishes those two faults. This is a limit on what can be inferred from the measurement.

## Diagnose a broken transistor
id: diagnose_nand
difficulty: hard
minutes: 23
summary: Return every fault consistent with a sequence of partially observed outputs.
concepts: fault simulation, state reconstruction, CMOS, Python

Write `solve(initial, trace)`. The only possibilities, in required output order, are `"ok"`, `"pA"`, `"pB"`, `"nA"`, `"nB"`. Each device name means that one switch is permanently open. The same fault applies for the whole experiment.

Each row is `[A, B, measured_Y]`. Inputs are bits. A measurement of −1 means **unobserved**. The circuit still responds to that input. Start each candidate with Y equal to the supplied initial bit. Use the ideal NAND networks and retain the previous Y when neither rail is connected. Return the names of all consistent candidates. An impossible observation sequence gives an empty list.

For initial 0 and trace `[[0,0,1],[1,1,1]]` both lower devices remain possible. For initial 1 and `[[1,1,-1],[0,1,0]]`, only pA explains the observation.

### Starter
```python
def solve(initial, trace):
    candidates = ["ok", "pA", "pB", "nA", "nB"]
    pass
```

### Solution
```python
def solve(initial, trace):
    result = []
    for fault in ["ok", "pA", "pB", "nA", "nB"]:
        y = initial
        for a, b, observed in trace:
            if (not a and fault != "pA") or (not b and fault != "pB"):
                y = 1
            elif a and b and fault not in ("nA", "nB"):
                y = 0
            if observed != -1 and observed != y:
                break
        else:
            result.append(fault)
    return result
```

### Tests
```python
solve(0, [[0,0,1],[1,1,1]]) == ["nA","nB"]
solve(1, [[1,1,-1],[0,1,0]]) == ["pA"]
solve(1, [[1,1,0],[1,0,0]]) == ["pB"]
solve(0, [[0,0,0]]) == []
solve(0, [[0,0,1],[1,1,0],[0,1,1],[1,1,0],[1,0,1]]) == ["ok"]
solve(0, []) == ["ok","pA","pB","nA","nB"]
solve(1, [[0,1,1]]) == ["ok","pA","pB","nA","nB"]
```

### Hints
- Give each hypothesis its own capacitor state. Do not use an observed bit to force all candidates into the same internal state.
- Eliminate a hypothesis only after updating its prediction for the current vector.

### Editorial
Remove the broken branch from each network's conduction expression. If neither expression is true, skip the assignment. A failed measurement comparison rejects that candidate permanently. Five scans give linear time and constant additional storage. An unobserved vector can be the only reason a later vector discriminates between two faults.

## Turn a carry into a decision
id: increment_logic
minutes: 6
summary: Combine XOR, AND and a multiplexer into a saturating incrementer.
concepts: XOR, carry, multiplexer, saturation

Adding one flips the low bit. If that bit was already one, the addition carries into the high bit. **XOR** gives one when its inputs differ. XOR with a carry of one flips a bit, while XOR with zero leaves it unchanged.

| Old Q1 Q0 | Carry into Q1 | Raw sum (two bits) | Saturated result |
|---|---|---|---|
| 00 | 0 | 01 | 01 |
| 01 | 1 | 10 | 10 |
| 10 | 0 | 11 | 11 |
| 11 | 1 | 00 | 11 |

Compute the raw low bit as `Q0 XOR 1` and the raw high bit as `Q1 XOR Q0`. Both expressions use the **old** low bit. Now compute `full = Q1 AND Q0`.

A **multiplexer** chooses one of two inputs using a select bit. Set `advance = en AND (NOT full)`. When advance is one, choose the raw sum. Otherwise choose the old count. A final multiplexer selects zero when reset is high. This logic is combinational. Given stable inputs it settles to a result without waiting for a clock.

## Wire the incrementer
id: increment_bits
difficulty: medium
minutes: 8
summary: Compute a two-bit result and a separate overflow flag.
concepts: XOR, arithmetic, overflow, Python

Write the raw incrementer **before** saturation. Inputs `hi`, `lo` and `en` are integers 0 or 1. Return `[new_hi, new_lo, carry_out]` for the old two-bit count plus `en`. Keep only two sum bits. The carry out records overflow.

For `11 + 1` return `[0, 0, 1]`. For `01 + 1` return `[1, 0, 0]`. Try using only Python's bitwise AND (`&`) and XOR (`^`).

### Starter
```python
def solve(hi, lo, en):
    # Pass the low bit's carry to the high bit.
    pass
```

### Solution
```python
def solve(hi, lo, en):
    carry = lo & en
    return [hi ^ carry, lo ^ en, hi & carry]
```

### Tests
```python
solve(0, 0, 0) == [0, 0, 0]
solve(0, 0, 1) == [0, 1, 0]
solve(0, 1, 0) == [0, 1, 0]
solve(0, 1, 1) == [1, 0, 0]
solve(1, 0, 0) == [1, 0, 0]
solve(1, 0, 1) == [1, 1, 0]
solve(1, 1, 0) == [1, 1, 0]
solve(1, 1, 1) == [0, 0, 1]
```

### Hints
- A bit generates a carry only if it and the incoming carry are both one.
- Use the original low bit when computing the carry into the high bit.

### Editorial
A half adder returns XOR for the sum and AND for the carry. Feed the carry from the low half adder into the high half adder. The final carry is high only for 11 with enable asserted. This fixed-width calculation uses constant time and space. All eight input combinations are covered.

# 4 · Clocked logic and Verilog
Capture the next count in a register and test what happens when inputs coincide.

## Read the counter one edge at a time
id: clock_edges
minutes: 7
summary: Compare a saturating counter with a wrapping counter on the same inputs.
concepts: flip-flop, register, finite state machine, synchronous reset

A rising-edge **D flip-flop** samples its D input when the clock changes from low to high. Its output Q takes the sampled value after a short delay and holds it between edges. Two flip-flops sharing a clock form our two-bit register.

```widget
logic-lab
```

The register breaks the feedback loop. At each edge the next-count logic has been working with the **old Q**. Once the new Q appears, the logic starts computing D for the following edge. This is a finite state machine with four states and an output equal to its state.

**Try the first prediction again.** Starting at 00, follow the first five columns. Each input cell shows the value sampled at that edge. The bottom row shows the result after the register settles. Click any input bit to toggle it. Trace the dashed rising edges in the waveform below. The output edges are drawn slightly later for readability. The drawing is a logic trace, not a delay measurement.

```widget
counter-trace
```

The first five counts are 1, 1, 2, 3, 3. Change the policy to wrap. The first difference appears at edge 5. At edge 6 both reset and enable are high and both designs clear. Now turn reset off at edge 6 and follow how long the discrepancy lasts.

Our reset is **synchronous**. It takes effect only on a rising clock edge. A short reset pulse entirely between edges has no effect. An external sensor also needs a suitable interface to ensure that its events are sampled reliably. This lab assumes that interface is already present.

## Catch a priority bug
id: reset_priority
difficulty: easy
minutes: 3
summary: Find the first edge where two reset policies disagree.
concepts: reset priority, verification

A faulty design checks enable first. Whenever enable is high it increments with saturation, ignoring reset. Otherwise it clears on reset or holds. Start both counters at zero. At which numbered edge do the **outputs** first differ?

| Edge | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| reset | 1 | 0 | 0 | 1 | 0 |
| en | 0 | 1 | 0 | 1 | 1 |

### Answer
- 4

### Hints
- Look for the first edge where the two requests compete.

### Explanation
Both traces begin 0, 1, 1. At edge 4 the specified counter clears to 0 while the faulty counter advances to 2. A test that always disables counting during reset would miss this defect.

## Write a cycle-accurate model
id: counter_model
difficulty: medium
minutes: 10
summary: Predict every post-edge state, including simultaneous reset and enable.
concepts: reference model, state transitions, Python

Implement `solve(initial, events)`. Start with a count from 0 to 3. Each event is `[reset, en]`, two bits sampled at a rising edge. Return a list of the **decimal count after each edge**. An empty input gives an empty trace.

Reset clears the count even when enabled. Otherwise count up by one when enabled, stopping at three. Hold when disabled. For initial 2 and events `[[0,1], [0,1], [1,1], [0,0]]` return `[3, 3, 0, 0]`.

### Starter
```python
def solve(initial, events):
    count = initial
    trace = []
    for reset, en in events:
        # Update count, then record it for this edge.
        pass
    return trace
```

### Solution
```python
def solve(initial, events):
    count = initial
    trace = []
    for reset, en in events:
        if reset:
            count = 0
        elif en:
            count = min(3, count + 1)
        trace.append(count)
    return trace
```

### Tests
```python
solve(2, [[0,1], [0,1], [1,1], [0,0]]) == [3, 3, 0, 0]
solve(3, []) == []
solve(0, [[0,1], [0,0], [0,1], [0,1], [0,1], [1,1], [0,1], [0,0]]) == [1, 1, 2, 3, 3, 0, 1, 1]
solve(1, [[1,0], [1,1], [0,1]]) == [0, 0, 1]
solve(3, [[0,0], [0,1], [1,0]]) == [3, 3, 0]
solve(1, [[0,0], [0,1], [0,0], [1,1]]) == [1, 2, 2, 0]
```

### Hints
- Use if and elif so the two actions cannot both run on the same edge.
- Record a value on every edge, even when nothing changes.

### Editorial
Keep a single state variable. Reset wins, then enable can raise the count, then append the settled value unconditionally. The trace takes one pass with constant working storage beyond the output. This model is a reference for checking the hardware. It abstracts away the time within a cycle.

## Translate the model into RTL
id: verilog
minutes: 7
summary: Read a Verilog module and identify the register and its update rule.
concepts: Verilog, RTL, nonblocking assignment

**Register-transfer level** (RTL) code describes the data held in registers and how it changes. In Verilog, `[1:0]` declares a two-bit vector with positions 1 and 0. The literal `2'd3` is decimal three written in two bits. The word `reg` allows assignment inside a procedural block. The clocked behavior below is what tells synthesis to infer storage.

First consider a counter that wraps.

```verilog
module event_counter (
    input wire clk, reset, en,
    output reg [1:0] q
);
    always @(posedge clk) begin
        if (reset)
            q <= 2'd0;
        else if (en)
            q <= q + 2'd1;
    end
endmodule
```

The `always` block runs on each rising edge. A nonblocking assignment (`<=`) evaluates the right side using the values available at that edge and schedules the update. This lets registers in parallel clocked blocks sample each other's old values. If neither branch runs, q holds its value.

**Locate the bug.** Starting at `11`, adding one produces binary `100`. Only the low two bits fit in q. We can prevent the unwanted write by testing whether q is already full. Keep reset first so it still clears a full counter.

## Complete the clocked block
id: rtl_fill
difficulty: medium
minutes: 4
summary: Choose the clock edge, update operator and terminal count.
concepts: Verilog, synchronous reset, saturation

Complete this Verilog fragment for a rising-edge counter with synchronous reset and saturation. Use a nonblocking assignment and a two-bit decimal literal for the terminal count.

### Blanks
```verilog
always @([[posedge]] clk) begin
    if (reset)
        q [[<=]] 2'd0;
    else if (en && q != [[2'd3 | 3 | 2'b11]])
        q <= q + 2'd1;
end
```

### Hints
- The terminal count has both bits high. The enable condition must reject that state.

### Explanation
The rising edge is posedge and the scheduled update uses ≤ written as two characters, `<=`. The comparison against 2'd3 blocks the fourth increment. Reset remains independent of the enable test.

## Verify the hardware against a trace
id: testbench
minutes: 8
summary: Read a self-checking SystemVerilog testbench and isolate a failing edge.
concepts: testbench, simulation, coverage, SystemVerilog

A **testbench** supplies inputs to the design under test and checks its outputs. It can use simulation delays and stop on failures. Only the counter module is intended for synthesis.

Open the [counter and self-checking testbench](/static/event_counter.sv). The file contains the Verilog design and a SystemVerilog module called `tb`. Each call to `tick(reset, en, expected)` drives the inputs while the clock is low, raises the clock after 5 ns, then waits 1 ns before checking q. This avoids reading the old value before the scheduled register update. Those delays control the simulation. They do not measure silicon speed.

| After reaching state | Call | What it tests |
|---|---|---|
| 01 | `tick(0, 0, 1)` | Hold |
| 01 | `tick(0, 1, 2)` | Carry into the high bit |
| 11 | `tick(0, 1, 3)` | Saturation |
| 11 | `tick(1, 1, 0)` | Reset priority |

**Run the experiment in the browser.** The trace below starts with the bug from the first RTL draft. Find the first incorrect output. Change the policy to repair it. Then devise a different input sequence that would let the bug slip through.

```widget
counter-trace mode=wrap
```

One way to miss the bug is to reset before the fourth enabled event. The testbench deliberately reaches all four states and tries all four pairs of reset and enable at each. This covers 16 one-step transitions for this state model. Hidden state in a different implementation could require longer tests.

#### Optional local simulation

Save the linked file as `event_counter.sv`. With [Verilator 5 and a C++ build toolchain](https://verilator.org/guide/latest/example_binary.html), run these commands from the same directory.

```sh
verilator --binary --top-module tb event_counter.sv
./obj_dir/Vtb
```

Look for `PASS`. In a copy of the file, remove `&& q != 2'd3` from the design, leave the tests unchanged and rerun both commands. Expect a failure with `expected=11 got=00` on the fifth lab edge after initialization. Restore the guard and confirm the pass.

## Pick a test that exposes rollover
id: shortest_test
difficulty: medium
minutes: 3
summary: Distinguish two designs using the shortest possible input sequence.
concepts: verification, counterexample

Both designs start at zero. One wraps and the other saturates. Choose the **shortest** sequence that distinguishes them. Each letter represents one edge. E enables counting, H holds, and R resets with enable low.

### Choices
- [ ] E E E
- [ ] E E R E E
- [ ] E H E E E
- [x] E E E E

### Hints
- First reach the state where the transition rules differ. Then apply the distinguishing input.

### Explanation
Three consecutive enables reach 11 in both designs. The fourth produces 00 in one and 11 in the other. Adding a hold still exposes the bug but takes longer.

# 5 · Timing closure
Find the longest and shortest paths through the counter and decide which clock rates work.

## Can the next register sample safely?
id: timing
difficulty: medium
minutes: 8
summary: Compute setup and hold slack on a register-to-register path.
concepts: setup, hold, static timing analysis, slack

The low bit of the counter can change the high bit through the carry logic. Follow that route from the launching flip-flop's Q to the capturing flip-flop's D. A timing check asks two different questions about the same path.

**Setup** asks whether the new value arrives early enough for the **next** edge. The launching register needs time to change its output after the clock, called clock-to-Q. Then the change crosses gates and wires. The capturing register needs the result stable for a setup interval before the next edge.

**Hold** asks whether the old value survives long enough after the **current** edge. The earliest new change must reach D only after the hold interval has elapsed.

Assume identical clock arrival times, one clock domain, no uncertainty and one cycle for the path. All times below are in picoseconds. A nonnegative slack meets that constraint in this model.

| Quantity | Earliest | Latest |
|---|---|---|
| Clock-to-Q | 25 | 80 |
| Gates and wires | 20 | 350 |
| Arrival at D | 45 | 430 |

For a period of 500 ps, setup time of 60 ps and hold time of 50 ps, the new value must arrive by 440 ps and the old one must survive through 50 ps.

- **Setup slack** = period − setup − latest arrival = 500 − 60 − 430 = **+10 ps**.
- **Hold slack** = earliest arrival − hold = 45 − 50 = **−5 ps**.

This design passes setup and fails hold. Waiting longer for the next clock edge leaves the current edge unchanged. Adding delay to a short data path can help hold, but the extra delay consumes setup margin too.

## Which repair meets both constraints?
id: hold_repair
difficulty: medium
minutes: 4
summary: Evaluate a proposed fix against both early and late arrival times.
concepts: timing closure, hold, setup

A path has +10 ps of setup slack and −5 ps of hold slack. Only the stated quantities change. Which single adjustment makes **both** slacks nonnegative?

### Choices
- [ ] Increase the clock period by 20 ps.
- [x] Add 6 ps to the earliest arrival and 9 ps to the latest arrival.
- [ ] Add 6 ps to the earliest arrival and 14 ps to the latest arrival.
- [ ] Reduce both arrival times by 8 ps.

### Hints
- Later arrival helps hold but hurts setup. Compute both new slacks for each candidate.

### Explanation
The second adjustment gives +1 ps setup and +1 ps hold. Increasing the period alone leaves hold at −5 ps. A 14 ps increase in latest arrival creates a setup violation.

## Read a timing report
id: critical_paths
difficulty: medium
minutes: 5
summary: Identify independent worst paths and convert the setup limit to frequency.
concepts: critical path, clock frequency, timing reports

A timing analyzer can examine paths without requiring a test vector for each one. For the counter, an increment may propagate through carry and selection logic while a hold can use a short feedback path. The paths that limit setup and hold can be different.

At a 500 ps period, suppose a tool reports these values after including clock-to-Q. Setup is 50 ps and hold is 30 ps.

| Path | Earliest arrival | Latest arrival | Setup slack | Hold slack |
|---|---|---|---|---|
| Carry | 65 | 460 | −10 | +35 |
| Feedback | 27 | 250 | +200 | −3 |

Take the minimum in each slack column independently. The minimum period allowed by setup is 460 + 50 = 510 ps. Frequency in GHz equals 1000 divided by the period in ps, so the setup limit is about 1.96 GHz. We still have to repair the feedback path before claiming the chip works at that frequency.

Real reports consider clock skew, uncertainty and multiple combinations of process, voltage and temperature. This course uses simplified example values to isolate each decision.

## Audit every path
id: worst_slack
difficulty: medium
minutes: 10
summary: Compute worst setup and hold slack for a set of paths.
concepts: timing reports, static timing analysis, Python

Implement `solve(period, setup, hold, paths)`. Each row of the nonempty list is `[cq_min, logic_min, cq_max, logic_max]`. Logic delays include wires. All inputs are integer ps. Assume zero clock skew and uncertainty.

Return `[worst_setup_slack, worst_hold_slack]` in ps. Keep negative values. The two minima may come from different rows. For the paths in the previous report the answer is `[-10, -3]`.

### Starter
```python
def solve(period, setup, hold, paths):
    # Track the smallest margin for each constraint.
    pass
```

### Solution
```python
def solve(period, setup, hold, paths):
    latest = max(row[2] + row[3] for row in paths)
    earliest = min(row[0] + row[1] for row in paths)
    return [period - setup - latest, earliest - hold]
```

### Tests
```python
solve(500, 50, 30, [[25,40,80,380], [12,15,60,190]]) == [-10, -3]
solve(500, 60, 50, [[25,20,80,350]]) == [10, -5]
solve(800, 60, 50, [[25,20,80,350]]) == [310, -5]
solve(200, 20, 10, [[4,6,30,150]]) == [0, 0]
solve(300, 20, 10, [[12,20,40,120], [9,8,60,200], [5,20,90,110]]) == [20, 7]
solve(100, 10, 20, [[10,20,20,80], [20,15,50,60]]) == [-20, 10]
```

### Hints
- Form each row's arrival time before comparing rows. Mixing the largest clock delay with another path's logic delay could invent a nonexistent path.
- The largest late sum limits setup. The smallest early sum limits hold.

### Editorial
For each path add the two maximum delays. The largest sum determines how close we get to the setup deadline. Separately find the smallest sum of minimum delays and compare with the hold interval. Two linear scans use constant auxiliary storage. The period appears only in the setup calculation.

## Can a late clock rescue a slow path?
id: clock_skew
difficulty: hard
minutes: 14
summary: Derive a signed interval for clock skew and inspect the hold penalty of a setup fix.
concepts: clock skew, setup, hold, timing closure, uncertainty

The previous timing checks assumed every register saw the same clock at the same instant. Now let the clock arrive **s picoseconds later** at the capture register than at the launch register. Negative s means capture occurs earlier. We keep the launch edge at time zero. We are moving a clock edge, not adding delay to the data.

#### Draw the two capture edges first

The current capture edge is at s. The next is at T + s. Write A for the earliest arrival of new data and B for the latest, including clock-to-Q. Let h and u denote hold and setup requirements. We assume one clock domain, one-cycle paths and no time borrowing.

| Check | Required inequality | Slack |
|---|---|---|
| Old data survives the current edge | A ≥ s + h | A − h − s |
| New data precedes the next edge | B ≤ T + s − u | T + s − u − B |

Each extra picosecond of positive skew adds a picosecond to setup slack and takes one away from hold slack. Solving for s gives the interval **[B + u − T, A − h]**. You need both ends. Checking only the latest data path misses half the problem.

#### Find the safest setting

Take A = 45 ps, B = 430 ps, h = 50 ps and u = 60 ps. At T = 500 ps the allowed range is [−10, −5] ps. Before moving the slider, predict the setting with the largest minimum slack. The green segments show legal settings. The dot marks your current choice.

```widget
clock-window
```

At −8 ps you get +2 ps setup and +3 ps hold. At −7 ps they swap. The ideal midpoint is −7.5 ps. With whole-picosecond clock steps, the candidates tie.

**Change the path.** Select the buffer. The earliest arrival moves by 6 ps and the latest by 9 ps. At T = 500 ps the interval becomes [−1, 1]. A zero-skew design now works, yet the allowable range is narrower. Shorten T by 3 ps. The lower bound becomes 2 and the upper bound remains 1. No clock shift can make this buffered design pass.

#### Allow for uncertainty

Suppose the implemented skew could differ from the nominal choice by ±J. To remain legal under either extreme, move the lower bound inward by J and the upper bound inward by J. A [−1, 1] interval with J = 1 leaves only zero. With J = 2 it vanishes. This is a bounded relative-skew model. A production timing tool can treat setup and hold uncertainty separately.

## Find a robust clock setting
id: robust_clock
difficulty: hard
minutes: 24
summary: Intersect timing constraints across paths and corners, then maximize guaranteed slack.
concepts: static timing analysis, uncertainty, minimax optimization, Python

Implement `solve(period, jitter, limit, paths)`. All values are integer ps. Each row is `[earliest, latest, setup, hold]` for a particular path and operating condition. Use the same nominal integer skew s for all rows. The actual skew may be anywhere from s − jitter to s + jitter. The programmable setting must satisfy −limit ≤ s ≤ limit. This limit constrains the **nominal** setting only.

Return `[s, guaranteed_margin]` maximizing the minimum setup or hold slack over every row and allowed perturbation. Break a tie by choosing the **smaller signed s**. Return `[]` when no setting guarantees nonnegative slack. The nonempty list may contain 100,000 rows, and limit may reach a billion ps. Aim for one pass independent of the skew range.

For a 500 ps clock, zero jitter and `[[45,430,60,50]]`, the two optimal settings are −8 and −7 ps. With a wide enough range, return `[-8,2]`.

### Starter
```python
def solve(period, jitter, limit, paths):
    # Reduce all the setup and hold inequalities to two bounds.
    pass
```

### Solution
```python
def solve(period, jitter, limit, paths):
    lo = max(b + u - period for a, b, u, h in paths) + jitter
    hi = min(a - h for a, b, u, h in paths) - jitter
    s = min(limit, max(-limit, (lo + hi) // 2))
    margin = min(s - lo, hi - s)
    return [s, margin] if margin >= 0 else []
```

### Tests
```python
solve(500, 0, 40, [[45,430,60,50]]) == [-8,2]
solve(500, 2, 40, [[45,430,60,50]]) == [-8,0]
solve(500, 3, 40, [[45,430,60,50]]) == []
solve(500, 0, 5, [[45,430,60,50]]) == [-5,0]
solve(500, 0, 4, [[45,430,60,50]]) == []
solve(500, 1, 1000000000, [[70,447,60,40],[43,405,45,30]]) == [10,2]
solve(500, 0, 3, [[80,438,60,50]]) == [3,5]
solve(500, 0, 0, [[55,420,60,30]]) == [0,20]
solve(500, 1, 100, [[70,460,60,40],[43,405,45,30]]) == []
```

### Hints
- Setup suffers from the earliest possible capture clock. Hold suffers from the latest. Apply jitter once to each bound.
- For a proposed s, the margin is the smaller distance to the timing bounds. Compare points either side of the midpoint.
- Clamp the chosen setting to the programmable range. The range boundaries themselves do not consume timing margin.

### Editorial
Let L be the largest setup lower bound plus jitter and H the smallest hold upper bound minus jitter. The guaranteed margin is min(s − L, H − s). The first line rises, the second falls, so their intersection maximizes the minimum. Floor division picks the smaller integer in a tie, including negative half-integers. Clamp that integer to the available range and recompute the actual margin. An empty intersection gives a negative result. Two reductions take O(n) time and O(1) extra space.

## Close timing across neighboring registers
id: clock_tree
difficulty: hard
minutes: 30
summary: Solve coupled clock constraints and detect a feedback loop with impossible delays.
concepts: difference constraints, graph algorithms, clock tree, Python

A path from register A to B permits skew between 3 and 6 ps. A path from B to C permits 2 through 5 ps. That forces the clock at C to arrive **at least 5 ps after A**. A direct A-to-C path allowing at most 4 ps makes the three constraints inconsistent, even though each interval is nonempty.

Implement `solve(n, bounds)`. Each row `[i, j, low, high]` means `low ≤ arrival[j] − arrival[i] ≤ high` in integer ps. Decide if one assignment satisfies **all** rows. Return True or False. There are 1 to 150 registers, numbered from zero. Disconnected groups, duplicate paths, negative skews and self-loops are allowed. Treat an inverted interval as impossible.

A useful representation is an edge i → j with weight w meaning `arrival[j] ≤ arrival[i] + w`. Work out which edge represents the lower bound. The absolute time origin is arbitrary. You can shift all clocks together.

### Starter
```python
def solve(n, bounds):
    # Build a graph of upper bounds and search for a contradiction.
    pass
```

### Solution
```python
def solve(n, bounds):
    edges = []
    for i, j, low, high in bounds:
        edges.extend([(i, j, high), (j, i, -low)])
    arrival = [0] * n
    for _ in range(n):
        changed = False
        for i, j, w in edges:
            if arrival[j] > arrival[i] + w:
                arrival[j] = arrival[i] + w
                changed = True
        if not changed:
            return True
    return False
```

### Tests
```python
solve(3, [[0,1,3,6],[1,2,2,5],[0,2,-2,4]]) == False
solve(3, [[0,1,3,6],[1,2,2,5],[0,2,-2,5]]) == True
solve(1, [[0,0,1,2]]) == False
solve(1, [[0,0,-1,0]]) == True
solve(5, [[0,1,0,2],[2,3,-6,-3],[3,4,-2,-1],[4,2,0,3]]) == False
solve(4, [[0,1,-6,-6],[1,2,2,2],[2,0,4,4]]) == True
solve(2, [[0,1,2,1]]) == False
solve(4, []) == True
solve(2, [[0,1,-3,1],[0,1,2,4]]) == False
```

### Hints
- Rewrite the lower inequality as arrival[i] ≤ arrival[j] − low.
- Adding inequalities around a cycle cancels the arrival times. A negative total weight would assert 0 ≤ a negative number.
- Start all labels at zero, equivalent to adding an artificial source with zero-weight edges to all nodes. Repeatedly relax every edge.

### Editorial
Represent each row by two directed inequalities. If no label changes in a full sweep, those labels witness feasibility. Otherwise, without a negative cycle a shortest path needs at most n − 1 edges after the artificial source. A strict improvement on sweep n proves a negative cycle. This is the Bellman–Ford feasibility test, taking O(nm) time and O(n + m) storage for m constraints. It proves a mathematical skew assignment exists. Real clock buffers, routing and discrete delay choices introduce additional restrictions.

# 6 · From RTL to layout
Follow the counter into a physical design and choose an implementation against a specification.

## What reaches the silicon?
id: physical_design
difficulty: medium
minutes: 8
summary: Follow one logic function through synthesis, placement, routing and extraction.
concepts: ASIC, synthesis, place and route, PDK, layout

The expression “increment unless full” specifies behavior. To manufacture an application-specific integrated circuit (ASIC), a team needs shapes for devices and interconnect on many layers. Think back to the NAND gate. A standard-cell library can provide a predesigned NAND layout along with its logic function and timing and power models. A process design kit (PDK) supplies technology information such as device models and geometry rules.

| Stage | What happens to our counter |
|---|---|
| Logic synthesis | Map RTL to a netlist of connected cells, including flip-flops and logic gates. Equivalent Boolean expressions may map to different gates. |
| Floorplan and power planning | Reserve space for cells and routing, choose pin locations and plan supply connections. |
| Placement | Assign cells to legal sites. Moving the carry logic closer to the high bit can shorten a wire. |
| Clock tree synthesis | Add clock buffers and routes to deliver the clock to the registers with controlled arrival times. |
| Routing | Connect pins with metal tracks. Vias connect one metal layer to another. |
| Extraction and analysis | Estimate resistance and capacitance from actual geometry, then repeat timing and power checks. |

#### Inspect a failed route

Imagine two parallel metal tracks. Moving them closer may free space for a third track, but the gap could violate a minimum spacing rule. **Design rule checking (DRC)** flags geometry violations. **Layout versus schematic (LVS)** compares the extracted devices and connectivity with the intended circuit. A missing via can leave a net open even if each individual shape obeys spacing rules.

A layout that passes both checks can still be too slow. Routing changes the same capacitance that you varied on the inverter. Repeat static timing analysis using extracted delays. Teams iterate before sending final layout data for fabrication, often called tapeout.

The fabrication process patterns device regions, insulating layers and metal connections on a wafer. Individual dies are tested, separated and packaged. Our counter is a small block that could live inside a larger chip. The following reports are teaching examples, not measurements from a foundry.

## Route the issue to the right check
id: verification_checks
difficulty: easy
minutes: 3
summary: Match each observed failure with a check designed to catch it.
concepts: DRC, LVS, timing, functional verification

Choose the most direct check for each issue. Assume a known-good reference netlist is available for connectivity comparison.

### Match
| Problem | Check |
|---|---|
| Adjacent tracks violate minimum spacing | Design rule checking |
| Missing via disconnects a register input | Layout versus schematic |
| Carry arrives after the setup deadline | Static timing analysis |
| Fourth enable makes the RTL wrap to zero | Functional simulation against expected outputs |

### Hints
- Distinguish physical geometry, electrical connectivity, arrival times and intended behavior.

### Explanation
DRC checks shapes, LVS checks the extracted circuit, and timing analysis checks deadlines. An RTL mistake can propagate through an otherwise clean layout, so functional verification needs an independent specification.

## Read the implementation proposals
id: design_review
difficulty: medium
minutes: 5
summary: Compare area, timing and switching power before selecting a design.
concepts: power, performance, area, tradeoffs

The counter must operate at **500 MHz** with an area budget of **40 µm²** and a switching power budget of **5 µW**. The clock period is 2000 ps. The following proposals use 1 V. All pass the same functional, DRC and LVS checks. The slacks already account for the requested clock rate.

| Proposal | Area (µm²) | Setup (ps) | Hold (ps) | Effective C (fF) |
|---|---|---|---|---|
| Compact | 28 | −30 | 20 | 6 |
| Buffered | 38 | 45 | 10 | 9 |
| Fast | 40 | 95 | 15 | 12 |
| Short route | 32 | 20 | −5 | 7 |

**Effective C** here is the sum of each modeled node's load multiplied by its average number of rises per cycle. Activity is already included. Power in nW is `effective C × V² × MHz`. Divide by 1000 to obtain µW.

Try eliminating invalid rows before comparing the survivors. Compact misses setup. Short route misses hold. Fast uses 6000 nW, which exceeds the 5000 nW limit. Buffered uses 4500 nW and satisfies all four limits.

If the clock rate changes, recompute power **and** obtain timing margins for the new target. A design that saves switching power may still consume more total power once leakage and other blocks are included.

## Capstone · Select the implementation
id: select_design
difficulty: hard
minutes: 15
summary: Filter physical designs by four constraints, then minimize area.
concepts: chip design, power, timing closure, optimization, Python

Implement `solve(rows, mhz, max_area, max_nw)` for a 1 V supply. Each row contains `[name, area, setup_slack, hold_slack, effective_ff]`. Areas are in µm², slacks in ps. Both slacks were measured at the given MHz. All numeric inputs are integers.

Reject a design if **either slack is negative**, its area exceeds the limit, or its switching power exceeds the limit in nW. Equality passes. Of the feasible designs, choose the smallest area, then lowest power, then earliest input row. Return its name, or the empty string if none qualifies.

For the four proposals above, `mhz=500`, `max_area=40` and `max_nw=5000` give `"Buffered"`. Use the effective capacitance directly. It already includes activity.

### Starter
```python
def solve(rows, mhz, max_area, max_nw):
    for name, area, setup, hold, effective_ff in rows:
        # Check feasibility before comparing area and power.
        pass
    return ""
```

### Solution
```python
def solve(rows, mhz, max_area, max_nw):
    best = None
    winner = ""
    for name, area, setup, hold, effective_ff in rows:
        power = effective_ff * mhz
        if setup < 0 or hold < 0 or area > max_area or power > max_nw:
            continue
        key = (area, power)
        if best is None or key < best:
            best, winner = key, name
    return winner
```

### Tests
```python
solve([["Compact",28,-30,20,6], ["Buffered",38,45,10,9], ["Fast",40,95,15,12], ["Short route",32,20,-5,7]], 500, 40, 5000) == "Buffered"
solve([["Z",10,0,0,8], ["A",10,0,0,8]], 250, 10, 2000) == "Z"
solve([["a",9,0,1,10], ["b",9,1,1,8], ["c",10,1,1,4]], 100, 10, 1000) == "b"
solve([["x",4,-1,5,1], ["y",5,5,-1,1], ["z",7,2,2,3]], 300, 7, 899) == ""
solve([["big",11,2,1,2], ["small",10,1,1,3]], 300, 10, 900) == "small"
solve([["cool",20,5,5,1], ["dense",12,5,5,7]], 200, 22, 1500) == "dense"
solve([], 100, 10, 1000) == ""
```

### Hints
- At 1 V the product of effective fF and MHz gives nW. Compare against max_nw without rounding.
- Compare pairs (area, power) using a strict less-than test. This keeps the first row when both values tie.

### Editorial
Scan the rows once. Reject any row that violates a hard requirement before ranking it. Track the smallest feasible pair of area and power and the name attached to it. With strict comparison an equal pair never displaces its predecessor. The scan takes linear time and constant extra space. The empty result is a valid engineering conclusion when the specification requires a redesign.

## Final review · Approve a routing change?
id: release_check
difficulty: medium
minutes: 5
summary: Decide whether new evidence justifies replacing the selected design.
concepts: design review, timing, power, verification

A routing change to **Short route** adds 7 ps to its earliest arrival, 12 ps to its latest arrival and 2 fF to its effective capacitance. Its area stays at 32 µm². It previously had −5 ps hold slack, +20 ps setup slack and 7 fF effective capacitance.

Keep the 500 MHz clock, 1 V supply, 40 µm² area limit and 5000 nW power limit. Buffered still uses 38 µm² and 4500 nW. Select **all** correct conclusions.

### Choices
- [x] The revised setup and hold slacks are +8 ps and +2 ps.
- [ ] The revised setup slack is +32 ps because the signal arrives later.
- [x] The revised design ties Buffered on modeled power and wins on area.
- [x] The changed layout needs fresh physical checks and timing confirmation before release.
- [ ] The original RTL simulation alone proves the revised layout meets the clock target.

### Hints
- Later arrival reduces setup margin and increases hold margin. Power depends on the new effective capacitance.
- Look at which evidence came from the original layout.

### Explanation
The revised route has 20 − 12 = 8 ps of setup margin and −5 + 7 = 2 ps of hold margin. Power is 9 × 500 = 4500 nW. The smaller area wins under the stated rule, pending confirmation from the new layout. You have followed one change in wire geometry all the way back to the charge, timing and counting behavior of the chip.

**Next project.** Replace the incrementer with an arithmetic unit that can process a stream of pixels. Start [Digital Design for GPUs](#/gym/digital-design/first_product) by finding out why 1.25 squared can round to 1.5.
